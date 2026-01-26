import { useState, useEffect, useCallback } from 'react';
import { api, Video } from '@/lib/api';

export function useVideos() {
  const [videos, setVideos] = useState<Video[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchVideos = useCallback(async (showLoading = true) => {
    try {
      if (showLoading) {
      setLoading(true);
      }
      setError(null);
      const data = await api.getVideos();
      setVideos(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to fetch videos');
    } finally {
      if (showLoading) {
      setLoading(false);
      }
    }
  }, []);

  const refresh = useCallback(() => {
    fetchVideos(true);
  }, [fetchVideos]);

  // Poll for processing or pending videos (without showing loading state)
  useEffect(() => {
    const hasActiveVideos = videos.some(v => 
      v.status === 'processing' || v.status === 'pending'
    );
    
    if (!hasActiveVideos) return;

    const interval = setInterval(() => {
      fetchVideos(false); // Don't show loading state during polling
    }, 3000); // Poll every 3 seconds for faster updates

    return () => clearInterval(interval);
  }, [videos, fetchVideos]);

  useEffect(() => {
    fetchVideos();
  }, [fetchVideos]);

  const addVideo = useCallback((video: Video) => {
    setVideos(prev => [video, ...prev]);
  }, []);

  const deleteVideo = useCallback(async (id: number) => {
    try {
      await api.deleteVideo(id);
      setVideos(prev => prev.filter(v => v.id !== id));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to delete video');
      throw err;
    }
  }, []);

  return { videos, loading, error, refresh, addVideo, deleteVideo };
}
