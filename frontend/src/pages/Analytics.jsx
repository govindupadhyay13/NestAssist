import React, { useEffect, useState } from "react";
import { Play, Loader2 } from "lucide-react";
import { api, formatINR } from "../services/api.js";

export default function Analytics() {
  const [expenses, setExpenses] = useState(null);
  const [evalReport, setEvalReport] = useState(null);
  const [runningEval, setRunningEval] = useState(false);

  useEffect(() => {
    api.getExpenses().then(setExpenses).catch(() => {});
    api.getEvaluation().then(setEvalReport).catch(() => {});
  }, []);

  const handleRunEval = async () => {
    setRunningEval(true);
    try {
      const report = await api.runEvaluation();
      setEvalReport(report);
    } finally {
      setRunningEval(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold text-slate-900">Analytics &amp; RAG Evaluation</h1>
        <p className="text-sm text-slate-600 mt-0.5">
          6-month category breakdown and automated retrieval + calculation evaluation metrics.
        </p>
      </div>

      {expenses && (
        <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-2xs">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-sm font-semibold text-slate-900">
              6-Month Expense Breakdown by Category
            </h2>
            <span className="text-xs text-slate-500">
              Avg Monthly Spend: {formatINR(expenses.average_monthly_spend)}
            </span>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-slate-200 text-xs text-slate-500 text-left">
                  <th className="pb-2 font-medium">Category</th>
                  <th className="pb-2 font-medium text-right">6-Month Total</th>
                  <th className="pb-2 font-medium text-right">Monthly Avg</th>
                  <th className="pb-2 font-medium text-right">Share</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {expenses.category_totals.map((cat) => (
                  <tr key={cat.category}>
                    <td className="py-2.5 text-slate-900 font-medium">{cat.category}</td>
                    <td className="py-2.5 text-right">{formatINR(cat.total)}</td>
                    <td className="py-2.5 text-right text-slate-600">
                      {formatINR(cat.average_monthly)}
                    </td>
                    <td className="py-2.5 text-right text-emerald-700 font-medium">
                      {cat.share_pct}%
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-2xs space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-sm font-semibold text-slate-900">
              RAG &amp; Deterministic Tool Evaluation
            </h2>
            <p className="text-xs text-slate-500">
              Measured against {evalReport?.total_cases ?? 11} benchmark questions
            </p>
          </div>
          <button
            type="button"
            onClick={handleRunEval}
            disabled={runningEval}
            className="inline-flex items-center gap-2 bg-emerald-700 hover:bg-emerald-800 text-white text-xs font-medium px-3.5 py-2 rounded-lg"
          >
            {runningEval ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Play className="w-3.5 h-3.5" />}
            <span>Run Evaluation</span>
          </button>
        </div>

        {evalReport && (
          <>
            <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
              <div className="bg-slate-50 border border-slate-200 rounded-lg p-3">
                <div className="text-xs text-slate-500">Expected-Source Recall</div>
                <div className="text-lg font-semibold text-slate-900">
                  {Math.round(evalReport.retrieval_expected_source_recall * 100)}%
                </div>
              </div>
              <div className="bg-slate-50 border border-slate-200 rounded-lg p-3">
                <div className="text-xs text-slate-500">Retrieval Precision</div>
                <div className="text-lg font-semibold text-slate-900">
                  {Math.round(evalReport.retrieval_precision * 100)}%
                </div>
              </div>
              <div className="bg-slate-50 border border-slate-200 rounded-lg p-3">
                <div className="text-xs text-slate-500">Calculation Accuracy</div>
                <div className="text-lg font-semibold text-emerald-700">
                  {Math.round(evalReport.deterministic_calculation_accuracy * 100)}%
                </div>
              </div>
              <div className="bg-slate-50 border border-slate-200 rounded-lg p-3">
                <div className="text-xs text-slate-500">Citation Validity</div>
                <div className="text-lg font-semibold text-slate-900">
                  {Math.round(evalReport.citation_validity_rate * 100)}%
                </div>
              </div>
              <div className="bg-slate-50 border border-slate-200 rounded-lg p-3">
                <div className="text-xs text-slate-500">Grounded Answer Check</div>
                <div className="text-lg font-semibold text-slate-900">
                  {Math.round(evalReport.grounded_answer_correctness * 100)}%
                </div>
              </div>
              <div className="bg-slate-50 border border-slate-200 rounded-lg p-3">
                <div className="text-xs text-slate-500">Abstention Accuracy</div>
                <div className="text-lg font-semibold text-slate-900">
                  {Math.round(evalReport.unsupported_query_abstention_accuracy * 100)}%
                </div>
              </div>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr className="border-b border-slate-200 text-slate-500 text-left">
                    <th className="pb-2 font-medium">Question</th>
                    <th className="pb-2 font-medium">Expected Source</th>
                    <th className="pb-2 font-medium">Top Retrieved</th>
                    <th className="pb-2 font-medium text-right">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {evalReport.results.map((r) => (
                    <tr key={r.case_id}>
                      <td className="py-2 text-slate-800">{r.question}</td>
                      <td className="py-2 text-slate-500">
                        {r.expected_source || "Unsupported (reject)"}
                      </td>
                      <td className="py-2 text-slate-600">
                        {r.retrieved_sources.join(", ") || "None"}
                      </td>
                      <td className="py-2 text-right font-medium">
                        <span
                          className={
                            r.source_hit ? "text-emerald-700" : "text-rose-700"
                          }
                        >
                          {r.source_hit ? "Pass" : "Miss"}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
