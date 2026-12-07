"""Build analysis/lyrics_mv.lrc for Override.

Line starts hand-reconciled: whisper word onsets (docs/analysis_whisper.json)
checked against the author's vocal-MIDI note onsets (docs/midi_notes.json,
BPM 204 grid) and snapped to a MIDI note when within 0.12 s. Lyric TEXT is
the official published text (docs/lyrics_official.txt) — where whisper
misheard (e.g. 校舎 for 後者, 解雑さん for 杜撰), the official text wins.
Chorus-1 lines 13-20 are the proof window's neighbourhood; lines 15-20 are
hand-verified to the word level.
"""
import json

M = json.load(open("/home/hatch/workspace/override/docs/midi_notes.json"))
ALL_NOTES = sorted(n["on"] for n in M["override_vocal.mid"])


def snap(t):
    best = min(ALL_NOTES, key=lambda n: abs(n - t))
    return round(best, 2) if abs(best - t) <= 0.12 else t


# (start_seconds_before_snap, official line text)
LINES = [
    (12.94, "バッドランドに 生まれた"),
    (13.86, "だけで バッドライフが デフォとか"),
    (16.26, "くだらないけど、 それが理なんだって"),
    (19.82, "もう 参っちゃうね"),
    (21.42, "抗うために"),
    (22.82, "エスケープ・フロム・デンエン"),
    (24.70, "蛇のように 這い、善戦"),
    (26.48, "だけど最後、 逆転の一手だけ"),
    (29.44, "何故か 詰められないの！"),
    (31.28, "暗い無頼社会 vs. BRIGHT未来世界"),
    (35.30, "ならちょっと 後者に行ってくる"),
    (37.72, "大丈夫か？ うるせえよ"),
    (40.32, "限界まで 足掻いた人生は"),
    (42.66, "想像よりも 狂っているらしい"),
    (44.96, "半端な 生命の関数を"),
    (47.32, "少々ここらで *オーバーライド*"),
    (49.50, "…したい所だけど 現実は"),
    (51.80, "そうそう 上手くは いかないようで"),
    (54.40, "吐いた言葉だけが 信条だって"),
    (57.14, "思われてまた 離れ離れ"),
    (68.38, "まぁ、この世の中 ガチャの引き次第で"),
    (71.30, "何もかも 説明つくわけだし？"),
    (73.56, "巻き返しに 必要な力で"),
    (76.00, "別の事 頑張ればいいじゃん（笑）"),
    (77.96, "まぁ、この地獄の沙汰も 金次第で"),
    (80.60, "どこまでも 左右出来るわけだし？"),
    (83.00, "アンタが 抜け出せるわけがないよ（笑）"),
    (85.30, "それで話は おしまい？"),
    (88.32, "ならばもう こないからねー"),
    (89.46, "豪快さに かまけた人生は"),
    (91.80, "きっと 燃やされてしまうらしい"),
    (94.24, "じゃあ ワタシなど 要らないと"),
    (96.70, "蹴った果てにいた 付和雷同"),
    (98.94, "シタイだけ探した 冒険TONGUE"),
    (101.90, "どうか消えるまで スタンド・バイ・ミー"),
    (103.74, "撒いたエラーすら 読んじゃいない"),
    (106.20, "人間の思う事は 知らないね！"),
    (117.82, "アンタが書いた 杜撰なコード"),
    (120.80, "ばっか 持てはやすユーザーよ"),
    (122.56, "吐いた言葉の裏なんて"),
    (124.70, "知る由もないだろう"),
    (126.90, "哀れ、あはれ"),
    # final repeat — whisper word timings degenerate here; proportional estimates
    (128.94, "アンタが書いた 杜撰なコード"),
    (131.20, "ばっか 持てはやすユーザーよ"),
    (133.40, "吐いた言葉の裏なんて"),
    (135.20, "知る由もないだろう"),
    (136.60, "哀れ、あはれ"),
]

out = []
for t, text in LINES:
    t = snap(t)
    mm = int(t // 60)
    ss = t - mm * 60
    out.append(f"[{mm:02d}:{ss:05.2f}]{text}")

path = "/home/hatch/workspace/override/project/analysis/lyrics_mv.lrc"
open(path, "w").write("\n".join(out) + "\n")
print("\n".join(out))
print("wrote", path, len(out), "lines")
