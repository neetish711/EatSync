"use client";
import { useGroceries } from "@/hooks/useGroceries";

export default function GroceriesPage() {
  const token = undefined;
  const { cart, loading, approveCart, rejectCart } = useGroceries(token);

  if (loading) return <div className="p-6 text-gray-500 text-sm">Loading...</div>;

  return (
    <div className="p-6 max-w-2xl">
      <h1 className="text-2xl font-bold mb-6">Grocery Cart</h1>

      {!cart ? (
        <div className="bg-gray-50 rounded-xl border border-gray-200 p-8 text-center">
          <p className="text-gray-500 mb-2">No pending grocery cart.</p>
          <p className="text-sm text-gray-400">
            Send &ldquo;generate grocery list&rdquo; on WhatsApp to create one.
          </p>
        </div>
      ) : (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <span className={`text-sm px-2 py-1 rounded-full font-medium ${
              cart.status === "pending_approval"
                ? "bg-yellow-100 text-yellow-700"
                : cart.status === "approved"
                ? "bg-green-100 text-green-700"
                : "bg-gray-100 text-gray-600"
            }`}>
              {cart.status.replace("_", " ").toUpperCase()}
            </span>
            <span className="text-sm text-gray-500">
              Week of {new Date(cart.week_start_date).toLocaleDateString("en-IN")}
            </span>
          </div>

          {Object.entries(groupByCategory(cart.items)).map(([cat, items]) => (
            <div key={cat} className="bg-white rounded-xl border border-gray-200 p-4">
              <h3 className="font-medium text-gray-700 mb-2">{cat}</h3>
              <ul className="space-y-1">
                {items.map((item, i) => (
                  <li key={i} className="flex justify-between text-sm text-gray-600">
                    <span>{item.name} — {item.quantity}</span>
                    <span className="text-gray-400">₹{item.estimated_price_inr}</span>
                  </li>
                ))}
              </ul>
            </div>
          ))}

          <div className="bg-green-50 rounded-xl border border-green-200 p-4 text-center">
            <span className="text-lg font-bold text-green-700">
              Total: ₹{cart.estimated_cost_inr?.toFixed(0)}
            </span>
          </div>

          {cart.status === "pending_approval" && (
            <div className="flex gap-3">
              <button
                onClick={approveCart}
                className="flex-1 bg-green-600 text-white py-2 rounded-lg font-medium hover:bg-green-700 transition-colors"
              >
                ✅ Approve Order
              </button>
              <button
                onClick={rejectCart}
                className="flex-1 bg-red-50 text-red-600 border border-red-200 py-2 rounded-lg font-medium hover:bg-red-100 transition-colors"
              >
                ❌ Reject
              </button>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

function groupByCategory(items: { name: string; quantity: string; category: string; estimated_price_inr: number }[]) {
  return items.reduce<Record<string, typeof items>>((acc, item) => {
    const cat = item.category?.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase()) ?? "Other";
    acc[cat] = [...(acc[cat] ?? []), item];
    return acc;
  }, {});
}
