import axios from "axios";

const client = axios.create({
  baseURL: "/api",
  timeout: 30000,
});

export const formatINR = (value) =>
  new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 0,
  }).format(value ?? 0);

export const api = {
  getHealth: () => client.get("/health").then((r) => r.data),
  getOverview: () => client.get("/dashboard/overview").then((r) => r.data),
  getExpenses: () => client.get("/dashboard/expenses").then((r) => r.data),
  getPortfolio: () => client.get("/dashboard/portfolio").then((r) => r.data),
  getDocuments: () => client.get("/documents").then((r) => r.data),
  uploadDocument: (file, category = "Financial Document") => {
    const formData = new FormData();
    formData.append("file", file);
    formData.append("category", category);
    return client
      .post("/documents/upload", formData, {
        headers: { "Content-Type": "multipart/form-data" },
      })
      .then((r) => r.data);
  },
  getChatHistory: (conversationId) =>
    client
      .get(`/chat/history/${encodeURIComponent(conversationId)}`, {
        params: { family_id: "sharma_family" },
      })
      .then((r) => r.data),
  sendChat: (message, conversationId) =>
    client
      .post("/chat", {
        message,
        family_id: "sharma_family",
        conversation_id: conversationId,
      })
      .then((r) => r.data),
  getEvaluation: () => client.get("/evaluation").then((r) => r.data),
  runEvaluation: () => client.post("/evaluation/run").then((r) => r.data),
};
