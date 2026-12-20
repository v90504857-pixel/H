#!/usr/bin/env python3
"""
Find the pauses in a voiceover and (optionally) align a transcript to them.

  python tools/audio_pauses.py assets/voiceover.mp3
  python tools/audio_pauses.py assets/voiceover.mp3 --text transcript.txt      # sentences, one per line (or normal prose)

Prints (1) every pause, (2) a ready-to-paste PHRASES list for story.py with start/end times,
(3) warnings where the speaking speed looks wrong (=> the alignment needs a manual look).

HOW TO VERIFY BY HAND (always do this):  a narrator speaks ~2.5-3.5 words per second.
A phrase whose words/second is outside 1.8-4.5 is aligned to the wrong pauses -> shift its boundary to the neighbouring pause.
Pauses of 0.4-0.6 s are usually sentence ends, 0.2-0.35 s are commas.
"""
import argparse, math, re, subprocess, sys


def run_silence(path, db, mind):
    out = subprocess.run(["ffmpeg", "-v", "info", "-i", path, "-af", f"silencedetect=noise={db}dB:d={mind}", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    dur = re.search(r"Duration: (\d+):(\d+):([\d.]+)", out)
    dur = int(dur.group(1)) * 3600 + int(dur.group(2)) * 60 + float(dur.group(3))
    st = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", out)]
    en = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", out)]
    return dur, [(max(a, 0.0), b) for a, b in zip(st, en)], st, en


def syl(s):
    n = 0
    for w in re.findall(r"[A-Za-z']+", s):
        g = re.findall(r"[aeiouy]+", w.lower()); k = max(1, len(g))
        if w.lower().endswith("e") and k > 1:
            k -= 1
        n += k
    n += 2 * len(re.findall(r"\d+", s))
    return max(n, 1)


def sentences(text):
    text = re.sub(r"\s+", " ", text.strip())
    parts = re.split(r"(?<=[.!?])\s+", text)
    return [p.strip() for p in parts if p.strip()]


def align(sents, pauses, dur, speech0, speech1, beta=1.5):
    n, m = len(sents), len(pauses)
    sy = [syl(s) for s in sents]
    rate = (speech1 - speech0) * 0.88 / sum(sy)
    exp = [x * rate for x in sy]
    INF = 1e18
    # best[i][j] = min cost for sentences 0..i with sentence i ending at pause j (j index) ; i=n-1 ends at speech1
    best = [[INF] * m for _ in range(n)]
    back = [[-1] * m for _ in range(n)]
    for j in range(m):
        L = pauses[j][0] - speech0
        if L > 0.4:
            best[0][j] = math.log(L / exp[0]) ** 2 - beta * (pauses[j][1] - pauses[j][0])
    for i in range(1, n - 1):
        for j in range(m):
            for k in range(j):
                if best[i - 1][k] >= INF:
                    continue
                L = pauses[j][0] - pauses[k][1]
                if L < 0.4:
                    continue
                c = best[i - 1][k] + math.log(L / exp[i]) ** 2 - beta * (pauses[j][1] - pauses[j][0])
                if c < best[i][j]:
                    best[i][j] = c; back[i][j] = k
    if n == 1:
        return [(speech0, speech1)]
    bj, bc = -1, INF
    for j in range(m):
        if best[n - 2][j] >= INF:
            continue
        L = speech1 - pauses[j][1]
        if L < 0.4:
            continue
        c = best[n - 2][j] + math.log(L / exp[n - 1]) ** 2
        if c < bc:
            bc, bj = c, j
    if bj < 0:
        raise SystemExit("could not align - check the transcript matches the audio")
    js = [bj]
    for i in range(n - 2, 0, -1):
        js.append(back[i][js[-1]])
    js = js[::-1]
    spans = []
    start = speech0
    for j in js:
        spans.append((start, pauses[j][0])); start = pauses[j][1]
    spans.append((start, speech1))
    return spans


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("audio"); ap.add_argument("--text"); ap.add_argument("--db", type=float, default=-34.0)
    ap.add_argument("--min", type=float, default=0.2)
    a = ap.parse_args()
    dur, pauses, st, en = run_silence(a.audio, a.db, a.min)
    speech0 = 0.0
    if pauses and pauses[0][0] <= 0.05:
        speech0 = pauses[0][1]; pauses = pauses[1:]
    speech1 = dur
    if pauses and pauses[-1][1] >= dur - 0.1:
        speech1 = pauses[-1][0]; pauses = pauses[:-1]
    print(f"duration {dur:.2f}s  speech {speech0:.2f}-{speech1:.2f}s  pauses found: {len(pauses)}\n")
    for s_, e_ in pauses:
        print(f"  pause {s_:7.2f} -> {e_:7.2f}   ({e_ - s_:.2f}s)")
    if not a.text:
        return
    sents = sentences(open(a.text, encoding="utf-8").read())
    cand = [p for p in pauses if p[1] - p[0] >= 0.26]
    spans = align(sents, cand, dur, speech0, speech1)
    print("\nPHRASES = [")
    for s, (t0, t1) in zip(sents, spans):
        wps = len(s.split()) / max(t1 - t0, 0.01)
        flag = "   # CHECK: words/sec = %.1f" % wps if not (1.8 <= wps <= 4.5) else ""
        inner = [p for p in pauses if t0 < p[0] and p[1] < t1]
        print(f'    ({s!r}, {t0:.2f}, {t1:.2f}, set()),{flag}')
        if inner:
            print("      # inner pauses: " + ", ".join(f"{p[0]:.2f}-{p[1]:.2f}" for p in inner))
    print("]")


if __name__ == "__main__":
    main()
