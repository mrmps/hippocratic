"use client";
import crops from "../generated/decimal.json";
import { useState } from "react";
import { Badge } from "../generated/base/badge";
import { Button } from "../generated/base/button";
import { Input } from "../generated/base/input";
import {
  Table,
  TableHeader,
  TableHead,
  TableRow,
  TableCell,
  TableBody,
} from "../generated/base/table";
import { Choice } from "../choice";
import { trials, fixed, proxyCount } from "../../public/decimals.json";
import "./study.css";

const root = (process.env.NEXT_PUBLIC_BASE_PATH || "") + "/";
const baseFonts = {
  candidate: "Decimal",
  compact: "Compact",
  inter: "Inter",
  arial: "Arial",
};
const names = Object.keys(baseFonts);
const models = ["small", "large"];
const panels = [
  ["validate", "Inset · 48 new strings"],
  ["inset-repeat", "Inset · 3 repeated failures"],
  ["inset-legacy", "Inset · 21 prior cases"],
  ["inset-fresh", "Inset · first 48 (reuse)"],
  ["confirm", "Pair · 48 new strings"],
  ["pair-repeat", "Pair · 3 repeated failures"],
  ["pair-legacy", "Pair · 21 prior cases"],
  ["pair-fresh", "Pair · first 48 (reuse)"],
  ["fresh", "Decimal · 48 new strings"],
  ["repeat", "Decimal · 3 repeated failures"],
  ["legacy", "Decimal · 21 prior cases"],
];
const paired = (r, f, m) =>
  Number(r.candidate[m] === r.text) - Number(r[f][m] === r.text);
function offTarget(r, value) {
  return (
    value !== r.text &&
    value !== r.alternative &&
    (!value ||
      (/\d/.test(r.text) && !/\d/.test(value)) ||
      /[<>\n]/.test(value) ||
      value.length > r.text.length + 12)
  );
}
function Score({ rows, fonts }) {
  return (
    <Table className="scoregrid">
      <TableHeader>
        <TableRow>
          {[
            "Typeface",
            "0.8B exact",
            "2B exact",
            fonts.candidate + " wins",
            fonts.candidate + " losses",
            "Ties",
            "Swaps",
            "Flagged",
          ].map((s) => (
            <TableHead key={s}>{s}</TableHead>
          ))}
        </TableRow>
      </TableHeader>
      <TableBody>
        {names.map((f) => {
          const pairs = rows.flatMap((r) => models.map((m) => paired(r, f, m)));
          return (
            <TableRow key={f}>
              <TableCell>
                <strong>{fonts[f]}</strong>
              </TableCell>
              {models.map((m) => (
                <TableCell key={m}>
                  {rows.filter((r) => r[f][m] === r.text).length} /{" "}
                  {rows.length}
                </TableCell>
              ))}
              {[1, -1, 0].map((n) => (
                <TableCell key={n}>
                  {f === "candidate" ? (
                    "—"
                  ) : (
                    <span className={n === 1 ? "won" : n === -1 ? "lost" : ""}>
                      {pairs.filter((x) => x === n).length}
                    </span>
                  )}
                </TableCell>
              ))}
              <TableCell>
                {rows.reduce(
                  (total, r) =>
                    total +
                    models.filter(
                      (m) => r.alternative && r[f][m] === r.alternative,
                    ).length,
                  0,
                )}
              </TableCell>
              <TableCell>
                {rows.reduce(
                  (n, r) =>
                    n + models.filter((m) => offTarget(r, r[f][m])).length,
                  0,
                )}
              </TableCell>
            </TableRow>
          );
        })}
      </TableBody>
    </Table>
  );
}
function Proof({ r, f, fonts }) {
  const data = r[f];
  return (
    <TableCell>
      <div
        className="dc-spec"
        style={{
          fontFamily: fonts[f] + ", sans-serif",
          fontWeight: r.size === 11 ? 700 : 400,
        }}
      >
        {r.text}
      </div>
      <img
        loading="lazy"
        alt={fonts[f] + " input"}
        src={crops[data.crop + ".png"]}
      />
      {models.map((m, i) => {
        const good = data[m] === r.text;
        return (
          <div key={m} className="prediction">
            <small>{i ? "2B" : "0.8B"}</small>
            <code>{data[m] || "∅"}</code>
            <Badge variant={good ? "success" : "warning"}>
              {good
                ? "Exact"
                : data[m] === r.alternative
                  ? "Swap"
                  : offTarget(r, data[m])
                    ? "Flagged"
                    : "Miss"}
            </Badge>
          </div>
        );
      })}
    </TableCell>
  );
}
function Gaps() {
  return (
    <div className="gapgrid">
      {[
        ["hippocratic", 7],
        ["arial", -7],
      ].map(([font, delta]) => (
        <div key={font}>
          <h3>{font === "arial" ? "Arial · closer" : "Compact · wider"}</h3>
          <div className="examples-dc">
            {[0, delta].map((d) => {
              const items = fixed.filter((x) => x.font === font && x.gap === d);
              return (
                <div key={d}>
                  <img
                    alt="1.8 under blur"
                    src={crops[items[0].crop + ".png"]}
                  />
                  <b>{d ? "Adjusted" : "Original"}</b>
                  {models.map((m, i) => (
                    <div key={m}>
                      {i ? "2B" : "0.8B"}{" "}
                      <strong>
                        {items.filter((x) => x[m] === "1.8").length} /{" "}
                        {items.length}
                      </strong>
                    </div>
                  ))}
                </div>
              );
            })}
          </div>
        </div>
      ))}
    </div>
  );
}
export default function Decimals() {
  const [panel, setPanel] = useState("fresh"),
    [comparison, setComparison] = useState("arial"),
    [result, setResult] = useState("all"),
    [query, setQuery] = useState(""),
    [size, setSize] = useState("all");
  const pair = panel === "confirm" || panel.startsWith("pair-");
  const inset = panel === "validate" || panel.startsWith("inset-");
  const kind = panel.replace(/^(pair|inset)-/, "");
  const filePrefix = inset ? "inset-" : pair ? "pair-" : "";
  const name = inset ? "Inset" : pair ? "Pair" : "Decimal";
  const fonts = { ...baseFonts, candidate: name };
  const group = trials
    .filter((r) => r.kind === kind)
    .map((r) =>
      inset
        ? { ...r, candidate: r.inset }
        : pair
          ? { ...r, candidate: r.pair }
          : r,
    );
  const rows = group.filter(
    (r) =>
      (size === "all" || r.size === Number(size)) &&
      r.text.toLowerCase().includes(query.toLowerCase()),
  );
  const visible = rows.filter(
    (r) =>
      result === "all" ||
      models.some((m) => paired(r, comparison, m) === Number(result)),
  );
  return (
    <main className="dc">
      <style>
        {[400, 700]
          .map(
            (w) =>
              `@font-face{font-family:Decimal;src:url("${root}decimal/${w}.ttf");font-weight:${w}}@font-face{font-family:Pair;src:url("${root}decimal/pair-${w}.ttf");font-weight:${w}}@font-face{font-family:Inset;src:url("${root}decimal/inset-${w}.ttf");font-weight:${w}}`,
          )
          .join("")}
      </style>
      <header>
        <a className="brand" href={root}>
          Hippocratic
        </a>
        <nav>
          <a href={root}>Compare all fonts</a>
          <a href={root + "readings/"}>Clinical cases</a>
          <a href={root + "decimals.json"}>Raw results</a>
        </nav>
      </header>
      <h1>When 1.8 looks like 18</h1>
      <p>
        Compact already has a larger dot than Arial. To test spacing, we moved
        only the 1 by about 0.77 pixels at 7px. Each pair shares the same blur,
        noise and placement of the decimal and 8. Counts show exact reads across
        48 offsets per model.
      </p>
      <Gaps />
      <h2>Three ways to separate the digits</h2>
      <p>
        We screened {proxyCount} designs. The finalist, Decimal, adds a foot to
        the 1 and more space around the 1 and period. It also introduced errors
        on unrelated fields. Pair uses the footed 1 only before a period,
        including sentence endings. Inset shortens the flag on the 1 before a
        period and preserves the original width. Both require contextual
        alternates. Compact is the current research font. These are two sizes of
        Qwen3.5 reading isolated crops. Human performance is unknown.
      </p>
      <div className="dc-specimens">
        {["Decimal", "Pair", "Inset", "Compact", "Inter", "Arial"].map((f) => (
          <div key={f}>
            {f}
            <span style={{ fontFamily: f + ", sans-serif" }}>1.8</span>
          </div>
        ))}
      </div>
      <div className="dc-tools">
        <Choice
          label="Test set"
          value={panel}
          onChange={(v) => {
            setPanel(v);
            setSize("all");
            setQuery("");
            setResult("all");
          }}
          options={panels}
        />
        <Choice
          label="Text size"
          value={size}
          onChange={setSize}
          options={[
            ["all", "All sizes"],
            ...[...new Set(group.map((r) => r.size))].map((n) => [
              String(n),
              n + "px" + (n === 11 ? " bold" : ""),
            ]),
          ]}
        />
        <label>
          Ground truth
          <Input
            type="search"
            value={query}
            placeholder="Find a value"
            onChange={(e) => setQuery(e.target.value)}
          />
        </label>
      </div>
      <p>
        {kind === "validate"
          ? "A third set of 48 unseen synthetic strings, including 12 with a 1 before a period. The benchmark applies the alternate explicitly. The other 36 fields reuse Compact."
          : panel === "inset-fresh"
            ? "Development data for Inset. The first panel was already visible before this design was selected."
            : kind === "confirm"
              ? "A second set of 48 unseen synthetic strings. Twelve contain a 1 before a period. Each was rendered at 12, 8 and 7px. The benchmark applies the alternate explicitly. The other 36 fields reuse Compact."
              : panel === "pair-fresh"
                ? "These 48 strings informed the design of Pair. They cannot establish generalization for Pair."
                : kind === "fresh"
                  ? "Synthetic strings withheld during selection. Each has three views, including two stress sizes. Leading dots deliberately reproduce risky notation."
                  : kind === "repeat"
                    ? "Each of three familiar fields appears at 32 new offsets. These measure sensitivity to rendering."
                    : "These earlier incident fields include examples used during development. Each appears at six sizes."}
      </p>
      <p className="dc-verdict" aria-live="polite">
        {rows.length ? (
          <>
            <strong>
              {name} read{" "}
              {rows.reduce(
                (n, r) =>
                  n + models.filter((m) => r.candidate[m] === r.text).length,
                0,
              )}{" "}
              of {rows.length * 2} correctly.
            </strong>{" "}
            Compared with Compact, it gained{" "}
            {rows.reduce(
              (n, r) =>
                n + models.filter((m) => paired(r, "compact", m) > 0).length,
              0,
            )}{" "}
            exact reads and lost{" "}
            {rows.reduce(
              (n, r) =>
                n + models.filter((m) => paired(r, "compact", m) < 0).length,
              0,
            )}
            .
          </>
        ) : (
          "No matching fields."
        )}
      </p>
      <Score rows={rows} fonts={fonts} />
      <p>
        A win means only {name} read the field exactly. A loss means only the
        comparison font did. Ties include shared errors. Counts combine both
        models for each pair. Swaps count exact matches to the alternative in
        that font.
      </p>
      <h2>Inspect the readings</h2>
      <p>
        On narrow screens, scroll sideways to compare the four fonts. The top
        line is live type. The image below is the enlarged source crop before
        model resizing. Arial previews depend on your device. A swap matches the
        listed alternative exactly. Other misses include spacing, case and
        unrelated answers. We flag other misses if the answer is empty, lacks
        digits for a numeric field, contains angle brackets or a line break, or
        exceeds the expected length by more than 12 characters. Flagged replies
        still count as misses.
      </p>
      <div className="dc-tools">
        <Choice
          label={"Compare " + name + " with"}
          options={names.slice(1).map((f) => [f, fonts[f]])}
          value={comparison}
          onChange={setComparison}
        />
        <Choice
          label="Show rows"
          options={[
            ["all", "All outcomes"],
            ["1", fonts.candidate + " wins"],
            ["-1", fonts.candidate + " losses"],
          ]}
          value={result}
          onChange={setResult}
        />
        <Button
          variant="outline"
          onClick={() => {
            setQuery("");
            setSize("all");
            setResult("all");
          }}
        >
          Reset filters
        </Button>
        <strong aria-live="polite">
          {visible.length} of {group.length} views
        </strong>
      </div>
      <Table className="dc-list" containerProps={{ className: "dc-scroll" }}>
        <TableHeader>
          <TableRow>
            <TableHead>Ground truth</TableHead>
            {names.map((f) => (
              <TableHead key={f}>{fonts[f]}</TableHead>
            ))}
          </TableRow>
        </TableHeader>
        <TableBody>
          {visible.map((r) => (
            <TableRow key={r.seed + "-" + r.size}>
              <TableCell>
                <strong>{r.text}</strong>
                <span>
                  {r.size}px{r.size === 11 ? " bold" : ""} · {r.group}
                </span>
                {r.alternative && (
                  <span>
                    Alternative <b>{r.alternative}</b>
                  </span>
                )}
                {r.source && <a href={r.source}>Source</a>}
                {models.map((m, i) => {
                  const d = paired(r, comparison, m);
                  return (
                    d !== 0 && (
                      <span key={m} className={d > 0 ? "won" : "lost"}>
                        {i ? "2B" : "0.8B"} {d > 0 ? "win" : "loss"} vs{" "}
                        {fonts[comparison]}
                      </span>
                    )
                  );
                })}
              </TableCell>
              {names.map((f) => (
                <Proof key={f} r={r} f={f} fonts={fonts} />
              ))}
            </TableRow>
          ))}
        </TableBody>
      </Table>
      {!visible.length && (
        <p>No matching views. Reset filters to restore this panel.</p>
      )}
      <p>
        <a href={root + "decimals.json"}>All outputs and search rankings</a> ·{" "}
        <a href={root + "decimal/" + filePrefix + "400.ttf"}>{name} regular</a>{" "}
        · <a href={root + "decimal/" + filePrefix + "700.ttf"}>Bold</a> ·{" "}
        <a href={root + "decimal/OFL.txt"}>License</a>
      </p>
    </main>
  );
}
