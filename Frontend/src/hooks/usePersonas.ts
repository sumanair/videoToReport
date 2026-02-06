import { useState, useEffect, useCallback } from 'react';
import { api, Persona } from '@/lib/api';

export function usePersonas() {
  const [personas, setPersonas] = useState<Persona[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchPersonas = useCallback(async () => {
    try {
      setLoading(true);
      setError(null);
      const data = await api.getPersonas();
      setPersonas(data);
    } catch (err) {
      console.error('Failed to fetch personas:', err);
      setError(err instanceof Error ? err.message : 'Failed to fetch personas');
      // Keep personas as empty array on error
      setPersonas([]);
    } finally {
      setLoading(false);
    }
  }, []);

  const refresh = useCallback(() => {
    fetchPersonas();
  }, [fetchPersonas]);

  useEffect(() => {
    fetchPersonas();
  }, [fetchPersonas]);

  const createPersona = useCallback(async (name: string, promptText: string) => {
    const persona = await api.createPersona(name, promptText);
    setPersonas(prev => [...prev, persona]);
    return persona;
  }, []);

  const updatePersona = useCallback(async (id: number, name: string, promptText: string) => {
    const persona = await api.updatePersona(id, name, promptText);
    setPersonas(prev => prev.map(p => p.id === id ? persona : p));
    return persona;
  }, []);

  const deletePersona = useCallback(async (id: number) => {
    await api.deletePersona(id);
    setPersonas(prev => prev.filter(p => p.id !== id));
  }, []);

  const seedPersonas = useCallback(async () => {
    const result = await api.seedPersonas();
    await fetchPersonas();
    return result;
  }, [fetchPersonas]);

  return { 
    personas, 
    loading, 
    error, 
    refresh, 
    createPersona, 
    updatePersona, 
    deletePersona,
    seedPersonas
  };
}
