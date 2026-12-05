"""Frequency sound tester: Tkinter UI on top of engine.Oscillator."""
import tkinter as tk
from tkinter import ttk

from engine import A4_HZ, MAX_FREQ, MIN_FREQ, WAVEFORMS, Oscillator, clamp_freq
from scope import Scope

SLIDER_STEPS = 1000  # slider runs 0..SLIDER_STEPS

# Published note frequencies in Hz for A4 = 440, copied from the table at
# https://phys.unsw.edu.au/jw/notes.html (J. Wolfe, UNSW), not computed.
NOTES_A440 = {"C4": 261.63, "D4": 293.67, "E4": 329.63, "F4": 349.23,
              "G4": 392.00, "A4": 440.00, "B4": 493.88, "C5": 523.25}
# The whole scale retuned so A4 = A4_HZ (442 by default): every note is
# shifted by the same ratio, which keeps the intervals between them intact.
NOTES = {n: round(f * A4_HZ / 440.0, 2) for n, f in NOTES_A440.items()}
PRESET_HZ = (100, 1000, 10000)  # handy fixed test tones


def freq_to_slider(freq):
    """Frequency (Hz) -> slider position 0..SLIDER_STEPS on a linear scale."""
    ratio = (clamp_freq(freq) - MIN_FREQ) / (MAX_FREQ - MIN_FREQ)
    return ratio * SLIDER_STEPS


def slider_to_freq(pos):
    """Slider position 0..SLIDER_STEPS -> frequency (Hz) on a linear scale."""
    return MIN_FREQ + (MAX_FREQ - MIN_FREQ) * float(pos) / SLIDER_STEPS


class App(ttk.Frame):
    def __init__(self, root, osc):
        super().__init__(root, padding=16)
        self.osc = osc
        self.grid(sticky="nsew")
        root.columnconfigure(0, weight=1)
        root.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)

        self.freq_text = tk.StringVar()
        self.wave_var = tk.StringVar(value=osc.waveform)
        self.volume_var = tk.DoubleVar(value=osc.volume * 100)
        self._syncing = False  # True while we move the slider ourselves
        self._build()
        self.set_frequency(osc.frequency)

    # -- layout --------------------------------------------------------------
    def _build(self):
        ttk.Label(self, text="Frequency").grid(row=0, column=0, sticky="w")

        row = ttk.Frame(self)
        row.grid(row=1, column=0, sticky="ew", pady=(2, 0))
        row.columnconfigure(0, weight=1)
        self.slider = ttk.Scale(row, from_=0, to=SLIDER_STEPS,
                                command=self._on_slider)
        self.slider.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        entry = ttk.Entry(row, textvariable=self.freq_text, width=10,
                          justify="right")
        entry.grid(row=0, column=1)
        entry.bind("<Return>", self._on_entry)
        entry.bind("<FocusOut>", self._on_entry)
        ttk.Label(row, text="Hz").grid(row=0, column=2, padx=(4, 0))

        ttk.Label(self, text=f"{MIN_FREQ:g} Hz - {MAX_FREQ:g} Hz (linear scale)",
                  foreground="gray").grid(row=2, column=0, sticky="w")

        wave = ttk.LabelFrame(self, text="Wave type", padding=8)
        wave.grid(row=3, column=0, sticky="ew", pady=12)
        for name in WAVEFORMS:
            ttk.Radiobutton(wave, text=name.capitalize(), value=name,
                            variable=self.wave_var,
                            command=self._on_wave).pack(side="left", padx=8)

        presets = ttk.LabelFrame(self, text="Presets", padding=8)
        presets.grid(row=4, column=0, sticky="ew")
        for i, note in enumerate(NOTES):
            ttk.Button(presets, text=note, width=5,
                       command=lambda n=note: self.set_frequency(NOTES[n])
                       ).grid(row=0, column=i, padx=1)
        for i, hz in enumerate(PRESET_HZ):
            label = f"{hz // 1000}k" if hz >= 1000 else str(hz)
            ttk.Button(presets, text=f"{label} Hz", width=5,
                       command=lambda h=hz: self.set_frequency(h)
                       ).grid(row=1, column=i, padx=1, pady=(4, 0))

        ttk.Label(self, text="Volume").grid(row=5, column=0, sticky="w",
                                            pady=(12, 0))
        ttk.Scale(self, from_=0, to=100, variable=self.volume_var,
                  command=self._on_volume).grid(row=6, column=0, sticky="ew")

        self.play_btn = ttk.Button(self, text="Play", command=self.toggle_play)
        self.play_btn.grid(row=7, column=0, pady=(14, 0), ipadx=20, ipady=4)

        head = ttk.Frame(self)
        head.grid(row=8, column=0, sticky="ew", pady=(14, 2))
        ttk.Label(head, text="Scope").pack(side="left")
        self.dock_btn = ttk.Button(head, text="Undock \u21f1", width=10,
                                   command=self.toggle_dock)
        self.dock_btn.pack(side="right")
        self.scope_host = ttk.Frame(self)
        self.scope_host.grid(row=9, column=0, sticky="nsew")
        self.scope_host.columnconfigure(0, weight=1)
        self.scope_win = None  # Toplevel while undocked, else None
        self.scope = Scope(self.scope_host, self.osc)
        self.scope.grid(sticky="ew")

    def toggle_dock(self):
        """Move the scope between the main window and its own window.

        Scope keeps no state of its own (it reads everything from the
        oscillator), so we just destroy it and build a fresh one.
        """
        self.scope.destroy()
        if self.scope_win is None:
            win = self.scope_win = tk.Toplevel(self)
            win.title("Scope \u2014 Frequency Sound Tester")
            win.geometry("640x360")
            win.protocol("WM_DELETE_WINDOW", self.toggle_dock)  # close = dock
            self.scope = Scope(win, self.osc)
            self.scope.pack(fill="both", expand=True)
            self.scope_host.grid_remove()
            self.dock_btn.config(text="Dock \u21f2")
        else:
            self.scope_win.destroy()
            self.scope_win = None
            self.scope_host.grid()
            self.scope = Scope(self.scope_host, self.osc)
            self.scope.grid(sticky="ew")
            self.dock_btn.config(text="Undock \u21f1")

    # -- frequency: one setter keeps slider, text box and engine in sync ------
    def set_frequency(self, freq):
        freq = clamp_freq(freq)
        self.osc.set_frequency(freq)
        self._syncing = True  # ttk.Scale.set() fires its command; ignore that
        self.slider.set(freq_to_slider(freq))
        self._syncing = False
        self.freq_text.set(f"{freq:.2f}".rstrip("0").rstrip("."))

    def _on_slider(self, pos):
        if self._syncing:
            return
        freq = slider_to_freq(pos)
        self.osc.set_frequency(freq)
        self.freq_text.set(f"{freq:.2f}".rstrip("0").rstrip("."))

    def _on_entry(self, _event=None):
        try:
            freq = float(self.freq_text.get().replace(",", "."))
        except ValueError:
            freq = self.osc.frequency  # bad input: revert to current value
        self.set_frequency(freq)

    # -- other controls ------------------------------------------------------
    def _on_wave(self):
        self.osc.set_waveform(self.wave_var.get())

    def _on_volume(self, value):
        self.osc.set_volume(float(value) / 100)

    def toggle_play(self):
        if self.osc.playing:
            self.osc.stop()
            self.play_btn.config(text="Play")
        else:
            self.osc.start()
            self.play_btn.config(text="Stop")


def main():
    root = tk.Tk()
    root.title("Frequency Sound Tester")
    root.minsize(420, 0)
    osc = Oscillator()
    App(root, osc)

    def on_close():
        osc.close()
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", on_close)
    root.mainloop()


if __name__ == "__main__":
    main()
