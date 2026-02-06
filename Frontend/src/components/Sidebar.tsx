import { Video } from '@/lib/api';
import { VideoItem } from './VideoItem';
import { Button } from '@/components/ui/button';
import { ScrollArea } from '@/components/ui/scroll-area';
import { RefreshCw, Video as VideoIcon, Loader2 } from 'lucide-react';
import { cn } from '@/lib/utils';

interface SidebarProps {
  videos: Video[];
  loading: boolean;
  error: string | null;
  onRefresh: () => void;
  isSelected: (id: number) => boolean;
  onToggle: (id: number) => void;
  onDelete?: (id: number) => Promise<void>;
  onClearAll?: () => Promise<void>;
}

export function Sidebar({
  videos,
  loading,
  error,
  onRefresh,
  isSelected,
  onToggle,
  onDelete,
  onClearAll,
}: SidebarProps) {
  return (
    <aside className="w-72 lg:w-80 h-screen flex flex-col bg-sidebar border-r border-sidebar-border">
      {/* Header */}
      <div className="p-4 border-b border-sidebar-border">
        <div className="flex items-center justify-between mb-2">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-lg bg-primary/10 flex items-center justify-center">
              <VideoIcon className="w-4 h-4 text-primary" />
            </div>
            <h1 className="font-semibold text-foreground">Video Chat</h1>
          </div>
          <Button
            variant="ghost"
            size="icon"
            onClick={onRefresh}
            disabled={loading}
            className="h-8 w-8 text-muted-foreground hover:text-foreground"
          >
            <RefreshCw className={cn('w-4 h-4', loading && 'animate-spin')} />
          </Button>
        </div>
        <p className="text-xs text-muted-foreground">
          Select videos to chat with your transcriptions
        </p>
      </div>

      {/* Video List */}
      <ScrollArea className="flex-1">
        <div className="p-2">
          {loading && videos.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-12 text-muted-foreground">
              <Loader2 className="w-6 h-6 animate-spin mb-2" />
              <span className="text-sm">Loading videos...</span>
            </div>
          ) : error ? (
            <div className="text-center py-12">
              <p className="text-sm text-destructive mb-2">{error}</p>
              <Button variant="outline" size="sm" onClick={onRefresh}>
                Try again
              </Button>
            </div>
          ) : videos.length === 0 ? (
            <div className="text-center py-12 px-4">
              <div className="w-12 h-12 rounded-full bg-muted flex items-center justify-center mx-auto mb-3">
                <VideoIcon className="w-6 h-6 text-muted-foreground" />
              </div>
              <p className="text-sm text-muted-foreground">
                No videos yet. Upload a video or add a YouTube link to get started.
              </p>
            </div>
          ) : (
            <div className="space-y-1">
              {videos.map((video, index) => (
                <div
                  key={video.id}
                  className="animate-fade-in"
                  style={{ animationDelay: `${index * 50}ms` }}
                >
                  <VideoItem
                    video={video}
                    isSelected={isSelected(video.id)}
                    onToggle={onToggle}
                    onDelete={onDelete}
                    reportDensity={video.report_density as 'none' | 'low' | 'medium' | 'high' | 'all' | undefined}
                  />
                </div>
              ))}
            </div>
          )}
        </div>
      </ScrollArea>

      {/* Footer */}
      <div className="p-4 border-t border-sidebar-border">
        <div className="flex items-center justify-between gap-2">
          <div className="text-xs text-muted-foreground">
            {videos.filter(v => v.status === 'completed').length} of {videos.length} videos ready
          </div>
          <Button
            variant="outline"
            size="sm"
            disabled={videos.length === 0 || !onClearAll}
            onClick={() => {
              if (!onClearAll) return;
              if (confirm('Delete all videos and local files? This cannot be undone.')) {
                onClearAll();
              }
            }}
          >
            Clear all
          </Button>
        </div>
      </div>
    </aside>
  );
}
