// Exact THREE.Matrix4 -> Euler(ZYX) tangential cuboid ribbon builder for Blockbench / GeckoLib 4.
// Eliminates "accordion / Venetian-blind" edges on draped skirts, capes, hair locks, and rings in 3/4 view.
//
// Usage inside a Blockbench modeling script:
//   const { buildTangentialRibbon } = require("./tangential_ribbon.js");
//   buildTangentialRibbon({
//     prefix: "skirt_l_0",
//     boneGroups: [groups.skirt_l_0, groups.skirt_l_0_tip],
//     points: [[x0,y0,z0], [x1,y1,z1], ...],
//     widths: [2.4, 3.8],
//     depths: [0.45, 0.34],
//     rotYDeg: -45,          // outward radial azimuth in degrees
//     createCube: mkCubeFn,  // (name, parentGroup, from, to, { origin, rotation, isLast, segIndex })
//     overlap: 0.25
//   });

function buildTangentialRibbon(cfg) {
  const {
    prefix,
    boneGroups,
    points,
    widths,
    depths,
    rotYDeg,
    createCube,
    overlap = 0.25
  } = cfg;

  const n = points.length - 1;
  const ryRad = (rotYDeg * Math.PI) / 180;
  const desiredOut = new THREE.Vector3(Math.sin(ryRad), 0, -Math.cos(ryRad)).normalize();
  const created = [];

  for (let i = 0; i < n; i++) {
    const p0 = points[i];
    const p1 = points[i + 1];
    const vDir = new THREE.Vector3(p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]);
    const len = vDir.length();
    if (len < 0.05) continue;

    // Local +Y = -vDir (cube hangs along local -Y from p0 to p1)
    const yAxis = vDir.clone().multiplyScalar(-1).normalize();
    let xAxis = new THREE.Vector3().crossVectors(yAxis, desiredOut);
    if (xAxis.lengthSq() < 1e-4) xAxis.set(1, 0, 0);
    xAxis.normalize();
    const zAxis = new THREE.Vector3().crossVectors(xAxis, yAxis).normalize();

    const mat = new THREE.Matrix4().makeBasis(xAxis, yAxis, zAxis);
    const euler = new THREE.Euler().setFromRotationMatrix(mat, "ZYX");
    const rotation = [
      (euler.x * 180) / Math.PI,
      (euler.y * 180) / Math.PI,
      (euler.z * 180) / Math.PI
    ];

    const t = i / Math.max(1, n - 1);
    const w = widths[0] + (widths[1] - widths[0]) * t;
    const d = depths[0] + (depths[1] - depths[0]) * t;
    const bgIdx = Math.min(boneGroups.length - 1, Math.floor((i / n) * boneGroups.length));
    const parentGroup = boneGroups[bgIdx];

    const from = [p0[0] - w / 2, p0[1] - len - overlap * 0.45, p0[2] - d / 2];
    const to = [p0[0] + w / 2, p0[1] + overlap, p0[2] + d / 2];

    created.push(
      createCube(`${prefix}_s${i}`, parentGroup, from, to, {
        origin: [p0[0], p0[1], p0[2]],
        rotation,
        isLast: i === n - 1,
        segIndex: i,
        segCount: n
      })
    );
  }
  return created;
}

if (typeof module !== "undefined") {
  module.exports = { buildTangentialRibbon };
}
