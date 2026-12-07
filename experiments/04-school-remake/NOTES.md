# 04 — The school remake (a documented dead end)

**Song:** Chopil — "Lucky Bon Bon" (203 s).

## Goal

Remake the full MV under the director's new rules, issued after experiment
03:

1. **No character at all.** Typography + backgrounds carry the film.
2. **All old backgrounds discarded.** New theme: a Japanese school —
   hallway, classroom, library, schoolyard, and more.
3. **Daylight only** — morning, noon, afternoon. No night scenes.
4. Backgrounds must look like realistic anime background art — sunlight,
   real shadows, spatial depth that reads "like 3D" — and must feel alive,
   not like stiff flat plates.

## Method

- Ten new plates were generated at 2352×1008 (21:9, wider than the frame so
  the camera has real room to travel): genkan/shoe lockers (morning),
  hallway (morning god-rays), classroom (morning / noon / golden hour),
  library (noon), schoolyard (noon), staircase (afternoon), rooftop
  (afternoon), school gate (afternoon). All ten passed QA: no people, no
  night, directional sunlight + cast shadows + foreground/mid/background
  depth on every plate.
- A daylight arc mapped them across the 11 sections (morning → noon →
  afternoon; choruses on the brightest, most open plates; the bridge on the
  warmest). No plate repeats in adjacent sections.
- Aliveness was implemented in-engine: continuous eased camera travel inside
  every plate; animated volumetric light-shaft fans with drifting dust
  motes; window-light shimmer; huge soft cloud-shadows drifting across the
  schoolyard; a slowly shifting sky grade. No plate is static for more than
  a beat.
- A 30 s proof (the Chorus 1 window, 41.74–71.74 s) was rendered locally
  (Colab still in its outage) and verified: 900 frames, exactly 30.000 s.
  The proof followed the full-film mapping exactly, so a verdict on it would
  transfer.

## Result

**The proof was delivered — and the direction was killed anyway.**

1. The director's verdict on the generated plates: *"background kurang
   cocok"* — they didn't match his taste. He decided to curate replacements
   from Pixiv himself (slot list, sizes, and Japanese search tags were
   prepared for him).
2. Then the deeper objection arrived, and it killed not just these plates
   but the approach: **even with his own images, a still background that has
   to sync with the song becomes annoying.** The problem was never only the
   artwork — it was asking still images to perform to music.

## What we learned

- Taste-critical art direction cannot be delegated to a generator and
  defended with a QA checklist. Every plate "passed" — and the set still
  felt wrong to the person whose film it was.
- The sync burden is the real design flaw: stills + sync pressure =
  annoyance, regardless of image quality. This is the experiment that forced
  the lab's core idea (see the main README): **decouple** — typography
  carries sync, scenes carry mood and continuous life.
- The weakest plate (the staircase — muted, shallow depth) is a footnote;
  the concept died before craft became the issue.

## Key files / links

- The full section→plate mapping survives in the project archive
  (`remake/MAPPING.md`) and is summarised above; the plates themselves are
  not redistributed.
