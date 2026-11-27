import { useState, useEffect } from 'react';

/**
 * Hook to fetch ETA delay prediction for a given vessel ID.
 * Returns an object { data, loading, error }.
 *
 * `data` shape (from backend):
 * {
 *   vessel_id: number,
 *   predicted_delay_hours: number,
 *   confidence_score: number,
 *   feature_importance: { [feature]: number }
 * }
 */
export default function useEtaPrediction(vesselId) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (vesselId == null) {
      setData(null);
      setError(null);
      setLoading(false);
      return;
    }
    let cancelled = false;
    const fetchPrediction = async () => {
      setLoading(true);
      setError(null);
      try {
        const resp = await fetch('/api/predict/eta', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ vessel_id: vesselId }),
        });
        if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
        const json = await resp.json();
        if (!cancelled) setData(json);
      } catch (e) {
        if (!cancelled) setError(e.message);
      } finally {
        if (!cancelled) setLoading(false);
      }
    };
    fetchPrediction();
    return () => {
      cancelled = true;
    };
  }, [vesselId]);

  return { data, loading, error };
}

