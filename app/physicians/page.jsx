"use client";
import Report from "../report";
import { useState } from "react";
import rows from "../../public/physicians.json";
import "./reports.css";
const root = (process.env.NEXT_PUBLIC_BASE_PATH || "") + "/";
const groups = {
  Misreading: "Documented misreadings",
  "Partial reading or omission": "Partial readings and omissions",
  "Reference interpretation": "Reference interpretation",
};
export default function Physicians() {
  const [q, setQ] = useState("");
  const [type, setType] = useState("");
  const matches = rows.filter(
    (r) =>
      (!type || r.category === type) &&
      [r.text, r.misread, r.medium, r.setting, r.role, r.note, r.locator]
        .join(" ")
        .toLowerCase()
        .includes(q.trim().toLowerCase()),
  );
  return (
    <main className="reports">
      <header>
        <a className="brand" href={root}>
          Hippocratic
        </a>
        <nav>
          <a href={root}>Font trial</a>
          <a href={root + "library/"}>Case library</a>
          <a href={root + "physicians.json"} download>
            Data
          </a>
        </nav>
      </header>
      <h1>What physicians read</h1>
      <p className="deck">
        {rows.filter((r) => r.categoryGroup === "Misreading").length} documented
        misreadings, including{" "}
        {rows.filter((r) => r.category === "Reported pair").length} with both a
        reported field and reading. Other sections cover omissions and
        interpretation errors. The source notes distinguish reported details
        from reconstructions.
      </p>
      <p className="caveat">
        <b>Illustrative reconstructions.</b> The orange box marks the field to
        inspect. Layouts, surrounding labels and typefaces are simulated. Arial
        uses a local fallback when unavailable. Japanese characters use system
        fonts. These incidents cannot tell us whether changing a font would have
        prevented an error.
      </p>
      <div className="toolsMD">
        <input
          type="search"
          aria-label="Search physician reports"
          placeholder="Try insulin, monitor or 84%"
          value={q}
          onChange={(e) => setQ(e.target.value)}
        />
        <select
          aria-label="Reading evidence"
          value={type}
          onChange={(e) => setType(e.target.value)}
        >
          <option value="">All evidence types</option>
          {[...new Set(rows.map((r) => r.category))].map((t) => (
            <option key={t}>{t}</option>
          ))}
        </select>
        <button
          onClick={() => {
            setQ("");
            setType("");
          }}
        >
          Reset
        </button>
        <b aria-live="polite">
          {matches.length} of {rows.length}
        </b>
      </div>
      {Object.entries(groups).map(([title, label]) => {
        const part = matches.filter((r) => r.categoryGroup === title);
        return (
          part.length > 0 && (
            <div key={title}>
              <h2>
                {label} <span>{part.length}</span>
              </h2>
              {part.map((r) => (
                <Report key={r.id} row={r} />
              ))}
            </div>
          )
        );
      })}
      {!matches.length && <p>No reports match those filters.</p>}
      <p className="caveat">
        This collection is separate from the frozen machine benchmark.{" "}
        {rows.filter((r) => r.previous).length} reports also appear in the
        original case library. We count each incident once. A source document
        can describe multiple incidents.
      </p>
    </main>
  );
}
