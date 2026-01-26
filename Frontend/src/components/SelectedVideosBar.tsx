import { Video } from '@/lib/api';
import { Button } from '@/components/ui/button';
import { X, Video as VideoIcon } from 'lucide-react';
import { cn } from '@/lib/utils';

interface SelectedVideosBarProps {
  videos: Video[];
  selectedIds: number[];
  onClear: () => void;
}

export function SelectedVideosBar({ videos, selectedIds, onClear }: SelectedVideosBarProps) {
  if (selectedIds.length === 0) return null;

  const selectedVideos = videos.filter(v => selectedIds.includes(v.id));

  return (
    <div className="glass rounded-xl p-3 mb-4 animate-fade-in">
      <div className="flex items-center justify-between gap-4">
        <div className="flex items-center gap-3 min-w-0">
          <div className="flex items-center justify-center w-8 h-8 rounded-lg bg-primary/10">
            <VideoIcon className="w-4 h-4 text-primary" />
          </div>
          
          <div className="min-w-0">
            <p className="text-sm font-medium text-foreground">
              {selectedIds.length} video{selectedIds.length !== 1 ? 's' : ''} selected
            </p>
            <p className="text-xs text-muted-foreground truncate">
              {selectedVideos.map(v => v.filename).join(', ')}
            </p>
          </div>
        </div>

        <Button
          variant="ghost"
          size="sm"
          onClick={onClear}
          className="text-muted-foreground hover:text-foreground shrink-0"
        >
          <X className="w-4 h-4 mr-1" />
          Clear
        </Button>
      </div>
    </div>
  );
}
