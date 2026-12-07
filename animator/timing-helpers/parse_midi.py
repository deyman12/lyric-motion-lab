import json
import mido

TPB = 480
TEMPO = 294117  # us per beat, from set_tempo in both files


def notes(path):
    mid = mido.MidiFile(path)
    out = []
    for tr in mid.tracks:
        t = 0
        ons = {}
        for msg in tr:
            t += msg.time
            if msg.type == "note_on" and msg.velocity > 0:
                ons.setdefault(msg.note, []).append(t)
            elif msg.type in ("note_off", "note_on"):
                if msg.note in ons and ons[msg.note]:
                    on = ons[msg.note].pop(0)
                    sec_on = mido.tick2second(on, TPB, TEMPO)
                    sec_off = mido.tick2second(t, TPB, TEMPO)
                    out.append({"note": msg.note, "on": round(sec_on, 4), "off": round(sec_off, 4)})
    return sorted(out, key=lambda n: n["on"])


res = {}
for name in ["override_vocal.mid", "override_vocal_chorus.mid"]:
    ns = notes(f"/home/hatch/workspace/override/drive_kit/{name}")
    res[name] = ns
    print(name, len(ns), "notes; first on", ns[0]["on"], "last off", ns[-1]["off"])
    # phrase gaps > 0.8s
    phrases = []
    cur = [ns[0]]
    for a, b in zip(ns, ns[1:]):
        if b["on"] - a["off"] > 0.8:
            phrases.append(cur)
            cur = [b]
        else:
            cur.append(b)
    phrases.append(cur)
    print(" phrases:", len(phrases))
    for p in phrases:
        print(f"   {p[0]['on']:7.2f} - {p[-1]['off']:7.2f}  ({len(p)} notes)")
json.dump(res, open("/home/hatch/workspace/override/docs/midi_notes.json", "w"), indent=1)
