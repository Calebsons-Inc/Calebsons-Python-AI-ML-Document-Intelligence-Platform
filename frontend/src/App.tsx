import { useCallback, useEffect, useMemo, useState, type FormEvent } from "react";
import {
  askQuestion,
  deleteDocument,
  DocumentItem,
  health,
  listDocuments,
  AskResponse,
  uploadDocument,
} from "./api";

type Theme = "dark" | "light";

const THEME_KEY = "calebsons-docs-theme";

function getInitialTheme(): Theme {
  const saved = localStorage.getItem(THEME_KEY);
  if (saved === "dark" || saved === "light") return saved;
  return window.matchMedia("(prefers-color-scheme: light)").matches
    ? "light"
    : "dark";
}

function formatBytes(n: number) {
  if (n < 1024) return `${n} B`;
  if (n < 1024 * 1024) return `${(n / 1024).toFixed(1)} KB`;
  return `${(n / (1024 * 1024)).toFixed(1)} MB`;
}

function StatusBadge({ status }: { status: DocumentItem["status"] }) {
  return <span className={`badge ${status}`}>{status}</span>;
}

export default function App() {
  const [theme, setTheme] = useState<Theme>(() => getInitialTheme());
  const [docs, setDocs] = useState<DocumentItem[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState<AskResponse | null>(null);
  const [dragActive, setDragActive] = useState(false);
  const [busyUpload, setBusyUpload] = useState(false);
  const [busyAsk, setBusyAsk] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [apiUp, setApiUp] = useState(false);
  const [readyCount, setReadyCount] = useState(0);
  const [vectorCount, setVectorCount] = useState(0);

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    localStorage.setItem(THEME_KEY, theme);
  }, [theme]);

  const refresh = useCallback(async () => {
    try {
      const [docRes, healthRes] = await Promise.all([listDocuments(), health()]);
      setDocs(docRes.documents);
      setApiUp(healthRes.status === "ok");
      setReadyCount(healthRes.ready);
      setVectorCount(healthRes.vectors ?? 0);
      setError(null);
    } catch {
      setApiUp(false);
      setError("Cannot reach the API. Start it on port 8000.");
    }
  }, []);

  useEffect(() => {
    void refresh();
    const id = window.setInterval(() => {
      void refresh();
    }, 2500);
    return () => window.clearInterval(id);
  }, [refresh]);

  const selected = useMemo(
    () => docs.find((d) => d.id === selectedId) ?? null,
    [docs, selectedId],
  );

  async function handleFiles(files: FileList | File[]) {
    const list = Array.from(files);
    if (!list.length) return;
    setBusyUpload(true);
    setError(null);
    try {
      for (const file of list) {
        const doc = await uploadDocument(file);
        setSelectedId(doc.id);
      }
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed");
    } finally {
      setBusyUpload(false);
    }
  }

  async function onAsk(e: FormEvent) {
    e.preventDefault();
    if (!question.trim()) return;
    setBusyAsk(true);
    setError(null);
    try {
      const res = await askQuestion(question.trim(), selectedId);
      setAnswer(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Ask failed");
    } finally {
      setBusyAsk(false);
    }
  }

  async function onDelete(id: string) {
    try {
      await deleteDocument(id);
      if (selectedId === id) setSelectedId(null);
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Delete failed");
    }
  }

  return (
    <div className="app">
      <header className="topbar">
        <div className="brand">
          <div className="brand-mark">
            Calebsons <span>Docs</span>
          </div>
          <p className="brand-sub">
            Upload files, track processing, and ask questions grounded in your
            own documents.
          </p>
        </div>
        <div className="topbar-actions">
          <button
            type="button"
            className="theme-toggle"
            onClick={() => setTheme((t) => (t === "dark" ? "light" : "dark"))}
            aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}
          >
            <span className="theme-toggle-icon" aria-hidden>
              {theme === "dark" ? "☀" : "☾"}
            </span>
            {theme === "dark" ? "Light" : "Dark"}
          </button>
          <div className="health" title="API health">
            <span className={`health-dot ${apiUp ? "" : "down"}`} />
            {apiUp
              ? `API live · ${readyCount} ready · ${vectorCount} vectors`
              : "API offline"}
          </div>
        </div>
      </header>

      <main className="workspace">
        <section className="panel">
          <div className="panel-head">
            <div>
              <h2>Library</h2>
              <p>Ingest text files for search and Q&amp;A</p>
            </div>
          </div>
          <div className="panel-body">
            <div
              className={`dropzone ${dragActive ? "active" : ""}`}
              onDragEnter={(e) => {
                e.preventDefault();
                setDragActive(true);
              }}
              onDragOver={(e) => e.preventDefault()}
              onDragLeave={() => setDragActive(false)}
              onDrop={(e) => {
                e.preventDefault();
                setDragActive(false);
                void handleFiles(e.dataTransfer.files);
              }}
            >
              <div>
                <strong>
                  {busyUpload ? "Uploading…" : "Drop documents here"}
                </strong>
                <span>
                  or click to browse · txt, md, pdf, png, jpg, and more
                </span>
              </div>
              <input
                type="file"
                multiple
                accept=".txt,.md,.csv,.json,.log,.html,.htm,.pdf,.png,.jpg,.jpeg,.webp,.tif,.tiff,.bmp,.gif"
                disabled={busyUpload}
                onChange={(e) => {
                  if (e.target.files) void handleFiles(e.target.files);
                  e.target.value = "";
                }}
              />
            </div>

            <div className="hint-row">
              <span className="chip">max 10 MB</span>
              <span className="chip">OCR + embeddings</span>
              <span className="chip">vector search</span>
            </div>

            {error ? <div className="error-banner">{error}</div> : null}

            {docs.length === 0 ? (
              <p className="empty">
                No documents yet. Upload a notes file or export to try the ask
                flow.
              </p>
            ) : (
              <ul className="doc-list">
                {docs.map((doc) => (
                  <li
                    key={doc.id}
                    className={`doc-item ${selectedId === doc.id ? "selected" : ""}`}
                    onClick={() =>
                      setSelectedId((cur) => (cur === doc.id ? null : doc.id))
                    }
                  >
                    <div className="doc-main">
                      <p className="doc-name">{doc.filename}</p>
                      <div className="doc-meta">
                        <span>{formatBytes(doc.size_bytes)}</span>
                        <span>{doc.word_count || "—"} words</span>
                        <span>{doc.chunk_count || "—"} chunks</span>
                        <span>{doc.embedding_count || "—"} vectors</span>
                        {doc.ocr_engine ? <span>{doc.ocr_engine}</span> : null}
                      </div>
                      {doc.preview ? (
                        <p className="doc-preview">{doc.preview}</p>
                      ) : null}
                      {doc.error ? (
                        <p className="doc-preview">{doc.error}</p>
                      ) : null}
                    </div>
                    <div className="doc-actions">
                      <StatusBadge status={doc.status} />
                      <button
                        type="button"
                        className="ghost-btn"
                        onClick={(e) => {
                          e.stopPropagation();
                          void onDelete(doc.id);
                        }}
                      >
                        Remove
                      </button>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </section>

        <section className="panel">
          <div className="panel-head">
            <div>
              <h2>Ask</h2>
              <p>
                {selected
                  ? `Scoped to ${selected.filename}`
                  : "Search across all ready documents"}
              </p>
            </div>
          </div>
          <div className="panel-body">
            <form className="ask-form" onSubmit={onAsk}>
              <label>
                Scope
                <select
                  value={selectedId ?? ""}
                  onChange={(e) => setSelectedId(e.target.value || null)}
                >
                  <option value="">All ready documents</option>
                  {docs.map((doc) => (
                    <option key={doc.id} value={doc.id}>
                      {doc.filename} ({doc.status})
                    </option>
                  ))}
                </select>
              </label>
              <label>
                Question
                <textarea
                  value={question}
                  onChange={(e) => setQuestion(e.target.value)}
                  placeholder="What does this document say about pricing, risks, or deadlines?"
                />
              </label>
              <button
                className="primary-btn"
                type="submit"
                disabled={busyAsk || !question.trim()}
              >
                {busyAsk ? "Searching…" : "Ask documents"}
              </button>
            </form>

            {answer ? (
              <div className="answer-block">
                {answer.retrieval ? (
                  <div className="hint-row">
                    <span className="chip">retrieval: {answer.retrieval}</span>
                  </div>
                ) : null}
                <p className="answer-text">{answer.answer}</p>
                {answer.citations.length > 0 ? (
                  <div className="citations">
                    {answer.citations.map((c) => (
                      <div
                        className="citation"
                        key={`${c.document_id}-${c.chunk_index}`}
                      >
                        <div className="citation-top">
                          <span>
                            {c.filename} · chunk {c.chunk_index + 1}
                          </span>
                          <span>score {c.score.toFixed(2)}</span>
                        </div>
                        <p>{c.excerpt}</p>
                      </div>
                    ))}
                  </div>
                ) : null}
              </div>
            ) : null}
          </div>
        </section>
      </main>

      <p className="footer-note">
        Local demo store — files stay in API memory until restart. Swap in OCR,
        embeddings, and a vector DB as the pipeline matures.
      </p>
    </div>
  );
}
