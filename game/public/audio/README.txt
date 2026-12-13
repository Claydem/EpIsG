IMMACULATE ISLAND — ORIGINAL SOUNDTRACK, 23 OCTOBER 2026

Original instrumental compositions and synthesized environmental sound.
No third-party recordings, songs, voices or samples are used.
The instruments and nature sounds are synthesized, not acoustic recordings.

island-waltz.ogg — Shore Waltz. 80 seconds. D major, 3/4, 72 BPM.
Soft piano, harp-like arpeggios, flute and bowed-string accompaniment.

beneath-the-stone.ogg — Beneath the Stone. 96 seconds.
Low strings, wordless vowel choir, remote bells and dark harmonic movement.

shore-day.ogg — 48-second stereo surf, breeze and distant bird calls.
shore-night.ogg — 48-second stereo surf, breeze and quiet insects.
vault-air.ogg — 48-second cavern air, low resonance and isolated water drops.

Music and ambience are separate layers. Hear the intended mix in the game.
All five files are stereo Vorbis OGG at 32 kHz. Notes and reverb tails wrap
across loop boundaries. A 3.2-second fade connects the two locations.

Rebuild from game/ with Python + numpy + soundfile:
  python tools/compose-soundtrack.py
The renderer also searches outputs/audio-tools for a local SoundFile install.
manifest.json records decoded lengths, levels and file sizes.

These paths can be replaced with future studio recordings without changing
the game's simulation. Preserve loop continuity, avoid clipping, and keep
the music separate from environmental sounds so the two sliders still work.
