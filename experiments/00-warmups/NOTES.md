# 00 — Warm-ups: VS Code lyric videos & Lytune trials

**Period:** early December 2026, before the anime-MV line began.

## Goal

Learn what makes a lyric video feel *alive* instead of like a slideshow, and
build a repeatable proof-first workflow.

## What was tried

**Nick Jonas — "Introducing Me" (VS Code kinetic lyric video).** A fake
code-editor world — typing lyrics, a moving 3D camera, parallax, reflections —
rendered with a real WebGL engine on a Colab T4. Three versions were
delivered; the final was a full engine rebuild at 60 fps with a 120 fps
master. A known, accepted caveat: at exactly 60.0 s the terminal "✓ done"
moment doesn't land (the ending fade starts first) — a trade-off the director
chose knowingly.

**PIXY — "Legacy" (theme tuning + engine trials).**

- **"Midnight Slate" theme** — after the first film read as a black void with
  a blank lower frame, the engine was modified at shader/shell level: an
  ambient deep-blue glow in the compositor's final pass, the editor surface
  lifted to slate `#0d1117`, a sky-blue accent, a stronger reflection, and a
  terminal that is alive from t = 0. Approved by the director and saved as a
  reusable template. Full 60 s film delivered (60 fps + 120 fps master).
- **Multi-scene proofs** — inspired by a kinetic-typography reference, two
  hand-built (PIL) multi-scene proofs were made. Verdict: *stiff*. Root
  cause identified: per-frame PIL rendering vs real browser easing.
- **Lytune trials** — [josskixg/lytune](https://github.com/josskixg/lytune)
  (HTML5 studio, Chromium CDP capture) rendered four 15 s variants locally
  in ~2 min each. Its `vscode-cinema` variant was the strongest (a real macro
  camera following the caret). Motion was visibly less stiff than the PIL
  pipeline — confirming the browser-engine hypothesis.

## What we learned

- Static backgrounds with only the text moving are not enough: the frame
  needs full-scene motion — camera, parallax, animated light.
- The frame must feel *composed and full from the first second*; dead black
  space is a defect, not a style.
- Proof-first works: short proof → explicit verdict → full render.
- Render-time estimates from this era were repeatedly optimistic; later
  projects budget conservatively and render in chunks.

## Key files / links

- Lytune: https://github.com/josskixg/lytune
- Songs: Nick Jonas — "Introducing Me"; PIXY — "Legacy"
  (https://youtu.be/-45OLcuu4lA)
