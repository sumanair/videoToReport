import { useState } from 'react';
import { Sidebar } from '@/components/Sidebar';
import { MainContent } from '@/components/MainContent';
import { PersonaManager } from '@/components/PersonaManager';
import { useVideos } from '@/hooks/useVideos';
import { useSelectedVideos } from '@/hooks/useSelectedVideos';
import { usePersonas } from '@/hooks/usePersonas';
import { Toaster } from '@/components/ui/sonner';

const Index = () => {
  const { videos, loading, error, refresh, addVideo, deleteVideo } = useVideos();
  const { 
    selectedIds, 
    toggleSelection, 
    clearSelection, 
    isSelected, 
    hasSelection,
    removeSelection
  } = useSelectedVideos();
  const {
    personas,
    loading: personasLoading,
    createPersona,
    updatePersona,
    deletePersona,
  } = usePersonas();

  const [selectedPersonaId, setSelectedPersonaId] = useState<number | null>(null);
  const [personaManagerOpen, setPersonaManagerOpen] = useState(false);

  return (
    <div className="flex min-h-screen w-full bg-background">
      <Sidebar
        videos={videos}
        loading={loading}
        error={error}
        onRefresh={refresh}
        isSelected={isSelected}
        onToggle={toggleSelection}
        onDelete={async (id) => {
          removeSelection(id);
          await deleteVideo(id);
        }}
      />
      
      <MainContent
        videos={videos}
        selectedIds={selectedIds}
        hasSelection={hasSelection}
        onClearSelection={clearSelection}
        onVideoAdded={addVideo}
        personas={personas}
        personasLoading={personasLoading}
        selectedPersonaId={selectedPersonaId}
        onPersonaSelect={setSelectedPersonaId}
        onManagePersonas={() => setPersonaManagerOpen(true)}
      />

      <PersonaManager
        open={personaManagerOpen}
        onOpenChange={setPersonaManagerOpen}
        personas={personas}
        loading={personasLoading}
        onCreatePersona={createPersona}
        onUpdatePersona={updatePersona}
        onDeletePersona={deletePersona}
      />

      <Toaster position="bottom-right" />
    </div>
  );
};

export default Index;
