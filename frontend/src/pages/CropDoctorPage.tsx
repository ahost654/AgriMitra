import React, { useEffect, useMemo, useRef, useState } from "react";
import { Camera, Download, FileJson, ImagePlus, RefreshCw, Stethoscope, Trash2, Upload, X } from "lucide-react";
import { apiFetch, compressImageToBlob } from "../lib/api";
import type { DiagnosisReport } from "../types";

export const CropDoctorPage: React.FC<{ lang: string }> = ({ lang }) => {
  const [files, setFiles] = useState<File[]>([]);
  const [cropHint, setCropHint] = useState("");
  const [question, setQuestion] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [reports, setReports] = useState<DiagnosisReport[]>([]);
  const [active, setActive] = useState<DiagnosisReport | null>(null);
  const [compareId, setCompareId] = useState<string>("");
  const [colabJson, setColabJson] = useState("");
  const [showColab, setShowColab] = useState(false);

  // Camera modal state for "Take Picture"
  const [camOpen, setCamOpen] = useState(false);
  const [camReady, setCamReady] = useState(false);
  const [camErr, setCamErr] = useState("");
  const [facing, setFacing] = useState<"environment" | "user">("environment");
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const galleryInputRef = useRef<HTMLInputElement | null>(null);
  const nativeCameraInputRef = useRef<HTMLInputElement | null>(null);

  const previews = useMemo(
    () => files.map((f) => ({ name: f.name, url: URL.createObjectURL(f) })),
    [files]
  );

  useEffect(() => {
    return () => {
      previews.forEach((p) => URL.revokeObjectURL(p.url));
    };
  }, [previews]);

  const loadReports = async () => {
    try {
      const res = await apiFetch<{ reports: DiagnosisReport[] }>("/api/crop-doctor/reports", {}, "diagnosis_reports");
      setReports(res.reports || []);
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    loadReports();
  }, []);

  const stopCamera = () => {
    streamRef.current?.getTracks().forEach((tr) => tr.stop());
    streamRef.current = null;
    if (videoRef.current) videoRef.current.srcObject = null;
    setCamReady(false);
  };

  const closeCameraModal = () => {
    stopCamera();
    setCamOpen(false);
    setCamErr("");
  };

  const startCamera = async (mode: "environment" | "user" = facing) => {
    stopCamera();
    setCamOpen(true);
    setCamErr("");
    if (!navigator.mediaDevices?.getUserMedia) {
      setCamErr("In-browser camera stream is unavailable here. Use 'Device Camera' below.");
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: mode, width: { ideal: 1280 } },
        audio: false,
      });
      streamRef.current = stream;
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        await videoRef.current.play();
      }
      setCamReady(true);
      setFacing(mode);
    } catch (e) {
      setCamErr(`Could not open camera (${(e as Error).message}). You can use 'Device Camera' or 'Choose Image'.`);
    }
  };

  useEffect(() => () => stopCamera(), []);

  const addSelectedFiles = (incoming: FileList | File[] | null) => {
    if (!incoming) return;
    const arr = Array.from(incoming);
    if (!arr.length) return;
    setFiles((prev) => [...prev, ...arr].slice(0, 4));
    setError("");
  };

  const takeSnapshot = async () => {
    if (!videoRef.current || !camReady) return;
    const v = videoRef.current;
    const canvas = document.createElement("canvas");
    canvas.width = v.videoWidth || 1280;
    canvas.height = v.videoHeight || 720;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.drawImage(v, 0, 0, canvas.width, canvas.height);
    const blob = await compressImageToBlob(canvas, 1280, 0.86);
    const capturedFile = new File([blob], `crop_photo_${Date.now()}.jpg`, { type: "image/jpeg" });
    addSelectedFiles([capturedFile]);
    closeCameraModal();
  };

  const runDiagnosis = async () => {
    if (!files.length) {
      setError("Please take a picture or choose at least one crop image.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      const fd = new FormData();
      for (const f of files.slice(0, 4)) {
        const blob = await compressImageToBlob(f, 1280, 0.82);
        fd.append("files", blob, f.name.replace(/\.[^.]+$/, "") + ".jpg");
      }
      fd.append("crop_hint", cropHint);
      fd.append("question", question);
      fd.append("language", lang);
      const res = await apiFetch<{ report: DiagnosisReport }>("/api/crop-doctor/analyze", {
        method: "POST",
        body: fd,
      });
      setActive(res.report);
      setFiles([]);
      setQuestion("");
      loadReports();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  };

  const importColab = async () => {
    setError("");
    try {
      const parsed = JSON.parse(colabJson);
      const res = await apiFetch<{ report: DiagnosisReport }>("/api/crop-doctor/import-colab", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(parsed),
      });
      setActive(res.report);
      setColabJson("");
      setShowColab(false);
      loadReports();
    } catch (e) {
      setError(`Colab JSON import failed: ${(e as Error).message}`);
    }
  };

  const compared = reports.find((r) => r.id === compareId) || null;

  const renderReportCard = (rep: DiagnosisReport, label?: string) => (
    <div className="card" style={{ background: "var(--surface-alt)" }}>
      <div className="between">
        <div>
          <span className="badge">{label || rep.source_mode}</span>
          <h3 style={{ margin: "6px 0 2px" }}>{rep.identified_crop}</h3>
          <div className="small muted">{rep.created_at.slice(0, 16).replace("T", " ")} · Model: {rep.model || rep.provider}</div>
        </div>
        <div className="row">
          <span className="badge badge-warn">Confidence: {rep.qualitative_confidence}</span>
          <span className="badge badge-danger">Severity: {rep.visible_severity}</span>
        </div>
      </div>

      {rep.image_ids?.length > 0 && (
        <div className="row mt-2">
          {rep.image_ids.map((id) => (
            <img key={id} src={`/api/images/${id}`} alt="crop" style={{ maxHeight: 130, borderRadius: 8 }} />
          ))}
        </div>
      )}

      {rep.supporting_evidence && <p className="mt-2"><strong>Evidence:</strong> {rep.supporting_evidence}</p>}
      {rep.symptoms?.length > 0 && <div><strong>Visible symptoms:</strong> {rep.symptoms.join(", ")}</div>}
      {rep.possible_conditions?.length > 0 && <div className="mt-1"><strong>Possible conditions:</strong> {rep.possible_conditions.join("; ")}</div>}
      {rep.alternative_explanations?.length > 0 && <div className="mt-1"><strong>Alternatives:</strong> {rep.alternative_explanations.join("; ")}</div>}
      {rep.immediate_actions?.length > 0 && (
        <div className="mt-2">
          <strong>Recommended Immediate Actions (IPM first):</strong>
          <ul>{rep.immediate_actions.map((a, i) => <li key={i}>{a}</li>)}</ul>
        </div>
      )}
      {rep.preventive_measures?.length > 0 && (
        <div>
          <strong>Preventive Measures:</strong>
          <ul>{rep.preventive_measures.map((p, i) => <li key={i}>{p}</li>)}</ul>
        </div>
      )}
      {rep.missing_information?.length > 0 && (
        <div className="small muted"><strong>Missing info to confirm:</strong> {rep.missing_information.join(", ")}</div>
      )}
      {rep.expert_confirmation_needed && (
        <div className="banner banner-warn mt-2" style={{ marginBottom: 0 }}>
          Not laboratory-confirmed. Verify uncertain diagnoses and any approved chemical treatments with your local KVK or agriculture officer.
        </div>
      )}
    </div>
  );

  return (
    <div>
      <div className="card mb-2 overlay-host">
        {busy && (
          <div className="processing-overlay" role="status" aria-live="polite">
            <div className="spinner" />
            <strong>Analyzing Crop Image(s)...</strong>
            <div className="small muted">Running IPM visual diagnosis with Gemini AI...</div>
          </div>
        )}

        <div className="between">
          <div>
            <h2 style={{ margin: 0, display: "flex", alignItems: "center", gap: 8 }}>
              <Stethoscope size={22} /> Crop Doctor
            </h2>
            <p className="small muted" style={{ margin: "2px 0 0" }}>
              Mode A: Gemini vision API · Mode B: Import experimental AgriChat JSON from Google Colab.
            </p>
          </div>
          <div className="row">
            <a className="btn btn-sm" href="/api/settings/colab-notebook" download>
              <Download size={14} /> Colab Notebook
            </a>
            <button className="btn btn-sm" onClick={() => setShowColab(!showColab)}>
              <FileJson size={14} /> Import AgriChat JSON
            </button>
          </div>
        </div>

        {error && <div className="banner banner-danger mt-2">{error}</div>}

        {showColab && (
          <div className="card mt-2" style={{ background: "var(--surface-alt)" }}>
            <strong>Mode B — Manual Import of Google Colab AgriChat JSON Result</strong>
            <textarea
              className="textarea mt-1"
              placeholder='Paste JSON exported by notebooks/AgriMitra_Colab.ipynb...'
              value={colabJson}
              onChange={(e) => setColabJson(e.target.value)}
            />
            <div className="row mt-1">
              <button className="btn btn-primary btn-sm" onClick={importColab}>Import Result</button>
              <input
                type="file"
                accept=".json"
                onChange={async (e) => {
                  const f = e.target.files?.[0];
                  e.target.value = "";
                  if (f) setColabJson(await f.text());
                }}
              />
            </div>
          </div>
        )}

        <div className="grid grid-2 mt-2">
          <div>
            <label className="field-label">Crop Photo(s) ({files.length}/4 selected)</label>
            <div className="row">
              <button
                type="button"
                className="btn"
                disabled={files.length >= 4 || busy}
                onClick={() => startCamera(facing)}
              >
                <Camera size={16} /> Take Picture
              </button>
              <button
                type="button"
                className="btn"
                disabled={files.length >= 4 || busy}
                onClick={() => galleryInputRef.current?.click()}
              >
                <ImagePlus size={16} /> Choose Image
              </button>
              <input
                ref={galleryInputRef}
                type="file"
                accept="image/*"
                multiple
                hidden
                onChange={(e) => {
                  addSelectedFiles(e.target.files);
                  e.target.value = "";
                }}
              />
              <input
                ref={nativeCameraInputRef}
                type="file"
                accept="image/*"
                capture="environment"
                hidden
                onChange={(e) => {
                  addSelectedFiles(e.target.files);
                  e.target.value = "";
                  closeCameraModal();
                }}
              />
            </div>
            {previews.length > 0 && (
              <div className="thumb-grid">
                {previews.map((p, idx) => (
                  <div key={`${p.name}-${idx}`} className="thumb-item">
                    <img src={p.url} alt={p.name} />
                    <button
                      type="button"
                      className="thumb-remove"
                      aria-label={`Remove ${p.name}`}
                      onClick={() => setFiles((prev) => prev.filter((_, i) => i !== idx))}
                    >
                      <X size={13} />
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>
          <div>
            <label className="field-label">Crop Hint (optional)</label>
            <input className="input" placeholder="e.g., Paddy, Cotton, Chilli, Tomato" value={cropHint} onChange={(e) => setCropHint(e.target.value)} />
          </div>
        </div>
        <div className="mt-2">
          <label className="field-label">Question / Visible Symptoms</label>
          <input className="input" placeholder="e.g., Yellow curling on upper leaves since 5 days..." value={question} onChange={(e) => setQuestion(e.target.value)} />
        </div>
        <button className="btn btn-primary mt-2" disabled={busy || !files.length} onClick={runDiagnosis}>
          <Upload size={16} /> {busy ? "Analyzing..." : "Analyze Crop Images"}
        </button>
      </div>

      {camOpen && (
        <div className="modal-backdrop" role="dialog" aria-modal="true" aria-label="Take Crop Picture">
          <div className="modal-card">
            <div className="between mb-2">
              <strong>Take Crop Picture</strong>
              <button type="button" className="btn btn-sm" onClick={closeCameraModal}><X size={14} /> Close</button>
            </div>
            {camErr && <div className="banner banner-warn">{camErr}</div>}
            <div className="camera-stage" style={{ maxHeight: 340 }}>
              <video ref={videoRef} playsInline muted style={{ display: camReady ? "block" : "none", maxHeight: 340 }} />
              {!camReady && !camErr && (
                <div className="small" style={{ color: "#dcece0", padding: 36 }}>Starting camera...</div>
              )}
            </div>
            <div className="row mt-2">
              <button type="button" className="btn btn-primary" disabled={!camReady} onClick={takeSnapshot}>
                <Camera size={16} /> Capture Photo
              </button>
              <button
                type="button"
                className="btn"
                onClick={() => startCamera(facing === "environment" ? "user" : "environment")}
              >
                <RefreshCw size={15} /> Switch Camera
              </button>
              <button
                type="button"
                className="btn"
                onClick={() => nativeCameraInputRef.current?.click()}
              >
                <Camera size={15} /> Device Camera
              </button>
            </div>
          </div>
        </div>
      )}

      {active && (
        <div className={compared ? "grid grid-2 mb-2" : "mb-2"}>
          {renderReportCard(active, "Selected Report")}
          {compared && renderReportCard(compared, "Comparison Report")}
        </div>
      )}

      <div className="card">
        <div className="between mb-2">
          <strong>Saved Diagnosis Reports ({reports.length})</strong>
          {reports.length > 1 && (
            <select className="select" style={{ width: 220 }} value={compareId} onChange={(e) => setCompareId(e.target.value)}>
              <option value="">Compare with...</option>
              {reports.filter((r) => r.id !== active?.id).map((r) => (
                <option key={r.id} value={r.id}>{r.identified_crop} ({r.created_at.slice(0, 10)})</option>
              ))}
            </select>
          )}
        </div>
        {reports.length === 0 ? (
          <div className="small muted">No diagnosis reports saved yet.</div>
        ) : (
          reports.map((r) => (
            <div key={r.id} className="between" style={{ padding: "8px 0", borderBottom: "1px solid var(--border)" }}>
              <div style={{ cursor: "pointer" }} onClick={() => setActive(r)}>
                <strong>{r.identified_crop}</strong> · <span className="small muted">{r.created_at.slice(0, 10)} · {r.source_mode}</span>
              </div>
              <div className="row">
                <span className="badge">{r.visible_severity}</span>
                <button className="btn btn-sm" onClick={() => setActive(r)}>View</button>
                <button
                  className="btn btn-sm btn-danger"
                  onClick={async () => {
                    await apiFetch(`/api/crop-doctor/reports/${r.id}`, { method: "DELETE" });
                    if (active?.id === r.id) setActive(null);
                    loadReports();
                  }}
                >
                  <Trash2 size={13} />
                </button>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
};

export default CropDoctorPage;
