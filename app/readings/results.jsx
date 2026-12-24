import repeats from "../../public/repeats.json";
import reads from "../../public/reads.json";

const root = (process.env.NEXT_PUBLIC_BASE_PATH || "") + "/";
const models = { small: "Qwen 0.8B", large: "Qwen 2B" };
const fonts = {
  hippocratic: "Compact",
  candidate: "Candidate",
  inter: "Inter",
  arial: "Arial",
};
const fallbackName = "Hiragino Sans";
const groups = {
  development: "Development",
  "held-out": "Held out",
  context: "Other evidence",
};
export const conditions = Object.values(reads)
  .find((r) => r.split === "development")
  .views.map((v) => v.label);

function paired(row, view, font, reader, baseline) {
  return (
    Number(view[font][reader] === row.text) -
    Number(view[baseline][reader] === row.text)
  );
}

export function showResult(row, index, filter) {
  if (!filter) return true;
  const data = reads[row.id];
  const view = data.views[index];
  if (!view) return filter === "fallback" && data.split === "fallback";
  if (filter === "alternative")
    return (view.fallback ? ["fallback"] : Object.keys(fonts)).some((font) =>
      Object.keys(models).some((m) => view[font][m] === row.misread),
    );
  if (view.fallback) return filter === "fallback";
  if (filter === "fallback") return false;
  if (filter === "tested") return true;
  if (groups[filter]) return filter === data.split;
  if (filter === "regression" || filter === "gain")
    return Object.keys(models).some(
      (m) =>
        paired(row, view, "candidate", m, "hippocratic") ===
        (filter === "gain" ? 1 : -1),
    );
  return Object.keys(models).some((m) =>
    ["inter", "arial"].some(
      (base) =>
        paired(row, view, "hippocratic", m, base) ===
        (filter === "wins" ? 1 : -1),
    ),
  );
}

function Record({ rows, index, font, reader, baseline }) {
  const scores = rows.map((r) =>
    paired(r, reads[r.id].views[index], font, reader, baseline),
  );
  const wins = scores.filter((s) => s === 1).length,
    losses = scores.filter((s) => s === -1).length;
  return (
    <td>
      <span className="exact">{wins} W</span> ·{" "}
      <span className="miss">{losses} L</span>
    </td>
  );
}

export function Summary({ rows, index, split, onSplit, inspect }) {
  const panel = rows.filter(
    (r) =>
      reads[r.id].split !== "fallback" &&
      (split ? reads[r.id].split === split : r.category === "Reported pair"),
  );
  const reproductions = panel.flatMap((row) =>
    conditions.flatMap((label, i) =>
      showResult(row, i, "alternative")
        ? [
            <button key={row.id + i} onClick={() => inspect(row.id, i)}>
              {row.text} read as {row.misread} · {label}
            </button>,
          ]
        : [],
    ),
  );
  return (
    <div className="reader-summary">
      <div className="reader-head">
        <h2>
          Machine readings <span>{conditions[index]}</span>
        </h2>
        <select
          aria-label="Score panel"
          value={split}
          onChange={(e) => onSplit(e.target.value)}
        >
          <option value="">All reported pairs</option>
          {Object.entries(groups).map(([value, label]) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </select>
      </div>
      <div className="scroll">
        <table>
          <thead>
            <tr>
              <th>Reader</th>
              <th>Typeface</th>
              <th>Exact</th>
              <th>{split === "context" ? "Comparison" : "Reported error"}</th>
              <th>Other misses</th>
              <th>vs Inter</th>
              <th>vs Arial</th>
            </tr>
          </thead>
          <tbody>
            {Object.entries(models).map(([m, label]) =>
              Object.entries(fonts).map(([font, name], i) => {
                const hits = panel.filter(
                  (r) => reads[r.id].views[index][font][m] === r.text,
                ).length;
                const alt = panel.filter(
                  (r) => reads[r.id].views[index][font][m] === r.misread,
                ).length;
                return (
                  <tr key={m + font}>
                    {i === 0 && <th rowSpan={4}>{label}</th>}
                    <th scope="row">{name}</th>
                    <td>
                      {hits}/{panel.length}{" "}
                      <small>
                        {panel.length
                          ? Math.round((hits * 100) / panel.length) + "%"
                          : "—"}
                      </small>
                    </td>
                    <td>{alt}</td>
                    <td>{panel.length - hits - alt}</td>
                    {font === "candidate" || font === "hippocratic" ? (
                      ["inter", "arial"].map((b) => (
                        <Record
                          key={b}
                          rows={panel}
                          font={font}
                          reader={m}
                          baseline={b}
                          index={index}
                        />
                      ))
                    ) : (
                      <td colSpan={2}>
                        <small>Baseline</small>
                      </td>
                    )}
                  </tr>
                );
              }),
            )}
          </tbody>
        </table>
      </div>
      <p className="caveat">
        Each win (W) means only the tested face was exact. Each loss (L) means
        only the baseline was exact. A{" "}
        {split === "context" ? "comparison match" : "reported error"} requires
        the entire alternative string. Other misses include blanks and unrelated
        model output. Scores cover the selected panel before list filters.
        Compact is the released design. Candidate is Contour S3, an experimental
        glyph design. The nine held-out fields were excluded from glyph
        selection.
      </p>
      <div className="examples reproduced">
        <b>
          {split === "context"
            ? "Comparison matches"
            : "Reported errors reproduced"}{" "}
          across all sizes
        </b>
        {reproductions.length ? reproductions : <span>None in this panel</span>}
      </div>
    </div>
  );
}
function Extraction({ row, view, font }) {
  const field = view[font];
  const samples = repeats.filter(
    (s) => s.id === row.id && conditions[s.view] === view.label,
  );
  return (
    <div className="extraction">
      <img
        src={root + "reads/" + field.image}
        alt={
          (fonts[font] || fallbackName) +
          " isolated model field at " +
          view.label
        }
        loading="lazy"
      />
      {Object.entries(models).map(([reader, label]) => {
        const value = field[reader],
          hit = value === row.text,
          alt = value === row.misread;
        return (
          <div className="reading" key={reader}>
            <span>{label}</span>
            <code>{value || "∅"}</code>
            <small className={hit ? "exact" : alt ? "reported" : "miss"}>
              {hit
                ? "Exact"
                : alt
                  ? row.category === "Reported pair"
                    ? "Reported error"
                    : "Comparison"
                  : value
                    ? /quick brown fox|<\/?(think|image)>|(.{2,8})\1{5}/i.test(
                        value,
                      )
                      ? "Unrelated"
                      : "Other miss"
                    : "Blank"}
            </small>
            {!!samples.length && (
              <span className="replicates">
                12 fresh crops ·{" "}
                {
                  samples.filter((s) => s.fields[font][reader] === row.text)
                    .length
                }{" "}
                exact ·{" "}
                {
                  samples.filter((s) => s.fields[font][reader] === row.misread)
                    .length
                }{" "}
                {row.category === "Reported pair"
                  ? "reported errors"
                  : "comparison matches"}
              </span>
            )}
          </div>
        );
      })}
    </div>
  );
}

function Verdict({ row, view, font }) {
  return (
    <div className="verdict">
      {["inter", "arial"].map((base) => (
        <div key={base}>
          <b>vs {fonts[base]}</b>
          {Object.entries(models).map(([m, label]) => {
            const diff = paired(row, view, font, m, base);
            return (
              <span
                key={m}
                className={diff > 0 ? "exact" : diff < 0 ? "miss" : ""}
              >
                {label.slice(5)} {diff > 0 ? "win" : diff < 0 ? "loss" : "tie"}
              </span>
            );
          })}
        </div>
      ))}
    </div>
  );
}

export function resultsFor(row, index) {
  const data = reads[row.id];
  const view = data.views[index];
  if (!view) return { panel: "No diagnostic at this size" };
  if (view.fallback)
    return {
      panel: "Single font only · " + view.label,
      comparisons: (
        <div className="single-reading">
          <small>{fallbackName} · excluded from font comparisons</small>
          <Extraction row={row} view={view} font="fallback" />
        </div>
      ),
    };
  return {
    panel: groups[data.split] + " · " + view.label,
    extraction: (css) => (
      <Extraction
        row={row}
        view={view}
        font={css === "compact" ? "hippocratic" : css}
      />
    ),
    comparisons: (
      <div className="comparison-strip">
        <div>
          <h3>Compact</h3>
          <Verdict row={row} view={view} font="hippocratic" />
        </div>
        <div>
          <h3>Experimental candidate</h3>
          <Verdict row={row} view={view} font="candidate" />
        </div>
        <div>
          <small>Contour S3 · candidate</small>
          <div className="candidate-sample">{row.text}</div>
          <Extraction row={row} view={view} font="candidate" />
        </div>
      </div>
    ),
  };
}
