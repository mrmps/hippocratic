"use client";
import { useState } from "react";
import Report from "../report";
import rows from "../../public/readings.json";
import "../physicians/reports.css";
const root = (process.env.NEXT_PUBLIC_BASE_PATH || "") + "/";
const sections = [
  [
    "Reported pair",
    "Printed and digital text",
    "Both readings are documented. Spacing, capitalization and units may be standardized.",
  ],
  [
    "Reported values",
    "Reported values and interpretations",
    "The source describes both values or meanings. The exact wording, the surface or how the reader arrived at the second value is less certain.",
  ],
  [
    "Format uncertain",
    "Original format unknown",
    "These accounts include fax copies and prescription records. Some originals may be handwritten. Where the reader’s words are unknown, the comparison shows the product picked or entered after the reported misreading. These illustrations are excluded from the print and screen count.",
  ],
];
const direct = rows.filter((r) => r.category === "Reported pair");
const incidents = (rs) => new Set(rs.map((r) => r.incident)).size;
export default function Readings() {
  const [q, search] = useState(""),
    [role, setRole] = useState(""),
    [type, setType] = useState(""),
    [fresh, setFresh] = useState(false);
  const matches = rows.filter(
    (r) =>
      (!role || r.team === role) &&
      (!type || r.category === type) &&
      (!fresh || !r.previous) &&
      [
        r.setting,
        r.text,
        r.misread,
        r.medium,
        r.role,
        r.note,
        r.locator,
        r.team,
      ]
        .join(" ")
        .toLowerCase()
        .includes(q.trim().toLowerCase()),
  );
  return (
    <main className="reports readings">
      <header>
        <a className="brand" href={root}>
          Hippocratic
        </a>
        <nav>
          <a href={root + "physicians/"}>Physician reports</a>
          <a href={root + "library/"}>Library</a>
          <a href={root + "readings.json"} download>
            Data
          </a>
        </nav>
      </header>
      <h1>What clinicians read</h1>
      <p className="deck">
        {direct.length} pairs from {incidents(direct)} incidents on labels,
        screens and printed records. {direct.filter((r) => !r.previous).length}{" "}
        pairs are new to this collection. Another {rows.length - direct.length}{" "}
        pairs have less certain wording or format.
      </p>
      <p className="caveat">
        Orange boxes mark the field in each illustration. Arial may fall back
        locally. Japanese and unsupported glyphs use system fonts. These reports
        cannot establish a font effect and are outside the machine benchmark.
      </p>
      <div className="toolsMD">
        <input
          type="search"
          aria-label="Search readings"
          placeholder="Search a drug, value or source"
          value={q}
          onChange={(e) => search(e.target.value)}
        />
        <select
          aria-label="Profession"
          value={role}
          onChange={(e) => setRole(e.target.value)}
        >
          <option value="">All professions</option>
          {[...new Set(rows.map((r) => r.team))].sort().map((t) => (
            <option key={t}>{t}</option>
          ))}
        </select>
        <select
          aria-label="Evidence"
          value={type}
          onChange={(e) => setType(e.target.value)}
        >
          <option value="">All evidence</option>
          {sections.map(([t]) => (
            <option key={t}>{t}</option>
          ))}
        </select>
        <label>
          <input
            type="checkbox"
            checked={fresh}
            onChange={(e) => setFresh(e.target.checked)}
          />
          New only
        </label>
        <button
          onClick={() => {
            search("");
            setRole("");
            setType("");
            setFresh(false);
          }}
        >
          Reset
        </button>
        <b aria-live="polite">
          {matches.length} of {rows.length}
        </b>
      </div>
      {sections.map(([key, title, note]) => {
        const group = matches.filter((r) => r.category === key);
        return (
          group.length > 0 && (
            <div key={key}>
              <h2>
                {title} <span>{group.length}</span>
              </h2>
              <p className="caveat">{note}</p>
              {group.map((r) => (
                <Report key={r.id} row={r} />
              ))}
            </div>
          )
        );
      })}
      {!matches.length && <p>No readings match those filters.</p>}
    </main>
  );
}
