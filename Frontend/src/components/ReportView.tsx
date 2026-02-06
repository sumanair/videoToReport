import { useState } from 'react';
import ReactMarkdown from 'react-markdown';
import { api } from '@/lib/api';
import { Button } from '@/components/ui/button';
import { FileText, Loader2, Sparkles, Copy, Check } from 'lucide-react';
import { Switch } from '@/components/ui/switch';

interface ReportViewProps {
  selectedIds: number[];
  onReportGenerated?: () => void;
}

export function ReportView({ selectedIds, onReportGenerated }: ReportViewProps) {
  const [report, setReport] = useState<string | null>(null);
  const [reportHtml, setReportHtml] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);
  const [status, setStatus] = useState<string | null>(null);
  const [imageDensity, setImageDensity] = useState<'none' | 'low' | 'medium' | 'high'>('medium');
  const [textDetail, setTextDetail] = useState<'summary' | 'brief' | 'detailed' | 'full'>('summary');
  const [saveEnabled, setSaveEnabled] = useState(true);

  const resetReport = () => {
    setReport(null);
    setReportHtml(null);
    setError(null);
    setStatus(null);
    setCopied(false);
    setImageDensity('medium');
    setTextDetail('summary');
    setSaveEnabled(true);
  };

  const mergeSummaryIntoHtml = (summary: string, html: string) => {
    if (!html) return html;
    const summaryHtml = `<section><h1>Summary</h1><p>${summary.replace(/\n/g, '<br/>')}</p><hr/></section>`;
    if (html.includes('<body')) {
      return html.replace(/<body[^>]*>/i, (match) => `${match}${summaryHtml}`);
    }
    return `${summaryHtml}${html}`;
  };

  const generateReport = async () => {
    if (selectedIds.length !== 1) return;

    setLoading(true);
    setError(null);
    setReport('');
    const summaryDetail = textDetail === 'brief' ? 'low' : textDetail === 'detailed' ? 'high' : 'medium';
    const wantsImages = imageDensity !== 'none';
    const wantsFullTranscript = textDetail === 'full';
    setStatus(wantsImages ? 'Analyzing transitions...' : wantsFullTranscript ? 'Loading transcript...' : 'Generating summary...');

    const videoId = selectedIds[0];
    try {
      if (wantsFullTranscript) {
        const video = await api.getVideo(videoId);
        const transcript = video.transcription_text || '';
        const transcriptTitle = video.title || 'Transcript';
        const transcriptBlock = `# ${transcriptTitle}\n\n${transcript}\n\n`;

        if (!wantsImages) {
          const markdown = transcriptBlock.trim();
          const html = `<!doctype html><html><head><meta charset="utf-8"><title>${transcriptTitle}</title></head><body>${transcript.replace(/\n/g, '<br/>')}</body></html>`;
          setReport(markdown);
          setReportHtml(html);
          if (saveEnabled) {
            await api.saveReport(videoId, markdown, html, imageDensity, 'transcript');
          }
        } else {
          await api.generateTransitions(videoId, imageDensity);
          setStatus('Generating screenshots...');
          await api.generateTransitionScreenshots(videoId);
          setStatus('Building report...');
          const markdown = await api.getReportFromSource(videoId, 'transitions');
          const merged = `${transcriptBlock}${markdown}`;
          setReport(merged);
          const html = await api.getReportHtmlFromSource(videoId, 'transitions');
          const mergedHtml = mergeSummaryIntoHtml(transcript, html);
          setReportHtml(mergedHtml);
          if (saveEnabled && mergedHtml && merged) {
            await api.saveReport(videoId, merged, mergedHtml, imageDensity, 'transcript');
          }
        }
      } else {
        const summary = await api.summarize({ video_ids: [videoId], detail: summaryDetail });
        const summaryBlock = `# Summary\n\n${summary}\n\n`;

        if (!wantsImages) {
          const markdown = summaryBlock;
          const html = `<!doctype html><html><head><meta charset="utf-8"><title>Report</title></head><body>${summary.replace(/\n/g, '<br/>')}</body></html>`;
          setReport(markdown);
          setReportHtml(html);
          if (saveEnabled) {
            await api.saveReport(videoId, markdown, html, imageDensity, textDetail);
          }
        } else {
          await api.generateTransitions(videoId, imageDensity);
          setStatus('Generating screenshots...');
          await api.generateTransitionScreenshots(videoId);
          setStatus('Building report...');
          const markdown = await api.getReportFromSource(videoId, 'transitions');
          const merged = `${summaryBlock}${markdown}`;
          setReport(merged);
          const html = await api.getReportHtmlFromSource(videoId, 'transitions');
          const mergedHtml = mergeSummaryIntoHtml(summary, html);
          setReportHtml(mergedHtml);
          if (saveEnabled && mergedHtml && merged) {
            await api.saveReport(videoId, merged, mergedHtml, imageDensity, textDetail);
          }
        }
      }
      onReportGenerated?.();
      setStatus(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to generate report');
      setStatus(null);
    } finally {
      setLoading(false);
    }
  };

  const downloadHtml = async () => {
    if (selectedIds.length !== 1) return;
    const videoId = selectedIds[0];
    const html = reportHtml || await api.getReportHtmlFromSource(videoId, 'transitions');
    const blob = new Blob([html], { type: 'text/html' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `video-${videoId}-report.html`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const copyToClipboard = async () => {
    if (!report) return;
    await navigator.clipboard.writeText(report);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  if (!report && !loading) {
    return (
      <div className="glass rounded-xl p-6 text-center">
        <div className="w-12 h-12 rounded-full bg-primary/10 flex items-center justify-center mx-auto mb-4">
          <FileText className="w-6 h-6 text-primary" />
        </div>
        <h3 className="font-semibold text-foreground mb-2">Generate Report</h3>
        <p className="text-sm text-muted-foreground mb-4">
          Create a report with summaries and screenshots
        </p>
        <Button
          onClick={generateReport}
          disabled={selectedIds.length !== 1}
          className="bg-primary text-primary-foreground hover:bg-primary/90"
        >
          <Sparkles className="w-4 h-4 mr-2" />
          Generate Report
        </Button>
        <div className="mt-3 text-xs text-muted-foreground">
          Image density:
          <div className="mt-2 flex flex-wrap items-center justify-center gap-2">
            {(['none', 'low', 'medium', 'high'] as const).map((level) => (
              <Button
                key={level}
                variant={imageDensity === level ? 'default' : 'outline'}
                size="sm"
                onClick={() => setImageDensity(level)}
              >
                {level === 'none' ? 'No images' : level}
              </Button>
            ))}
          </div>
          <div className="mt-4 text-xs text-muted-foreground">
            Report text:
            <div className="mt-2 flex flex-wrap items-center justify-center gap-2">
              {(['summary', 'brief', 'detailed', 'full'] as const).map((level) => (
                <Button
                  key={level}
                  variant={textDetail === level ? 'default' : 'outline'}
                  size="sm"
                  onClick={() => setTextDetail(level)}
                >
                  {level === 'summary' ? 'Standard' : level === 'brief' ? 'Short' : level === 'detailed' ? 'Detailed' : 'Full transcript'}
                </Button>
              ))}
            </div>
          </div>
          <div className="mt-4 flex items-center justify-center gap-3 text-xs">
            <Switch checked={saveEnabled} onCheckedChange={setSaveEnabled} />
            <span>Save report</span>
          </div>
        </div>
        {selectedIds.length !== 1 && (
          <p className="text-xs text-muted-foreground mt-2">
            Select exactly one video to generate a report
          </p>
        )}
        {error && (
          <p className="text-sm text-destructive mt-3">{error}</p>
        )}
      </div>
    );
  }

  if (loading && !report) {
    return (
      <div className="glass rounded-xl p-6 text-center">
        <Loader2 className="w-8 h-8 animate-spin text-primary mx-auto mb-4" />
        <p className="text-muted-foreground">{status || 'Generating report...'}</p>
      </div>
    );
  }

  return (
    <div className="glass rounded-xl overflow-hidden">
      <div className="flex items-center justify-between p-4 border-b border-border">
        <div className="flex items-center gap-2">
          <FileText className="w-5 h-5 text-primary" />
          <h3 className="font-semibold text-foreground">Report</h3>
          {loading && (
            <Loader2 className="w-4 h-4 animate-spin text-primary" />
          )}
        </div>
        <div className="flex flex-wrap gap-3">
          <Button
            variant="ghost"
            size="sm"
            onClick={resetReport}
            disabled={loading}
            className="text-muted-foreground hover:text-foreground"
          >
            Reset
          </Button>
          <Button
            variant="ghost"
            size="sm"
            onClick={copyToClipboard}
            disabled={loading || !report}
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
            onClick={generateReport}
            disabled={loading}
          >
            {loading ? (
              <Loader2 className="w-4 h-4 mr-1 animate-spin" />
            ) : (
              <Sparkles className="w-4 h-4 mr-1" />
            )}
            {loading ? 'Generating...' : 'Regenerate'}
          </Button>
          <Button
            variant="outline"
            size="sm"
            onClick={downloadHtml}
            disabled={loading || !report}
          >
            Download HTML
          </Button>
        </div>
      </div>
      <div className="max-h-[240px] overflow-y-auto">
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
                img: ({ ...props }) => <img className="rounded-lg border border-border my-2 max-w-full" {...props} />,
              }}
            >
              {report || ''}
            </ReactMarkdown>
          </div>
        </div>
      </div>
    </div>
  );
}
