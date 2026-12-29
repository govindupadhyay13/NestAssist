import React from "react";
import { AlertTriangle, CheckCircle2, Info } from "lucide-react";
import SourceCitation from "./SourceCitation.jsx";

const CONFIDENCE_STYLES = {
  high: "bg-emerald-50 text-emerald-800 border-emerald-200",
  medium: "bg-amber-50 text-amber-800 border-amber-200",
  low: "bg-rose-50 text-rose-800 border-rose-200",
};

export default function ChatMessage({ message }) {
  if (message.role === "user") {
    return (
      <div className="flex justify-end">
        <div className="max-w-2xl bg-emerald-700 text-white rounded-xl px-4 py-3 text-sm leading-relaxed">
          {message.content}
        </div>
      </div>
    );
  }

  const confidence = message.confidence || "medium";
  const isLow = confidence === "low";

  return (
    <div className="flex justify-start">
      <div className="max-w-3xl w-full bg-slate-50 border border-slate-200 rounded-xl p-4 space-y-3">
        <div className="flex items-center justify-between gap-2">
          <span className="text-xs font-semibold text-slate-700">NestAssist</span>
          <span
            className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full border text-xs font-medium capitalize ${
              CONFIDENCE_STYLES[confidence] || CONFIDENCE_STYLES.medium
            }`}
          >
            {isLow ? (
              <AlertTriangle className="w-3 h-3" />
            ) : (
              <CheckCircle2 className="w-3 h-3" />
            )}
            {confidence} confidence
          </span>
        </div>

        {isLow && (
          <div className="flex items-start gap-2 bg-rose-50 border border-rose-200 rounded-lg p-2.5 text-xs text-rose-800">
            <Info className="w-4 h-4 shrink-0 mt-0.5" />
            <span>
              Insufficient evidence in current records to answer with high confidence.
            </span>
          </div>
        )}

        <div className="text-sm text-slate-800 whitespace-pre-wrap leading-relaxed">
          {message.content}
        </div>

        {message.limitations && message.limitations.length > 0 && (
          <div className="text-xs text-slate-600 bg-white border border-slate-200 rounded-lg p-2.5">
            <div className="font-medium text-slate-700 mb-1">Limitations / Missing Info:</div>
            <ul className="list-disc list-inside space-y-0.5">
              {message.limitations.map((lim, idx) => (
                <li key={idx}>{lim}</li>
              ))}
            </ul>
          </div>
        )}

        {message.sources && message.sources.length > 0 && (
          <div className="space-y-1.5 pt-1">
            <div className="text-xs font-medium text-slate-500">Sources</div>
            <div className="grid grid-cols-1 gap-1.5">
              {message.sources.map((src, idx) => (
                <SourceCitation key={`${src.document_name}-${idx}`} source={src} />
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
