"use client";
import { useState, useEffect } from "react";
import { apiClient } from "@/lib/api-client";

export interface AdherenceSummary {
  avg_adherence_score: number;
  current_streak: number;
  best_day: string | null;
  worst_day: string | null;
  total_meals_logged: number;
  period_days: number;
}

export function useAdherence(token: string | undefined, period = "7d") {
  const [data, setData] = useState<AdherenceSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!token) return;
    apiClient
      .get<AdherenceSummary>(`/api/v1/analytics/summary?period=${period}`, token)
      .then(setData)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [token, period]);

  return { data, loading, error };
}
