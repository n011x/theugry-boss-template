// Captures a full multi-angle review pack directly from the active Blockbench viewport
// AND auto-composites 1:1 side-by-side comparison sheets if turnaround.webp / portrait.webp exist.
// Configure via globalThis.REVIEW_OUT and globalThis.REF_DIR before eval(), or rely on Project.save_path.

(async () => {
  const fs = require("fs");
  const path = require("path");

  const projectDir = Project && Project.save_path ? path.dirname(Project.save_path) : process.cwd();
  const outDir = globalThis.REVIEW_OUT || path.join(projectDir, "review");
  const refDir = globalThis.REF_DIR || path.resolve(projectDir, "../../references");
  const bgHex = globalThis.REVIEW_BG_HEX !== undefined ? globalThis.REVIEW_BG_HEX : 0x525256;

  fs.mkdirSync(outDir, { recursive: true });
  Canvas.updateAll();

  const p = Preview.selected;
  const oldClear = p.renderer.getClearColor(new THREE.Color()).getHex();
  const oldAlpha = p.renderer.getClearAlpha();
  p.setProjectionMode(false);
  p.renderer.setClearColor(bgHex, 1);

  // Compute model vertical bounds dynamically so this works for any boss height!
  let minY = 0, maxY = 48;
  if (Cube.all.length > 0) {
    minY = Math.min(...Cube.all.map(c => Math.min(c.from[1], c.to[1])));
    maxY = Math.max(...Cube.all.map(c => Math.max(c.from[1], c.to[1])));
  }
  const midY = (minY + maxY) * 0.5;
  const span = Math.max(24, maxY - minY);
  const dist = span * 1.55;
  const headY = minY + span * 0.72;

  const shots = [
    { name: "front.png",   pos: [0, midY, -dist],                   target: [0, midY, 0] },
    { name: "side.png",    pos: [-dist, midY, 0],                   target: [0, midY, 0] },
    { name: "back.png",    pos: [0, midY, dist],                    target: [0, midY, 0] },
    { name: "angle.png",   pos: [dist * 0.52, midY * 0.92, -dist * 0.74], target: [0, midY * 0.95, 0] },
    { name: "face.png",    pos: [0, headY, -dist * 0.34],           target: [0, headY, 0] },
    { name: "face_34.png", pos: [dist * 0.20, headY - 1, -dist * 0.34], target: [0, headY, 0] },
    { name: "core.png",    pos: [0, midY * 1.18, -dist * 0.32],     target: [0, midY * 1.18, 0] }
  ];

  for (const s of shots) {
    p.camera.position.set(s.pos[0], s.pos[1], s.pos[2]);
    p.controls.target.set(s.target[0], s.target[1], s.target[2]);
    p.controls.update();
    p.render();
    const b64 = p.canvas.toDataURL("image/png").replace(/^data:image\/png;base64,/, "");
    fs.writeFileSync(path.join(outDir, s.name), Buffer.from(b64, "base64"));
  }

  p.renderer.setClearColor(oldClear, oldAlpha);
  p.camera.position.set(dist * 0.52, midY, -dist * 0.74);
  p.controls.target.set(0, midY, 0);
  p.controls.update();
  p.render();

  function loadImg(fp, mime) {
    return new Promise((resolve, reject) => {
      const img = new Image();
      img.onload = () => resolve(img);
      img.onerror = reject;
      img.src = "data:" + mime + ";base64," + fs.readFileSync(fp).toString("base64");
    });
  }
  function saveCanvas(cv, outPath) {
    fs.writeFileSync(outPath, Buffer.from(cv.toDataURL("image/png").replace(/^data:image\/png;base64,/, ""), "base64"));
  }

  const comparisons = [];
  const label = `${Project.name || "boss"} (${Cube.all.length} cuboids, ${Group.all.length} bones)`;

  const portraitRef = path.join(refDir, "portrait.webp");
  if (fs.existsSync(portraitRef)) {
    const [refImg, bbImg] = await Promise.all([
      loadImg(portraitRef, "image/webp"),
      loadImg(path.join(outDir, "face.png"), "image/png")
    ]);
    const cv = document.createElement("canvas");
    cv.width = 1600; cv.height = 900;
    const ctx = cv.getContext("2d");
    ctx.fillStyle = "#2b2b30"; ctx.fillRect(0, 0, 1600, 900);
    ctx.drawImage(refImg, 0, 0, refImg.width, refImg.height, 40, 60, 740, 800);
    const cropW = bbImg.height * (740 / 800);
    ctx.drawImage(bbImg, (bbImg.width - cropW) / 2, 0, cropW, bbImg.height, 820, 60, 740, 800);
    ctx.fillStyle = "#ffffff"; ctx.font = "bold 26px sans-serif";
    ctx.fillText("REFERENCE: portrait.webp", 40, 42);
    ctx.fillText("BLOCKBENCH: " + label, 820, 42);
    saveCanvas(cv, path.join(outDir, "compare_portrait_1to1.png"));
    comparisons.push("compare_portrait_1to1.png");
  }

  const turnRef = path.join(refDir, "turnaround.webp");
  if (fs.existsSync(turnRef)) {
    const [refImg, fImg, sImg, bImg] = await Promise.all([
      loadImg(turnRef, "image/webp"),
      loadImg(path.join(outDir, "front.png"), "image/png"),
      loadImg(path.join(outDir, "side.png"), "image/png"),
      loadImg(path.join(outDir, "back.png"), "image/png")
    ]);
    const cv = document.createElement("canvas");
    cv.width = 1800; cv.height = 1400;
    const ctx = cv.getContext("2d");
    ctx.fillStyle = "#2b2b30"; ctx.fillRect(0, 0, 1800, 1400);
    ctx.drawImage(refImg, 0, 0, refImg.width, refImg.height, 30, 50, 1740, 640);
    const cropW = fImg.height * 0.90;
    ctx.drawImage(fImg, (fImg.width - cropW) / 2, 20, cropW, fImg.height - 40, 30, 740, 560, 630);
    ctx.drawImage(sImg, (sImg.width - cropW) / 2, 20, cropW, sImg.height - 40, 620, 740, 560, 630);
    ctx.drawImage(bImg, (bImg.width - cropW) / 2, 20, cropW, bImg.height - 40, 1210, 740, 560, 630);
    ctx.fillStyle = "#ffffff"; ctx.font = "bold 26px sans-serif";
    ctx.fillText("REFERENCE: turnaround.webp (Front / Side / Back)", 30, 36);
    ctx.fillText("BLOCKBENCH: " + label, 30, 725);
    saveCanvas(cv, path.join(outDir, "compare_turnaround_1to1.png"));
    comparisons.push("compare_turnaround_1to1.png");
  }

  return { outDir, shots: shots.map(s => s.name), comparisons };
})();
