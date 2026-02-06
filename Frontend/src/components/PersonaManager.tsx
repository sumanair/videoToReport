import { useEffect, useState } from 'react';
import { api, Persona } from '@/lib/api';
import { PersonaForm } from './PersonaForm';
import { Button } from '@/components/ui/button';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from '@/components/ui/alert-dialog';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Plus, Edit2, Trash2, User, Loader2 } from 'lucide-react';
import { toast } from 'sonner';

interface PersonaManagerProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  personas: Persona[];
  loading: boolean;
  onCreatePersona: (name: string, promptText: string) => Promise<Persona>;
  onUpdatePersona: (id: number, name: string, promptText: string) => Promise<Persona>;
  onDeletePersona: (id: number) => Promise<void>;
  onSeedPersonas: () => Promise<{ created: number; skipped: number }>;
}

export function PersonaManager({
  open,
  onOpenChange,
  personas,
  loading,
  onCreatePersona,
  onUpdatePersona,
  onDeletePersona,
  onSeedPersonas,
}: PersonaManagerProps) {
  const [formMode, setFormMode] = useState<'list' | 'create' | 'edit'>('list');
  const [editingPersona, setEditingPersona] = useState<Persona | null>(null);
  const [deleteConfirm, setDeleteConfirm] = useState<Persona | null>(null);
  const [saving, setSaving] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [seeding, setSeeding] = useState(false);
  const [seedMissing, setSeedMissing] = useState<number | null>(null);
  const [seedTotal, setSeedTotal] = useState<number | null>(null);

  useEffect(() => {
    if (!open) return;
    let active = true;
    const loadStatus = async () => {
      try {
        const status = await api.getSeedStatus();
        if (!active) return;
        setSeedMissing(status.missing);
        setSeedTotal(status.total);
      } catch (err) {
        if (!active) return;
        setSeedMissing(null);
        setSeedTotal(null);
      }
    };
    loadStatus();
    return () => {
      active = false;
    };
  }, [open, personas.length]);

  const handleCreate = async (name: string, promptText: string) => {
    try {
      setSaving(true);
      await onCreatePersona(name, promptText);
      toast.success('Persona created successfully');
      setFormMode('list');
    } catch (err) {
      toast.error('Failed to create persona');
    } finally {
      setSaving(false);
    }
  };

  const handleUpdate = async (name: string, promptText: string) => {
    if (!editingPersona) return;
    try {
      setSaving(true);
      await onUpdatePersona(editingPersona.id, name, promptText);
      toast.success('Persona updated successfully');
      setFormMode('list');
      setEditingPersona(null);
    } catch (err) {
      toast.error('Failed to update persona');
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async () => {
    if (!deleteConfirm) return;
    try {
      setDeleting(true);
      await onDeletePersona(deleteConfirm.id);
      toast.success('Persona deleted successfully');
      setDeleteConfirm(null);
    } catch (err) {
      toast.error('Failed to delete persona');
    } finally {
      setDeleting(false);
    }
  };

  const handleCancel = () => {
    setFormMode('list');
    setEditingPersona(null);
  };

  const handleSeed = async () => {
    try {
      setSeeding(true);
      const result = await onSeedPersonas();
      toast.success(`Seeded ${result.created} personas${result.skipped ? `, skipped ${result.skipped}` : ''}`);
      const status = await api.getSeedStatus();
      setSeedMissing(status.missing);
      setSeedTotal(status.total);
    } catch (err) {
      toast.error('Failed to seed personas');
    } finally {
      setSeeding(false);
    }
  };

  return (
    <>
      <Dialog open={open} onOpenChange={onOpenChange}>
        <DialogContent className="sm:max-w-[500px] bg-card border-border">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <User className="w-5 h-5 text-primary" />
              {formMode === 'list' && 'Manage Personas'}
              {formMode === 'create' && 'Create Persona'}
              {formMode === 'edit' && 'Edit Persona'}
            </DialogTitle>
          </DialogHeader>

          {formMode === 'list' ? (
            <div className="space-y-4">
              <div className="flex flex-wrap gap-2">
                <Button
                  onClick={() => setFormMode('create')}
                  className="flex-1 min-w-[180px] bg-primary text-primary-foreground hover:bg-primary/90"
                >
                  <Plus className="w-4 h-4 mr-2" />
                  Create New Persona
                </Button>
                <Button
                  variant="outline"
                  onClick={handleSeed}
                  disabled={seeding || (seedTotal !== null && seedTotal > 0 && seedMissing === 0)}
                  className="flex-1 min-w-[180px]"
                  title={seedMissing === 0 ? 'All starter personas already added' : 'Seed starter personas'}
                >
                  {seeding ? (
                    <>
                      <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                      Seeding...
                    </>
                  ) : (
                    seedTotal && seedTotal > 0 && seedMissing === 0
                      ? 'Seeded'
                      : `Seed Starters${seedTotal ? ` (${seedMissing}/${seedTotal})` : ''}`
                  )}
                </Button>
              </div>

              <ScrollArea className="h-[300px] pr-4">
                {loading ? (
                  <div className="flex items-center justify-center py-8">
                    <Loader2 className="w-6 h-6 animate-spin text-muted-foreground" />
                  </div>
                ) : personas.length === 0 ? (
                  <div className="text-center py-8 text-muted-foreground">
                    <User className="w-10 h-10 mx-auto mb-3 opacity-50" />
                    <p>No personas yet</p>
                    <p className="text-sm">Create your first persona to customize AI responses</p>
                  </div>
                ) : (
                  <div className="space-y-2">
                    {personas.map((persona) => (
                      <div
                        key={persona.id}
                        className="flex items-center justify-between p-3 rounded-lg bg-secondary/50 hover:bg-secondary transition-colors"
                      >
                        <div className="min-w-0 flex-1">
                          <p className="font-medium text-foreground truncate">
                            {persona.name}
                          </p>
                          <p className="text-xs text-muted-foreground truncate">
                            {persona.prompt_text.slice(0, 60)}...
                          </p>
                        </div>
                        <div className="flex items-center gap-1 ml-2">
                          <Button
                            variant="ghost"
                            size="icon"
                            className="h-8 w-8 text-muted-foreground hover:text-foreground"
                            onClick={() => {
                              setEditingPersona(persona);
                              setFormMode('edit');
                            }}
                          >
                            <Edit2 className="w-4 h-4" />
                          </Button>
                          <Button
                            variant="ghost"
                            size="icon"
                            className="h-8 w-8 text-muted-foreground hover:text-destructive"
                            onClick={() => setDeleteConfirm(persona)}
                          >
                            <Trash2 className="w-4 h-4" />
                          </Button>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </ScrollArea>
            </div>
          ) : (
            <PersonaForm
              persona={formMode === 'edit' ? editingPersona : null}
              onSave={formMode === 'edit' ? handleUpdate : handleCreate}
              onCancel={handleCancel}
              loading={saving}
            />
          )}
        </DialogContent>
      </Dialog>

      <AlertDialog open={!!deleteConfirm} onOpenChange={() => setDeleteConfirm(null)}>
        <AlertDialogContent className="bg-card border-border">
          <AlertDialogHeader>
            <AlertDialogTitle>Delete Persona</AlertDialogTitle>
            <AlertDialogDescription>
              Are you sure you want to delete "{deleteConfirm?.name}"? This action cannot be undone.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel disabled={deleting}>Cancel</AlertDialogCancel>
            <AlertDialogAction
              onClick={handleDelete}
              disabled={deleting}
              className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
            >
              {deleting ? (
                <>
                  <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                  Deleting...
                </>
              ) : (
                'Delete'
              )}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </>
  );
}
