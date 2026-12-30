import React, { useEffect, useState } from "react";
import {
  Bell,
  BookOpen,
  Calculator,
  Camera,
  CloudSun,
  Droplets,
  FlaskConical,
  Landmark,
  MessageSquare,
  Mic,
  Sprout,
  Stethoscope,
  Store,
  TrendingUp,
} from "lucide-react";
import { t } from "../i18n/translations";
import { apiFetch } from "../lib/api";
import type { FarmSubTab, PageKey } from "../types";

interface Props {
  lang: string;
  onNavigate: (page: PageKey, farmTab?: FarmSubTab) => void;
}

interface DashboardData {
  providers_ready: { groq: boolean; gemini: boolean; data_gov: boolean; bhashini: boolean };
  farms: Array<{ id: string; name: string; district: string; state: string; area_value: number; area_unit: string }>;
  recent_reports: Array<{ id: string; identified_crop: string; visible_severity: string; qualitative_confidence: string; source_mode: string; created_at: string }>;
  upcoming_reminders: Array<{ id: string; title: string; due_date: string; due_time: string; category: string }>;
  recent_chats: Array<{ id: string; title: string; updated_at: string }>;
}

export const HomePage: React.FC<Props> = ({ lang, onNavigate }) => {
  const [data, setData] = useState<DashboardData | null>(null);

  useEffect(() => {
    apiFetch<DashboardData>("/api/dashboard", {}, "dashboard").then(setData).catch(() => {});
  }, []);

  const anyAiReady = data ? data.providers_ready.groq || data.providers_ready.gemini : true;

  const tiles: Array<{ label: string; sub: string; icon: React.ReactNode; action: () => void }> = [
    { label: t(lang, "voiceAssistant"), sub: "Speak & listen", icon: <Mic size={22} />, action: () => onNavigate("voice") },
    { label: t(lang, "interactiveChat"), sub: "Ask in te / hi / en", icon: <MessageSquare size={22} />, action: () => onNavigate("assistant") },
    { label: t(lang, "cropDoctor"), sub: "Photo & Colab import", icon: <Stethoscope size={22} />, action: () => onNavigate("crop-doctor") },
    { label: t(lang, "liveCamera"), sub: "Frame-by-frame AI", icon: <Camera size={22} />, action: () => onNavigate("camera") },
    { label: t(lang, "weather"), sub: "Open-Meteo + ET₀", icon: <CloudSun size={22} />, action: () => onNavigate("farm", "weather") },
    { label: t(lang, "cropRecommend"), sub: "Kharif / Rabi / Zaid", icon: <Sprout size={22} />, action: () => onNavigate("farm", "recommend") },
    { label: t(lang, "irrigation"), sub: "FAO-56 ETc planner", icon: <Droplets size={22} />, action: () => onNavigate("farm", "irrigation") },
    { label: t(lang, "finances"), sub: "Cost & break-even", icon: <Calculator size={22} />, action: () => onNavigate("farm", "finances") },
    { label: t(lang, "market"), sub: "AGMARKNET + CSV", icon: <Store size={22} />, action: () => onNavigate("farm", "market") },
    { label: t(lang, "soil"), sub: "Soil Health Card", icon: <FlaskConical size={22} />, action: () => onNavigate("farm", "soil") },
    { label: t(lang, "calendar"), sub: "Farm reminders", icon: <Bell size={22} />, action: () => onNavigate("farm", "calendar") },
    { label: t(lang, "schemes"), sub: "PM-KISAN / PMFBY", icon: <Landmark size={22} />, action: () => onNavigate("farm", "schemes") },
    { label: t(lang, "knowledge"), sub: "ICAR / FAO FTS5", icon: <BookOpen size={22} />, action: () => onNavigate("farm", "knowledge") },
    { label: t(lang, "navMyFarm"), sub: "Farms & units", icon: <TrendingUp size={22} />, action: () => onNavigate("farm", "farms") },
  ];

  return (
    <div>
      <div className="card mb-2" style={{ background: "linear-gradient(135deg, var(--primary) 0%, #2d8a4e 100%)", color: "#fff", border: "none" }}>
        <div className="between">
          <div>
            <h1 style={{ margin: 0, fontSize: "1.55rem" }}>{t(lang, "appName")}</h1>
            <p style={{ margin: "4px 0 0", opacity: 0.92 }}>{t(lang, "tagline")}</p>
          </div>
          <div className="row">
            <button className="btn" style={{ background: "#fff", color: "#14532d", border: "none" }} onClick={() => onNavigate("voice")}>
              <Mic size={18} /> {t(lang, "voiceAssistant")}
            </button>
            <button className="btn" style={{ background: "rgba(255,255,255,0.18)", color: "#fff", border: "1px solid rgba(255,255,255,0.35)" }} onClick={() => onNavigate("camera")}>
              <Camera size={18} /> {t(lang, "liveCamera")}
            </button>
          </div>
        </div>
      </div>

      {!anyAiReady && (
        <div className="banner banner-warn">
          No AI API key configured yet. Deterministic calculators, Weather (Open-Meteo), Knowledge Base, Calendar, Farm records, and Colab JSON import work immediately. Add free Groq/Gemini keys in{" "}
          <button className="btn btn-sm" onClick={() => onNavigate("settings")}>Settings</button>.
        </div>
      )}

      <div className="grid grid-4">
        {tiles.map((item) => (
          <button key={item.label} className="tile" onClick={item.action}>
            <span className="tile-icon">{item.icon}</span>
            <div>
              <div style={{ fontWeight: 700 }}>{item.label}</div>
              <div className="small muted">{item.sub}</div>
            </div>
          </button>
        ))}
      </div>

      <div className="grid grid-2 mt-3">
        <div className="card">
          <div className="between mb-2">
            <strong>{t(lang, "recentReports")}</strong>
            <button className="btn btn-sm" onClick={() => onNavigate("crop-doctor")}>Open</button>
          </div>
          {data?.recent_reports?.length ? (
            data.recent_reports.map((r) => (
              <div key={r.id} className="between" style={{ padding: "7px 0", borderBottom: "1px solid var(--border)" }}>
                <div>
                  <div style={{ fontWeight: 600 }}>{r.identified_crop}</div>
                  <div className="small muted">{r.created_at.slice(0, 10)} · {r.source_mode}</div>
                </div>
                <span className="badge">{r.visible_severity}</span>
              </div>
            ))
          ) : (
            <div className="small muted">No crop diagnosis reports yet. Upload a leaf photo in Crop Doctor or import a Colab AgriChat JSON result.</div>
          )}
        </div>

        <div className="card">
          <div className="between mb-2">
            <strong>{t(lang, "calendar")}</strong>
            <button className="btn btn-sm" onClick={() => onNavigate("farm", "calendar")}>Manage</button>
          </div>
          {data?.upcoming_reminders?.length ? (
            data.upcoming_reminders.map((r) => (
              <div key={r.id} className="between" style={{ padding: "7px 0", borderBottom: "1px solid var(--border)" }}>
                <div>
                  <div style={{ fontWeight: 600 }}>{r.title}</div>
                  <div className="small muted">{r.category}</div>
                </div>
                <span className="badge badge-warn">{r.due_date}</span>
              </div>
            ))
          ) : (
            <div className="small muted">No upcoming farm reminders scheduled.</div>
          )}
        </div>
      </div>
    </div>
  );
};

export default HomePage;
