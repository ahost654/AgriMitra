import React, { useEffect, useState } from "react";
import {
  Bell,
  BookOpen,
  Calculator,
  CheckCircle2,
  CloudSun,
  Download,
  Droplets,
  Edit3,
  FlaskConical,
  Landmark,
  Sprout,
  Store,
  Trash2,
  Upload,
} from "lucide-react";
import { apiFetch } from "../lib/api";
import type { FarmSubTab } from "../types";

interface Props {
  lang: string;
  initialTab?: FarmSubTab;
}

const TABS: Array<{ key: FarmSubTab; label: string; icon: React.ReactNode }> = [
  { key: "farms", label: "Farms & Units", icon: <Sprout size={14} /> },
  { key: "weather", label: "Weather", icon: <CloudSun size={14} /> },
  { key: "recommend", label: "Crop Advisor", icon: <Sprout size={14} /> },
  { key: "irrigation", label: "Irrigation", icon: <Droplets size={14} /> },
  { key: "finances", label: "Finances", icon: <Calculator size={14} /> },
  { key: "market", label: "Market", icon: <Store size={14} /> },
  { key: "soil", label: "Soil", icon: <FlaskConical size={14} /> },
  { key: "calendar", label: "Calendar", icon: <Bell size={14} /> },
  { key: "knowledge", label: "Knowledge", icon: <BookOpen size={14} /> },
  { key: "schemes", label: "Schemes", icon: <Landmark size={14} /> },
];

export const FarmPage: React.FC<Props> = ({ lang, initialTab = "farms" }) => {
  const [tab, setTab] = useState<FarmSubTab>(initialTab);
  useEffect(() => {
    setTab(initialTab);
  }, [initialTab]);

  return (
    <div>
      <div className="tabs">
        {TABS.map((item) => (
          <button
            key={item.key}
            className={`tab-btn ${tab === item.key ? "active" : ""}`}
            onClick={() => setTab(item.key)}
            style={{ display: "inline-flex", alignItems: "center", gap: 5 }}
          >
            {item.icon} {item.label}
          </button>
        ))}
      </div>

      {tab === "farms" && <FarmsTab />}
      {tab === "weather" && <WeatherTab />}
      {tab === "recommend" && <RecommendTab lang={lang} />}
      {tab === "irrigation" && <IrrigationTab />}
      {tab === "finances" && <FinancesTab />}
      {tab === "market" && <MarketTab />}
      {tab === "soil" && <SoilTab />}
      {tab === "calendar" && <CalendarTab />}
      {tab === "knowledge" && <KnowledgeTab />}
      {tab === "schemes" && <SchemesTab />}
    </div>
  );
};

/* ---------- 1. Farms & Indian Unit Converter ---------- */
const FarmsTab: React.FC = () => {
  const [farms, setFarms] = useState<any[]>([]);
  const [name, setName] = useState("");
  const [district, setDistrict] = useState("");
  const [state, setState] = useState("Telangana");
  const [area, setArea] = useState("2");
  const [areaUnit, setAreaUnit] = useState("acre");
  const [soilType, setSoilType] = useState("black cotton");
  const [waterMethod, setWaterMethod] = useState("drip");
  const [convCat, setConvCat] = useState("area");
  const [convVal, setConvVal] = useState("1");
  const [convFrom, setConvFrom] = useState("acre");
  const [convTo, setConvTo] = useState("gunta");
  const [convRes, setConvRes] = useState<string>("");

  const load = () => apiFetch<{ farms: any[] }>("/api/farms", {}, "farms").then((r) => setFarms(r.farms || [])).catch(() => {});
  useEffect(() => { load(); }, []);

  const addFarm = async () => {
    if (!name.trim()) return;
    await apiFetch("/api/farms", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        name,
        district,
        state,
        area_value: Number(area) || 1,
        area_unit: areaUnit,
        soil_type: soilType,
        irrigation_method: waterMethod,
      }),
    });
    setName("");
    load();
  };

  const runConvert = async () => {
    const r = await apiFetch<{ result: number }>(
      `/api/agri/convert?category=${convCat}&value=${convVal}&from_unit=${convFrom}&to_unit=${convTo}`
    );
    setConvRes(`${convVal} ${convFrom} = ${r.result} ${convTo}`);
  };

  return (
    <div className="grid grid-2">
      <div className="card">
        <h3 style={{ marginTop: 0 }}>My Farms</h3>
        {farms.map((f) => (
          <div key={f.id} className="between" style={{ padding: "8px 0", borderBottom: "1px solid var(--border)" }}>
            <div>
              <strong>{f.name}</strong>
              <div className="small muted">{f.district}, {f.state} · {f.area_value} {f.area_unit} · {f.soil_type} · {f.irrigation_method}</div>
            </div>
            <button className="btn btn-sm btn-danger" onClick={async () => { await apiFetch(`/api/farms/${f.id}`, { method: "DELETE" }); load(); }}>
              <Trash2 size={13} />
            </button>
          </div>
        ))}
        <div className="grid grid-2 mt-2">
          <input className="input" placeholder="Farm name" value={name} onChange={(e) => setName(e.target.value)} />
          <input className="input" placeholder="District" value={district} onChange={(e) => setDistrict(e.target.value)} />
          <input className="input" placeholder="State" value={state} onChange={(e) => setState(e.target.value)} />
          <div className="row" style={{ flexWrap: "nowrap" }}>
            <input className="input" type="number" value={area} onChange={(e) => setArea(e.target.value)} />
            <select className="select" value={areaUnit} onChange={(e) => setAreaUnit(e.target.value)}>
              <option value="acre">acre</option>
              <option value="hectare">hectare</option>
              <option value="gunta">gunta</option>
            </select>
          </div>
          <select className="select" value={soilType} onChange={(e) => setSoilType(e.target.value)}>
            <option value="black cotton">Black cotton</option>
            <option value="red">Red soil</option>
            <option value="loamy">Loamy</option>
            <option value="sandy loam">Sandy loam</option>
            <option value="clay loam">Clay loam</option>
          </select>
          <select className="select" value={waterMethod} onChange={(e) => setWaterMethod(e.target.value)}>
            <option value="drip">Drip</option>
            <option value="sprinkler">Sprinkler</option>
            <option value="furrow">Furrow</option>
            <option value="flood">Flood</option>
            <option value="rainfed">Rainfed</option>
          </select>
        </div>
        <button className="btn btn-primary mt-2" onClick={addFarm}>Save Farm Profile</button>
      </div>

      <div className="card">
        <h3 style={{ marginTop: 0 }}>Indian Unit Converter</h3>
        <div className="grid grid-2">
          <div>
            <label className="field-label">Category</label>
            <select className="select" value={convCat} onChange={(e) => {
              const c = e.target.value;
              setConvCat(c);
              if (c === "area") { setConvFrom("acre"); setConvTo("gunta"); }
              else if (c === "mass") { setConvFrom("quintal"); setConvTo("kg"); }
              else { setConvFrom("kl"); setConvTo("litre"); }
            }}>
              <option value="area">Area (acre, hectare, gunta, cent)</option>
              <option value="mass">Mass (kg, quintal, tonne)</option>
              <option value="volume">Volume (ml, litre, kl)</option>
            </select>
          </div>
          <div>
            <label className="field-label">Value</label>
            <input className="input" type="number" value={convVal} onChange={(e) => setConvVal(e.target.value)} />
          </div>
          <input className="input" value={convFrom} onChange={(e) => setConvFrom(e.target.value)} placeholder="From unit" />
          <input className="input" value={convTo} onChange={(e) => setConvTo(e.target.value)} placeholder="To unit" />
        </div>
        <button className="btn btn-primary mt-2" onClick={runConvert}>Convert</button>
        {convRes && <div className="banner mt-2"><strong>{convRes}</strong></div>}
      </div>
    </div>
  );
};

/* ---------- 2. Weather Intelligence (Open-Meteo) ---------- */
const WeatherTab: React.FC = () => {
  const [lat, setLat] = useState("17.385");
  const [lon, setLon] = useState("78.4867");
  const [data, setData] = useState<any>(null);
  const [err, setErr] = useState("");
  const [loading, setLoading] = useState(false);

  const fetchW = async (refresh = false) => {
    setLoading(true);
    setErr("");
    try {
      const res = await apiFetch(`/api/weather?lat=${lat}&lon=${lon}&refresh=${refresh}`, {}, `weather:${lat}:${lon}`);
      setData(res);
    } catch (e) {
      setErr((e as Error).message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchW(); }, []);

  return (
    <div className="card">
      <div className="between mb-2">
        <h3 style={{ margin: 0 }}>Weather Intelligence (Open-Meteo)</h3>
        <div className="row">
          <input className="input" style={{ width: 100 }} value={lat} onChange={(e) => setLat(e.target.value)} placeholder="Lat" />
          <input className="input" style={{ width: 100 }} value={lon} onChange={(e) => setLon(e.target.value)} placeholder="Lon" />
          <button className="btn btn-sm" onClick={() => fetchW(true)}>{loading ? "Loading..." : "Refresh"}</button>
          <button className="btn btn-sm" onClick={() => {
            navigator.geolocation?.getCurrentPosition((p) => {
              setLat(p.coords.latitude.toFixed(3));
              setLon(p.coords.longitude.toFixed(3));
            });
          }}>Use GPS</button>
        </div>
      </div>

      {err && <div className="banner banner-danger">{err}</div>}
      {data && (
        <>
          <div className="small muted mb-2">
            Source: {data.source} · Updated: {data.fetched_at} {data.cached ? "(cached)" : "(live)"} {data.stale ? "⚠ STALE" : ""}
          </div>
          <div className="grid grid-4 mb-2">
            <div className="card" style={{ background: "var(--surface-alt)" }}><div className="small muted">Temp</div><strong>{data.current?.temperature_2m}°C</strong></div>
            <div className="card" style={{ background: "var(--surface-alt)" }}><div className="small muted">Humidity</div><strong>{data.current?.relative_humidity_2m}%</strong></div>
            <div className="card" style={{ background: "var(--surface-alt)" }}><div className="small muted">Wind</div><strong>{data.current?.wind_speed_10m} km/h</strong></div>
            <div className="card" style={{ background: "var(--surface-alt)" }}><div className="small muted">Today ET₀</div><strong>{data.daily?.et0_fao_evapotranspiration?.[0] ?? "N/A"} mm</strong></div>
          </div>

          <div className="grid grid-2 mb-2">
            {(data.advisories || []).map((a: any, i: number) => (
              <div key={i} className="banner" style={{ margin: 0 }}>
                <strong>{a.title}</strong>
                <div className="small">{a.advice}</div>
              </div>
            ))}
          </div>

          <div className="table-wrap">
            <table>
              <thead>
                <tr><th>Date</th><th>Max / Min °C</th><th>Rain (mm)</th><th>Prob %</th><th>ET₀ (mm)</th></tr>
              </thead>
              <tbody>
                {(data.daily?.time || []).map((d: string, i: number) => (
                  <tr key={d}>
                    <td>{d}</td>
                    <td>{data.daily.temperature_2m_max?.[i]} / {data.daily.temperature_2m_min?.[i]}</td>
                    <td>{data.daily.precipitation_sum?.[i]}</td>
                    <td>{data.daily.precipitation_probability_max?.[i]}%</td>
                    <td>{data.daily.et0_fao_evapotranspiration?.[i]}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  );
};

/* ---------- 3. Deterministic Crop Recommender ---------- */
const RecommendTab: React.FC<{ lang: string }> = ({ lang }) => {
  const [season, setSeason] = useState("Kharif");
  const [soilType, setSoilType] = useState("loamy");
  const [water, setWater] = useState("medium");
  const [area, setArea] = useState("2");
  const [budget, setBudget] = useState("");
  const [prevCrop, setPrevCrop] = useState("");
  const [ph, setPh] = useState("6.8");
  const [res, setRes] = useState<any>(null);

  const run = async () => {
    const data = await apiFetch("/api/agri/recommend-crops", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        season,
        soil_type: soilType,
        water_availability: water,
        area_acres: Number(area) || 1,
        soil_ph: Number(ph) || 6.8,
        budget_inr: budget ? Number(budget) : null,
        previous_crop: prevCrop,
        language: lang,
      }),
    });
    setRes(data);
  };

  return (
    <div className="card">
      <h3 style={{ marginTop: 0 }}>Deterministic Crop Recommendation Engine</h3>
      <div className="grid grid-3">
        <div><label className="field-label">Season</label><select className="select" value={season} onChange={(e) => setSeason(e.target.value)}><option>Kharif</option><option>Rabi</option><option>Zaid</option></select></div>
        <div><label className="field-label">Soil Type</label><select className="select" value={soilType} onChange={(e) => setSoilType(e.target.value)}><option value="loamy">Loamy</option><option value="black cotton">Black cotton</option><option value="red">Red</option><option value="sandy loam">Sandy loam</option><option value="clay loam">Clay loam</option><option value="alluvial">Alluvial</option></select></div>
        <div><label className="field-label">Water Availability</label><select className="select" value={water} onChange={(e) => setWater(e.target.value)}><option value="low">Low</option><option value="medium">Medium</option><option value="high">High</option></select></div>
        <div><label className="field-label">Area (acres)</label><input className="input" type="number" value={area} onChange={(e) => setArea(e.target.value)} /></div>
        <div><label className="field-label">Soil pH</label><input className="input" type="number" step="0.1" value={ph} onChange={(e) => setPh(e.target.value)} /></div>
        <div><label className="field-label">Budget (INR, optional)</label><input className="input" type="number" value={budget} onChange={(e) => setBudget(e.target.value)} placeholder="e.g., 50000" /></div>
        <div><label className="field-label">Previous Crop (optional)</label><input className="input" value={prevCrop} onChange={(e) => setPrevCrop(e.target.value)} placeholder="e.g., Cotton" /></div>
      </div>
      <button className="btn btn-primary mt-2" onClick={run}>Get Ranked Crops</button>

      {res && (
        <div className="mt-3">
          <div className="small muted mb-2">{res.disclaimer}</div>
          <div className="grid grid-2">
            {(res.recommended || []).map((c: any) => (
              <div key={c.id} className="card" style={{ background: "var(--surface-alt)" }}>
                <div className="between">
                  <strong>{c.name}</strong>
                  <span className="badge">Score {c.score}</span>
                </div>
                <div className="small muted">{c.duration_days} · Water: {c.water_requirement} · Sowing: {c.sowing_window}</div>
                <div className="small mt-1">Est. investment: ₹{c.estimated_investment_inr[0].toLocaleString("en-IN")} – ₹{c.estimated_investment_inr[1].toLocaleString("en-IN")}</div>
                <div className="small">Expected yield: {c.expected_yield_quintals[0]} – {c.expected_yield_quintals[1]} q</div>
                <div className="small">Moderate profit est.: ₹{c.profit_scenarios_inr.moderate.toLocaleString("en-IN")}</div>
                <ul className="small" style={{ margin: "6px 0 0", paddingLeft: 18 }}>
                  {(c.reasons || []).map((r: string, i: number) => <li key={i}>{r}</li>)}
                </ul>
              </div>
            ))}
          </div>
          {res.rejected?.length > 0 && (
            <div className="mt-2 small muted">
              <strong>Filtered out ({res.rejected.length}):</strong>{" "}
              {res.rejected.map((r: any) => `${r.crop} (${r.reasons[0]})`).join(" · ")}
            </div>
          )}
        </div>
      )}
    </div>
  );
};

/* ---------- 4. FAO-56 Irrigation Planner ---------- */
const IrrigationTab: React.FC = () => {
  const [crop, setCrop] = useState("Cotton");
  const [stage, setStage] = useState("mid");
  const [area, setArea] = useState("2");
  const [method, setMethod] = useState("drip");
  const [et0, setEt0] = useState("5.2");
  const [rain, setRain] = useState("0");
  const [soil, setSoil] = useState("black cotton");
  const [res, setRes] = useState<any>(null);

  const calc = async () => {
    const data = await apiFetch("/api/agri/irrigation-plan", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        crop_name: crop,
        growth_stage: stage,
        area_acres: Number(area) || 1,
        irrigation_method: method,
        et0_mm_per_day: Number(et0) || 5,
        expected_rainfall_mm_week: Number(rain) || 0,
        soil_type: soil,
      }),
    });
    setRes(data);
  };

  return (
    <div className="card">
      <h3 style={{ marginTop: 0 }}>FAO-56 Irrigation Planner (ETc = Kc × ET₀)</h3>
      <div className="grid grid-3">
        <div><label className="field-label">Crop</label><input className="input" value={crop} onChange={(e) => setCrop(e.target.value)} /></div>
        <div><label className="field-label">Growth Stage</label><select className="select" value={stage} onChange={(e) => setStage(e.target.value)}><option value="initial">Initial</option><option value="development">Development</option><option value="mid">Mid-season (flowering)</option><option value="late">Late-season</option></select></div>
        <div><label className="field-label">Area (acres)</label><input className="input" type="number" value={area} onChange={(e) => setArea(e.target.value)} /></div>
        <div><label className="field-label">Method</label><select className="select" value={method} onChange={(e) => setMethod(e.target.value)}><option value="drip">Drip (~90%)</option><option value="sprinkler">Sprinkler (~75%)</option><option value="furrow">Furrow (~60%)</option><option value="flood">Flood (~50%)</option></select></div>
        <div><label className="field-label">ET₀ (mm/day)</label><input className="input" type="number" step="0.1" value={et0} onChange={(e) => setEt0(e.target.value)} /></div>
        <div><label className="field-label">Expected Rain (mm/week)</label><input className="input" type="number" step="1" value={rain} onChange={(e) => setRain(e.target.value)} /></div>
        <div><label className="field-label">Soil Type</label><select className="select" value={soil} onChange={(e) => setSoil(e.target.value)}><option value="black cotton">Black cotton</option><option value="loamy">Loamy</option><option value="sandy loam">Sandy loam</option><option value="red">Red</option></select></div>
      </div>
      <button className="btn btn-primary mt-2" onClick={calc}>Calculate Water Budget</button>
      {res && (
        <div className="card mt-2" style={{ background: "var(--surface-alt)" }}>
          <div className="grid grid-4">
            <div><div className="small muted">Kc ({res.growth_stage})</div><strong>{res.kc}</strong></div>
            <div><div className="small muted">ETc / day</div><strong>{res.etc_mm_per_day} mm</strong></div>
            <div><div className="small muted">Weekly Gross</div><strong>{res.gross_liters_week.toLocaleString("en-IN")} L</strong></div>
            <div><div className="small muted">Daily Gross</div><strong>{res.gross_liters_day.toLocaleString("en-IN")} L</strong></div>
          </div>
          <p className="mt-2"><strong>Recommendation:</strong> {res.recommendation}</p>
          <div className="small muted">{res.soil_note} · Source: {res.kc_source}</div>
          {res.water_shortage_warning && <div className="banner banner-warn mt-1">{res.water_shortage_warning}</div>}
          <div className="small muted mt-1">{res.disclaimer}</div>
        </div>
      )}
    </div>
  );
};

/* ---------- 5. Deterministic Financial Planner ---------- */
const FinancesTab: React.FC = () => {
  const [form, setForm] = useState({
    crop_name: "Cotton", area_acres: 2, seed_cost: 3000, fertilizer_cost: 8000,
    pesticide_ipm_cost: 4000, labour_cost: 16000, irrigation_cost: 2000,
    equipment_cost: 5000, transport_cost: 2000, other_cost: 1000,
    expected_yield_quintals_per_acre: 9, expected_price_per_quintal: 7000,
  });
  const [res, setRes] = useState<any>(null);

  const calc = async (save = false) => {
    const data = await apiFetch("/api/agri/financial-plan", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ...form, save, title: `${form.crop_name} Plan` }),
    });
    setRes(data);
  };

  return (
    <div className="card">
      <h3 style={{ marginTop: 0 }}>Farm Financial Planner (Pure Python Arithmetic)</h3>
      <div className="grid grid-4">
        {Object.entries(form).map(([k, v]) => (
          <div key={k}>
            <label className="field-label">{k.replace(/_/g, " ")}</label>
            <input
              className="input"
              type={typeof v === "number" ? "number" : "text"}
              value={v}
              onChange={(e) => setForm({ ...form, [k]: typeof v === "number" ? Number(e.target.value) : e.target.value })}
            />
          </div>
        ))}
      </div>
      <div className="row mt-2">
        <button className="btn btn-primary" onClick={() => calc(false)}>Calculate Scenarios</button>
        <button className="btn" onClick={() => calc(true)}>Save Plan</button>
      </div>
      {res && (
        <div className="mt-2">
          <div className="grid grid-4 mb-2">
            <div className="card" style={{ background: "var(--surface-alt)" }}><div className="small muted">Total Cost</div><strong>{res.formatted_total_cost}</strong></div>
            <div className="card" style={{ background: "var(--surface-alt)" }}><div className="small muted">Est. Revenue</div><strong>{res.formatted_revenue}</strong></div>
            <div className="card" style={{ background: "var(--surface-alt)" }}><div className="small muted">Est. Profit</div><strong>{res.formatted_profit}</strong></div>
            <div className="card" style={{ background: "var(--surface-alt)" }}><div className="small muted">ROI / Break-even</div><strong>{res.roi_percent}% · {res.breakeven_yield_per_acre} q/ac</strong></div>
          </div>
          <div className="table-wrap">
            <table>
              <thead><tr><th>Scenario</th><th>Yield (q)</th><th>Price (₹/q)</th><th>Revenue</th><th>Profit/Loss</th><th>ROI</th></tr></thead>
              <tbody>
                {(res.scenarios || []).map((s: any) => (
                  <tr key={s.scenario}>
                    <td>{s.scenario}</td>
                    <td>{s.yield_quintals}</td>
                    <td>₹{s.price_per_quintal}</td>
                    <td>₹{s.revenue_inr.toLocaleString("en-IN")}</td>
                    <td>₹{s.profit_inr.toLocaleString("en-IN")}</td>
                    <td>{s.roi_percent}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="small muted mt-1">{res.disclaimer}</div>
        </div>
      )}
    </div>
  );
};

/* ---------- 6. Market Intelligence (AGMARKNET + CSV) ---------- */
const MarketTab: React.FC = () => {
  const [prices, setPrices] = useState<any[]>([]);
  const [commodity, setCommodity] = useState("");
  const [state, setState] = useState("Telangana");
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  const load = async () => {
    const res = await apiFetch<{ prices: any[] }>(
      `/api/market/prices?commodity=${encodeURIComponent(commodity)}&state=${encodeURIComponent(state)}`,
      {},
      "market_prices"
    );
    setPrices(res.prices || []);
  };
  useEffect(() => { load(); }, []);

  const refreshLive = async () => {
    setBusy(true); setErr(""); setMsg("");
    try {
      const r = await apiFetch<{ saved_records: number }>(`/api/market/refresh?state=${encodeURIComponent(state)}&commodity=${encodeURIComponent(commodity)}`, { method: "POST" });
      setMsg(`Synced ${r.saved_records} AGMARKNET records.`);
      load();
    } catch (e) { setErr((e as Error).message); }
    finally { setBusy(false); }
  };

  const uploadCsv = async (f: File) => {
    setBusy(true); setErr(""); setMsg("");
    const fd = new FormData();
    fd.append("file", f);
    try {
      const r = await apiFetch<{ imported: number }>("/api/market/import-csv", { method: "POST", body: fd });
      setMsg(`Imported ${r.imported} CSV price rows.`);
      load();
    } catch (e) { setErr((e as Error).message); }
    finally { setBusy(false); }
  };

  const downloadCsv = async (live = false) => {
    setBusy(true); setErr(""); setMsg("");
    try {
      const qs = `commodity=${encodeURIComponent(commodity)}&state=${encodeURIComponent(state)}&live=${live}`;
      const res = await fetch(`/api/market/export-csv?${qs}`);
      if (!res.ok) {
        const j = await res.json().catch(() => null);
        throw new Error(j?.detail || `CSV download failed (${res.status})`);
      }
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = live ? "agmarknet_live_prices.csv" : "market_prices.csv";
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      if (live) {
        setMsg("Downloaded live AGMARKNET CSV and cached records locally.");
        load();
      } else {
        setMsg("Exported market prices CSV.");
      }
    } catch (e) {
      setErr((e as Error).message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="card">
      <h3 style={{ marginTop: 0 }}>Market Prices (data.gov.in / AGMARKNET)</h3>
      <div className="row mb-2">
        <input className="input" style={{ maxWidth: 180 }} placeholder="Commodity" value={commodity} onChange={(e) => setCommodity(e.target.value)} />
        <input className="input" style={{ maxWidth: 160 }} placeholder="State" value={state} onChange={(e) => setState(e.target.value)} />
        <button className="btn btn-sm" disabled={busy} onClick={load}>Filter</button>
        <button className="btn btn-sm btn-primary" disabled={busy} onClick={refreshLive}>
          {busy ? "Working..." : "Sync Live"}
        </button>
        <button className="btn btn-sm" disabled={busy} onClick={() => downloadCsv(true)}>
          <Download size={14} /> Get Live CSV
        </button>
        <button className="btn btn-sm" disabled={busy || prices.length === 0} onClick={() => downloadCsv(false)}>
          <Download size={14} /> Export CSV
        </button>
        <label className="btn btn-sm">
          <Upload size={14} /> Import CSV
          <input
            type="file"
            accept=".csv,text/csv"
            hidden
            onChange={(e) => {
              const f = e.target.files?.[0];
              e.target.value = "";
              if (f) uploadCsv(f);
            }}
          />
        </label>
        <a className="btn btn-sm" href="/api/market/template-csv" download="market_prices_template.csv">
          <Download size={14} /> CSV Template
        </a>
      </div>
      {msg && <div className="banner">{msg}</div>}
      {err && <div className="banner banner-warn">{err}</div>}
      {prices.length === 0 ? (
        <div className="small muted">No mandi prices cached yet. Click "Sync Live" / "Get Live CSV" (requires data.gov.in key), or import an AGMARKNET CSV using the template above.</div>
      ) : (
        <div className="table-wrap">
          <table>
            <thead><tr><th>Commodity</th><th>Market</th><th>Min</th><th>Modal</th><th>Max</th><th>Date</th><th>Source</th></tr></thead>
            <tbody>
              {prices.map((p) => (
                <tr key={p.id}>
                  <td>{p.commodity}</td>
                  <td>{p.market}, {p.district}</td>
                  <td>₹{p.min_price ?? "-"}</td>
                  <td><strong>₹{p.modal_price ?? "-"}</strong></td>
                  <td>₹{p.max_price ?? "-"}</td>
                  <td>{p.arrival_date} {p.is_stale ? "⚠" : ""}</td>
                  <td className="small">{p.source}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};

/* ---------- 7. Soil Report Analysis ---------- */
const SoilTab: React.FC = () => {
  const [reports, setReports] = useState<any[]>([]);
  const [ph, setPh] = useState("");
  const [n, setN] = useState("");
  const [p, setP] = useState("");
  const [k, setK] = useState("");
  const [oc, setOc] = useState("");
  const [ec, setEc] = useState("");
  const [extracting, setExtracting] = useState(false);
  const [saving, setSaving] = useState(false);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editForm, setEditForm] = useState<Record<string, string>>({});
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  const load = () => apiFetch<{ reports: any[] }>("/api/soil/reports").then((r) => setReports(r.reports || [])).catch(() => {});
  useEffect(() => { load(); }, []);

  const upload = async (f: File) => {
    setErr("");
    setMsg("");
    setExtracting(true);
    const fd = new FormData();
    fd.append("file", f);
    try {
      const res = await apiFetch<{ message?: string }>("/api/soil/extract", { method: "POST", body: fd });
      setMsg(res.message || "Soil values extracted. Please verify and confirm.");
      await load();
    } catch (e) {
      setErr((e as Error).message);
    } finally {
      setExtracting(false);
    }
  };

  const saveManual = async () => {
    setErr("");
    setMsg("");
    setSaving(true);
    try {
      await apiFetch("/api/soil/reports", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          ph: ph ? Number(ph) : null,
          nitrogen: n ? Number(n) : null,
          phosphorus: p ? Number(p) : null,
          potassium: k ? Number(k) : null,
          organic_carbon: oc ? Number(oc) : null,
          electrical_conductivity: ec ? Number(ec) : null,
          confirmed_by_user: true,
        }),
      });
      setPh(""); setN(""); setP(""); setK(""); setOc(""); setEc("");
      setMsg("Manual soil report saved.");
      await load();
    } catch (e) {
      setErr((e as Error).message);
    } finally {
      setSaving(false);
    }
  };

  const startEdit = (r: any) => {
    setEditingId(r.id);
    setEditForm({
      lab_name: r.lab_name ?? "",
      sample_date: r.sample_date ?? "",
      ph: r.ph != null ? String(r.ph) : "",
      nitrogen: r.nitrogen != null ? String(r.nitrogen) : "",
      phosphorus: r.phosphorus != null ? String(r.phosphorus) : "",
      potassium: r.potassium != null ? String(r.potassium) : "",
      organic_carbon: r.organic_carbon != null ? String(r.organic_carbon) : "",
      electrical_conductivity: r.electrical_conductivity != null ? String(r.electrical_conductivity) : "",
    });
  };

  const saveEdit = async (reportId: string) => {
    setSaving(true);
    setErr("");
    try {
      await apiFetch(`/api/soil/reports/${reportId}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          lab_name: editForm.lab_name || "",
          sample_date: editForm.sample_date || "",
          ph: editForm.ph ? Number(editForm.ph) : null,
          nitrogen: editForm.nitrogen ? Number(editForm.nitrogen) : null,
          phosphorus: editForm.phosphorus ? Number(editForm.phosphorus) : null,
          potassium: editForm.potassium ? Number(editForm.potassium) : null,
          organic_carbon: editForm.organic_carbon ? Number(editForm.organic_carbon) : null,
          electrical_conductivity: editForm.electrical_conductivity ? Number(editForm.electrical_conductivity) : null,
          confirmed_by_user: true,
        }),
      });
      setEditingId(null);
      setMsg("Soil report updated & confirmed.");
      await load();
    } catch (e) {
      setErr((e as Error).message);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="card overlay-host">
      {extracting && (
        <div className="processing-overlay" role="status" aria-live="polite">
          <div className="spinner" />
          <strong>Processing Soil Report...</strong>
          <div className="small muted" style={{ maxWidth: 340 }}>
            Extracting pH, NPK, Organic Carbon, EC, and micronutrients with Gemini AI. This can take 15–35 seconds.
          </div>
        </div>
      )}

      <div className="between mb-2">
        <h3 style={{ margin: 0 }}>Soil Report Analysis</h3>
        <label className={`btn btn-sm btn-primary ${extracting ? "muted" : ""}`}>
          <Upload size={14} /> {extracting ? "Extracting..." : "Extract from Photo/PDF (Gemini)"}
          <input
            type="file"
            accept="image/*,.pdf,application/pdf"
            hidden
            disabled={extracting}
            onChange={(e) => {
              const f = e.target.files?.[0];
              e.target.value = "";
              if (f) upload(f);
            }}
          />
        </label>
      </div>
      {msg && <div className="banner">{msg}</div>}
      {err && <div className="banner banner-warn">{err}</div>}
      <div className="grid grid-3 mb-2">
        <input className="input" type="number" step="0.1" placeholder="pH (e.g., 6.8)" value={ph} onChange={(e) => setPh(e.target.value)} />
        <input className="input" type="number" step="0.1" placeholder="Nitrogen (N kg/ha)" value={n} onChange={(e) => setN(e.target.value)} />
        <input className="input" type="number" step="0.1" placeholder="Phosphorus (P kg/ha)" value={p} onChange={(e) => setP(e.target.value)} />
        <input className="input" type="number" step="0.1" placeholder="Potassium (K kg/ha)" value={k} onChange={(e) => setK(e.target.value)} />
        <input className="input" type="number" step="0.01" placeholder="Organic Carbon %" value={oc} onChange={(e) => setOc(e.target.value)} />
        <input className="input" type="number" step="0.01" placeholder="EC (dS/m)" value={ec} onChange={(e) => setEc(e.target.value)} />
      </div>
      <button className="btn btn-sm" disabled={saving || extracting} onClick={saveManual}>
        {saving ? "Saving..." : "Add Manual Soil Report"}
      </button>

      <div className="mt-3">
        {reports.length === 0 ? (
          <div className="small muted">No soil reports saved yet. Upload a Soil Health Card image/PDF or enter values manually above.</div>
        ) : reports.map((r) => (
          <div key={r.id} className="card mb-2" style={{ background: "var(--surface-alt)" }}>
            <div className="between">
              <div>
                <strong>
                  pH {r.ph ?? "-"} · N {r.nitrogen ?? "-"} · P {r.phosphorus ?? "-"} · K {r.potassium ?? "-"} · OC {r.organic_carbon ?? "-"}% · EC {r.electrical_conductivity ?? "-"}
                </strong>
                <div className="small muted">
                  {r.lab_name || "Lab not specified"} {r.sample_date ? `· ${r.sample_date}` : ""} · Source: {r.source_model || r.source_provider}
                </div>
              </div>
              <div className="row">
                <span className={`badge ${r.confirmed_by_user ? "" : "badge-warn"}`}>
                  {r.confirmed_by_user ? "Confirmed" : "Needs Confirmation"}
                </span>
                {!r.confirmed_by_user && (
                  <button className="btn btn-sm btn-primary" disabled={saving} onClick={async () => {
                    setSaving(true);
                    try {
                      await apiFetch(`/api/soil/reports/${r.id}`, {
                        method: "PUT", headers: { "Content-Type": "application/json" },
                        body: JSON.stringify({ confirmed_by_user: true }),
                      });
                      await load();
                    } finally {
                      setSaving(false);
                    }
                  }}><CheckCircle2 size={13} /> Confirm</button>
                )}
                <button className="btn btn-sm" onClick={() => (editingId === r.id ? setEditingId(null) : startEdit(r))}>
                  <Edit3 size={13} /> Edit
                </button>
                <button className="btn btn-sm btn-danger" onClick={async () => {
                  await apiFetch(`/api/soil/reports/${r.id}`, { method: "DELETE" });
                  if (editingId === r.id) setEditingId(null);
                  load();
                }}>
                  <Trash2 size={13} />
                </button>
              </div>
            </div>

            {r.image_id && (
              <div className="mt-2">
                <img src={`/api/images/${r.image_id}`} alt="Soil report" style={{ maxHeight: 110, borderRadius: 8 }} />
              </div>
            )}

            {r.micronutrients && Object.keys(r.micronutrients).length > 0 && (
              <div className="small mt-1">
                <strong>Micronutrients:</strong>{" "}
                {Object.entries(r.micronutrients).map(([mk, mv]) => `${mk}: ${mv}`).join(" · ")}
              </div>
            )}

            {editingId === r.id && (
              <div className="card mt-2" style={{ background: "var(--surface)" }}>
                <div className="grid grid-4">
                  <input className="input" placeholder="Lab Name" value={editForm.lab_name} onChange={(e) => setEditForm({ ...editForm, lab_name: e.target.value })} />
                  <input className="input" placeholder="Sample Date" value={editForm.sample_date} onChange={(e) => setEditForm({ ...editForm, sample_date: e.target.value })} />
                  <input className="input" type="number" step="0.1" placeholder="pH" value={editForm.ph} onChange={(e) => setEditForm({ ...editForm, ph: e.target.value })} />
                  <input className="input" type="number" step="0.1" placeholder="N" value={editForm.nitrogen} onChange={(e) => setEditForm({ ...editForm, nitrogen: e.target.value })} />
                  <input className="input" type="number" step="0.1" placeholder="P" value={editForm.phosphorus} onChange={(e) => setEditForm({ ...editForm, phosphorus: e.target.value })} />
                  <input className="input" type="number" step="0.1" placeholder="K" value={editForm.potassium} onChange={(e) => setEditForm({ ...editForm, potassium: e.target.value })} />
                  <input className="input" type="number" step="0.01" placeholder="OC %" value={editForm.organic_carbon} onChange={(e) => setEditForm({ ...editForm, organic_carbon: e.target.value })} />
                  <input className="input" type="number" step="0.01" placeholder="EC" value={editForm.electrical_conductivity} onChange={(e) => setEditForm({ ...editForm, electrical_conductivity: e.target.value })} />
                </div>
                <div className="row mt-2">
                  <button className="btn btn-sm btn-primary" disabled={saving} onClick={() => saveEdit(r.id)}>Save & Confirm</button>
                  <button className="btn btn-sm" onClick={() => setEditingId(null)}>Cancel</button>
                </div>
              </div>
            )}

            <ul className="small" style={{ margin: "6px 0 0" }}>
              {(r.recommendations || []).map((rec: string, i: number) => <li key={i}>{rec}</li>)}
            </ul>
          </div>
        ))}
      </div>
    </div>
  );
};

/* ---------- 8. Farm Calendar ---------- */
const CalendarTab: React.FC = () => {
  const [items, setItems] = useState<any[]>([]);
  const [notice, setNotice] = useState("");
  const [title, setTitle] = useState("");
  const [category, setCategory] = useState("irrigation");
  const [dueDate, setDueDate] = useState(new Date().toISOString().slice(0, 10));

  const load = () => apiFetch<{ reminders: any[]; notice: string }>("/api/calendar/reminders", {}, "reminders").then((r) => {
    setItems(r.reminders || []);
    setNotice(r.notice || "");
  }).catch(() => {});
  useEffect(() => { load(); }, []);

  const add = async () => {
    if (!title.trim()) return;
    await apiFetch("/api/calendar/reminders", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title, category, due_date: dueDate }),
    });
    setTitle("");
    load();
  };

  return (
    <div className="card">
      <div className="between">
        <h3 style={{ marginTop: 0 }}>Farm Calendar & Reminders</h3>
        <button className="btn btn-sm" onClick={() => Notification?.requestPermission?.()}>Enable Browser Notifications</button>
      </div>
      {notice && <div className="banner banner-warn small">{notice}</div>}
      <div className="row mb-2">
        <input className="input" style={{ flex: 2 }} placeholder="Reminder (e.g., Inspect cotton for bollworm)" value={title} onChange={(e) => setTitle(e.target.value)} />
        <select className="select" style={{ width: 140 }} value={category} onChange={(e) => setCategory(e.target.value)}>
          <option value="sowing">Sowing</option>
          <option value="irrigation">Irrigation</option>
          <option value="fertilizer">Fertilizer</option>
          <option value="pest">Pest Check</option>
          <option value="harvest">Harvest</option>
        </select>
        <input className="input" style={{ width: 155 }} type="date" value={dueDate} onChange={(e) => setDueDate(e.target.value)} />
        <button className="btn btn-primary" onClick={add}>Add</button>
      </div>
      {items.map((r) => (
        <div key={r.id} className="between" style={{ padding: "8px 0", borderBottom: "1px solid var(--border)", opacity: r.is_completed ? 0.55 : 1 }}>
          <div>
            <strong style={{ textDecoration: r.is_completed ? "line-through" : "none" }}>{r.title}</strong>
            <div className="small muted">{r.category} · {r.due_date}</div>
          </div>
          <div className="row">
            <button className="btn btn-sm" onClick={async () => { await apiFetch(`/api/calendar/reminders/${r.id}/toggle`, { method: "POST" }); load(); }}>
              {r.is_completed ? "Undo" : "Done"}
            </button>
            <button className="btn btn-sm btn-danger" onClick={async () => { await apiFetch(`/api/calendar/reminders/${r.id}`, { method: "DELETE" }); load(); }}>
              <Trash2 size={13} />
            </button>
          </div>
        </div>
      ))}
    </div>
  );
};

/* ---------- 9. Curated Knowledge Base (SQLite FTS5) ---------- */
const KnowledgeTab: React.FC = () => {
  const [q, setQ] = useState("");
  const [results, setResults] = useState<any[]>([]);
  const [docs, setDocs] = useState<any[]>([]);
  const [title, setTitle] = useState("");
  const [content, setContent] = useState("");

  const loadDocs = () => apiFetch<{ documents: any[] }>("/api/knowledge/documents", {}, "kb_docs").then((r) => setDocs(r.documents || [])).catch(() => {});
  useEffect(() => { loadDocs(); }, []);

  const search = async () => {
    if (!q.trim()) return;
    const r = await apiFetch<{ results: any[] }>(`/api/knowledge/search?q=${encodeURIComponent(q)}`);
    setResults(r.results || []);
  };

  const ingest = async () => {
    if (!title.trim() || content.length < 10) return;
    await apiFetch("/api/knowledge/ingest", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title, content }),
    });
    setTitle(""); setContent("");
    loadDocs();
  };

  return (
    <div className="card">
      <h3 style={{ marginTop: 0 }}>Agricultural Knowledge Base (SQLite FTS5)</h3>
      <div className="row mb-2" style={{ flexWrap: "nowrap" }}>
        <input className="input" placeholder="Search IPM, blast, thrips, FAO-56, soil pH..." value={q} onChange={(e) => setQ(e.target.value)} onKeyDown={(e) => e.key === "Enter" && search()} />
        <button className="btn btn-primary" onClick={search}>Search</button>
      </div>
      {results.map((r) => (
        <div key={r.chunk_id} className="card mb-2" style={{ background: "var(--surface-alt)" }}>
          <strong>{r.title}</strong> <span className="badge">{r.crop}</span>
          <p className="small" style={{ margin: "4px 0" }}>{r.snippet}</p>
          <div className="small muted">{r.publisher} · {r.source_url && <a href={r.source_url} target="_blank" rel="noreferrer">{r.source_url}</a>}</div>
        </div>
      ))}

      <div className="mt-3">
        <strong>Add Note / Advisory ({docs.length} documents indexed)</strong>
        <input className="input mt-1" placeholder="Title" value={title} onChange={(e) => setTitle(e.target.value)} />
        <textarea className="textarea mt-1" placeholder="Paste advisory text..." value={content} onChange={(e) => setContent(e.target.value)} />
        <div className="row mt-1">
          <button className="btn btn-sm btn-primary" onClick={ingest}>Index Note</button>
          <label className="btn btn-sm">
            <Upload size={14} /> Ingest PDF
            <input type="file" accept=".pdf" hidden onChange={async (e) => {
              const f = e.target.files?.[0];
              if (!f) return;
              const fd = new FormData(); fd.append("file", f);
              await apiFetch("/api/knowledge/ingest-pdf", { method: "POST", body: fd });
              loadDocs();
            }} />
          </label>
        </div>
      </div>
    </div>
  );
};

/* ---------- 10. Government Schemes ---------- */
const SchemesTab: React.FC = () => {
  const [schemes, setSchemes] = useState<any[]>([]);
  useEffect(() => {
    apiFetch<{ schemes: any[] }>("/api/agri/schemes", {}, "schemes").then((r) => setSchemes(r.schemes || [])).catch(() => {});
  }, []);

  return (
    <div className="grid grid-2">
      {schemes.map((s) => (
        <div key={s.id} className="card">
          <span className="badge">{s.category}</span>
          <h3 style={{ margin: "6px 0 4px" }}>{s.name}</h3>
          <p className="small">{s.description}</p>
          <div className="small"><strong>Eligibility:</strong> {s.eligibility}</div>
          <div className="small mt-1"><strong>Process:</strong> {s.application_process}</div>
          <div className="small mt-1 muted">Verified: {s.verification_date} · Never share Aadhaar/bank OTPs outside official portals.</div>
          <a className="btn btn-sm btn-primary mt-2" href={s.official_website} target="_blank" rel="noreferrer">Official Portal</a>
        </div>
      ))}
    </div>
  );
};

export default FarmPage;
