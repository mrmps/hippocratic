// Vendored Arene from arc1hq/arene@3072375 with relative imports.
import { transformFileSync } from "@babel/core";
import stylex from "@stylexjs/babel-plugin";
import { mkdirSync, readdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname } from "node:path";

const rules = [];
for (const file of readdirSync("arene", { recursive: true }).sort()) {
  if (!/\.tsx?$/.test(file)) continue;
  const output = "app/generated/" + file.replace(/\.tsx?$/, ".js");
  const { code, metadata } = transformFileSync("arene/" + file, {
    babelrc: false,
    configFile: false,
    presets: ["@babel/preset-typescript"],
    plugins: [
      [
        stylex,
        {
          dev: false,
          runtimeInjection: false,
          unstable_moduleResolution: {
            type: "commonJS",
            rootDir: process.cwd(),
          },
        },
      ],
    ],
  });
  mkdirSync(dirname(output), { recursive: true });
  writeFileSync(output, code);
  rules.push(...(metadata.stylex || []));
}
writeFileSync("app/generated/arene.css", stylex.processStylexRules(rules));

// Keep each gallery's image requests bounded even when every row is visible.
for (const folder of ["reads", "decimal", "inputs", "compact/inputs"]) {
  const crops = {};
  for (const file of readdirSync("public/" + folder)) {
    if (!file.endsWith(".png")) continue;
    crops[file] =
      "data:image/png;base64," +
      readFileSync("public/" + folder + "/" + file, "base64");
  }
  writeFileSync(
    "app/generated/" + folder.replace("/", "-") + ".json",
    JSON.stringify(crops),
  );
}

// Ship reported examples with the page so the full archive never blocks review.
const study = JSON.parse(readFileSync("public/shared.json", "utf8"));
const rows = study.rows.filter((row) => row.kind === "prior");
const images = {};
const replayed = {};
for (const row of rows) {
  for (const [font, result] of Object.entries(row.results)) {
    images[result.crop] = study.images[result.crop];
    for (const model of ["small", "large"]) {
      const key = [row.seed, font, model].join("/");
      replayed[key] = study.replayed[key];
    }
  }
}
const stats = {};
for (const line of readFileSync("public/paired.csv", "utf8").trim().split("\n")) {
  const [panel, font, , baseline, total, correct, , won, lost] = line.split(",");
  if (panel !== "holdout" || baseline !== "compact") continue;
  const score = (stats[font] ??= { total: 0, correct: 0, Win: 0, Loss: 0 });
  score.total += Number(total);
  score.correct += Number(correct);
  score.Win += Number(won);
  score.Loss += Number(lost);
}
writeFileSync(
  "app/generated/reported.json",
  JSON.stringify({ rows, images, replayed, fonts: study.fonts, stats }),
);
