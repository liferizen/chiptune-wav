import math
import random
import struct
import sys


RATE = 44100
SEMITONES = {"C": -9, "D": -7, "E": -5, "F": -4, "G": -2, "A": 0, "B": 2}


def note_to_hz(token):
    t = token.strip().upper()
    if t in ("R", "-", "_"):
        return 0.0
    letter = t[0]
    idx = 1
    shift = 0
    if idx < len(t) and t[idx] in "#B":
        shift = 1 if t[idx] == "#" else -1
        idx += 1
    octave = int(t[idx:])
    semi = SEMITONES[letter] + shift + (octave - 4) * 12
    return 440.0 * (2.0 ** (semi / 12.0))


def osc_sample(kind, phase):
    p = phase % 1.0
    if kind == "sine":
        return math.sin(2.0 * math.pi * p)
    if kind == "square":
        return 1.0 if p < 0.5 else -1.0
    if kind == "saw":
        return 2.0 * p - 1.0
    if kind == "tri":
        return 4.0 * abs(p - 0.5) - 1.0
    if kind == "noise":
        return random.uniform(-1.0, 1.0)
    return 0.0


def adsr(t, dur, a=0.01, d=0.06, s=0.65, r=0.05):
    if t < a:
        return t / max(1e-5, a)
    if t < a + d:
        return 1.0 - (1.0 - s) * ((t - a) / max(1e-5, d))
    if t < dur - r:
        return s
    rem = max(0.0, dur - t)
    return s * (rem / max(1e-5, r))


def lowpass(samples, cutoff_hz=3500.0):
    rc = 1.0 / (2.0 * math.pi * cutoff_hz)
    dt = 1.0 / RATE
    alpha = dt / (rc + dt)
    out = []
    prev = 0.0
    for x in samples:
        prev = prev + alpha * (x - prev)
        out.append(prev)
    return out


def render_track(pattern, wave="square", vol=0.35, bpm=135):
    beat_sec = 60.0 / bpm
    buf = []
    for item in pattern.split():
        if ":" in item:
            note_s, beats_s = item.split(":", 1)
            dur = float(beats_s) * beat_sec
        else:
            note_s, dur = item, 0.5 * beat_sec

        hz = note_to_hz(note_s)
        n_samples = int(dur * RATE)
        phase = 0.0
        step = hz / RATE
        for i in range(n_samples):
            if hz == 0.0:
                buf.append(0.0)
                continue
            t = i / RATE
            env = adsr(t, dur)
            buf.append(osc_sample(wave, phase) * env * vol)
            phase += step
    return buf


def mix_tracks(tracks):
    n = max(len(t) for t in tracks)
    out = [0.0] * n
    for tr in tracks:
        for i, v in enumerate(tr):
            out[i] += v
    return [max(-0.98, min(0.98, x)) for x in out]


def write_wav(path, samples):
    pcm = bytearray()
    for s in samples:
        pcm.extend(struct.pack("<h", int(s * 32767)))
    data_sz = len(pcm)
    hdr = struct.pack(
        "<4sI4s4sIHHIIHH4sI",
        b"RIFF",
        36 + data_sz,
        b"WAVE",
        b"fmt ",
        16,
        1,
        1,
        RATE,
        RATE * 2,
        2,
        16,
        b"data",
        data_sz,
    )
    with open(path, "wb") as f:
        f.write(hdr)
        f.write(pcm)


def main():
    lead = "E5:0.5 G5:0.5 A5:0.5 R:0.5 E5:0.5 G5:0.5 B5:0.25 A5:0.75 E5:0.5 G5:0.5 A5:0.5 R:0.5 G5:0.5 E5:1.0"
    bass = "A2:1 A2:1 F2:1 G2:1 A2:1 C3:1 G2:1 E2:1"
    t1 = lowpass(render_track(lead, wave="square", vol=0.30, bpm=140), cutoff_hz=3200.0)
    t2 = render_track(bass, wave="tri", vol=0.45, bpm=140)
    mixed = mix_tracks([t1, t2])
    out_path = sys.argv[1] if len(sys.argv) > 1 else "beat.wav"
    write_wav(out_path, mixed)
    print(f"записал {out_path} ({len(mixed) / RATE:.2f} сек)")


if __name__ == "__main__":
    main()
