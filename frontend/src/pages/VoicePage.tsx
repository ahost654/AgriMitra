import React, { useRef, useState } from "react";
import { Mic, MicOff, Square, Volume2, VolumeX } from "lucide-react";
import { SUPPORTED_LANGUAGES } from "../i18n/translations";
import { streamChat } from "../lib/api";
import { hasBrowserSpeechRecognition, speakText, startBrowserRecognition, stopSpeaking } from "../lib/speech";

export const VoicePage: React.FC<{ lang: string; onLangChange: (l: string) => void }> = ({ lang, onLangChange }) => {
  const [state, setState] = useState<"idle" | "listening" | "thinking" | "speaking">("idle");
  const [transcript, setTranscript] = useState("");
  const [reply, setReply] = useState("");
  const [modelTag, setModelTag] = useState("");
  const [error, setError] = useState("");
  const [continuous, setContinuous] = useState(false);
  const [convId, setConvId] = useState<string | null>(null);
  const [useServerStt, setUseServerStt] = useState(true);

  const recorderRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const streamRef = useRef<MediaStream | null>(null);
  const stopRecRef = useRef<(() => void) | null>(null);
  const abortRef = useRef<AbortController | null>(null);

  const askAI = async (text: string) => {
    if (!text.trim()) {
      setState("idle");
      return;
    }
    setState("thinking");
    setReply("");
    setError("");
    let collected = "";
    const ctrl = new AbortController();
    abortRef.current = ctrl;
    try {
      await streamChat(
        { conversation_id: convId, message: text, language: lang, mode: "voice", max_tokens: 450 },
        {
          onStart: (i) => setConvId(i.conversation_id),
          onMeta: (m) => setModelTag(`${m.provider}: ${m.model}`),
          onToken: (tok) => {
            collected += tok;
            setReply(collected);
          },
          onError: (msg) => setError(msg),
          onDone: () => {
            if (collected.trim()) {
              setState("speaking");
              const spoke = speakText(
                collected,
                lang,
                () => setState("speaking"),
                () => {
                  setState("idle");
                  if (continuous) startListening();
                }
              );
              if (!spoke) setState("idle");
            } else {
              setState("idle");
            }
          },
        },
        ctrl.signal
      );
    } catch (e) {
      setError((e as Error).message);
      setState("idle");
    }
  };

  const startServerRecording = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;
      const mime = MediaRecorder.isTypeSupported("audio/webm") ? "audio/webm" : "audio/mp4";
      const rec = new MediaRecorder(stream, { mimeType: mime });
      chunksRef.current = [];
      rec.ondataavailable = (ev) => {
        if (ev.data.size > 0) chunksRef.current.push(ev.data);
      };
      rec.onstop = async () => {
        stream.getTracks().forEach((tr) => tr.stop());
        const blob = new Blob(chunksRef.current, { type: mime });
        const fd = new FormData();
        fd.append("file", blob, mime.includes("webm") ? "voice.webm" : "voice.mp4");
        fd.append("language", lang);
        setState("thinking");
        try {
          const res = await fetch("/api/voice/transcribe", { method: "POST", body: fd });
          const data = await res.json();
          if (!res.ok) throw new Error(data?.detail || "Transcription failed");
          setTranscript(data.text || "");
          await askAI(data.text || "");
        } catch (err) {
          setError(`${(err as Error).message} — Tip: switch off "Server STT" to use browser speech recognition.`);
          setState("idle");
        }
      };
      recorderRef.current = rec;
      rec.start();
      setState("listening");
    } catch (err) {
      setError(`Microphone permission error: ${(err as Error).message}`);
      setState("idle");
    }
  };

  const startListening = () => {
    setError("");
    stopSpeaking();
    if (useServerStt) {
      startServerRecording();
    } else if (hasBrowserSpeechRecognition()) {
      let latest = "";
      const stop = startBrowserRecognition(
        lang,
        (text, isFinal) => {
          latest = text;
          setTranscript(text);
          if (isFinal) askAI(text);
        },
        (e) => {
          setError(e);
          setState("idle");
        },
        () => {
          if (state === "listening" && latest) askAI(latest);
        }
      );
      stopRecRef.current = stop;
      setState("listening");
    } else {
      setError("Browser SpeechRecognition is not available in this browser. Enable Server STT (Groq/Gemini).");
    }
  };

  const stopListening = () => {
    if (recorderRef.current && recorderRef.current.state !== "inactive") {
      recorderRef.current.stop();
    }
    stopRecRef.current?.();
  };

  const interruptAll = () => {
    stopSpeaking();
    abortRef.current?.abort();
    stopListening();
    streamRef.current?.getTracks().forEach((tr) => tr.stop());
    setState("idle");
  };

  return (
    <div className="card" style={{ maxWidth: 680, margin: "0 auto", textAlign: "center" }}>
      <h2 style={{ marginTop: 0 }}>Voice Assistant</h2>
      <p className="muted small">Push-to-talk using Groq Whisper / Gemini STT or browser-native speech. Audio is NOT permanently saved.</p>

      <div className="row mt-2" style={{ justifyContent: "center" }}>
        <select className="select" style={{ width: 170 }} value={lang} onChange={(e) => onLangChange(e.target.value)}>
          {SUPPORTED_LANGUAGES.map((l) => (
            <option key={l.code} value={l.code}>{l.native} ({l.label})</option>
          ))}
        </select>
        <label className="row small" style={{ cursor: "pointer" }}>
          <input type="checkbox" checked={useServerStt} onChange={(e) => setUseServerStt(e.target.checked)} />
          Server STT (Groq/Gemini)
        </label>
        <label className="row small" style={{ cursor: "pointer" }}>
          <input type="checkbox" checked={continuous} onChange={(e) => setContinuous(e.target.checked)} />
          Continuous
        </label>
      </div>

      {error && <div className="banner banner-danger mt-2" style={{ textAlign: "left" }}>{error}</div>}

      <div style={{ margin: "28px auto", display: "flex", justifyContent: "center" }}>
        <button
          className={`pulse-ring ${state === "listening" ? "active" : ""}`}
          onClick={() => {
            if (state === "listening") stopListening();
            else if (state === "speaking" || state === "thinking") interruptAll();
            else startListening();
          }}
        >
          {state === "listening" ? <MicOff size={42} /> : <Mic size={42} />}
        </button>
      </div>

      <div className="badge" style={{ fontSize: "0.9rem", padding: "6px 14px" }}>
        State: {state.toUpperCase()}
      </div>

      <div className="row mt-2" style={{ justifyContent: "center" }}>
        <button className="btn btn-sm" onClick={interruptAll}><Square size={14} /> Stop / Interrupt</button>
        <button className="btn btn-sm" onClick={() => reply && speakText(reply, lang, () => setState("speaking"), () => setState("idle"))}>
          <Volume2 size={14} /> Replay
        </button>
        <button className="btn btn-sm" onClick={() => { stopSpeaking(); setState("idle"); }}>
          <VolumeX size={14} /> Mute
        </button>
      </div>

      {transcript && (
        <div className="card mt-3" style={{ textAlign: "left", background: "var(--surface-alt)" }}>
          <div className="small muted">You said:</div>
          <div>{transcript}</div>
        </div>
      )}

      {reply && (
        <div className="card mt-2" style={{ textAlign: "left" }}>
          <div className="between">
            <span className="small muted">AgriMitra AI</span>
            {modelTag && <span className="badge">{modelTag}</span>}
          </div>
          <p style={{ marginBottom: 0, lineHeight: 1.55 }}>{reply}</p>
        </div>
      )}
    </div>
  );
};

export default VoicePage;
