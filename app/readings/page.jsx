"use client";
import { useState } from "react";
import Report from "../report";
import rows from "../../public/readings.json";
import "../physicians/reports.css";
import { Button } from "../generated/base/button";
import { Input } from "../generated/base/input";
import { Choice } from "../choice";
import { conditions, resultsFor, showResult, Summary } from "./results";
import "./results.css";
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

export default function Readings() {
  const [index, setIndex] = useState(5);
  const [split, setSplit] = useState("");
  const [filter, setFilter] = useState("");
  const [q, search] = useState(""),
    [role, setRole] = useState(""),
    [type, setType] = useState(""),
    [fresh, setFresh] = useState(false);
  function clearList() {
    search("");
    setRole("");
    setType("");
    setFresh(false);
    setFilter("");
  }
  function inspect(id, i) {
    clearList();
    setIndex(i);
    requestAnimationFrame(() => document.getElementById(id)?.scrollIntoView());
  }
  const matches = rows.filter(
    (r) =>
      showResult(r, index, filter) &&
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
      <style>{`@font-face{font-family:Contour;src:url("${root}contour/400.ttf") format("truetype");font-display:swap}`}</style>
      <header>
        <a className="brand" href={root}>
          Hippocratic
        </a>
        <nav>
          <a className="decimal-link" href={root}>
            Compare all fonts
          </a>
          <a href={root + "decimals/"}>Decimal study</a>
          <a href={root + "physicians/"}>Physician reports</a>
          <a href={root + "library/"}>Library</a>
          <a href={root + "readings.json"} download>
            Data
          </a>
        </nav>
      </header>
      <h1>Clinical reading results</h1>
      <p className="deck">
        Both models read all 21 comparable reported fields correctly in every
        font at 10–16px. Under heavier blur at 7–8px, two documented errors
        appeared. The Contour S3 candidate also introduced a new error, reading
        60mg as 80mg.
      </p>
      <Summary
        rows={rows}
        index={index}
        split={split}
        onSplit={setSplit}
        inspect={inspect}
      />
      <div className="toolsMD">
        <Choice
          label="Rendering size"
          value={String(index)}
          onChange={(v) => setIndex(Number(v))}
          options={conditions.map((label, i) => [String(i), label])}
        />
        <Choice
          label="Machine result"
          value={filter}
          onChange={setFilter}
          options={[
            ["", "All outcomes"],
            ["alternative", "Alternative matched"],
            ["wins", "Compact wins"],
            ["losses", "Compact losses"],
            ["regression", "Contour worse than Compact"],
            ["gain", "Contour better than Compact"],
            ["tested", "Compared fonts"],
            ["development", "Development"],
            ["held-out", "Held out"],
            ["context", "Other evidence"],
            ["fallback", "Single font only"],
          ]}
        />
        <Choice
          label="Profession"
          value={role}
          onChange={setRole}
          options={[
            ["", "All professions"],
            ...[...new Set(rows.map((r) => r.team))].sort().map((t) => [t, t]),
          ]}
        />
        <Choice
          label="Evidence"
          value={type}
          onChange={setType}
          options={[["", "All evidence"], ...sections.map(([t]) => [t, t])]}
        />
        <div className="filter-choice">
          <span>Search</span>
          <Input
            type="search"
            aria-label="Search readings"
            placeholder="Drug, value, source"
            value={q}
            onChange={(e) => search(e.target.value)}
          />
        </div>
        <label>
          <input
            type="checkbox"
            checked={fresh}
            onChange={(e) => setFresh(e.target.checked)}
          />
          New only
        </label>
        <Button
          variant="outline"
          onClick={() => {
            clearList();
            setSplit("");
            setIndex(5);
          }}
        >
          Reset
        </Button>
        <b aria-live="polite">
          {matches.length} of {rows.length}
        </b>
      </div>
      <p className="caveat methods">
        The 117 cases include 28 reported pairs, 11 interpretations and 78 cases
        with uncertain formats. Orange boxes mark fields in simulated settings.
        Models read the isolated images below each scene, enlarged here for
        inspection. The line break case tests L alone. The 8px and 7px views are
        synthetic stress tests with no claim about original viewing conditions.
        Fields outside shared font coverage use Hiragino Sans. Live scenes may
        use fallback fonts. Machine accuracy cannot establish clinical benefit.{" "}
        <a href={root + "reads.json"} download>
          Model outputs
        </a>{" "}
        ·{" "}
        <a href={root + "repeats.json"} download>
          Repeat runs
        </a>{" "}
        ·{" "}
        <a href={root + "selection.json"} download>
          Glyph search
        </a>
      </p>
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
                <Report key={r.id} row={r} results={resultsFor(r, index)} />
              ))}
            </div>
          )
        );
      })}
      {!matches.length && <p>No readings match those filters.</p>}
    </main>
  );
}
