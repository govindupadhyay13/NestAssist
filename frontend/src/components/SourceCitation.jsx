import React, { useState } from "react";
import { FileText, ChevronDown, ChevronUp } from "lucide-react";

export default function SourceCitation({ source }) {
  const [open, setOpen] = useState(false);

  return (
    <div className="border border-slate-200 bg-white rounded-lg px-3 py-2 text-xs">
      <button
        type="button"
        onClick={() => setOpen((prev) => !prev)}
        className="w-full flex items-center justify-between gap-2 text-left text-slate-700 hover:text-slate-900"
      >
        <span className="flex items-center gap-1.5 font-medium">
          <FileText className="w-3.5 h-3.5 text-emerald-700" />
          {source.document_name} (Page {source.page_number})
        </span>
        {open ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
      </button>
      {open && (
        <p className="mt-2 pt-2 border-t border-slate-100 text-slate-600 leading-relaxed">
          {source.excerpt}
        </p>
      )}
    </div>
  );
}
