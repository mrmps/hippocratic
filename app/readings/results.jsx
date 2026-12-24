import repeats from "../../public/repeats.json";
import reads from "../../public/reads.json";
import { Badge } from "../generated/base/badge";
import { Button } from "../generated/base/button";
import {
  Table,
  TableHeader,
  TableHead,
  TableRow,
  TableCell,
  TableBody,
} from "../generated/base/table";
import { Choice } from "../choice";
const root = (process.env.NEXT_PUBLIC_BASE_PATH || "") + "/";
const models = { small: "Qwen 0.8B", large: "Qwen 2B" };
const fonts = {
  hippocratic: "Compact",
  candidate: "Contour S3",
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
    <TableCell>
      <span className="exact">{wins} won</span> ·{" "}
      <span className="miss">{losses} lost</span>
    </TableCell>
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
            <Button
              size="sm"
              variant="outline"
              key={row.id + i}
              onClick={() => inspect(row.id, i)}
            >
              {row.text} read as {row.misread} · {label}
            </Button>,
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
        <Choice
          label="Score panel"
          value={split}
          onChange={onSplit}
          options={[["", "All reported pairs"], ...Object.entries(groups)]}
        />
      </div>
      <Table
        aria-label="Transcription results"
        containerProps={{ className: "score-table" }}
      >
        <TableHeader>
          <TableRow>
            {[
              "Reader",
              "Typeface",
              "Exact reads",
              split === "context" ? "Comparison" : "Reported error",
              "Other misses",
              "vs Inter",
              "vs Arial",
            ].map((t) => (
              <TableHead key={t}>{t}</TableHead>
            ))}
          </TableRow>
        </TableHeader>
        <TableBody>
          {Object.entries(models).map(([m, label]) =>
            Object.entries(fonts).map(([font, name], i) => {
              const hits = panel.filter(
                (r) => reads[r.id].views[index][font][m] === r.text,
              ).length;
              const alt = panel.filter(
                (r) => reads[r.id].views[index][font][m] === r.misread,
              ).length;
              const ratio = Math.round((hits * 100) / panel.length);
              return (
                <TableRow key={m + font}>
                  {i === 0 && (
                    <TableHead rowSpan={4} scope="rowgroup">
                      {label}
                    </TableHead>
                  )}
                  <TableHead scope="row">{name}</TableHead>
                  <TableCell>
                    <div className="result-count">
                      <b>
                        {hits}/{panel.length}
                      </b>
                      <meter
                        value={hits}
                        max={panel.length}
                        aria-label="Accuracy"
                      />
                      <span>{ratio}%</span>
                    </div>
                  </TableCell>
                  <TableCell>
                    {alt ? <Badge variant="destructive">{alt}</Badge> : 0}
                  </TableCell>
                  <TableCell>{panel.length - hits - alt}</TableCell>
                  {i < 2 ? (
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
                    <TableCell colSpan={2}>Baseline</TableCell>
                  )}
                </TableRow>
              );
            }),
          )}
        </TableBody>
      </Table>
      <p className="caveat">
        Each win means only the tested face was exact. Each loss means only the
        baseline was exact. A{" "}
        {split === "context" ? "comparison match" : "reported error"} requires
        the entire alternative string. Other misses include blanks and unrelated
        model output. Scores cover the selected panel before list filters.
        Compact is the released design. Contour S3 is an experimental glyph
        design. The nine held-out fields were excluded from glyph selection.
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
      <div className="crop-label">Model input · {view.label}</div>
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

            <Badge variant={hit ? "success" : alt ? "destructive" : "warning"}>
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
            </Badge>
            <code>{value || "∅"}</code>
            {(font === "candidate" || font === "hippocratic") && (
              <div className="verdict">
                {["inter", "arial"].map((b) => {
                  const d = paired(row, view, font, reader, b);
                  return (
                    <span
                      key={b}
                      className={d > 0 ? "exact" : d < 0 ? "miss" : ""}
                    >
                      {d > 0 ? "Win" : d < 0 ? "Loss" : "Tie"} vs {fonts[b]}
                    </span>
                  );
                })}
              </div>
            )}
            {!!samples.length && (
              <span className="replicates">
                Repeat crops ·{" "}
                {
                  samples.filter((s) => s.fields[font][reader] === row.text)
                    .length
                }
                /{samples.length} exact ·{" "}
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

export function resultsFor(row, index) {
  const data = reads[row.id],
    view = data.views[index];
  return {
    single: !!view.fallback,
    panel:
      (view.fallback ? "Single font · unscored" : groups[data.split]) +
      " · " +
      view.label,
    faces: view.fallback
      ? [["fallback", fallbackName]]
      : [
          ["compact", "Hippocratic Compact"],
          ["candidate", "Contour S3"],
          ["inter", "Inter"],
          ["arial", "Arial"],
        ],
    extraction: (css) => (
      <Extraction
        row={row}
        view={view}
        font={css === "compact" ? "hippocratic" : css}
      />
    ),
  };
}
