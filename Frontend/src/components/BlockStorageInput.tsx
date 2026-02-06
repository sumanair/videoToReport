import { useState } from 'react';
import { api, Video } from '@/lib/api';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Cloud, Loader2, CheckCircle2, AlertCircle } from 'lucide-react';

interface BlockStorageInputProps {
  onVideoAdded: (video: Video) => void;
}

const URL_REGEX = /^https?:\/\/.+/;

export function BlockStorageInput({ onVideoAdded }: BlockStorageInputProps) {
  const [url, setUrl] = useState('');
  const [title, setTitle] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);
  const defaultProvider = (import.meta.env.VITE_TRANSCRIPTION_PROVIDER_DEFAULT as 'azure' | 'ibm' | undefined) || 'azure';
  const [transcriptionProvider, setTranscriptionProvider] = useState<'azure' | 'ibm'>(defaultProvider);

  const isValidUrl = URL_REGEX.test(url);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!isValidUrl || loading) return;

    setLoading(true);
    setError(null);
    setSuccess(false);

    try {
      const video = await api.uploadBlockStorageVideo({ 
        url, 
        title: title || undefined,
        transcription_provider: transcriptionProvider 
      });
      setSuccess(true);
      onVideoAdded(video);
      setUrl('');
      setTitle('');
      setTimeout(() => setSuccess(false), 3000);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to process video');
    } finally {
      setLoading(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-3">
      <div className="flex items-center gap-2 text-muted-foreground mb-2">
        <Cloud className="w-5 h-5 text-blue-500" />
        <span className="text-sm font-medium">Or add from block storage</span>
      </div>
      
      <div className="space-y-2">
        <div className="relative">
          <Input
            type="url"
            placeholder="https://storage.example.com/bucket/video.mp4"
            value={url}
            onChange={(e) => {
              setUrl(e.target.value);
              setError(null);
            }}
            disabled={loading}
            className="bg-secondary/50 border-border focus-visible:ring-primary"
          />
          {success && (
            <CheckCircle2 className="absolute right-3 top-1/2 -translate-y-1/2 w-4 h-4 text-success" />
          )}
        </div>
        
        <Input
          type="text"
          placeholder="Video title (optional)"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          disabled={loading}
          className="bg-secondary/50 border-border focus-visible:ring-primary"
        />
      </div>
      
      <div className="flex gap-2">
        <Select value={transcriptionProvider} onValueChange={(value: 'azure' | 'ibm') => setTranscriptionProvider(value)}>
          <SelectTrigger className="flex-1">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="ibm">IBM Watson</SelectItem>
            <SelectItem value="azure">Azure Speech</SelectItem>
          </SelectContent>
        </Select>
        
        <Button
          type="submit"
          disabled={!isValidUrl || loading}
          className="bg-primary text-primary-foreground hover:bg-primary/90"
        >
          {loading ? (
            <Loader2 className="w-4 h-4 animate-spin" />
          ) : (
            'Process'
          )}
        </Button>
      </div>
      
      {error && (
        <div className="flex items-center gap-2 text-sm text-destructive animate-fade-in">
          <AlertCircle className="w-4 h-4" />
          <span>{error}</span>
        </div>
      )}
      
      {url && !isValidUrl && (
        <p className="text-sm text-muted-foreground">
          Please enter a valid URL (Azure Blob, IBM COS, or S3)
        </p>
      )}
    </form>
  );
}
