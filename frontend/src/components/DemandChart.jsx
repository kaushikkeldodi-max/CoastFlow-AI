import React, { useEffect, useState } from 'react';
import {
  LineChart, Line, XAxis, YAxis, Tooltip, CartesianGrid,
  Area,
  ResponsiveContainer,
} from 'recharts';

/**
 * Hook to fetch demand forecast for a warehouse.
 * Returns { data, loading, error } where data is an array of
 * { ds: 'YYYY-MM-DD', yhat, yhat_lower, yhat_upper }.
 */
export function useDemandForecast(warehouseId) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (warehouseId == null) return;
    let cancelled = false;
    const fetchData = async () => {
      setLoading(true);
      setError(null);
      try {
        const resp = await fetch(`/api/forecast/demand/${warehouseId}`);
        if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
        const json = await resp.json();
        if (!cancelled) setData(json);
      } catch (e) {
        if (!cancelled) setError(e.message);
      } finally {
        if (!cancelled) setLoading(false);
      }
    };
    fetchData();
    return () => {
      cancelled = true;
    };
  }, [warehouseId]);

  return { data, loading, error };
}

/**
 * Simple utility to generate synthetic historical data matching the backend
 * pattern for the past N days (default 30). This is purely for demo purposes.
 */
function generateHistorical(warehouseId, days = 30) {
  const rng = (() => {
    const seed = 42 + warehouseId;
    let x = Math.sin(seed) * 10000;
    return () => {
      x = Math.sin(x) * 10000;
      return x - Math.floor(x);
    };
  })();
  const today = new Date();
  const result = [];
  for (let i = days; i > 0; i--) {
    const d = new Date(today);
    d.setDate(d.getDate() - i);
    const base = 100 + rng() * 20;
    const weekly = d.getDay() >= 1 && d.getDay() <= 5 ? 1.2 : 0.8;
    const dayOfMonth = d.getDate();
    const monthly = dayOfMonth <= 5 ? 1.15 : (dayOfMonth >= 15 && dayOfMonth <= 20 ? 0.85 : 1);
    const noise = (rng() - 0.5) * 10;
    const value = Math.max(0, base * weekly * monthly + noise);
    result.push({ ds: d.toISOString().split('T')[0], y: Math.round(value * 100) / 100 });
  }
  return result;
}

export default function DemandChart({ warehouseId }) {
  const { data: forecast, loading, error } = useDemandForecast(warehouseId);
  const [historical, setHistorical] = useState([]);

  useEffect(() => {
    setHistorical(generateHistorical(warehouseId));
  }, [warehouseId]);

  // Combine historical and forecast for chart X axis continuity
  const chartData = [];
  if (historical) {
    historical.forEach((h) => {
      chartData.push({ date: h.ds, volume: h.y, type: 'historical' });
    });
  }
  if (forecast) {
    forecast.forEach((f) => {
      chartData.push({
        date: f.ds,
        volume: f.yhat,
        lower: f.yhat_lower,
        upper: f.yhat_upper,
        type: 'forecast',
      });
    });
  }

  if (loading) return <div className="text-xs text-slate-400">Loading forecast…</div>;
  if (error) return <div className="text-xs text-red-400">Error: {error}</div>;

  return (
    <ResponsiveContainer width="100%" height={250}>
      <LineChart data={chartData} margin={{ top: 20, right: 30, left: 0, bottom: 0 }}>
        <CartesianGrid strokeDasharray="3 3" />
        <XAxis dataKey="date" tickFormatter={(d) => d.slice(5)} />
        <YAxis />
        <Tooltip />
        {/* Historical line */}
        <Line
          type="monotone"
          dataKey="volume"
          stroke="#22d3ee"
          dot={false}
          isAnimationActive={false}
          connectNulls
          strokeWidth={2}
          filter={(entry) => entry.type === 'historical'}
        />
        {/* Forecast line */}
        <Line
          type="monotone"
          dataKey="volume"
          stroke="#fcd34d"
          dot={false}
          isAnimationActive={false}
          connectNulls
          strokeWidth={2}
          filter={(entry) => entry.type === 'forecast'}
        />
        {/* Confidence band */}
        <Area
          type="monotone"
          dataKey="upper"
          stroke={false}
          fill="rgba(252,211,77,0.2)"
          fillOpacity={0.3}
          activeDot={false}
          dot={false}
          filter={(entry) => entry.type === 'forecast'}
        />
        <Area
          type="monotone"
          dataKey="lower"
          stroke={false}
          fill="rgba(252,211,77,0.2)"
          fillOpacity={0.3}
          activeDot={false}
          dot={false}
          filter={(entry) => entry.type === 'forecast'}
        />
      </LineChart>
    </ResponsiveContainer>
  );
}

