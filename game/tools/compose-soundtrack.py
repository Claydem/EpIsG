"""Original, deterministic instrumental score and synthesized island/cavern ambience.

Offline only: requires numpy and soundfile (libsndfile). No samples or network calls.
Run from game/: python tools/compose-soundtrack.py
Produces Vorbis loops; wraparound tails/reverb keep the musical phrase continuous.
"""
from pathlib import Path
import json
import math
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'outputs/audio-tools'))
import numpy as np
import soundfile as sf

SR = 32000
OUT = ROOT / 'public/audio'
OUT.mkdir(parents=True, exist_ok=True)
RNG = np.random.default_rng(23102026)
TAU = 2 * np.pi
metrics = []


def hz(midi):
    return 440 * 2 ** ((midi - 69) / 12)


def envelope(t, duration, attack=.1, release=.6):
    return (1 - np.exp(-t / attack)) * np.minimum(1, np.maximum(0, (duration - t) / release)) ** 1.5


def note(midi, duration, instrument):
    t = np.arange(round(duration * SR)) / SR
    f = hz(midi)
    phase = TAU * f * t
    if instrument in ('piano', 'harp'):
        # Inharmonic struck strings: upper partials decay faster than the fundamental.
        decay = 2.2 if instrument == 'piano' else 1.3
        y = np.zeros(len(t))
        for k, a in enumerate([1, .46, .23, .10, .05, .026], 1):
            p = phase * k * math.sqrt(1 + .00007 * k * k)
            y += a * np.sin(p + .08 * k) * np.exp(-t * (1 / decay + .28 * k))
            if instrument == 'piano':
                y += .12 * a * np.sin(p * 1.0008) * np.exp(-t * (1 / decay + .35 * k))
        y *= envelope(t, duration, .007, .24)
    elif instrument == 'flute':
        vibrato = .025 * np.sin(TAU * 4.6 * t) * (1 - np.exp(-t * 2))
        y = np.sin(phase + vibrato) + .13 * np.sin(2 * phase + vibrato) + .025 * np.sin(3 * phase)
        y *= envelope(t, duration, .12, .32)
    elif instrument == 'strings':
        y = np.zeros(len(t))
        for detune in [-.0018, .0012, .0002]:
            for k in range(1, 7):
                y += np.sin(phase * k * (1 + detune) + .04 * np.sin(TAU * (4.4 + k * .09) * t)) / (k ** 1.7 * 3)
        y *= envelope(t, duration, .55, 1.2)
    elif instrument == 'choir':
        y = np.zeros(len(t))
        # Rounded /u/-/o/ formants, without speech or sampled voices.
        for k in range(1, min(36, int(6000 / f))):
            formant = .18 + 1.2 * np.exp(-((f*k-430)/210)**2) + .55 * np.exp(-((f*k-1000)/310)**2)
            y += formant / k * np.sin(phase*k + .06 * np.sin(TAU*3.1*t))
        y *= envelope(t, duration, 1.4, 2.4)
    elif instrument == 'bell':
        y = sum(a * np.sin(phase * p) * np.exp(-t / d) for p, a, d in [(1,.8,4),(2.756,.3,2.8),(5.404,.14,1.8),(8.933,.07,1)])
        y *= envelope(t, duration, .004, .8)
    else:
        raise ValueError(instrument)
    return y


def add(track, mono, time, gain, pan=0):
    pos = round(time * SR) % len(track)
    stereo = mono[:, None] * gain * np.array([math.cos((pan + 1)*np.pi/4), math.sin((pan + 1)*np.pi/4)])
    # Notes at the last bar ring into the first bar of the loop.
    while len(stereo):
        count = min(len(stereo), len(track) - pos)
        track[pos:pos+count] += stereo[:count]
        stereo = stereo[count:]
        pos = 0


def room(track, cavern=False):
    result = track.copy()
    for i, (delay, amount) in enumerate([(0.071,.15),(.127,.12),(.233,.105),(.389,.08),(.617,.055),(.941,.035)]):
        if cavern:
            delay *= 2.7
            amount *= 1.4
        echo = np.roll(track, round(delay*SR), axis=0)
        result += (echo[:, ::-1] if i % 2 else echo) * amount
    return result


def save(name, track, rms=.095):
    track -= track.mean(axis=0)
    track *= rms / max(1e-9, np.sqrt(np.mean(track ** 2)))
    # Offline soft limiting, no auto-normalization changes during gameplay.
    track = np.tanh(track * 1.15) / 1.15
    # libsndfile's Vorbis encoder needs bounded writes on Windows' small C stack.
    with sf.SoundFile(OUT / name, 'w', samplerate=SR, channels=2, format='OGG', subtype='VORBIS') as encoded:
        for first in range(0, len(track), 8192):
            encoded.write(track[first:first+8192].astype(np.float32))
    decoded, rate = sf.read(OUT / name)
    row = dict(file=name, seconds=round(len(decoded)/rate, 3), bytes=(OUT/name).stat().st_size,
               peak=round(float(np.max(np.abs(decoded))), 5), rms=round(float(np.sqrt(np.mean(decoded**2))), 5),
               seam=round(float(np.max(np.abs(decoded[0]-decoded[-1]))), 5))
    assert np.isfinite(decoded).all() and row['peak'] < .99
    assert row['seam'] < .06, row
    metrics.append(row)
    print(json.dumps(row), flush=True)


def island_score():
    beat = 60/72
    bar = 3*beat
    track = np.zeros((round(32*bar*SR), 2))
    # D major, 32-bar pastoral waltz. Two sixteen-bar phrases and a dominant pickup.
    chords = [(50,57,62,66),(49,57,61,64),(47,54,59,62),(42,54,57,61),
              (43,55,59,62),(42,57,62,66),(40,55,59,64),(45,57,61,67),
              (50,57,62,66),(49,57,61,64),(47,54,59,62),(45,57,61,64),
              (43,55,59,62),(52,55,59,64),(45,57,61,67),(50,57,62,66)]
    melody = [[(74,1),(78,.5),(76,.5),(74,1)],[(73,1.5),(71,.5),(69,1)],
              [(71,1),(74,1),(78,1)],[(76,1.5),(73,1.5)],[(74,1),(71,1),(67,1)],
              [(69,1),(74,2)],[(76,1),(74,.5),(71,.5),(69,1)],[(73,2),(None,1)],
              [(78,1),(81,1),(78,1)],[(76,1.5),(73,.5),(69,1)],[(74,1),(78,1),(76,1)],
              [(73,2),(None,1)],[(71,1),(74,1),(79,1)],[(78,1),(76,1),(71,1)],
              [(73,1),(76,1),(73,1)],[(74,2),(None,1)]]
    for b in range(32):
        chord = chords[b % 16]
        strength = .9 + .1*np.sin(b*.7)
        add(track, note(chord[0], 3.1, 'piano'), b*bar, .14*strength, -.2)
        pattern = [chord[1], chord[2], chord[3], chord[2], chord[1]+12, chord[3]]
        for j, pitch in enumerate(pattern):
            add(track, note(pitch, 2, 'harp'), b*bar + j*beat/2 + .008*(j%2), .09*strength*(.86 if j%2 else 1), -.35)
        for j, pitch in enumerate(chord[1:]):
            add(track, note(pitch, bar+1.2, 'strings'), b*bar, .035, [-.55,.45,.15][j])
        cursor = b*bar + .04
        for pitch, beats in melody[b % 16]:
            if pitch is not None:
                # The returning phrase answers on soft piano with occasional flute doubles.
                inst = 'flute' if b < 16 else 'piano'
                add(track, note(pitch, beats*beat+.2, inst), cursor, .13 if b < 16 else .17, .25)
                if b >= 24:
                    add(track, note(pitch-12, beats*beat+.18, 'flute'), cursor+.02, .045, .1)
            cursor += beats*beat
    save('island-waltz.ogg', room(track), .105)


def periodic_noise(seconds, low, high, seed):
    n = round(seconds*SR)
    rng = np.random.default_rng(seed)
    freqs = np.fft.rfftfreq(n, 1/SR)
    spectrum = np.fft.rfft(rng.normal(size=n))
    band = (1-np.exp(-(freqs/max(1,low))**4))*np.exp(-(freqs/high)**2)
    spectrum *= band / np.sqrt(np.maximum(freqs, 30))
    y = np.fft.irfft(spectrum, n=n)
    return y / np.sqrt(np.mean(y*y))


def shore(night=False):
    seconds = 48
    t = np.arange(seconds*SR)/SR
    track = np.zeros((len(t),2))
    for channel in range(2):
        wash = (.5+.5*np.sin(TAU*6*t/seconds + channel*.19))**2
        swell = (.65+.2*np.sin(TAU*2*t/seconds)+.15*np.sin(TAU*9*t/seconds))
        sand = periodic_noise(seconds, 230, 4800, 10+channel)
        body = periodic_noise(seconds, 55, 900, 12+channel)
        breeze = periodic_noise(seconds, 100, 2300, 14+channel)
        track[:,channel] = .025*sand*(.18+.82*wash)*swell + .028*body*(.35+.65*wash) + .004*breeze
    if night:
        # Quiet distant insects, with pauses, rather than a constant sharp tone.
        for i in range(22):
            dur = .25+RNG.random()*.2
            tt = np.arange(round(dur*SR))/SR
            pulse = (.5+.5*np.sin(TAU*24*tt))**3
            y = np.sin(TAU*(2800+i%3*220)*tt)*pulse*np.sin(np.pi*tt/dur)**2
            add(track, y, i*2.13, .0035, math.sin(i)*.7)
    else:
        for start, pan in [(3,-.6),(10,.55),(19,-.3),(31,.65),(41,-.6)]:
            for j in range(3):
                dur = .18+.055*j
                tt = np.arange(round(dur*SR))/SR
                freq = 1800 + 900*np.sin(np.pi*tt/dur) + 170*np.sin(TAU*12*tt)
                y = np.sin(TAU*np.cumsum(freq)/SR) * np.sin(np.pi*tt/dur)**2
                add(track, y, start+j*.28, .009/(1+j*.2), pan)
    save('shore-night.ogg' if night else 'shore-day.ogg', track, .065)


def dungeon_score():
    seconds = 96
    track = np.zeros((seconds*SR,2))
    # D-centred dark processional: low bowed fifths, restrained choir and distant metal.
    chords = [(38,45,53,64),(38,46,53,63),(39,46,55,62),(38,45,53,62),
              (36,43,51,62),(32,44,51,60),(33,45,55,61),(38,45,53,62)]
    for b in range(24):
        chord = chords[b%8]
        for j,pitch in enumerate(chord[:3]):
            add(track, note(pitch, 6.8, 'strings'), b*4, .062 if j==0 else .027, [-.15,.4,-.45][j])
        if b%2 == 0:
            for j,pitch in enumerate(chord[1:]):
                add(track, note(pitch, 9.5, 'choir'), b*4+.3, .025, -.5+j*.5)
        if b%3 == 1:
            add(track, note(chord[-1]+12, 7.5, 'bell'), b*4+1.2, .035, math.sin(b)*.6)
        if b%4 == 3:
            add(track, note(chord[2], 4.8, 'piano'), b*4+1.8, .06, .2)
    save('beneath-the-stone.ogg', room(track, True), .09)


def cavern():
    seconds = 48
    t = np.arange(seconds*SR)/SR
    track = np.zeros((len(t),2))
    for channel in range(2):
        air = periodic_noise(seconds, 65, 650, 32+channel)
        low = periodic_noise(seconds, 30, 125, 34+channel)
        track[:,channel] = .018*air*(.7+.3*np.sin(TAU*3*t/seconds+channel*.2)) + .009*low
    for i, start in enumerate([2.3,8.6,18.8,24.5,33.2,43.8]):
        tt = np.arange(round(.35*SR))/SR
        y = np.sin(TAU*(1100*tt+450*tt**2))*np.exp(-tt*20)*(1-np.exp(-tt*300))
        add(track,y,start,.013,math.sin(i*2)*.8)
    save('vault-air.ogg', room(track, True), .048)


if __name__ == '__main__':
    island_score()
    shore()
    shore(True)
    dungeon_score()
    cavern()
    (OUT/'manifest.json').write_text(json.dumps({'sampleRate':SR,'authorship':'Original procedural compositions and synthesized ambience; no third-party recordings.', 'tracks':metrics},indent=2)+'\n',encoding='utf-8')
