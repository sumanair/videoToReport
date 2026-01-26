import { useState } from 'react';
import { Video } from '@/lib/api';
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

export function VideoItem({ video, isSelected, onToggle, onDelete }: VideoItemProps) {
  const [deleting, setDeleting] = useState(false);
  const status = statusConfig[video.status];
  const StatusIcon = status.icon;
  const isDisabled = video.status !== 'completed';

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
          </div>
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
