# 01 — Lucky Bon Bon pilot (30 s)

**Song:** ラッキーボンボン (Lucky Bon Bon) — Music & Lyrics: Chopil; Vocal:
Hatsune Miku. 203.0 s, ~161.5 BPM.
**Source:** https://youtu.be/Qdo3-hoAdzE

## Goal

A 30-second pilot MV on the EGSECDA/vocaloid-style-mv-pipeline, as the
proof-of-everything for a possible full-song production: concept, an original
character, forced-alignment timing, and the pipeline's storyboard-first
discipline.

## Inputs

- Official lyrics supplied from the author's public Drive cover kit.
- Concept: *"Sadness is a wrapped world; one word unwraps it."* A candy-shop
  apprentice hears crying behind a shuttered shop on a grey night street,
  shouts 「きらりん!」, and the street unwraps into a pastel candy parade.
  Palette: pink `#FFB7D5`, mint `#A8E6CF`, cream, sky, gold.
- **Pomme （ポム）** — an original character (not Miku): pink→mint gradient
  twin-tails with bonbon hair ornaments, rose-pink star-highlight eyes, cream
  blouse + pink frilled pinafore + candy-print apron, gold star wand topped
  with a bonbon, held in her **right** hand. Poses generated on a magenta key
  (`#FF00FF`) and matted.
- Pilot window: **41.74–71.74 s** — opens after 「任せて Mon amie」, captures
  「きらりん!」 whole plus all of Chorus 1 (8–9 lines).

## Method

- Built on a Colab T4 (WebGL verified on the real GPU via Vulkan ANGLE —
  software fallbacks were explicitly rejected).
- Vocal separation (UVR / MDX-Net), then **MMS forced alignment** for
  per-mora timing of all window lines. MMS corrected three whisper estimates
  materially (e.g. the 「きらりん」 onset is 1.71 s into the window, not the
  0.58 s whisper suggested).
- 14 shots, cuts snapped to the measured beat grid; JIZURA typography plans
  in a "candy" style; the hero moment places giant 「きらり、きらり」 type
  *behind* Pomme — her face is never covered, and the text layer never takes
  scene effects.

## Result

**Delivered and verified:** master 1920×1080, 30 fps, 900 frames, exactly
30.000 s, plus a native 1080×1920 vertical (re-typeset, not cropped). The T4
rendered the master in ~232 s (3.87 fps).

## What we learned

- The pipeline's production discipline (concept → bible → storyboard →
  review stills → render) works and is worth keeping.
- **Character motion is pose-based, and it shows.** Swapping between static
  pose PNGs reads as a puppet slideshow next to the moving typography. This
  single weakness motivated experiment 02 in its entirety.
- Secondary weak points: giant ghost-kanji behind one sad line read as
  blobby, and a mint plate wipes the frame at one cut.
- Forced alignment beats ASR estimates by a wide margin for sing timing;
  budget the separation + alignment step.

## Key files / links

- Engine: https://github.com/EGSECDA/vocaloid-style-mv-pipeline
- Author's kit: the song's official Drive cover folder (stems + lyrics),
  linked from the song's official channels.
