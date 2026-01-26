import { Persona } from '@/lib/api';
import { Button } from '@/components/ui/button';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { User, Settings, Loader2 } from 'lucide-react';

interface PersonaSelectorProps {
  personas: Persona[];
  selectedId: number | null;
  onSelect: (id: number | null) => void;
  onManageClick: () => void;
  loading?: boolean;
}

export function PersonaSelector({
  personas,
  selectedId,
  onSelect,
  onManageClick,
  loading,
}: PersonaSelectorProps) {
  const selectedPersona = personas.find(p => p.id === selectedId);

  return (
    <div className="flex items-center gap-2">
      <div className="flex items-center gap-2 text-sm text-muted-foreground">
        <User className="w-4 h-4" />
        <span className="hidden sm:inline">Persona:</span>
      </div>
      
      <Select
        value={selectedId?.toString() ?? 'none'}
        onValueChange={(value) => onSelect(value === 'none' ? null : parseInt(value))}
        disabled={loading}
      >
        <SelectTrigger className="w-[180px] bg-card border-border">
          {loading ? (
            <div className="flex items-center gap-2">
              <Loader2 className="w-4 h-4 animate-spin" />
              <span>Loading...</span>
            </div>
          ) : (
            <SelectValue placeholder="No Persona" />
          )}
        </SelectTrigger>
        <SelectContent className="bg-card border-border z-50">
          <SelectItem value="none" className="text-muted-foreground">
            No Persona
          </SelectItem>
          {personas.map((persona) => (
            <SelectItem key={persona.id} value={persona.id.toString()}>
              {persona.name}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>

      <Button
        variant="ghost"
        size="icon"
        onClick={onManageClick}
        className="h-9 w-9 text-muted-foreground hover:text-foreground"
        title="Manage Personas"
      >
        <Settings className="w-4 h-4" />
      </Button>

      {selectedPersona && (
        <span className="hidden md:inline text-xs text-primary font-medium px-2 py-1 bg-primary/10 rounded-full">
          {selectedPersona.name}
        </span>
      )}
    </div>
  );
}
