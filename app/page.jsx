"use client";

import { memo, useEffect, useMemo, useRef, useState } from "react";
import {
  Table,
  TableHeader,
  TableHead,
  TableBody,
  TableRow,
  TableCell,
} from "./generated/base/table";
import { Badge } from "./generated/base/badge";
import { Button } from "./generated/base/button";
import { Input } from "./generated/base/input";
import { Choice } from "./choice";
import reported from "./generated/reported.json";
import incidents from "../public/readings.json";
import "./comparison.css";

const root = (process.env.NEXT_PUBLIC_BASE_PATH || "") + "/";
const sources = new Map(incidents.map((r) => [r.id, r]));
const panels = {
  prior: "Reported",
  fresh: "First panel",
  holdout: "Confirmation",
};
const readers = ["small", "large"];
const height = 352;
const windowSize = 12;
const tone = {
  Win: "success",
  Loss: "destructive",
  Exact: "outline",
  Swap: "warning",
  Miss: "warning",
  Flag: "warning",
};
function verdict(r, id, m) {
  const value = r.results[id][m];
  const exact = value === r.text;
  const base = r.results.compact[m] === r.text;
  if (exact !== base) return exact ? "Win" : "Loss";
  if (exact) return "Exact";
  if (value === r.alternative) return "Swap";
  if (
    !value ||
    (/\d/.test(r.text) && !/\d/.test(value)) ||
    /[<>\n]/.test(value) ||
    value.length > r.text.length + 12
  )
    return "Flag";
  return "Miss";
}
function scene(row, source) {
  if (source) return [source.scene, source.caption];
  switch (row.setting) {
    case "Infusion pump":
      return ["pump", "Infusion pump"];
    case "Meter":
      return ["device", "Meter reading"];
    case "Lab report":
      return ["lab", "Lab result"];
    case "Medication label":
      return ["label", "Medication label"];
    default:
      return ["screen", row.setting];
  }
}
function Ground({ row: r, source }) {
  return (
    <TableHead scope="row">
      <Badge variant={r.kind === "prior" ? "secondary" : "outline"}>
        {panels[r.kind]}
      </Badge>
      <strong style={{ fontSize: r.text.length > 12 ? 16 : undefined }}>
        {r.text}
      </strong>
      {r.alternative && (
        <div className="compare-alt">
          {source ? "Read as" : "Alternative"} <b>{r.alternative}</b>
        </div>
      )}
      <p>{source?.setting || r.setting}</p>
      <small>
        {r.size}px {r.size <= 8 ? "stress test" : "rendering"}
      </small>
      {r.source && (
        <a href={r.source} title={source?.note}>
          Source report
        </a>
      )}
      {source && <a href={root + "readings/#" + source.id}>Case details</a>}
    </TableHead>
  );
}
function Sample({ row: r, font, images, source }) {
  const [kind, label] = scene(r, source);
  const field = r.results[font.id];
  const family = font.id === "arial" ? "Arial" : "Study-" + font.id;
  const renderStyle = {
    fontFamily: family + ", sans-serif",
    fontFeatureSettings: '"calt" 1',
  };
  return (
    <TableCell data-font={font.id}>
      <div
        className="compare-live"
        style={{
          ...renderStyle,
          fontSize:
            r.text.length > 16
              ? 15
              : r.text.length > 11
                ? 18
                : r.text.length <= 6
                  ? 29
                  : undefined,
        }}
      >
        {r.text}
      </div>
      <div className={"compare-scene scene-" + kind}>
        <div className="compare-print">
          <div>{label}</div>
          <div
            style={{
              ...renderStyle,
              fontSize: r.text.length > 16 ? 12 : undefined,
            }}
          >
            {source?.id === "line-break" ? (
              <>
                0.1m
                <br />
              </>
            ) : null}
            <span>{r.text}</span>
            {source?.id === "line-break" ? "/h" : null}
          </div>
        </div>
      </div>
      <img
        alt={font.label + " input for " + r.text}
        className="compare-crop"
        src={images[field.crop]}
      />
      {readers.map((m, i) => {
        const status = verdict(r, font.id, m);
        const repeated = r.replayed?.[[r.seed, font.id, m].join("/")];
        return (
          <div className="compare-read" key={m}>
            <div>
              <small>Qwen {i ? "2B" : "0.8B"}</small>
              <Badge variant={tone[status]}>
                {repeated === true
                  ? "Loss ×2"
                  : repeated === false
                    ? "Loss ×1"
                    : status}
              </Badge>
            </div>
            <code title={field[m]}>{field[m] || "∅"}</code>
          </div>
        );
      })}
    </TableCell>
  );
}
const Case = memo(function Case({ row, fonts, images, index }) {
  const source =
    row.kind === "prior"
      ? (sources.get(row.id) ??
        incidents.find((x) => x.text === row.text && x.source === row.source))
      : null;
  return (
    <TableRow
      className="compare-case"
      aria-rowindex={index + 2}
      data-seed={row.seed}
      data-size={row.size}
    >
      <Ground row={row} source={source} />
      {fonts.map((f) => (
        <Sample key={f.id} row={row} font={f} images={images} source={source} />
      ))}
    </TableRow>
  );
});
function Spacer({ rows, span }) {
  if (!rows) return null;
  return (
    <tr aria-hidden="true">
      <td
        colSpan={span}
        style={{ height: rows * height, padding: 0, border: 0 }}
      />
    </tr>
  );
}
function Grid({ rows, images, fonts, stats }) {
  const [start, setStart] = useState(0);
  const scroller = useRef(null);
  useEffect(() => {
    scroller.current.scrollTo(0, 0);
    setStart(0);
  }, [rows]);
  const first = Math.min(start, Math.max(0, rows.length - windowSize));
  const slice = rows.slice(first, first + windowSize);
  return (
    <Table
      aria-label="Matched readings"
      aria-rowcount={rows.length + 1}
      className="compare-table"
      style={{ "--count": fonts.length, "--rh": height + "px" }}
      containerProps={{
        ref: scroller,
        className: "compare-scroll",
        tabIndex: 0,
        onScroll: (e) =>
          setStart(
            Math.max(0, Math.floor(e.currentTarget.scrollTop / height) - 3),
          ),
      }}
    >
      <TableHeader>
        <TableRow>
          <TableHead>
            Ground truth<small>Confirmation</small>
            <Button
              variant="link"
              className="compare-return"
              onClick={() =>
                document.getElementById("options").scrollIntoView()
              }
            >
              Back to filters
            </Button>
          </TableHead>
          {fonts.map((f) => {
            const s = stats[f.id];
            return (
              <TableHead key={f.id} data-font={f.id}>
                {f.label}
                <small>
                  {s.correct}/{s.total} ·{" "}
                  {s.total
                    ? ((100 * s.correct) / s.total).toFixed(1) + "%"
                    : "—"}
                </small>
                {f.id === "compact" ? (
                  <small>Baseline</small>
                ) : (
                  <small>
                    <span>{s.Win} won</span> · <em>{s.Loss} lost</em>
                  </small>
                )}
              </TableHead>
            );
          })}
        </TableRow>
      </TableHeader>
      <TableBody>
        <Spacer rows={first} span={fonts.length + 1} />
        {slice.map((r, i) => (
          <Case
            key={first + i}
            index={first + i}
            row={r}
            fonts={fonts}
            images={images}
          />
        ))}
        <Spacer
          rows={rows.length - first - slice.length}
          span={fonts.length + 1}
        />
      </TableBody>
    </Table>
  );
}
function compare(data) {
  const order = [
    "compact",
    "decimal",
    "inter",
    "arial",
    "challenger",
    "precision",
    "lead",
    "pair",
    "inset",
    "contour",
    "research",
  ];
  const fonts = [...data.fonts].sort(
    (a, b) => order.indexOf(a.id) - order.indexOf(b.id),
  );
  const stats = Object.fromEntries(
    fonts.map((f) => [f.id, { correct: 0, total: 0, Win: 0, Loss: 0 }]),
  );
  const rows = data.rows
    .map((r) => {
      const Win = [],
        Loss = [];
      for (const { id } of fonts) {
        const s = stats[id];
        for (const m of readers) {
          const status = verdict(r, id, m);
          if (status === "Win") Win.push(id);
          if (status === "Loss") Loss.push(id);
          if (r.kind !== "holdout") continue;
          s.total++;
          if (r.results[id][m] === r.text) s.correct++;
          if (status === "Win" || status === "Loss") s[status]++;
        }
      }
      return { ...r, Win, Loss, replayed: data.replayed };
    })
    .sort(
      (a, b) =>
        Object.keys(panels).indexOf(a.kind) -
          Object.keys(panels).indexOf(b.kind) ||
        Number(b.text === "1.8") - Number(a.text === "1.8") ||
        Number(b.Loss.includes("lead")) - Number(a.Loss.includes("lead")) ||
        b.Loss.length - a.Loss.length ||
        a.size - b.size,
    );
  return { ...data, fonts, stats: data.stats ?? stats, rows };
}
function Comparison({ data, loading, failed }) {
  const { fonts, images, stats, rows } = data;
  const [query, setQuery] = useState(""),
    [panel, setPanel] = useState("all"),
    [outcome, setOutcome] = useState("all"),
    [focus, setFocus] = useState("all"),
    [size, setSize] = useState("all");
  const filtered = useMemo(
    () =>
      rows.filter(
        (r) =>
          (panel === "all" || r.kind === panel) &&
          (size === "all" || String(r.size) === size) &&
          (outcome === "all" ||
            (focus === "all"
              ? r[outcome].length
              : r[outcome].includes(focus))) &&
          [r.text, r.alternative, r.setting, r.group]
            .join(" ")
            .toLowerCase()
            .includes(query.trim().toLowerCase()),
      ),
    [rows, query, panel, outcome, focus, size],
  );
  const shown = useMemo(
    () =>
      focus === "all"
        ? fonts
        : fonts.filter((f) => f.id === "compact" || f.id === focus),
    [focus, fonts],
  );
  function reset() {
    setQuery("");
    setPanel("all");
    setFocus("all");
    setOutcome("all");
    setSize("all");
  }
  return (
    <>
      <style>
        {fonts
          .filter((f) => f.url)
          .map(
            (f) =>
              "@font-face{font-family:Study-" +
              f.id +
              ';src:url("' +
              root +
              f.url +
              '");font-display:swap}',
          )
          .join("")}
      </style>
      <p className="compare-lead">
        Decimal had the most exact reads on 2,048 unseen synthetic fields. It
        recovered {stats.decimal.Win} reads and lost {stats.decimal.Loss} against
        Compact. Every challenger lost some reads. The 21 reported cases appear
        first and are scored separately.
      </p>
      <div id="options" className="compare-tools">
        <label>
          Find a field
          <Input
            type="search"
            placeholder="Value or unit"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
        </label>
        <Choice
          label="Cases"
          value={panel}
          onChange={setPanel}
          options={[
            ["all", "All cases"],
            ["prior", "Reported cases"],
            ["fresh", "First panel"],
            ["holdout", "Confirmation"],
          ]}
        />
        <Choice
          label="Compare with Compact"
          value={focus}
          onChange={setFocus}
          options={[
            ["all", "All fonts"],
            ...fonts
              .filter((f) => f.id !== "compact")
              .map((f) => [f.id, f.label]),
          ]}
        />
        <Choice
          label="Outcome"
          value={outcome}
          onChange={setOutcome}
          options={[
            ["all", "All outcomes"],
            ["Loss", "Losses vs Compact"],
            ["Win", "Wins vs Compact"],
          ]}
        />
        <Choice
          label="Crop size"
          value={size}
          onChange={setSize}
          options={[
            ["all", "All sizes"],
            ...[...new Set(rows.map((r) => r.size))]
              .sort((a, b) => b - a)
              .map((n) => [String(n), n + "px"]),
          ]}
        />
        <Button variant="outline" onClick={reset}>
          Reset
        </Button>
      </div>
      {loading && <p role="status">Showing reported cases while 4,096 synthetic fields load…</p>}
      {failed && (
        <p role="alert">
          Only reported cases loaded. <a href={root}>Retry the full comparison</a>
        </p>
      )}
      <div className="compare-key">
        <b aria-live="polite">
          {filtered.length.toLocaleString("en-US")} views
        </b>
        <span>
          <Badge variant="success">Win</Badge> Exact where Compact missed
        </span>
        <span>
          <Badge variant="destructive">Loss</Badge> Miss where Compact was exact
        </span>
        <span>Scroll across for all fonts</span>
      </div>
      {filtered.length ? (
        <Grid rows={filtered} fonts={shown} images={images} stats={stats} />
      ) : (
        loading ? null : <p>No matching views. Reset the filters to see all available cases.</p>
      )}
      <p className="compare-note">
        The header counts both Qwen readers on the entire confirmation panel,
        regardless of filters. The first panel informed Lead, so it is excluded from those scores. Each column shows live type, a simulated setting,
        the isolated crop and both readings. A loss marked ×2 repeated on
        replay. A loss marked ×1 did not. A swap matches the listed alternative.
        A flag marks a blank, malformed or unusually long response. Both count
        as misses. The crop is enlarged here for inspection. Arial previews use
        the device font when available. Focus changes the 1 and period before a
        fractional digit. Precision limits that change to one fractional digit.
        Lead applies an alternate only at the start of decimal numbers beginning
        with 1. Machine results do not establish clinical benefit.
      </p>
    </>
  );
}
export default function Page() {
  const [data, setData] = useState(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    setData(compare(reported));
    const abort = new AbortController();
    fetch(root + "shared.json", { signal: abort.signal })
      .then((r) => r.json())
      .then(compare)
      .then(setData)
      .catch(() => {
        if (!abort.signal.aborted) setFailed(true);
      });
    return () => abort.abort();
  }, []);
  return (
    <main className="compare">
      <header>
        <a className="brand" href={root}>
          <svg width="30" height="30" viewBox="0 0 32 32" aria-hidden="true">
            <rect width="32" height="32" fill="currentColor" rx="8" />
            <path d="M9 6v20M23 6v20M9 16h14" stroke="white" strokeWidth="4" />
          </svg>
          Hippocratic
        </a>
        <nav>
          <a href={root + "readings/"}>Clinical reports</a>
          <a href={root + "decimals/"}>Decimal study</a>
          <a href={root + "compact-study/"}>Compact study</a>
          <a href="https://github.com/mrmps/hippocratic-research">GitHub</a>
        </nav>
        <a className="download" href={root + "compact/HippocraticResearch.zip"}>
          Download Compact
        </a>
      </header>
      <div className="compare-intro">
        <h1>Clinical font comparison</h1>
        <a href={root + "paired.csv"} download>
          Paired scores
        </a>
        <a href={root + "regressions.csv"} download>
          Regression audit
        </a>
        <a href={root + "numeric-audit.csv"} download>
          Numeric audit
        </a>
        <a href={root + "shared.json"} download>
          Raw results
        </a>
      </div>
      {data ? (
        <Comparison data={data} loading={!failed && data.rows.length === reported.rows.length} failed={failed} />
      ) : (
        <p role="status">Loading readings…</p>
      )}
    </main>
  );
}
