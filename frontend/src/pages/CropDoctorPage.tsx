import React, { useEffect, useState } from "react";
import { Download, FileJson, Stethoscope, Trash2, Upload } from "lucide-react";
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

  const runDiagnosis = async () => {
    if (!files.length) {
      setError("Please select at least one crop photo.");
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
      <div className="card mb-2">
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
                  if (f) setColabJson(await f.text());
                }}
              />
            </div>
          </div>
        )}

        <div className="grid grid-2 mt-2">
          <div>
            <label className="field-label">Crop Photo(s) (up to 4, camera or upload)</label>
            <input
              className="input"
              type="file"
              accept="image/*"
              multiple
              capture="environment"
              onChange={(e) => setFiles(Array.from(e.target.files || []))}
            />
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
