import React, { useState, useRef, useEffect } from 'react';
import { Send, Mic, MicOff } from 'lucide-react';
import { Input } from './ui/input';
// Button component might not be needed if only the inline send button is used.
// If the send button is a <Button>, keep it. It's currently a <button>.
import ChatMessage from './ChatMessage';
import { Message } from '@/hooks/useChatState'; // Removed UploadedFile
import { cn } from '@/lib/utils';

interface FinancialsSectionProps {
  messages: Message[];
  onSubmit: (text: string) => void;
  setHasInteraction?: (value: boolean) => void;
  // Removed props related to file uploads:
  // uploadedFiles: UploadedFile[];
  // onFileUpload: (file: File) => void;
  // onFileRemove: (fileId: string) => void;
  // hasFirstMessageSent: boolean;
}

const FinancialsSection: React.FC<FinancialsSectionProps> = ({
  messages,
  onSubmit,
  setHasInteraction,
  // Removed destructured props for file uploads
}) => {
  const [financialDocument, setFinancialDocument] = useState('');
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  const [isListening, setIsListening] = useState(false);
  const [recognition, setRecognition] = useState<any>(null);
  // Removed fileInputRef as it's no longer needed

  useEffect(() => {
    if (messagesEndRef.current) {
      messagesEndRef.current.scrollIntoView({ behavior: "smooth" });
    }
  }, [messages]);

  useEffect(() => {
    // Initialize speech recognition
    if ('webkitSpeechRecognition' in window) {
      const SpeechRecognition = (window as any).webkitSpeechRecognition;
      const recognition = new SpeechRecognition();
      recognition.continuous = false;
      recognition.interimResults = true;
      recognition.lang = 'en-US';

      recognition.onresult = (event: any) => {
        const transcript = Array.from(event.results)
          .map((result: any) => result[0])
          .map((result: any) => result.transcript)
          .join('');
        setFinancialDocument(transcript);
        
        // Focus input and move cursor to end after state update
        setTimeout(() => {
          if (inputRef.current) {
            inputRef.current.focus();
            const length = inputRef.current.value.length;
            inputRef.current.setSelectionRange(length, length);
            inputRef.current.scrollLeft = inputRef.current.scrollWidth; // Explicitly scroll to end
          }
        }, 0);
      };

      recognition.onerror = (event: any) => {
        console.error('Speech recognition error:', event.error);
        setIsListening(false);
      };

      recognition.onend = () => {
        setIsListening(false);
      };

      setRecognition(recognition);
    }
  }, []);

  // Removed handleFileUpload and handleFileChange methods

  const handleDocumentChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setFinancialDocument(e.target.value);
  };

  // Removed formatFileSize, truncateFileName, and getFileIcon helper functions

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    
    // Submit if there's text
    if (financialDocument.trim()) {
      if (setHasInteraction) setHasInteraction(true);
      onSubmit(financialDocument);
      setFinancialDocument('');
    }
    // Removed logic for submitting based on uploadedFiles
  };

  const toggleListening = () => {
    if (!recognition) {
      alert('Speech recognition is not supported in your browser.');
      return;
    }

    if (isListening) {
      recognition.stop();
    } else {
      recognition.start();
      setIsListening(true);
    }
  };

  return (
    <div className="p-4 h-full flex flex-col">
      {/* The title can be changed if "Upload your documents here" is no longer appropriate */}
      {/* For now, keeping it as per "keeping rest of things same" */}
      <h2 className="text-xl font-bold text-center mb-6">How can I help with your financial queries?</h2>
      
      {messages.length > 0 ? (
        <div className="flex-1 overflow-y-auto space-y-3 mb-3">
          {messages.map(message => (
            <ChatMessage 
              key={message.id} 
              text={message.text} 
              isUser={message.isUser} 
            />
          ))}
          <div ref={messagesEndRef} />
        </div>
      ) : (
        <div className="flex-1"></div> // This ensures content above is pushed up
      )}
      
      <form onSubmit={handleSubmit} className="mt-auto">
        {/* The main div for input is now simpler */}
        <div className="flex flex-col gap-3"> 
          {/* Removed the section that displayed uploaded files */}
          
          <div className="relative">
            <Input
              ref={inputRef}
              value={financialDocument}
              onChange={handleDocumentChange}
              // Updated placeholder
              placeholder="Ask a question..." 
              className="py-6 pr-24 pl-4 text-base" // Ensure padding accommodates text size and send button
            />
            <div className="absolute right-2 top-1/2 transform -translate-y-1/2 flex gap-2">
              <button 
                type="button"
                onClick={toggleListening}
                className={cn(
                  "w-9 h-9 rounded-md flex items-center justify-center transition-all duration-200",
                  isListening 
                    ? 'bg-red-500 hover:bg-red-600' 
                    : 'bg-gradient-to-r from-[#2a427a] to-[#1a2e5b] hover:from-[#1a2e5b] hover:to-[#2a427a]'
                )}
              >
                {isListening ? (
                  <MicOff className="h-4 w-4 text-white" />
                ) : (
                  <Mic className="h-4 w-4 text-white" />
                )}
              </button>
              <button
                type="submit"
                className={cn(
                  "w-9 h-9 rounded-md flex items-center justify-center transition-all duration-200",
                  "bg-gradient-to-r from-[#2a427a] to-[#1a2e5b] hover:from-[#1a2e5b] hover:to-[#2a427a]"
                )}
              >
                <Send className="h-4 w-4 text-white" />
              </button>
            </div>
          </div>
          
          {/* Removed the "Upload File" and "Submit" buttons and the !hasFirstMessageSent condition */}
        </div>
      </form>
    </div>
  );
};

export default FinancialsSection;