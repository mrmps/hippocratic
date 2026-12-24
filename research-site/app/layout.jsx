import "./arene/theme.css";
import "./style.css";

export const metadata = {
  title: "Hippocratic · Clinical typography research",
  description:
    "An experimental typeface for clinical text. Compare glyphs and inspect machine reading results.",
};
export default function Layout({ children }) {
  return (
    <html lang="en" className="light">
      <body>{children}</body>
    </html>
  );
}
