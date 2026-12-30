import React, { useEffect, useRef, useState } from "react";
import {
  Brain,
  Copy,
  ImagePlus,
  Mic,
  Plus,
  RefreshCw,
  Search,
  Send,
  Square,
  Trash2,
  Volume2,
  VolumeX,
} from "lucide-react";
import { SafeMarkdown } from "../components/SafeMarkdown";
import { t } from "../i18n/translations";
import { apiFetch, compressImageToBlob, streamChat } from "../lib/api";
import { deleteOfflineDraft, listOfflineDrafts, saveOfflineDraft, type OfflineDraft } from "../lib/idb";
import { speakText, startBrowserRecognition, stopSpeaking } from "../lib/speech";
import type { ChatMessage, Citation } from "../types";

interface Conversation {
  id: string;
  title: string;
  language: string;
  updated_at: string;
}

interface MemoryItem {
  id: string;
  category: string;
  memory_key: string;
  memory_value: string;
}

const SUGGESTED_QUESTIONS = [
  "My paddy leaves have brown spindle-shaped spots. What should I check?",
  "How should I plan irrigation for cotton during flowering stage?",
  "What are IPM steps for chilli thrips and leaf curl?",
  "వరి పంటలో అగ్గి తెగులు లక్షణాలు ఏమిటి?",
  "कपास में गुलाबी सुंडी से बचाव के उपाय बताएं।",
];

export const AssistantPage: React.FC<{ lang: string; online: boolean }> = ({ lang, online }) => {
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [searchQ, setSearchQ] = useState("");
  const [activeConvId, setActiveConvId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [streaming, setStreaming] = useState(false);
  const [speaking, setSpeaking] = useState(false);
  const [listening, setListening] = useState(false);
  const [error, setError] = useState("");
  const [imageIds, setImageIds] = useState<string[]>([]);
  const [showMemory, setShowMemory] = useState(false);
  const [memories, setMemories] = useState<MemoryItem[]>([]);
  const [memKey, setMemKey] = useState("");
  const [memVal, setMemVal] = useState("");
  const [drafts, setDrafts] = useState<OfflineDraft[]>([]);

  const abortRef = useRef<AbortController | null>(null);
  const stopRecRef = useRef<(() => void) | null>(null);
  const fileRef = useRef<HTMLInputElement | null>(null);
  const bottomRef = useRef<HTMLDivElement | null>(null);

  const loadConversations = async (q = searchQ) => {
    try {
      const res = await apiFetch<{ conversations: Conversation[] }>(
        `/api/conversations?q=${encodeURIComponent(q)}`,
        {},
        "conversations"
      );
      setConversations(res.conversations || []);
    } catch {
      // ignore offline
    }
  };

  const loadMemories = async () => {
    try {
      const res = await apiFetch<{ memories: MemoryItem[] }>("/api/memory");
      setMemories(res.memories || []);
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    loadConversations("");
    loadMemories();
    listOfflineDrafts().then(setDrafts).catch(() => {});
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, streaming]);

  const openConversation = async (id: string) => {
    setError("");
    try {
      const res = await apiFetch<{ conversation: Conversation; messages: ChatMessage[] }>(
        `/api/conversations/${id}`,
        {},
        `conv:${id}`
      );
      setActiveConvId(id);
      setMessages(res.messages || []);
    } catch (e) {
      setError((e as Error).message);
    }
  };

  const handleDeleteConv = async (id: string) => {
    await apiFetch(`/api/conversations/${id}`, { method: "DELETE" });
    if (activeConvId === id) {
      setActiveConvId(null);
      setMessages([]);
    }
    loadConversations();
  };

  const handleImageAttach = async (file: File) => {
    setError("");
    try {
      const compressed = await compressImageToBlob(file, 1024, 0.8);
      const fd = new FormData();
      fd.append("file", compressed, "chat-image.jpg");
      fd.append("purpose", "chat");
      const res = await apiFetch<{ image: { id: string } }>("/api/images/upload", {
        method: "POST",
        body: fd,
      });
      setImageIds((prev) => [...prev.slice(-3), res.image.id]);
    } catch (e) {
      setError((e as Error).message);
    }
  };

  const sendMessage = async (textOverride?: string) => {
    const text = (textOverride ?? input).trim();
    if (!text || streaming) return;
    setError("");

    if (!online) {
      const draft: OfflineDraft = {
        id: String(Date.now()),
        kind: "chat",
        text,
        language: lang,
        createdAt: new Date().toISOString(),
      };
      await saveOfflineDraft(draft);
      setDrafts((prev) => [draft, ...prev]);
      setInput("");
      setError("Saved as offline draft. Send once internet reconnects.");
      return;
    }

    const attached = [...imageIds];
    setInput("");
    setImageIds([]);
    setMessages((prev) => [
      ...prev,
      { role: "user", content: text, image_ids: attached },
      { role: "assistant", content: "", citations: [] },
    ]);
    setStreaming(true);

    const ctrl = new AbortController();
    abortRef.current = ctrl;
    let convId = activeConvId;

    try {
      await streamChat(
        { conversation_id: convId, message: text, language: lang, image_ids: attached, mode: "chat" },
        {
          onStart: (info) => {
            convId = info.conversation_id;
            setActiveConvId(info.conversation_id);
            if (info.citations?.length) {
              setMessages((prev) => {
                const copy = [...prev];
                copy[copy.length - 1] = { ...copy[copy.length - 1], citations: info.citations as Citation[] };
                return copy;
              });
            }
          },
          onMeta: (info) => {
            setMessages((prev) => {
              const copy = [...prev];
              copy[copy.length - 1] = { ...copy[copy.length - 1], provider: info.provider, model: info.model };
              return copy;
            });
          },
          onToken: (tok) => {
            setMessages((prev) => {
              const copy = [...prev];
              const last = copy[copy.length - 1];
              copy[copy.length - 1] = { ...last, content: last.content + tok };
              return copy;
            });
          },
          onError: (msg) => setError(msg),
          onDone: () => {
            setStreaming(false);
            loadConversations();
          },
        },
        ctrl.signal
      );
    } catch (e) {
      if ((e as Error).name !== "AbortError") {
        setError((e as Error).message);
      }
    } finally {
      setStreaming(false);
      abortRef.current = null;
    }
  };

  const stopGeneration = () => {
    abortRef.current?.abort();
    setStreaming(false);
  };

  const toggleVoiceInput = () => {
    if (listening) {
      stopRecRef.current?.();
      setListening(false);
      return;
    }
    const stop = startBrowserRecognition(
      lang,
      (tr) => setInput(tr),
      (err) => setError(`Voice input: ${err}`),
      () => setListening(false)
    );
    if (!stop) {
      setError("Browser speech recognition is unavailable here. Try the Voice tab or type your question.");
      return;
    }
    stopRecRef.current = stop;
    setListening(true);
  };

  const regenerateLast = () => {
    const lastUser = [...messages].reverse().find((m) => m.role === "user");
    if (lastUser) sendMessage(lastUser.content);
  };

  const addMemory = async () => {
    if (!memKey.trim() || !memVal.trim()) return;
    await apiFetch("/api/memory", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ category: "farmer", memory_key: memKey.trim(), memory_value: memVal.trim() }),
    });
    setMemKey("");
    setMemVal("");
    loadMemories();
  };

  return (
    <div className="chat-layout">
      <div className="card">
        <button
          className="btn btn-primary"
          style={{ width: "100%" }}
          onClick={() => {
            setActiveConvId(null);
            setMessages([]);
            setError("");
          }}
        >
          <Plus size={16} /> {t(lang, "newChat")}
        </button>

        <div className="row mt-2">
          <input
            className="input"
            placeholder="Search chats..."
            value={searchQ}
            onChange={(e) => {
              setSearchQ(e.target.value);
              loadConversations(e.target.value);
            }}
          />
        </div>

        <div className="mt-2" style={{ display: "flex", flexDirection: "column", gap: 6, maxHeight: 340, overflowY: "auto" }}>
          {conversations.map((c) => (
            <div
              key={c.id}
              className="between"
              style={{
                padding: "7px 9px",
                borderRadius: 8,
                cursor: "pointer",
                background: activeConvId === c.id ? "var(--primary-soft)" : "transparent",
              }}
              onClick={() => openConversation(c.id)}
            >
              <span className="small" style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap", maxWidth: 150 }}>
                {c.title}
              </span>
              <button
                className="btn btn-sm"
                style={{ padding: "2px 6px", minHeight: 26 }}
                onClick={(e) => {
                  e.stopPropagation();
                  handleDeleteConv(c.id);
                }}
                title="Delete"
              >
                <Trash2 size={13} />
              </button>
            </div>
          ))}
        </div>

        <button className="btn mt-2" style={{ width: "100%" }} onClick={() => setShowMemory(!showMemory)}>
          <Brain size={16} /> Memory ({memories.length})
        </button>

        {showMemory && (
          <div className="mt-2">
            <div className="small muted mb-2">Stored farm notes injected into AI context (bounded):</div>
            {memories.map((m) => (
              <div key={m.id} className="between small" style={{ padding: "4px 0", borderBottom: "1px solid var(--border)" }}>
                <span><strong>{m.memory_key}:</strong> {m.memory_value}</span>
                <button
                  className="btn btn-sm"
                  style={{ padding: "1px 5px", minHeight: 24 }}
                  onClick={async () => {
                    await apiFetch(`/api/memory/${m.id}`, { method: "DELETE" });
                    loadMemories();
                  }}
                >
                  <Trash2 size={12} />
                </button>
              </div>
            ))}
            <input className="input mt-1" placeholder="Key (e.g., Soil)" value={memKey} onChange={(e) => setMemKey(e.target.value)} />
            <input className="input mt-1" placeholder="Value (e.g., Black cotton)" value={memVal} onChange={(e) => setMemVal(e.target.value)} />
            <button className="btn btn-sm btn-primary mt-1" onClick={addMemory}>Save Memory</button>
          </div>
        )}
      </div>

      <div className="card" style={{ display: "flex", flexDirection: "column", minHeight: "68vh" }}>
        {error && <div className="banner banner-danger">{error}</div>}

        {drafts.length > 0 && online && (
          <div className="banner banner-warn">
            <strong>{drafts.length} offline draft(s) ready:</strong>
            <div className="row mt-1">
              {drafts.map((d) => (
                <button
                  key={d.id}
                  className="btn btn-sm"
                  onClick={async () => {
                    await deleteOfflineDraft(d.id);
                    setDrafts((prev) => prev.filter((x) => x.id !== d.id));
                    sendMessage(d.text);
                  }}
                >
                  <Search size={12} /> Send "{d.text.slice(0, 24)}..."
                </button>
              ))}
            </div>
          </div>
        )}

        <div className="chat-messages" style={{ flex: 1 }}>
          {messages.length === 0 && (
            <div style={{ margin: "auto", textAlign: "center", padding: 16 }}>
              <h3 style={{ margin: "0 0 6px" }}>{t(lang, "navAssistant")}</h3>
              <p className="muted small">Ask in English, Telugu, Hindi, or code-mixed script.</p>
              <div className="row" style={{ justifyContent: "center", marginTop: 12 }}>
                {SUGGESTED_QUESTIONS.map((q) => (
                  <button key={q} className="btn btn-sm" onClick={() => sendMessage(q)}>
                    {q}
                  </button>
                ))}
              </div>
            </div>
          )}

          {messages.map((m, i) => (
            <div key={i} className={`msg ${m.role === "user" ? "msg-user" : "msg-assistant"}`}>
              {m.image_ids && m.image_ids.length > 0 && (
                <div className="row mb-2">
                  {m.image_ids.map((id) => (
                    <img key={id} src={`/api/images/${id}`} alt="attachment" style={{ maxWidth: 110, borderRadius: 8 }} />
                  ))}
                </div>
              )}
              {m.role === "assistant" ? <SafeMarkdown text={m.content || (streaming ? "..." : "")} /> : m.content}
              {m.role === "assistant" && m.content && (
                <div className="row mt-1 small muted">
                  {m.model && <span className="badge">{m.provider}: {m.model}</span>}
                  <button className="btn btn-sm" style={{ minHeight: 28, padding: "2px 7px" }} onClick={() => navigator.clipboard.writeText(m.content)}>
                    <Copy size={13} />
                  </button>
                  <button
                    className="btn btn-sm"
                    style={{ minHeight: 28, padding: "2px 7px" }}
                    onClick={() => {
                      if (speaking) {
                        stopSpeaking();
                        setSpeaking(false);
                      } else {
                        speakText(m.content, lang, () => setSpeaking(true), () => setSpeaking(false));
                      }
                    }}
                  >
                    {speaking ? <VolumeX size={13} /> : <Volume2 size={13} />}
                  </button>
                  {i === messages.length - 1 && !streaming && (
                    <button className="btn btn-sm" style={{ minHeight: 28, padding: "2px 7px" }} onClick={regenerateLast} title="Regenerate">
                      <RefreshCw size={13} />
                    </button>
                  )}
                </div>
              )}
              {m.citations && m.citations.length > 0 && (
                <div className="mt-1 small muted">
                  Sources:{" "}
                  {m.citations.map((c, idx) => (
                    <span key={idx} className="badge" style={{ marginRight: 4 }}>
                      [{idx + 1}] {c.title}
                    </span>
                  ))}
                </div>
              )}
            </div>
          ))}
          <div ref={bottomRef} />
        </div>

        {imageIds.length > 0 && (
          <div className="row mt-1">
            {imageIds.map((id) => (
              <span key={id} className="badge">Image attached</span>
            ))}
          </div>
        )}

        <div className="row mt-2" style={{ flexWrap: "nowrap" }}>
          <input
            ref={fileRef}
            type="file"
            accept="image/*"
            hidden
            onChange={(e) => {
              const f = e.target.files?.[0];
              if (f) handleImageAttach(f);
              e.target.value = "";
            }}
          />
          <button className="btn" onClick={() => fileRef.current?.click()} title="Attach image">
            <ImagePlus size={18} />
          </button>
          <button
            className={`btn ${listening ? "btn-primary" : ""}`}
            onClick={toggleVoiceInput}
            title="Voice input"
          >
            <Mic size={18} />
          </button>
          <input
            className="input"
            placeholder={t(lang, "askPlaceholder")}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                sendMessage();
              }
            }}
          />
          {streaming ? (
            <button className="btn btn-danger" onClick={stopGeneration}>
              <Square size={16} /> {t(lang, "stop")}
            </button>
          ) : (
            <button className="btn btn-primary" onClick={() => sendMessage()}>
              <Send size={16} /> {t(lang, "send")}
            </button>
          )}
        </div>
      </div>
    </div>
  );
};

export default AssistantPage;
