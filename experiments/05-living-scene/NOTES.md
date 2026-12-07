# 05 — Living Scene: one animated painting

**Song:** Chopil — "Lucky Bon Bon" (proof window: Chorus 1, 46.28–61.28 s).

## Goal

Test the director's new concept directly: instead of many still backgrounds,
build **animated 2D scenes** — a kawaii mahou shoujo sitting on stone steps
by a Japanese river, breeze moving grass and hair — from three points of
view (front, back, above). The background is a living video loop, not an
image; the girl is *part of the scenery*, not a pasted-on performer.

This proof builds POV 1 (front/side) only.

## Method

- **Components** (generated separately, then composited): a riverside plate
  *without* the girl (stone steps to the water, bridge and houses on the far
  bank, cumulus sky, flower-meadow foreground); the girl on a solid magenta
  key (`#FF00FF`, the lab's proven keying method), sitting, with very long
  pink→mint twin-tails as one readable hair mass per side; a foreground
  grass/flower strip, also keyed.
- **Layer split** (the most iterated step — four passes): colour predicates
  + pastel region-grow, then a cel-region pass where dark line art partitions
  the silhouette and whole painted regions are accepted against the colour
  core, with a central-torso guard and skin subtraction. Final stack: bangs/
  hair-cap (front), twin-tails (back), body/face/dress/wand, hem band with
  its own flutter weight, river mask (colour-segmented), cloud strip.
- **Animation** (all closed-form in *t*; see `animator/living-scene/`):
  hair mesh-warp with per-column root→tip phase lag; dress/ribbon flutter;
  foreground grass as a travelling sine wave (displacement grows with blade
  height); river sparkle — seeded twinkle points advected downstream inside
  the river mask plus a sun-glitter band sweeping once per loop; cloud drift;
  petals and light motes; breathing and a remap blink; three-depth parallax
  camera.
- **Wind model:** a slow breeze plus Gaussian gust swells (σ = 0.6 s) on the
  chorus downbeats — the breeze visibly *breathes with* the music without
  step-locking to it.
- **Loop engineering:** the first render's one-way push-in broke the loop
  seam (first↔last frame difference 27.6). Re-rendered with a ping-pong
  camera and all cycle lengths made integer over 15 s: **seam difference
  2.7** (sparkle twinkle only) against a real-motion difference of 28.0 —
  a genuinely seamless loop.
- The animated scene was fed into the typography engine as per-frame
  backgrounds for the film proof.

## Result

**Delivered and verified:** the scene loop alone (15 s) and the film proof
with JIZURA typography over it (15.000 s, 450 frames, 1920×1080, 30 fps).

Honest assessment, as delivered at the time:

- She reads as sitting **in** the scene at MV scale — seat contact on a step
  tread, contact shadow, hair pooling over the step edge, foreground grass
  overlapping her hair tips, a warm grade toward the plate.
- The remaining tell is stylistic, not geometric: flat cel colour and a crisp
  outline against a painterly plate, lit frontally while the plate's sun is
  high. It reads as "anime character in an anime-film background" — a
  legitimate anime look, but **not one unified painting**. The prescribed
  fix for POVs 2/3: generate each POV as *one finished illustration with her
  painted in situ*, then split *that* into layers and inpaint the plate
  behind her.
- Beat coupling is a swell, not a snap — perceptible, deliberately calm.
- Blink and breathing are weak at this framing (her face is ~180 px wide);
  hair, grass, camera, petals, and cloud drift carry the life.

## What we learned

- The decoupling principle works: with typography carrying sync, a scene
  that simply *lives* stops being annoying.
- Compositing separately generated pieces has a style ceiling; painting the
  subject in situ, then decomposing, is the way past it.
- Loop seams are an engineering detail you must measure, not eyeball.

## Epilogue

Before POVs 2/3 were built, the director changed both the song and the art
policy: character art would come from him, curated from Pixiv. The Living
Scene machinery — layer splitting, wind model, gust envelope, seamless-loop
discipline — carried straight into experiment 06.

## Key files / links

- Code: `animator/living-scene/` in this repo (asset building, layer prep,
  scene renderer).
