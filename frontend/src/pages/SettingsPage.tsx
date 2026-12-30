import React, { useEffect, useState } from "react";
import { Activity, Download, HardDrive, RefreshCw, Shield, Save } from "lucide-react";
import { SUPPORTED_LANGUAGES } from "../i18n/translations";
import { apiFetch } from "../lib/api";

export const SettingsPage: React.FC<{
  lang: string;
  dark: boolean;
  onLangChange: (l: string) => void;
  onToggleDark: () => void;
}> = ({ lang, dark, onLangChange, onToggleDark }) => {
  const [settings, setSettings] = useState<any>(null);
  const [metrics, setMetrics] = useState<any>(null);
  const [health, setHealth] = useState<any>(null);
  const [backups, setBackups] = useState<any[]>([]);
  const [usage, setUsage] = useState<any>(null);
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  // Editable secret/model inputs (blank means keep existing)
  const [geminiKey, setGeminiKey] = useState("");
  const [groqKey, setGroqKey] = useState("");
  const [dataGovKey, setDataGovKey] = useState("");
  const [sarvamKey, setSarvamKey] = useState("");
  const [sarvamEnabled, setSarvamEnabled] = useState(false);
  const [hfToken, setHfToken] = useState("");
  const [geminiModel, setGeminiModel] = useState("");
  const [groqModel, setGroqModel] = useState("");

  const loadAll = async () => {
    try {
      const [s, m, b, u] = await Promise.all([
        apiFetch<any>("/api/settings"),
        apiFetch<any>("/api/metrics"),
        apiFetch<{ backups: any[] }>("/api/backup"),
        apiFetch<any>("/api/settings/usage"),
      ]);
      setSettings(s);
      setSarvamEnabled(Boolean(s.sarvam_enabled));
      setGeminiModel(s.gemini_vision_model || s.gemini_text_model || "");
      setGroqModel(s.groq_text_model || "");
      setMetrics(m);
      setBackups(b.backups || []);
      setUsage(u);
    } catch (e) {
      setErr((e as Error).message);
    }
  };

  useEffect(() => { loadAll(); }, []);

  const saveSettings = async () => {
    setErr(""); setMsg("");
    const updates: Record<string, unknown> = {
      DEFAULT_LANGUAGE: lang,
      GEMINI_TEXT_MODEL: geminiModel,
      GEMINI_VISION_MODEL: geminiModel,
      GROQ_TEXT_MODEL: groqModel,
      SARVAM_ENABLED: sarvamEnabled,
    };
    if (geminiKey.trim()) updates.GEMINI_API_KEY = geminiKey.trim();
    if (groqKey.trim()) updates.GROQ_API_KEY = groqKey.trim();
    if (dataGovKey.trim()) updates.DATA_GOV_IN_API_KEY = dataGovKey.trim();
    if (sarvamKey.trim()) {
      updates.SARVAM_API_KEY = sarvamKey.trim();
      updates.SARVAM_ENABLED = true;
    }
    if (hfToken.trim()) updates.HF_TOKEN = hfToken.trim();

    try {
      const updated = await apiFetch<any>("/api/settings", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ updates }),
      });
      setSettings(updated);
      setGeminiKey(""); setGroqKey(""); setDataGovKey(""); setSarvamKey(""); setHfToken("");
      setMsg("Saved securely to local .env (keys remain masked and never exposed to JS).");
      loadAll();
    } catch (e) {
      setErr((e as Error).message);
    }
  };

  const checkProviders = async () => {
    setMsg(""); setErr("");
    try {
      const res = await apiFetch<{ providers: any }>("/api/settings/providers/check", { method: "POST" });
      setHealth(res.providers);
    } catch (e) {
      setErr((e as Error).message);
    }
  };

  const makeBackup = async () => {
    const r = await apiFetch<{ backup: { filename: string } }>("/api/backup/create", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ label: "manual" }),
    });
    setMsg(`Backup created: ${r.backup.filename} (excludes .env secrets).`);
    loadAll();
  };

  return (
    <div className="grid">
      <div className="card">
        <div className="between">
          <h2 style={{ margin: 0 }}>Settings & API Configuration</h2>
          <button className="btn btn-sm" onClick={onToggleDark}>{dark ? "Switch to Light Mode" : "Switch to Dark Mode"}</button>
        </div>
        {msg && <div className="banner mt-2">{msg}</div>}
        {err && <div className="banner banner-danger mt-2">{err}</div>}

        <div className="grid grid-2 mt-2">
          <div>
            <label className="field-label">Default Language</label>
            <select className="select" value={lang} onChange={(e) => onLangChange(e.target.value)}>
              {SUPPORTED_LANGUAGES.map((l) => (
                <option key={l.code} value={l.code}>{l.native} ({l.label})</option>
              ))}
            </select>
          </div>
          <div>
            <label className="field-label">Gemini API Key ({settings?.gemini_api_key_set ? `Saved: ${settings.gemini_api_key_masked}` : "Not set"})</label>
            <input className="input" type="password" placeholder="Leave blank to keep existing" value={geminiKey} onChange={(e) => setGeminiKey(e.target.value)} />
          </div>
          <div>
            <label className="field-label">Groq API Key ({settings?.groq_api_key_set ? `Saved: ${settings.groq_api_key_masked}` : "Not set"})</label>
            <input className="input" type="password" placeholder="Leave blank to keep existing" value={groqKey} onChange={(e) => setGroqKey(e.target.value)} />
          </div>
          <div>
            <label className="field-label">data.gov.in API Key ({settings?.data_gov_in_api_key_set ? `Saved: ${settings.data_gov_in_api_key_masked}` : "Optional"})</label>
            <input className="input" type="password" placeholder="Optional for AGMARKNET" value={dataGovKey} onChange={(e) => setDataGovKey(e.target.value)} />
          </div>
          <div>
            <label className="field-label">Sarvam AI Key — Language API ({settings?.sarvam_api_key_set ? `Saved: ${settings.sarvam_api_key_masked}` : "Optional"})</label>
            <div className="row" style={{ flexWrap: "nowrap" }}>
              <input className="input" type="password" placeholder="Optional Indic STT/TTS/Translate" value={sarvamKey} onChange={(e) => setSarvamKey(e.target.value)} />
              <label className="row small" style={{ whiteSpace: "nowrap", cursor: "pointer" }}>
                <input type="checkbox" checked={sarvamEnabled} onChange={(e) => setSarvamEnabled(e.target.checked)} />
                Enabled
              </label>
            </div>
          </div>
          <div>
            <label className="field-label">Hugging Face Token ({settings?.hf_token_set ? `Saved: ${settings.hf_token_masked}` : "Optional"})</label>
            <input className="input" type="password" placeholder="Optional for Colab" value={hfToken} onChange={(e) => setHfToken(e.target.value)} />
          </div>
          <div>
            <label className="field-label">Gemini Model Override (blank = auto-discover)</label>
            <input className="input" placeholder="auto-discover active free model" value={geminiModel} onChange={(e) => setGeminiModel(e.target.value)} />
          </div>
          <div>
            <label className="field-label">Groq Model Override (blank = auto-discover)</label>
            <input className="input" placeholder="auto-discover active model" value={groqModel} onChange={(e) => setGroqModel(e.target.value)} />
          </div>
        </div>
        <div className="row mt-2">
          <button className="btn btn-primary" onClick={saveSettings}><Save size={16} /> Save Configuration</button>
          <button className="btn" onClick={checkProviders}><RefreshCw size={16} /> Test Providers & Discover Models</button>
          <a className="btn" href="/api/settings/colab-notebook" download><Download size={16} /> Download Colab Notebook</a>
        </div>
        <div className="small muted mt-1"><Shield size={13} style={{ verticalAlign: "middle" }} /> Keys are saved only to your local gitignored `.env` file and masked here. Paid fallback is disabled by default.</div>
      </div>

      {health && (
        <div className="card">
          <h3 style={{ marginTop: 0 }}>Provider Health & Model Discovery</h3>
          <div className="grid grid-2">
            {Object.entries(health).map(([name, info]: [string, any]) => (
              <div key={name} className="card" style={{ background: "var(--surface-alt)" }}>
                <div className="between">
                  <strong>{name}</strong>
                  <span className={`badge ${info.status === "ready" || info.status === "configured" ? "" : "badge-warn"}`}>{info.status}</span>
                </div>
                <div className="small muted mt-1">{info.message}</div>
                {info.selected_model && <div className="small mt-1">Selected: <code>{info.selected_model}</code></div>}
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="grid grid-2">
        <div className="card">
          <h3 style={{ marginTop: 0, display: "flex", alignItems: "center", gap: 6 }}><Activity size={18} /> Runtime Diagnostics</h3>
          {metrics && (
            <div className="small" style={{ lineHeight: 1.8 }}>
              <div>Version: <strong>{metrics.version}</strong> (Python {metrics.python_version})</div>
              <div>Backend RSS Memory: <strong>{metrics.backend_rss_mb} MB</strong> (target &lt; {metrics.memory_target_mb} MB total)</div>
              <div>SQLite DB size: <strong>{(metrics.db_size_bytes / 1024).toFixed(1)} KB</strong></div>
              <div>Uploads size: <strong>{(metrics.uploads_size_bytes / 1024).toFixed(1)} KB</strong></div>
              <div>Records: {metrics.counts.farms} farms, {metrics.counts.conversations} chats, {metrics.counts.diagnoses} reports, {metrics.counts.knowledge_docs} KB docs</div>
            </div>
          )}
        </div>

        <div className="card">
          <div className="between">
            <h3 style={{ margin: 0, display: "flex", alignItems: "center", gap: 6 }}><HardDrive size={18} /> Backups</h3>
            <button className="btn btn-sm btn-primary" onClick={makeBackup}>Create Backup</button>
          </div>
          <div className="small muted mt-1">Saved to `data/backups/`. Excludes unencrypted `.env` secrets.</div>
          <div className="mt-2">
            {backups.map((b) => (
              <div key={b.filename} className="between small" style={{ padding: "5px 0", borderBottom: "1px solid var(--border)" }}>
                <span>{b.filename} ({(b.size_bytes / 1024).toFixed(1)} KB)</span>
                <a className="btn btn-sm" href={`/api/backup/download/${b.filename}`}>Download</a>
              </div>
            ))}
          </div>
        </div>
      </div>

      {usage?.summary?.length > 0 && (
        <div className="card">
          <h3 style={{ marginTop: 0 }}>API Usage Summary</h3>
          <div className="table-wrap">
            <table>
              <thead><tr><th>Provider</th><th>Task</th><th>Status</th><th>Calls</th><th>In Tokens</th><th>Out Tokens</th></tr></thead>
              <tbody>
                {usage.summary.map((u: any, i: number) => (
                  <tr key={i}>
                    <td>{u.provider}</td><td>{u.task}</td><td>{u.status}</td>
                    <td>{u.calls}</td><td>{u.input_tokens || 0}</td><td>{u.output_tokens || 0}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};

export default SettingsPage;
