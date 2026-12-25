"use client";
import { useState } from "react";
import rows from "../../public/library.json";
import "./library.css";
const root = (process.env.NEXT_PUBLIC_BASE_PATH || "") + "/";
export default function Library() {
  const [q, search] = useState("");
  const [role, filter] = useState(false);
  const [kind, choose] = useState("");
  const list = rows.filter(
    (r) =>
      (!role || r.physician) &&
      (!kind || r.kind === kind) &&
      [r.text, r.misread, r.note, r.setting, r.role, r.group, r.source]
        .join(" ")
        .toLowerCase()
        .includes(q.trim().toLowerCase()),
  );
  return (
    <main className="library">
      <header>
        <a className="brand" href={root}>
          Hippocratic
        </a>
        <nav>
          <a href={root + "compact-study/"}>Compact trial</a>
          <a href={root + "original/"}>Original trial</a>
          <a href={root + "library.json"} download>
            Download JSON
          </a>
        </nav>
      </header>
      <h1>Clinical reading cases</h1>
      <p>
        <a
          style={{ color: "var(--accent)", textDecoration: "underline" }}
          href={root + "readings/"}
        >
          Compare reported misreadings across clinical professions
        </a>
      </p>
      <p>
        The original collection contains 195 text comparisons from 149 source
        links. The trials reuse 40 reconstructions. The rest include earlier
        comparisons, handwritten orders, reading studies and cases where someone
        saw the text but interpreted it differently.
      </p>
      <p>
        Each pair shows the intended text and a possible or reported reading.
        Some strings were reconstructed. An account alone cannot establish that
        the typeface caused the error. These examples are for research only.
      </p>
      <div className="tools">
        <input
          type="search"
          placeholder="Search text, setting or role"
          aria-label="Search cases"
          value={q}
          onChange={(e) => search(e.target.value)}
        />
        <select
          aria-label="Evidence type"
          value={kind}
          onChange={(e) => choose(e.target.value)}
        >
          <option value="">All evidence types</option>
          {[...new Set(rows.map((r) => r.kind))].sort().map((k) => (
            <option key={k}>{k}</option>
          ))}
        </select>
        <label>
          <input
            type="checkbox"
            checked={role}
            onChange={(e) => filter(e.target.checked)}
          />
          Physician involved
        </label>
        <button
          onClick={() => {
            filter(false);
            search("");
            choose("");
          }}
        >
          Reset
        </button>
        <b aria-live="polite">{list.length} pairs</b>
      </div>
      {role && (
        <p>
          Includes surgeons, fellows, trainees and two mixed-profession reading
          exercises. Unspecified readers are excluded.
        </p>
      )}
      {list.map((r) => (
        <section className="pair" key={r.source + r.text + r.misread}>
          <div>
            <small>Intended text</small>
            <strong>{r.text}</strong>
          </div>
          <div>
            <small>Alternative reading</small>
            <strong>{r.misread}</strong>
          </div>
          <div>
            <h2>{r.setting}</h2>
            <small>
              {r.role} · {r.kind}
            </small>
            <p>{r.note}</p>
            <a href={r.source}>
              Source · {new URL(r.source).hostname.replace(/^www\./, "")}
            </a>
            {r.group === "Trial reconstruction" && (
              <>
                {" "}
                ·{" "}
                <a href={root + "compact-study/?q=" + encodeURIComponent(r.text) + "#cases"}>
                  Compare the fonts
                </a>
              </>
            )}
          </div>
        </section>
      ))}
    </main>
  );
}
