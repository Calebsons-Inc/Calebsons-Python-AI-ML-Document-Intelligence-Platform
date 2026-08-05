export type DocStatus = "queued" | "processing" | "ready" | "failed";

export type DocumentItem = {
  id: string;
  filename: string;
  content_type: string;
  size_bytes: number;
  status: DocStatus;
  created_at: string;
  updated_at: string;
  preview: string;
  word_count: number;
  error: string | null;
  chunk_count: number;
  ocr_engine?: string | null;
  embedding_count?: number;
  embedding_backend?: string | null;
  text?: string;
};

export type Citation = {
  document_id: string;
  filename: string;
  chunk_index: number;
  excerpt: string;
  score: number;
};

export type AskResponse = {
  question: string;
  answer: string;
  citations: Citation[];
  retrieval?: string;
};

export type DocumentStatus = {
  id: string;
  filename: string;
  status: DocStatus;
  stage: string;
  created_at: string;
  updated_at: string;
  chunk_count: number;
  embedding_count: number;
  ocr_engine: string | null;
  embedding_backend: string | null;
  error: string | null;
};

const API_BASE = import.meta.env.VITE_API_BASE ?? "/api";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, init);
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = body.detail ?? JSON.stringify(body);
    } catch {
      /* ignore */
    }
    throw new Error(typeof detail === "string" ? detail : "Request failed");
  }
  return res.json() as Promise<T>;
}

export function listDocuments() {
  return request<{ documents: DocumentItem[] }>("/documents");
}

export function getDocument(id: string) {
  return request<DocumentItem>(`/documents/${id}`);
}

export function getDocumentStatus(id: string) {
  return request<DocumentStatus>(`/documents/${id}/status`);
}

export async function uploadDocument(file: File) {
  const form = new FormData();
  form.append("file", file);
  return request<DocumentItem>("/documents/upload", {
    method: "POST",
    body: form,
  });
}

export function deleteDocument(id: string) {
  return request<{ ok: boolean }>(`/documents/${id}`, { method: "DELETE" });
}

export function askQuestion(question: string, documentId?: string | null) {
  return request<AskResponse>("/ask", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      question,
      document_id: documentId || null,
    }),
  });
}

export function health() {
  return request<{
    status: string;
    documents: number;
    ready: number;
    vectors?: number;
  }>("/health");
}
