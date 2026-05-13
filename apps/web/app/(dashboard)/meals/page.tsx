"use client";
import { useState } from "react";
import { useMeals } from "@/hooks/useMeals";

export default function MealsPage() {
  const [date, setDate] = useState(new Date().toISOString().split("T")[0]);
  // In production, token comes from auth context/session
  const token = undefined;
  const { meals, loading } = useMeals(token, date);

  return (
    <div className="p-6 max-w-3xl">
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold">Meal Log</h1>
        <input
          type="date"
          value={date}
          onChange={(e) => setDate(e.target.value)}
          className="border border-gray-300 rounded-lg px-3 py-1.5 text-sm"
        />
      </div>

      {loading ? (
        <div className="text-gray-500 text-sm">Loading meals...</div>
      ) : meals.length === 0 ? (
        <div className="bg-gray-50 rounded-xl border border-gray-200 p-8 text-center">
          <p className="text-gray-500 mb-2">No meals logged for this date.</p>
          <p className="text-sm text-gray-400">
            Send a WhatsApp message like &ldquo;had poha for breakfast&rdquo; to log meals.
          </p>
        </div>
      ) : (
        <div className="space-y-4">
          {meals.map((meal) => (
            <MealCard key={meal.id} meal={meal} />
          ))}
          <MacroSummary meals={meals} />
        </div>
      )}
    </div>
  );
}

function MealCard({ meal }: { meal: ReturnType<typeof useMeals>["meals"][0] }) {
  return (
    <div className="bg-white rounded-xl border border-gray-200 p-4">
      <div className="flex justify-between items-start mb-3">
        <span className="font-medium capitalize">{meal.meal_type.replace("_", " ")}</span>
        <span className="text-sm text-gray-400">
          {new Date(meal.logged_at).toLocaleTimeString("en-IN", { hour: "2-digit", minute: "2-digit" })}
        </span>
      </div>
      <div className="text-sm text-gray-600 mb-3">
        {meal.food_items?.map((f) => f.name).join(", ")}
      </div>
      <div className="flex gap-4 text-xs text-gray-500">
        <span>🔥 {meal.total_calories?.toFixed(0)} kcal</span>
        <span>💪 {meal.total_protein_g?.toFixed(1)}g protein</span>
        <span>🌾 {meal.total_carbs_g?.toFixed(1)}g carbs</span>
        <span>🫒 {meal.total_fat_g?.toFixed(1)}g fat</span>
      </div>
    </div>
  );
}

function MacroSummary({ meals }: { meals: ReturnType<typeof useMeals>["meals"] }) {
  const totals = meals.reduce(
    (acc, m) => ({
      calories: acc.calories + (m.total_calories ?? 0),
      protein: acc.protein + (m.total_protein_g ?? 0),
      carbs: acc.carbs + (m.total_carbs_g ?? 0),
      fat: acc.fat + (m.total_fat_g ?? 0),
    }),
    { calories: 0, protein: 0, carbs: 0, fat: 0 }
  );

  return (
    <div className="bg-green-50 rounded-xl border border-green-200 p-4">
      <div className="font-medium text-green-800 mb-2">Daily Total</div>
      <div className="grid grid-cols-4 gap-2 text-center">
        {[
          { label: "Calories", value: `${totals.calories.toFixed(0)} kcal` },
          { label: "Protein", value: `${totals.protein.toFixed(1)}g` },
          { label: "Carbs", value: `${totals.carbs.toFixed(1)}g` },
          { label: "Fat", value: `${totals.fat.toFixed(1)}g` },
        ].map(({ label, value }) => (
          <div key={label}>
            <div className="text-sm font-semibold text-green-700">{value}</div>
            <div className="text-xs text-green-600">{label}</div>
          </div>
        ))}
      </div>
    </div>
  );
}
