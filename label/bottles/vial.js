// Orthographic projection matching the 20 mm cylinder in render.py.
const photo = new Image();
photo.src = new URL("blank.png", import.meta.url);
const ready = Promise.all([
  photo.decode(),
  ...[0, 1].map(async (i) => {
    const path = new URL("lab/Hippocratic-Regular.woff2", import.meta.url);
    const face = new FontFace("Vial" + i, 'url("' + path + '")', {
      featureSettings: '"ss01" ' + i,
    });
    document.fonts.add(await face.load());
  }),
]);

export async function drawBottle(canvas, text, marked, dpi) {
  await ready;
  const scale = 8;
  const dots = dpi / 25.4;
  const width = Math.round(19 * dots);
  const height = Math.round(4 * dots);
  const plate = document.createElement("canvas");
  plate.width = width * scale;
  plate.height = height * scale;
  const ctx = plate.getContext("2d");
  ctx.scale(scale, scale);
  // Chromium can skip contextual shaping on its default fast canvas path.
  ctx.textRendering = "geometricPrecision";
  ctx.textAlign = "center";
  let pt = 6;
  const setSize = () => {
    ctx.font = (pt * dpi) / 72 + "px Vial" + Number(marked);
    return ctx.measureText(text).width;
  };
  // Keep joined tokens in a single shaping run. Report any size reduction.
  while (setSize() > width - 2 && pt > 3) pt -= 0.25;
  const clipped = setSize() > width;
  const baseline = Math.round(height * 0.7);
  ctx.fillText(text, width / 2, baseline);
  const pixels = ctx.getImageData(0, 0, plate.width, plate.height).data;
  function ink(x, y) {
    let sum = 0;
    for (let j = 0; j < scale; j++) {
      let start = ((y * scale + j) * plate.width + x * scale) * 4 + 3;
      for (let i = 0; i < scale; i++) sum += pixels[start + i * 4];
    }
    return sum >= 128 * scale * scale;
  }
  canvas.width = photo.width;
  canvas.height = photo.height;
  const out = canvas.getContext("2d");
  out.drawImage(photo, 0, 0);
  const px = canvas.height / 38.5;
  const pitch = Math.atan(14.4 / 185);
  const radius = 10;
  const point = (x, y) => {
    const angle = (x - width / 2) / (dots * radius);
    const z = 20.65 - 8.5 - (y - baseline) / dots;
    return [
      canvas.width / 2 + px * radius * Math.sin(angle),
      canvas.height / 2 +
        px *
          ((15.6 - z) * Math.cos(pitch) +
            radius * Math.cos(angle) * Math.sin(pitch)),
    ];
  };
  out.beginPath();
  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      if (!ink(x, y)) continue;
      out.moveTo(...point(x, y));
      out.lineTo(...point(x + 1, y));
      out.lineTo(...point(x + 1, y + 1));
      out.lineTo(...point(x, y + 1));
      out.closePath();
    }
  }
  out.fillStyle = "#273236";
  out.fill();
  return { pt, clipped };
}
