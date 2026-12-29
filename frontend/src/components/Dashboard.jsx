import React from "react";
import { Link } from "react-router-dom";
import { Sparkles, ArrowRight, CalendarClock } from "lucide-react";
import { formatINR } from "../services/api.js";
import PortfolioChart from "./PortfolioChart.jsx";

export default function Dashboard({ overview }) {
  if (!overview) {
    return (
      <div className="bg-slate-50 border border-slate-200 rounded-xl p-6 text-sm text-slate-600">
        Loading family financial overview...
      </div>
    );
  }

  const summaryCards = [
    {
      label: "Total Net Worth",
      value: formatINR(overview.total_net_worth),
      sub: "Assets minus home loan",
    },
    {
      label: "Total Assets",
      value: formatINR(overview.total_assets),
      sub: "Bank + Mutual Funds + Equity + PPF",
    },
    {
      label: "Total Liabilities",
      value: formatINR(overview.total_liabilities),
      sub: "Home loan outstanding",
    },
    {
      label: "Monthly Savings",
      value: formatINR(overview.monthly_savings),
      sub: `Income ${formatINR(overview.monthly_income)} / Exp ${formatINR(overview.latest_monthly_expenses)}`,
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-slate-900">
            Good evening, {overview.greeting_name}
          </h1>
          <p className="text-sm text-slate-600 mt-0.5">
            Here is your family&apos;s financial overview.
          </p>
        </div>

        <Link
          to="/assistant"
          className="inline-flex items-center gap-2 bg-emerald-700 hover:bg-emerald-800 text-white text-sm font-medium px-4 py-2.5 rounded-lg transition-colors self-start"
        >
          <Sparkles className="w-4 h-4" />
          <span>Ask NestAssist</span>
          <ArrowRight className="w-4 h-4" />
        </Link>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        {summaryCards.map((card) => (
          <div
            key={card.label}
            className="bg-white border border-slate-200 rounded-xl p-5 shadow-2xs"
          >
            <div className="text-xs font-medium text-slate-500">{card.label}</div>
            <div className="text-2xl font-semibold text-slate-900 mt-1.5">
              {card.value}
            </div>
            <div className="text-xs text-slate-500 mt-1.5">{card.sub}</div>
          </div>
        ))}
      </div>

      <PortfolioChart
        allocation={overview.asset_allocation}
        monthlyExpenses={overview.monthly_expense_chart}
      />

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="bg-slate-50 border border-slate-200 rounded-xl p-5">
          <div className="flex items-center gap-2 mb-3">
            <Sparkles className="w-4 h-4 text-emerald-700" />
            <h3 className="text-sm font-semibold text-slate-900">
              Your financial snapshot
            </h3>
          </div>
          <div className="space-y-3">
            {overview.insights.map((item) => (
              <div
                key={item.title}
                className="bg-white border border-slate-200 rounded-lg p-3.5"
              >
                <div className="text-xs font-semibold text-slate-900">{item.title}</div>
                <div className="text-xs text-slate-600 mt-1 leading-relaxed">
                  {item.detail}
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="lg:col-span-2 bg-white border border-slate-200 rounded-xl p-5 shadow-2xs space-y-5">
          <div>
            <h3 className="text-sm font-semibold text-slate-900 mb-3">
              Recent Financial Activity
            </h3>
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-slate-200 text-xs text-slate-500 text-left">
                    <th className="pb-2 font-medium">Date</th>
                    <th className="pb-2 font-medium">Description</th>
                    <th className="pb-2 font-medium">Category</th>
                    <th className="pb-2 font-medium text-right">Amount</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {overview.recent_transactions.map((tx) => (
                    <tr key={tx.id}>
                      <td className="py-2.5 text-xs text-slate-500">{tx.date}</td>
                      <td className="py-2.5 text-slate-800">{tx.description}</td>
                      <td className="py-2.5">
                        <span className="inline-block px-2 py-0.5 rounded-md bg-slate-100 text-slate-700 text-xs">
                          {tx.category}
                        </span>
                      </td>
                      <td
                        className={`py-2.5 text-right font-medium ${
                          tx.amount >= 0 ? "text-emerald-700" : "text-slate-900"
                        }`}
                      >
                        {tx.amount >= 0 ? "+" : "-"}
                        {formatINR(Math.abs(tx.amount))}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <div className="pt-4 border-t border-slate-200">
            <div className="flex items-center gap-2 mb-2.5">
              <CalendarClock className="w-4 h-4 text-slate-600" />
              <h4 className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                Upcoming Obligations
              </h4>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              {overview.upcoming_obligations.map((ob) => (
                <div
                  key={ob.title}
                  className="bg-slate-50 border border-slate-200 rounded-lg p-3"
                >
                  <div className="text-xs font-medium text-slate-900">{ob.title}</div>
                  <div className="text-xs text-slate-500 mt-1">
                    Due {ob.due_date} ({ob.frequency})
                  </div>
                  <div className="text-sm font-semibold text-slate-900 mt-1">
                    {formatINR(ob.amount)}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
