import React, { useState, useEffect, useRef } from 'react';
import { Send, Mic, MicOff } from 'lucide-react';
import { useIsMobile } from '@/hooks/use-mobile';

interface ChatInputProps {
  onSendMessage: (message: string) => void;
}

const ChatInput = ({
  onSendMessage
}: ChatInputProps) => {
  const [inputText, setInputText] = useState('');
  const [isListening, setIsListening] = useState(false);
  const [recognition, setRecognition] = useState<any>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  const isMobile = useIsMobile();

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
        setInputText(transcript);
        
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

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const trimmedText = inputText.trim();
    if (trimmedText) {
      onSendMessage(trimmedText);
      setInputText('');
    }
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
    <div className="px-4 pt-2 pb-4">
      <form onSubmit={handleSubmit} className="relative">
        <input 
          ref={inputRef}
          type="text" 
          value={inputText} 
          onChange={e => setInputText(e.target.value)} 
          placeholder="Ask me anything..." 
          className="w-full p-3 pr-24 border border-gray-200 rounded-full focus:outline-none focus:ring-2 focus:ring-[#1a2e5b] focus:border-transparent"
        />
        <div className="absolute right-2 top-1/2 transform -translate-y-1/2 flex gap-2">
          <button 
            type="button"
            onClick={toggleListening}
            className={`w-8 h-8 rounded-full flex items-center justify-center transition-all duration-200 ${
              isListening 
                ? 'bg-red-500 hover:bg-red-600' 
                : 'bg-gradient-to-r from-[#2a427a] to-[#1a2e5b] hover:from-[#1a2e5b] hover:to-[#2a427a]'
            }`}
          >
            {isListening ? (
              <MicOff className="h-4 w-4 text-white" />
            ) : (
              <Mic className="h-4 w-4 text-white" />
            )}
          </button>
          <button 
            type="submit" 
            className="bg-gradient-to-r from-[#2a427a] to-[#1a2e5b] hover:from-[#1a2e5b] hover:to-[#2a427a] w-8 h-8 rounded-full flex items-center justify-center transition-all duration-200"
          >
            <Send className="h-4 w-4 text-white" />
          </button>
        </div>
      </form>
      <div className={`text-[9px] text-gray-400 mt-2 leading-tight px-1 ${isMobile ? "mb-2" : ""}`}>
        This is an experimental AI Powered Chatbot which uses a trained language model. 
        It may produce inaccurate or misleading responses. Use at your own discretion.
      </div>
    </div>
  );
};

export default ChatInput;
