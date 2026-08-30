import { Component, lazy, Suspense, useEffect, useMemo, useRef, useState } from "react";
import { api } from "../lib/api";
import type { Campaign, Dashboard, Evaluation } from "../types";

type Tone = "neutral" | "red" | "orange" | "blue" | "green" | "purple";
type Theme = "light" | "dark" | "system";
type Briefing = {
  title: string;
  generated_at: string;
  data_label: string;
  views: Record<string, string>;
};
type LiveAnalysis = {
  status: string;
  workflow_id?: string | null;
  attack_id?: string | null;
  active_node?: string | null;
  stage_label: string;
  stage_index: number;
  stage_count: number;
  scenario_id?: string | null;
  attack_name?: string | null;
  severity?: string | null;
  fidelity?: number | null;
  detection_rate?: number | null;
  decision_counts: { BLOCK: number; REVIEW: number; ALLOW: number };
  signals: Array<{ name: string; observations: number }>;
  last_event?: { summary?: string } | null;
  updated_at: string;
  data_label: string;
};
const NarrativeResponse = lazy(async () => {
  const module = await import("./ai-elements/message");
  return { default: module.MessageResponse };
});

const nav = [
  ["dashboard", "Overview", "grid"],
  ["intelligence", "Threat Intelligence", "radar"],
  ["generate", "Attack Lab", "spark"],
  ["simulate", "Simulation Twin", "network"],
  ["live", "Red Team", "target"],
  ["defense", "Blue Team", "shield"],
  ["agentic", "Agentic Security", "agent"],
  ["risk", "Risk Graph", "nodes"],
  ["evaluate", "Evaluation", "chart"],
  ["campaigns", "Campaigns", "flag"],
  ["reports", "Reports", "file"],
  ["health", "System Health", "pulse"],
] as const;
const pct = (n: number | null | undefined) =>
  n == null ? "—" : `${(n * 100).toFixed(1)}%`;
const pretty = (n: unknown) =>
  typeof n === "number" ? n.toLocaleString() : String(n ?? "—");
const riskTone = (s?: string): Tone =>
  s === "CRITICAL" || s === "HIGH" ? "red" : s === "MEDIUM" ? "orange" : "blue";

function Icon({ name, size = 18 }: { name: string; size?: number }) {
  const p: Record<string, React.ReactNode> = {
    grid: (
      <>
        <rect x="3" y="3" width="7" height="7" rx="1" />
        <rect x="14" y="3" width="7" height="7" rx="1" />
        <rect x="3" y="14" width="7" height="7" rx="1" />
        <rect x="14" y="14" width="7" height="7" rx="1" />
      </>
    ),
    radar: (
      <>
        <circle cx="12" cy="12" r="8" />
        <path d="M12 4v8l5 3M4 12h16" />
      </>
    ),
    spark: <path d="m4 17 5-6 4 3 7-8M16 6h4v4" />,
    network: (
      <>
        <circle cx="5" cy="12" r="2" />
        <circle cx="19" cy="5" r="2" />
        <circle cx="19" cy="19" r="2" />
        <path d="m7 11 10-5M7 13l10 5" />
      </>
    ),
    target: (
      <>
        <circle cx="12" cy="12" r="8" />
        <circle cx="12" cy="12" r="3" />
        <path d="M12 2v2m0 16v2M2 12h2m16 0h2" />
      </>
    ),
    shield: (
      <path d="M12 3 20 6v5c0 5-3.5 8.5-8 10-4.5-1.5-8-5-8-10V6l8-3Zm-3 9 2 2 4-4" />
    ),
    agent: (
      <>
        <rect x="4" y="7" width="16" height="12" rx="3" />
        <path d="M12 3v4M8 12h.01M16 12h.01M9 16h6" />
      </>
    ),
    nodes: (
      <>
        <circle cx="6" cy="6" r="2" />
        <circle cx="18" cy="7" r="2" />
        <circle cx="12" cy="18" r="2" />
        <path d="m8 7 8 0m-8 1 3 8m6-7-4 7" />
      </>
    ),
    chart: <path d="M4 19V5m0 14h17M8 16l4-5 3 2 5-6" />,
    flag: <path d="M5 21V4m0 1c4-2 6 2 11 0v9c-5 2-7-2-11 0" />,
    file: (
      <>
        <path d="M6 3h8l4 4v14H6z" />
        <path d="M14 3v5h5M9 13h6m-6 4h6" />
      </>
    ),
    pulse: <path d="M3 12h4l2-5 4 10 2-5h6" />,
    search: (
      <>
        <circle cx="10.5" cy="10.5" r="6" />
        <path d="m16 16 4 4" />
      </>
    ),
    bell: (
      <>
        <path d="M18 10a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9M10 22h4" />
      </>
    ),
    menu: <path d="M4 7h16M4 12h16M4 17h16" />,
    chevron: <path d="m9 18 6-6-6-6" />,
    play: <path d="m8 5 11 7-11 7z" />,
    refresh: <path d="M20 11a8 8 0 1 0 1 5M20 4v7h-7" />,
    sun: (
      <>
        <circle cx="12" cy="12" r="4" />
        <path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19M19 5l-1.5 1.5m-11 11L5 19" />
      </>
    ),
    moon: <path d="M20 15.5A8.5 8.5 0 0 1 8.5 4 8.5 8.5 0 1 0 20 15.5Z" />,
    system: (
      <>
        <rect x="3" y="4" width="18" height="13" rx="2" />
        <path d="M8 21h8m-4-4v4" />
      </>
    ),
  };
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.7"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      {p[name] || p.grid}
    </svg>
  );
}
function Badge({
  children,
  tone = "neutral",
}: {
  children: React.ReactNode;
  tone?: Tone;
}) {
  return <span className={`badge badge-${tone}`}>{children}</span>;
}
function Dot({ tone = "blue" }: { tone?: Tone }) {
  return <i className={`dot dot-${tone}`} />;
}
function Button({
  children,
  tone = "primary",
  ...props
}: React.ButtonHTMLAttributes<HTMLButtonElement> & {
  tone?: "primary" | "secondary" | "quiet";
}) {
  return (
    <button
      {...props}
      className={`button button-${tone} ${props.className || ""}`}
    >
      {children}
    </button>
  );
}
function Panel({
  title,
  eyebrow,
  children,
  action,
  className = "",
}: {
  title: string;
  eyebrow?: string;
  children: React.ReactNode;
  action?: React.ReactNode;
  className?: string;
}) {
  return (
    <section className={`panel ${className}`}>
      <header>
        <div>
          {eyebrow && <p className="eyebrow">{eyebrow}</p>}
          <h2>{title}</h2>
        </div>
        {action}
      </header>
      {children}
    </section>
  );
}
function Metric({
  label,
  value,
  detail,
  tone = "neutral",
}: {
  label: string;
  value: string;
  detail?: string;
  tone?: Tone;
}) {
  return (
    <div className={`metric metric-${tone}`}>
      <span>{label}</span>
      <strong>{value}</strong>
      {detail && <small>{detail}</small>}
    </div>
  );
}
function Empty({
  title,
  copy,
  action,
}: {
  title: string;
  copy: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="empty">
      <b>∷</b>
      <strong>{title}</strong>
      <p>{copy}</p>
      {action}
    </div>
  );
}
function Intro({
  eyebrow,
  title,
  copy,
  aside,
}: {
  eyebrow: string;
  title: string;
  copy: string;
  aside?: React.ReactNode;
}) {
  return (
    <section className="intro">
      <div>
        <p className="eyebrow">{eyebrow}</p>
        <h1>{title}</h1>
        <p>{copy}</p>
      </div>
      {aside && <aside>{aside}</aside>}
    </section>
  );
}

function ThemeControl({
  theme,
  setTheme,
}: {
  theme: Theme;
  setTheme: (v: Theme) => void;
}) {
  return (
    <div className="theme-control" aria-label="Theme preference">
      {(["light", "system", "dark"] as Theme[]).map((t) => (
        <button
          aria-label={`${t} theme`}
          title={`${t} theme`}
          className={theme === t ? "active" : ""}
          key={t}
          onClick={() => setTheme(t)}
        >
          <Icon
            name={t === "light" ? "sun" : t === "dark" ? "moon" : "system"}
            size={15}
          />
        </button>
      ))}
    </div>
  );
}
function EvolutionChart({ campaign }: { campaign: Campaign | null }) {
  const data = campaign?.evolution || [];
  if (!data.length)
    return (
      <Empty
        title="No resilience trace"
        copy="Run a campaign to render measured detection through mutation."
      />
    );
  const points = data.map((point, index) => ({
    x: data.length === 1 ? 300 : 34 + (index / (data.length - 1)) * 532,
    y: 22 + (1 - point.detection_rate) * 142,
    ...point,
  }));
  const line = points
    .map((point, index) => `${index ? "L" : "M"}${point.x} ${point.y}`)
    .join(" ");
  const area = `M${points[0].x} 170 ${points.map((point) => `L${point.x} ${point.y}`).join(" ")} L${points.at(-1)?.x} 170 Z`;
  return (
    <div
      className="resilience-chart"
      role="img"
      aria-label="Detection rate across campaign evolution"
    >
      <svg viewBox="0 0 600 205" preserveAspectRatio="none">
        <defs>
          <linearGradient id="resilience-area" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stopColor="var(--attack)" stopOpacity=".28" />
            <stop offset="1" stopColor="var(--attack)" stopOpacity="0" />
          </linearGradient>
        </defs>
        {[22, 69, 116, 170].map((y) => (
          <line key={y} x1="34" x2="566" y1={y} y2={y} />
        ))}
        <path className="chart-area" d={area} />
        <path className="chart-line" d={line} />
        {points.map((point) => (
          <g key={point.version}>
            <circle cx={point.x} cy={point.y} r="4" />
            <text x={point.x} y="191" textAnchor="middle">
              {point.version}
            </text>
            <text
              className="chart-value"
              x={point.x}
              y={point.y - 10}
              textAnchor="middle"
            >
              {pct(point.detection_rate)}
            </text>
          </g>
        ))}
      </svg>
    </div>
  );
}
function Graph({ graph, risk }: { graph: any; risk?: boolean }) {
  const [selected, setSelected] = useState<any>(null);
  const nodes = (graph?.nodes || [])
    .slice(0, 16)
    .map((n: any, i: number) => ({
      ...n,
      x: 68 + (i % 4) * 185 + (i % 2 ? 18 : 0),
      y: 56 + Math.floor(i / 4) * 76,
    }));
  const map = Object.fromEntries(nodes.map((n: any) => [n.id, n]));
  const suspicious = new Set(graph?.suspicious_cluster || []);
  return (
    <div className="graph">
      <div className="graph-legend">
        <span>
          <Dot tone="blue" />
          Relationship strength
        </span>
        <span>
          <Dot tone="red" />
          Elevated risk
        </span>
        <span>{graph?.edges?.length || 0} relationships</span>
      </div>
      <svg
        viewBox="0 0 760 360"
        role="img"
        aria-label="Interactive payment ecosystem graph"
      >
        {(graph?.edges || []).map((e: any, i: number) => {
          const a = map[e.source],
            b = map[e.target];
          return a && b ? (
            <line key={i} x1={a.x} y1={a.y} x2={b.x} y2={b.y} />
          ) : null;
        })}
        {nodes.map((n: any) => {
          const hot = suspicious.has(n.id) || n.risk > 0.6;
          return (
            <g
              role="button"
              tabIndex={0}
              aria-label={`Inspect ${n.label}`}
              onClick={() => setSelected(n)}
              onKeyDown={(e) => e.key === "Enter" && setSelected(n)}
              key={n.id}
              className={`node ${hot ? "hot" : ""} ${selected?.id === n.id ? "selected" : ""}`}
            >
              <circle cx={n.x} cy={n.y} r={hot ? 20 : 16} />
              <text x={n.x} y={n.y + 4} textAnchor="middle">
                {String(n.kind).slice(0, 3).toUpperCase()}
              </text>
              <text
                x={n.x}
                y={n.y + 34}
                textAnchor="middle"
                className="node-label"
              >
                {String(n.label).slice(0, 18)}
              </text>
            </g>
          );
        })}
      </svg>
      <div className="graph-info">
        {selected ? (
          <>
            <div>
              <p className="eyebrow">ENTITY INSPECTION</p>
              <strong>{selected.label}</strong>
              <span>
                {selected.kind} · risk {pct(selected.risk)}
              </span>
            </div>
            <Badge tone={selected.risk > 0.6 ? "red" : "blue"}>
              {selected.risk > 0.6 ? "ELEVATED" : "MONITORED"}
            </Badge>
          </>
        ) : (
          <span>
            Select an entity to inspect contextual risk and relationships.
          </span>
        )}
        {risk && (
          <Button tone="quiet">
            Explain this cluster <Icon name="chevron" size={14} />
          </Button>
        )}
      </div>
    </div>
  );
}

export default function MCVEGAApp({
  section,
  onSectionChange,
}: {
  section: string;
  onSectionChange?: (section: string) => void;
}) {
  const alias: Record<string, string> = {
    overview: "dashboard",
    risk: "simulate",
    campaigns: "live",
    reports: "evaluate",
    health: "dashboard",
    attacks: "generate",
  };
  const current =
    alias[section] || nav.some(([id]) => id === section)
      ? alias[section] || section
      : "dashboard";
  const [dashboard, setDashboard] = useState<Dashboard | null>(null),
    [threats, setThreats] = useState<any[]>([]),
    [attacks, setAttacks] = useState<any[]>([]),
    [graph, setGraph] = useState<any>(null),
    [campaign, setCampaign] = useState<Campaign | null>(null),
    [evaluation, setEvaluation] = useState<Evaluation | null>(null),
    [generated, setGenerated] = useState<any>(null),
    [agentic, setAgentic] = useState<any>(null),
    [activity, setActivity] = useState<any[]>([]),
    [briefing, setBriefing] = useState<Briefing | null>(null),
    [liveAnalysis, setLiveAnalysis] = useState<LiveAnalysis | null>(null),
    [lastSync, setLastSync] = useState<string>("");
  const [attack, setAttack] = useState("AGENT_INTENT_DRIFT_001"),
    [scale, setScale] = useState(12),
    [sophistication, setSophistication] = useState(3),
    [scenario, setScenario] = useState("intent_drift"),
    [theme, setTheme] = useState<Theme>("system"),
    [busy, setBusy] = useState(false),
    [error, setError] = useState(""),
    [loading, setLoading] = useState(true),
    [sectionLoading, setSectionLoading] = useState(false),
    [palette, setPalette] = useState(false),
    [mobile, setMobile] = useState(false),
    [collapsed, setCollapsed] = useState(false);
  const loadedSections = useRef(new Set<string>());
  useEffect(() => {
    const saved = localStorage.getItem("mcvega-theme") as Theme | null;
    if (saved === "light" || saved === "dark" || saved === "system")
      setTheme(saved);
  }, []);
  useEffect(() => {
    const media = matchMedia("(prefers-color-scheme: dark)");
    const apply = () =>
      (document.documentElement.dataset.theme =
        theme === "system" ? (media.matches ? "dark" : "light") : theme);
    apply();
    media.addEventListener("change", apply);
    localStorage.setItem("mcvega-theme", theme);
    return () => media.removeEventListener("change", apply);
  }, [theme]);
  useEffect(() => {
    const h = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setPalette((v) => !v);
      }
      if (e.key === "Escape") {
        setPalette(false);
        setMobile(false);
      }
    };
    addEventListener("keydown", h);
    return () => removeEventListener("keydown", h);
  }, []);
  async function loadAttacks() {
    const payload = await api<any>("/attacks");
    setAttacks(payload.taxonomy || []);
    loadedSections.current.add("attacks");
  }

  async function loadThreats() {
    const payload = await api<any>("/threats");
    setThreats(payload.threats || []);
    loadedSections.current.add("threats");
  }

  async function loadGraph() {
    setGraph(await api<any>("/graph/root"));
    loadedSections.current.add("graph");
  }

  async function loadDashboardBundle() {
    const [dashboardPayload, feed, analysis, briefingPayload] = await Promise.all([
      api<Dashboard>("/dashboard"),
      api<any>("/activity?limit=8"),
      api<LiveAnalysis>("/live-analysis"),
      api<Briefing>("/briefing"),
    ]);
    setDashboard(dashboardPayload);
    setEvaluation(dashboardPayload.evaluation);
    if (dashboardPayload.last_campaign) setCampaign(dashboardPayload.last_campaign);
    setActivity(feed.events || []);
    setLiveAnalysis(analysis);
    setBriefing(briefingPayload);
    const latest = [feed.generated_at, briefingPayload.generated_at]
      .filter(Boolean)
      .sort()
      .at(-1);
    setLastSync(latest || feed.generated_at || briefingPayload.generated_at || "");
    loadedSections.current.add("dashboard");
  }

  async function refreshActivity() {
    if (current !== "dashboard") return;
    try {
      const [feed, analysis, briefingUpdate] = await Promise.all([
        api<any>("/activity?limit=8"),
        api<LiveAnalysis>("/live-analysis"),
        api<Briefing>("/briefing"),
      ]);
      setActivity(feed.events || []);
      setLiveAnalysis(analysis);
      setBriefing(briefingUpdate);
      const latest = [feed.generated_at, briefingUpdate.generated_at]
        .filter(Boolean)
        .sort()
        .at(-1);
      setLastSync(latest || feed.generated_at || briefingUpdate.generated_at || "");
    } catch {
      /* Preserve the last verified feed while a transient refresh fails. */
    }
  }

  async function loadSectionData(target: string, force = false) {
    const key = alias[target] || target;
    if (!force && loadedSections.current.has(key)) return;

    setSectionLoading(true);
    try {
      if (key === "dashboard") {
        await loadDashboardBundle();
      } else if (key === "intelligence") {
        await Promise.all([
          loadedSections.current.has("threats") && !force ? Promise.resolve() : loadThreats(),
          loadedSections.current.has("attacks") && !force ? Promise.resolve() : loadAttacks(),
        ]);
        loadedSections.current.add("intelligence");
      } else if (key === "generate") {
        if (!loadedSections.current.has("attacks") || force) await loadAttacks();
        loadedSections.current.add("generate");
      } else if (key === "simulate") {
        await Promise.all([
          loadedSections.current.has("dashboard") && !force ? Promise.resolve() : loadDashboardBundle(),
          loadedSections.current.has("graph") && !force ? Promise.resolve() : loadGraph(),
        ]);
        loadedSections.current.add("simulate");
      } else if (key === "live") {
        if (!loadedSections.current.has("dashboard") || force) await loadDashboardBundle();
        loadedSections.current.add("live");
      } else if (key === "defense" || key === "evaluate") {
        if (!loadedSections.current.has("dashboard") || force) await loadDashboardBundle();
        loadedSections.current.add(key);
      } else if (key === "agentic") {
        loadedSections.current.add("agentic");
      }
      setError("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "The MCVEGA API is unavailable.");
    } finally {
      setSectionLoading(false);
      setLoading(false);
    }
  }

  async function refresh() {
    const key = alias[section] || section;
    loadedSections.current.delete(key);
    if (key === "dashboard") loadedSections.current.delete("dashboard");
    if (key === "intelligence") {
      loadedSections.current.delete("intelligence");
      loadedSections.current.delete("threats");
    }
    if (key === "generate") loadedSections.current.delete("attacks");
    if (key === "simulate") loadedSections.current.delete("graph");
    await loadSectionData(section, true);
  }
  useEffect(() => {
    void loadSectionData(section);
  }, [section]);
  useEffect(() => {
    if (current !== "dashboard") return;
    const interval = window.setInterval(refreshActivity, busy ? 2000 : 10000);
    return () => window.clearInterval(interval);
  }, [busy, current]);
  async function run() {
    setBusy(true);
    setError("");
    try {
      const c = await api<Campaign>("/campaign/run", {
        method: "POST",
        body: JSON.stringify({ attack_id: attack, sophistication }),
      });
      setCampaign(c);
      setEvaluation(c.evaluation);
      loadedSections.current.delete("dashboard");
      loadedSections.current.delete("live");
      await loadSectionData("dashboard", true);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Campaign failed");
    } finally {
      setBusy(false);
    }
  }
  async function generate() {
    setBusy(true);
    setError("");
    try {
      setGenerated(
        await api<any>("/attacks/generate", {
          method: "POST",
          body: JSON.stringify({
            attack_id: attack,
            scale,
            sophistication,
            target_population: "mixed",
          }),
        }),
      );
      loadedSections.current.delete("dashboard");
      await loadSectionData(current, true);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Generation failed");
    } finally {
      setBusy(false);
    }
  }
  async function evaluate() {
    setBusy(true);
    setError("");
    try {
      setEvaluation(
        await api<Evaluation>("/evaluation/run", {
          method: "POST",
          body: JSON.stringify({ dataset_size: 1000 }),
        }),
      );
      loadedSections.current.delete("dashboard");
      await loadSectionData(current, true);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Evaluation failed");
    } finally {
      setBusy(false);
    }
  }
  async function agent() {
    setBusy(true);
    setError("");
    try {
      setAgentic(
        await api<any>("/agentic/simulate", {
          method: "POST",
          body: JSON.stringify({ scenario }),
        }),
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Agent simulation failed");
    } finally {
      setBusy(false);
    }
  }
  const content = useMemo(() => {
    if (current === "dashboard")
      return (
        <Dashboard
          dashboard={dashboard}
          campaign={campaign}
          activity={activity}
          briefing={briefing}
          liveAnalysis={liveAnalysis}
          lastSync={lastSync}
          busy={busy}
          run={run}
          generate={generate}
        />
      );
    if (current === "intelligence")
      return <Intelligence threats={threats} attacks={attacks} />;
    if (current === "generate")
      return (
        <AttackLab
          attacks={attacks}
          attack={attack}
          setAttack={setAttack}
          scale={scale}
          setScale={setScale}
          sophistication={sophistication}
          setSophistication={setSophistication}
          generated={generated}
          busy={busy}
          generate={generate}
        />
      );
    if (current === "simulate")
      return (
        <Twin
          twin={dashboard?.digital_twin}
          graph={graph}
          risk={section === "risk"}
        />
      );
    if (current === "live")
      return <CampaignPage campaign={campaign} busy={busy} run={run} />;
    if (current === "defense")
      return (
        <Defense evaluation={evaluation} busy={busy} evaluate={evaluate} />
      );
    if (current === "agentic")
      return (
        <Agentic
          scenario={scenario}
          setScenario={setScenario}
          result={agentic}
          busy={busy}
          simulate={agent}
        />
      );
    return (
      <EvaluationPage
        evaluation={evaluation}
        campaign={campaign}
        busy={busy}
        evaluate={evaluate}
        report={section === "reports"}
      />
    );
  }, [
    current,
    section,
    dashboard,
    campaign,
    activity,
    briefing,
    liveAnalysis,
    lastSync,
    threats,
    attacks,
    graph,
    evaluation,
    generated,
    attack,
    scale,
    sophistication,
    agentic,
    scenario,
    busy,
  ]);
  const label =
    nav.find(([id]) => id === section)?.[1] ||
    nav.find(([id]) => id === current)?.[1] ||
    "Overview";
  const navigate = (target: string) => {
    const path = target === "dashboard" ? "/dashboard" : `/${target}`;
    window.history.pushState(null, "", path);
    onSectionChange?.(target);
    setMobile(false);
  };
  const go = (path: string) => {
    if (path === "run") {
      run();
      return;
    }
    if (path === "theme") {
      setTheme(theme === "dark" ? "light" : "dark");
      return;
    }
    navigate(path === "dashboard" ? "dashboard" : path);
  };
  return (
    <div className={`app ${collapsed ? "collapsed" : ""}`}>
      <aside
        className={`sidebar ${mobile ? "open" : ""}`}
        aria-label="Primary navigation"
      >
        <div className="brand-row">
          <a
            className="brand"
            href="/dashboard"
            onClick={(event) => {
              event.preventDefault();
              navigate("dashboard");
            }}
          >
            <i>
              <b />
              <b />
            </i>
            <span>
              <strong>MCVEGA</strong>
              <small>PAYMENT SECURITY PLATFORM</small>
            </span>
          </a>
          <button
            className="collapse"
            onClick={() => setCollapsed(!collapsed)}
            aria-label="Toggle navigation"
          >
            <Icon name="chevron" size={15} />
          </button>
        </div>
        <p className="side-title">OPERATIONS</p>
        <nav>
          {nav.map(([id, name, icon]) => (
            <a
              title={name}
              className={
                section === id ||
                (current === id &&
                  (id !== "dashboard" ||
                    section === "dashboard" ||
                    section === "health"))
                  ? "active"
                  : ""
              }
              key={id}
              href={id === "dashboard" ? "/dashboard" : `/${id}`}
              onClick={(event) => {
                event.preventDefault();
                navigate(id);
              }}
            >
              <Icon name={icon} />
              <span>{name}</span>
              {id === "live" && campaign && <em />}
            </a>
          ))}
        </nav>
        <footer>
          <Badge tone="purple">RESEARCH ENVIRONMENT</Badge>
          <p>Mastercard Innovation Challenge 2026.</p>
          <small>Synthetic data only. Not an official Mastercard product.</small>
        </footer>
      </aside>
      {mobile && (
        <button
          className="scrim"
          onClick={() => setMobile(false)}
          aria-label="Close navigation"
        />
      )}
      <main>
        <header className="topbar">
          <div className="top-left">
            <button
              className="menu"
              onClick={() => setMobile(true)}
              aria-label="Open navigation"
            >
              <Icon name="menu" />
            </button>
            <div>
              <p>MCVEGA / {label.toUpperCase()}</p>
              <strong>{label}</strong>
            </div>
          </div>
          <div className="top-actions">
            <button className="search" onClick={() => setPalette(true)}>
              <Icon name="search" size={16} />
              <span>Search commands</span>
              <kbd>⌘ K</kbd>
            </button>
            <span className="status">
              <Dot tone={error ? "red" : "green"} />
              {error ? "Attention required" : "System healthy"}
            </span>
            <span className="live">
              <i />
              Operations live
            </span>
            <ThemeControl theme={theme} setTheme={setTheme} />
            <button className="round" aria-label="Notifications">
              <Icon name="bell" />
            </button>
            <button className="avatar" aria-label="Profile">
              MC
            </button>
          </div>
        </header>
        <div className={`content ${sectionLoading ? "content-busy" : ""}`}>
          {error && (
            <div className="error">
              <Dot tone="red" />
              <div>
                <strong>Connection needs attention</strong>
                <span>{error}</span>
              </div>
              <Button tone="quiet" onClick={refresh}>
                <Icon name="refresh" size={14} />
                Retry
              </Button>
            </div>
          )}
          {loading ? <Loading /> : content}
        </div>
      </main>
      {palette && (
        <div className="palette-backdrop" onMouseDown={() => setPalette(false)}>
          <section
            className="palette"
            role="dialog"
            aria-modal="true"
            aria-label="Command palette"
            onMouseDown={(e) => e.stopPropagation()}
          >
            <div>
              <Icon name="search" />
              <input autoFocus placeholder="Search the command center…" />
              <kbd>ESC</kbd>
            </div>
            <p>QUICK ACTIONS</p>
            {[
              ["Go to Dashboard", "dashboard", "grid"],
              ["Run Campaign", "run", "play"],
              ["Generate Attack", "generate", "spark"],
              ["Open Attack Lab", "generate", "target"],
              ["Open Agentic Security", "agentic", "agent"],
              ["Run Evaluation", "evaluate", "chart"],
              ["View Threat Intelligence", "intelligence", "radar"],
              ["Switch Theme", "theme", "moon"],
            ].map(([name, act, icon]) => (
              <button
                key={name}
                onClick={() => {
                  setPalette(false);
                  if (act === "run") run();
                  else if (act === "theme")
                    setTheme(theme === "dark" ? "light" : "dark");
                  else go(act);
                }}
              >
                <Icon name={icon} />
                <span>{name}</span>
                {act === "run" && <Badge tone="red">EXECUTE</Badge>}
              </button>
            ))}
          </section>
        </div>
      )}
    </div>
  );
}
function Loading() {
  return (
    <div className="loading">
      <i />
      <section>
        {Array.from({ length: 5 }).map((_, i) => (
          <b key={i} />
        ))}
      </section>
      <i />
    </div>
  );
}

function LiveAttackTelemetry({
  analysis,
  busy,
}: {
  analysis: LiveAnalysis | null;
  busy: boolean;
}) {
  const stages = [
    "Discovery",
    "Generation",
    "Detection",
    "Mutation",
    "Weakness",
    "Adaptation",
    "Resilience",
    "Evidence",
  ];
  const activeIndex = Math.max(
    0,
    Math.min(stages.length - 1, analysis?.stage_index ?? 0),
  );
  const isLive = busy || analysis?.status === "RUNNING";
  const signalTone = riskTone(analysis?.severity || "INFO");
  const decisions = analysis?.decision_counts || {
    BLOCK: 0,
    REVIEW: 0,
    ALLOW: 0,
  };
  const maxSignal = Math.max(
    1,
    ...(analysis?.signals || []).map((signal) => signal.observations),
  );
  return (
    <Panel
      title="Live attack telemetry"
      eyebrow="REAL-TIME BACKEND ANALYSIS"
      action={
        <Badge tone={isLive ? "red" : analysis?.status === "COMPLETED" ? "green" : "neutral"}>
          {isLive ? "LIVE" : analysis?.status || "READY"}
        </Badge>
      }
      className={`live-telemetry-panel ${isLive ? "is-live" : ""}`}
    >
      <div className="telemetry-headline">
        <div>
          <span className="telemetry-kicker">
            <Dot tone={isLive ? "red" : signalTone} />
            {isLive ? "ATTACK SIGNAL OBSERVED NOW" : "LATEST VERIFIED SIGNAL"}
          </span>
          <strong>
            {analysis?.attack_name || "Awaiting a controlled adversarial campaign"}
          </strong>
          <p>
            {analysis?.last_event?.summary ||
              "Run a campaign to stream each discovery, mutation, detection, and defense event into this view."}
          </p>
        </div>
        <div className="telemetry-id">
          <span>WORKFLOW</span>
          <b>{analysis?.workflow_id || "not started"}</b>
          <small>{analysis?.scenario_id || "No scenario observed"}</small>
        </div>
      </div>
      <div
        className="telemetry-rail"
        role="img"
        aria-label={`Live attack workflow. Current stage: ${analysis?.stage_label || "waiting"}`}
      >
        <svg viewBox="0 0 800 112" preserveAspectRatio="none" aria-hidden="true">
          <line className="telemetry-track" x1="34" x2="766" y1="46" y2="46" />
          <line
            className="telemetry-progress"
            x1="34"
            x2={34 + (activeIndex / (stages.length - 1)) * 732}
            y1="46"
            y2="46"
          />
          {stages.map((stage, index) => {
            const x = 34 + (index / (stages.length - 1)) * 732;
            const complete = index <= activeIndex && analysis?.stage_index !== -1;
            return (
              <g key={stage} className={complete ? "complete" : ""}>
                <circle cx={x} cy="46" r={index === activeIndex ? 10 : 6} />
                <text x={x} y="78" textAnchor="middle">{stage}</text>
              </g>
            );
          })}
          {isLive && <circle className="telemetry-beacon" cx={34 + (activeIndex / (stages.length - 1)) * 732} cy="46" r="15" />}
        </svg>
      </div>
      <div className="telemetry-facts">
        <div><span>DETECTION RATE</span><b>{pct(analysis?.detection_rate)}</b><small>Current observed scenario</small></div>
        <div><span>FIDELITY</span><b>{pct(analysis?.fidelity)}</b><small>Measured synthetic proxy</small></div>
        <div><span>DECISIONS</span><b>{decisions.BLOCK + decisions.REVIEW + decisions.ALLOW}</b><small>{decisions.BLOCK} block · {decisions.REVIEW} review · {decisions.ALLOW} allow</small></div>
      </div>
      <div className="telemetry-evidence">
        <div>
          <span className="telemetry-section-label">SIGNALS DRIVING CURRENT RISK</span>
          {analysis?.signals?.length ? analysis.signals.map((signal) => (
            <div className="signal-row" key={signal.name}>
              <span>{signal.name.replaceAll("_", " ")}</span>
              <i><em style={{ width: `${(signal.observations / maxSignal) * 100}%` }} /></i>
              <b>{signal.observations}</b>
            </div>
          )) : <p className="telemetry-muted">No detector signal evidence yet. The next backend event will populate this panel.</p>}
        </div>
        <div className="telemetry-update">
          <span className="telemetry-section-label">LAST OBSERVED</span>
          <b>{analysis?.stage_label || "Waiting for telemetry"}</b>
          <small>{analysis?.data_label || "Live evidence is derived from the synthetic workflow."}</small>
        </div>
      </div>
    </Panel>
  );
}

function formatSyncTime(value: string) {
  if (!value) return "connecting";
  return new Intl.DateTimeFormat(undefined, {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  }).format(new Date(value));
}

function AnalystBriefing({
  briefing,
  activity,
  lastSync,
}: {
  briefing: Briefing | null;
  activity: any[];
  lastSync: string;
}) {
  const labels = [
    "Executive brief",
    "Attack story",
    "Defense evidence",
    "Workflow audit",
  ];
  const [lens, setLens] = useState(labels[0]);
  const narrative = briefing?.views?.[lens];
  const synced = formatSyncTime(briefing?.generated_at || lastSync);

  return (
    <Panel
      title="Analyst briefing"
      eyebrow="EVIDENCE-DERIVED NARRATIVE"
      action={
        <span className="sync-state">
          <i /> synced {synced}
        </span>
      }
      className="narrative-panel"
    >
      <div
        className="briefing-lenses"
        role="tablist"
        aria-label="Analyst briefing lens"
      >
        {labels.map((label) => (
          <button
            key={label}
            className={lens === label ? "active" : ""}
            role="tab"
            aria-selected={lens === label}
            onClick={() => setLens(label)}
          >
            {label}
          </button>
        ))}
      </div>
      {narrative ? (
        <div className="briefing-response-wrap" aria-live="polite">
          <Suspense fallback={<div className="briefing-skeleton" aria-label="Loading briefing renderer"/>}>
            <NarrativeResponse className="briefing-response">
              {narrative}
            </NarrativeResponse>
          </Suspense>
        </div>
      ) : (
        <Empty
          title="Preparing the briefing"
          copy="The evidence narrative appears when the backend is available."
        />
      )}
      <div className="briefing-activity">
        <span>Latest operations</span>
        {activity.length ? (
          activity.slice(0, 2).map((event) => (
            <small key={event.event_id}>
              <Dot tone={riskTone(event.severity)} />
              {event.summary || event.event_type.replaceAll("_", " ")}
            </small>
          ))
        ) : (
          <small>No operational events recorded yet.</small>
        )}
      </div>
      <p className="data-note">
        {briefing?.data_label ||
          "Synthetic research environment. No live payment decisions are represented."}
      </p>
    </Panel>
  );
}

function Dashboard({
  dashboard,
  campaign,
  activity,
  briefing,
  liveAnalysis,
  lastSync,
  busy,
  run,
  generate,
}: {
  dashboard: Dashboard | null;
  campaign: Campaign | null;
  activity: any[];
  briefing: Briefing | null;
  liveAnalysis: LiveAnalysis | null;
  lastSync: string;
  busy: boolean;
  run: () => void;
  generate: () => void;
}) {
  const stages = [
    "Discover",
    "Generate",
    "Twin",
    "Red Team",
    "Blue Team",
    "Decide",
    "Adapt",
  ];
  const syncLabel = formatSyncTime(lastSync);
  return (
    <>
      <section className="hero hero-compact">
        <div>
          <p className="eyebrow">
            <Dot tone="red" /> DEFENSE CONTROL PLANE
          </p>
          <h1>
            Adversarial intelligence
            <br />
            <em>for payment security.</em>
          </h1>
          <p>
            Discover emerging threats, run controlled adversarial campaigns,
            measure detection performance, and adapt defenses from verified
            evidence—not static rules.
          </p>
        </div>
        <div>
          <Button onClick={run} disabled={busy}>
            <Icon name="play" size={15} />
            {busy ? "CAMPAIGN RUNNING…" : "RUN CONTROLLED CAMPAIGN"}
          </Button>
          <Button tone="secondary" onClick={generate} disabled={busy}>
            Build scenario
          </Button>
          <small>SYNTHETIC ENVIRONMENT · AUDITABLE OPERATIONS</small>
        </div>
      </section>
      <section className="focus-metrics">
        <Metric
          label="Threat posture"
          value={dashboard?.threat_level || "—"}
          detail="Current operating context"
          tone="red"
        />
        <Metric
          label="Defense F1"
          value={pct(dashboard?.detection_f1)}
          detail="Measured synthetic holdout"
          tone="blue"
        />
        <Metric
          label="Resilience gain"
          value={pct(dashboard?.adaptation_gain)}
          detail="Post-mutation recovery"
          tone="green"
        />
      </section>
      <section className="focus-dashboard">
        <Panel
          title="Campaign control"
          eyebrow="CLOSED-LOOP EXECUTION"
          action={
            <Badge tone={campaign ? "green" : "neutral"}>
              {campaign?.status || "READY"}
            </Badge>
          }
          className="control-panel"
        >
          <div className={`loop loop-minimal ${campaign ? "active" : ""}`}>
            {stages.map((stage, index) => (
              <div key={stage}>
                <b>
                  {campaign && index < 6
                    ? "✓"
                    : String(index + 1).padStart(2, "0")}
                </b>
                <span>{stage}</span>
                {index < 6 && <i />}
              </div>
            ))}
          </div>
          <div className="campaign-brief">
            <div>
              <p className="eyebrow">ACTIVE STORY</p>
              <strong>{campaign?.title || "No campaign in progress"}</strong>
              <span>
                {campaign
                  ? `${campaign.timeline.length} audited steps · mutation and adaptation evidence retained`
                  : "Choose a controlled adversarial scenario to activate the decision loop."}
              </span>
            </div>
            <Button tone="quiet" onClick={run} disabled={busy}>
              {campaign ? "Run again" : "Start campaign"}
            </Button>
          </div>
        </Panel>
        <LiveAttackTelemetry analysis={liveAnalysis} busy={busy} />
        <AnalystBriefing
          briefing={briefing}
          activity={activity}
          lastSync={lastSync}
        />
        <Panel
          title="Operational activity"
          eyebrow="BACKEND EVENT FEED"
          action={
            <span className="sync-state">
              <i /> synced {syncLabel}
            </span>
          }
          className="activity-panel"
        >
          {activity.length ? (
            <div className="activity-feed">
              {activity.map((event) => (
                <div key={event.event_id}>
                  <Dot tone={riskTone(event.severity)} />
                  <span>
                    <strong>{event.summary}</strong>
                    <small>
                      {event.event_type.replaceAll("_", " ")} ·{" "}
                      {new Intl.DateTimeFormat(undefined, {
                        hour: "2-digit",
                        minute: "2-digit",
                        second: "2-digit",
                      }).format(new Date(event.created_at))}
                    </small>
                  </span>
                  <Badge tone={riskTone(event.severity)}>
                    {event.severity}
                  </Badge>
                </div>
              ))}
            </div>
          ) : (
            <Empty
              title="Awaiting operational evidence"
              copy="Run a controlled operation to populate this backend-recorded activity feed."
            />
          )}
        </Panel>
        <Panel
          title="Resilience through mutation"
          eyebrow="MEASURED, NOT ASSERTED"
          className="resilience-panel"
        >
          <EvolutionChart campaign={campaign} />
          <p className="data-note">
            Detection is evaluated before mutation, after mutation, and after
            defense adaptation. No production payment data is involved.
          </p>
        </Panel>
      </section>
    </>
  );
}
function Intelligence({
  threats,
  attacks,
}: {
  threats: any[];
  attacks: any[];
}) {
  return (
    <>
      <Intro
        eyebrow="IDENTIFY / THREAT DISCOVERY"
        title="Threat intelligence"
        copy="Ranked payment-risk hypotheses linked to concrete controlled simulations."
        aside={
          <Badge tone="purple">{attacks.length} TAXONOMY DEFINITIONS</Badge>
        }
      />
      <div className="intel">
        <Panel
          title="Emerging threat hypotheses"
          eyebrow="RANKED FOR SIMULATION"
        >
          {threats.length ? (
            <div className="threats">
              {threats.map((t) => (
                <article key={t.attack_id}>
                  <div>
                    <Badge tone={riskTone(t.severity)}>{t.severity}</Badge>
                    <small>RANK {t.rank}</small>
                  </div>
                  <h3>{t.name}</h3>
                  <p>{t.objective}</p>
                  <footer>
                    <span>
                      Novelty <b>{Number(t.novelty).toFixed(2)}</b>
                    </span>
                    <span>
                      Impact <b>{Number(t.impact).toFixed(2)}</b>
                    </span>
                  </footer>
                </article>
              ))}
            </div>
          ) : (
            <Empty
              title="No hypotheses loaded"
              copy="Refresh API connection to inspect the threat taxonomy."
            />
          )}
        </Panel>
        <Panel title="Attack taxonomy" eyebrow="PAYMENT ATTACK SURFACE">
          <div className="taxonomy">
            {attacks.map((a) => (
              <details key={a.attack_id}>
                <summary>
                  <span>
                    <Badge tone={riskTone(a.severity)}>{a.severity}</Badge>
                    <strong>{a.name}</strong>
                  </span>
                  <Icon name="chevron" size={14} />
                </summary>
                <p>{a.description}</p>
                <div>
                  {(a.applicable_payment_channels || []).map((v: string) => (
                    <i key={v}>{v}</i>
                  ))}
                </div>
              </details>
            ))}
          </div>
        </Panel>
      </div>
    </>
  );
}
function AttackLab({
  attacks,
  attack,
  setAttack,
  scale,
  setScale,
  sophistication,
  setSophistication,
  generated,
  busy,
  generate,
}: any) {
  const active = attacks.find((a: any) => a.attack_id === attack);
  return (
    <>
      <Intro
        eyebrow="GENERATE / CONTROLLED ADVERSARIAL SIMULATION"
        title="Attack lab"
        copy="Create validated, synthetic attack scenarios constrained by the backend taxonomy and evaluation guardrails."
        aside={<Badge tone="red">RESEARCH ENVIRONMENT</Badge>}
      />
      <div className="lab">
        <Panel
          title="Attack taxonomy"
          eyebrow="SELECT A FAMILY"
          className="lab-list"
        >
          {attacks.map((a: any) => (
            <button
              key={a.attack_id}
              className={attack === a.attack_id ? "active" : ""}
              onClick={() => setAttack(a.attack_id)}
            >
              <span>
                <Badge tone={riskTone(a.severity)}>{a.severity}</Badge>
                <b>{a.name}</b>
              </span>
              <Icon name="chevron" size={14} />
            </button>
          ))}
        </Panel>
        <Panel title="Scenario builder" eyebrow="ADVERSARIAL PLANNER">
          <div className="form">
            <label>
              Attack objective
              <select
                value={attack}
                onChange={(e) => setAttack(e.target.value)}
              >
                {attacks.map((a: any) => (
                  <option key={a.attack_id} value={a.attack_id}>
                    {a.name}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Scale
              <input
                type="number"
                min="1"
                max="1000"
                value={scale}
                onChange={(e) => setScale(Number(e.target.value))}
              />
              <small>Bounded synthetic transactions</small>
            </label>
            <label>
              Target
              <select>
                <option>Mixed payment population</option>
                <option>Agent-initiated payments</option>
                <option>Merchant surface</option>
              </select>
            </label>
            <label>
              Payment channel
              <select>
                <option>Card-not-present</option>
                <option>Agentic checkout</option>
                <option>Account transfer</option>
              </select>
            </label>
            <label className="range">
              Sophistication <b>LEVEL {sophistication}/5</b>
              <input
                type="range"
                min="1"
                max="5"
                value={sophistication}
                onChange={(e) => setSophistication(Number(e.target.value))}
              />
            </label>
            <label>
              Mutation strategy
              <select>
                <option>Adaptive mutation</option>
                <option>Behavioral mimicry</option>
                <option>Identity variation</option>
              </select>
            </label>
          </div>
          <div className="stages">
            {[
              "Planning",
              "Generating",
              "Validating",
              "Simulating",
              "Evaluating",
            ].map((x, i) => (
              <span className={busy ? "busy" : i === 0 ? "ready" : ""} key={x}>
                <i>{busy ? "…" : i + 1}</i>
                {x}
              </span>
            ))}
          </div>
          <Button className="wide" onClick={generate} disabled={busy}>
            <Icon name="spark" size={16} />
            {busy ? "GENERATING SCENARIO…" : "GENERATE ADVERSARIAL SCENARIO"}
          </Button>
        </Panel>
        <Panel
          title="Attack intelligence"
          eyebrow="BACKEND-CONSTRAINED"
          className="intel-card"
        >
          {active ? (
            <>
              <Badge tone={riskTone(active.severity)}>{active.severity}</Badge>
              <h3>{active.name}</h3>
              <p>{active.threat_objective}</p>
              <dl>
                <div>
                  <dt>Novelty</dt>
                  <dd>{Number(active.novelty).toFixed(2)}</dd>
                </div>
                <div>
                  <dt>Impact</dt>
                  <dd>{Number(active.impact).toFixed(2)}</dd>
                </div>
                <div>
                  <dt>Feasibility</dt>
                  <dd>{Number(active.feasibility).toFixed(2)}</dd>
                </div>
              </dl>
            </>
          ) : (
            <Empty
              title="Select an attack"
              copy="A scenario family is required before generation."
            />
          )}
        </Panel>
      </div>
      {generated && (
        <section className="generated">
          <div>
            <p className="eyebrow">VALIDATED SCENARIO</p>
            <h2>{generated.attack_name || generated.attack_id}</h2>
            <p>{generated.objective}</p>
          </div>
          <div>
            <Metric
              label="Fidelity"
              value={pct(generated.fidelity?.overall_fidelity)}
              detail="Calculated proxy"
              tone="orange"
            />
            <Metric
              label="Transactions"
              value={pretty(generated.transactions?.length)}
              detail="Synthetic only"
              tone="purple"
            />
            <Metric
              label="Status"
              value={generated.status || "GENERATED"}
              detail="Schema validated"
              tone="green"
            />
          </div>
        </section>
      )}
    </>
  );
}
function Twin({
  twin,
  graph,
  risk,
}: {
  twin?: Record<string, number | string>;
  graph: any;
  risk: boolean;
}) {
  return (
    <>
      <Intro
        eyebrow={
          risk
            ? "RISK GRAPH / RELATIONSHIP INTELLIGENCE"
            : "SIMULATE / PAYMENT DIGITAL TWIN"
        }
        title={risk ? "Network risk graph" : "Payment digital twin"}
        copy={
          risk
            ? "Inspect connected synthetic entities, suspicious clusters, and relationship strength."
            : "A bounded ecosystem of customers, accounts, devices, merchants, agents, intents, and transactions."
        }
        aside={<Badge tone="blue">SYNTHETIC TWIN</Badge>}
      />
      {!risk && (
        <div className="twin-metrics">
          {Object.entries(twin || {})
            .filter(([k]) => k !== "data_label")
            .map(([k, v]) => (
              <Metric
                key={k}
                label={k.replaceAll("_", " ")}
                value={pretty(v)}
                detail="Synthetic entity"
                tone="blue"
              />
            ))}
        </div>
      )}
      <div className="twin">
        <Panel
          title={
            risk
              ? "Relationship risk intelligence"
              : "Interactive payment ecosystem"
          }
          eyebrow={
            risk
              ? "FOCUS · FILTER · INSPECT"
              : "NORMAL MODE / OBSERVED RELATIONSHIPS"
          }
        >
          <Graph graph={graph} risk={risk} />
        </Panel>
        <Panel
          title={risk ? "Cluster intelligence" : "Scenario mode"}
          eyebrow={risk ? "EXPLAINABLE CONTEXT" : "PROPAGATION CONTROLS"}
        >
          {risk ? (
            <>
              <div className="ring">
                <b>{graph?.suspicious_cluster?.length || 0}</b>
                <span>Elevated entities</span>
              </div>
              <p>
                Clusters are derived from the backend graph response. Select
                nodes to inspect their contextual risk.
              </p>
              <Button tone="secondary">Explain this cluster</Button>
            </>
          ) : (
            <>
              <div className="mode">
                <button className="active">Normal mode</button>
                <button>Attack mode</button>
              </div>
              <ol>
                <li>
                  <Dot tone="green" />
                  Healthy payment network
                </li>
                <li>
                  <Dot tone="red" />
                  Controlled attack enters the twin
                </li>
                <li>
                  <Dot tone="blue" />
                  Blue Team detects and contains
                </li>
                <li>
                  <Dot tone="purple" />
                  Evidence returns to adaptation
                </li>
              </ol>
              <p className="data-note">
                Scenario mode is visual context; execution remains an explicit
                backend action.
              </p>
            </>
          )}
        </Panel>
      </div>
    </>
  );
}
function CampaignPage({
  campaign,
  busy,
  run,
}: {
  campaign: Campaign | null;
  busy: boolean;
  run: () => void;
}) {
  const orchestration = (campaign as any)?.orchestration;
  return (
    <>
      <Intro
        eyebrow="RED TEAM / CONTROLLED ADVERSARIAL SIMULATION"
        title="Adversarial campaign"
        copy="Launch auditable simulations and follow evidence from planning through mutation and defense adaptation."
        aside={
          <Button onClick={run} disabled={busy}>
            <Icon name="play" size={15} />
            {busy ? "RUNNING…" : "LAUNCH ATTACK"}
          </Button>
        }
      />
      {campaign ? (
        <div className="campaign">
          <Panel
            title={campaign.title}
            eyebrow={`CAMPAIGN ${campaign.campaign_id} · ${orchestration?.engine || "DETERMINISTIC WORKFLOW"}`}
            className="trace"
          >
            <div>
              {campaign.timeline.map((e) => (
                <article key={e.step}>
                  <b>{String(e.step).padStart(2, "0")}</b>
                  <i>
                    <Dot
                      tone={
                        e.step >= 8 ? "red" : e.step >= 5 ? "blue" : "orange"
                      }
                    />
                  </i>
                  <section>
                    <header>
                      <h3>{e.label}</h3>
                      <Badge tone={e.step >= 8 ? "red" : "blue"}>
                        {e.status}
                      </Badge>
                    </header>
                    <details>
                      <summary>View recorded evidence</summary>
                      <pre>{JSON.stringify(e.evidence, null, 2)}</pre>
                    </details>
                  </section>
                </article>
              ))}
            </div>
          </Panel>
          <aside>
            <Panel
              title="Attack evolution"
              eyebrow="V1 → MUTATION → ADAPTATION"
            >
              <EvolutionChart campaign={campaign} />
            </Panel>
            <Panel title="Campaign controls" eyebrow="EXECUTION STATE">
              <p className="controls">
                <span>
                  <Dot tone="green" />
                  Campaign completed from backend
                </span>
                <span>
                  <Dot tone="red" />
                  Attack mutation tracked
                </span>
                <span>
                  <Dot tone="blue" />
                  Defense evaluation persisted
                </span>
                {orchestration && (
                  <span>
                    <Dot tone="purple" />
                    Workflow {orchestration.workflow_id}
                  </span>
                )}
              </p>
              <div>
                <Button tone="secondary" onClick={run} disabled={busy}>
                  <Icon name="refresh" size={14} />
                  Restart
                </Button>
                <Button tone="quiet" disabled>
                  Pause
                </Button>
                <Button tone="quiet" disabled>
                  Stop
                </Button>
              </div>
            </Panel>
          </aside>
        </div>
      ) : (
        <Empty
          title="No campaign is currently recorded"
          copy="Start a controlled campaign to populate the Red Team / Blue Team evidence trail."
          action={
            <Button onClick={run} disabled={busy}>
              Run adversarial campaign
            </Button>
          }
        />
      )}
    </>
  );
}
function Defense({
  evaluation,
  busy,
  evaluate,
}: {
  evaluation: Evaluation | null;
  busy: boolean;
  evaluate: () => void;
}) {
  const m = evaluation?.mcvega_adaptive,
    features = evaluation?.model.feature_importance || [];
  return (
    <>
      <Intro
        eyebrow="BLUE TEAM / RISK INTELLIGENCE"
        title="Adaptive defense console"
        copy="Make transaction, identity, behavioral, graph, agent, and intent signals understandable to human analysts."
        aside={
          <Button tone="secondary" onClick={evaluate} disabled={busy}>
            {busy ? "EVALUATING…" : "RUN EVALUATION"}
          </Button>
        }
      />
      <section className="metrics">
        <Metric
          label="Precision"
          value={pct(m?.precision)}
          detail="Measured holdout"
          tone="blue"
        />
        <Metric
          label="Recall"
          value={pct(m?.recall)}
          detail="Measured holdout"
          tone="blue"
        />
        <Metric
          label="F1"
          value={pct(m?.f1)}
          detail="Adaptive detector"
          tone="green"
        />
        <Metric
          label="ROC-AUC"
          value={pct(m?.roc_auc)}
          detail="Measured holdout"
          tone="purple"
        />
        <Metric
          label="False positive rate"
          value={pct(m?.false_positive_rate)}
          detail="Measured holdout"
          tone="orange"
        />
      </section>
      <div className="defense">
        <Panel title="MCVEGA risk intelligence" eyebrow="DECISION EXPLANATION">
          <div className="risk-score">
            <b>{pct(m?.false_positive_rate)}</b>
            <span>Measured false-positive rate</span>
            <p>
              Final decisions are produced by the backend inference endpoint.
            </p>
          </div>
          <h3>Signals considered</h3>
          {features.length ? (
            <div className="features">
              {features.slice(0, 6).map((f) => (
                <div key={f.feature}>
                  <span>{f.feature.replaceAll("_", " ")}</span>
                  <b>{pct(f.importance)}</b>
                  <i>
                    <em
                      style={{ width: `${Math.min(100, f.importance * 400)}%` }}
                    />
                  </i>
                </div>
              ))}
            </div>
          ) : (
            <Empty
              title="No feature evidence available"
              copy="Run actual evaluation to populate model-derived importance."
            />
          )}
        </Panel>
        <Panel title="Decision bands" eyebrow="HUMAN-READABLE CONTROLS">
          <div className="bands">
            <div>
              <Dot tone="green" />
              <span>Allowed</span>
              <small>Trusted signals within scope</small>
            </div>
            <div>
              <Dot tone="orange" />
              <span>Step-up</span>
              <small>Authentication or review required</small>
            </div>
            <div>
              <Dot tone="red" />
              <span>Blocked</span>
              <small>Material risk or permission violation</small>
            </div>
          </div>
          <p className="model">
            <span>
              MODEL <b>{evaluation?.model.name || "Not evaluated"}</b>
            </span>
            <span>
              FEATURES <b>{evaluation?.model.feature_count || "—"}</b>
            </span>
            <span>
              HOLDOUT <b>{evaluation?.test_size || "—"} rows</b>
            </span>
          </p>
        </Panel>
      </div>
    </>
  );
}
function Agentic({
  scenario,
  setScenario,
  result,
  busy,
  simulate,
}: {
  scenario: string;
  setScenario: (v: string) => void;
  result: any;
  busy: boolean;
  simulate: () => void;
}) {
  const scenarios = [
    "legitimate",
    "unauthorized",
    "compromised",
    "intent_drift",
    "permission_escalation",
    "merchant_manipulation",
    "impersonation",
    "anomalous_behavior",
  ];
  return (
    <>
      <Intro
        eyebrow="AGENTIC PAYMENT SECURITY LAB"
        title="Verify identity. Validate intent. Control autonomous action."
        copy="Assess a machine-driven payment across identity, authorization, permission scope, user intent, observed action, and contextual risk."
        aside={<Badge tone="purple">INTENT-AWARE</Badge>}
      />
      <div className="agentic">
        <Panel title="Controlled scenario" eyebrow="AGENTIC ATTACK SURFACE">
          <div className="scenarios">
            {scenarios.map((s) => (
              <button
                className={s === scenario ? "active" : ""}
                key={s}
                onClick={() => setScenario(s)}
              >
                {s.replaceAll("_", " ")}
              </button>
            ))}
          </div>
          <Button className="wide" onClick={simulate} disabled={busy}>
            <Icon name="play" size={15} />
            {busy ? "SIMULATING AGENT ACTION…" : "SIMULATE AGENT ACTION"}
          </Button>
        </Panel>
        <Panel
          title="Transaction lifecycle"
          eyebrow="USER → INTENT → AGENT → AUTHORIZATION → PAYMENT → DECISION"
        >
          <div className="life">
            {[
              "User",
              "Intent",
              "AI Agent",
              "Authorization",
              "Merchant",
              "Payment",
              "Decision",
            ].map((x, i) => (
              <span key={x}>
                <b>{i + 1}</b>
                {x}
                {i < 6 && <i />}
              </span>
            ))}
          </div>
          <p>
            {result
              ? "The lifecycle reflects the actual simulation result below."
              : "Run a scenario to evaluate the recorded payment lifecycle."}
          </p>
        </Panel>
      </div>
      <Panel
        title="Intent and decision evidence"
        eyebrow="AGENT TRUST PANEL"
        className="agent-result"
      >
        {result ? (
          <>
            <div className="intent">
              <article>
                <p>USER INTENT</p>
                <b>{result.user_intent?.category}</b>
                <span>Maximum INR {result.user_intent?.max_amount}</span>
              </article>
              <i>
                ↔<small>Intent match {pct(result.intent_match)}</small>
              </i>
              <article className={result.intent_match < 0.5 ? "mismatch" : ""}>
                <p>AGENT ACTION</p>
                <b>{result.observed_action?.merchant}</b>
                <span>INR {result.observed_action?.amount}</span>
              </article>
              <strong className={String(result.decision).toLowerCase()}>
                <small>DECISION</small>
                {result.decision}
              </strong>
            </div>
            <div className="trust">
              <Trust
                label="Agent identity"
                value={result.agent?.id}
                status={
                  result.agent?.authenticated ? "Authenticated" : "Failed"
                }
                tone={result.agent?.authenticated ? "green" : "red"}
              />
              <Trust
                label="Authorization"
                value={result.agent?.permission_scope}
                status={result.agent?.authorized ? "Authorized" : "Denied"}
                tone={result.agent?.authorized ? "green" : "red"}
              />
              <Trust
                label="Intent match"
                value={pct(result.intent_match)}
                status={
                  result.intent_match < 0.5 ? "Drift detected" : "Matched"
                }
                tone={result.intent_match < 0.5 ? "red" : "green"}
              />
              <Trust
                label="Behavior risk"
                value={pct(result.behavior_risk)}
                status="Context signal"
                tone="orange"
              />
            </div>
            {result.explanation?.length && (
              <div className="why">
                <p>WHY THIS DECISION?</p>
                {result.explanation.map((x: string) => (
                  <span key={x}>
                    <Dot tone="purple" />
                    {x}
                  </span>
                ))}
              </div>
            )}
          </>
        ) : (
          <Empty
            title="No agent action evaluated"
            copy="Choose a scenario and run it against the agentic-security backend endpoint."
          />
        )}
      </Panel>
    </>
  );
}
function Trust({
  label,
  value,
  status,
  tone,
}: {
  label: string;
  value: string;
  status: string;
  tone: Tone;
}) {
  return (
    <div>
      <span>{label}</span>
      <b>{value}</b>
      <Badge tone={tone}>{status}</Badge>
    </div>
  );
}
function EvaluationPage({
  evaluation,
  campaign,
  busy,
  evaluate,
  report,
}: {
  evaluation: Evaluation | null;
  campaign: Campaign | null;
  busy: boolean;
  evaluate: () => void;
  report: boolean;
}) {
  const rows = [
    ["Rule baseline", evaluation?.baseline_rule],
    ["Standard ML", evaluation?.standard_ml],
    ["MCVEGA adaptive", evaluation?.mcvega_adaptive],
  ] as const;
  const f = campaign?.initial_scenario?.fidelity;
  return (
    <>
      <Intro
        eyebrow={
          report
            ? "REPORTING / EXECUTIVE READOUT"
            : "EVALUATION / MEASURED PERFORMANCE"
        }
        title={report ? "Campaign report" : "Evaluation center"}
        copy={
          report
            ? "A campaign summary built entirely from backend campaign and evaluation results."
            : "Compare baseline, standard ML, and closed-loop adaptive performance on reproducible synthetic holdout data."
        }
        aside={
          <Button tone="secondary" onClick={evaluate} disabled={busy}>
            {busy ? "RUNNING…" : "RUN EVALUATION"}
          </Button>
        }
      />
      <Panel
        title={report ? "Campaign summary" : "Detector comparison"}
        eyebrow={
          evaluation
            ? `SYNTHETIC HOLDOUT · ${evaluation.dataset_size.toLocaleString()} RECORDS`
            : "AWAITING ACTUAL EVALUATION"
        }
      >
        <div className="table">
          <table>
            <thead>
              <tr>
                <th>Detector</th>
                <th>Precision</th>
                <th>Recall</th>
                <th>F1</th>
                <th>ROC-AUC</th>
                <th>PR-AUC</th>
                <th>False positives</th>
              </tr>
            </thead>
            <tbody>
              {rows.map(([n, m]) => (
                <tr key={n}>
                  <td>
                    <b>{n}</b>
                    {n === "MCVEGA adaptive" && (
                      <Badge tone="green">CLOSED LOOP</Badge>
                    )}
                  </td>
                  <td>{pct(m?.precision)}</td>
                  <td>{pct(m?.recall)}</td>
                  <td className={n === "MCVEGA adaptive" ? "positive" : ""}>
                    {pct(m?.f1)}
                  </td>
                  <td>{pct(m?.roc_auc)}</td>
                  <td>{pct(m?.pr_auc)}</td>
                  <td>{pct(m?.false_positive_rate)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Panel>
      <div className="evaluation">
        <Panel
          title="Synthetic attack fidelity"
          eyebrow="PROXY FIDELITY MEASUREMENT"
        >
          <div className="fidelity">
            {[
              ["Transaction", f?.transaction_fidelity],
              ["Behavior", f?.behavior_fidelity],
              ["Graph", f?.graph_fidelity],
              ["Temporal", f?.temporal_fidelity],
              ["Constraint", f?.constraint_compliance],
            ].map(([n, v]) => (
              <div key={String(n)}>
                <span>{n}</span>
                <i>
                  <em
                    style={{ width: v == null ? "0%" : `${Number(v) * 100}%` }}
                  />
                </i>
                <b>{pct(v as number)}</b>
              </div>
            ))}
          </div>
          <p className="data-note">
            Synthetic/proxy fidelity only. No reference payment-network data is
            claimed.
          </p>
        </Panel>
        <Panel
          title="Adaptation visualization"
          eyebrow="ATTACK → DETECTION → WEAKNESS → ADAPTATION → RESILIENCE"
        >
          {campaign?.evolution?.length ? (
            <div className="adapt">
              {campaign.evolution.map((x, i) => (
                <span key={x.version}>
                  <b>{x.version}</b>
                  <strong>{pct(x.detection_rate)}</strong>
                  <small>{x.label}</small>
                  {i < campaign.evolution.length - 1 && <i>→</i>}
                </span>
              ))}
            </div>
          ) : (
            <Empty
              title="No campaign evolution available"
              copy="Run a campaign to inspect measured attack generations and adaptation."
            />
          )}
        </Panel>
      </div>
    </>
  );
}
