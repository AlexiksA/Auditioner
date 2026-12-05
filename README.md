# Auditioner: Frequency Sound Tester

A small desktop tone generator for testing speakers, headphones and ears.
Pick a frequency from 1 Hz to 24 kHz, choose a wave type, and hear it, with a
live oscilloscope showing what you're playing.

## Features

- **Frequency control**: a linear slider and a Hz text box that stay in sync.
  Typed values are clamped to 1 Hz-24 kHz; invalid text reverts to the
  current value.
- **Wave types**: sine, square and sawtooth, switchable while a tone plays.
- **Click-free audio**: the oscillator keeps its phase between blocks, so
  changing frequency is smooth, and start/stop use a 20 ms fade.
- **Volume slider**: starts at 20% for safety.
- **Presets**: notes C4-C5 tuned to A4 = 442 Hz (the published 440 Hz table, shifted by 442/440) and 100 Hz,
  1 kHz and 10 kHz test tones.
- **Oscilloscope**: graticule, glow trace, and a readout of the frequency,
  nearest note with cents (`A4 +8¢`), wave type, volume and time span.
  The trace ramps with the fade and shows a dim ghost while stopped.
- **Dockable scope**: *Undock* pops it into its own resizable window;
  closing that window docks it back.

## Requirements

- Python 3 with Tkinter (developed and tested on 3.14)
- PortAudio (`sudo apt install libportaudio2` on Debian/Ubuntu/WSL)
- On WSL, a working WSLg display and audio server

## Install

```bash
cd sound_freq
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

## Run

```bash
.venv/bin/python app.py
```

### Run from anywhere as `auditioner`

The `auditioner` script finds its own folder, so a symlink on your `PATH`
is enough:

```bash
ln -s "$(pwd)/auditioner" ~/.local/bin/auditioner   # ~/.local/bin must be on PATH
auditioner          # opens the app
auditioner &        # opens it without tying up the terminal
```

## Project layout

| File | Purpose |
|---|---|
| `engine.py` | Audio engine: phase-continuous oscillator (`sounddevice` + `numpy`) |
| `app.py` | Tkinter UI: slider, entry, wave type, volume, presets, dock control |
| `scope.py` | Oscilloscope canvas and readout formatting |
| `auditioner` | Launcher script for use on `PATH` |

## Notes and limits

- Sample rate is 48 kHz, so tones up to 24 kHz sit right at the Nyquist limit.
- Square and sawtooth waves are not band-limited, so they alias at high
  frequencies. This is audible as extra tones above a few kHz.
- The scope draws the ideal waveform from your settings, not the raw audio
  output.
- Keep the volume low when testing unknown equipment, especially at high or
  very low frequencies.
