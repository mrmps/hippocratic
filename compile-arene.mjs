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
