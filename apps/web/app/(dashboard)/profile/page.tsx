"use client";
import { useState, useEffect } from "react";
import { apiClient } from "@/lib/api-client";

interface UserProfile {
  display_name: string;
  wa_phone_number: string;
  email: string | null;
  onboarding_status: string;
}

interface UserPreferences {
  diet_type: string;
  meal_count: number;
  budget_weekly_inr: number | null;
  allergies: string[];
  liked_foods: string[];
}

export default function ProfilePage() {
  const [profile, setProfile] = useState<UserProfile | null>(null);
  const [prefs, setPrefs] = useState<UserPreferences | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      apiClient.get<UserProfile>("/api/v1/users/me"),
      apiClient.get<UserPreferences>("/api/v1/users/me/preferences").catch(() => null),
    ])
      .then(([u, p]) => {
        setProfile(u);
        setPrefs(p);
      })
      .catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="p-6 text-gray-500 text-sm">Loading...</div>;

  return (
    <div className="p-6 max-w-2xl">
      <h1 className="text-2xl font-bold mb-6">Profile</h1>

      <div className="bg-white rounded-xl border border-gray-200 p-5 mb-4">
        <h2 className="font-semibold text-gray-700 mb-4">Account</h2>
        <dl className="space-y-3">
          <Row label="Name" value={profile?.display_name ?? "—"} />
          <Row label="WhatsApp" value={profile?.wa_phone_number ?? "—"} />
          <Row label="Email" value={profile?.email ?? "Not set"} />
          <Row
            label="Onboarding"
            value={
              <span
                className={`text-xs px-2 py-0.5 rounded-full ${
                  profile?.onboarding_status === "completed"
                    ? "bg-green-100 text-green-700"
                    : "bg-yellow-100 text-yellow-700"
                }`}
              >
                {profile?.onboarding_status ?? "—"}
              </span>
            }
          />
        </dl>
      </div>

      {prefs && (
        <div className="bg-white rounded-xl border border-gray-200 p-5">
          <h2 className="font-semibold text-gray-700 mb-4">Preferences</h2>
          <dl className="space-y-3">
            <Row label="Diet type" value={prefs.diet_type} />
            <Row label="Meals per day" value={String(prefs.meal_count)} />
            <Row
              label="Weekly budget"
              value={prefs.budget_weekly_inr ? `₹${prefs.budget_weekly_inr}` : "Not set"}
            />
            <Row
              label="Allergies"
              value={prefs.allergies?.join(", ") || "None"}
            />
            <Row
              label="Liked foods"
              value={prefs.liked_foods?.join(", ") || "Not set"}
            />
          </dl>
        </div>
      )}
    </div>
  );
}

function Row({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div className="flex justify-between items-center text-sm">
      <dt className="text-gray-500">{label}</dt>
      <dd className="text-gray-800 font-medium">{value}</dd>
    </div>
  );
}
