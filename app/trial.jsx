"use client";
import { useEffect, useMemo, useState } from "react";

const fonts = { hippocratic: "Hippocratic", inter: "Inter", arial: "Arial" };
const samples = {
  "CT marker": "I85  185",
  Meter: "31.4  314",
  Prescription: "0.5 mg",
  Identifier: "O1I8  0118",
};
const keys = Object.keys(fonts);
function Playground() {
  const [value, setValue] = useState(samples["CT marker"]);
  const [bold, setBold] = useState(false);
  const [size, setSize] = useState(54);
  return (
    <section aria-label="Type comparison" className="play">
      <div className="controls">
        <label>
          Try your text
          <input
            value={value}
            onChange={(e) => setValue(e.target.value)}
            placeholder="Use fictional data"
            maxLength={80}
            autoComplete="off"
            spellCheck={false}
          />
        </label>
        <div className="examples">
          {Object.entries(samples).map(([label, text]) => (
            <button
              key={label}
              aria-pressed={value === text}
              onClick={() => setValue(text)}
            >
              {label}
            </button>
          ))}
        </div>
        <div className="weights">
          <button aria-pressed={bold} onClick={() => setBold(!bold)}>
            <b>Bold</b>
          </button>
          <label className="size">
            <input
              type="range"
              aria-label="Size in pixels"
              min="10"
              max="72"
              value={size}
              onChange={(e) => setSize(Number(e.target.value))}
            />
            <output>{size} px</output>
          </label>
        </div>
      </div>
      <div className="specimens">
        {keys.map((k) => (
          <div key={k}>
            <h3>
              {fonts[k]}
              {k === "arial" && " · system fallback if unavailable"}
            </h3>
            <p
              className={k}
              style={{ fontSize: size, fontWeight: bold ? 700 : 400 }}
            >
              {value || " "}
            </p>
          </div>
        ))}
      </div>
    </section>
  );
}
function outcome(row) {
  const hit = row.hippocratic === row.text,
    inter = row.inter === row.text;
  if (hit === inter) return hit ? "Both exact" : "Both missed";
  return hit ? "Hippocratic wins" : "Inter wins";
}
function Score({ rows }) {
  const groups = new Map();
  for (const row of rows) {
    const key = row.kind + " · " + row.reader;
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(row);
  }
  return (
    <div className="scroll">
      <table>
        <thead>
          <tr>
            <th>Panel and reader</th>
            {keys.map((k) => (
              <th key={k}>{fonts[k]}</th>
            ))}
            <th>Wins / losses vs Inter</th>
          </tr>
        </thead>
        <tbody>
          {[...groups].map(([key, items]) => (
            <tr key={key}>
              <th>{key}</th>
              {keys.map((k) => {
                const n = items.filter((r) => r[k] === r.text).length;
                return (
                  <td key={k}>
                    {((100 * n) / items.length).toFixed(1)}%{" "}
                    <small>
                      {n}/{items.length}
                    </small>
                  </td>
                );
              })}
              <td>
                {items.filter((r) => outcome(r) === "Hippocratic wins").length}{" "}
                / {items.filter((r) => outcome(r) === "Inter wins").length}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
function Evidence({ items, crops }) {
  const r = items[0];
  return (
    <article>
      <div className="truth">
        <h3>Ground truth</h3>
        <strong>{r.text}</strong>
        {r.misread && (
          <p>
            Alternative <b>{r.misread}</b>
          </p>
        )}
        <p>
          {r.setting} · {r.view}
        </p>
        <p>
          {r.kind}
          {r.source && (
            <>
              {" "}
              · <a href={r.source}>Source</a>
            </>
          )}
        </p>
        {r.note && <p>{r.note}</p>}
      </div>
      {keys.map((k) => (
        <div key={k}>
          <h3>{fonts[k]}</h3>
          <p
            className={"glyph " + k}
            style={{ fontWeight: r.view.includes("bold") ? 700 : 400 }}
          >
            {r.text}
          </p>
          {r[k + "Image"] && (
            <img
              loading="lazy"
              src={crops[r[k + "Image"].split("/").pop()]}
              alt={fonts[k] + " input for " + r.text}
            />
          )}
          {items.map((row) => (
            <div className="reading" key={row.reader}>
              <span>{row.reader}</span>
              <code>{row[k] || "∅"}</code>
              <small className={row[k] === row.text ? "exact" : "miss"}>
                {row[k] === row.text
                  ? "Exact"
                  : row.misread && row[k] === row.misread
                    ? "Swap"
                    : row[k]
                      ? "Miss"
                      : "Blank"}
              </small>
            </div>
          ))}
        </div>
      ))}
    </article>
  );
}
function Findings({ report }) {
  const synthetic = report.Synthetic;
  const names = ["Tesseract", "Qwen family"];
  return (
    <>
      <p className="finding">
        On {synthetic.Tesseract.fields} synthetic fields, Hippocratic{" "}
        {report.threshold_met ? "met" : "fell short of"} our target of a five
        percentage point gain over Inter with a positive lower confidence bound
        for both reader families.
      </p>
      <div className="findings">
        {names.map((name) => {
          const stats = synthetic[name];
          return (
            <div key={name}>
              <h3>{name}</h3>
              <p>
                {stats.gain_pp > 0 ? "+" : ""}
                {stats.gain_pp.toFixed(2)} percentage points
              </p>
              <p>
                95% interval{" "}
                {stats.ci95_pp.map((n) => n.toFixed(2)).join(" to ")}
              </p>
              <p>
                Exact swaps into the alternative reading out of {stats.n}{" "}
                attempts
              </p>
              <b>
                Hippocratic {stats.swaps.hippocratic} · Inter{" "}
                {stats.swaps.inter}
              </b>
            </div>
          );
        })}
      </div>
      <p>
        Intervals use 10,000 bootstrap samples grouped by field. The two Qwen
        sizes share a model family.
      </p>
    </>
  );
}
function Review({ data }) {
  const [query, setQuery] = useState("");
  useEffect(() => {
    const q = new URLSearchParams(window.location.search).get("q");
    if (q) {
      setQuery(q);
      requestAnimationFrame(() =>
        document.getElementById("cases")?.scrollIntoView(),
      );
    }
  }, []);
  const [filters, setFilters] = useState({});
  const { rows } = data;
  const groups = useMemo(() => {
    let groups = new Map();
    for (const r of rows) {
      if (
        Object.entries(filters).some(
          ([key, v]) => v && v !== (key === "outcome" ? outcome(r) : r[key]),
        )
      )
        continue;
      if (
        ![r.text, r.misread, r.setting, r.note, ...keys.map((k) => r[k])]
          .join(" ")
          .toLowerCase()
          .includes(query.trim().toLowerCase())
      )
        continue;
      const key = JSON.stringify([
        r.field,
        r.text,
        r.kind,
        r.view,
        r.setting,
        r.misread,
        r.source,
        r.hippocraticImage,
      ]);
      if (!groups.has(key)) groups.set(key, []);
      groups.get(key).push(r);
    }
    return [...groups];
  }, [query, filters, rows]);
  return (
    <>
      <section id="results">
        <h2>Machine reading results</h2>
        {data.summary && <Findings report={data.summary} />}
        <p>
          A win means Hippocratic alone was exact in a paired comparison against
          Inter. A loss means Inter alone was exact. Repeated views share the
          same underlying text.
        </p>
        <p>{data.method}</p>
        <p>
          {data.compact
            ? "Compact was tuned on the first trial and evaluated on different text. The extra 10px Qwen rows are exploratory and excluded from the main comparison. Compact fit all 582 previously valid placements."
            : "The wider spacing crossed three additional text boxes. Compact addresses those layout issues in a separate trial."}{" "}
          One previously excluded record still clips in both versions.
        </p>
        <Score rows={rows} />
        <p>
          <a href={data.base + "/summary.json"} download>
            Download full statistics
          </a>{" "}
          ·{" "}
          <a href={data.base + "/results.json"} download>
            All readings
          </a>
        </p>
      </section>
      <section id="cases">
        <h2>Inspect the readings</h2>
        <p>
          Each font shows live text, the benchmark image and the reader’s
          output. Arial uses a system fallback if unavailable. “Swap” marks an
          exact match to the alternative reading.
        </p>
        <div className="filters">
          <input
            aria-label="Search readings"
            placeholder="Search text or setting"
            type="search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
          {Object.entries({
            kind: "panels",
            reader: "readers",
            outcome: "outcomes",
            view: "views",
          }).map(([key, label]) => (
            <select
              aria-label={"Filter " + label}
              key={key}
              value={filters[key] || ""}
              onChange={(e) =>
                setFilters({ ...filters, [key]: e.target.value })
              }
            >
              <option value="">All {label}</option>
              {[
                ...new Set(
                  rows.map((r) => (key === "outcome" ? outcome(r) : r[key])),
                ),
              ].map((v) => (
                <option key={v}>{v}</option>
              ))}
            </select>
          ))}
          <button
            onClick={() => {
              setQuery("");
              setFilters({});
            }}
          >
            Reset
          </button>
          <span aria-live="polite">{groups.length} views</span>
        </div>
        {groups.length === 0 && (
          <p>No matching readings. Reset the filters to see all views.</p>
        )}
        {groups.map(([key, items]) => (
          <Evidence crops={data.crops} key={key} items={items} />
        ))}
      </section>
    </>
  );
}
export default function Trial({ compact = false }) {
  const root = process.env.NEXT_PUBLIC_BASE_PATH || "";
  const base = root + (compact ? "/compact" : "");
  const [data, setData] = useState(null);
  useEffect(() => {
    Promise.all([
      fetch(base + "/results.json").then((r) => r.json()),
      fetch(base + "/summary.json")
        .then((r) => r.json())
        .catch(() => null),
      compact
        ? import("./generated/compact-inputs.json")
        : import("./generated/inputs.json"),
    ])
      .then(([d, summary, crops]) => {
        if (!d.rows?.length) throw Error();
        setData({ ...d, summary, base, compact, crops: crops.default });
      })
      .catch(() => setData(false));
  }, [base, compact]);
  return (
    <main className={compact ? "compact" : ""}>
      <header>
        <a className="brand" href="#top">
          <svg width="32" height="32" viewBox="0 0 32 32" aria-hidden="true">
            <rect width="32" height="32" fill="currentColor" rx="8" />
            <path d="M9 6v20M23 6v20M9 16h14" stroke="white" strokeWidth="4" />
          </svg>
          Hippocratic
        </a>
        <nav>
          <a href={root + "/"}>Comparison</a>
          <a href={root + "/readings/"}>Clinical cases</a>
          <a href={root + "/decimals/"}>Decimal study</a>
          <a href={root + "/library/"}>Library</a>
          <a href="#results">Results</a>
          <a href="#cases">Readings</a>
          <a href="https://github.com/mrmps/hippocratic-research">GitHub</a>
        </nav>
        <a
          className="download"
          href={base + "/HippocraticResearch.zip"}
          download
        >
          Download font <span aria-hidden="true">↓</span>
        </a>
      </header>
      <div id="top" className="intro">
        <h1>Hippocratic</h1>
        <p>
          An experimental typeface based on Inter for clinical text. Compare how
          letters, digits and decimal points read at a glance.
        </p>
      </div>
      <div className="edition">
        <strong>{compact ? "Compact 0.501" : "Research 0.500"}</strong>
        <a href={root + (compact ? "/original/" : "/compact-study/")}>
          {compact ? "View the original trial" : "View the Compact trial"}
        </a>
      </div>
      <Playground />
      <div className="notice">
        <b>Research preview</b> Machine tests alone cannot establish that
        clinicians make fewer errors. Use fictional text only. Your input stays
        in this browser.
      </div>
      {data ? (
        <Review data={data} />
      ) : (
        <p role="status">
          {data === false
            ? "Results unavailable. Reload to try again."
            : "Loading readings…"}
        </p>
      )}
    </main>
  );
}
