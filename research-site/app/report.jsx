const faces = [
  ["compact", "Hippocratic Compact"],
  ["inter", "Inter"],
  ["arial", "Arial"],
];
function Scene({ row: r, face, extraction }) {
  const [css, name] = face;
  return (
    <figure>
      <figcaption>{name}</figcaption>
      <div className={"scene " + r.scene}>
        <div className="paper">
          <div className="legend">{r.caption}</div>
          <div
            className={"target " + css}
            lang={
              css === "fallback" && /[一-龯ぁ-ヿ]/.test(r.text) ? "ja" : "en"
            }
          >
            {r.id === "line-break" ? (
              <>
                <span>0.1m</span>
                <br />
                <mark>L</mark>/h
              </>
            ) : r.id === "paused" ? (
              <>
                Apixaban<small>pausiert</small>
              </>
            ) : (
              r.text
            )}
          </div>
        </div>
      </div>
      {extraction?.(css)}
    </figure>
  );
}
export default function Report({ row: r, results }) {
  const fallback = results ? results.single : r.systemFont;
  return (
    <section id={r.id} className="report">
      <div className="detail">
        <div>
          <h3>
            <a href={"#" + r.id}>{r.setting}</a>
          </h3>
          <p>
            {r.role} · {r.medium}
          </p>
          <span className="evidence">{r.category}</span>
          {r.incident && (
            <p>{r.previous ? "Earlier collection" : "New to collection"}</p>
          )}
          {results && <p className="panel-note">{results.panel}</p>}
        </div>
        <div className="explanation">
          {r.text && (
            <div className="contrast">
              <div>
                <small>{results ? "Ground truth" : "Field"}</small>
                <strong>{r.text}</strong>
              </div>
              {r.misread && (
                <div>
                  <small>
                    {r.category === "Reported pair"
                      ? "Reported reading"
                      : "Comparison"}
                  </small>
                  <strong>{r.misread}</strong>
                </div>
              )}
            </div>
          )}
          <p>{r.note}</p>
          <a className="source" href={r.source}>
            {r.locator}
          </a>
        </div>
      </div>
      {r.text && (
        <div className={"renders" + (fallback ? " single" : "")}>
          {(
            results?.faces ??
            (fallback ? [["fallback", "Japanese system font"]] : faces)
          ).map((face) => (
            <Scene
              key={face[0]}
              face={face}
              row={r}
              extraction={results?.extraction}
            />
          ))}
        </div>
      )}
    </section>
  );
}
