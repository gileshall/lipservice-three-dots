# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Giles Hall

"""'Three Dots', an ayre for four voices in the Elizabethan manner, and its singing by Lip Service.

Eight lines of four stresses, each voice a note a syllable in a dotted lilt, then a coda where the
last three words enter one voice after another and close on a major chord. Written in G minor and
sung a minor third lower. Tenor and bass are given where they sound; a man's part is written an
octave higher.
"""
import json, wave
import numpy as np
import lipservice as lip

BPM = 92
KEY = -3                                          # semitones from G minor
BEATS = (0.5, 1.5, 0.5, 1.5, 0.5, 1.5, 0.5, 1)   # a line: upbeat, then long-short three times, and its last note; half a beat of rest after
LINES = [   # the words (a '-' between syllables), then soprano, alto, tenor, bass: a note a syllable
    ("at two past nine I wrote to thee",        (67, 70, 70, 72, 72, 74, 72, 69), (62, 62, 62, 65, 65, 65, 65, 66), (58, 58, 58, 57, 57, 58, 58, 57), (43, 43, 43, 41, 41, 46, 46, 50)),
    ("a feel-ing I had kept in me",             (69, 70, 70, 67, 70, 74, 72, 70), (66, 67, 67, 67, 67, 66, 66, 67), (62, 58, 58, 63, 63, 62, 62, 62), (50, 43, 43, 48, 48, 50, 50, 43)),
    ("three dots a-rose e-lu-sive fair",        (65, 65, 65, 72, 70, 70, 70, 66), (62, 62, 62, 65, 67, 67, 67, 62), (58, 58, 58, 60, 62, 62, 62, 57), (46, 46, 46, 45, 43, 43, 43, 50)),
    ("that trem-bled once and were not there",  (67, 67, 67, 70, 72, 72, 69, 70), (62, 62, 62, 67, 67, 65, 65, 65), (58, 58, 58, 63, 63, 60, 60, 62), (43, 43, 43, 51, 51, 53, 53, 46)),
    ("the night grew late the can-dle low",     (70, 74, 72, 70, 70, 67, 67, 66), (65, 65, 65, 67, 67, 60, 60, 62), (62, 62, 62, 62, 62, 55, 55, 57), (46, 46, 46, 43, 43, 51, 51, 50)),
    ("el-lip-ses come el-lip-ses go",           (69, 70, 70, 72, 72, 69, 69, 67), (66, 67, 67, 67, 67, 66, 66, 62), (57, 62, 62, 63, 63, 62, 60, 58), (50, 43, 43, 48, 48, 50, 50, 43)),
    ("at length thy an-swer found its way",     (67, 70, 70, 72, 72, 74, 74, 74), (62, 65, 65, 65, 65, 65, 65, 66), (58, 62, 62, 57, 57, 58, 58, 57), (46, 46, 46, 41, 41, 50, 50, 50)),
    ("the let-ter kay the let-ter kay",         (70, 70, 69, 69, 69, 72, 72, 69), (62, 67, 67, 66, 66, 67, 67, 66), (58, 62, 62, 62, 62, 63, 63, 62), (43, 43, 43, 50, 50, 48, 48, 50)),
]
CODA = [   # from the last line's upbeat: 22.5 beats each. word note:beats, a '+' between notes sung on one syllable
    ["the 74:0.5", "letter 74:1 72:1", "kay 70:2+72:2+69:1.5", "the 69:0.5", "letter 70:1 72:1", "kay 70:2+69:4+71:6"],
    ["rest 4", "the 67:0.5", "letter 67:1 67:1", "kay 66:2+67:6+66:2+67:6"],
    ["rest 6", "the 63:0.5", "letter 62:1 60:1", "kay 58:2+55:2+57:4+62:6"],
    ["rest 8", "the 50:0.5", "letter 43:1 43:1", "kay 51:2+50:4+43:6"],
]
VOICES = [("Soprano", "cora", KEY), ("Alto", "ada", KEY), ("Tenor", "ben", 12 + KEY), ("Bass", "hal", 12 + KEY)]   # name, Lip Service voice, semitones up
FLOOR = 40   # the bass sings nothing lower (E2); a note the key puts below it goes up an octave
STYLE = {"glide": 9, "motion": "straight", "jitter": 0, "dynamics": 1.3, "breathiness": 0.35, "detune": 10, "spread": 0.055, "breath": 1}


def up(line, by):
    """A coda line with its notes moved by semitones."""
    w = line.split()
    if w[0] == "rest":
        return line
    return w[0] + " " + " ".join("+".join(f"{int(n.split(':')[0]) + by}:{n.split(':')[1]}" for n in tok.split("+")) for tok in w[1:])


def part(v):
    """One voice's song, as Lip Service reads it."""
    by = VOICES[v][2]
    out = [f"%bpm {BPM}", "%rest 0.5"]
    for words, *parts in LINES:
        notes = [f"{(n + 12 if v == 3 and n + KEY < FLOOR else n) + by}:{b:g}" for n, b in zip(parts[v], BEATS)]
        for word in words.split():
            k = word.count("-") + 1
            out.append(word.replace("-", "") + " " + " ".join(notes[:k])); del notes[:k]
        if notes:
            raise ValueError(f"{words!r}: {len(notes)} notes left over")
        out.append("%rest 0.5")
    for line in CODA[v]:
        line = up(line, by)
        if line.startswith("rest") and out[-1].startswith("%rest"):
            out[-1] = f"%rest {float(out[-1].split()[1]) + float(line.split()[1]):g}"
        else:
            out.append("%" + line if line.startswith("rest") else line)
    return "\n".join(out) + "\n"


def piece():
    """The whole piece: four singers seated in a row, in a small room."""
    return {"source": "'Three Dots', an ayre for four voices in the Elizabethan manner, written for this demo.",
            "room": "card", "pan": 0.7, "style": STYLE,
            "parts": [{"name": name, "voice": voice, "gain": 1, "seat": i, "song": part(i)} for i, (name, voice, _) in enumerate(VOICES)]}


def write(path, x, channels):
    with wave.open(path, "wb") as w:
        w.setnchannels(channels); w.setsampwidth(2); w.setframerate(lip.RATE)
        w.writeframes((np.clip(x, -1, 1) * 32767).round().astype("<i2").tobytes())


def score(path):
    json.dump(piece(), open(path, "w"), indent=1)


def mix(path):
    """All four together: what the film is heard with."""
    clip = lip.choir(lip.loads(json.dumps(piece())))
    x = np.asarray(clip.samples, dtype=np.float32).reshape(clip.channels, -1)
    write(path, x.T, clip.channels)


def stem(path, voice):
    """One singer alone, dry and mono, as long as the mix: what that singer's portrait is made to sing.
    The part is sung by itself in a bare room and put where the mix has it."""
    p = piece()
    whole = lip.choir(lip.loads(json.dumps(p)))
    n = np.asarray(whole.samples).reshape(whole.channels, -1).shape[1]
    solo = lip.choir(lip.loads(json.dumps({**p, "parts": [{**p["parts"][voice], "seat": 0}]})), room="bare")
    x = np.asarray(solo.samples, dtype=np.float32).reshape(solo.channels, -1).mean(axis=0)
    start = whole.timing["parts"][voice]["start"]
    x = x[:n - start] * (0.5 / np.abs(x).max())      # one level for every stem: the lip model hears each alone
    y = np.zeros(n, dtype=np.float32)
    y[start:start + x.size] = x
    write(path, y, 1)


def timing(path):
    """What Lip Service says of how it sang each part: where it starts, how far off the beat and the pitch, and every breath."""
    clip = lip.choir(lip.loads(json.dumps(piece())))
    json.dump({"rate": lip.RATE, "parts": [{k: p[k] for k in ("name", "voice", "lag", "shift", "start", "length", "breaths")} for p in clip.timing["parts"]]}, open(path, "w"), indent=1)


def syllables(v):
    """One voice's words as the score times them: (seconds it starts, seconds it lasts, the word), a syllable each. Read from the
    score alone: a beat is 60 / BPM seconds, and nothing is listened to."""
    out, beat = [], 0.0
    for line in part(v).splitlines()[1:]:                          # past the tempo
        word, *notes = line.split()
        if word == "%rest":
            beat += float(notes[0]); continue
        for note in notes:                                         # a '+' ties notes sung on one syllable
            long = sum(float(n.split(":")[1]) for n in note.split("+"))
            out.append((beat * 60 / BPM, long * 60 / BPM, word)); beat += long
    return out


def captions(path):
    """The words as subtitles (SubRip), each line shown while it is sung. The times are the score's."""
    def clock(t):
        return "%02d:%02d:%02d,%03d" % (t // 3600, t // 60 % 60, t % 60, round(t * 1000) % 1000)
    said = [w.replace("-", "").capitalize().replace(" i ", " I ").replace("kay", "K") for w, *_ in LINES]
    spans = [((0.5 + 8 * n) * 60 / BPM, (8 + 8 * n) * 60 / BPM, w) for n, w in enumerate(said)] + [(64.5 * 60 / BPM, 87 * 60 / BPM, "The letter K, the letter K")]
    with open(path, "w") as f:
        for n, (a, b, w) in enumerate(spans, 1):
            f.write(f"{n}\n{clock(a)} --> {clock(b)}\n{w}\n\n")
