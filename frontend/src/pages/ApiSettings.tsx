import { useEffect, useRef, useState } from "react";
import {
  ArrowRight,
  Check,
  KeyRound,
  Plus,
  Radio,
  Save,
  Server,
  ShieldCheck,
} from "lucide-react";
import { api } from "../api/client";
import type { ConfigForm, ModelConfig } from "../types/api";
import { Badge, Card, Notice, Spinner } from "../components/ui";

const empty: ConfigForm = {
  name: "",
  base_url: "https://api.openai.com/v1",
  model_name: "",
  api_key: "",
  output_method: "json_schema",
  timeout_seconds: 20,
};
const asForm = (c: ModelConfig): ConfigForm => ({
  name: c.name,
  base_url: c.base_url,
  model_name: c.model_name,
  api_key: "",
  output_method: c.output_method,
  timeout_seconds: c.timeout_seconds,
});

export function ApiSettings({
  configs,
  refresh,
}: {
  configs: ModelConfig[];
  refresh: () => Promise<ModelConfig[]>;
}) {
  const [selected, setSelected] = useState<string | null>(
    configs.find((c) => c.is_active)?.id || configs[0]?.id || null,
  );
  const [form, setForm] = useState<ConfigForm>(() =>
    configs[0]
      ? asForm(configs.find((c) => c.is_active) || configs[0])
      : { ...empty },
  );
  const [baseline, setBaseline] = useState(() => JSON.stringify(form));
  const [busy, setBusy] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const alive = useRef(true);
  useEffect(() => {
    alive.current = true;
    return () => {
      alive.current = false;
    };
  }, []);
  const current = configs.find((c) => c.id === selected);
  const dirty = JSON.stringify(form) !== baseline;
  const change = <K extends keyof ConfigForm>(key: K, value: ConfigForm[K]) =>
    setForm((f) => ({ ...f, [key]: value }));
  function choose(c?: ModelConfig) {
    if (
      dirty &&
      !window.confirm("Discard unsaved changes and switch configurations?")
    )
      return;
    const next = c ? asForm(c) : { ...empty };
    setSelected(c?.id || null);
    setForm(next);
    setBaseline(JSON.stringify(next));
    setError("");
    setMessage("");
  }
  async function action(kind: "save" | "test" | "activate") {
    setBusy(kind);
    setError("");
    setMessage("");
    try {
      if (kind === "save") {
        const saved = current
          ? await api.updateConfig(current, form)
          : await api.createConfig(form);
        if (!alive.current) return;
        const next = asForm(saved);
        setSelected(saved.id);
        setForm(next);
        setBaseline(JSON.stringify(next));
        await refresh();
        if (alive.current)
          setMessage(
            "Configuration saved. Test this version before activating it.",
          );
      } else if (current && kind === "test") {
        const result = await api.testConfig(current);
        await refresh();
        if (!alive.current) return;
        if (result.status === "passed")
          setMessage(`${result.message} Completed in ${result.latency_ms} ms.`);
        else setError(result.message);
      } else if (current) {
        await api.activateConfig(current);
        await refresh();
        if (alive.current)
          setMessage("Activated. New runs will use this configuration.");
      }
    } catch (e) {
      if (alive.current)
        setError(e instanceof Error ? e.message : "The operation failed.");
    } finally {
      if (alive.current) setBusy("");
    }
  }
  return (
    <>
      <div className="page-heading">
        <div>
          <div className="eyebrow">MODEL CONNECTION</div>
          <h1>
            Connect your creative engine<span>.</span>
          </h1>
          <p>
            One connection for both caption generation and character review.
          </p>
        </div>
        <div className="page-number">
          02 <span>/ API SETTINGS</span>
        </div>
      </div>
      <div className="settings-grid">
        <aside>
          <Card className="config-list">
            <div className="section-heading">
              <h2>Model connections</h2>
              <button
                className="icon-button"
                disabled={!!busy}
                onClick={() => choose()}
                aria-label="Add connection"
              >
                <Plus size={18} />
              </button>
            </div>
            {configs.length === 0 && (
              <p className="muted">
                No connections yet. Add your first model API.
              </p>
            )}
            {configs.map((c) => (
              <button
                key={c.id}
                disabled={!!busy}
                className={`config-item ${selected === c.id ? "selected" : ""}`}
                onClick={() => choose(c)}
              >
                <span className="config-icon">
                  <Server size={17} />
                </span>
                <span>
                  <strong>{c.name}</strong>
                  <small>{c.model_name}</small>
                </span>
                {c.is_active && <span className="active-dot" title="Active" />}
              </button>
            ))}
            <button
              className="button secondary full"
              onClick={() => choose()}
              disabled={!!busy}
            >
              <Plus size={16} />
              Add connection
            </button>
          </Card>
          <div className="security-note">
            <ShieldCheck size={18} />
            <p>
              Keys are encrypted on the server.
              <br />
              Saved keys are never returned to the browser.
            </p>
          </div>
        </aside>
        <Card className="settings-form">
          <div className="section-heading">
            <div>
              <span className="eyebrow">OPENAI COMPATIBLE</span>
              <h2>{current ? "Edit API connection" : "New API connection"}</h2>
            </div>
            <KeyRound size={22} />
          </div>
          {error && <Notice>{error}</Notice>}
          {message && <Notice tone="success">{message}</Notice>}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              void action("save");
            }}
          >
            <fieldset disabled={!!busy}>
              <label>
                Connection name
                <input
                  required
                  maxLength={80}
                  placeholder="For example: My creative model"
                  value={form.name}
                  onChange={(e) => change("name", e.target.value)}
                />
              </label>
              <label>
                API Base URL
                <input
                  required
                  type="url"
                  maxLength={500}
                  placeholder="https://api.example.com/v1"
                  value={form.base_url}
                  onChange={(e) => change("base_url", e.target.value)}
                />
                <small>
                  Use the base URL without /chat/completions. HTTPS is required
                  by default.
                </small>
              </label>
              <label>
                Model name
                <input
                  required
                  maxLength={120}
                  placeholder="Enter the model ID from your provider"
                  value={form.model_name}
                  onChange={(e) => change("model_name", e.target.value)}
                />
              </label>
              <label>
                API Key
                <input
                  type="password"
                  autoComplete="new-password"
                  required={!current}
                  maxLength={4096}
                  placeholder={
                    current?.has_api_key
                      ? "Key saved; leave blank to keep it"
                      : "Enter your API key"
                  }
                  value={form.api_key}
                  onChange={(e) => change("api_key", e.target.value)}
                />
              </label>
              <div className="field-grid">
                <label>
                  Structured output
                  <select
                    value={form.output_method}
                    onChange={(e) =>
                      change(
                        "output_method",
                        e.target.value as ConfigForm["output_method"],
                      )
                    }
                  >
                    <option value="json_schema">JSON Schema</option>
                    <option value="function_calling">Tool calling</option>
                  </select>
                </label>
                <label>
                  Timeout (seconds)
                  <input
                    type="number"
                    min={5}
                    max={30}
                    required
                    value={form.timeout_seconds}
                    onChange={(e) =>
                      change("timeout_seconds", Number(e.target.value))
                    }
                  />
                </label>
              </div>
            </fieldset>
            <div className="config-status">
              {current ? (
                <>
                  <Badge status={dirty ? "untested" : current.test_status} />
                  <span>
                    Version {current.revision}
                    {dirty
                      ? " · Unsaved changes"
                      : current.is_active
                        ? " · Active"
                        : " · Inactive"}
                  </span>
                </>
              ) : (
                <span>Save this connection to test it</span>
              )}
            </div>
            <div className="form-actions">
              <button
                type="submit"
                className="button primary"
                disabled={!!busy || (!dirty && !!current)}
              >
                {busy === "save" ? <Spinner /> : <Save size={16} />}Save
                connection
              </button>
              <button
                type="button"
                className="button secondary"
                disabled={!!busy || !current || dirty}
                onClick={() => void action("test")}
              >
                {busy === "test" ? <Spinner /> : <Radio size={16} />}Test
                connection
              </button>
              <button
                type="button"
                className="button gold"
                disabled={
                  !!busy ||
                  !current ||
                  dirty ||
                  current.test_status !== "passed" ||
                  current.tested_revision !== current.revision ||
                  current.is_active
                }
                onClick={() => void action("activate")}
              >
                {busy === "activate" ? <Spinner /> : <Check size={16} />}
                Activate
                <ArrowRight size={14} />
              </button>
            </div>
            <p className="form-help">
              Testing makes a small model request and may incur a charge. Retest
              after editing a connection.
            </p>
          </form>
        </Card>
      </div>
    </>
  );
}
