import { useState } from 'react';
import { Persona } from '@/lib/api';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import { Label } from '@/components/ui/label';
import { Loader2 } from 'lucide-react';

interface PersonaFormProps {
  persona?: Persona | null;
  onSave: (name: string, promptText: string) => Promise<void>;
  onCancel: () => void;
  loading?: boolean;
}

export function PersonaForm({ persona, onSave, onCancel, loading }: PersonaFormProps) {
  const [name, setName] = useState(persona?.name ?? '');
  const [promptText, setPromptText] = useState(persona?.prompt_text ?? '');
  const [errors, setErrors] = useState<{ name?: string; promptText?: string }>({});

  const validate = () => {
    const newErrors: { name?: string; promptText?: string } = {};
    
    if (!name.trim()) {
      newErrors.name = 'Name is required';
    } else if (name.length > 100) {
      newErrors.name = 'Name must be less than 100 characters';
    }
    
    if (!promptText.trim()) {
      newErrors.promptText = 'Prompt text is required';
    } else if (promptText.length > 2000) {
      newErrors.promptText = 'Prompt text must be less than 2000 characters';
    }
    
    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!validate() || loading) return;
    
    await onSave(name.trim(), promptText.trim());
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <div className="space-y-2">
        <Label htmlFor="name">Name</Label>
        <Input
          id="name"
          value={name}
          onChange={(e) => {
            setName(e.target.value);
            if (errors.name) setErrors(prev => ({ ...prev, name: undefined }));
          }}
          placeholder="e.g., Technical Analyst"
          className="bg-secondary/50 border-border"
          disabled={loading}
        />
        {errors.name && (
          <p className="text-sm text-destructive">{errors.name}</p>
        )}
      </div>

      <div className="space-y-2">
        <Label htmlFor="promptText">Prompt Text</Label>
        <Textarea
          id="promptText"
          value={promptText}
          onChange={(e) => {
            setPromptText(e.target.value);
            if (errors.promptText) setErrors(prev => ({ ...prev, promptText: undefined }));
          }}
          placeholder="You are a helpful assistant that analyzes video content..."
          className="min-h-[120px] bg-secondary/50 border-border resize-none"
          disabled={loading}
        />
        {errors.promptText && (
          <p className="text-sm text-destructive">{errors.promptText}</p>
        )}
        <p className="text-xs text-muted-foreground">
          {promptText.length}/2000 characters
        </p>
      </div>

      <div className="flex justify-end gap-2 pt-2">
        <Button
          type="button"
          variant="outline"
          onClick={onCancel}
          disabled={loading}
        >
          Cancel
        </Button>
        <Button
          type="submit"
          disabled={loading}
          className="bg-primary text-primary-foreground hover:bg-primary/90"
        >
          {loading ? (
            <>
              <Loader2 className="w-4 h-4 mr-2 animate-spin" />
              Saving...
            </>
          ) : (
            persona ? 'Update' : 'Create'
          )}
        </Button>
      </div>
    </form>
  );
}
