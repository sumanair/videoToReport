import { useState, useRef } from 'react';
import ReactMarkdown from 'react-markdown';
import { api } from '@/lib/api';
import { Button } from '@/components/ui/button';
import { FileText, Loader2, Sparkles, Copy, Check } from 'lucide-react';

interface SummaryViewProps {
  selectedIds: number[];
}

export function SummaryView({ selectedIds }: SummaryViewProps) {
  const [summary, setSummary] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);
  const scrollContainerRef = useRef<HTMLDivElement>(null);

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

  const generateSummary = async () => {
    if (selectedIds.length === 0) return;
    
    setLoading(true);
    setError(null);
    setSummary(''); // Reset summary for streaming

    try {
      let fullSummary = '';
      
      for await (const chunk of api.streamSummarize(selectedIds)) {
        fullSummary += chunk;
        setSummary(fullSummary);
        // Small delay for a more natural typing effect
        await new Promise(resolve => setTimeout(resolve, 30));
        // Scroll to bottom after DOM update
        scrollToBottom();
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to generate summary');
    } finally {
      setLoading(false);
    }
  };

  const copyToClipboard = async () => {
    if (!summary) return;
    await navigator.clipboard.writeText(summary);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  if (!summary && !loading) {
    return (
      <div className="glass rounded-xl p-6 text-center">
        <div className="w-12 h-12 rounded-full bg-primary/10 flex items-center justify-center mx-auto mb-4">
          <FileText className="w-6 h-6 text-primary" />
        </div>
        <h3 className="font-semibold text-foreground mb-2">Generate Summary</h3>
        <p className="text-sm text-muted-foreground mb-4">
          Get an AI-generated summary of your selected videos
        </p>
        <Button
          onClick={generateSummary}
          disabled={selectedIds.length === 0}
          className="bg-primary text-primary-foreground hover:bg-primary/90"
        >
          <Sparkles className="w-4 h-4 mr-2" />
          Generate Summary
        </Button>
        {error && (
          <p className="text-sm text-destructive mt-3">{error}</p>
        )}
      </div>
    );
  }

  // Show loading state only when there's no streaming content yet
  if (loading && !summary) {
    return (
      <div className="glass rounded-xl p-6 text-center">
        <Loader2 className="w-8 h-8 animate-spin text-primary mx-auto mb-4" />
        <p className="text-muted-foreground">Generating summary...</p>
      </div>
    );
  }

  return (
    <div className="glass rounded-xl overflow-hidden">
      <div className="flex items-center justify-between p-4 border-b border-border">
        <div className="flex items-center gap-2">
          <FileText className="w-5 h-5 text-primary" />
          <h3 className="font-semibold text-foreground">Summary</h3>
          {loading && (
            <Loader2 className="w-4 h-4 animate-spin text-primary" />
          )}
        </div>
        <div className="flex gap-2">
          <Button
            variant="ghost"
            size="sm"
            onClick={copyToClipboard}
            disabled={loading || !summary}
            className="text-muted-foreground hover:text-foreground"
          >
            {copied ? (
              <Check className="w-4 h-4 mr-1 text-success" />
            ) : (
              <Copy className="w-4 h-4 mr-1" />
            )}
            {copied ? 'Copied!' : 'Copy'}
          </Button>
          <Button
            variant="outline"
            size="sm"
            onClick={generateSummary}
            disabled={loading}
          >
            {loading ? (
              <Loader2 className="w-4 h-4 mr-1 animate-spin" />
            ) : (
              <Sparkles className="w-4 h-4 mr-1" />
            )}
            {loading ? 'Generating...' : 'Regenerate'}
          </Button>
        </div>
      </div>
      <div ref={scrollContainerRef} className="h-[200px] overflow-y-auto">
        <div className="p-4">
          <div className="text-sm prose prose-sm dark:prose-invert max-w-none">
            <ReactMarkdown
              components={{
                p: ({ children }) => <p className="mb-2 last:mb-0 text-foreground">{children}</p>,
                ul: ({ children }) => <ul className="list-disc list-inside mb-2 space-y-1 text-foreground">{children}</ul>,
                ol: ({ children }) => <ol className="list-decimal list-inside mb-2 space-y-1 text-foreground">{children}</ol>,
                li: ({ children }) => <li className="ml-4 text-foreground">{children}</li>,
                h1: ({ children }) => <h1 className="text-lg font-bold mb-2 mt-4 first:mt-0 text-foreground">{children}</h1>,
                h2: ({ children }) => <h2 className="text-base font-semibold mb-2 mt-3 first:mt-0 text-foreground">{children}</h2>,
                h3: ({ children }) => <h3 className="text-sm font-semibold mb-1 mt-2 first:mt-0 text-foreground">{children}</h3>,
                strong: ({ children }) => <strong className="font-semibold text-foreground">{children}</strong>,
                em: ({ children }) => <em className="italic text-foreground">{children}</em>,
                code: ({ children }) => <code className="bg-muted px-1 py-0.5 rounded text-xs font-mono text-foreground">{children}</code>,
                blockquote: ({ children }) => <blockquote className="border-l-4 border-muted-foreground pl-4 italic my-2 text-foreground">{children}</blockquote>,
                hr: () => <hr className="my-4 border-border" />,
              }}
            >
              {summary}
            </ReactMarkdown>
          </div>
        </div>
      </div>
    </div>
  );
}
