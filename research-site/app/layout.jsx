import "./arene/theme.css";
import "./style.css";
import "./generated/arene.css";

export const metadata = {
  title: "Hippocratic · Clinical typography research",
  description:
    "An experimental typeface for clinical text. Compare glyphs and inspect machine reading results.",
};
const prefix = process.env.NEXT_PUBLIC_BASE_PATH || "";
const faces = [
  ["Compact", "compact/Research"],
  ["Research", "Research"],
  ["Inter", "Inter"],
]
  .flatMap(([family, file]) =>
    [400, 700].map(
      (weight) =>
        `@font-face{font-family:${family};src:url("${prefix}/${file}-${weight}.woff2");font-weight:${weight};font-display:swap}`,
    ),
  )
  .join("\n");
export default function Layout({ children }) {
  return (
    <html lang="en" className="light">
      <head>
        <style>{faces}</style>
      </head>
      <body>{children}</body>
    </html>
  );
}
