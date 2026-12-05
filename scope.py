"""Oscilloscope-style waveform view for the current oscillator settings."""
import tkinter as tk

import numpy as np

from engine import render

CYCLES = 3          # how many periods are drawn, whatever the frequency
REFRESH_MS = 33     # ~30 fps


class Scope(tk.Canvas):
    def __init__(self, parent, osc, height=140):
        super().__init__(parent, height=height, background="#101418",
                         highlightthickness=0)
        self.osc = osc
        self.bind("<Configure>", lambda _e: self.redraw())
        self._tick()

    def _tick(self):
        self.redraw()
        self.after(REFRESH_MS, self._tick)

    def redraw(self):
        w, h = self.winfo_width(), self.winfo_height()
        if w < 2 or h < 2:
            return
        self.delete("all")
        mid = h / 2
        self.create_line(0, mid, w, mid, fill="#2a323a")  # zero line

        # Draw the ideal wave: CYCLES periods across the full width, scaled by
        # volume. Flat while stopped. Drawing from the settings (instead of the
        # raw audio block) keeps the shape readable from 1 Hz to 24 kHz.
        phase = (np.arange(w) / w * CYCLES) % 1.0
        level = self.osc.volume if self.osc.playing else 0.0
        samples = render(self.osc.waveform, phase) * level
        ys = mid - samples * (mid - 6)
        points = np.column_stack((np.arange(w), ys)).ravel().tolist()
        self.create_line(*points, fill="#4ade80", width=2)
        self.create_text(w - 6, 6, anchor="ne", fill="#6b7785",
                         text=f"{CYCLES} cycles")
