import React from 'react';
import { cn } from '@/lib/utils';
import ReactMarkdown from 'react-markdown';

interface TableData {
  [key: string]: any;
}

interface ChatMessageProps {
  text: string | { type: 'text' | 'table'; content: string | TableData[] };
  isUser: boolean;
}

const ChatMessage = ({ text, isUser }: ChatMessageProps) => {
  return (
    <div
      className={cn(
        "flex",
        isUser ? "justify-end" : "justify-start"
      )}
    >
      <div
        className={cn(
          "max-w-[80%] rounded-xl py-2 px-4",
          isUser
            ? "bg-gradient-to-r from-[#2a427a] to-[#1a2e5b] text-white"
            : "bg-gradient-to-r from-[#2a427a] to-[#1a2e5b] text-white opacity-100"
        )}
      >
        {/* Apply text alignment and whitespace classes to a wrapper div */}
        <div className={cn(isUser ? "text-left" : "text-left", "whitespace-normal")}>
          {/* Conditionally render animated dots for "Thinking..." message */}
          {typeof text === 'string' && text.trim() === 'Thinking...' && !isUser ? (
            <span className="typing-dots">Thinking</span> 
          ) : typeof text === 'object' && text.type === 'table' && Array.isArray(text.content) ? (
            <table className="table-auto border-collapse border border-gray-400">
              <thead>
                <tr>
                  {/* Render table headers */}
                  {text.content.length > 0 && Object.keys(text.content[0]).map(header => (
                    <th key={header} className="border border-gray-400 px-4 py-2">{header}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {/* Render table rows */}
                {text.content.map((row, rowIndex) => (
                  <tr key={rowIndex}>
                    {Object.values(row).map((cell, cellIndex) => (
                      <td key={cellIndex} className="border border-gray-400 px-4 py-2">{String(cell)}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          ) : typeof text === 'string' && text.includes('<table') ? (
            (() => {
              const tableStart = text.indexOf('<table');
              const tableEnd = text.indexOf('</table>');
              let preText = '';
              let tableHtml = '';
              if (tableStart !== -1 && tableEnd !== -1) {
                preText = text.slice(0, tableStart).trim();
                tableHtml = text.slice(tableStart, tableEnd + 8);
              } else if (tableStart !== -1) {
                preText = text.slice(0, tableStart).trim();
                tableHtml = text.slice(tableStart);
              }
              return (
                <div className="center-table-container" style={{ flexDirection: 'column', alignItems: 'center' }}>
                  {preText && (
                    <div style={{ marginBottom: '0.5em', color: '#fff', fontSize: '0.98em', textAlign: 'left' }}>
                      {preText}
                    </div>
                  )}
                  <div
                    dangerouslySetInnerHTML={{
                      __html: decoratePercentagesWithArrows(tableHtml)
                    }}
                  />
                </div>
              );
            })()
          ) : (
            <ReactMarkdown>
              {typeof text === 'string' ? text.trim() : text.content.toString().trim()}
            </ReactMarkdown>
          )}
        </div>
      </div>
    </div>
  );
};

// Helper function to decorate percentage changes with colored arrows
function decoratePercentagesWithArrows(html: string): string {
  // Remove brackets around percentages and add triangle after the value
  // This regex matches (optional brackets) and a signed percentage
  return html.replace(/\(?([+-]?\d+\.?\d*)%\)?/g, (match, p1) => {
    const value = parseFloat(p1);
    if (isNaN(value)) return match;
    if (value < 0) {
      return `<span class='negative-change' style='color:red;font-weight:bold;'>${Math.abs(value)}% &#9660;</span>`; // ▼
    } else {
      return `<span class='positive-change' style='color:limegreen;font-weight:bold;'>${Math.abs(value)}% &#9650;</span>`; // ▲
    }
  });
}

export default ChatMessage;