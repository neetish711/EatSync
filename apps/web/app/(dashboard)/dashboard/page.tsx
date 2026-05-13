import { Suspense } from "react";

async function getDashboardData() {
  // Server-side fetch with ISR revalidation
  const apiUrl = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
  try {
    const res = await fetch(`${apiUrl}/api/v1/analytics/summary?period=7d`, {
      next: { revalidate: 30 },
    });
    if (!res.ok) return null;
    return res.json();
  } catch {
    return null;
  }
}

export default async function DashboardPage() {
  const summary = await getDashboardData();

  return (
    <div className="p-6 max-w-4xl">
      <h1 className="text-2xl font-bold mb-6">Dashboard</h1>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-8">
        <StatCard
          title="7-Day Adherence"
          value={summary ? `${summary.avg_adherence_score?.toFixed(0)}%` : "—"}
          icon="🎯"
          color="green"
        />
        <StatCard
          title="Current Streak"
          value={summary ? `${summary.current_streak} days` : "—"}
          icon="🔥"
          color="orange"
        />
        <StatCard
          title="Meals Logged"
          value={summary ? `${summary.total_meals_logged}` : "—"}
          icon="🍽️"
          color="blue"
        />
      </div>

      <div className="bg-white rounded-xl border border-gray-200 p-5">
        <h2 className="font-semibold text-gray-700 mb-3">Quick Tips</h2>
        <ul className="text-sm text-gray-600 space-y-2">
          <li>📱 Log meals via WhatsApp for fastest tracking</li>
          <li>💧 Aim for 8 glasses of water daily</li>
          <li>🥗 Each meal should have at least one vegetable serving</li>
        </ul>
      </div>
    </div>
  );
}

function StatCard({
  title,
  value,
  icon,
  color,
}: {
  title: string;
  value: string;
  icon: string;
  color: "green" | "orange" | "blue";
}) {
  const colors = {
    green: "bg-green-50 border-green-200",
    orange: "bg-orange-50 border-orange-200",
    blue: "bg-blue-50 border-blue-200",
  };
  return (
    <div className={`rounded-xl border p-5 ${colors[color]}`}>
      <div className="text-2xl mb-2">{icon}</div>
      <div className="text-2xl font-bold text-gray-800">{value}</div>
      <div className="text-sm text-gray-500 mt-1">{title}</div>
    </div>
  );
}
