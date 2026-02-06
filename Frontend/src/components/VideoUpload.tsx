import { useState, useCallback } from 'react';
import { useDropzone } from 'react-dropzone';
import { api, Video } from '@/lib/api';
import { Button } from '@/components/ui/button';
import { Progress } from '@/components/ui/progress';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Upload, FileVideo, CheckCircle2, AlertCircle } from 'lucide-react';
import { cn } from '@/lib/utils';

interface VideoUploadProps {
  onUploadComplete: (video: Video) => void;
}

export function VideoUpload({ onUploadComplete }: VideoUploadProps) {
  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);
  const defaultProvider = (import.meta.env.VITE_TRANSCRIPTION_PROVIDER_DEFAULT as 'azure' | 'ibm' | undefined) || 'azure';
  const [transcriptionProvider, setTranscriptionProvider] = useState<'azure' | 'ibm'>(defaultProvider);

  const onDrop = useCallback(async (acceptedFiles: File[]) => {
    const file = acceptedFiles[0];
    if (!file) return;

    setUploading(true);
    setProgress(0);
    setError(null);
    setSuccess(false);

    try {
      const video = await api.uploadVideo(file, setProgress, transcriptionProvider);
      setSuccess(true);
      onUploadComplete(video);
      setTimeout(() => setSuccess(false), 3000);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Upload failed');
    } finally {
      setUploading(false);
      setProgress(0);
    }
  }, [onUploadComplete, transcriptionProvider]);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'video/*': ['.mp4', '.avi', '.mov', '.mkv', '.webm'],
    },
    maxFiles: 1,
    disabled: uploading,
  });

  return (
    <div className="space-y-4">
      <div
        {...getRootProps()}
        className={cn(
          'relative rounded-xl border-2 border-dashed p-8 transition-all duration-200 cursor-pointer',
          'hover:border-primary/50 hover:bg-primary/5',
          isDragActive && 'border-primary bg-primary/10',
          uploading && 'pointer-events-none opacity-70',
          error && 'border-destructive/50',
          success && 'border-success/50 bg-success/5',
          !isDragActive && !error && !success && 'border-border'
        )}
      >
        <input {...getInputProps()} />
        
        <div className="flex flex-col items-center text-center">
          {success ? (
            <CheckCircle2 className="w-12 h-12 text-success mb-4" />
          ) : error ? (
            <AlertCircle className="w-12 h-12 text-destructive mb-4" />
          ) : uploading ? (
            <FileVideo className="w-12 h-12 text-primary mb-4 animate-pulse" />
          ) : (
            <Upload className={cn(
              'w-12 h-12 mb-4 transition-colors',
              isDragActive ? 'text-primary' : 'text-muted-foreground'
            )} />
          )}
          
          {success ? (
            <p className="text-success font-medium">Upload complete!</p>
          ) : error ? (
            <>
              <p className="text-destructive font-medium mb-1">Upload failed</p>
              <p className="text-sm text-muted-foreground">{error}</p>
            </>
          ) : uploading ? (
            <>
              <p className="font-medium text-foreground mb-2">Uploading...</p>
              <Progress value={progress} className="w-48 h-2" />
              <p className="text-sm text-muted-foreground mt-2">{progress}%</p>
            </>
          ) : (
            <>
              <p className="font-medium text-foreground mb-1">
                {isDragActive ? 'Drop your video here' : 'Drag & drop a video file'}
              </p>
              <p className="text-sm text-muted-foreground mb-4">
                or click to browse • MP4, AVI, MOV, MKV, WebM
              </p>
              <Button variant="outline" size="sm" className="pointer-events-none">
                Choose File
              </Button>
            </>
          )}
        </div>
      </div>
      
      <div className="flex items-center justify-between text-sm">
        <span className="text-muted-foreground">Transcription provider:</span>
        <Select value={transcriptionProvider} onValueChange={(value: 'azure' | 'ibm') => setTranscriptionProvider(value)}>
          <SelectTrigger className="w-40">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="ibm">IBM Watson</SelectItem>
            <SelectItem value="azure">Azure Speech</SelectItem>
          </SelectContent>
        </Select>
      </div>
    </div>
  );
}
