import React, { Suspense, lazy, useEffect, useState } from "react";
import { Home, MessageSquare, Settings, Sprout, Stethoscope, WifiOff } from "lucide-react";
import { isFallbackLanguage, SUPPORTED_LANGUAGES, t } from "./i18n/translations";
import type { FarmSubTab, PageKey } from "./types";

// Lazy-load pages to keep initial bundle ultra-small on 8GB RAM laptops
const HomePage = lazy(() => import("./pages/HomePage"));
const AssistantPage = lazy(() => import("./pages/AssistantPage"));
const VoicePage = lazy(() => import("./pages/VoicePage"));
const CameraPage = lazy(() => import("./pages/CameraPage"));
const CropDoctorPage = lazy(() => import("./pages/CropDoctorPage"));
const FarmPage = lazy(() => import("./pages/FarmPage"));
const SettingsPage = lazy(() => import("./pages/SettingsPage"));

export const App: React.FC = () => {
  const [page, setPage] = useState<PageKey>("home");
  const [farmTab, setFarmTab] = useState<FarmSubTab>("farms");
  const [lang, setLang] = useState(() => localStorage.getItem("agrimitra_lang") || "te");
  const [dark, setDark] = useState(() => localStorage.getItem("agrimitra_theme") === "dark");
  const [online, setOnline] = useState(() => navigator.onLine);

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", dark ? "dark" : "light");
    localStorage.setItem("agrimitra_theme", dark ? "dark" : "light");
  }, [dark]);

  useEffect(() => {
    localStorage.setItem("agrimitra_lang", lang);
  }, [lang]);

  useEffect(() => {
    const on = () => setOnline(true);
    const off = () => setOnline(false);
    window.addEventListener("online", on);
    window.addEventListener("offline", off);
    return () => {
      window.removeEventListener("online", on);
      window.removeEventListener("offline", off);
    };
  }, []);

  const navigate = (target: PageKey, subTab?: FarmSubTab) => {
    setPage(target);
    if (subTab) setFarmTab(subTab);
    window.scrollTo({ top: 0, behavior: "instant" as ScrollBehavior });
  };

  const navItems: Array<{ key: PageKey; label: string; icon: React.ReactNode }> = [
    { key: "home", label: t(lang, "navHome"), icon: <Home size={18} /> },
    { key: "assistant", label: t(lang, "navAssistant"), icon: <MessageSquare size={18} /> },
    { key: "crop-doctor", label: t(lang, "navCropDoctor"), icon: <Stethoscope size={18} /> },
    { key: "farm", label: t(lang, "navMyFarm"), icon: <Sprout size={18} /> },
    { key: "settings", label: t(lang, "navSettings"), icon: <Settings size={18} /> },
  ];

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand" onClick={() => navigate("home")}>
          <span className="brand-dot"><Sprout size={19} /></span>
          <span>{t(lang, "appName")}</span>
        </div>

        <nav className="desktop-nav">
          {navItems.map((n) => (
            <button
              key={n.key}
              className={`nav-btn ${(page === n.key || (n.key === "assistant" && (page === "voice" || page === "camera"))) ? "active" : ""}`}
              onClick={() => navigate(n.key)}
            >
              {n.icon} {n.label}
            </button>
          ))}
        </nav>

        <div className="row" style={{ flexWrap: "nowrap" }}>
          <select className="select" style={{ width: 108, minHeight: 36, padding: "4px 8px" }} value={lang} onChange={(e) => setLang(e.target.value)} aria-label="Language">
            {SUPPORTED_LANGUAGES.map((l) => (
              <option key={l.code} value={l.code}>{l.native}</option>
            ))}
          </select>
        </div>
      </header>

      <main className="main-content">
        {!online && (
          <div className="banner banner-warn row">
            <WifiOff size={16} /> <span>{t(lang, "offlineBanner")}</span>
          </div>
        )}
        {isFallbackLanguage(lang) && (
          <div className="banner small">
            UI labels fall back to English for this language; AI responses will still target your selected language where supported by the API.
          </div>
        )}

        <Suspense fallback={<div className="card">{t(lang, "loading")}</div>}>
          {page === "home" && <HomePage lang={lang} onNavigate={navigate} />}
          {page === "assistant" && <AssistantPage lang={lang} online={online} />}
          {page === "voice" && <VoicePage lang={lang} onLangChange={setLang} />}
          {page === "camera" && <CameraPage lang={lang} />}
          {page === "crop-doctor" && <CropDoctorPage lang={lang} />}
          {page === "farm" && <FarmPage lang={lang} initialTab={farmTab} />}
          {page === "settings" && (
            <SettingsPage lang={lang} dark={dark} onLangChange={setLang} onToggleDark={() => setDark((d) => !d)} />
          )}
        </Suspense>
      </main>

      <nav className="bottom-nav">
        {navItems.map((n) => (
          <button
            key={n.key}
            className={(page === n.key || (n.key === "assistant" && (page === "voice" || page === "camera"))) ? "active" : ""}
            onClick={() => navigate(n.key)}
          >
            {n.icon}
            <span>{n.label}</span>
          </button>
        ))}
      </nav>
    </div>
  );
};

export default App;
