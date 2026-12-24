// Vendored Arene from arc1hq/arene@3072375 with relative imports.
import { transformFileSync } from "@babel/core";
import stylex from "@stylexjs/babel-plugin";
import { mkdirSync, readdirSync, writeFileSync } from "node:fs";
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
