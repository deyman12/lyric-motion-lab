# 02 — Pomme comes alive: See-through, a hand-rolled rig, and the Animate-X failure

**Song:** Chopil — "Lucky Bon Bon" (see experiment 01).

## Goal

Fix the pilot's one structural weakness: Pomme moved by swapping static pose
PNGs, and it felt stiff. Make her *continuously* alive — breathing, blinking,
hair swaying — and, if possible, dancing to the song's rhythm.

## Method & results, in order

### 1. See-through decomposition

[shitagaki-lab/see-through](https://github.com/shitagaki-lab/see-through)
splits one flat anime illustration into ~23 rig-semantic, occlusion-inpainted
layers. Run on a Colab T4 against Pomme's master illustration (re-matted to
transparent RGBA first).

Getting it to run on a T4 took five OOM fixes, diagnosed from logs: force
bf16 weights, keep all weights GPU-resident (CPU offload modes either parked
~10.8 GB in the VM's 12 GB RAM or broke the custom pipeline), resolution 704
(the custom cross-frame attention's SDPA matrix OOMs above that), expandable
segments + VAE slicing. Two diffusion passes took ~50 minutes total.

**The decomposition itself was genuinely good:** 13 clean body layers
(front/back hair, merged head/face, neck, topwear, both arms with hands
intact, bottomwear, legwear incl. shoes; the wand present in the objects
layer, in the correct hand).

**Then the session was reclaimed by Google mid-job** (during the depth
stage). The 11 split head layers (separate irides, eyewhite, lashes, mouth…)
and the depth-ordered PSD were lost with the VM disk; the body layers had
already been downloaded and survived. Re-provisioning then failed for hours
(*Service Unavailable* from the assign endpoint). Lesson recorded in the main
README: download every stage's output off the VM *immediately*.

### 2. The 5-second rig test

With the surviving layers, a hand-rolled 2.5D rig in our own numpy/PIL code
(the ancestor of everything in `animator/`): breathing, a beat-locked bob at
161.5 BPM, phase-lagged hair mesh-sway, and blink/mouth via seamless vertical
**remap** on the merged head layer (patch-paste techniques produced visible
seams and were discarded).

**Delivered and verified:** 1920×1080, 30 fps, 150 frames, 5.000 s, audio
from the chorus (46.28–51.28 s). She is clearly alive. Honest limits: the
blink is a "happy squint" (no true eyelid line without the lost split
layers), the mouth stretches rather than changing shape, and the 704 px
source is softer than full-res.

### 3. The 15-second dance proof

The rig grew a choreography system (see `animator/pomme-rig/render_dance.py`):
weighted bounce with squash-on-landing/stretch-on-rise, side steps per bar,
wand raises and pumps locked to mora onsets, an anticipation crouch → jump
with its apex on the 「ボンボン!」 downbeat, and a 360° twirl over exactly
two beats into 「素敵な魔法」.

**Delivered and verified:** 1920×1080, 30 fps, 450 frames, exactly 15.000 s
(Chorus 1, 46.28–61.28 s). Verdict: it reads as dancing — the jump sells it,
the groove is continuous — but it is still a puppet: feet glide (the legs are
one layer), the twirl's back phase is a mirror (the wand visibly changes
hands for ~6 frames), and there is one facial expression. Documented limits
of a single base pose: arms are one rigid layer per side, capped at ~16° of
rotation before seams tear.

### 4. Animate-X — TESTED, FAILED, route closed

**Hypothesis:** drive Pomme with [antgroup/animate-x](https://github.com/antgroup/animate-x)
using a 6-second chibi dance reference video from the song author's own
cover kit (verified: 6.04 s, 1080×1920, 24 fps, lossless with real alpha;
content is a gentle sway/bob loop, camera static).

**The test never reached the model.** Animate-X's front-end is DWPose/YOLOX
pose extraction, and it collapsed on the driver before any diffusion ran:

- Stock configuration: the YOLOX person detector scored the chibi character
  at **0.005–0.007 against the pipeline's 0.3 threshold** — zero detections
  on all 12 sampled frames. Tight crops only raised it to 0.028–0.042.
- The pose fallback was fragmentary: 0–14 of 18 keypoints, 2 of 12 frames
  completely empty, arms never drawn.
- Best case (full resolution, detector bypassed, tight bounding box): face
  landmarks were fine, but **elbows and wrists stayed below the 0.3
  visibility cutoff in 11 of 12 frames — no arms**; legs came out
  systematically over-long and splayed; hands-at-skirt frames degenerated
  into triangles. The gentle sway itself barely registered — inter-frame
  differences were estimator flicker, not motion.

**Root cause:** chibi proportions (head ≈ ⅓ of the body) sit far outside the
COCO-WholeBody training distribution. This is a front-end perception failure,
not a settings problem — no threshold or crop rescues a skeleton that was
never seen. The only workaround (hand-correcting keypoints for all 145
frames) would spend hours capturing a gentle sway that the 2.5D rig already
produces natively, in sync.

**Decision: Animate-X was not used, and produced zero frames of any video in
this lab.** Pose-driven animation is worth revisiting only with a
normally-proportioned driver.

## What we learned

- Decomposition + a hand-rolled warp rig beats pose-driven generation *for
  this body type*, and it is fully controllable, loopable, and beat-aware.
- A pipeline is only as strong as its front-end: evaluate the perception
  stage on your actual subject before budgeting for the model behind it.
- Cloud sessions are mortal. Stage outputs come off the VM immediately, or
  they are donations to the void.

## Key files / links

- Code: `animator/pomme-rig/` in this repo.
- See-through: https://github.com/shitagaki-lab/see-through
- Animate-X: https://github.com/antgroup/animate-x
