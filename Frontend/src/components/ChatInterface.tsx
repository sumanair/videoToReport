import { useState, useRef, useEffect } from 'react';
import ReactMarkdown from 'react-markdown';
import { api, ChatMessage, Persona } from '@/lib/api';
import { PersonaSelector } from './PersonaSelector';
import { Button } from '@/components/ui/button';
import { Textarea } from '@/components/ui/textarea';
import { Send, Loader2, User, Bot, Sparkles, Trash2 } from 'lucide-react';
import { cn } from '@/lib/utils';

interface ChatInterfaceProps {
  selectedIds: number[];
  personas: Persona[];
  personasLoading: boolean;
  selectedPersonaId: number | null;
  onPersonaSelect: (id: number | null) => void;
  onManagePersonas: () => void;
}

export function ChatInterface({ 
  selectedIds,
  personas,
  personasLoading,
  selectedPersonaId,
  onPersonaSelect,
  onManagePersonas,
}: ChatInterfaceProps) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [streamingIndex, setStreamingIndex] = useState<number | null>(null);
  const scrollContainerRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  const selectedPersona = personas.find(p => p.id === selectedPersonaId);

  const scrollToBottom = () => {
    // Use multiple attempts to ensure scrolling works
    requestAnimationFrame(() => {
      if (scrollContainerRef.current) {
        scrollContainerRef.current.scrollTop = scrollContainerRef.current.scrollHeight;
      }
      // Double-check after a tiny delay
      setTimeout(() => {
        if (scrollContainerRef.current) {
          scrollContainerRef.current.scrollTop = scrollContainerRef.current.scrollHeight;
        }
      }, 10);
    });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleSubmit = async (e?: React.FormEvent) => {
    e?.preventDefault();
    if (!input.trim() || loading || selectedIds.length === 0) return;

    const userMessage: ChatMessage = { role: 'user', content: input.trim() };
    const currentMessages = [...messages];
    const newAssistantIndex = currentMessages.length + 1; // +1 for user message
    
    setMessages([...currentMessages, userMessage, { role: 'assistant', content: '' }]);
    setInput('');
    setLoading(true);
    setStreamingIndex(newAssistantIndex);

    try {
      let fullContent = '';
      
      const stream = api.streamChatMessage({
        video_ids: selectedIds,
        message: userMessage.content,
        persona_id: selectedPersonaId,
        conversation_history: currentMessages,
      });
      
      for await (const chunk of stream) {
        fullContent += chunk;
        setMessages(prev => {
          const updated = [...prev];
          if (updated[newAssistantIndex]) {
            updated[newAssistantIndex] = { role: 'assistant', content: fullContent };
          }
          return updated;
        });
        // Small delay for a more natural typing effect
        await new Promise(resolve => setTimeout(resolve, 30));
        // Scroll to bottom after DOM update
        scrollToBottom();
      }
    } catch (err) {
      console.error('Streaming error:', err);
      setMessages(prev => {
        const updated = [...prev];
        if (updated[newAssistantIndex]) {
          updated[newAssistantIndex] = { 
            role: 'assistant', 
            content: 'Sorry, I encountered an error. Please try again.' 
          };
        }
        return updated;
      });
    } finally {
      setLoading(false);
      setStreamingIndex(null);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  return (
    <div className="flex flex-col h-full">
      {/* Persona Selector & Clear Chat */}
      <div className="pb-4 border-b border-border mb-4">
        <div className="flex items-center justify-between gap-2">
          <div className="flex-1">
            <PersonaSelector
              personas={personas}
              selectedId={selectedPersonaId}
              onSelect={onPersonaSelect}
              onManageClick={onManagePersonas}
              loading={personasLoading}
            />
          </div>
          {messages.length > 0 && (
            <Button
              variant="outline"
              size="sm"
              onClick={() => setMessages([])}
              className="text-muted-foreground hover:text-destructive"
            >
              <Trash2 className="w-4 h-4 mr-1" />
              Clear Chat
            </Button>
          )}
        </div>
        {selectedPersona && (
          <p className="text-xs text-muted-foreground mt-2 line-clamp-2">
            {selectedPersona.prompt_text.slice(0, 150)}...
          </p>
        )}
      </div>

      {/* Messages */}
      <div ref={scrollContainerRef} className="flex-1 overflow-y-auto pr-4">
        {messages.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-full min-h-[300px] text-center">
            <div className="w-16 h-16 rounded-2xl bg-primary/10 flex items-center justify-center mb-4">
              <Sparkles className="w-8 h-8 text-primary" />
            </div>
            <h3 className="text-xl font-semibold text-foreground mb-2">
              Start a conversation
            </h3>
            <p className="text-muted-foreground max-w-md mb-2">
              Ask questions about your selected videos.
              {selectedPersona && (
                <span className="block mt-1 text-primary">
                  Using persona: {selectedPersona.name}
                </span>
              )}
            </p>
            <div className="mt-4 flex flex-wrap gap-2 justify-center max-w-lg">
              {[
                'What are the main topics discussed?',
                'Summarize the key points',
                'What conclusions were made?',
              ].map((suggestion) => (
                <Button
                  key={suggestion}
                  variant="outline"
                  size="sm"
                  onClick={() => setInput(suggestion)}
                  className="text-xs"
                >
                  {suggestion}
                </Button>
              ))}
            </div>
          </div>
        ) : (
          <div className="space-y-4 py-4">
            {messages.map((message, index) => {
              const isStreaming = streamingIndex === index && loading;
              const showThinking = isStreaming && !message.content;
              
              return (
                <div
                  key={index}
                  className={cn(
                    'flex gap-3 animate-fade-in',
                    message.role === 'user' && 'flex-row-reverse'
                  )}
                >
                  <div className={cn(
                    'w-8 h-8 rounded-lg flex items-center justify-center shrink-0',
                    message.role === 'user' 
                      ? 'bg-primary text-primary-foreground' 
                      : 'bg-secondary text-secondary-foreground'
                  )}>
                    {message.role === 'user' ? (
                      <User className="w-4 h-4" />
                    ) : (
                      <Bot className="w-4 h-4" />
                    )}
                  </div>
                  
                  <div className={cn(
                    'max-w-[80%] rounded-xl px-4 py-3',
                    message.role === 'user' 
                      ? 'bg-primary text-primary-foreground'
                      : 'bg-card border border-border'
                  )}>
                    {message.role === 'user' ? (
                      <p className="text-sm whitespace-pre-wrap">{message.content}</p>
                    ) : showThinking ? (
                      <div className="flex items-center gap-2">
                        <Loader2 className="w-4 h-4 animate-spin text-primary" />
                        <span className="text-sm text-muted-foreground">Thinking...</span>
                      </div>
                    ) : (
                      <div className="text-sm prose prose-sm dark:prose-invert max-w-none">
                        <ReactMarkdown
                          components={{
                            p: ({ children }) => <p className="mb-2 last:mb-0">{children}</p>,
                            ul: ({ children }) => <ul className="list-disc list-inside mb-2 space-y-1">{children}</ul>,
                            ol: ({ children }) => <ol className="list-decimal list-inside mb-2 space-y-1">{children}</ol>,
                            li: ({ children }) => <li className="ml-4">{children}</li>,
                            h1: ({ children }) => <h1 className="text-lg font-bold mb-2 mt-4 first:mt-0">{children}</h1>,
                            h2: ({ children }) => <h2 className="text-base font-semibold mb-2 mt-3 first:mt-0">{children}</h2>,
                            h3: ({ children }) => <h3 className="text-sm font-semibold mb-1 mt-2 first:mt-0">{children}</h3>,
                            strong: ({ children }) => <strong className="font-semibold">{children}</strong>,
                            em: ({ children }) => <em className="italic">{children}</em>,
                            code: ({ children }) => <code className="bg-muted px-1 py-0.5 rounded text-xs font-mono">{children}</code>,
                            blockquote: ({ children }) => <blockquote className="border-l-4 border-muted-foreground pl-4 italic my-2">{children}</blockquote>,
                          }}
                        >
                          {message.content}
                        </ReactMarkdown>
                        {isStreaming && (
                          <span className="inline-block w-2 h-4 bg-primary/50 animate-pulse ml-1" />
                        )}
                      </div>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Input */}
      <form onSubmit={handleSubmit} className="pt-4 border-t border-border mt-4">
        <div className="flex gap-2">
          <Textarea
            ref={textareaRef}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Ask a question about your videos..."
            disabled={loading || selectedIds.length === 0}
            className="min-h-[52px] max-h-[200px] resize-none bg-secondary/50 border-border focus-visible:ring-primary"
            rows={1}
          />
          <Button
            type="submit"
            disabled={!input.trim() || loading || selectedIds.length === 0}
            className="h-[52px] w-[52px] bg-primary text-primary-foreground hover:bg-primary/90"
          >
            {loading ? (
              <Loader2 className="w-5 h-5 animate-spin" />
            ) : (
              <Send className="w-5 h-5" />
            )}
          </Button>
        </div>
        <p className="text-xs text-muted-foreground mt-2 text-center">
          Press Enter to send, Shift+Enter for new line
        </p>
      </form>
    </div>
  );
}
