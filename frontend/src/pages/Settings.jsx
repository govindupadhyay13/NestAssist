import React, { useEffect, useState } from "react";
import { api } from "../services/api.js";

export default function Settings() {
  const [health, setHealth] = useState(null);

  useEffect(() => {
    api.getHealth().then(setHealth).catch(() => {});
  }, []);

  return (
    <div className="space-y-6 max-w-3xl">
      <div>
        <h1 className="text-xl font-semibold text-slate-900">Settings &amp; Profile</h1>
        <p className="text-sm text-slate-600 mt-0.5">
          Demo family profile and backend AI service status.
        </p>
      </div>

      <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-2xs space-y-3">
        <h2 className="text-sm font-semibold text-slate-900">Synthetic Family Profile</h2>
        <div className="text-sm text-slate-700 space-y-1">
          <div>• Rahul Sharma (Primary Earner, Age 36)</div>
          <div>• Priya Sharma (Co-Earner, Age 34)</div>
          <div>• Aarav Sharma (Dependent Child, Age 7)</div>
        </div>
        <p className="text-xs text-slate-500 pt-2 border-t border-slate-100">
          Demo environment — all financial data is synthetic. No real WealthNest accounts or
          credentials are connected.
        </p>
      </div>

      <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-2xs space-y-2">
        <h2 className="text-sm font-semibold text-slate-900">System &amp; AI Configuration</h2>
        {health ? (
          <div className="text-sm text-slate-700 space-y-1">
            <div>
              API Status: <span className="text-emerald-700 font-medium">{health.status}</span>
            </div>
            <div>
              Gemini API Key:{" "}
              <span className={health.gemini_configured ? "text-emerald-700 font-medium" : "text-amber-700 font-medium"}>
                {health.gemini_configured ? "Configured" : "Not configured (set GEMINI_API_KEY in backend/.env)"}
              </span>
            </div>
            <div>Gemini Model: {health.gemini_model}</div>
            <div>Embedding Model: {health.embedding_model}</div>
          </div>
        ) : (
          <div className="text-sm text-slate-500">Checking backend health...</div>
        )}
      </div>
    </div>
  );
}
