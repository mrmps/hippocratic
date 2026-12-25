const exposureMs = 1500;
const conditions = [
  { scene: "chart", marked: false },
  { scene: "chart", marked: true },
  { scene: "bottle", marked: false },
  { scene: "bottle", marked: true },
];

function shuffle(values) {
  const copy = values.slice();
  for (let i = copy.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [copy[i], copy[j]] = [copy[j], copy[i]];
  }
  return copy;
}

// Block by scene and feature, then alternate stimulus side within each arm.
function schedule(rows) {
  const arms = [];
  while (arms.length < rows.length) arms.push(...shuffle(conditions));
  const sides = new Map(conditions.map((c) => [c, Math.random() < 0.5]));
  return shuffle(rows).map((row, i) => {
    const arm = arms[i];
    const side = sides.get(arm);
    sides.set(arm, !side);
    return { row, ...arm, side: side ? "a" : "b" };
  });
}

export function setupTrial(container, rows, render) {
  container.innerHTML = `
    <style>
      .reading-check { color:#173730; background:white; border:0; border-radius:16px; width:min(95vw,620px); max-width:100vw; padding:20px; box-sizing:border-box; font:15px/1.45 system-ui,sans-serif }
      .reading-check::backdrop {background:rgba(10,29,26,.92)}
      .reading-check [hidden] {display:none!important}
      .reading-check .read-top {display:flex;align-items:center;justify-content:space-between}
      .reading-check button, [data-trial-start] {font:600 14px system-ui;padding:11px 16px;border-radius:8px;cursor:pointer;background:#135848;color:white;border:none}
      .reading-check button:disabled {opacity:.6;cursor:wait}
      .reading-check [data-trial-close] {color:#135848;background:#eef3f1}
      .reading-check [data-trial-stage] {margin:12px auto;display:grid;justify-items:center;align-items:center;user-select:none}
      .reading-check [data-trial-stage] > * {grid-area:1 / 1;max-width:100%;min-width:0}
      .reading-check [data-trial-answer] {box-sizing:border-box;width:100%;font:18px system-ui;padding:11px;border:1px solid #8aa09a;border-radius:8px;margin:8px 0}
      .reading-check table {width:100%;text-align:left;font-size:14px;border-spacing:0 6px}
      .reading-check :is(th,td) {padding:3px}
    </style>
    <p>Read one sample at a time for 1.5 seconds, then type what you saw. Copy the value and unit exactly, including capitals and internal spaces. Use only the simulated text. Try this before browsing the examples.</p>
    <button type="button" data-trial-start>Start reading check (${rows.length})</button>
    <p>Responses stay in this tab. The optional download contains scores and timings without typed text.</p>
    <dialog aria-label="Reading check" class="reading-check">
      <div class="read-top"><strong data-trial-count></strong><button type="button" data-trial-close>Exit</button></div>
      <p data-trial-message role="status"></p>
      <div data-trial-stage><div data-trial-card></div><button type="button" data-trial-show>Show for 1.5 seconds</button></div>
      <form hidden autocomplete="off">
        <label>What did you see?
          <input data-trial-answer spellcheck="false" autocapitalize="off" autocorrect="off" autocomplete="off" maxlength="100">
        </label>
        <p>Leave blank if unsure. Use only sample text.</p>
        <button type="submit" data-trial-submit>Continue</button>
      </form>
      <div data-trial-results hidden>
        <table>
          <thead><tr><th>View</th><th>Line</th><th>Scored</th><th>Misses</th><th>Pair swaps</th></tr></thead>
          <tbody></tbody>
        </table>
        <p>A miss includes a blank or any mismatch after trimming outer whitespace. Pair swaps count the subset typed as the paired alternative.</p>
        <p>Inconclusive without a controlled sample. Timing, typing, prior exposure and display differences can affect scores. This check cannot measure clinical risk.</p>
        <button type="button" data-trial-download>Download JSON</button>
      </div>
    </dialog>`;

  const el = (key) => container.querySelector("[data-trial-" + key + "]");
  const dialog = container.querySelector("dialog");
  const form = dialog.querySelector("form");
  const card = el("card");
  const show = el("show");
  const answer = el("answer");
  let queue, results, active, phase, start, end, timer;

  function finish() {
    phase = "done";
    el("stage").hidden = true;
    el("results").hidden = false;
    el("count").textContent = "Reading check complete";
    const excluded = results.filter((r) => r.outcome === "excluded").length;
    el("message").textContent = excluded + " excluded due to interruption.";
    const body = dialog.querySelector("tbody");
    body.replaceChildren();
    for (const { scene, marked } of conditions) {
      const scored = results.filter(
        (r) =>
          r.scene === scene && r.marked === marked && r.outcome !== "excluded",
      );
      const counts = [
        scene,
        marked ? "On" : "Off",
        scored.length,
        scored.filter((r) => r.outcome !== "exact").length,
        scored.filter((r) => r.outcome === "swap").length,
      ];
      const tr = body.insertRow();
      for (const value of counts) tr.insertCell().textContent = value;
    }
  }

  async function next() {
    answer.value = "";
    form.hidden = true;
    card.replaceChildren();
    active = queue[results.length];
    if (!active) return finish();
    phase = "preparing";
    show.hidden = false;
    show.disabled = true;
    el("count").textContent = `Sample ${results.length + 1} of ${queue.length}`;
    const item = active;
    const { row, side, marked, scene } = item;
    el("message").textContent =
      scene === "bottle"
        ? "Read the central line on the bottle. Then type it exactly, including spaces and capitals."
        : "Read the Order text in the tinted row. Then type it exactly, including spaces and capitals.";
    card.style.visibility = "hidden";
    const host = document.createElement("div");
    card.style.width = scene === "chart" ? "380px" : "230px";
    card.append(host);
    try {
      await render(host, row, row[side], marked, scene);
      await document.fonts.ready;
    } catch {
      if (active === item)
        el("message").textContent =
          "Sample failed to load. Exit and reload the page.";
      return;
    }
    if (active !== item) return;
    phase = "ready";
    show.disabled = false;
    show.focus();
  }

  function record(outcome) {
    const { row, side, marked, scene } = active;
    results.push({
      id: row.id,
      side,
      marked,
      scene,
      outcome,
      exposureMs: Math.round((end ?? performance.now()) - start),
      responseMs: end == null ? null : Math.round(performance.now() - end),
    });
    next();
  }

  show.onclick = () => {
    if (phase !== "ready" || document.hidden) return;
    phase = "viewing";
    show.hidden = true;
    card.style.visibility = "visible";
    start = performance.now();
    end = null;
    timer = setTimeout(() => {
      end = performance.now();
      card.replaceChildren();
      if (end - start > exposureMs + 150) return record("excluded");
      phase = "typing";
      form.hidden = false;
      answer.focus();
    }, exposureMs);
  };

  form.onsubmit = (event) => {
    event.preventDefault();
    if (phase !== "typing") return;
    const { row, side } = active;
    const typed = answer.value.trim();
    record(
      !typed
        ? "blank"
        : typed === row[side].trim()
          ? "exact"
          : typed === row[side === "a" ? "b" : "a"].trim()
            ? "swap"
            : "other",
    );
  };

  function interrupt() {
    if (!dialog.open || !["viewing", "typing"].includes(phase)) return;
    clearTimeout(timer);
    record("excluded");
  }

  el("start").disabled = !rows.length;
  container.addEventListener("begin", () => {
    if (!dialog.open) el("start").click();
  });
  el("start").onclick = () => {
    queue = schedule(rows);
    results = [];
    el("stage").hidden = false;
    el("results").hidden = true;
    dialog.showModal();
    window.addEventListener("blur", interrupt);
    document.addEventListener("visibilitychange", interrupt);
    next();
  };
  el("close").onclick = () => dialog.close();
  dialog.onclose = () => {
    clearTimeout(timer);
    window.removeEventListener("blur", interrupt);
    document.removeEventListener("visibilitychange", interrupt);
    answer.value = "";
    active = null;
    card.replaceChildren();
  };

  el("download").onclick = () => {
    const a = document.createElement("a");
    const report = {
      font: "Hippocratic 0.103",
      feature: "ss01",
      plannedExposureMs: exposureMs,
      results,
    };
    a.href = URL.createObjectURL(
      new Blob([JSON.stringify(report, null, 2)], { type: "application/json" }),
    );
    a.download = "hippocratic-reading-check.json";
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 10000);
  };
}
