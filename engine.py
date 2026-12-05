"""Audio engine: a phase-continuous oscillator streamed via sounddevice.

No UI code lives here. The UI sets frequency / waveform / volume and the
audio callback reads them on every block.
"""
import threading

import numpy as np

SAMPLE_RATE = 48000          # needed so tones up to 24 kHz stay below Nyquist
MIN_FREQ = 1.0
MAX_FREQ = 24000.0
WAVEFORMS = ("sine", "square", "sawtooth")
A4_HZ = 442.0               # concert-pitch reference used for note presets/readout
FADE_SECONDS = 0.02          # fade in/out length, avoids clicks on start/stop


def clamp_freq(freq):
    return min(max(float(freq), MIN_FREQ), MAX_FREQ)


def render(waveform, phase):
    """Map an array of phases (in cycles, 0..1) to samples in -1..1."""
    if waveform == "sine":
        return np.sin(2 * np.pi * phase)
    if waveform == "square":
        return np.where(phase < 0.5, 1.0, -1.0)
    if waveform == "sawtooth":
        return 2.0 * phase - 1.0
    raise ValueError(f"unknown waveform: {waveform}")


class Oscillator:
    def __init__(self, sample_rate=SAMPLE_RATE):
        self.sample_rate = sample_rate
        self.frequency = 442.0
        self.waveform = "sine"
        self.volume = 0.2            # 0..1, kept low by default for safety
        self._phase = 0.0            # carried between blocks => no clicks
        self._gain = 0.0             # current fade gain, 0..1
        self._playing = False
        self._stream = None
        self._lock = threading.Lock()
        # Last block of samples, read by the visualizer.
        self.last_block = np.zeros(0, dtype=np.float32)

    # -- control (called from the UI thread) ---------------------------------
    def set_frequency(self, freq):
        self.frequency = clamp_freq(freq)

    def set_waveform(self, waveform):
        if waveform not in WAVEFORMS:
            raise ValueError(f"unknown waveform: {waveform}")
        self.waveform = waveform

    def set_volume(self, volume):
        self.volume = min(max(float(volume), 0.0), 1.0)

    @property
    def playing(self):
        return self._playing

    @property
    def gain(self):
        """Current fade gain 0..1 (ramps up on start, down on stop)."""
        return self._gain

    def start(self):
        import sounddevice as sd  # imported lazily so render() is testable alone
        with self._lock:
            self._playing = True
            if self._stream is None:
                self._stream = sd.OutputStream(
                    samplerate=self.sample_rate, channels=1,
                    dtype="float32", callback=self._callback)
                self._stream.start()

    def stop(self):
        # Fade out in the callback; the stream is closed by close().
        self._playing = False

    def close(self):
        with self._lock:
            if self._stream is not None:
                self._stream.stop()
                self._stream.close()
                self._stream = None
            self._playing = False
            self._gain = 0.0

    # -- audio thread --------------------------------------------------------
    def _callback(self, outdata, frames, time_info, status):
        step = self.frequency / self.sample_rate
        phase = (self._phase + step * np.arange(frames)) % 1.0
        self._phase = (self._phase + step * frames) % 1.0

        # Linear fade toward the target gain over FADE_SECONDS.
        target = 1.0 if self._playing else 0.0
        delta = frames / (FADE_SECONDS * self.sample_rate)
        end_gain = min(max(self._gain + (delta if target > self._gain else -delta), 0.0), 1.0)
        gain = np.linspace(self._gain, end_gain, frames, endpoint=False)
        self._gain = end_gain

        block = (render(self.waveform, phase) * gain * self.volume).astype(np.float32)
        outdata[:, 0] = block
        self.last_block = block
