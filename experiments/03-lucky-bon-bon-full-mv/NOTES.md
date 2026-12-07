# 03 — Lucky Bon Bon: the full MV (203 s)

**Song:** Chopil — "Lucky Bon Bon" feat. Hatsune Miku (203.0 s).

## Goal

The full-song MV: the pilot's pipeline and concept, with Pomme *dancing*
through the whole song on the 2.5D rig built in experiment 02.

## Inputs

- Official lyrics (46 lines) from the author's kit.
- Timing: Chorus 1 kept its pilot MMS-grade timings; all other sections used
  faster-whisper word timestamps reconciled against the official text
  (official text wins). One line ("C'est fini!") is a documented estimate.
- Beat grid: 520 beats, sections curated bar-wise (11 sections).

## Method

- 64 shots following the pilot concept's colour script (night → melancholy →
  candy choruses → tender bridge → fullest final chorus with the candy-toss
  finale).
- Pomme's dance was rendered by the generalised rig renderer
  (`animator/pomme-rig/render_seq.py`): 60 shot sequences, **6,640 PNG
  frames**. Chorus 1 reproduces the approved 15 s dance proof exactly;
  Choruses 2/3 escalate (a double twirl on 「くるり、くるり」 itself; a bigger
  jump and the candy-toss finale in Chorus 3). Sad lines run in "dip windows"
  (energy ×0.45, arm droop, head tilt) and keep the pilot's kneeling pose by
  design. Mouth follows the full-song vocal RMS envelope gated to lyric
  spans; 54 seeded musical blinks; wand pumps on all 44 「ボ」 mora onsets.
- The See-through head-layer recovery (experiment 02's lost layers) was
  planned as an opportunistic first phase. **It never ran** — see below — so
  the film uses the merged-head rig exactly as both approved proofs did.
- Colab saga: two T4 sessions were provisioned and fully prepped (WebGL
  verified on the real GPU), and **both were reclaimed by Google mid-job**
  (~10 min and ~30 min lifetimes). The final render therefore ran **locally
  under SwiftShader**: 9 section chunks, ~0.55–0.7 fps aggregate, ~4.6 hours
  of wall clock — including **two local VM reboots**, each of which cost only
  the in-flight chunk thanks to the chunk script's skip-existing logic.
- Review gate: 50 frames sampled across all sections — no text-over-face, no
  broken frames, colour progression as designed, chunk seams clean. No fix
  pass was needed.

## Result

**Delivered and verified:** 1920×1080, 30 fps, **6,090 frames, exactly
203.000 s**, AAC audio; chunk frame counts sum exactly to 6,090. A light
share encode (151 MB, from the 855 MB CRF 15 master) followed.

Director's verdict: *"bagus sih"* — good — **but Pomme, present in every shot
for 203 seconds, became annoying.** The character who charmed in 15–30 s
proofs wore out her welcome at full length.

The native vertical version was not produced (it needs a second full render;
the exact unblock command is recorded in the production notes).

## What we learned

- **Exposure is a dosage problem.** A beloved character at proof length can
  become an irritant at song length. Presence needs rationing — or removal.
  This verdict directly caused experiments 04–06.
- Deterministic frames + chunked, resumable rendering turned two cloud
  reclaims and two machine reboots from "start over" into "lose one chunk".
- Local software rendering is viable for a full song, but only just: plan
  for ~0.6 fps, not the T4's ~3.9 fps.

## Key files / links

- Code: `animator/pomme-rig/render_seq.py` in this repo.
- Engine: https://github.com/EGSECDA/vocaloid-style-mv-pipeline
