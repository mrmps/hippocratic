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
          <div className={"target " + css} lang={r.systemFont ? "ja" : "en"}>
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
  const fallback = r.systemFont;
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
          {results && <small>{results.panel}</small>}
        </div>
        <div className="explanation">
          {r.text && (
            <div className="contrast">
              <div>
                <small>Field</small>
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
          {(fallback ? [["fallback", "Japanese system font"]] : faces).map(
            (face) => (
              <Scene
                key={face[0]}
                face={face}
                row={r}
                extraction={results?.extraction}
              />
            ),
          )}
        </div>
      )}
      {results?.comparisons}
    </section>
  );
}
