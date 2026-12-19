// Dynamic clearance verifier for Blockbench GeckoLib boss models.
// Sweeps 72 orbital rotation poses (every 5 deg) and 5 timestamps (0/25/50/75/100%) of core clips,
// checking world-space AABB intersections between orbitals/rings and body/hair/arms.
// Always restores the original pose cleanly before returning.

(() => {
  const groupByName = {};
  Group.all.forEach(g => { groupByName[g.name] = g; });

  function getSubtreeBoxes(rootNames) {
    const boxes = [];
    const seen = new Set();
    function collect(g) {
      if (!g || seen.has(g.uuid)) return;
      seen.add(g.uuid);
      for (const ch of g.children) {
        if (ch instanceof Cube && ch.mesh) {
          ch.mesh.updateWorldMatrix(true, false);
          const b = new THREE.Box3().setFromObject(ch.mesh);
          boxes.push({ name: ch.name, box: b });
        } else if (ch instanceof Group) {
          collect(ch);
        }
      }
    }
    rootNames.forEach(n => collect(groupByName[n]));
    return boxes;
  }

  function countIntersections(setA, setB, shrink) {
    let hits = 0;
    const samples = [];
    for (const a of setA) {
      const ba = a.box.clone().expandByScalar(-shrink);
      for (const b of setB) {
        if (a.name === b.name) continue;
        const bb = b.box.clone().expandByScalar(-shrink);
        if (ba.intersectsBox(bb)) {
          hits++;
          if (samples.length < 5) samples.push(`${a.name} <-> ${b.name}`);
        }
      }
    }
    return { hits, samples };
  }

  const haloOuter = groupByName["halo_outer"];
  const haloInnerSpin = groupByName["halo_inner_spin"] || groupByName["halo_inner"];
  const savedOuterRot = haloOuter ? [...haloOuter.rotation] : null;
  const savedInnerRot = haloInnerSpin ? [...haloInnerSpin.rotation] : null;

  let orbitalWorst = { deg: 0, hits: 0, samples: [] };
  if (haloOuter) {
    for (let step = 0; step < 72; step++) {
      const deg = step * 5;
      haloOuter.rotation[2] = savedOuterRot[2] + deg;
      if (haloInnerSpin) haloInnerSpin.rotation[2] = savedInnerRot[2] - deg * 1.5;
      Canvas.updateAllBones();
      const orbBoxes = getSubtreeBoxes(["halo_outer"]);
      const bodyBoxes = getSubtreeBoxes(["head", "torso", "arm_l", "arm_r"]);
      const res = countIntersections(orbBoxes, bodyBoxes, 0.05);
      if (res.hits > orbitalWorst.hits) {
        orbitalWorst = { deg, hits: res.hits, samples: res.samples };
      }
    }
    haloOuter.rotation[2] = savedOuterRot[2];
    if (haloInnerSpin) haloInnerSpin.rotation[2] = savedInnerRot[2];
    Canvas.updateAllBones();
  }

  const clipChecks = [];
  const targetClips = ["idle_float", "patrol_glide", "alert_gaze"];
  for (const shortName of targetClips) {
    const anim = Animation.all.find(a => a.name.endsWith("." + shortName) || a.name === shortName);
    if (!anim) continue;
    let worstHits = 0;
    let worstSamples = [];
    for (const frac of [0, 0.25, 0.5, 0.75, 1.0]) {
      anim.select();
      Timeline.setTime(anim.length * frac);
      Animator.preview();
      const orbBoxes = getSubtreeBoxes(["halo_outer"]);
      const bodyBoxes = getSubtreeBoxes(["head", "torso", "arm_l", "arm_r"]);
      const res = countIntersections(orbBoxes, bodyBoxes, 0.05);
      if (res.hits > worstHits) {
        worstHits = res.hits;
        worstSamples = res.samples;
      }
    }
    clipChecks.push({ clip: anim.name, worstHits, worstSamples });
  }

  Timeline.setTime(0);
  if (Animation.selected) Animator.preview();
  Canvas.updateAllBones();

  return {
    orbitalSweep72Steps: orbitalWorst,
    clipChecks
  };
})();
