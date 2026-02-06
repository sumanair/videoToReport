import { useState } from 'react';
import { API_BASE_URL, Video } from '@/lib/api';
import { Checkbox } from '@/components/ui/checkbox';
import { Button } from '@/components/ui/button';
import { cn } from '@/lib/utils';
import { Video as VideoIcon, Youtube, Loader2, CheckCircle2, XCircle, Trash2 } from 'lucide-react';
import { formatDistanceToNow } from 'date-fns';

interface VideoItemProps {
  video: Video;
  isSelected: boolean;
  onToggle: (id: number) => void;
  onDelete?: (id: number) => Promise<void>;
  reportDensity?: 'none' | 'low' | 'medium' | 'high' | 'all';
}

const statusConfig = {
  pending: {
    icon: Loader2,
    className: 'text-muted-foreground',
    label: 'Pending',
  },
  processing: {
    icon: Loader2,
    className: 'text-warning animate-spin-slow',
    label: 'Processing',
  },
  completed: {
    icon: CheckCircle2,
    className: 'text-success',
    label: 'Completed',
  },
  error: {
    icon: XCircle,
    className: 'text-destructive',
    label: 'Error',
  },
};

export function VideoItem({ video, isSelected, onToggle, onDelete, reportDensity }: VideoItemProps) {
  const [deleting, setDeleting] = useState(false);
  const status = statusConfig[video.status];
  const StatusIcon = status.icon;
  const isDisabled = video.status !== 'completed';
  const showProgressSteps = true;
  const blobUploadsEnabled = (import.meta.env.VITE_BLOB_UPLOADS_ENABLED ?? import.meta.env.VITE_COS_UPLOADS_ENABLED) !== 'false';
  const includeStorageStep = blobUploadsEnabled && !video.youtube_url;

  const toUploadsUrl = (path?: string) => {
    if (!path) return null;
    if (path.startsWith('http://') || path.startsWith('https://')) return path;
    const normalized = path.replace(/^\.?\//, '');
    const rel = normalized.startsWith('uploads/') ? normalized : `uploads/${normalized}`;
    return `${API_BASE_URL}/${rel}`;
  };

  const hasTranscript = video.has_transcript ?? Boolean(video.transcription_text || video.transcription_storage_url);
  const hasTimestamps = video.has_timestamps ?? Boolean(video.transcription_timestamps);
  const hasSpeakers = video.has_speakers ?? Boolean(video.transcription_speaker_labels);

  const videoLink = video.block_storage_url || toUploadsUrl(video.file_path || undefined);
  const audioLink = video.audio_storage_url || toUploadsUrl(video.audio_path || undefined);
  const transcriptLink = video.transcription_storage_url || (hasTranscript ? `${API_BASE_URL}/api/videos/${video.id}/transcript` : null);

  const formatDuration = (seconds: number) => {
    const s = Math.max(0, Math.floor(seconds));
    const h = Math.floor(s / 3600);
    const m = Math.floor((s % 3600) / 60);
    const sec = s % 60;
    if (h > 0) return `${h}h ${m}m ${sec}s`;
    if (m > 0) return `${m}m ${sec}s`;
    return `${sec}s`;
  };

  const processingElapsed = () => {
    if (video.processing_duration_seconds != null) {
      return formatDuration(video.processing_duration_seconds);
    }
    if (video.processing_started_at) {
      const start = new Date(video.processing_started_at).getTime();
      const end = video.processing_completed_at ? new Date(video.processing_completed_at).getTime() : Date.now();
      return formatDuration((end - start) / 1000);
    }
    return null;
  };
  const elapsedLabel = processingElapsed();

  const steps = [
    { key: 'uploaded', label: 'Upload complete', done: true },
    ...(includeStorageStep ? [{ key: 'stored', label: 'Saved to storage', done: Boolean(video.block_storage_url) }] : []),
    { key: 'audio', label: 'Audio extraction', done: Boolean(video.audio_storage_url || video.audio_path) },
    { key: 'transcription', label: 'Transcription', done: hasTranscript },
  ];

  const handleDelete = async (e: React.MouseEvent) => {
    e.stopPropagation();
    if (!onDelete || deleting) return;
    
    if (confirm('Are you sure you want to delete this video?')) {
      setDeleting(true);
      try {
        await onDelete(video.id);
      } catch (err) {
        console.error('Failed to delete video:', err);
      } finally {
        setDeleting(false);
      }
    }
  };

  return (
    <div
      onClick={() => !isDisabled && onToggle(video.id)}
      className={cn(
        'group relative p-3 rounded-lg cursor-pointer transition-all duration-200',
        'hover:bg-sidebar-accent/50',
        isSelected && 'bg-sidebar-accent border border-primary/30',
        isDisabled && 'opacity-60 cursor-not-allowed'
      )}
    >
      <div className="flex items-start gap-2">
      <Checkbox
        checked={isSelected}
        disabled={isDisabled}
        onCheckedChange={() => onToggle(video.id)}
          className="mt-0.5 border-muted-foreground/50 data-[state=checked]:bg-primary data-[state=checked]:border-primary shrink-0"
        onClick={(e) => e.stopPropagation()}
      />
      
        <div className="flex-1 min-w-0 pr-6">
          <div className="flex items-start gap-1.5 mb-1">
          {video.youtube_url ? (
              <Youtube className="w-4 h-4 text-destructive shrink-0 mt-0.5" />
          ) : (
              <VideoIcon className="w-4 h-4 text-primary shrink-0 mt-0.5" />
          )}
            <span className="text-sm font-medium text-foreground break-words leading-tight">
              {video.title || video.filename || 'Untitled Video'}
          </span>
        </div>
        
          <div className="flex items-center gap-2 text-xs text-muted-foreground ml-5">
            <StatusIcon className={cn('w-3 h-3 shrink-0', status.className)} />
          <span>{status.label}</span>
          <span className="text-muted-foreground/50">•</span>
            <span className="truncate">{formatDistanceToNow(new Date(video.created_at), { addSuffix: true })}</span>
            {elapsedLabel && (
              <>
                <span className="text-muted-foreground/50">•</span>
                <span>{elapsedLabel}</span>
              </>
            )}
          </div>
          {reportDensity && (
            <div className="flex items-center gap-2 text-[11px] text-muted-foreground ml-5 mt-1">
              <span className="px-2 py-0.5 rounded-full border border-border">
                images: {reportDensity}
              </span>
              {video.report_source && (
                <span className="px-2 py-0.5 rounded-full border border-border">
                  text: {video.report_source === 'transcript' ? 'Full transcript' : video.report_source === 'summary' ? 'Standard' : video.report_source === 'brief' ? 'Short' : video.report_source === 'detailed' ? 'Detailed' : video.report_source}
                </span>
              )}
              <a
                href={video.report_storage_url || `${API_BASE_URL}/api/videos/${video.id}/report/saved/html`}
                target="_blank"
                rel="noreferrer"
                className="text-primary hover:underline"
              >
                open
              </a>
            </div>
          )}
          <div className="flex items-center gap-2 text-[11px] text-muted-foreground ml-5 mt-1">
            {hasTimestamps && (
              <span className="px-2 py-0.5 rounded-full border border-border">timestamps</span>
            )}
            {hasSpeakers && (
              <span className="px-2 py-0.5 rounded-full border border-border">speakers</span>
            )}
          </div>
          {showProgressSteps && (
            <div className="mt-2 ml-5 grid gap-1 text-xs text-muted-foreground">
              {steps.map((step) => (
                <div key={step.key} className="flex items-center gap-2">
                  <CheckCircle2 className={cn('w-3 h-3 shrink-0', step.done ? 'text-success' : 'text-muted-foreground/60')} />
                  <span className={cn(step.done ? 'text-foreground' : 'text-muted-foreground')}>{step.label}</span>
                </div>
              ))}
              {(videoLink || audioLink || transcriptLink) && (
                <div className="flex flex-wrap gap-2 pt-1">
                  {videoLink && (
                    <a
                      href={videoLink}
                      target="_blank"
                      rel="noreferrer"
                      className="text-primary hover:underline"
                    >
                      Video
                    </a>
                  )}
                  {audioLink && (
                    <a
                      href={audioLink}
                      target="_blank"
                      rel="noreferrer"
                      className="text-primary hover:underline"
                    >
                      Audio
                    </a>
                  )}
                  {transcriptLink && (
                    <a
                      href={transcriptLink}
                      target="_blank"
                      rel="noreferrer"
                      className="text-primary hover:underline"
                    >
                      Transcript
                    </a>
                  )}
                </div>
              )}
            </div>
          )}
        </div>
      </div>

      {/* Delete button - positioned absolute */}
      {onDelete && (
        <Button
          variant="ghost"
          size="icon"
          className="absolute top-2 right-2 h-7 w-7 text-muted-foreground hover:text-destructive hover:bg-destructive/10"
          onClick={handleDelete}
          disabled={deleting}
        >
          {deleting ? (
            <Loader2 className="w-4 h-4 animate-spin" />
          ) : (
            <Trash2 className="w-4 h-4" />
          )}
        </Button>
      )}
    </div>
  );
}
