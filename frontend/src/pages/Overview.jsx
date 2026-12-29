import React, { useEffect, useState } from "react";
import Dashboard from "../components/Dashboard.jsx";
import { api } from "../services/api.js";

export default function Overview() {
  const [overview, setOverview] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api
      .getOverview()
      .then(setOverview)
      .catch((err) => setError(err.message));
  }, []);

  if (error) {
    return (
      <div className="bg-rose-50 border border-rose-200 rounded-xl p-4 text-sm text-rose-800">
        Failed to load dashboard overview: {error}
      </div>
    );
  }

  return <Dashboard overview={overview} />;
}
