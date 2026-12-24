"use client";

import React, { useState, useEffect, useRef } from "react";
import { useSession, signOut } from "next-auth/react";
import {
  Plus,
  FileText,
  Database,
  CheckCircle2,
  RefreshCw,
  Loader2,
  Table2,
  PanelLeftClose,
  PanelLeftOpen,
  MessageSquare,
  Trash2,
  Paperclip,
  ArrowUp,
  LogOut,
} from "lucide-react";
import ReactMarkdown from "react-markdown";
import DataChart from "@/components/DataChart";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

interface Message {
  role: "user" | "assistant";
  content: string;
  route?: string;
  sql_query?: string | null;
  sql_result?: Record<string, any>[];
  sources?: string[];
  eval_status?: string;
  retries?: number;
}

interface ChatSession {
  id: string;
  title: string;
  messages: Message[];
  updatedAt: number;
}

const STORAGE_KEY = "nuralyf_studio_sessions_v1";

export default function Home() {
  const { data: session } = useSession();
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [sessions, setSessions] = useState<ChatSession[]>([]);
  const [activeId, setActiveId] = useState<string | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);

  const [attachOpen, setAttachOpen] = useState(false);
  const [uploading, setUploading] = useState<"pdf" | "csv" | null>(null);
  const [uploadStatus, setUploadStatus] = useState<string | null>(null);
  const [tablesSchema, setTablesSchema] = useState<string>("Memuat skema...");
  const [showSchema, setShowSchema] = useState(false);

  const endRef = useRef<HTMLDivElement>(null);
  const attachRef = useRef<HTMLDivElement>(null);

  // Load saved sessions from localStorage
  useEffect(() => {
    try {
      const saved =
        localStorage.getItem(STORAGE_KEY) ||
        localStorage.getItem("omni_hub_sessions_v1");
      if (saved) {
        const parsed: ChatSession[] = JSON.parse(saved);
        setSessions(parsed);
        if (parsed.length > 0) {
          setActiveId(parsed[0].id);
          setMessages(parsed[0].messages);
        }
      }
    } catch {
      // ignore storage errors
    }
    fetchTables();
  }, []);

  // Save sessions to localStorage
  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(sessions));
    } catch {
      // ignore storage errors
    }
  }, [sessions]);

  // Close attach popover on outside click
  useEffect(() => {
    const handleClick = (e: MouseEvent) => {
      if (attachRef.current && !attachRef.current.contains(e.target as Node)) {
        setAttachOpen(false);
      }
    };
    document.addEventListener("mousedown", handleClick);
    return () => document.removeEventListener("mousedown", handleClick);
  }, []);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  const fetchTables = async () => {
    try {
      const res = await fetch(`${API_URL}/v1/data/tables`);
      const data = await res.json();
      setTablesSchema(data.schema || "Belum ada tabel CSV yang diunggah.");
    } catch {
      setTablesSchema("Backend belum terhubung (pastikan uvicorn berjalan).");
    }
  };

  const handleNewChat = () => {
    setActiveId(null);
    setMessages([]);
    setInput("");
    setUploadStatus(null);
  };

  const handleSelectSession = (session: ChatSession) => {
    setActiveId(session.id);
    setMessages(session.messages);
    setUploadStatus(null);
  };

  const handleDeleteSession = (e: React.MouseEvent, id: string) => {
    e.stopPropagation();
    const filtered = sessions.filter((s) => s.id !== id);
    setSessions(filtered);
    if (activeId === id) {
      setActiveId(null);
      setMessages([]);
    }
  };

  const handleFileUpload = async (
    e: React.ChangeEvent<HTMLInputElement>,
    type: "pdf" | "csv"
  ) => {
    const file = e.target.files?.[0];
    if (!file) return;

    setAttachOpen(false);
    setUploading(type);
    setUploadStatus(null);
    const formData = new FormData();
    formData.append("file", file);

    try {
      const res = await fetch(`${API_URL}/v1/ingest/${type}`, {
        method: "POST",
        body: formData,
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Gagal mengunggah file.");

      if (type === "csv") {
        setUploadStatus(
          `CSV dimuat: ${data.data.table_name} (${data.data.rows} baris)`
        );
        fetchTables();
      } else {
        setUploadStatus(
          `PDF diindeks: ${data.data.filename} (${data.data.chunks} chunks)`
        );
      }
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Terjadi kesalahan.";
      setUploadStatus(`Error: ${msg}`);
    } finally {
      setUploading(null);
      e.target.value = "";
    }
  };

  const updateSessionMessages = (
    sessionId: string,
    newMsgs: Message[],
    titleCandidate?: string
  ) => {
    setSessions((prev) => {
      const exists = prev.find((s) => s.id === sessionId);
      if (exists) {
        return [
          { ...exists, messages: newMsgs, updatedAt: Date.now() },
          ...prev.filter((s) => s.id !== sessionId),
        ];
      }
      const newSession: ChatSession = {
        id: sessionId,
        title: (titleCandidate || "Percakapan baru").slice(0, 36),
        messages: newMsgs,
        updatedAt: Date.now(),
      };
      return [newSession, ...prev];
    });
  };

  const handleSend = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    const query = input.trim();
    if (!query || loading) return;

    const currentId = activeId || `chat-${Date.now()}`;
    if (!activeId) setActiveId(currentId);

    const historyPayload = messages.slice(-6).map((m) => ({
      role: m.role,
      content: m.content,
    }));

    const userMsg: Message = { role: "user", content: query };
    const nextMsgs = [...messages, userMsg];
    setMessages(nextMsgs);
    updateSessionMessages(currentId, nextMsgs, query);

    setInput("");
    setLoading(true);

    try {
      const res = await fetch(`${API_URL}/v1/query`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query, history: historyPayload }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Gagal memproses pertanyaan.");

      const assistantMsg: Message = {
        role: "assistant",
        content: data.answer || "Tidak ada jawaban yang dihasilkan.",
        route: data.route,
        sql_query: data.sql_query,
        sql_result: data.sql_result || [],
        sources: data.sources || [],
        eval_status: data.eval_status,
        retries: data.retries,
      };
      const finalMsgs = [...nextMsgs, assistantMsg];
      setMessages(finalMsgs);
      updateSessionMessages(currentId, finalMsgs);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Gagal terhubung ke API.";
      const errMsgs = [
        ...nextMsgs,
        { role: "assistant" as const, content: `⚠️ Error: ${msg}` },
      ];
      setMessages(errMsgs);
      updateSessionMessages(currentId, errMsgs);
    } finally {
      setLoading(false);
    }
  };

  const routeBadgeColor = (route?: string) => {
    if (route === "rag") return "bg-emerald-500/15 text-emerald-300 border-emerald-500/30";
    if (route === "sql") return "bg-sky-500/15 text-sky-300 border-sky-500/30";
    if (route === "eda") return "bg-amber-500/15 text-amber-300 border-amber-500/30";
    if (route === "web") return "bg-rose-500/15 text-rose-300 border-rose-500/30";
    return "bg-violet-500/15 text-violet-300 border-violet-500/30";
  };

  return (
    <div className="flex h-screen bg-[#131314] text-[#e3e3e3] font-sans overflow-hidden">
      {/* Sidebar Kiri Ala Gemini */}
      <aside
        className={`${
          sidebarOpen ? "w-68" : "w-0 overflow-hidden"
        } transition-all duration-200 bg-[#1e1f20] flex flex-col shrink-0 border-r border-white/5`}
      >
        <div className="p-3 flex items-center justify-between">
          <div className="flex items-center gap-2 px-2 py-1">
            <img
              src="/logo.png"
              alt="Nuralyf Studio"
              className="h-5 w-5 object-contain"
            />
            <span className="font-medium text-sm tracking-tight text-white">
              Nuralyf Studio
            </span>
          </div>
          <button
            onClick={() => setSidebarOpen(false)}
            className="p-1.5 rounded-full text-zinc-400 hover:text-white hover:bg-white/10 transition"
            title="Tutup sidebar"
          >
            <PanelLeftClose className="h-4 w-4" />
          </button>
        </div>

        <div className="px-3 pb-3">
          <button
            onClick={handleNewChat}
            className="w-full flex items-center gap-2.5 px-3.5 py-2.5 rounded-full bg-[#282a2c] hover:bg-[#333537] text-sm text-zinc-100 transition cursor-pointer"
          >
            <Plus className="h-4 w-4 text-zinc-300" />
            <span>Percakapan baru</span>
          </button>
        </div>

        {/* Toggle Koleksi / Skema DuckDB */}
        <div className="px-3 pb-2">
          <button
            onClick={() => setShowSchema(!showSchema)}
            className="w-full flex items-center justify-between px-3 py-2 rounded-lg text-xs text-zinc-300 hover:bg-white/5 transition cursor-pointer"
          >
            <span className="flex items-center gap-2">
              <Database className="h-3.5 w-3.5 text-sky-400" />
              Koleksi Data (DuckDB)
            </span>
            <span className="text-[10px] text-zinc-500">
              {showSchema ? "Sembunyi" : "Lihat"}
            </span>
          </button>
          {showSchema && (
            <div className="mt-1.5 mx-1 p-2.5 rounded-lg bg-[#131314] border border-white/10 text-[11px] font-mono text-zinc-400 max-h-40 overflow-y-auto whitespace-pre-wrap">
              <div className="flex justify-end mb-1">
                <button
                  onClick={fetchTables}
                  className="text-zinc-500 hover:text-zinc-200 transition"
                  title="Refresh Skema"
                >
                  <RefreshCw className="h-3 w-3" />
                </button>
              </div>
              {tablesSchema}
            </div>
          )}
        </div>

        {/* Riwayat Percakapan */}
        <div className="flex-1 overflow-y-auto px-3 py-2 space-y-1">
          <div className="px-3 pb-1.5 text-[11px] font-medium text-zinc-500 uppercase tracking-wider">
            Semua
          </div>
          {sessions.length === 0 ? (
            <p className="px-3 py-2 text-xs text-zinc-500">
              Belum ada riwayat percakapan.
            </p>
          ) : (
            sessions.map((s) => (
              <div
                key={s.id}
                onClick={() => handleSelectSession(s)}
                className={`group flex items-center justify-between gap-2 px-3 py-2 rounded-full text-xs cursor-pointer transition ${
                  activeId === s.id
                    ? "bg-[#004a77]/45 text-sky-200 font-medium"
                    : "text-zinc-300 hover:bg-white/5"
                }`}
              >
                <span className="flex items-center gap-2 truncate">
                  <MessageSquare className="h-3.5 w-3.5 shrink-0 opacity-70" />
                  <span className="truncate">{s.title}</span>
                </span>
                <button
                  onClick={(e) => handleDeleteSession(e, s.id)}
                  className="opacity-0 group-hover:opacity-100 text-zinc-400 hover:text-rose-400 transition shrink-0"
                  title="Hapus chat"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </div>
            ))
          )}
        </div>

        {/* Footer Profil Google + Logout */}
        <div className="p-3 border-t border-white/5 flex items-center justify-between gap-2 text-xs text-zinc-300">
          <div className="flex items-center gap-2.5 min-w-0">
            {session?.user?.image ? (
              <img
                src={session.user.image}
                alt={session.user.name || "User"}
                referrerPolicy="no-referrer"
                className="h-7 w-7 rounded-full shrink-0 object-cover"
              />
            ) : (
              <div className="h-7 w-7 rounded-full bg-gradient-to-br from-sky-500 to-teal-400 text-[#131314] font-semibold flex items-center justify-center shrink-0">
                {(session?.user?.name || "N").charAt(0).toUpperCase()}
              </div>
            )}
            <div className="min-w-0">
              <div className="font-medium truncate">
                {session?.user?.name || "Nuralyf Studio"}
              </div>
              <div className="text-[10px] text-zinc-500 truncate">
                {session?.user?.email || "Authenticated"}
              </div>
            </div>
          </div>
          <button
            onClick={() => signOut({ callbackUrl: "/login" })}
            className="p-1.5 rounded-lg text-zinc-400 hover:text-rose-400 hover:bg-white/5 transition shrink-0 cursor-pointer"
            title="Keluar"
          >
            <LogOut className="h-4 w-4" />
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <main className="flex-1 flex flex-col min-w-0 relative">
        {/* Minimal Top Header */}
        <header className="h-14 px-4 flex items-center justify-between shrink-0">
          <div className="flex items-center gap-2">
            {!sidebarOpen && (
              <button
                onClick={() => setSidebarOpen(true)}
                className="p-2 rounded-full text-zinc-400 hover:text-white hover:bg-white/10 transition"
                title="Buka sidebar"
              >
                <PanelLeftOpen className="h-4 w-4" />
              </button>
            )}
            <span className="text-sm font-medium text-zinc-200 px-2">
              Nuralyf Studio
            </span>
          </div>
          <span className="text-[11px] text-zinc-500 font-mono hidden sm:inline">
            FastAPI • LangGraph • DuckDB • ChromaDB
          </span>
        </header>

        {/* Scrollable Chat Stream */}
        <div className="flex-1 overflow-y-auto px-4 pb-36">
          <div className="max-w-3xl mx-auto space-y-6 pt-4">
            {messages.length === 0 ? (
              <div className="pt-20 pb-8 text-center space-y-4">
                <div className="inline-flex h-14 w-14 rounded-2xl bg-sky-500/10 border border-sky-500/20 items-center justify-center p-2.5">
                  <img
                    src="/logo.png"
                    alt="Nuralyf Studio"
                    className="h-full w-full object-contain"
                  />
                </div>
                <h1 className="text-2xl sm:text-3xl font-medium tracking-tight text-zinc-100">
                  Halo, ada yang bisa saya bantu analisis?
                </h1>
                <p className="text-sm text-zinc-400 max-w-md mx-auto">
                  Klik tombol <strong className="text-zinc-200">+</strong> di bawah untuk mengunggah PDF atau CSV, lalu tanyakan apa saja. Agen AI akan memilih rute terbaik otomatis.
                </p>
                <div className="flex flex-wrap justify-center gap-2 pt-3">
                  {[
                    "Tampilkan jumlah aktivitas per PIC",
                    "Lakukan EDA lengkap pada tabel CSV",
                    "Berapa kurs rupiah terhadap dolar AS terbaru?",
                  ].map((prompt, i) => (
                    <button
                      key={i}
                      onClick={() => setInput(prompt)}
                      className="px-3.5 py-2 rounded-full bg-[#1e1f20] hover:bg-[#282a2c] border border-white/5 text-xs text-zinc-300 transition cursor-pointer"
                    >
                      {prompt}
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              messages.map((msg, idx) => (
                <div
                  key={idx}
                  className={`flex gap-3 ${
                    msg.role === "user" ? "justify-end" : "justify-start"
                  }`}
                >
                  {msg.role === "assistant" && (
                    <div className="h-7 w-7 rounded-full bg-sky-500/10 border border-sky-500/20 flex items-center justify-center shrink-0 mt-0.5 p-1">
                      <img
                        src="/logo.png"
                        alt="Nuralyf"
                        className="h-full w-full object-contain"
                      />
                    </div>
                  )}

                  <div
                    className={
                      msg.role === "user"
                        ? "max-w-[80%] rounded-3xl bg-[#282a2c] px-5 py-3 text-sm text-zinc-100 leading-relaxed"
                        : "flex-1 min-w-0 text-sm text-zinc-200 leading-relaxed space-y-3"
                    }
                  >
                    {/* Badges Route & Evaluator */}
                    {msg.role === "assistant" && msg.route && (
                      <div className="flex flex-wrap items-center gap-2">
                        <span
                          className={`text-[10px] font-medium px-2.5 py-0.5 rounded-full border uppercase tracking-wider ${routeBadgeColor(
                            msg.route
                          )}`}
                        >
                          {msg.route}
                        </span>
                        {msg.eval_status && (
                          <span className="text-[10px] font-medium px-2.5 py-0.5 rounded-full border border-white/10 bg-[#1e1f20] text-zinc-300 flex items-center gap-1">
                            <CheckCircle2 className="h-3 w-3 text-emerald-400" />
                            {msg.eval_status}
                            {typeof msg.retries === "number" && msg.retries > 0
                              ? ` (retry: ${msg.retries})`
                              : ""}
                          </span>
                        )}
                      </div>
                    )}

                    <div className="space-y-2.5 [&_ul]:list-disc [&_ul]:pl-5 [&_ol]:list-decimal [&_ol]:pl-5 [&_strong]:font-semibold [&_strong]:text-white [&_a]:text-sky-400 [&_a]:underline">
                      <ReactMarkdown>{msg.content}</ReactMarkdown>
                    </div>

                    {/* Auto Chart Visualization */}
                    {msg.sql_result && msg.sql_result.length >= 2 && (
                      <DataChart data={msg.sql_result} />
                    )}

                    {/* SQL Query Preview */}
                    {msg.sql_query && (
                      <details className="rounded-xl bg-[#1e1f20] border border-white/5 px-3.5 py-2.5">
                        <summary className="text-[11px] uppercase tracking-wider text-sky-400 font-medium flex items-center gap-1.5 cursor-pointer select-none">
                          <Table2 className="h-3.5 w-3.5" />
                          Lihat Query SQL
                        </summary>
                        <pre className="mt-2 text-xs font-mono text-zinc-300 overflow-x-auto">
                          {msg.sql_query}
                        </pre>
                      </details>
                    )}

                    {/* Sources */}
                    {msg.sources && msg.sources.length > 0 && (
                      <div className="flex flex-wrap gap-1.5 pt-1">
                        {msg.sources.map((src, sIdx) => (
                          <span
                            key={sIdx}
                            className="text-[11px] px-2.5 py-0.5 rounded-full bg-[#1e1f20] text-zinc-400 border border-white/5"
                          >
                            {src}
                          </span>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              ))
            )}

            {loading && (
              <div className="flex gap-3 items-center text-sm text-zinc-400">
                <div className="h-7 w-7 rounded-full bg-sky-500/15 border border-sky-500/25 flex items-center justify-center shrink-0">
                  <Loader2 className="h-3.5 w-3.5 text-sky-400 animate-spin" />
                </div>
                <span>Agen sedang menganalisis data Anda...</span>
              </div>
            )}

            <div ref={endRef} />
          </div>
        </div>

        {/* Floating Pill Input Bar Ala Gemini */}
        <div className="absolute bottom-0 inset-x-0 bg-gradient-to-t from-[#131314] via-[#131314]/95 to-transparent pt-6 pb-4 px-4">
          <div className="max-w-3xl mx-auto">
            {uploadStatus && (
              <div className="mb-2 px-3.5 py-1.5 rounded-full bg-[#1e1f20] border border-white/10 text-xs text-zinc-300 inline-flex items-center gap-2">
                <Paperclip className="h-3 w-3 text-sky-400" />
                {uploadStatus}
              </div>
            )}

            <form
              onSubmit={handleSend}
              className="relative flex items-center gap-2 rounded-full bg-[#1e1f20] border border-white/10 px-3 py-2 shadow-2xl focus-within:border-white/25 transition"
            >
              {/* Attach Button (+) */}
              <div ref={attachRef} className="relative">
                <button
                  type="button"
                  onClick={() => setAttachOpen((v) => !v)}
                  disabled={uploading !== null}
                  className="h-9 w-9 rounded-full flex items-center justify-center text-zinc-300 hover:bg-white/10 transition cursor-pointer"
                  title="Unggah PDF atau CSV"
                >
                  {uploading ? (
                    <Loader2 className="h-4 w-4 animate-spin text-sky-400" />
                  ) : (
                    <Plus className="h-5 w-5" />
                  )}
                </button>

                {attachOpen && (
                  <div className="absolute bottom-12 left-0 w-48 rounded-2xl bg-[#282a2c] border border-white/10 p-1.5 shadow-xl z-20 space-y-1">
                    <label className="flex items-center gap-2.5 px-3 py-2 rounded-xl text-xs text-zinc-200 hover:bg-white/10 cursor-pointer transition">
                      <FileText className="h-4 w-4 text-emerald-400" />
                      Upload Dokumen PDF
                      <input
                        type="file"
                        accept=".pdf"
                        className="hidden"
                        onChange={(e) => handleFileUpload(e, "pdf")}
                      />
                    </label>
                    <label className="flex items-center gap-2.5 px-3 py-2 rounded-xl text-xs text-zinc-200 hover:bg-white/10 cursor-pointer transition">
                      <Database className="h-4 w-4 text-sky-400" />
                      Upload Data CSV
                      <input
                        type="file"
                        accept=".csv"
                        className="hidden"
                        onChange={(e) => handleFileUpload(e, "csv")}
                      />
                    </label>
                  </div>
                )}
              </div>

              <input
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder="Tanyakan apa saja ke Nuralyf Studio..."
                className="flex-1 bg-transparent px-1 py-2 text-sm text-zinc-100 placeholder-zinc-400 focus:outline-none"
                disabled={loading}
              />

              <button
                type="submit"
                disabled={loading || !input.trim()}
                className="h-9 w-9 rounded-full bg-white text-[#131314] hover:bg-zinc-200 disabled:bg-[#282a2c] disabled:text-zinc-500 flex items-center justify-center transition cursor-pointer shrink-0"
                title="Kirim"
              >
                <ArrowUp className="h-4 w-4 stroke-[2.5]" />
              </button>
            </form>

            <p className="mt-2 text-center text-[11px] text-zinc-500">
              Nuralyf Studio dapat memproses PDF, CSV, EDA, dan Web Search secara otomatis. Selalu verifikasi angka penting.
            </p>
          </div>
        </div>
      </main>
    </div>
  );
}