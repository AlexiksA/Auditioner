"""Oscilloscope-style view: graticule, phosphor-glow trace, frequency readout."""
import math
import tkinter as tk

import numpy as np

from engine import A4_HZ, render

CYCLES = 3                  # periods drawn across the screen
REFRESH_MS = 33             # ~30 fps
DIV_X, DIV_Y = 10, 8        # graticule divisions
NOTE_NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")

BG, GRID, AXIS = "#0b1014", "#18222b", "#2c3b48"
LIVE = {"glow": "#14532d", "line": "#4ade80"}
GHOST = {"glow": "#111a21", "line": "#2b4538"}   # shown while stopped
TEXT, DIM = "#d7e3ec", "#6b7f90"


def format_freq(freq):
    return f"{freq:.2f} Hz" if freq < 1000 else f"{freq / 1000:.3f} kHz"


def note_and_cents(freq):
    """Nearest equal-temperament note (A4 = A4_HZ) and the offset in cents."""
    if freq < 16:
        return "—"            # below the audible range: no note
    exact = 12 * math.log2(freq / A4_HZ)
    n = round(exact)
    cents = round((exact - n) * 100)
    name = NOTE_NAMES[(n + 9) % 12] + str(4 + (n + 9) // 12)
    return f"{name} {cents:+d}¢"


def format_span(seconds):
    if seconds >= 1:
        return f"{seconds:.3g} s"
    if seconds >= 1e-3:
        return f"{seconds * 1e3:.3g} ms"
    return f"{seconds * 1e6:.3g} µs"


class Scope(tk.Canvas):
    def __init__(self, parent, osc, height=170):
        super().__init__(parent, height=height, background=BG,
                         highlightthickness=0)
        self.osc = osc
        self._key = None            # last drawn state; skip redraw if equal
        self._after_id = None
        self.bind("<Configure>", self._layout)
        self.bind("<Destroy>", self._on_destroy)
        self._tick()

    def _on_destroy(self, event):
        if event.widget is self and self._after_id:
            self.after_cancel(self._after_id)  # no callbacks on a dead widget

    def _tick(self):
        self.redraw()
        self._after_id = self.after(REFRESH_MS, self._tick)

    def _layout(self, _event=None):
        """Build the static graticule and the items redraw() will update."""
        w, h = self.winfo_width(), self.winfo_height()
        self.delete("all")
        for i in range(1, DIV_X):
            x = w * i / DIV_X
            self.create_line(x, 0, x, h, fill=AXIS if i == DIV_X // 2 else GRID)
        for j in range(1, DIV_Y):
            y = h * j / DIV_Y
            self.create_line(0, y, w, y, fill=AXIS if j == DIV_Y // 2 else GRID)
        self.glow = self.create_line(0, h / 2, w, h / 2, width=6,
                                     capstyle="round", joinstyle="round")
        self.trace = self.create_line(0, h / 2, w, h / 2, width=2,
                                      joinstyle="round")
        big = ("TkDefaultFont", 20, "bold")
        self.t_freq = self.create_text(10, 8, anchor="nw", fill=TEXT, font=big)
        self.t_note = self.create_text(11, 42, anchor="nw", fill=DIM,
                                       font=("TkDefaultFont", 11))
        self.t_vol = self.create_text(10, h - 8, anchor="sw", fill=DIM)
        self.t_span = self.create_text(w - 10, h - 8, anchor="se", fill=DIM)
        self._key = None
        self.redraw()

    def redraw(self):
        w, h = self.winfo_width(), self.winfo_height()
        osc = self.osc
        gain = osc.gain
        key = (osc.frequency, osc.waveform, round(gain, 2),
               round(osc.volume * 100), w, h)
        if w < 2 or key == self._key or not hasattr(self, "trace"):
            return
        self._key = key

        live = gain > 0.01
        colors = LIVE if live else GHOST
        amp = gain if live else 1.0           # trace ramps with the fade
        phase = (np.arange(w) / w * CYCLES) % 1.0
        ys = h / 2 - render(osc.waveform, phase) * amp * (h / 2 - 12)
        points = np.column_stack((np.arange(w), ys)).ravel().tolist()
        self.coords(self.glow, *points)
        self.coords(self.trace, *points)
        self.itemconfig(self.glow, fill=colors["glow"])
        self.itemconfig(self.trace, fill=colors["line"])

        self.itemconfig(self.t_freq, text=format_freq(osc.frequency))
        self.itemconfig(self.t_note, text=(f"{note_and_cents(osc.frequency)}"
                                           f"  ·  {osc.waveform}"))
        self.itemconfig(self.t_vol, text=f"vol {round(osc.volume * 100)}%")
        self.itemconfig(self.t_span, text=f"{format_span(CYCLES / osc.frequency)}"
                                         f" ({CYCLES} cycles)")
