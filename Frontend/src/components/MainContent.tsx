import { Video, Persona } from '@/lib/api';
import { SelectedVideosBar } from './SelectedVideosBar';
import { VideoUpload } from './VideoUpload';
import { YouTubeInput } from './YouTubeInput';
import { BlockStorageInput } from './BlockStorageInput';
import { ChatInterface } from './ChatInterface';
import { SummaryView } from './SummaryView';
import { ReportView } from './ReportView';
import { Home, MessageSquare, Upload } from 'lucide-react';

interface MainContentProps {
  videos: Video[];
  selectedIds: number[];
  hasSelection: boolean;
  onClearSelection: () => void;
  onVideoAdded: (video: Video) => void;
  personas: Persona[];
  personasLoading: boolean;
  selectedPersonaId: number | null;
  onPersonaSelect: (id: number | null) => void;
  onManagePersonas: () => void;
  onReportGenerated: () => void;
}

export function MainContent({
  videos,
  selectedIds,
  hasSelection,
  onClearSelection,
  onVideoAdded,
  personas,
  personasLoading,
  selectedPersonaId,
  onPersonaSelect,
  onManagePersonas,
  onReportGenerated,
}: MainContentProps) {
  return (
    <main className="flex-1 h-screen overflow-hidden flex flex-col">
      <div className="absolute top-4 right-6 z-10">
        <button
          className="inline-flex items-center justify-center h-9 w-9 rounded-full border border-border text-muted-foreground hover:text-foreground hover:bg-muted"
          onClick={onClearSelection}
          title="Home"
        >
          <Home className="h-4 w-4" />
        </button>
      </div>
      <div className="flex-1 overflow-auto p-6 lg:p-8">
        <div className="max-w-3xl mx-auto h-full flex flex-col">
          {/* Selected Videos Bar */}
          <SelectedVideosBar
            videos={videos}
            selectedIds={selectedIds}
            onClear={onClearSelection}
          />

          {hasSelection ? (
            /* Chat Interface */
            <div className="flex-1 flex flex-col">
              <div className="flex items-center gap-3 mb-6">
                <div className="w-10 h-10 rounded-xl bg-primary/10 flex items-center justify-center">
                  <MessageSquare className="w-5 h-5 text-primary" />
                </div>
                <div>
                  <h2 className="text-xl font-semibold text-foreground">Chat with your videos</h2>
                  <p className="text-sm text-muted-foreground">
                    Ask questions about the selected transcriptions
                  </p>
                </div>
              </div>

              {/* Summary Section */}
              <div className="mb-6">
                <SummaryView selectedIds={selectedIds} />
              </div>

              {/* Report Section */}
              <div className="mb-6">
                <ReportView selectedIds={selectedIds} onReportGenerated={onReportGenerated} />
              </div>

              {/* Chat */}
              <div className="flex-1 min-h-0">
                <ChatInterface 
                  selectedIds={selectedIds}
                  personas={personas}
                  personasLoading={personasLoading}
                  selectedPersonaId={selectedPersonaId}
                  onPersonaSelect={onPersonaSelect}
                  onManagePersonas={onManagePersonas}
                />
              </div>
            </div>
          ) : (
            /* Upload Interface */
            <div className="flex-1 flex items-center justify-center">
              <div className="w-full max-w-lg animate-fade-in">
                <div className="text-center mb-8">
                  <div className="w-16 h-16 rounded-2xl bg-primary/10 flex items-center justify-center mx-auto mb-4">
                    <Upload className="w-8 h-8 text-primary" />
                  </div>
                  <h2 className="text-2xl font-bold text-foreground mb-2">
                    Add your first video
                  </h2>
                  <p className="text-muted-foreground">
                    Upload a video file or paste a YouTube link to get started
                  </p>
                </div>

                <div className="space-y-6">
                  <VideoUpload onUploadComplete={onVideoAdded} />
                  
                  <div className="relative">
                    <div className="absolute inset-0 flex items-center">
                      <div className="w-full border-t border-border" />
                    </div>
                    <div className="relative flex justify-center">
                      <span className="bg-background px-4 text-sm text-muted-foreground">or</span>
                    </div>
                  </div>

                  <YouTubeInput onVideoAdded={onVideoAdded} />
                  
                  <div className="relative">
                    <div className="absolute inset-0 flex items-center">
                      <div className="w-full border-t border-border" />
                    </div>
                    <div className="relative flex justify-center">
                      <span className="bg-background px-4 text-sm text-muted-foreground">or</span>
                    </div>
                  </div>

                  <BlockStorageInput onVideoAdded={onVideoAdded} />
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </main>
  );
}
