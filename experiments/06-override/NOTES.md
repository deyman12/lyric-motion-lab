# 06 — Override: the full MV, with the owner's own art

**Song:** オーバーライド (Override) — Music & Lyrics: **Yoshida Yasei**
（吉田夜世）; Vocal: **Kasane Teto SV**. 138.495 s, **204 BPM**.
**Source:** https://youtu.be/LLjfal8jCYI

## Goal

A full-song lyric MV in the lab's mature style — kinetic typography over
living 2.5D-animated illustrations — with one decisive change from the
director: **all artwork is his**, curated from Pixiv. (His review of our
generated character art is not printable in full, but "jelek banget" —
*really bad* — is the quotable part. He was right; see experiment 04's
lesson.)

## Inputs

- **The author's Drive kit** (13 files): four off-vocal mixes, the official
  silent MV, hand-part PNGs, a sky background — and `override_vocal.mid` +
  `override_vocal_chorus.mid`, the author's own vocal MIDI.
- **A correction worth recording:** the kit's only Japanese-named text file,
  利用規約.txt, is the **terms of use, not lyrics** — the kit contains no
  lyrics file. The terms permit non-commercial use with Yoshida Yasei
  credited by name; the film credits him. The lyric text used is the
  **official published lyrics** (YouTube description text, cross-checked
  against JOYSOUND, KKBOX and Sekaipedia — all agree).
- **Timing ground truth:** the vocal MIDI runs at exactly 204 BPM
  (294117 µs/beat, 480 ticks/beat); its note onsets are the mora grid. Line
  starts were reconciled between MIDI onsets and faster-whisper word
  timestamps; whisper's many mishearings were overridden by the official
  text everywhere. Full timed sheet: 47 lines.
- **Art:** 3 illustrations for the proof, then 10 more for the full build —
  **13 total**, all Kasane Teto, all supplied by the director. Not included
  in this repo (see the copyright policy in the main README).

## Method

- **Proof first (as always):** a 15 s window on Chorus 1 — 44.94–59.94 s,
  starting exactly on the bar-39 downbeat, covering the six central chorus
  lines including the title hook 「少々ここらでオーバーライド」. Three
  illustrations, ~5 s each, crossfaded. Director's verdict: **"perfect"** —
  full build approved, with the 10 additional illustrations arriving in the
  same message.
- **Plates:** every illustration normalised to exactly 1920×1080 by the
  plate builder (`animator/override/build_plates*.py`) — artwork whole,
  un-cropped, un-stretched, over a blurred extension of itself. 21 plates in
  total (13 images + 8 panel sub-plates cropped from the two 4-panel
  strips), all dimension-verified.
- **Animation:** the Living Scene machinery, hardened — red-mask hair/drill
  sway with root→tip lag, remap blinks where the art's eyes are open,
  breathing, fg/bg parallax, sparkle motes + petals, warm light wash, and
  the gust envelope on the 204 BPM downbeat grid (hair tips ≈4.5 px at calm,
  ≈13 px on gusts). Multi-figure images got per-figure hair zones; the
  panel strips became rapid micro-scenes, one panel per line pair. What
  couldn't animate honestly, didn't: the laughing image's eyes are closed
  in the art (sway + breathing only), and the chef image's source is only
  740×690 — the softest plate in the set, noted rather than hidden.
- **Typography:** JIZURA in a new **"crimson"** style (deep red / white /
  black, glitch 0.55, chroma 0.65, motion 0.9) — deliberately not the candy
  palette of Lucky Bon Bon. Quiet lines use the centre-free plan so faces
  stay clear.
- **Chorus 1 is the approved proof, copied 1:1** into the full film (plus a
  0.21 s continuation rendered with the proof's own scene code).

### Section → image mapping

| Song time | Segment | Image | Why |
|---|---|---|---|
| 0.00–12.94 | Intro | loose hair close-up | Dreamy, calm — a soft title-card opener |
| 12.94–31.28 | Verse 1 | grimacing wink | The verse's defiant, exasperated attitude |
| 31.28–40.29 | Pre-Chorus 1 | chibi bunny-maid (annoyed) | For the "dark rogue society vs BRIGHT future" lines and the shouted 「うるせえよ」 |
| 40.29–44.94 | Build | manic laugh | "Crazier than you imagined" gets the craziest grin |
| 44.94–59.94 | **Chorus 1** | cheek-pinch → cooking → blush | **The approved proof, verbatim** |
| 60.15–68.38 | Break | chef + baguette | Playful palate cleanser; food pair with "cooking", non-adjacent |
| 68.38–89.41 | Verse 2 + PC2 | outfit strip ×4 panels | One panel per line pair — a costume change per snarky line |
| 89.41–98.82 | Chorus 2a | flustered pink | The rejection-anxiety peak |
| 98.82–108.60 | Chorus 2b | costume strip ×4 panels | Rapid-fire micro-scenes for the name-checking passage |
| 108.60–117.82 | Bridge | bunny waitress (full body) | Calmest image, slowest camera in the film |
| 117.82–126.91 | Final chorus | trio with ice cream | The most joyful, open image for the final entrance |
| 126.91–138.50 | Finale | manic laugh (reprise) | Bookend for the mocking 「哀れ、あはれ」 ending; credits roll over her |

Rules honoured: every image used at least once; no image repeats in
adjacent segments.

### Render survival story

- Colab: the one permitted attempt failed (`Service Unavailable` — the
  outage pattern from experiment 03). Local route, no retries.
- Background animation: all **4,155 frames** rendered in ~50 min (two
  parallel processes).
- Engine render, attempt 1 (parallel MP4 chunks): two chunks died with the
  browser target crashing — the same failure class as the proof's
  multi-worker crash — and their partial MP4s were lost.
- Engine render, attempt 2 (the winner): **PNG-sequence output + the
  auto-resume supervisor** (`animator/override/render_supervisor.py`) —
  500-frame launches at ~0.40 fps, 9 launches, ≈**3 h 10 min** total, zero
  frames lost, surviving two runtime restarts by resuming from the first
  missing frame.
- Review gate before encoding: per-section contact sheets — legibility
  good, quiet-line faces clear, no chunk seams (a PNG sequence has none by
  construction).

## Result

**Delivered and independently verified:** master 1920×1080, 30 fps,
**4,155 frames, exactly 138.500 s**, H.264 + AAC (CRF 15, 906 MB), plus a
CRF 23 share encode. A 30 s Chorus 1 cut from this film is distributed as a
sample via GitHub Releases (see `samples/`).

Known soft spots, disclosed with the delivery: one transitional frame has
low-contrast small text over a chin; loud chorus lines put large type across
parts of faces (the approved proof's grammar, kept deliberately); the chef
plate is soft (small source).

## What we learned

- **The workflow converged.** Proof → verdict → full build, MIDI-grade
  timing, curated art, decoupled scene life, deterministic chunked renders:
  this is the lab's pipeline in its final form, and it survived everything
  the infrastructure threw at it.
- An author's kit (stems + vocal MIDI + clear terms) is worth more than any
  tool in the chain. Check what the .txt files actually are before assuming.
- "Lossless" requests deserve an honest answer: the 906 MB CRF 15 master
  *is* the practical lossless; true CRF 0 would be several GB of nothing
  extra you can see.

## Key files / links

- Code: `animator/override/` and `animator/timing-helpers/` in this repo.
- Engine: https://github.com/EGSECDA/vocaloid-style-mv-pipeline
- Song: https://youtu.be/LLjfal8jCYI (Yoshida Yasei — "Override",
  Kasane Teto SV)
