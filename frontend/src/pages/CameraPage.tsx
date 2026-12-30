import React, { useEffect, useRef, useState } from "react";
import { Camera, CameraOff, Flashlight, RefreshCw, Send, Volume2 } from "lucide-react";
import { apiFetch, compressImageToBlob, streamChat } from "../lib/api";
import { speakText, stopSpeaking } from "../lib/speech";

export const CameraPage: React.FC<{ lang: string }> = ({ lang }) => {
  const [active, setActive] = useState(false);
  const [paused, setPaused] = useState(false);
  const [facing, setFacing] = useState<"environment" | "user">("environment");
  const [torchOn, setTorchOn] = useState(false);
  const [lowBw, setLowBw] = useState(true);
  const [question, setQuestion] = useState("What do you see on this crop? Are there any visible pests, diseases, or deficiencies?");
  const [busy, setBusy] = useState(false);
  const [answer, setAnswer] = useState("");
  const [modelTag, setModelTag] = useState("");
  const [error, setError] = useState("");
  const [notes, setNotes] = useState<string[]>([]);
  const [convId, setConvId] = useState<string | null>(null);

  const videoRef = useRef<HTMLVideoElement | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const lastHashRef = useRef<string>("");

  const stopCamera = () => {
    streamRef.current?.getTracks().forEach((tr) => tr.stop());
    streamRef.current = null;
    if (videoRef.current) videoRef.current.srcObject = null;
    setActive(false);
    setPaused(false);
    setTorchOn(false);
    stopSpeaking();
  };

  const startCamera = async (mode: "environment" | "user" = facing) => {
    stopCamera();
    setError("");
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: mode, width: { ideal: lowBw ? 640 : 1280 } },
        audio: false,
      });
      streamRef.current = stream;
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        await videoRef.current.play();
      }
      setActive(true);
      setFacing(mode);
    } catch (e) {
      setError(`Camera permission failed: ${(e as Error).message}. Ensure you are on http://localhost:8000.`);
    }
  };

  useEffect(() => () => stopCamera(), []);

  const toggleTorch = async () => {
    const track = streamRef.current?.getVideoTracks()[0];
    if (!track) return;
    try {
      const next = !torchOn;
      await track.applyConstraints({ advanced: [{ torch: next } as MediaTrackConstraintSet] });
      setTorchOn(next);
    } catch {
      setError("Torch/flash is not supported on this camera device.");
    }
  };

  const captureAndAnalyze = async () => {
    if (!videoRef.current || !active || busy) return;
    setBusy(true);
    setError("");
    setAnswer("");
    try {
      const v = videoRef.current;
      const maxDim = lowBw ? 640 : 1024;
      const scale = Math.min(1, maxDim / Math.max(v.videoWidth || 640, v.videoHeight || 480));
      const canvas = document.createElement("canvas");
      canvas.width = Math.round((v.videoWidth || 640) * scale);
      canvas.height = Math.round((v.videoHeight || 480) * scale);
      const ctx = canvas.getContext("2d");
      if (!ctx) throw new Error("Canvas context unavailable");
      ctx.drawImage(v, 0, 0, canvas.width, canvas.height);

      const blob = await compressImageToBlob(canvas, maxDim, lowBw ? 0.68 : 0.82);
      const pseudoSig = `${blob.size}:${canvas.width}x${canvas.height}`;
      if (pseudoSig === lastHashRef.current && question === lastHashRef.current) {
        setBusy(false);
        return;
      }
      lastHashRef.current = pseudoSig;

      const fd = new FormData();
      fd.append("file", blob, "frame.jpg");
      fd.append("purpose", "camera");
      const upload = await apiFetch<{ image: { id: string } }>("/api/images/upload", { method: "POST", body: fd });

      let collected = "";
      await streamChat(
        {
          conversation_id: convId,
          message: question,
          language: lang,
          image_ids: [upload.image.id],
          mode: "camera",
          max_tokens: 500,
        },
        {
          onStart: (i) => setConvId(i.conversation_id),
          onMeta: (m) => setModelTag(`${m.provider}: ${m.model}`),
          onToken: (tok) => {
            collected += tok;
            setAnswer(collected);
          },
          onError: (msg) => setError(msg),
          onDone: () => {
            if (collected) {
              setNotes((prev) => [`${new Date().toLocaleTimeString()}: ${collected.slice(0, 140)}...`, ...prev.slice(0, 5)]);
              speakText(collected, lang);
            }
          },
        }
      );
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="card">
      <div className="between mb-2">
        <div>
          <h2 style={{ margin: 0 }}>Live AI Camera Assistant</h2>
          <p className="small muted" style={{ margin: 0 }}>
            Preview stays local — captures and compresses one still frame per question (no continuous video upload).
          </p>
        </div>
        <label className="row small">
          <input type="checkbox" checked={lowBw} onChange={(e) => setLowBw(e.target.checked)} />
          Low-bandwidth mode
        </label>
      </div>

      {error && <div className="banner banner-danger">{error}</div>}

      <div className="camera-stage">
        <video ref={videoRef} playsInline muted style={{ display: active ? "block" : "none" }} />
        {!active && (
          <div style={{ color: "#dcece0", padding: 48, textAlign: "center" }}>
            <Camera size={48} style={{ opacity: 0.7 }} />
            <div className="mt-1">Click "Start Camera" to inspect crops frame-by-frame.</div>
          </div>
        )}
      </div>

      <div className="row mt-2">
        {!active ? (
          <button className="btn btn-primary" onClick={() => startCamera(facing)}>
            <Camera size={18} /> Start Camera
          </button>
        ) : (
          <>
            <button className="btn btn-danger" onClick={stopCamera}>
              <CameraOff size={18} /> End Session
            </button>
            <button className="btn" onClick={() => startCamera(facing === "environment" ? "user" : "environment")}>
              <RefreshCw size={16} /> Switch
            </button>
            <button className="btn" onClick={toggleTorch}>
              <Flashlight size={16} /> {torchOn ? "Torch On" : "Torch"}
            </button>
            <button
              className="btn"
              onClick={() => {
                const v = videoRef.current;
                if (!v) return;
                if (paused) {
                  v.play();
                  setPaused(false);
                } else {
                  v.pause();
                  setPaused(true);
                }
              }}
            >
              {paused ? "Resume" : "Pause"}
            </button>
          </>
        )}
      </div>

      <div className="row mt-2" style={{ flexWrap: "nowrap" }}>
        <input className="input" value={question} onChange={(e) => setQuestion(e.target.value)} placeholder="Question about current frame..." />
        <button className="btn btn-primary" disabled={!active || busy} onClick={captureAndAnalyze}>
          <Send size={16} /> {busy ? "Analyzing..." : "Capture & Ask"}
        </button>
      </div>

      {answer && (
        <div className="card mt-2" style={{ background: "var(--surface-alt)" }}>
          <div className="between">
            <strong>AI Frame Analysis</strong>
            <div className="row">
              {modelTag && <span className="badge">{modelTag}</span>}
              <button className="btn btn-sm" onClick={() => speakText(answer, lang)}><Volume2 size={14} /></button>
            </div>
          </div>
          <p style={{ whiteSpace: "pre-wrap", marginBottom: 0 }}>{answer}</p>
        </div>
      )}

      {notes.length > 0 && (
        <div className="mt-2">
          <div className="small muted">Session Summary:</div>
          {notes.map((n, i) => (
            <div key={i} className="small" style={{ padding: "4px 0", borderBottom: "1px solid var(--border)" }}>{n}</div>
          ))}
        </div>
      )}
    </div>
  );
};

export default CameraPage;
