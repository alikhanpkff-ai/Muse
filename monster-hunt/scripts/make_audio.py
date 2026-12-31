#!/usr/bin/env python3
"""
Original synthesized sound design + music for a 15-second dark-fantasy
monster-hunting cinematic. No samples: every sound is generated here
from oscillators, filtered noise, envelopes and a synthetic reverb IR.

Beats
  0-3s   dark forest: wind, distant birds/insects fading, low rumble,
         heavy distant footsteps approaching
  3-6s   creature reveal: deep layered roar + breath
  6-11s  attack: whooshes, impact thuds, debris/wood crack, hunter
         dodge whoosh, second roar
  11-15s final confrontation: rising tense strings/pad, heartbeat pulse,
         sword/armor shing, final powerful hit + reverb tail to 15.0s

Output: assets/audio/soundtrack.wav, 48 kHz stereo, exactly 15.0 s,
~ -14 LUFS integrated, peak <= -1 dBFS.
"""
import os
import numpy as np
from scipy import signal
from scipy.io import wavfile
from scipy.ndimage import maximum_filter1d

SR = 48000
DUR = 15.0
N = int(SR * DUR)
rng = np.random.default_rng(20261231)

master = np.zeros((N, 2), dtype=np.float64)
reverb_send = np.zeros((N, 2), dtype=np.float64)


# ---------------------------------------------------------------- helpers
def t_axis(n):
    return np.arange(n) / SR


def env(n, attack=0.01, decay=None, release=0.05, sustain=1.0):
    """Attack -> optional exp decay to sustain -> release to zero."""
    e = np.ones(n)
    a = max(1, int(attack * SR))
    e[:a] *= np.linspace(0, 1, a) ** 1.5
    if decay is not None:
        d = int(decay * SR)
        seg = np.arange(min(d, n))
        e[:len(seg)] *= sustain + (1 - sustain) * np.exp(-3.0 * seg / max(d, 1))
    r = max(1, int(release * SR))
    if r < n:
        e[-r:] *= np.linspace(1, 0, r) ** 1.5
    return e


def pan_gains(pan):
    """Equal-power pan, pan in [-1, 1]."""
    ang = (pan + 1) * np.pi / 4
    return np.cos(ang), np.sin(ang)


def add(sig, start, pan=0.0, gain=1.0, reverb=0.0, pan_end=None):
    """Add mono (or stereo) signal at `start` seconds."""
    s0 = int(start * SR)
    if s0 >= N:
        return
    if sig.ndim == 1:
        if pan_end is None:
            gl, gr = pan_gains(pan)
            stereo = np.column_stack([sig * gl, sig * gr])
        else:  # moving pan
            pans = np.linspace(pan, pan_end, len(sig))
            ang = (pans + 1) * np.pi / 4
            stereo = np.column_stack([sig * np.cos(ang), sig * np.sin(ang)])
    else:
        stereo = sig.copy()
    end = min(N, s0 + len(stereo))
    seg = stereo[:end - s0] * gain
    master[s0:end] += seg
    if reverb > 0:
        reverb_send[s0:end] += seg * reverb


def filt(x, kind, freq, order=4):
    sos = signal.butter(order, freq, btype=kind, fs=SR, output="sos")
    return signal.sosfilt(sos, x)


def band(x, lo, hi, order=4):
    sos = signal.butter(order, [lo, hi], btype="band", fs=SR, output="sos")
    return signal.sosfilt(sos, x)


def noise(n):
    return rng.standard_normal(n)


def brown(n):
    x = np.cumsum(rng.standard_normal(n))
    x -= np.linspace(x[0], x[-1], n)
    return x / (np.max(np.abs(x)) + 1e-9)


def norm(x, peak=1.0):
    m = np.max(np.abs(x)) + 1e-12
    return x / m * peak


# ---------------------------------------------------------------- elements
def wind(dur=15.0):
    n = int(dur * SR)
    t = t_axis(n)
    out = np.zeros((n, 2))
    for ch in range(2):
        x = filt(noise(n), "low", 420)
        x = norm(x)
        lfo = 0.55 + 0.45 * np.sin(2 * np.pi * 0.11 * t + ch * 1.7) \
              * np.sin(2 * np.pi * 0.043 * t + 1.0)
        # strong in the forest opening, recedes under the action, back in tail
        shape = np.interp(t, [0, 3, 6, 11, 14, 15],
                          [0.5, 1.0, 0.45, 0.35, 0.3, 0.15])
        out[:, ch] = x * lfo * shape
    # faint whistling gusts through branches
    gust = band(noise(n), 700, 1600)
    gust *= (0.5 + 0.5 * np.sin(2 * np.pi * 0.07 * t)) ** 3
    gust *= np.interp(t, [0, 3, 6, 15], [0.4, 1.0, 0.25, 0.1])
    out[:, 0] += norm(gust) * 0.25
    out[:, 1] += norm(np.roll(gust, 4000)) * 0.25
    return out * env(n, attack=0.8, release=0.4)[:, None]


def bird_chirp(f0, f1, dur=0.16):
    n = int(dur * SR)
    t = t_axis(n)
    freq = np.linspace(f0, f1, n) + 300 * np.sin(2 * np.pi * 28 * t)
    phase = 2 * np.pi * np.cumsum(freq) / SR
    return np.sin(phase) * env(n, attack=0.02, release=0.06)


def insects(dur=3.2):
    n = int(dur * SR)
    t = t_axis(n)
    x = np.sin(2 * np.pi * 5400 * t) * (0.5 + 0.5 * np.sin(2 * np.pi * 23 * t)) ** 2
    x += 0.6 * np.sin(2 * np.pi * 6700 * t + 1) * (0.5 + 0.5 * np.sin(2 * np.pi * 31 * t)) ** 2
    fade = np.interp(t, [0, 1.5, 3.2], [1.0, 0.55, 0.0])  # silenced by approach
    return x * fade * env(n, attack=0.4, release=0.2)


def footstep(gain=1.0):
    n = int(0.55 * SR)
    t = t_axis(n)
    freq = 95 * np.exp(-t * 6) + 38
    thump = np.sin(2 * np.pi * np.cumsum(freq) / SR) * np.exp(-t * 9)
    crunch = filt(noise(n), "low", 900) * np.exp(-t * 22)
    twig = band(noise(n), 1800, 4500) * np.exp(-t * 45)
    return norm(thump + 0.5 * norm(crunch) + 0.18 * norm(twig)) * gain


def roar(dur=2.6, f_base=68.0, bright=1.0):
    """Layered creature roar: gliding harmonic stack + growl AM +
    formant-filtered noise + sub sine."""
    n = int(dur * SR)
    t = t_axis(n)
    # pitch contour: swell up early, then fall away
    f0 = f_base * (0.82
                   + 0.45 * np.exp(-((t - dur * 0.28) ** 2) / (2 * (dur * 0.22) ** 2))
                   - 0.12 * t / dur)
    f0 *= 1 + 0.05 * np.sin(2 * np.pi * 13 * t)          # throat wobble
    phase = 2 * np.pi * np.cumsum(f0) / SR
    growl = 0.62 + 0.38 * np.sin(2 * np.pi * 21 * t) * np.sin(2 * np.pi * 7.3 * t)
    voice = np.zeros(n)
    for k in range(1, 22):
        amp = 1.0 / k ** 1.15
        if k in (4, 5, 9, 12):                            # formant emphasis
            amp *= 1.8
        voice += amp * np.sin(k * phase + 0.3 * np.sin(2 * np.pi * 3 * t + k))
    voice = np.tanh(1.6 * voice) * growl                  # saturation = aggression
    breath_noise = band(noise(n), 350, 2400 * bright)
    breath_noise = norm(breath_noise) * growl
    sub = np.sin(phase) * 0.9 + np.sin(phase / 2) * 0.5
    x = voice * 0.85 + breath_noise * 0.45 + sub * 0.55
    swell = env(n, attack=dur * 0.16, release=dur * 0.32)
    swell *= 0.85 + 0.15 * np.sin(2 * np.pi * 2.1 * t)
    return norm(x * swell)


def breath(dur=0.7, inhale=True):
    n = int(dur * SR)
    x = band(noise(n), 500, 3200 if inhale else 2000)
    shape = np.sin(np.pi * t_axis(n) / dur) ** 1.5
    return norm(x) * shape


def whoosh(dur=0.55, rising=True):
    """Noise crossfaded low->mid->high band (or reverse) = spectral sweep."""
    n = int(dur * SR)
    t = t_axis(n)
    src = noise(n)
    lo = norm(band(src, 120, 500))
    mid = norm(band(src, 500, 1800))
    hi = norm(band(src, 1800, 6500))
    u = t / dur
    if not rising:
        u = 1 - u
    w_lo = np.clip(1 - 2.2 * u, 0, 1)
    w_hi = np.clip(2.2 * u - 1.2, 0, 1)
    w_mid = np.clip(1 - w_lo - w_hi, 0, 1)
    x = lo * w_lo + mid * w_mid + hi * w_hi
    return norm(x) * np.sin(np.pi * t / dur) ** 1.3


def impact(dur=0.8, deep=1.0):
    n = int(dur * SR)
    t = t_axis(n)
    freq = 120 * deep * np.exp(-t * 7) + 34
    boom = np.sin(2 * np.pi * np.cumsum(freq) / SR) * np.exp(-t * 6.5)
    crack = filt(noise(n), "low", 2600) * np.exp(-t * 30)
    rumble = filt(brown(n), "low", 160) * np.exp(-t * 4)
    return norm(boom + 0.55 * norm(crack) + 0.6 * norm(rumble))


def wood_crack(dur=0.9):
    n = int(dur * SR)
    x = np.zeros(n)
    # a burst of short splintering snaps, decaying
    for i in range(26):
        pos = int((rng.random() ** 1.6) * dur * 0.75 * SR)
        ln = int(rng.uniform(0.004, 0.03) * SR)
        seg = band(noise(ln + 64), 900, 6000)[:ln]
        seg *= np.exp(-np.arange(ln) / (0.006 * SR))
        end = min(n, pos + ln)
        x[pos:end] += seg[:end - pos] * rng.uniform(0.3, 1.0) * np.exp(-pos / (0.35 * SR))
    groan_n = n
    t = t_axis(groan_n)
    groan = np.sin(2 * np.pi * np.cumsum(160 - 70 * t / dur) / SR) \
        * np.sin(np.pi * t / dur) * 0.25
    return norm(x + groan * (0.5 + 0.5 * np.sin(2 * np.pi * 17 * t)))


def debris(dur=1.0):
    n = int(dur * SR)
    x = np.zeros(n)
    for i in range(60):
        pos = int((rng.random() ** 1.4) * dur * 0.9 * SR)
        ln = int(rng.uniform(0.01, 0.07) * SR)
        seg = band(noise(ln + 64), rng.uniform(300, 900), rng.uniform(2000, 5500))[:ln]
        seg *= np.exp(-np.arange(ln) / (rng.uniform(0.008, 0.03) * SR))
        end = min(n, pos + ln)
        x[pos:end] += seg[:end - pos] * rng.uniform(0.15, 0.8) * np.exp(-pos / (0.45 * SR))
    return norm(x)


def strings_chord(freqs, dur, attack=0.9, release=0.5, bright=900):
    """Ensemble-ish pad: detuned harmonic stacks per note, vibrato, lowpassed."""
    n = int(dur * SR)
    t = t_axis(n)
    out = np.zeros((n, 2))
    for fi, f in enumerate(freqs):
        for detune_cents, pan in [(-7, -0.5), (0, 0.0), (6, 0.5)]:
            fd = f * 2 ** (detune_cents / 1200)
            vib = 1 + 0.004 * np.sin(2 * np.pi * 5.2 * t + fi) * np.minimum(1, t / 1.2)
            phase = 2 * np.pi * np.cumsum(fd * vib) / SR
            voice = sum(np.sin(k * phase) / k ** 1.6 for k in range(1, 9))
            gl, gr = pan_gains(pan * 0.8)
            out[:, 0] += voice * gl
            out[:, 1] += voice * gr
    out[:, 0] = filt(out[:, 0], "low", bright)
    out[:, 1] = filt(out[:, 1], "low", bright)
    trem = 0.9 + 0.1 * np.sin(2 * np.pi * 0.9 * t)
    return norm(out) * (env(n, attack=attack, release=release) * trem)[:, None]


def heartbeat():
    """Lub-dub low thump."""
    n = int(0.42 * SR)
    t = t_axis(n)
    x = np.zeros(n)
    for start, amp, f in [(0.0, 1.0, 58), (0.17, 0.65, 50)]:
        s = int(start * SR)
        seg_t = t[:n - s]
        x[s:] += amp * np.sin(2 * np.pi * f * seg_t) * np.exp(-seg_t * 16)
    return norm(x)


def sword_shing(dur=0.9):
    n = int(dur * SR)
    t = t_axis(n)
    x = np.zeros(n)
    # inharmonic metallic partials, slight upward glide as blade leaves sheath
    for f, amp, dec in [(2630, 1.0, 7), (3970, 0.7, 9), (5410, 0.5, 12),
                        (7240, 0.32, 15), (1120, 0.4, 5)]:
        freq = f * (1 + 0.06 * (1 - np.exp(-t * 18)))
        x += amp * np.sin(2 * np.pi * np.cumsum(freq) / SR) * np.exp(-t * dec)
    scrape = norm(band(noise(n), 3000, 9000)) * np.exp(-t * 14) * 0.35
    return norm(x + scrape) * env(n, attack=0.004, release=0.15)


def armor_clink():
    n = int(0.35 * SR)
    t = t_axis(n)
    x = sum(amp * np.sin(2 * np.pi * f * t) * np.exp(-t * dec)
            for f, amp, dec in [(1850, 0.8, 18), (2760, 0.6, 22), (4300, 0.35, 28)])
    return norm(x)


def final_hit(dur=1.05):
    n = int(dur * SR)
    t = t_axis(n)
    freq = 150 * np.exp(-t * 5) + 30
    boom = np.sin(2 * np.pi * np.cumsum(freq) / SR) * np.exp(-t * 4.2)
    # dissonant brass/string stab (D minor cluster) over the boom
    stab = np.zeros(n)
    for f in [146.83, 174.61, 220.0, 293.66, 311.13]:
        phase = 2 * np.pi * f * t
        stab += sum(np.sin(k * phase) / k ** 1.3 for k in range(1, 7))
    stab = filt(stab, "low", 2600) * np.exp(-t * 3.2)
    crash = norm(filt(noise(n), "high", 3500)) * np.exp(-t * 5.5)
    crack = norm(filt(noise(n), "low", 3000)) * np.exp(-t * 26)
    return norm(boom + 0.75 * norm(stab) + 0.4 * crash + 0.6 * crack)


# ---------------------------------------------------------------- timeline
# 0-3s  forest ambience
add(wind(15.0), 0.0, gain=0.13, reverb=0.15)
add(insects(3.2), 0.0, pan=-0.4, gain=0.045)
for start, f0, f1, pan, g in [(0.25, 3400, 2600, -0.6, 0.10),
                              (0.85, 2900, 3800, 0.55, 0.085),
                              (1.45, 3600, 2800, -0.3, 0.06),
                              (1.95, 3100, 3900, 0.4, 0.035)]:   # fading away
    add(bird_chirp(f0, f1), start, pan=pan, gain=g, reverb=0.5)

# low rumble approaching + heavy footsteps getting closer / moving centre
n_rum = int(6.5 * SR)
t_rum = t_axis(n_rum)
rumble = filt(brown(n_rum), "low", 95)
rumble = norm(rumble) * np.interp(t_rum, [0, 3, 4.5, 6.5], [0.06, 0.75, 0.55, 0.12])
rumble += 0.35 * np.sin(2 * np.pi * 37 * t_rum) * np.interp(
    t_rum, [0, 3, 6.5], [0.05, 0.7, 0.1])
add(rumble, 0.0, gain=0.42)
for start, pan, g in [(0.75, -0.55, 0.22), (1.55, -0.3, 0.38),
                      (2.35, -0.05, 0.62), (3.0, 0.1, 0.8)]:
    add(footstep(), start, pan=pan, gain=g, reverb=0.35)

# 3-6s  creature reveal
add(roar(dur=2.7, f_base=66), 3.15, pan=0.05, gain=0.95, reverb=0.55)
add(breath(0.75, inhale=True), 5.05, pan=0.1, gain=0.30, reverb=0.3)
add(breath(0.6, inhale=False), 5.75, pan=0.1, gain=0.22, reverb=0.3)
# tense low string drone creeps in under the reveal
add(strings_chord([73.42, 110.0, 146.83], 3.4, attack=1.4, release=0.6, bright=600),
    4.6, gain=0.10, reverb=0.4)

# 6-11s attack
add(whoosh(0.6, rising=True), 6.05, pan=-0.7, pan_end=0.6, gain=0.55, reverb=0.25)
add(impact(deep=1.0), 6.55, pan=0.45, gain=1.35, reverb=0.45)
add(debris(1.1), 6.6, pan=0.4, gain=0.4, reverb=0.4)
add(footstep(), 7.15, pan=0.35, gain=0.7, reverb=0.3)
add(whoosh(0.5, rising=False), 7.45, pan=0.65, pan_end=-0.5, gain=0.5, reverb=0.25)
add(impact(deep=1.25), 7.9, pan=-0.4, gain=1.45, reverb=0.5)
add(wood_crack(1.0), 7.92, pan=-0.45, gain=0.65, reverb=0.45)
add(debris(1.2), 7.95, pan=-0.3, gain=0.45, reverb=0.4)
# hunter dodge: fast whoosh sweeping across + armor rustle
add(whoosh(0.38, rising=True), 8.55, pan=-0.85, pan_end=0.85, gain=0.42, reverb=0.2)
add(armor_clink(), 8.78, pan=0.55, gain=0.16, reverb=0.3)
add(impact(deep=0.85), 9.05, pan=0.55, gain=1.15, reverb=0.45)
add(debris(0.9), 9.1, pan=0.5, gain=0.35, reverb=0.4)
add(roar(dur=1.55, f_base=82, bright=1.25), 9.45, pan=0.15, gain=0.9, reverb=0.55)
add(breath(0.55, inhale=True), 10.85, pan=0.15, gain=0.24, reverb=0.3)
# strings tighten through the attack
add(strings_chord([146.83, 174.61, 220.0], 4.6, attack=1.0, release=0.7, bright=800),
    6.4, gain=0.13, reverb=0.45)

# 11-15s final confrontation
# rising tense strings: D minor -> add tension notes, brightening
add(strings_chord([146.83, 174.61, 220.0, 293.66], 3.15, attack=0.55,
                  release=0.25, bright=1100), 11.0, gain=0.33, reverb=0.5)
add(strings_chord([155.56, 233.08, 311.13], 2.1, attack=0.8,
                  release=0.3, bright=1400), 11.9, gain=0.21, reverb=0.5)  # Eb tension
for start, g in [(11.05, 0.7), (11.9, 0.8), (12.68, 0.92),
                 (13.36, 1.05), (13.92, 1.15)]:          # accelerating heartbeat
    add(heartbeat(), start, pan=0.0, gain=g)
add(sword_shing(), 12.72, pan=-0.25, pan_end=0.35, gain=0.65, reverb=0.6)
add(armor_clink(), 12.86, pan=0.3, gain=0.2, reverb=0.35)
add(whoosh(0.45, rising=True), 13.55, pan=-0.6, pan_end=0.5, gain=0.4, reverb=0.3)
add(final_hit(1.05), 14.0, pan=0.0, gain=1.55, reverb=0.9)

# ---------------------------------------------------------------- reverb
# Synthetic stereo IR: decaying filtered noise, ~1.6 s tail.
ir_n = int(1.6 * SR)
t_ir = t_axis(ir_n)
ir = np.zeros((ir_n, 2))
for ch in range(2):
    x = filt(noise(ir_n), "low", 3800)
    # early reflections
    for delay_ms, amp in [(23, 0.5), (47, 0.38), (89, 0.28), (137, 0.2)]:
        d = int(delay_ms * SR / 1000) + ch * 311
        x[d:d + 200] += noise(200) * amp * np.exp(-np.arange(200) / 40)
    ir[:, ch] = x * np.exp(-t_ir * 3.4) * (1 - np.exp(-t_ir * 220))
ir = norm(ir) * 0.5
wet = np.zeros((N, 2))
for ch in range(2):
    wet[:, ch] = signal.fftconvolve(reverb_send[:, ch], ir[:, ch])[:N]
    wet[:, ch] = filt(wet[:, ch], "high", 90)   # keep low end clean
mix = master + wet * 0.42

# clean start / end (final tail fades to silence exactly at 15.0 s)
mix[:int(0.01 * SR)] *= np.linspace(0, 1, int(0.01 * SR))[:, None]
fade_n = int(0.35 * SR)
mix[-fade_n:] *= (np.linspace(1, 0, fade_n) ** 1.6)[:, None]

# gentle saturation to tame crest factor before loudness normalization
mix = np.tanh(0.45 * mix) / np.tanh(0.45)
for ch in range(2):  # remove DC / subsonic drift from brown noise & subs
    mix[:, ch] = filt(mix[:, ch], "high", 18, order=2)


# ---------------------------------------------------------------- loudness
def measure_lufs(x):
    """BS.1770-style K-weighted integrated loudness (ungated approx)."""
    # K-weighting shelf + high-pass, 48 kHz coefficients
    shelf_b = [1.53512485958697, -2.69169618940638, 1.19839281085285]
    shelf_a = [1.0, -1.69065929318241, 0.73248077421585]
    hp_b = [1.0, -2.0, 1.0]
    hp_a = [1.0, -1.99004745483398, 0.99007225036621]
    total = 0.0
    for ch in range(2):
        y = signal.lfilter(shelf_b, shelf_a, x[:, ch])
        y = signal.lfilter(hp_b, hp_a, y)
        total += np.mean(y ** 2)
    return -0.691 + 10 * np.log10(total + 1e-12)


def limit(x, ceiling=10 ** (-1.05 / 20)):
    """Lookahead peak limiter with smoothed gain envelope."""
    peak_env = maximum_filter1d(np.max(np.abs(x), axis=1),
                                       size=int(0.005 * SR), mode="nearest")
    gain = np.minimum(1.0, ceiling / (peak_env + 1e-12))
    # smooth gain (fast attack via max-filter lookahead, slower release)
    gain = filt(gain, "low", 220)
    gain = np.minimum(gain, ceiling / (peak_env + 1e-12))
    return x * gain[:, None]


# ungated K-weighted target; ffmpeg's gated loudnorm reads ~0.9 LU hotter
TARGET_LUFS = -14.9
for _ in range(6):
    lufs = measure_lufs(mix)
    mix *= 10 ** ((TARGET_LUFS - lufs) / 20)
    mix = limit(mix)
    if abs(measure_lufs(mix) - TARGET_LUFS) < 0.15:
        break
# final safety: exact peak ceiling, re-apply end fade after limiting
peak = np.max(np.abs(mix))
ceiling = 10 ** (-1.05 / 20)
if peak > ceiling:
    mix *= ceiling / peak
mix[-fade_n:] *= np.linspace(1, 0.85, fade_n)[:, None]  # keep tail natural
mix[-int(0.03 * SR):] *= np.linspace(1, 0, int(0.03 * SR))[:, None]
mix = mix[:N]
assert len(mix) == N

out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "..", "assets", "audio", "soundtrack.wav")
out_path = os.path.normpath(out_path)
os.makedirs(os.path.dirname(out_path), exist_ok=True)
wavfile.write(out_path, SR, (np.clip(mix, -1, 1) * 32767).astype(np.int16))

print(f"wrote {out_path}")
print(f"duration {len(mix)/SR:.3f}s  sr {SR}  channels 2  samples {len(mix)}")
print(f"integrated loudness (K-weighted approx) {measure_lufs(mix):.2f} LUFS")
print(f"peak {20*np.log10(np.max(np.abs(mix))):.2f} dBFS")
print(f"RMS {20*np.log10(np.sqrt(np.mean(mix**2))):.2f} dBFS")
