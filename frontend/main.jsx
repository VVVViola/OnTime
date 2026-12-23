import React, { useState, useEffect, useRef } from "react";
import { createRoot } from "react-dom/client";
import {
  History,
  CircleHelp,
  ChevronDown,
  Clock3,
  ArrowRight,
  Check,
  Sparkles,
  FileText,
  ExternalLink,
  Workflow,
  X,
  LoaderCircle,
  MessageCircle,
  ChevronRight,
  Lightbulb,
} from "lucide-react";
import "@fontsource-variable/inter";
import "./style.css";
import example from "./example.json";
import categories from "./categories.json";

const quick = [
  "How long will my order take?",
  "Does pickup incur a small order fee?",
  "Can I cancel before preparation starts?",
  example.request.question,
];
const fields = [
  ["Road_Distance_km", "Road distance", 0.01, 0.01],
  ["Vehicle_Type", "Vehicle"],
  ["Traffic_Level", "Traffic"],
  ["Weather", "Weather"],
  ["Order_Hour", "Order time"],
  ["Order_Items", "Items", 1, 1],
  ["Pickup_Zone", "Pickup zone"],
  ["Dropoff_Zone", "Drop-off zone"],
  ["Day_of_Week", "Day of week"],
  ["Cuisine_Type", "Cuisine"],
  ["Restaurant_Load", "Restaurant load"],
  ["Delivery_Priority", "Delivery priority"],
  ["Number_of_Signals", "Traffic signals", 0, 1],
  ["Restaurant_Rating", "Restaurant rating", 1, 0.1, 5],
  ["Is_Festival", "Festival day"],
];
const savedKey = "ontime:history:1";
const tools = {
  "/predict": "Estimate delivery time",
  "/ask": "Search support sources",
  save_analysis: "Save analysis",
};
function readHistory() {
  try {
    const items = JSON.parse(localStorage.getItem(savedKey));
    return Array.isArray(items) ? items : [];
  } catch {
    return [];
  }
}
function Field({ field, order, update }) {
  const [key, label, min, step, max] = field;
  const options =
    key === "Order_Hour"
      ? Array.from({ length: 24 }, (_, i) => i)
      : key === "Is_Festival"
        ? [0, 1]
        : categories[key];
  const props = {
    value: order[key],
    name: key,
    onChange: (e) => update(key, e.target.value),
  };
  return (
    <label>
      {label}
      <div className="field">
        {options ? (
          <>
            <select {...props}>
              {options.map((x) => (
                <option key={x} value={x}>
                  {key === "Order_Hour"
                    ? String(x).padStart(2, "0") + ":00"
                    : key === "Is_Festival"
                      ? x
                        ? "Yes"
                        : "No"
                      : x}
                </option>
              ))}
            </select>
            <ChevronDown size={16} />
          </>
        ) : (
          <>
            <input
              {...props}
              type="number"
              required
              min={min}
              max={max}
              step={step}
            />
            {key === "Road_Distance_km" && <span>km</span>}
          </>
        )}
      </div>
    </label>
  );
}
function Result({ item }) {
  const { response: r } = item,
    p = r.prediction,
    s = r.support;
  const sources =
    s?.citations
      .map((id) => s.retrieved.find((x) => x.id === id))
      .filter(Boolean) || [];
  const text = s?.answer || r.answer;
  const steps = text
    .replace(/\s*\[D\d+-[a-z0-9-]+\]/gi, "")
    .split(/(?<=[.!?])\s+(?=[A-Z])/)
    .filter(Boolean);
  return (
    <>
      <section className="banner">
        <div className="relative z-10">
          <h2>
            {p ? <Clock3 /> : <MessageCircle />}
            {p ? "Estimated delivery time" : "GrabFood support"}
          </h2>
          {p ? (
            <>
              <div className="value">
                {p.predicted_total_minutes.toFixed(1)}
                <small>min</small>
              </div>
              <p>Total time from order placement</p>
            </>
          ) : (
            <p className="mt-4">
              {s.insufficient_evidence
                ? "No confirmed policy found"
                : sources.length +
                  " cited passage" +
                  (sources.length === 1 ? "" : "s")}
            </p>
          )}
        </div>
        <img src="/courier.svg" alt="" />
      </section>
      <section className="card answer">
        <h2>
          <Sparkles />
          Assistant response
        </h2>
        {p?.outside_observed_range && (
          <p className="notice">
            This estimate is outside the training range of 10–180 minutes.
          </p>
        )}
        {!item.time ? (
          <>
            <p>If your order is late, here’s how to contact support.</p>
            <ol>
              {[
                "Open Activity in the Grab app.",
                "Select the delayed order and tap Contact Grab.",
                "Choose the issue, add details and submit.",
              ].map((a) => (
                <li key={a}>{a}</li>
              ))}
            </ol>
          </>
        ) : (
          <div className="prose">
            {steps.map((a, i) => (
              <p key={i}>{a}</p>
            ))}
          </div>
        )}
        {sources.length > 0 && (
          <div className="sources">
            <h3>Sources</h3>
            {sources.map((x) => (
              <a
                key={x.id}
                href={x.url}
                target="_blank"
                rel="noopener noreferrer"
              >
                <FileText />
                {x.heading}
                <ExternalLink className="ml-auto" />
              </a>
            ))}
          </div>
        )}
        <div className="foot">
          <details>
            <summary>
              <Workflow />
              Agent workflow <ChevronDown />
            </summary>
            <div className="flow">
              <b>{r.intent} request</b> · {r.planner}
              {r.tools.map((t, i) => (
                <div key={t}>
                  {i + 1}. {tools[t]} <code>{t}</code>
                </div>
              ))}
              {r.support_query && <p>Search: {r.support_query}</p>}
              {r.record_id && <p>Record: {r.record_id}</p>}
            </div>
          </details>
          <span>
            {item.time ? (
              <>
                <Check />
                Saved to database
              </>
            ) : (
              <>Example result</>
            )}
          </span>
        </div>
      </section>
    </>
  );
}
function App() {
  const [form, setForm] = useState(example.request),
    [item, setItem] = useState(example);
  const [history, setHistory] = useState(readHistory),
    [panel, setPanel] = useState("");
  const [busy, setBusy] = useState(false),
    [err, setErr] = useState(""),
    [online, setOnline] = useState(null);
  const [more, setMore] = useState(false),
    [storageError, setStorageError] = useState(false);
  const modal = useRef(),
    result = useRef();
  useEffect(() => {
    let alive = true;
    const ping = () =>
      fetch("/api/health", { signal: AbortSignal.timeout(5000) })
        .then((r) => r.json())
        .then((d) => {
          if (alive) setOnline(d.status === "ok");
        })
        .catch(() => {
          if (alive) setOnline(false);
        });
    ping();
    const id = setInterval(ping, 30000);
    return () => {
      alive = false;
      clearInterval(id);
    };
  }, []);
  function open(name) {
    setPanel(name);
    modal.current.showModal();
  }
  function choose(entry) {
    setItem(entry);
    setForm(entry.request);
    setErr("");
    modal.current.close();
  }
  function change(patch) {
    setForm({ ...form, ...patch });
    setItem(null);
    setErr("");
  }
  function remember(entries) {
    setHistory(entries);
    try {
      localStorage.setItem(savedKey, JSON.stringify(entries));
      setStorageError(false);
    } catch {
      setStorageError(true);
    }
  }
  async function submit(e) {
    e.preventDefault();
    if (busy || !form.question.trim()) return;
    const request = {
      question: form.question.trim(),
      order: Object.fromEntries(
        Object.entries(form.order).map(([k, v]) => [
          k,
          categories[k] ? v : Number(v),
        ]),
      ),
    };
    setItem(null);
    setBusy(true);
    setErr("");
    if (innerWidth < 850)
      requestAnimationFrame(() =>
        result.current.scrollIntoView({ behavior: "smooth" }),
      );
    try {
      const res = await fetch("/api/agent", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(request),
        signal: AbortSignal.timeout(240000),
      });
      const response = await res.json().catch(() => null);
      if (!res.ok || !response?.record_id)
        throw Error(
          typeof response?.detail === "string"
            ? response.detail
            : res.status === 422
              ? "Check your order fields and question."
              : "The assistant is unavailable. Check the API and MongoDB.",
        );
      const entry = { response, request, time: Date.now() };
      setOnline(true);
      setItem(entry);
      remember([entry, ...history].slice(0, 20));
    } catch (ex) {
      setErr(
        ex.name === "TimeoutError"
          ? "The request timed out. Please check the service before retrying."
          : ex instanceof TypeError
            ? "Could not reach the delivery service. Restart the API and try again."
            : ex.message,
      );
    } finally {
      setBusy(false);
    }
  }
  const renderField = (f) => (
    <Field
      key={f[0]}
      field={f}
      order={form.order}
      update={(k, v) => change({ order: { ...form.order, [k]: v } })}
    />
  );
  return (
    <>
      <header>
        <div className="wrap flex items-center justify-between">
          <div className="brand">
            <img src="/clock.svg" alt="" />
            OnTime
          </div>
          <nav>
            <span className="status">
              <i style={{ background: online ? "#00ad5d" : "#b78229" }} />
              {online === null ? "Checking" : online ? "Connected" : "Offline"}
            </span>
            <button onClick={() => open("History")} aria-label="History">
              <History />
              <span>History</span>
            </button>
            <button onClick={() => open("About OnTime")} aria-label="Help">
              <CircleHelp />
            </button>
          </nav>
        </div>
      </header>
      <main className="wrap">
        <div className="intro">
          <h1>Delivery assistant</h1>
          <p>Estimate delivery time and get help with your order.</p>
        </div>
        <div className="layout">
          <form className="card" onSubmit={submit}>
            <fieldset disabled={busy}>
              <div className="flex justify-between items-center">
                <h2>Order details</h2>
                <button
                  type="button"
                  className="link"
                  onClick={() => choose(example)}
                >
                  Load example
                </button>
              </div>
              <div className="fields">
                {fields.slice(0, 8).map(renderField)}
              </div>
              <button
                className="more"
                type="button"
                aria-expanded={more}
                onClick={() => setMore(!more)}
              >
                More order details{" "}
                <ChevronDown className={more ? "rotate-180" : ""} />
              </button>
              <div
                hidden={!more}
                onInvalidCapture={(e) => {
                  if (!more) {
                    e.preventDefault();
                    setMore(true);
                    const input = e.target;
                    requestAnimationFrame(() => input.reportValidity());
                  }
                }}
              >
                <div className="fields">{fields.slice(8).map(renderField)}</div>
              </div>
              <div className="question">
                <div className="flex justify-between items-center">
                  <label htmlFor="q">Your question</label>
                  <button
                    type="button"
                    className="link"
                    onClick={() => open("Quick questions")}
                  >
                    <Lightbulb />
                    Quick questions
                  </button>
                </div>
                <textarea
                  id="q"
                  required
                  maxLength={800}
                  value={form.question}
                  onChange={(e) => change({ question: e.target.value })}
                  placeholder="Ask about timing, delivery fees or support…"
                />
              </div>
              <button
                className="primary"
                disabled={busy || !form.question.trim()}
              >
                {busy ? (
                  <>
                    Working… <LoaderCircle className="animate-spin" />
                  </>
                ) : (
                  <>
                    Ask assistant <ArrowRight />
                  </>
                )}
              </button>
            </fieldset>
          </form>
          <div className="results" ref={result} aria-live="polite">
            {item ? (
              <Result key={item.time || 0} item={item} />
            ) : (
              <div className="card waiting">
                <img src="/courier.svg" alt="" />
                <h2>
                  {busy ? (
                    <>
                      <LoaderCircle className="animate-spin" />
                      Reviewing your request
                    </>
                  ) : err ? (
                    "Couldn’t complete this request"
                  ) : (
                    "Ready when you are"
                  )}
                </h2>
                <p>
                  {busy
                    ? "The assistant is selecting tools and checking your order. This may take a minute."
                    : err ||
                      "Select Ask assistant to get a new estimate or an answer to your question."}
                </p>
              </div>
            )}
            {storageError && <p>Browser history storage unavailable.</p>}
          </div>
        </div>
      </main>
      <dialog
        ref={modal}
        onClick={(e) => {
          if (e.target === modal.current) modal.current.close();
        }}
      >
        <section>
          <div className="flex items-center justify-between mb-4">
            <h2>{panel}</h2>
            <button aria-label="Close" onClick={() => modal.current.close()}>
              <X />
            </button>
          </div>
          {panel === "History" ? (
            <>
              <p>Last 20 requests on this browser only.</p>
              {!history.length && <p>No saved requests yet.</p>}
              {history.map((h) => (
                <button
                  className="row"
                  disabled={busy}
                  key={h.time}
                  onClick={() => choose(h)}
                >
                  <span>
                    {h.request.question}
                    <small>
                      {new Date(h.time).toLocaleString()} · {h.response.intent}
                    </small>
                  </span>
                  <ChevronRight />
                </button>
              ))}
              {!!history.length && (
                <button
                  className="link mt-5"
                  disabled={busy}
                  onClick={() => remember([])}
                >
                  Clear browser history
                </button>
              )}
            </>
          ) : panel === "Quick questions" ? (
            quick.map((q) => (
              <button
                key={q}
                className="row"
                onClick={() => {
                  change({ question: q });
                  modal.current.close();
                }}
              >
                {q}
                <ChevronRight />
              </button>
            ))
          ) : (
            <>
              <p>
                Ask in English. For an estimate after rider assignment, check
                all 15 order fields, including More order details. The duration
                starts when the order was placed.
              </p>
              <p>
                Policy answers use Grab Malaysia summaries. Open Sources to
                check the original guidance. OnTime is an independent coursework
                prototype.
              </p>
              <p>
                Gemini receives your question. MongoDB stores successful
                requests and answers. Clearing browser history does not delete
                database records. Use sample orders and avoid personal details.
              </p>
            </>
          )}
        </section>
      </dialog>
    </>
  );
}
createRoot(document.getElementById("root")).render(<App />);
