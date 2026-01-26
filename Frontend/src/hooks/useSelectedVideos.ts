import { useState, useCallback } from 'react';
import { Video } from '@/lib/api';

export function useSelectedVideos() {
  const [selectedIds, setSelectedIds] = useState<Set<number>>(new Set());

  const toggleSelection = useCallback((id: number) => {
    setSelectedIds(prev => {
      const next = new Set(prev);
      if (next.has(id)) {
        next.delete(id);
      } else {
        next.add(id);
      }
      return next;
    });
  }, []);

  const clearSelection = useCallback(() => {
    setSelectedIds(new Set());
  }, []);

  const removeSelection = useCallback((id: number) => {
    setSelectedIds(prev => {
      const next = new Set(prev);
      next.delete(id);
      return next;
    });
  }, []);

  const isSelected = useCallback((id: number) => {
    return selectedIds.has(id);
  }, [selectedIds]);

  const selectAll = useCallback((videos: Video[]) => {
    const completedIds = videos
      .filter(v => v.status === 'completed')
      .map(v => v.id);
    setSelectedIds(new Set(completedIds));
  }, []);

  return {
    selectedIds: Array.from(selectedIds),
    toggleSelection,
    clearSelection,
    removeSelection,
    isSelected,
    selectAll,
    hasSelection: selectedIds.size > 0,
  };
}
