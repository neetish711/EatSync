"use client";
import { useState, useEffect } from "react";
import { apiClient } from "@/lib/api-client";

export interface MealLog {
  id: string;
  meal_type: string;
  food_items: { name: string; quantity_g: number; calories: number }[];
  total_calories: number;
  total_protein_g: number;
  total_carbs_g: number;
  total_fat_g: number;
  logged_at: string;
}

export function useMeals(token: string | undefined, date?: string) {
  const [meals, setMeals] = useState<MealLog[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!token) return;
    const path = date ? `/api/v1/meals?date=${date}` : "/api/v1/meals/today";
    apiClient
      .get<MealLog[]>(path, token)
      .then(setMeals)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [token, date]);

  return { meals, loading, error };
}
