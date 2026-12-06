#!/usr/bin/env python3
"""Synthesize horror reading sounds for Komik Jaga Malam with numpy.

Outputs 16-bit mono WAV files at 22050 Hz into app/src/main/res/raw/:
  ambience_loop.wav - ~24 s seamless dark ambience for the reader screen
  knock.wav         - three distant knocks "tok... tok... tok..." with echo
  bell.wav          - one faint distant bell with long decaying echo
  wind.wav          - one slow wind gust swell
No downloads — everything is generated from oscillators and filtered noise.
Run: python3 tools/make_horror_sounds.py
"""
import os
import wave

import numpy as np

SR = 22050
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "app", "src", "main", "res", "raw")
os.makedirs(OUT, exist_ok=True)

rng = np.random.default_rng(1945)


def save(name, x, peak):
    x = np.asarray(x, dtype=np.float64)
    m = np.max(np.abs(x)) if len(x) else 0.0
    if m > 0:
        x = x / m * peak
    pcm = (np.clip(x, -1.0, 1.0) * 32767).astype("<i2")
    path = os.path.join(OUT, name + ".wav")
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    print(f"{name}.wav  {len(x) / SR:.2f}s  peak={peak}")


def t_of(dur):
    return np.arange(int(SR * dur)) / SR


def moving_avg(x, win):
    if win <= 1:
        return x
    kernel = np.ones(win) / win
    return np.convolve(x, kernel, mode="same")


def fft_lowpass(x, fc):
    X = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(len(x), 1.0 / SR)
    H = 1.0 / (1.0 + (freqs / fc) ** 2)
    return np.fft.irfft(X * H, len(x))


def fft_highpass(x, fc):
    X = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(len(x), 1.0 / SR)
    H = (freqs / fc) ** 2 / (1.0 + (freqs / fc) ** 2)
    return np.fft.irfft(X * H, len(x))


def add_echo(x, taps):
    """taps: list of (delay_seconds, gain). Returns signal with echo copies added."""
    y = x.copy()
    for delay, gain in taps:
        n = int(delay * SR)
        if n < len(y):
            y[n:] += x[:-n] * gain
    return y


# ---------------------------------------------------------------- ambience_loop
LOOP = 24.0
TAIL = 3.0
total = LOOP + TAIL
t = t_of(total)

# Low drone: root A1 55 Hz (1320 cycles per loop -> phase-continuous),
# octave, and a tense minor-2nd partial (58.25 Hz) kept very low in the mix.
drone = (0.50 * np.sin(2 * np.pi * 55.0 * t)
         + 0.18 * np.sin(2 * np.pi * 110.0 * t)
         + 0.05 * np.sin(2 * np.pi * 58.25 * t)
         + 0.02 * np.sin(2 * np.pi * 233.08 * t))

# Slow swell chord (Am tones) breathing once per loop.
swell_env = (0.5 + 0.5 * np.sin(2 * np.pi * t / LOOP - np.pi / 2)) ** 2
swell = np.zeros(len(t))
for f in (110.0, 130.81, 164.81):
    swell += np.sin(2 * np.pi * f * t + f) * 0.06
swell *= swell_env

# Soft wind breathing: filtered noise, LFO periods divide the loop (12 s, 24 s).
noise = rng.standard_normal(len(t))
wind_lo = fft_lowpass(noise, 380.0)
wind_lo *= 0.11 * (0.5 + 0.5 * np.sin(2 * np.pi * t / 12.0)) ** 1.5
wind_hi = fft_lowpass(noise, 900.0)
wind_hi *= 0.03 * (0.5 + 0.5 * np.sin(2 * np.pi * t / LOOP + 1.3)) ** 2

amb = (drone + swell + wind_lo + wind_hi)
amb *= 0.9 + 0.1 * np.sin(2 * np.pi * t / LOOP)

# Seamless loop: equal-power crossfade of the tail into the head.
n_loop = int(LOOP * SR)
n_tail = int(TAIL * SR)
head = amb[:n_loop].copy()
tailseg = amb[n_loop:n_loop + n_tail]
fade = np.arange(n_tail) / n_tail
head[:n_tail] = (head[:n_tail] * np.cos(fade * np.pi / 2)
                 + tailseg * np.sin(fade * np.pi / 2))
save("ambience_loop", head, peak=0.30)

# ---------------------------------------------------------------- knock
dur = 2.6
t = t_of(dur)


def one_knock(kdur=0.35):
    tt = t_of(kdur)
    k = np.log(65.0 / 170.0) / kdur
    phase = 2 * np.pi * 170.0 * (np.exp(k * tt) - 1) / k
    body = np.sin(phase) * np.exp(-tt * 26.0) * np.minimum(1.0, tt / 0.002)
    click = moving_avg(rng.standard_normal(len(tt)), 6) * np.exp(-tt * 110.0)
    return body * 0.9 + click * 0.35


dry = np.zeros(len(t))
kn = one_knock()
for start, gain in ((0.25, 1.0), (1.10, 0.9), (2.00, 0.8)):
    i0 = int(start * SR)
    dry[i0:i0 + len(kn)] += kn * gain
knock = add_echo(dry, [(0.11, 0.30), (0.23, 0.18), (0.37, 0.10)])
knock = moving_avg(knock, 4)  # dull it a touch: distant, through a door
save("knock", knock, peak=0.40)

# ---------------------------------------------------------------- bell
dur = 4.2
t = t_of(dur)
f0 = 392.0
bell_sig = np.zeros(len(t))
i0 = int(0.10 * SR)
tt = t_of(dur - 0.10)
for ratio, gain, decay in ((1.00, 1.00, 1.1), (2.02, 0.55, 1.8), (2.74, 0.35, 2.8),
                           (3.76, 0.20, 4.2), (5.40, 0.08, 6.5)):
    bell_sig[i0:] += (np.sin(2 * np.pi * f0 * ratio * tt)
                      * np.exp(-tt * decay) * gain)
strike = fft_highpass(rng.standard_normal(len(tt)), 2000.0) * np.exp(-tt * 160.0)
bell_sig[i0:] += strike * 0.12
bell_sig = add_echo(bell_sig, [(0.28, 0.16), (0.57, 0.08)])
save("bell", bell_sig, peak=0.35)

# ---------------------------------------------------------------- wind
dur = 5.0
t = t_of(dur)
gust = fft_highpass(fft_lowpass(rng.standard_normal(len(t)), 800.0), 120.0)
env = np.sin(np.pi * t / dur) ** 1.5
wobble = 0.85 + 0.15 * np.sin(2 * np.pi * 1.3 * t) * np.sin(2 * np.pi * 0.37 * t)
save("wind", gust * env * wobble, peak=0.40)

print("done ->", OUT)
