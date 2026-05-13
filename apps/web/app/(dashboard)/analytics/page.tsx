"use client";
import { useState, useEffect } from "react";
import { apiClient } from "@/lib/api-client";

interface AdherenceRecord {
  record_date: string;
  adherence_score: number;
  calories_consumed: number;
  calorie_target: number;
  meals_logged: number;
}

export default function AnalyticsPage() {
  const [records, setRecords] = useState<AdherenceRecord[]>([]);
  const [period, setPeriod] = useState("30d");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    apiClient
      .get<AdherenceRecord[]>(`/api/v1/analytics/adherence?period=${period}`)
      .then(setRecords)
      .catch(console.error)
      .finally(() => setLoading(false));
  }, [period]);

  const avgScore =
    records.length > 0
      ? records.reduce((s, r) => s + (r.adherence_score ?? 0), 0) / records.length
      : 0;

  return (
    <div className="p-6 max-w-3xl">
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold">Analytics</h1>
        <select
          value={period}
          onChange={(e) => setPeriod(e.target.value)}
          className="border border-gray-300 rounded-lg px-3 py-1.5 text-sm"
        >
          <option value="7d">Last 7 days</option>
          <option value="30d">Last 30 days</option>
          <option value="90d">Last 90 days</option>
        </select>
      </div>

      {loading ? (
        <div className="text-gray-500 text-sm">Loading analytics...</div>
      ) : (
        <>
          <div className="bg-green-50 border border-green-200 rounded-xl p-5 mb-6">
            <div className="text-3xl font-bold text-green-700">{avgScore.toFixed(0)}%</div>
            <div className="text-sm text-green-600">Average adherence score</div>
          </div>

          <div className="bg-white rounded-xl border border-gray-200 overflow-hidden">
            <table className="w-full text-sm">
              <thead className="bg-gray-50 border-b border-gray-200">
                <tr>
                  <th className="text-left px-4 py-3 text-gray-600 font-medium">Date</th>
                  <th className="text-right px-4 py-3 text-gray-600 font-medium">Score</th>
                  <th className="text-right px-4 py-3 text-gray-600 font-medium">Calories</th>
                  <th className="text-right px-4 py-3 text-gray-600 font-medium">Meals</th>
                </tr>
              </thead>
              <tbody>
                {records.map((r) => (
                  <tr key={r.record_date} className="border-b border-gray-100 hover:bg-gray-50">
                    <td className="px-4 py-3 text-gray-700">
                      {new Date(r.record_date).toLocaleDateString("en-IN")}
                    </td>
                    <td className="px-4 py-3 text-right">
                      <span
                        className={`font-medium ${
                          (r.adherence_score ?? 0) >= 80
                            ? "text-green-600"
                            : (r.adherence_score ?? 0) >= 50
                            ? "text-yellow-600"
                            : "text-red-500"
                        }`}
                      >
                        {(r.adherence_score ?? 0).toFixed(0)}%
                      </span>
                    </td>
                    <td className="px-4 py-3 text-right text-gray-600">
                      {r.calories_consumed?.toFixed(0) ?? "—"} / {r.calorie_target ?? "—"}
                    </td>
                    <td className="px-4 py-3 text-right text-gray-600">
                      {r.meals_logged ?? 0}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  );
}
