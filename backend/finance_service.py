import os
import nest_asyncio
from flask import Flask, request, jsonify
from typing import Dict, List, Tuple

# Import shared settings and utilities
# Make sure these files exist and are correctly configured in your project structure
# e.g., common_settings.py with LLM, PDF_PARSER, NODE_PARSER, Settings
# and index_utils.py with manage_index function
try:
    from common_settings import LLM, PDF_PARSER, NODE_PARSER, Settings # PDF_PARSER might be None
    from index_utils import manage_index
except ImportError:
    print("CRITICAL ERROR: common_settings.py or index_utils.py not found. Ensure they are in the PYTHONPATH.")
    # Fallback for core LlamaIndex components if common_settings is missing,
    # but this means LLM, parsers etc. won't be configured as intended by the user.
    # This is a placeholder and might not be sufficient for full functionality.
    LLM = None # Placeholder
    PDF_PARSER = None # Placeholder
    NODE_PARSER = None # Placeholder
    Settings = None # Placeholder
    def manage_index(*args, **kwargs): # Placeholder
        print("Warning: manage_index is a placeholder. Indexing will not work correctly.")
        return None

from llama_index.core.query_engine import BaseQueryEngine, RetrieverQueryEngine
from llama_index.core.retrievers import VectorIndexRetriever, QueryFusionRetriever
from llama_index.retrievers.bm25 import BM25Retriever
from llama_index.core import ServiceContext # For older LlamaIndex versions

nest_asyncio.apply()

# --- Finance Service Specific Configuration ---
FINANCE_DATA_DIR = "../data/financials/"
FINANCE_PERSIST_DIR = "../storage/financials_index"
FINANCE_INDEX_NAME = "Financial_Docs_Service"
FINANCE_TOOL_NAME = "financial_reports"
FINANCE_TOOL_DESCRIPTION = "Company financial reports, including balance sheets, profit and loss statements, cash flow statements, and other financial disclosures."
SIMILARITY_K = 8

# --- Initialize Finance Index and Query Engine ---
print(f"--- Initializing Finance Index for {FINANCE_INDEX_NAME} ---")
finance_index = None
if LLM and manage_index: # Check if essential components are available
    finance_index = manage_index(
        FINANCE_INDEX_NAME,
        FINANCE_PERSIST_DIR,
        FINANCE_DATA_DIR,
        doc_parser_instance=PDF_PARSER,
        node_parser_for_build=NODE_PARSER
    )
else:
    print("Skipping finance_index initialization due to missing LLM or manage_index.")


finance_query_engine = None
if finance_index and LLM: # Ensure LLM is available for the query engine
    print(f"Initializing Hybrid Query Engine for {FINANCE_INDEX_NAME}...")
    try:
        nodes_for_bm25 = list(finance_index.docstore.docs.values())
        if not nodes_for_bm25:
            print("Warning: No nodes found in finance_index.docstore. BM25Retriever might be ineffective.")
            finance_query_engine = finance_index.as_query_engine(similarity_top_k=SIMILARITY_K, llm=LLM)
            print(f"Finance Query Engine (Fell back to Default Vector Search due to no nodes for BM25) for {FINANCE_INDEX_NAME} initialized.")
        else:
            print(f"Successfully retrieved {len(nodes_for_bm25)} nodes for BM25 retriever from finance_index.docstore.")
            vector_retriever = VectorIndexRetriever(
                index=finance_index,
                similarity_top_k=SIMILARITY_K,
            )
            bm25_retriever = BM25Retriever.from_defaults(
                nodes=nodes_for_bm25,
                similarity_top_k=SIMILARITY_K
            )
            query_fusion_retriever = QueryFusionRetriever(
                retrievers=[vector_retriever, bm25_retriever],
                similarity_top_k=SIMILARITY_K,
                num_queries=4, # Number of queries to generate
                mode="reciprocal_rerank",
                use_async=False, # Set to True for async, ensure your LLM and setup support it
                llm=LLM,
            )
            # If using global Settings (LlamaIndex v0.10+)
            if Settings:
                 Settings.llm = LLM # Ensure LLM is set in global settings if RetrieverQueryEngine.from_args relies on it
            finance_query_engine = RetrieverQueryEngine.from_args(
                retriever=query_fusion_retriever,
                # service_context can be implicitly picked from global Settings or explicitly passed
                # service_context=ServiceContext.from_defaults(llm=LLM) # if not using global Settings
            )
            print(f"Finance Query Engine (Hybrid - QueryFusion) for {FINANCE_INDEX_NAME} initialized.")

    except Exception as e:
        print(f"Error initializing Hybrid Query Engine for {FINANCE_INDEX_NAME}: {e}. Falling back to default.")
        finance_query_engine = finance_index.as_query_engine(similarity_top_k=SIMILARITY_K, llm=LLM)
        print(f"Finance Query Engine (Default Vector Search after error) for {FINANCE_INDEX_NAME} initialized.")
else:
    if not LLM:
        print(f"CRITICAL: LLM is not available. Finance index and query engine for {FINANCE_INDEX_NAME} cannot be initialized.")
    else:
        print(f"CRITICAL: Finance index for {FINANCE_INDEX_NAME} could not be initialized. Finance service will not be functional.")

# --- Simplified ReActAgent for Finance ---
class ReActAgentFinance:
    def __init__(self, query_engine: BaseQueryEngine, llm, tool_name: str, tool_description: str,
                 system_prompt="You are a helpful assistant specializing in Finance. Use the provided conversation history and context from financial documents to answer the question.",
                 verbose: bool = False):
        if query_engine is None:
            raise ValueError("Query engine must be provided and initialized for ReActAgentFinance.")
        if llm is None:
            raise ValueError("LLM must be provided and initialized for ReActAgentFinance.")
        self.query_engine = query_engine
        self.llm = llm
        # self.history = [] # History is now managed per request via chat method argument
        self.system_prompt = system_prompt
        self.verbose = verbose
        self.tool_name = tool_name
        self.tool_description = tool_description
        if self.verbose: print(f"ReActAgent for {self.tool_name} initialized. Verbose: {self.verbose}")

    def _format_history_for_prompt(self, current_history: List[Dict[str,str]]):
        if not current_history:
            return "No conversation history provided for this request."
        return "\n".join([f"{item['role'].capitalize()}: {item['content']}" for item in current_history])

    def _think(self, user_input: str, history_str: str) -> str:
        thought = f"Finance Agent Thought: User asked: '{user_input}'. History: '{history_str.splitlines()[0] if history_str and history_str.splitlines() else 'None'}'. Formulating query for {self.tool_name}."
        if self.verbose: print(thought)
        return thought

    def _get_contextual_tool_query(self, user_input: str, history_str: str) -> str:
        prompt = (
            f"{self.system_prompt}\n\n"
            f"{history_str}\n\n"
            f"Current user question for Finance domain: {user_input}\n\n"
            f"Based on the conversation and the current question related to '{self.tool_description}', what is the most effective and specific query to use with the financial document search tool? "
            f"Consider financial terms, report names, fiscal periods, or specific financial metrics.\n"
            f"Provide only the best single Tool Query:"
        )
        response_object = self.llm.complete(prompt)
        refined_query = user_input # Fallback
        if hasattr(response_object, 'text'): refined_query = response_object.text.strip()
        elif isinstance(response_object, str): refined_query = response_object.strip()

        if self.verbose: print(f"Refined query for '{self.tool_name}': '{refined_query}'.")
        return refined_query

    def _use_tool(self, tool_query: str) -> Tuple[str, List[str]]:
        if self.verbose: print(f"Finance Agent: Using tool '{self.tool_name}' with query: {tool_query}")
        tool_response = self.query_engine.query(tool_query)
        relevant_texts = []
        source_identifiers = []
        if hasattr(tool_response, 'source_nodes'):
            for node_with_score in tool_response.source_nodes:
                if hasattr(node_with_score, 'node') and hasattr(node_with_score.node, 'get_content'):
                    relevant_texts.append(str(node_with_score.node.get_content()))
                    node_id = getattr(node_with_score.node, 'node_id', getattr(node_with_score.node, 'id_', "Unknown_Node_ID"))
                    if node_id: source_identifiers.append(str(node_id))
        tool_finding_summary = "\n---\n".join(relevant_texts) if relevant_texts else "No information found by the tool for the query."
        if self.verbose: print(f"Finance Tool Findings Summary: {tool_finding_summary[:200]}...")
        return tool_finding_summary, list(set(source_identifiers))

    def _llm_answer(self, user_input: str, history_str: str, tool_context: str, source_identifiers: List[str], initial_thought: str) -> str:
        prompt = (
            f"{self.system_prompt}\n\n"
            f"{history_str}\n\n"
            f"Tool Context from {self.tool_name} documents:\n'''{tool_context}'''\n\n"
            f"IMPORTANT INSTRUCTIONS FOR ANSWERING:\n"
            f"1. If the answer is a single value or a direct answer, respond with plain text only. Use a table only for multi-row or multi-column comparisons.\n"
            f"2. When providing financial comparisons, ALWAYS format the data in HTML tables with the following structure:\n"
            f"   <table class='financial-comparison'>\n"
            f"   <thead>\n"
            f"   <tr>\n"
            f"   <th>Metric</th>\n"
            f"   <th>Period 1</th>\n"
            f"   <th>Period 2</th>\n"
            f"   <th>Change</th>\n"
            f"   </tr>\n"
            f"   </thead>\n"
            f"   <tbody>\n"
            f"   <tr>\n"
            f"   <td>Metric Name</td>\n"
            f"   <td>Value 1</td>\n"
            f"   <td>Value 2</td>\n"
            f"   <td>Change Value</td>\n"
            f"   </tr>\n"
            f"   </tbody>\n"
            f"   </table>\n"
            f"   Where 'Change' should show both absolute and percentage change.\n"
            f"3. All monetary values should be in 'crores of INR' and formatted as <strong>₹X.XX crore INR</strong>\n"
            f"4. For any financial metrics, include both the absolute value and percentage change when comparing periods\n"
            f"5. When comparing multiple periods (e.g., quarters or years), create separate tables for different types of metrics (e.g., one for income statement, one for balance sheet)\n"
            f"6. Include a brief analysis of the key changes and trends as plain text before or after the table, NOT in a separate text box.\n"
            f"7. For any negative values in the source data that represent income or credits, treat them as positive values in the comparison\n"
            f"8. Use appropriate HTML classes for styling the table elements:\n"
            f"   - Use 'positive-change' class for positive changes\n"
            f"   - Use 'negative-change' class for negative changes\n"
            f"   - Use 'highlight' class for important metrics\n"
            f"9. DO NOT include ```html or any code block markers around the generated HTML table.\n\n"
            f"Original Question: {user_input}\n\n"
            f"Answer the question based on the financial context, adhering strictly to the formatting and interpretation rules above. If the information is not found, clearly state that.\nAnswer:"
        )
        response_object = self.llm.complete(prompt)
        final_answer = "Could not generate financial answer based on the provided context and instructions."
        if hasattr(response_object, 'text'): final_answer = response_object.text.strip()
        elif isinstance(response_object, str): final_answer = response_object.strip()

        if self.verbose: print(f"Finance LLM Synthesized Answer: {final_answer}")
        return final_answer

    def chat(self, user_input: str, current_request_history: List[Dict[str,str]] = None) -> str:
        if current_request_history is None: current_request_history = []

        history_str = self._format_history_for_prompt(current_request_history)
        thinking_step_log = self._think(user_input, history_str)
        
        refined_tool_query = self._get_contextual_tool_query(user_input, history_str)
        tool_result_text, source_identifiers = self._use_tool(refined_tool_query)
        final_llm_response_text = self._llm_answer(user_input, history_str, tool_result_text, source_identifiers, thinking_step_log)
        
        return final_llm_response_text

# --- Finance Service Class ---
class FinanceService:
    def __init__(self):
        if finance_query_engine is None:
            raise ValueError("Finance Query Engine is not initialized. Cannot create FinanceService.")
        if LLM is None:
            raise ValueError("LLM is not initialized. Cannot create FinanceService.")
        self.agent = ReActAgentFinance(
            query_engine=finance_query_engine,
            llm=LLM,
            tool_name=FINANCE_TOOL_NAME,
            tool_description=FINANCE_TOOL_DESCRIPTION,
            verbose=True # Set verbosity for the service agent
        )

    def process_query(self, query: str, history: List[Dict[str,str]] = None) -> str:
        """
        Process a query through the Finance service.
        """
        try:
            return self.agent.chat(query, current_request_history=history or [])
        except Exception as e:
            print(f"Error processing Finance query: {str(e)}")
            # Optionally, log the full traceback here for debugging
            import traceback
            traceback.print_exc()
            return f"Sorry, I encountered an error while processing your Finance query: {str(e)}"

# --- Flask App for Finance Service (Local instance for direct run if needed) ---
_app_finance_service_local = Flask(__name__)

_finance_agent_local_instance = None
if finance_query_engine and LLM:
    try:
        _finance_agent_local_instance = ReActAgentFinance(
            query_engine=finance_query_engine,
            llm=LLM,
            tool_name=FINANCE_TOOL_NAME,
            tool_description=FINANCE_TOOL_DESCRIPTION,
            verbose=True # Set verbosity for the local Flask app agent
        )
        print("Local Finance Agent instance for Flask app initialized.")
    except Exception as e:
        print(f"Error initializing local Finance Agent for Flask app: {e}. It will not be available.")
elif not finance_query_engine:
     print("Local Finance Agent instance for Flask app could not be initialized because Finance query engine failed to load.")
elif not LLM:
    print("Local Finance Agent instance for Flask app could not be initialized because LLM is not available.")


@_app_finance_service_local.route('/chat/finance', methods=['POST'])
def chat_finance_local():
    if not _finance_agent_local_instance:
        return jsonify({"error": "Finance Chatbot agent is not available due to initialization issues."}), 503
        
    data = request.json
    if not data:
        return jsonify({"error": "Request body must be JSON"}), 400

    user_input = data.get('user_input')
    request_history = data.get('history', [])

    if not user_input:
        return jsonify({"error": "user_input is required"}), 400

    try:
        response = _finance_agent_local_instance.chat(user_input, current_request_history=request_history)
        return jsonify({"response": response})
    except Exception as e:
        print(f"Error during chat_finance_local execution: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": f"An internal error occurred: {str(e)}"}), 500

if __name__ == '__main__':
    if _finance_agent_local_instance:
        print("Finance Service Ready: Running Flask app on port 5002 (finance_service.py direct run)")
        # Consider adding a check for LLM and finance_query_engine again before running
        _app_finance_service_local.run(host='0.0.0.0', port=5002, debug=False) # debug=False for production
    else:
        print("Finance Service (direct run) cannot start as the local agent is not initialized. Check logs for errors.")