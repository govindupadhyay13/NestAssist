import React, { useEffect, useState } from "react";
import { Upload, FileText, CheckCircle2, AlertCircle } from "lucide-react";
import { api } from "../services/api.js";

export default function Documents() {
  const [docs, setDocs] = useState([]);
  const [totalChunks, setTotalChunks] = useState(0);
  const [category, setCategory] = useState("Financial Document");
  const [uploading, setUploading] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const loadDocuments = async () => {
    const res = await api.getDocuments();
    setDocs(res.documents);
    setTotalChunks(res.total_chunks);
  };

  useEffect(() => {
    loadDocuments().catch((err) => setError(err.message));
  }, []);

  const handleUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setError("");
    setMessage("");
    setUploading(true);
    try {
      const res = await api.uploadDocument(file, category);
      setMessage(res.message);
      await loadDocuments();
    } catch (err) {
      setError(err.response?.data?.detail || err.message);
    } finally {
      setUploading(false);
      e.target.value = "";
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-xl font-semibold text-slate-900">Financial Documents</h1>
          <p className="text-sm text-slate-600 mt-0.5">
            {docs.length} PDF documents indexed ({totalChunks} chunks in ChromaDB)
          </p>
        </div>

        <div className="flex items-center gap-3">
          <select
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            className="text-sm bg-slate-50 border border-slate-200 rounded-lg px-3 py-2 text-slate-700"
          >
            <option value="Insurance">Insurance</option>
            <option value="Investments">Investments</option>
            <option value="Expenses">Expenses</option>
            <option value="Summary">Summary</option>
            <option value="Financial Document">Financial Document</option>
          </select>

          <label className="inline-flex items-center gap-2 bg-emerald-700 hover:bg-emerald-800 text-white text-sm font-medium px-4 py-2 rounded-lg cursor-pointer transition-colors">
            <Upload className="w-4 h-4" />
            <span>{uploading ? "Indexing..." : "Upload PDF"}</span>
            <input
              type="file"
              accept=".pdf,application/pdf"
              className="hidden"
              onChange={handleUpload}
              disabled={uploading}
            />
          </label>
        </div>
      </div>

      {message && (
        <div className="flex items-center gap-2 bg-emerald-50 border border-emerald-200 text-emerald-800 rounded-lg p-3 text-sm">
          <CheckCircle2 className="w-4 h-4 shrink-0" />
          <span>{message}</span>
        </div>
      )}

      {error && (
        <div className="flex items-center gap-2 bg-rose-50 border border-rose-200 text-rose-800 rounded-lg p-3 text-sm">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      <div className="bg-white border border-slate-200 rounded-xl overflow-hidden shadow-2xs">
        <table className="w-full text-sm">
          <thead className="bg-slate-50 border-b border-slate-200 text-xs text-slate-500 text-left">
            <tr>
              <th className="py-3 px-4 font-medium">Document Name</th>
              <th className="py-3 px-4 font-medium">Category</th>
              <th className="py-3 px-4 font-medium">Upload Date</th>
              <th className="py-3 px-4 font-medium">Status</th>
              <th className="py-3 px-4 font-medium text-right">Chunks</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {docs.map((doc) => (
              <tr key={doc.document_id}>
                <td className="py-3 px-4 font-medium text-slate-900 flex items-center gap-2">
                  <FileText className="w-4 h-4 text-emerald-700 shrink-0" />
                  <span>{doc.document_name}</span>
                </td>
                <td className="py-3 px-4">
                  <span className="px-2 py-0.5 rounded-md bg-slate-100 text-slate-700 text-xs">
                    {doc.category}
                  </span>
                </td>
                <td className="py-3 px-4 text-xs text-slate-500">
                  {new Date(doc.upload_date).toLocaleDateString("en-IN")}
                </td>
                <td className="py-3 px-4">
                  <span className="px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-800 border border-emerald-200 text-xs capitalize">
                    {doc.status}
                  </span>
                </td>
                <td className="py-3 px-4 text-right font-medium text-slate-900">
                  {doc.chunk_count}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
