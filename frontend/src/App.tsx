import { useEffect, useRef, useState } from "react";
import {
  ArrowDown,
  ArrowRight,
  Check,
  ChevronRight,
  Feather,
  Layers3,
  Settings2,
  Sparkles,
  WandSparkles,
} from "lucide-react";
import { api, ApiError } from "./api/client";
import type {
  CharacterProfile,
  GenerateRequest,
  ModelConfig,
  RunResponse,
} from "./types/api";
import { Card, Notice, Spinner } from "./components/ui";
import { CharacterProfileForm } from "./components/CharacterProfileForm";
import { CaptionCard } from "./components/CaptionCard";
import { ApiSettings } from "./pages/ApiSettings";

export default function App() {
  const [page, setPage] = useState(
    new URLSearchParams(location.search).get("page") === "settings"
      ? "settings"
      : "studio",
  );
  const [profile, setProfile] = useState<CharacterProfile | null>(null);
  const [configs, setConfigs] = useState<ModelConfig[]>([]);
  const [topic, setTopic] = useState(
    "Write three Christmas greetings in my character's voice",
  );
  const [platform, setPlatform] =
    useState<GenerateRequest["platform"]>("xiaohongshu");
  const [language, setLanguage] = useState<GenerateRequest["language"]>("en");
  const [run, setRun] = useState<RunResponse | null>(null);
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [sent, setSent] = useState("");
  const controller = useRef<AbortController | null>(null);
  const active = configs.find((c) => c.is_active);
  const request: GenerateRequest | null = profile
    ? { character: profile, topic, platform, language }
    : null;
  const stale = !!run && !!sent && sent !== JSON.stringify(request);
  async function refreshConfigs() {
    const values = await api.configs();
    setConfigs(values);
    return values;
  }
  function navigate(next: string) {
    setPage(next);
    const url = new URL(location.href);
    if (next === "settings") url.searchParams.set("page", "settings");
    else url.searchParams.delete("page");
    history.pushState(null, "", url);
  }
  async function load() {
    setError("");
    setLoading(true);
    try {
      const [character] = await Promise.all([api.demo(), refreshConfigs()]);
      setProfile(character);
      const runId = new URLSearchParams(location.search).get("run_id");
      if (runId) {
        const saved = await api.run(runId);
        setRun(saved);
        setProfile(saved.request_snapshot.character);
        setTopic(saved.request_snapshot.topic);
        setPlatform(saved.request_snapshot.platform);
        setLanguage(saved.request_snapshot.language);
        setSent(JSON.stringify(saved.request_snapshot));
      }
    } catch (e) {
      setError(
        e instanceof Error ? e.message : "Unable to load the workspace.",
      );
    } finally {
      setLoading(false);
    }
  }
  useEffect(() => {
    void load();
    const pop = () => {
      setPage(
        new URLSearchParams(location.search).get("page") === "settings"
          ? "settings"
          : "studio",
      );
    };
    window.addEventListener("popstate", pop);
    return () => {
      controller.current?.abort();
      window.removeEventListener("popstate", pop);
    };
  }, []); // single initial fetch; forms own subsequent updates
  async function generate() {
    if (!request || busy) return;
    controller.current?.abort();
    controller.current = new AbortController();
    setBusy(true);
    setError("");
    setRun(null);
    setSent(JSON.stringify(request));
    try {
      const result = await api.generate(request, controller.current.signal);
      setRun(result);
      const url = new URL(location.href);
      url.searchParams.set("run_id", result.run_id);
      history.replaceState(null, "", url);
    } catch (e) {
      if (e instanceof DOMException && e.name === "AbortError") return;
      setError(e instanceof Error ? e.message : "Generation failed");
      if (e instanceof ApiError && e.runId) {
        const url = new URL(location.href);
        url.searchParams.set("run_id", e.runId);
        history.replaceState(null, "", url);
      }
    } finally {
      setBusy(false);
    }
  }
  const passed =
    run?.results.filter((r) => r.review.status === "pass").length || 0;
  return (
    <div className="app-shell">
      <nav className="navbar" aria-label="Main navigation">
        <a
          className="brand"
          aria-label="EXP 11 IP Incubation Platform"
          href="/"
          onClick={(e) => {
            e.preventDefault();
            navigate("studio");
          }}
        >
          <span className="brand-icon">
            <Feather size={20} />
          </span>
          <strong>
            EXP 11<span>IP Incubation Platform</span>
          </strong>
        </a>
        <div className="nav-items">
          <button
            className={page === "studio" ? "active" : ""}
            onClick={() => navigate("studio")}
          >
            <Layers3 size={16} />
            Workspace
          </button>
          <button
            className={page === "settings" ? "active" : ""}
            onClick={() => navigate("settings")}
          >
            <Settings2 size={16} />
            API Settings
          </button>
        </div>
        <div className="connection">
          <span className={active ? "active-dot" : "quiet-dot"} />
          {active ? "Model connected" : "No active model"}
        </div>
      </nav>
      <main>
        {error && (
          <Notice>
            {error}{" "}
            {loading ? null : (
              <button className="text-button" onClick={() => void load()}>
                Reload
              </button>
            )}
          </Notice>
        )}
        {loading ? (
          <div className="loading-page">
            <Spinner />
            Connecting to your workspace…
          </div>
        ) : page === "settings" ? (
          <ApiSettings configs={configs} refresh={refreshConfigs} />
        ) : (
          <>
            <div className="page-heading">
              <div>
                <div className="eyebrow">CHARACTER, WITH CHARACTER.</div>
                <h1>
                  Every word, true to character<span>.</span>
                </h1>
                <p>
                  Create from your character profile. Keep their unique voice
                  intact.
                </p>
              </div>
              <div className="page-number">
                01 <span>/ CREATIVE STUDIO</span>
              </div>
            </div>
            <div className="studio-grid">
              <aside className="input-column">
                {profile && (
                  <CharacterProfileForm
                    profile={profile}
                    onChange={setProfile}
                    disabled={busy}
                  />
                )}
                <Card className="creation-card">
                  <div className="section-heading">
                    <span className="eyebrow">THE BRIEF</span>
                    <WandSparkles size={17} />
                  </div>
                  <h2>What's the story today?</h2>
                  <form
                    onSubmit={(e) => {
                      e.preventDefault();
                      void generate();
                    }}
                  >
                    <fieldset disabled={busy}>
                      <label className="sr-only" htmlFor="topic">
                        Creative brief
                      </label>
                      <textarea
                        id="topic"
                        className="topic-input"
                        required
                        maxLength={500}
                        rows={4}
                        value={topic}
                        onChange={(e) => setTopic(e.target.value)}
                        placeholder="A Christmas greeting, delivered from the forest…"
                      />
                      <div className="input-counter">{topic.length} / 500</div>
                      <div className="field-grid">
                        <label>
                          Platform
                          <select
                            value={platform}
                            onChange={(e) =>
                              setPlatform(
                                e.target.value as GenerateRequest["platform"],
                              )
                            }
                          >
                            <option value="xiaohongshu">Xiaohongshu</option>
                            <option value="instagram">Instagram</option>
                          </select>
                        </label>
                        <label>
                          Caption language
                          <select
                            value={language}
                            onChange={(e) =>
                              setLanguage(
                                e.target.value as GenerateRequest["language"],
                              )
                            }
                          >
                            <option value="zh-CN">Simplified Chinese</option>
                            <option value="en">English</option>
                          </select>
                        </label>
                      </div>
                    </fieldset>
                    <button
                      className="button primary full generate-button"
                      disabled={busy || !active || !profile || !topic.trim()}
                    >
                      {busy ? <Spinner /> : <Sparkles size={17} />}{" "}
                      {busy ? "Writing and reviewing…" : "Generate 3 captions"}
                      <ArrowRight size={16} />
                    </button>
                    {!active ? (
                      <button
                        className="setup-link"
                        type="button"
                        onClick={() => navigate("settings")}
                      >
                        Connect a model API first <ChevronRight size={14} />
                      </button>
                    ) : (
                      <p className="model-caption">
                        <span className="gold-dot" />
                        {active.name} · {active.model_name}
                      </p>
                    )}
                  </form>
                </Card>
                <div className="side-note">
                  <ShieldSymbol />
                  <p>
                    Every caption is checked against the profile.
                    <br />
                    Room for creativity. A consistent character.
                  </p>
                </div>
              </aside>
              <section
                className="results-column"
                aria-label="Results"
                aria-busy={busy}
              >
                <div className="results-heading">
                  <div>
                    <span className="eyebrow">YOUR CAPTIONS</span>
                    <h2>
                      Results{" "}
                      <span className="count">
                        {run?.results.length || "—"}
                      </span>
                    </h2>
                  </div>
                  {run?.results.length ? (
                    <span className="results-meta">
                      <Check size={14} />
                      {passed}/3 passed review
                    </span>
                  ) : (
                    <span className="results-meta">
                      Write → Review → Refine
                    </span>
                  )}
                </div>
                {stale && (
                  <Notice tone="info">
                    Your brief has changed. These results are from the previous
                    run.
                  </Notice>
                )}
                {!busy && run?.status === "running" && (
                  <Notice tone="info">
                    This run has not finished. It may still be running or have
                    been interrupted. Reload to check its status; unchecked
                    captions will never be marked as passed.
                  </Notice>
                )}
                {!busy && run?.status === "failed" && (
                  <Notice>
                    This run failed. Check the run details and your API
                    settings, then try again.
                  </Notice>
                )}
                {busy ? (
                  <Card className="empty-state working">
                    <div className="empty-symbol">
                      <Spinner />
                    </div>
                    <span className="eyebrow">FINDING THE RIGHT WORDS</span>
                    <h2>Finding their voice</h2>
                    <p>
                      Writing three captions, then checking each against the
                      profile.
                      <br />
                      This may take a moment. Please keep this page open.
                    </p>
                    <div className="progress-track">
                      <span />
                    </div>
                  </Card>
                ) : run?.results.length ? (
                  <>
                    <div className="run-summary">
                      <span>{run.model_config_snapshot.model_name}</span>
                      <span>
                        {new Date(run.created_at).toLocaleString("en-US")}
                      </span>
                      {run.status === "partial_failed" && (
                        <strong>Some reviews are incomplete</strong>
                      )}
                    </div>
                    {run.results.map((result, index) => (
                      <CaptionCard
                        key={`${run.run_id}-${result.caption.id}`}
                        result={result}
                        index={index}
                      />
                    ))}
                    <p className="result-disclaimer">
                      A passed review means no issues were found in this run.
                      Please review before publishing.
                    </p>
                  </>
                ) : (
                  <Card className="empty-state">
                    <div className="empty-symbol">
                      <Feather size={34} strokeWidth={1.2} />
                      <span className="orbit-dot" />
                    </div>
                    <span className="eyebrow">
                      A LITTLE CHARACTER GOES A LONG WAY
                    </span>
                    <h2>Every story starts with a line</h2>
                    <p>
                      Share a brief and let Oliver bring it to life
                      <br />
                      with three captions in his own voice.
                    </p>
                    <div className="empty-steps">
                      <span>01 Profile</span>
                      <ArrowRight size={13} />
                      <span>02 Create</span>
                      <ArrowRight size={13} />
                      <span>03 Review</span>
                    </div>
                    <ArrowDown size={18} className="empty-arrow" />
                  </Card>
                )}
                {run?.errors.length ? (
                  <details className="run-errors">
                    <summary>Run details ({run.errors.length})</summary>
                    {run.errors.map((e, i) => (
                      <p key={i}>
                        {e.code} · {e.message}
                      </p>
                    ))}
                  </details>
                ) : null}
              </section>
            </div>
          </>
        )}
      </main>
      <footer className="footer">
        <span>EXP 11 IP Incubation Platform</span>
        <span>A thoughtful voice, every time.</span>
        <span>Character Agent · Case Study</span>
      </footer>
    </div>
  );
}

function ShieldSymbol() {
  return (
    <span className="note-symbol">
      <Check size={14} />
    </span>
  );
}
