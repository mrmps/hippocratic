const $ = (id) => document.getElementById(id);
const el = (tag, text, cls) =>
  Object.assign(document.createElement(tag), {
    textContent: text ?? "",
    className: cls || "",
  });
const sum = (xs) => xs.reduce((a, b) => a + b, 0);
const count = (row, i) =>
  row.results[i] ? sum(row.results[i].map((weight) => weight[0].length)) : null;
const losses = (row, i) =>
  row.results[i].flatMap(([bad], w) => bad.map((x) => x + w * 63));
const initial = new URLSearchParams(location.hash.slice(1));
let data,
  list,
  row,
  condition = 31,
  full = initial.has("all"),
  images,
  version = 0;
const label = (r) => r.title || r.a + " / " + r.b;
const status = (text) => ($("status").textContent = text);
const displayOrder = [
  "Hippocratic",
  "Liberation Sans",
  "Arial",
  "Inter",
  "Geist",
  "Verdana",
  "Tahoma",
  "Atkinson Hyperlegible Next",
  "Source Sans 3",
  "Roboto",
  "Noto Sans",
];
let base = 1;
function matches(r) {
  const g = $("group").value,
    q = $("query").value.toLowerCase().trim();
  if (
    (g === "reading" && !r.reading) ||
    (g === "synthetic" && !r.synthetic) ||
    (g === "source" && r.synthetic)
  )
    return false;
  if (
    ![r.id, r.a, r.b, r.summary, r.mechanism, r.source]
      .join(" ")
      .toLowerCase()
      .includes(q)
  )
    return false;
  const delta = count(r, 1) - count(r, 0);
  switch ($("filter").value) {
    case "clear":
      return losses(r, 0).some((n) => n % 9 < 3);
    case "fail":
      return count(r, 0) > 0;
    case "gain":
      return delta > 0;
    case "tie":
      return !delta;
    case "arial":
      return count(r, 0) > count(r, data.fonts.indexOf("Arial"));
    case "ten":
      return count(r, base) > 0 && 10 * count(r, 0) <= count(r, base);
    default:
      return true;
  }
}
function refresh(id, n) {
  list = data.cases.filter(matches);
  $("count").textContent = list.length + " matches";
  $("cases").replaceChildren();
  $("picker").replaceChildren();
  for (const r of list) {
    const b = el("button", label(r));
    b.append(el("small", count(r, 0) + " of 126 fail · " + r.mechanism));
    b.onclick = () => choose(r);
    $("cases").append(b);
    $("picker").add(new Option(label(r), r.id));
  }
  $("scores").replaceChildren();
  const common = list.filter((r) => r.results.every(Boolean));
  if (common.length) {
    const table = el("table");
    const tr = table.insertRow();
    for (const s of ["Font", "Failed", "Weak", "Rate"]) tr.append(el("th", s));
    data.fonts
      .map((font, i) => ({
        font,
        failed: sum(common.map((r) => count(r, i))),
        weak: sum(common.map((r) => sum(r.results[i].map((w) => w[1].length)))),
      }))
      .sort((a, b) => a.failed - b.failed)
      .forEach((x) => {
        const tr = table.insertRow();
        for (const value of [
          x.font,
          x.failed,
          x.weak,
          ((100 * x.failed) / (126 * common.length)).toFixed(1) + "%",
        ])
          tr.insertCell().textContent = value;
        if (x.font === "Hippocratic") tr.style.fontWeight = "bold";
      });
    $("scores").append(
      el(
        "p",
        "Same " +
          common.length +
          " cases with glyph coverage in every font. Each face has " +
          (common.length * 126).toLocaleString() +
          " conditions. Weak means just one or two pixels differ.",
        "muted",
      ),
      table,
    );
  } else $("scores").append(el("p", "No common cases for this selection."));
  choose(list.find((r) => r.id === id) || list[0], n);
}
function choose(r, n) {
  row = r;
  const token = ++version;
  images = null;
  $("primary").replaceChildren();
  $("rows").replaceChildren();
  $("hint").textContent = "";
  $("controls").hidden = !r;

  $("prev").disabled = !r || list.indexOf(r) === 0;
  $("next").disabled = !r || list.indexOf(r) === list.length - 1;
  $("position").textContent = r
    ? "Case " + (list.indexOf(r) + 1) + " of " + list.length
    : "No matches";
  $("origin").replaceChildren();
  if (!r) {
    $("status").textContent = "";
    $("title").textContent = "No cases match these filters";
    $("summary").textContent =
      $("filter").value === "ten"
        ? "No selected case reaches a 90% reduction in failed conditions."
        : "Try a different group or clear the search.";
    return;
  }
  $("picker").value = r.id;
  Array.from($("cases").children).forEach((b, i) =>
    b.setAttribute("aria-current", String(list[i] === r)),
  );
  const active = $("cases").children[list.indexOf(r)];
  if (
    active.offsetTop < $("cases").scrollTop ||
    active.offsetTop + active.offsetHeight >
      $("cases").scrollTop + $("cases").clientHeight
  )
    $("cases").scrollTop = active.offsetTop - 60;
  $("title").textContent = label(r);
  $("summary").textContent =
    r.summary !== r.title
      ? r.summary || "Synthetic " + r.mechanism + " probe."
      : "";
  $("origin").textContent = [
    r.reading
      ? "Reported misread"
      : r.synthetic
        ? "Synthetic " + r.status
        : r.evidence || "Safety report",
    r.reconstruction ? "Reconstructed example" : "",
    r.mechanism,
  ]
    .filter(Boolean)
    .join(" · ");
  if (r.source) {
    const a = el("a", "Read source ↗");
    a.href = r.source;
    a.target = "_blank";
    a.rel = "noopener noreferrer";
    $("origin").append(" · ", a);
  }
  for (const opt of $("base").options)
    opt.disabled = !r.results[Number(opt.value)];
  if (!r.results[base]) base = 1;
  $("base").value = String(base);
  const left = count(r, base),
    right = count(r, 0);
  $("verdict").textContent =
    left + " → " + right + " failed conditions out of 126";
  $("goal").textContent =
    data.fonts[base] +
    " to Hippocratic. " +
    (left === right
      ? "No change."
      : Math.abs((1 - right / left) * 100).toFixed(1) +
        "% " +
        (left > right ? "fewer" : "more") +
        " failures.") +
    " The 10× test target is " +
    Math.floor(left / 10) +
    " or fewer. This measures pixels, not patient risk.";
  const good = losses(r, base).filter((k) => !losses(r, 0).includes(k));
  const options = good.length ? good : losses(r, 0);
  const first =
    $("filter").value === "clear"
      ? options
          .concat(losses(r, 0))
          .find((v) => v % 9 < 3 && losses(r, 0).includes(v))
      : good.length
        ? options.includes(31)
          ? 31
          : (options.find((v) => v % 9 === 4) ?? options[0])
        : options.includes(37)
          ? 37
          : 31;
  setCondition(Number.isInteger(n) && n >= 0 && n < 126 ? n : first);
  status("Loading rendered samples…");
  Promise.all(
    [r.text, r.grid].map(async (file) => {
      const img = new Image();
      img.src = file;
      await img.decode();
      return img;
    }),
  )
    .then((pair) => {
      if (token !== version) return;
      images = pair;
      draw();
    })
    .catch((err) => {
      if (token === version)
        status("Could not load this sample. Refresh to retry. " + err.message);
    });
}
function setCondition(n) {
  condition = n;
  const w = Math.floor(n / 63),
    k = n % 63;
  $("weight").selectedIndex = w;
  $("size").selectedIndex = Math.floor(k / 9);
  $("blur").selectedIndex = Math.floor((k % 9) / 3);
  $("cut").selectedIndex = k % 3;
  const a = losses(row, 0),
    b = losses(row, base);
  $("win").disabled = !b.some((i) => !a.includes(i));
  $("failure").disabled = !a.length;
  $("grid").replaceChildren();
  data.sizes.forEach((size, i) => {
    const block = el("div", "", "block");
    block.append(el("small", size + " px"));
    for (let j = 0; j < 9; j++) {
      const idx = w * 63 + i * 9 + j;
      const fail = a.includes(idx),
        original = b.includes(idx);
      const btn = el(
        "button",
        "",
        (fail ? (original ? "fail" : "worse") : original ? "rescue" : "") +
          (n === idx ? " chosen" : ""),
      );
      btn.title =
        size +
        " px, blur " +
        data.blur[Math.floor(j / 3)] +
        ", cutoff " +
        data.cuts[j % 3] +
        ". Hippocratic " +
        (fail ? "fails" : "passes") +
        ", original " +
        (original ? "fails" : "passes");
      btn.setAttribute("aria-label", btn.title);
      btn.onclick = () => setCondition(idx);
      block.append(btn);
    }
    $("grid").append(block);
  });
  history.replaceState(
    null,
    "",
    location.pathname +
      "#case=" +
      row.id +
      "&test=" +
      n +
      "&base=" +
      encodeURIComponent(data.fonts[base]) +
      "&group=" +
      $("group").value +
      (full ? "&all=1" : ""),
  );
  if (images) draw();
}
function draw() {
  const [text, grid] = images;
  const w = Math.floor(condition / 63),
    k = condition % 63,
    i = Math.floor(k / 9),
    size = data.sizes[i],
    cut = k % 3;
  const strip = sum(data.sizes) * 6;
  const raw = document.createElement("canvas"),
    ctx = raw.getContext("2d", { willReadFrequently: true });
  function sample(img, x, y, width, height, mask) {
    raw.width = width;
    raw.height = height;
    ctx.drawImage(img, x, y, width, height, 0, 0, width, height);
    const pix = ctx.getImageData(0, 0, width, height);
    const bytes = pix.data;
    if (mask) {
      for (let j = 0; j < bytes.length; j += 4) {
        const v = bytes[j] > cut * 85 + 42 ? 0 : 255;
        bytes[j] = bytes[j + 1] = bytes[j + 2] = v;
      }
    }
    return pix;
  }
  function paint(pix, mask, desc) {
    const c = el("canvas", "", mask ? "pixel" : "");
    // Trim only the shared empty padding around the display. Score the original mask.
    const trim =
      mask && !["clipping", "truncation"].includes(row.mechanism)
        ? size - 4
        : 0;
    c.width = pix.width - 2 * trim;
    c.height = pix.height;
    c.getContext("2d").putImageData(pix, -trim, 0);
    c.setAttribute("aria-label", desc);
    c.style.width = c.width * (mask ? 3 : 1) + "px";
    return c;
  }
  $("primary").replaceChildren();
  $("rows").replaceChildren();
  const order = displayOrder
    .map((f) => data.fonts.indexOf(f))
    .filter((i) => i !== -1);
  const sorted = [base, 0, ...order.filter((i) => i !== 0 && i !== base)];
  const shown = full
    ? sorted
    : sorted.filter(
        (i) =>
          i === base ||
          [
            "Hippocratic",
            "Liberation Sans",
            "Arial",
            "Inter",
            "Geist",
            "Verdana",
          ].includes(data.fonts[i]),
      );
  $("allfonts").textContent = full
    ? "Show fewer fonts"
    : "Show all " + order.length + " fonts";
  for (const fi of shown) {
    const card = el("div", "", "card"),
      head = el("div", "", "flex");
    head.append(el("h2", data.fonts[fi]));
    card.append(head);
    $(fi === base || fi === 0 ? "primary" : "rows").append(card);
    if (!row.results[fi]) {
      card.append(el("p", "Missing glyph in this font file. Excluded."));
      continue;
    }
    const offset = row.results.slice(0, fi).filter(Boolean).length * 2 + w;
    if (text.width > 82) card.classList.add("long");
    const panel = el("div", "", "samples");
    const width = grid.width / 3;
    const masks = [];
    for (let j = 0; j < 2; j++) {
      const cell = el("div");
      const s = j ? row.b : row.a;
      cell.append(
        el("small", j ? "String B" : "String A"),
        paint(
          sample(text, 0, offset * 64 + 32 * j, text.width, 32, false),
          false,
          s,
        ),
      );
      const pixels = sample(
        grid,
        Math.floor((k % 9) / 3) * width,
        offset * strip + sum(data.sizes.slice(0, i)) * 6 + j * 3 * size,
        width,
        3 * size,
        true,
      );
      masks.push(pixels.data);
      cell.append(paint(pixels, true, "Thresholded " + s));
      panel.append(cell);
    }
    let delta = 0,
      l = 0,
      r = 0;
    for (let z = 0; z < masks[0].length; z += 4) {
      delta += Number(masks[0][z] !== masks[1][z]);
      l += Number(!masks[0][z]);
      r += Number(!masks[1][z]);
    }
    const bad = !l || !r || !delta;
    if (
      bad !== row.results[fi][w][0].includes(k) ||
      (!bad && delta < 3) !== row.results[fi][w][1].includes(k)
    )
      throw Error("Pixel check failed for " + data.fonts[fi]);
    const state =
      !l && !r
        ? "Both blank"
        : !l || !r
          ? "One blank"
          : !delta
            ? "Identical"
            : delta < 3
              ? "Weak pass"
              : "Distinct";
    head.append(el("strong", state, bad ? "bad" : delta < 3 ? "weak" : "good"));
    card.append(
      panel,
      el(
        "small",
        delta + " pixels differ here · " + count(row, fi) + " of 126 failed",
      ),
    );
  }
  status("Each card shows the original strings above the test pixels.");
  $("hint").textContent =
    (row.matched
      ? "The comparison mask blanks the point without shifting the digits. "
      : ["truncation", "clipping"].includes(row.mechanism)
        ? "The test crops each line to 72 pixels. "
        : "") +
    "Arial is a reference. Epic has no verified universal typeface. One or two pixels count as a weak pass.";
}
function step(kind) {
  const a = losses(row, 0);
  const opts =
    kind === "win" ? losses(row, base).filter((x) => !a.includes(x)) : a;
  setCondition(opts.find((x) => x > condition) ?? opts[0]);
}
async function start() {
  data = await (await fetch("index.json")).json();
  for (const [name, values] of [
    ["size", data.sizes],
    ["blur", data.blur],
    ["cut", data.cuts],
  ]) {
    for (const v of values)
      $(name).add(new Option(v + (name === "size" ? " px" : "")));
  }
  for (const id of ["group", "filter", "query"])
    $(id).oninput = () => refresh();
  for (const id of ["weight", "size", "blur", "cut"])
    $(id).onchange = () =>
      setCondition(
        $("weight").selectedIndex * 63 +
          $("size").selectedIndex * 9 +
          $("blur").selectedIndex * 3 +
          $("cut").selectedIndex,
      );
  for (const name of displayOrder.slice(1)) {
    const i = data.fonts.indexOf(name);
    if (i > 0) $("base").add(new Option(name, i));
  }
  base = Math.max(1, data.fonts.indexOf(initial.get("base")));
  $("base").onchange = () => {
    base = Number($("base").value);
    refresh(row.id, condition);
  };
  $("ranking").onclick = () => {
    $("leaderboard").open = true;
    $("leaderboard").scrollIntoView({ block: "start" });
  };
  $("picker").onchange = () => choose(list[$("picker").selectedIndex]);
  $("next").onclick = () => choose(list[list.indexOf(row) + 1]);
  $("prev").onclick = () => choose(list[list.indexOf(row) - 1]);
  $("failure").onclick = () => step("bad");
  $("win").onclick = () => step("win");
  $("normal").onclick = () => setCondition(Math.floor(condition / 9) * 9 + 1);
  $("allfonts").onclick = () => {
    full = !full;
    setCondition(condition);
  };
  $("share").onclick = async () => {
    try {
      await navigator.clipboard.writeText(location.href);
      status("Case link copied");
    } catch {
      status(location.href);
    }
  };
  if (!data.fonts.includes("Arial"))
    $("filter").querySelector("[value=arial]").remove();
  const id = initial.get("case");
  if (["source", "reading", "synthetic", "all"].includes(initial.get("group")))
    $("group").value = initial.get("group");
  else if (id?.startsWith("probe-")) $("group").value = "synthetic";
  refresh(id, parseInt(initial.get("test")));
}
start().catch((e) => ($("position").textContent = "Load failed. " + e.message));
