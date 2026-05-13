"use client";
import { useState, useEffect, useCallback } from "react";
import { apiClient } from "@/lib/api-client";

export interface CartItem {
  name: string;
  quantity: string;
  category: string;
  estimated_price_inr: number;
}

export interface GroceryCart {
  id: string;
  status: string;
  items: CartItem[];
  estimated_cost_inr: number;
  week_start_date: string;
}

export function useGroceries(token: string | undefined) {
  const [cart, setCart] = useState<GroceryCart | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchCart = useCallback(() => {
    if (!token) return;
    apiClient
      .get<GroceryCart>("/api/v1/groceries/cart", token)
      .then(setCart)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [token]);

  useEffect(() => { fetchCart(); }, [fetchCart]);

  const approveCart = async () => {
    if (!cart || !token) return;
    await apiClient.post(`/api/v1/groceries/cart/${cart.id}/approve`, {}, token);
    fetchCart();
  };

  const rejectCart = async () => {
    if (!cart || !token) return;
    await apiClient.post(`/api/v1/groceries/cart/${cart.id}/reject`, {}, token);
    fetchCart();
  };

  return { cart, loading, error, approveCart, rejectCart, refetch: fetchCart };
}
