from __future__ import annotations

import json
import math
import os
import random
import re
import shutil
import subprocess
import tempfile
import threading
import urllib.parse
import zipfile
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from tkinter import font as tkfont
from PIL import Image, ImageTk

try:
    from tkinterdnd2 import DND_FILES, TkinterDnD
    DND_OK = True
except ImportError:
    TkinterDnD = None
    DND_FILES = None
    DND_OK = False

ROOT_REPO = "https://github.com/Equicord/Equicord.git"
WINDOWS = os.name == "nt"
AppRoot = TkinterDnD.Tk if DND_OK else tk.Tk

GITHUB_REPO_RE = re.compile(r"^/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+(?:\.git)?/?$")


THEME = {
    "bg": "#050505",
    "surface": "#101010",
    "surface_alt": "#171717",
    "surface_hover": "#222222",
    "border": "#2b2b2b",
    "border_glow": "#bcbcbc",
    "fg": "#f4f4f4",
    "muted": "#999999",
    "accent": "#484848",
    "accent_hover": "#646464",
    "accent_soft": "#1c1c1c",
    "cyan": "#e7e7e7",
    "emerald": "#4b4b4b",
    "emerald_hover": "#646464",
    "amber": "#c5c5c5",
    "rose": "#b8b8b8",
    "snow_glow": "#474747",
    "snowflake": "#e4e4e4",
    "text_glow": "#454545",
    "log_bg": "#090909",
}
FONT_FAMILY = "Bahnschrift"
TITLE_FONT_FAMILY = "Agency FB"
MONO_FONT = "OCR A Extended"


def configure_style(root: tk.Misc) -> None:
    global FONT_FAMILY, TITLE_FONT_FAMILY, MONO_FONT
    available = set(tkfont.families(root))
    FONT_FAMILY = next(
        (name for name in ("Bahnschrift", "Century Gothic", "Segoe UI", "Arial") if name in available),
        "TkDefaultFont",
    )
    TITLE_FONT_FAMILY = next(
        (name for name in ("Agency FB", "Bahnschrift", "Century Gothic", "Segoe UI") if name in available),
        FONT_FAMILY,
    )
    MONO_FONT = next(
        (name for name in ("OCR A Extended", "Cascadia Code", "Cascadia Mono", "Consolas", "Courier New") if name in available),
        "TkFixedFont",
    )

    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass

    root.configure(bg=THEME["bg"])
    style.configure(".", background=THEME["bg"], foreground=THEME["fg"], fieldbackground=THEME["log_bg"])
    style.configure("TFrame", background=THEME["bg"])
    style.configure("Card.TFrame", background=THEME["surface"])
    style.configure("TLabel", background=THEME["surface"], foreground=THEME["fg"], font=(FONT_FAMILY, 9))
    style.configure("Bg.TLabel", background=THEME["bg"], foreground=THEME["fg"], font=(FONT_FAMILY, 9))
    style.configure("Title.TLabel", background=THEME["bg"], foreground=THEME["fg"], font=(TITLE_FONT_FAMILY, 22, "bold"))
    style.configure("Subtitle.TLabel", background=THEME["bg"], foreground=THEME["muted"], font=(FONT_FAMILY, 10))
    style.configure("Section.TLabel", background=THEME["surface"], foreground=THEME["fg"], font=(FONT_FAMILY, 10, "bold"))
    style.configure("Muted.TLabel", background=THEME["surface"], foreground=THEME["muted"], font=(FONT_FAMILY, 8))
    style.configure("Status.TLabel", background=THEME["bg"], foreground=THEME["cyan"], font=(MONO_FONT, 9, "bold"))
    style.configure("Step.TLabel", background=THEME["bg"], foreground=THEME["muted"], font=(MONO_FONT, 9, "bold"))
    style.configure(
        "Cyber.TEntry",
        fieldbackground=THEME["log_bg"],
        foreground=THEME["fg"],
        insertcolor=THEME["fg"],
        bordercolor=THEME["border"],
        lightcolor=THEME["accent"],
        darkcolor=THEME["border"],
        padding=7,
    )
    style.map(
        "Cyber.TEntry",
        bordercolor=[("focus", THEME["border_glow"])],
        lightcolor=[("focus", THEME["border_glow"])],
    )
    style.configure(
        "Vertical.TScrollbar",
        background=THEME["surface_alt"],
        troughcolor=THEME["log_bg"],
        bordercolor=THEME["border"],
        arrowcolor=THEME["muted"],
    )


class GlintTitle(tk.Canvas):
    def __init__(self, parent: tk.Misc, text: str) -> None:
        self._text_font = tkfont.Font(
            parent,
            family=TITLE_FONT_FAMILY,
            size=24,
            weight="bold",
        )
        self._characters = list(text)
        width = sum(self._text_font.measure(character) for character in self._characters)
        super().__init__(
            parent,
            width=width + 2,
            height=38,
            bg=THEME["bg"],
            highlightthickness=0,
            bd=0,
        )
        self._glyphs: list[int] = []
        self._glyph_glows: list[tuple[int, int, int, int]] = []
        x = 1
        for character in self._characters:
            self._glyph_glows.append(
                tuple(
                    self.create_text(
                        x + dx,
                        19 + dy,
                        text=character,
                        anchor="w",
                        font=self._text_font,
                        fill=THEME["text_glow"],
                    )
                    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1))
                )
            )
            x += self._text_font.measure(character)
        x = 1
        for character in self._characters:
            self._glyphs.append(
                self.create_text(
                    x,
                    19,
                    text=character,
                    anchor="w",
                    font=self._text_font,
                    fill="#b2b2b2",
                )
            )
            x += self._text_font.measure(character)

        self._glint_position = -2.0
        self._animate_glint()

    def _animate_glint(self) -> None:
        for index, glyph in enumerate(self._glyphs):
            intensity = max(0.0, 1.0 - abs(index - self._glint_position) / 1.8)
            shade = round(178 + 77 * intensity)
            color = f"#{shade:02x}{shade:02x}{shade:02x}"
            self.itemconfigure(glyph, fill=color)

        self._glint_position += 0.32
        if self._glint_position > len(self._glyphs) + 2:
            self._glint_position = -2.0
        self.after(65, self._animate_glint)


def create_card(parent: tk.Misc, title: str, badge: str = "", glyph: str = "") -> tk.Frame:
    wrap = tk.Frame(parent, bg=THEME["surface_hover"], padx=2, pady=2)
    rim = tk.Frame(wrap, bg=THEME["border"], padx=1, pady=1)
    rim.pack(fill="both", expand=True)
    card = tk.Frame(rim, bg=THEME["surface"], padx=14, pady=12)
    card.pack(fill="both", expand=True)
    top = tk.Frame(card, bg=THEME["surface"])
    top.pack(fill="x")
    if glyph:
        icon = tk.Canvas(
            top,
            width=26,
            height=26,
            bg=THEME["surface_alt"],
            highlightthickness=1,
            highlightbackground=THEME["border"],
            bd=0,
        )
        icon.pack(side="left", padx=(0, 9))
        icon_color = THEME["border_glow"]
        if glyph == "folder":
            icon.create_polygon(
                4, 8, 10, 8, 13, 11, 22, 11, 22, 20, 4, 20,
                fill="", outline=icon_color, width=1.3,
            )
        elif glyph == "build":
            icon.create_rectangle(6, 6, 20, 20, outline=icon_color, width=1.3)
            icon.create_line(6, 11, 20, 11, 13, 15, 13, 20, fill=icon_color, width=1.1)
        elif glyph == "plugin":
            icon.create_line(10, 7, 6, 7, 6, 19, 10, 19, fill=icon_color, width=1.4)
            icon.create_line(16, 7, 20, 7, 20, 19, 16, 19, fill=icon_color, width=1.4)
            icon.create_line(14, 8, 12, 18, fill=icon_color, width=1.3)
        elif glyph == "console":
            icon.create_rectangle(4, 6, 22, 20, outline=icon_color, width=1.3)
            icon.create_line(7, 10, 10, 13, 7, 16, fill=icon_color, width=1.3)
            icon.create_line(12, 16, 18, 16, fill=icon_color, width=1.2)
    ttk.Label(top, text=title, style="Section.TLabel").pack(side="left")
    if badge:
        tk.Label(
            top,
            text=badge,
            bg=THEME["accent_soft"],
            fg=THEME["muted"],
            font=(MONO_FONT, 8, "bold"),
            padx=8,
            pady=3,
        ).pack(side="right")
    tk.Frame(card, bg=THEME["border"], height=1).pack(fill="x", pady=(0, 10))
    wrap._inner = card  # type: ignore[attr-defined]
    return wrap


@dataclass
class Snowflake:
    x: float
    y: float
    size: float
    speed: float
    drift: float
    phase: float
    rotation: float
    spin: float
    trail_item: int
    glow_items: tuple[int, ...]
    spokes: tuple[int, ...]


class BlizzardBackground(tk.Canvas):
    """A lightweight field of drifting snowflakes with a soft monochrome glow."""

    def __init__(self, parent: tk.Misc) -> None:
        super().__init__(parent, bg=THEME["bg"], highlightthickness=0, bd=0)
        self._snowflakes: list[Snowflake] = []
        self._width = 1
        self._height = 1
        self._gust_phase = 0.0
        self.bind("<Configure>", self._resize)
        self.after(55, self._animate)

    def _resize(self, event: tk.Event) -> None:
        self._width = max(event.width, 1)
        self._height = max(event.height, 1)
        count = max(16, min(26, (self._width * self._height) // 36000))
        if len(self._snowflakes) == count:
            return

        self.delete("snow")
        self._snowflakes.clear()
        for _ in range(count):
            snowflake = Snowflake(
                x=random.uniform(0, self._width),
                y=random.uniform(0, self._height),
                size=random.uniform(2.0, 5.5),
                speed=random.uniform(0.8, 2.0),
                drift=random.uniform(-0.55, 0.55),
                phase=random.uniform(0, math.tau),
                rotation=random.uniform(0, math.tau),
                spin=random.uniform(-0.025, 0.025),
                trail_item=0,
                glow_items=(0, 0),
                spokes=(0, 0, 0),
            )
            snowflake.trail_item = self.create_line(
                0, 0, 0, 0,
                fill="#303030",
                width=1,
                capstyle=tk.ROUND,
                tags="snow",
            )
            snowflake.glow_items = tuple(
                self.create_oval(
                    0, 0, 0, 0,
                    fill=THEME["snow_glow"],
                    outline="",
                    tags="snow",
                )
                for _ in range(2)
            )
            snowflake.spokes = tuple(
                self.create_line(
                    0, 0, 0, 0,
                    fill=THEME["snowflake"],
                    width=1.2,
                    capstyle=tk.ROUND,
                    tags="snow",
                )
                for _ in range(3)
            )
            self._snowflakes.append(snowflake)

    def _animate(self) -> None:
        if not self.winfo_exists():
            return
        self._gust_phase += 0.025
        wind = math.sin(self._gust_phase) * 0.32
        for flake in self._snowflakes:
            flake.phase += 0.08
            flake.rotation += flake.spin
            flake.x += flake.drift + wind + math.sin(flake.phase) * 0.3
            flake.y += flake.speed
            if flake.y - flake.size > self._height:
                flake.y = -flake.size
                flake.x = random.uniform(0, self._width)
            if flake.x < -flake.size * 2:
                flake.x = self._width + flake.size
            elif flake.x > self._width + flake.size * 2:
                flake.x = -flake.size

            pulse = (math.sin(flake.phase * 1.7) + 1) * 0.5
            halo = round(43 + pulse * 18)
            halo_color = f"#{halo:02x}{halo:02x}{halo:02x}"
            core = round(190 + pulse * 55)
            core_color = f"#{core:02x}{core:02x}{core:02x}"
            trail_length = flake.size * (2.3 + flake.speed * 0.6)
            drift = flake.drift + wind
            self.coords(
                flake.trail_item,
                flake.x - drift * trail_length * 0.45,
                flake.y - trail_length,
                flake.x,
                flake.y,
            )
            outer_radius = flake.size * (2.4 + pulse * 0.3)
            inner_radius = flake.size * (1.35 + pulse * 0.2)
            for item, radius, shade in zip(
                flake.glow_items,
                (outer_radius, inner_radius),
                (round(30 + pulse * 12), round(48 + pulse * 20)),
            ):
                color = f"#{shade:02x}{shade:02x}{shade:02x}"
                self.coords(
                    item,
                    flake.x - radius,
                    flake.y - radius,
                    flake.x + radius,
                    flake.y + radius,
                )
                self.itemconfigure(item, fill=color)
            for index, item in enumerate(flake.spokes):
                angle = flake.rotation + index * math.pi / 3
                dx = math.cos(angle) * flake.size
                dy = math.sin(angle) * flake.size
                self.coords(item, flake.x - dx, flake.y - dy, flake.x + dx, flake.y + dy)
                self.itemconfigure(item, fill=core_color)
            self.itemconfigure(flake.trail_item, fill=halo_color)

        self.after(55, self._animate)


class AnimatedPulseBar(tk.Canvas):
    def __init__(self, parent: tk.Misc, width: int = 240, height: int = 8) -> None:
        super().__init__(
            parent,
            width=width,
            height=height,
            bg=THEME["surface_alt"],
            highlightthickness=1,
            highlightbackground=THEME["border"],
            bd=0,
        )
        self._bar_w = max(48, width // 4)
        self._pos = -self._bar_w
        self._active = False
        self._job: str | None = None
        self._bar = self.create_rectangle(
            self._pos, 0, self._pos + self._bar_w, height,
            fill=THEME["cyan"], outline="",
        )
        self.bind("<Configure>", self._on_resize)

    def _on_resize(self, event: tk.Event) -> None:
        self._bar_w = max(56, event.width // 4)
        self.coords(self._bar, self._pos, 0, self._pos + self._bar_w, event.height)

    def start(self, color: str | None = None) -> None:
        self.itemconfigure(self._bar, fill=color or THEME["cyan"])
        self._active = True
        if self._job is None:
            self._tick()

    def stop(self, color: str | None = None) -> None:
        self._active = False
        if self._job is not None:
            self.after_cancel(self._job)
            self._job = None
        width = max(self.winfo_width(), 120)
        height = max(self.winfo_height(), 8)
        self._pos = 0
        self.coords(self._bar, 0, 0, width, height)
        self.itemconfigure(self._bar, fill=color or THEME["emerald"])

    def reset_idle(self) -> None:
        self._active = False
        if self._job is not None:
            self.after_cancel(self._job)
            self._job = None
        height = max(self.winfo_height(), 8)
        self._pos = -self._bar_w
        self.coords(self._bar, self._pos, 0, self._pos + self._bar_w, height)
        self.itemconfigure(self._bar, fill=THEME["accent"])

    def _tick(self) -> None:
        if not self._active:
            self._job = None
            return
        width = max(self.winfo_width(), 120)
        height = max(self.winfo_height(), 8)
        self._pos += 9
        if self._pos > width + 12:
            self._pos = -self._bar_w
        self.coords(self._bar, self._pos, 0, self._pos + self._bar_w, height)
        self._job = self.after(18, self._tick)


class NeonButton(tk.Canvas):
    def __init__(
        self,
        parent: tk.Misc,
        text: str,
        command,
        bg: str = THEME["surface_alt"],
        hover_bg: str = THEME["surface_hover"],
        fg: str = THEME["fg"],
        border: str = THEME["border"],
        hover_border: str = THEME["accent_hover"],
        font: tuple | None = None,
        height: int = 34,
        padx: int = 14,
        icon: str | None = None,
    ) -> None:
        self._font = font or (FONT_FAMILY, 9, "bold")
        text_width = tkfont.Font(root=parent, font=self._font).measure(text)
        requested_width = max(height, text_width + padx * 2 + (22 if icon else 0))
        super().__init__(
            parent,
            width=requested_width,
            height=height,
            bg=THEME["surface"],
            highlightthickness=0,
            bd=0,
            cursor="hand2",
        )
        self._command = command
        self._bg = bg
        self._hover_bg = hover_bg
        self._fg = fg
        self._border = border
        self._hover_border = hover_border
        self._icon = icon
        self._height = height
        self._hovered = False
        self._pressed = False
        self._disabled = False
        self._hover_level = 0.0
        self._hover_target = 0.0
        self._animation_job: str | None = None

        self._glow = self.create_rectangle(2, 2, 100, height - 2, fill="", outline=THEME["border"], width=3)
        self._rect = self.create_rectangle(3, 2, 99, height - 2, fill=bg, outline=border, width=1)
        self._icon_items = self._draw_icon(icon) if icon else []
        label_x = (requested_width + 20) // 2 if icon else requested_width // 2
        label_y = height // 2
        self._label_glows = [
            self.create_text(
                label_x + dx,
                label_y + dy,
                text=text,
                fill=THEME["text_glow"],
                font=self._font,
            )
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1))
        ]
        self._label = self.create_text(
            label_x,
            label_y,
            text=text,
            fill=fg,
            font=self._font,
        )
        self.bind("<Configure>", self._redraw)
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)

    def _draw_icon(self, icon: str) -> list[int]:
        x, y = 16, self._height // 2
        color = self._fg
        items: list[int] = []
        if icon == "spark":
            items.append(self.create_polygon(
                x + 1, y - 9, x - 2, y - 2, x - 6, y, x - 2, y + 2,
                x - 1, y + 8, x + 2, y + 2, x + 6, y, x + 2, y - 2,
                fill=color, outline=color, tags="icon",
            ))
        elif icon == "stop":
            items.append(self.create_rectangle(x - 4, y - 4, x + 4, y + 4, fill=color, outline="", tags="icon"))
        elif icon == "folder":
            items.append(self.create_polygon(
                x - 8, y - 5, x - 2, y - 5, x, y - 2, x + 8, y - 2,
                x + 8, y + 6, x - 8, y + 6,
                fill="", outline=color, width=1.5, tags="icon",
            ))
        elif icon == "open":
            items.append(self.create_rectangle(x - 8, y - 6, x + 4, y + 6, outline=color, width=1.4, tags="icon"))
            items.append(self.create_line(x - 1, y + 1, x + 7, y - 7, fill=color, width=1.6, arrow=tk.LAST, tags="icon"))
        elif icon == "target":
            for radius in (3, 7):
                items.append(self.create_oval(x - radius, y - radius, x + radius, y + radius, outline=color, width=1, tags="icon"))
            items.append(self.create_line(x, y - 9, x, y - 5, x, y + 5, x, y + 9, fill=color, width=1, tags="icon"))
            items.append(self.create_line(x - 9, y, x - 5, y, x + 5, y, x + 9, y, fill=color, width=1, tags="icon"))
        elif icon == "sync":
            items.append(self.create_line(x - 7, y - 2, x - 4, y - 6, x + 3, y - 6, x + 7, y - 2,
                                          fill=color, width=1.5, arrow=tk.LAST, smooth=True, tags="icon"))
            items.append(self.create_line(x + 7, y + 2, x + 4, y + 6, x - 3, y + 6, x - 7, y + 2,
                                          fill=color, width=1.5, arrow=tk.LAST, smooth=True, tags="icon"))
        elif icon == "check":
            items.append(self.create_line(x - 7, y, x - 2, y + 5, x + 7, y - 5, fill=color, width=2, tags="icon"))
        elif icon == "package":
            items.append(self.create_rectangle(x - 7, y - 6, x + 7, y + 6, outline=color, width=1.4, tags="icon"))
            items.append(self.create_line(x - 7, y - 2, x + 7, y - 2, x, y + 2, x, y + 6,
                                          fill=color, width=1, tags="icon"))
        elif icon == "play":
            items.append(self.create_polygon(x - 4, y - 7, x + 6, y, x - 4, y + 7,
                                              fill=color, outline=color, tags="icon"))
        elif icon == "terminal":
            items.append(self.create_rectangle(x - 8, y - 6, x + 8, y + 6, outline=color, width=1.4, tags="icon"))
            items.append(self.create_line(x - 5, y - 2, x - 2, y, x - 5, y + 2, fill=color, width=1.4, tags="icon"))
            items.append(self.create_line(x, y + 3, x + 4, y + 3, fill=color, width=1.2, tags="icon"))
        elif icon == "web":
            items.append(self.create_rectangle(x - 8, y - 6, x + 8, y + 6, outline=color, width=1.3, tags="icon"))
            items.append(self.create_line(x - 8, y - 2, x + 8, y - 2, fill=color, width=1, tags="icon"))
            for dot in (-5, -2, 1):
                items.append(self.create_oval(x + dot - 0.6, y - 5, x + dot + 0.6, y - 4,
                                              fill=color, outline="", tags="icon"))
        elif icon == "branch":
            items.append(self.create_line(x - 5, y - 6, x - 5, y + 6, x + 5, y + 6, x + 5, y - 5,
                                          fill=color, width=1.4, tags="icon"))
            for point_y in (-6, 6, -5):
                point_x = x - 5 if point_y != -5 else x + 5
                items.append(self.create_oval(point_x - 2, y + point_y - 2, point_x + 2, y + point_y + 2,
                                              fill=THEME["surface_alt"], outline=color, width=1.3, tags="icon"))
        elif icon == "archive":
            items.append(self.create_rectangle(x - 7, y - 4, x + 7, y + 6, outline=color, width=1.3, tags="icon"))
            items.append(self.create_rectangle(x - 8, y - 7, x + 8, y - 3, outline=color, width=1.3, tags="icon"))
            items.append(self.create_line(x - 2, y, x + 2, y, fill=color, width=1.3, tags="icon"))
        elif icon == "trash":
            items.append(self.create_rectangle(x - 5, y - 4, x + 5, y + 7, outline=color, width=1.3, tags="icon"))
            items.append(self.create_line(x - 7, y - 6, x + 7, y - 6, fill=color, width=1.3, tags="icon"))
            items.append(self.create_line(x - 2, y - 8, x + 2, y - 8, fill=color, width=1.3, tags="icon"))
            items.append(self.create_line(x - 2, y - 1, x - 2, y + 4, fill=color, width=1, tags="icon"))
            items.append(self.create_line(x + 2, y - 1, x + 2, y + 4, fill=color, width=1, tags="icon"))
        elif icon == "uninstall":
            items.append(self.create_line(
                x, y - 8, x, y + 2,
                fill=color, width=1.5, arrow=tk.LAST, tags="icon",
            ))
            items.append(self.create_line(
                x - 7, y + 2, x - 7, y + 7, x + 7, y + 7, x + 7, y + 2,
                fill=color, width=1.4, tags="icon",
            ))
        elif icon in ("chevron-down", "chevron-up"):
            direction = 1 if icon == "chevron-down" else -1
            items.append(self.create_line(
                x - 5, y - 2 * direction, x, y + 3 * direction, x + 5, y - 2 * direction,
                fill=color, width=1.6, tags="icon",
            ))
        return items

    def set_icon(self, icon: str) -> None:
        for item in self._icon_items:
            self.delete(item)
        self._icon = icon
        self._icon_items = self._draw_icon(icon)
        self._redraw()

    @staticmethod
    def _blend(start: str, end: str, amount: float) -> str:
        start_rgb = tuple(int(start[index:index + 2], 16) for index in (1, 3, 5))
        end_rgb = tuple(int(end[index:index + 2], 16) for index in (1, 3, 5))
        channels = tuple(round(a + (b - a) * amount) for a, b in zip(start_rgb, end_rgb))
        return "#{:02x}{:02x}{:02x}".format(*channels)

    def _redraw(self, _event: tk.Event | None = None) -> None:
        width = max(self.winfo_width(), 20)
        height = max(self.winfo_height(), self._height)
        level = self._hover_level
        fill = self._blend(self._bg, self._hover_bg, level)
        border = self._blend(self._border, self._hover_border, level)
        glow = self._blend(THEME["border"], THEME["border_glow"], level * 0.72)
        offset_y = 1 if self._pressed and not self._disabled else 0
        self.coords(self._glow, 2, 2, width - 2, height - 2)
        self.itemconfigure(self._glow, outline=THEME["border"] if self._disabled else glow)
        self.coords(self._rect, 3, 2 + offset_y, width - 3, height - 2 + offset_y)
        self.itemconfigure(
            self._rect,
            fill=THEME["surface_alt"] if self._disabled else fill,
            outline=THEME["border"] if self._disabled else border,
            width=1 if self._disabled else 1 + round(level),
        )
        label_x = (width + 20) // 2 if self._icon_items else width // 2
        label_y = height // 2 + offset_y
        for item, (dx, dy) in zip(self._label_glows, ((-1, 0), (1, 0), (0, -1), (0, 1))):
            self.coords(item, label_x + dx, label_y + dy)
            self.itemconfigure(
                item,
                fill=THEME["surface_alt"] if self._disabled else THEME["text_glow"],
            )
        self.coords(self._label, label_x, label_y)
        self.itemconfigure(self._label, fill=THEME["muted"] if self._disabled else self._fg)

    def _animate_hover(self) -> None:
        self._animation_job = None
        difference = self._hover_target - self._hover_level
        if abs(difference) < 0.04:
            self._hover_level = self._hover_target
        else:
            self._hover_level += difference * 0.28
        self._redraw()
        if self._hover_level != self._hover_target:
            self._animation_job = self.after(16, self._animate_hover)

    def _set_hover(self, hovered: bool) -> None:
        self._hovered = hovered
        self._hover_target = 1.0 if hovered else 0.0
        if self._animation_job is None:
            self._animate_hover()

    def set_disabled(self, disabled: bool) -> None:
        self._disabled = disabled
        self.configure(cursor="" if disabled else "hand2")
        self._set_hover(False)
        self._redraw()

    def _on_enter(self, _event: tk.Event) -> None:
        if not self._disabled:
            self._set_hover(True)

    def _on_leave(self, _event: tk.Event) -> None:
        self._pressed = False
        self._set_hover(False)

    def _on_press(self, _event: tk.Event) -> None:
        if not self._disabled:
            self._pressed = True
            self._redraw()

    def _on_release(self, event: tk.Event) -> None:
        if self._disabled:
            return
        was_pressed = self._pressed
        self._pressed = False
        self._redraw()
        if was_pressed and 0 <= event.x <= self.winfo_width() and 0 <= event.y <= self.winfo_height():
            self._command()


class PathField(tk.Frame):
    def __init__(
        self,
        parent: tk.Misc,
        variable: tk.StringVar,
        title: str,
        detail: str,
        glyph: str,
        actions: list[tuple[str, Callable[[], None], str]],
    ) -> None:
        super().__init__(parent, bg=THEME["surface"])
        self._hover_level = 0.0
        self._hover_target = 0.0
        self._hover_job: str | None = None
        self._expanded = False
        self._current_height = 0.0
        self._target_height = 30
        self._expand_job: str | None = None

        self._row = tk.Frame(
            self,
            bg=THEME["surface_alt"],
            padx=7,
            pady=4,
            highlightthickness=1,
            highlightbackground=THEME["border"],
        )
        self._row.pack(fill="x")
        self._action_group = tk.Frame(self._row, bg=THEME["surface_alt"])
        self._action_group.pack(side="right")

        self._identity = tk.Frame(self._row, bg=THEME["surface_alt"])
        self._identity.pack(side="left", fill="y", padx=(8, 0))
        self._identity_icon = tk.Canvas(
            self._identity,
            width=28,
            height=28,
            bg=THEME["surface_alt"],
            highlightthickness=0,
            bd=0,
        )
        self._identity_icon.pack(side="left", padx=(0, 8))
        icon_color = THEME["border_glow"]
        if glyph == "folder":
            self._identity_icon.create_polygon(
                3, 8, 10, 8, 13, 11, 24, 11, 24, 21, 3, 21,
                fill="", outline=icon_color, width=1.4,
            )
            self._identity_icon.create_line(4, 12, 23, 12, fill=THEME["border"], width=1)
        else:
            self._identity_icon.create_rectangle(3, 4, 25, 19, outline=icon_color, width=1.4)
            self._identity_icon.create_line(10, 23, 18, 23, fill=icon_color, width=1.4)
            self._identity_icon.create_line(14, 19, 14, 23, fill=icon_color, width=1.4)

        identity_text = tk.Frame(self._identity, bg=THEME["surface_alt"])
        identity_text.pack(side="left", anchor="center")
        self._identity_detail = tk.Label(
            identity_text,
            text=detail,
            bg=THEME["surface_alt"],
            fg=THEME["muted"],
            font=(MONO_FONT, 7, "bold"),
            anchor="w",
        )
        self._identity_detail.pack(anchor="w")
        self._identity_title = tk.Label(
            identity_text,
            text=title,
            bg=THEME["surface_alt"],
            fg=THEME["fg"],
            font=(FONT_FAMILY, 9, "bold"),
            anchor="w",
        )
        self._identity_title.pack(anchor="w")

        self.action_buttons: list[NeonButton] = []
        for text, command, icon in actions:
            button = NeonButton(
                self._action_group,
                text=text,
                command=command,
                height=30,
                padx=10,
                icon=icon,
            )
            button.pack(side="left", padx=(0, 4))
            self.action_buttons.append(button)

        self._entry_border = tk.Frame(
            self._row,
            bg=THEME["border"],
            padx=1,
            pady=1,
            highlightthickness=1,
            highlightbackground=THEME["border"],
        )
        self._entry_border.pack_propagate(False)
        entry_inner = tk.Frame(self._entry_border, bg=THEME["surface"])
        entry_inner.pack(fill="both", expand=True)
        self.entry = ttk.Entry(entry_inner, textvariable=variable, style="Cyber.TEntry")
        self.entry.pack(side="left", fill="both", expand=True)
        self._expand_button = NeonButton(
            self._row,
            text="",
            command=self.toggle_expanded,
            height=30,
            padx=2,
            icon="chevron-down",
        )
        self._expand_button.pack(side="right", padx=(4, 0))

        for widget in (
            self._row,
            self._action_group,
            self._identity,
            self._identity_icon,
            identity_text,
            self._identity_detail,
            self._identity_title,
            self._entry_border,
            entry_inner,
            self.entry,
            self._expand_button,
            *self.action_buttons,
        ):
            widget.bind("<Enter>", self._on_enter, add="+")
            widget.bind("<Leave>", self._on_leave, add="+")

    def toggle_expanded(self) -> None:
        self._expanded = not self._expanded
        self._expand_button.set_icon("chevron-up" if self._expanded else "chevron-down")
        if self._expanded:
            if not self._entry_border.winfo_manager():
                self._identity.pack_forget()
                self._current_height = 0.0
                self._entry_border.configure(height=0)
                self._entry_border.pack_propagate(False)
                self._entry_border.pack(
                    side="left",
                    fill="both",
                    expand=True,
                    padx=(0, 6),
                    before=self._action_group,
                )
            self._target_height = 30
        else:
            self._target_height = 0
        if self._expand_job is None:
            self._step_expansion()

    def _on_enter(self, _event: tk.Event) -> None:
        self._hover_target = 1.0
        self._animate_border()

    def _on_leave(self, _event: tk.Event) -> None:
        self._hover_target = 0.0
        self._animate_border()

    def _step_expansion(self) -> None:
        self._expand_job = None
        delta = self._target_height - self._current_height
        if abs(delta) < 1:
            self._current_height = float(self._target_height)
        else:
            self._current_height += delta * 0.28
        self._entry_border.configure(height=round(self._current_height))
        if self._current_height == 0 and not self._expanded:
            self._entry_border.pack_forget()
            self._entry_border.pack_propagate(True)
            self._identity.pack(side="left", fill="y", padx=(8, 0), before=self._action_group)
        elif self._current_height != self._target_height:
            self._expand_job = self.after(16, self._step_expansion)

    def _animate_border(self) -> None:
        if self._hover_job is None:
            self._step_border()

    def _step_border(self) -> None:
        self._hover_job = None
        delta = self._hover_target - self._hover_level
        if abs(delta) < 0.025:
            self._hover_level = self._hover_target
        else:
            self._hover_level += delta * 0.24
        color = NeonButton._blend(THEME["border"], THEME["border_glow"], self._hover_level)
        self._row.configure(highlightbackground=color)
        self._entry_border.configure(bg=color, highlightbackground=color)
        if self._hover_level != self._hover_target:
            self._hover_job = self.after(16, self._step_border)


def refresh_windows_path() -> None:
    """Reloads User + Machine PATH from registry so newly installed tools work immediately."""
    if not WINDOWS:
        return
    try:
        import winreg

        paths: list[str] = []
        for root, subkey in (
            (winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"),
            (winreg.HKEY_CURRENT_USER, r"Environment"),
        ):
            try:
                with winreg.OpenKey(root, subkey) as key:
                    val, _ = winreg.QueryValueEx(key, "Path")
                    if val:
                        paths.extend(os.path.expandvars(str(val)).split(";"))
            except OSError:
                pass

        paths.extend([
            r"C:\Program Files\Git\cmd",
            r"C:\Program Files\nodejs",
            os.path.expandvars(r"%APPDATA%\npm"),
            os.path.expandvars(r"%LOCALAPPDATA%\pnpm"),
        ])

        seen: set[str] = set()
        cleaned: list[str] = []
        for item in paths:
            clean = item.strip()
            if clean and clean.lower() not in seen:
                seen.add(clean.lower())
                cleaned.append(clean)

        os.environ["PATH"] = ";".join(cleaned)
    except Exception:
        pass


def resolve_cmd(name: str) -> str | None:
    candidates = [f"{name}.cmd", f"{name}.exe", f"{name}.bat", name] if WINDOWS else [name]
    for candidate in candidates:
        found = shutil.which(candidate)
        if found:
            return found

    if WINDOWS:
        refresh_windows_path()
        for candidate in candidates:
            found = shutil.which(candidate)
            if found:
                return found

    return None


def normalize_cmd_args(args: list[str]) -> list[str]:
    if not args:
        return args
    first = str(args[0])
    if WINDOWS and first.lower().endswith((".cmd", ".bat")):
        return ["cmd.exe", "/d", "/s", "/c", first, *args[1:]]
    return args


def run_stream(args: list[str], cwd: Path, emit, cancel_event: threading.Event | None = None) -> int:
    final_args = normalize_cmd_args(args)
    creationflags = subprocess.CREATE_NO_WINDOW if WINDOWS else 0
    proc: subprocess.Popen | None = None
    try:
        proc = subprocess.Popen(
            final_args,
            cwd=str(cwd),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
            creationflags=creationflags,
        )
        assert proc.stdout is not None
        for line in proc.stdout:
            if cancel_event and cancel_event.is_set():
                proc.terminate()
                emit("Process cancelled by user.")
                return -2
            emit(line.rstrip("\r\n"))
        return proc.wait()
    except Exception as exc:
        emit(f"ERROR: {exc}")
        return -1


def is_within_directory(base: Path, target: Path) -> bool:
    base_resolved = base.resolve()
    target_resolved = target.resolve()
    try:
        target_resolved.relative_to(base_resolved)
        return True
    except ValueError:
        return False


def format_repo_url(raw_url: str) -> str:
    cleaned = raw_url.strip()
    if cleaned.endswith("/"):
        cleaned = cleaned[:-1]
    return cleaned


class Manager(AppRoot):
    def __init__(self) -> None:
        super().__init__()

        self.title("RogueInjector")
        app_dir = Path(__file__).resolve().parent
        if WINDOWS:
            self.iconbitmap(str(app_dir / "logo.ico"))
        with Image.open(app_dir / "logo.jpg") as logo:
            logo_image = logo.convert("RGB")
            logo_image.thumbnail((38, 38), Image.Resampling.LANCZOS)
            self._logo_photo = ImageTk.PhotoImage(logo_image)
        self.geometry("1040x820")
        self.minsize(860, 700)

        default_repo = str(Path.home() / "Equicord")
        self.repo_var = tk.StringVar(value=default_repo)
        self.discord_var = tk.StringVar()
        self.plugin_url = tk.StringVar()
        self.status_var = tk.StringVar(value="SYSTEM READY")
        self.step_var = tk.StringVar(value="IDLE")

        self._lock = threading.Lock()
        self._busy = False
        self._cancel_event = threading.Event()
        self._buttons: list[NeonButton] = []
        self._badge_phase = 0.0
        self._badge_job: str | None = None

        self._style()
        self._ui()
        self._animate_badge()

        self.detect_discord(silent=True)
        self.write(f"[INIT] Default Equicord path set to: {default_repo}")

    # ---------------- STYLING ----------------

    def _style(self) -> None:
        configure_style(self)

    def _card(self, parent: tk.Misc, title: str, badge: str = "", glyph: str = "") -> tk.Frame:
        return create_card(parent, title, badge, glyph)

    def _reg_btn(self, btn: NeonButton, is_stop: bool = False) -> NeonButton:
        if not is_stop:
            self._buttons.append(btn)
        return btn

    # ---------------- UI BUILD ----------------

    def _ui(self) -> None:
        root_pad = tk.Frame(self, bg=THEME["bg"], padx=16, pady=14)
        root_pad.pack(fill="both", expand=True)
        self._blizzard_bg = BlizzardBackground(root_pad)
        self._blizzard_bg.place(x=0, y=0, relwidth=1, relheight=1)

        # Top Hero Header
        hero = tk.Frame(root_pad, bg=THEME["bg"])
        hero.pack(fill="x", pady=(0, 12))

        hero_left = tk.Frame(hero, bg=THEME["bg"])
        hero_left.pack(side="left", fill="x", expand=True)

        title_row = tk.Frame(hero_left, bg=THEME["bg"])
        title_row.pack(anchor="w")

        tk.Label(
            title_row,
            image=self._logo_photo,
            bg=THEME["bg"],
            bd=0,
        ).pack(side="left", padx=(0, 9))
        GlintTitle(title_row, "RogueInjector").pack(side="left")
        self._live_pill = tk.Label(
            title_row,
            text="ONLINE",
            bg=THEME["surface_alt"],
            fg=THEME["emerald"],
            font=(MONO_FONT, 8, "bold"),
            padx=8,
            pady=3,
        )
        self._live_pill.pack(side="left", padx=(10, 0), pady=(4, 0))

        hero_right = tk.Frame(hero, bg=THEME["bg"])
        hero_right.pack(side="right", padx=(12, 0))

        self._hero_btn = self._reg_btn(
            NeonButton(
                hero_right,
                text="Auto Setup",
                command=self.one_click_auto_setup,
                bg=THEME["emerald"],
                hover_bg=THEME["emerald_hover"],
                fg="#ffffff",
                border=THEME["border_glow"],
                hover_border=THEME["border_glow"],
                font=(FONT_FAMILY, 10, "bold"),
                height=42,
                padx=18,
                icon="spark",
            )
        )
        self._hero_btn.pack(side="left")

        self._stop_btn = NeonButton(
            hero_right,
            text="Stop",
            command=self.cancel_task,
            bg=THEME["surface_alt"],
            hover_bg=THEME["surface_hover"],
            fg="#d0d0d0",
            border=THEME["border"],
            hover_border=THEME["rose"],
            font=(FONT_FAMILY, 9, "bold"),
            height=42,
            padx=12,
            icon="stop",
        )
        self._stop_btn.set_disabled(True)
        self._stop_btn.pack(side="left", padx=(8, 0))

        # Two-column middle area
        mid = tk.Frame(root_pad, bg=THEME["bg"])
        mid.pack(fill="x", pady=(0, 10))
        mid.columnconfigure(0, weight=1, uniform="mid")
        mid.columnconfigure(1, weight=1, uniform="mid")

        left_col = tk.Frame(mid, bg=THEME["bg"])
        left_col.grid(row=0, column=0, sticky="nsew", padx=(0, 6))

        right_col = tk.Frame(mid, bg=THEME["bg"])
        right_col.grid(row=0, column=1, sticky="nsew", padx=(6, 0))

        # Paths Card
        paths_wrap = self._card(left_col, "Paths", glyph="folder")
        paths_wrap.pack(fill="x", pady=(0, 10))
        paths = paths_wrap._inner  # type: ignore[attr-defined]

        repo_row = PathField(
            paths,
            self.repo_var,
            title="Equicord / Vencord source",
            detail="SOURCE FOLDER",
            glyph="folder",
            actions=[
                ("Browse", self.browse_repo, "folder"),
                ("Open", self.open_repo, "open"),
            ],
        )
        repo_row.pack(fill="x", pady=(3, 8))
        for button in repo_row.action_buttons:
            self._reg_btn(button)

        disc_row = PathField(
            paths,
            self.discord_var,
            title="Discord installation",
            detail="CLIENT FOLDER",
            glyph="monitor",
            actions=[
                ("Detect", lambda: self.detect_discord(silent=False), "target"),
                ("Browse", self.browse_discord, "folder"),
            ],
        )
        disc_row.pack(fill="x", pady=(3, 0))
        for button in disc_row.action_buttons:
            self._reg_btn(button)

        # Setup & Build Card
        setup_wrap = self._card(left_col, "Build", glyph="build")
        setup_wrap.pack(fill="x")
        setup = setup_wrap._inner  # type: ignore[attr-defined]

        s_grid = tk.Frame(setup, bg=THEME["surface"])
        s_grid.pack(fill="x", pady=(0, 6))
        for c in range(3):
            s_grid.columnconfigure(c, weight=1, uniform="s")

        setup_btns = [
            ("Sync", self.setup_repo, THEME["accent"], THEME["accent_hover"], "sync"),
            ("Check", self.check_tools, THEME["surface_alt"], THEME["surface_hover"], "check"),
            ("Install", self.install_deps, THEME["surface_alt"], THEME["surface_hover"], "package"),
        ]
        for idx, (lbl, fn, bg_c, hov_c, icon) in enumerate(setup_btns):
            b = self._reg_btn(
                NeonButton(s_grid, text=lbl, command=fn, bg=bg_c, hover_bg=hov_c, height=32, padx=8, icon=icon)
            )
            b.grid(row=0, column=idx, sticky="ew", padx=(0 if idx == 0 else 4, 0))

        b_grid = tk.Frame(setup, bg=THEME["surface"])
        b_grid.pack(fill="x")
        for c in range(2):
            b_grid.columnconfigure(c, weight=1, uniform="b")

        build_btns = [
            ("Build", self.build, THEME["accent"], THEME["accent_hover"], "package"),
            ("Build + Run", self.build_then_installer, THEME["surface_hover"], THEME["accent"], "play"),
            ("Installer", self.open_installer, THEME["surface_alt"], THEME["surface_hover"], "terminal"),
            ("Web Build", self.build_web, THEME["surface_alt"], THEME["surface_hover"], "web"),
            ("Uninstall", self.uninstall_client_mod, THEME["surface_alt"], THEME["surface_hover"], "uninstall"),
        ]
        for idx, (lbl, fn, bg_c, hov_c, icon) in enumerate(build_btns):
            r, c = divmod(idx, 2)
            b = self._reg_btn(
                NeonButton(b_grid, text=lbl, command=fn, bg=bg_c, hover_bg=hov_c, height=32, padx=8, icon=icon)
            )
            b.grid(
                row=r,
                column=c,
                sticky="ew",
                padx=(0 if c == 0 else 4, 0),
                pady=(0 if r == 0 else 6, 0),
            )

        # Plugin Importer Card
        plug_wrap = self._card(right_col, "Plugin Import", glyph="plugin")
        plug_wrap.pack(fill="both", expand=True)
        plug = plug_wrap._inner  # type: ignore[attr-defined]

        ttk.Label(plug, text="GitHub URL").pack(anchor="w")
        ttk.Entry(plug, textvariable=self.plugin_url, style="Cyber.TEntry").pack(fill="x", pady=(3, 8))

        p_row = tk.Frame(plug, bg=THEME["surface"])
        p_row.pack(fill="x", pady=(0, 8))
        p_row.columnconfigure(0, weight=1)
        p_row.columnconfigure(1, weight=1)

        self._reg_btn(
            NeonButton(
                p_row,
                text="Clone Repo",
                command=self.clone_plugin,
                bg=THEME["accent"],
                hover_bg=THEME["accent_hover"],
                height=32,
                padx=10,
                icon="branch",
            )
        ).grid(row=0, column=0, sticky="ew", padx=(0, 4))

        self._reg_btn(
            NeonButton(
                p_row,
                text="Import ZIP",
                command=self.pick_zip,
                bg=THEME["surface_alt"],
                hover_bg=THEME["surface_hover"],
                height=32,
                padx=10,
                icon="archive",
            )
        ).grid(row=0, column=1, sticky="ew", padx=(4, 0))

        self.dropzone = tk.Canvas(
            plug,
            bg=THEME["log_bg"],
            height=112,
            highlightthickness=1,
            highlightbackground=THEME["border"],
            bd=0,
        )
        self._dropzone_label = self.dropzone.create_text(
            0,
            0,
            text="Drop ZIP here",
            fill=THEME["fg"],
            font=(FONT_FAMILY, 10, "bold"),
        )
        self._dropzone_icon: list[int] = []
        self.dropzone.pack(fill="both", expand=True)
        self.dropzone.bind("<Configure>", self._draw_dropzone)
        self._draw_dropzone(None)

        if DND_OK:
            self.dropzone.drop_target_register(DND_FILES)
            self.dropzone.dnd_bind("<<Drop>>", self.drop_event)
            self.dropzone.dnd_bind("<<DragEnter>>", self._drop_enter)
            self.dropzone.dnd_bind("<<DragLeave>>", self._drop_leave)

        # Status + Animated Progress Bar
        status_bar = tk.Frame(root_pad, bg=THEME["bg"])
        status_bar.pack(fill="x", pady=(2, 6))

        status_top = tk.Frame(status_bar, bg=THEME["bg"])
        status_top.pack(fill="x", pady=(0, 4))

        ttk.Label(status_top, textvariable=self.status_var, style="Status.TLabel").pack(side="left")
        ttk.Label(status_top, textvariable=self.step_var, style="Step.TLabel").pack(side="left", padx=(14, 0))

        self._reg_btn(
            NeonButton(
                status_top,
                text="Clear",
                command=self.clear_log,
                bg=THEME["surface_alt"],
                hover_bg=THEME["surface_hover"],
                height=26,
                padx=10,
                font=(FONT_FAMILY, 8, "bold"),
                icon="trash",
            )
        ).pack(side="right")

        self._pulse = AnimatedPulseBar(status_bar, width=900, height=7)
        self._pulse.pack(fill="x")

        # Live Console Log
        log_wrap = self._card(root_pad, "Console", glyph="console")
        log_wrap.pack(fill="both", expand=True)
        log_inner = log_wrap._inner  # type: ignore[attr-defined]

        log_container = tk.Frame(log_inner, bg=THEME["log_bg"])
        log_container.pack(fill="both", expand=True)

        self.logbox = tk.Text(
            log_container,
            wrap="word",
            font=(MONO_FONT, 9),
            bg=THEME["log_bg"],
            fg=THEME["fg"],
            insertbackground=THEME["cyan"],
            selectbackground=THEME["accent"],
            selectforeground="#ffffff",
            relief="flat",
            bd=0,
            padx=10,
            pady=8,
            highlightthickness=0,
        )
        scroll = ttk.Scrollbar(log_container, command=self.logbox.yview, style="Vertical.TScrollbar")
        self.logbox.configure(yscrollcommand=scroll.set)

        self.logbox.tag_configure("ok", foreground=THEME["emerald"])
        self.logbox.tag_configure("err", foreground=THEME["rose"])
        self.logbox.tag_configure("warn", foreground=THEME["amber"])
        self.logbox.tag_configure("stage", foreground=THEME["cyan"], font=(MONO_FONT, 9, "bold"))
        self.logbox.tag_configure("dim", foreground=THEME["muted"])

        self.logbox.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

    # ---------------- ANIMATIONS ----------------

    def _animate_badge(self) -> None:
        self._badge_phase = (self._badge_phase + 0.12) % 6.28318
        if not self._busy:
            pulse_val = int((1.0 + math.sin(self._badge_phase)) * 0.5 * 100)
            fg = THEME["emerald"] if pulse_val >= 35 else THEME["muted"]
            self._live_pill.configure(text="ONLINE", fg=fg, bg=THEME["surface_alt"])
        else:
            dots = "." * ((int(self._badge_phase * 2) % 3) + 1)
            self._live_pill.configure(text=f"WORKING{dots:<3}", fg=THEME["cyan"], bg=THEME["accent_soft"])
        self._badge_job = self.after(90, self._animate_badge)

    def _draw_dropzone(self, _event: tk.Event | None) -> None:
        width = max(self.dropzone.winfo_width(), 1)
        height = max(self.dropzone.winfo_height(), 1)
        center_x = width // 2
        center_y = max(20, height // 2 - 12)
        self.dropzone.delete("drop-icon")
        self._dropzone_icon = [
            self.dropzone.create_line(
                center_x, center_y + 5, center_x, center_y - 8,
                fill=THEME["fg"], width=1.8, arrow=tk.LAST, tags="drop-icon",
            ),
            self.dropzone.create_line(
                center_x - 4, center_y - 4, center_x, center_y - 8, center_x + 4, center_y - 4,
                fill=THEME["fg"], width=1.8, tags="drop-icon",
            ),
            self.dropzone.create_line(
                center_x - 10, center_y + 5, center_x - 10, center_y + 10,
                center_x + 10, center_y + 10, center_x + 10, center_y + 5,
                fill=THEME["fg"], width=1.8, tags="drop-icon",
            ),
        ]
        self.dropzone.coords(self._dropzone_label, center_x, center_y + 28)

    def _drop_enter(self, _event: tk.Event) -> None:
        self.dropzone.configure(
            bg=THEME["accent_soft"],
            highlightbackground=THEME["cyan"],
        )
        self.dropzone.itemconfigure(self._dropzone_label, fill=THEME["fg"])
        for item in self._dropzone_icon:
            self.dropzone.itemconfigure(item, fill=THEME["fg"])

    def _drop_leave(self, _event: tk.Event) -> None:
        self.dropzone.configure(
            bg=THEME["log_bg"],
            highlightbackground=THEME["border"],
        )
        self.dropzone.itemconfigure(self._dropzone_label, fill=THEME["fg"])
        for item in self._dropzone_icon:
            self.dropzone.itemconfigure(item, fill=THEME["fg"])

    def _set_controls_busy(self, busy: bool) -> None:
        for btn in self._buttons:
            btn.set_disabled(busy)
        self._stop_btn.set_disabled(not busy)
        if busy:
            self._pulse.start(THEME["cyan"])
        else:
            self._pulse.reset_idle()

    # ---------------- LOG & UI STATE ----------------

    def _classify_line(self, text: str) -> str | None:
        low = text.lower()
        if (
            "===" in text
            or text.startswith("[1/5]")
            or text.startswith("[2/5]")
            or text.startswith("[3/5]")
            or text.startswith("[4/5]")
            or text.startswith("[5/5]")
        ):
            return "stage"
        if "error" in low or "failed" in low or "not found" in low:
            return "err"
        if "warning" in low or "warn" in low or "missing" in low:
            return "warn"
        if "success" in low or "completed" in low or "complete!" in low or "finished" in low or "extracted" in low:
            return "ok"
        return None

    def write(self, msg: str) -> None:
        line = str(msg)
        tag = self._classify_line(line)
        if tag:
            self.logbox.insert("end", line + "\n", tag)
        else:
            self.logbox.insert("end", line + "\n")
        self.logbox.see("end")

    def emit(self, msg: str) -> None:
        self.after(0, self.write, msg)

    def set_status(self, status_text: str, step_text: str = "") -> None:
        def apply() -> None:
            self.status_var.set(status_text.upper())
            if step_text:
                self.step_var.set(f"[{step_text}]")
            elif not self._busy:
                self.step_var.set("[IDLE]")

        self.after(0, apply)

    def clear_log(self) -> None:
        self.logbox.delete("1.0", "end")

    # ---------------- PATH HELPERS ----------------

    def browse_repo(self) -> None:
        chosen = filedialog.askdirectory(title="Choose Equicord or Vencord source folder")
        if chosen:
            self.repo_var.set(chosen)

    def browse_discord(self) -> None:
        chosen = filedialog.askdirectory(title="Choose Discord installation folder")
        if chosen:
            self.discord_var.set(chosen)

    def repo(self) -> Path | None:
        raw = self.repo_var.get().strip()
        return Path(raw) if raw else None

    def valid_repo(self) -> Path | None:
        p = self.repo()
        if not p or not p.is_dir():
            messagebox.showerror("Repository path", "Choose an existing Equicord or Vencord source folder first.")
            return None
        return p

    def open_repo(self) -> None:
        p = self.repo()
        if not p or not p.exists():
            messagebox.showwarning("Open folder", "Repository folder does not exist yet. Run Auto Setup first.")
            return
        try:
            if WINDOWS:
                os.startfile(str(p))  # type: ignore[attr-defined]
            else:
                subprocess.Popen(["xdg-open", str(p)])
        except Exception as exc:
            messagebox.showerror("Open folder", str(exc))

    # ---------------- DISCORD DETECTION ----------------

    def detect_discord(self, silent: bool = False) -> None:
        roots: list[Path] = []
        for env_var in ("LOCALAPPDATA", "APPDATA"):
            val = os.environ.get(env_var)
            if val:
                base = Path(val)
                roots.extend([
                    base / "Discord",
                    base / "DiscordCanary",
                    base / "DiscordPTB",
                ])

        found = next((p for p in roots if p.exists()), None)
        if found:
            self.discord_var.set(str(found))
            if not silent:
                self.emit(f"Discord detected: {found}")
        elif not silent:
            messagebox.showinfo("Detection", "Discord not found automatically. Browse to its folder.")

    # ---------------- THREADING & CANCELLATION ----------------

    def cancel_task(self) -> None:
        if self._busy:
            self._cancel_event.set()
            self.emit("Cancellation requested. Stopping current step...")

    def start_worker(self, fn, status_label: str, step_label: str = "RUNNING") -> None:
        with self._lock:
            if self._busy:
                messagebox.showinfo("Busy", "Another operation is already running.")
                return
            self._busy = True
            self._cancel_event.clear()

        self._set_controls_busy(True)
        self.set_status(status_label, step_label)

        def wrapped() -> None:
            try:
                fn()
            except Exception as exc:
                self.emit(f"Unexpected error: {exc}")
            finally:
                with self._lock:
                    self._busy = False
                self.after(0, self._set_controls_busy, False)
                self.set_status("System Ready", "IDLE")

        threading.Thread(target=wrapped, daemon=True).start()

    # ---------------- TOOL PROVISIONING ----------------

    def _winget_install(self, pkg_id: str, display_name: str) -> bool:
        winget = resolve_cmd("winget")
        if not winget:
            self.emit(f"winget not found. Install {display_name} manually.")
            return False

        self.emit(f"Installing {display_name} via winget...")
        code = run_stream(
            [
                winget,
                "install",
                "--id",
                pkg_id,
                "-e",
                "--silent",
                "--accept-source-agreements",
                "--accept-package-agreements",
            ],
            Path.cwd(),
            self.emit,
            self._cancel_event,
        )
        refresh_windows_path()
        return code == 0

    def ensure_git(self) -> str | None:
        git = resolve_cmd("git")
        if git:
            return git

        if WINDOWS and self._winget_install("Git.Git", "Git for Windows"):
            git = resolve_cmd("git")
            if git:
                return git

        self.emit("ERROR: Git not available. Install Git for Windows and retry.")
        return None

    def ensure_node(self) -> str | None:
        node = resolve_cmd("node")
        npm = resolve_cmd("npm")
        if node and npm:
            return npm

        if WINDOWS and self._winget_install("OpenJS.NodeJS.LTS", "Node.js LTS"):
            npm = resolve_cmd("npm")
            if npm:
                return npm

        self.emit("ERROR: Node.js/npm not available. Install Node.js LTS and retry.")
        return None

    def ensure_pnpm(self) -> str | None:
        existing = resolve_cmd("pnpm")
        if existing:
            return existing

        npm = self.ensure_node()
        if not npm:
            return None

        self.emit("Installing pnpm globally via npm...")
        code = run_stream([npm, "install", "-g", "pnpm"], Path.cwd(), self.emit, self._cancel_event)
        if code != 0:
            self.emit(f"pnpm install failed (exit code {code}).")
            return None

        refresh_windows_path()
        installed = resolve_cmd("pnpm")
        if not installed:
            self.emit("pnpm installed, but PATH needs a restart if not detected.")
            return None

        return installed

    def ensure_all_tools(self) -> tuple[str | None, str | None]:
        git = self.ensure_git()
        if not git or self._cancel_event.is_set():
            return None, None
        pnpm = self.ensure_pnpm()
        if not pnpm or self._cancel_event.is_set():
            return None, None
        return git, pnpm

    # ---------------- CORE WORKFLOWS ----------------

    def _prepare_repo(self, target_dir: Path, git_cmd: str) -> bool:
        if not (target_dir / "package.json").exists():
            if target_dir.exists() and any(target_dir.iterdir()):
                self.emit(f"ERROR: '{target_dir}' is not empty and is not an Equicord repository.")
                self.emit("Choose an empty folder or remove conflicting files.")
                return False

            target_dir.parent.mkdir(parents=True, exist_ok=True)
            self.emit(f"Cloning official Equicord repository into {target_dir}...")
            code = run_stream(
                [git_cmd, "clone", ROOT_REPO, str(target_dir)],
                target_dir.parent,
                self.emit,
                self._cancel_event,
            )
            if code != 0:
                self.emit(f"Repository clone failed (exit code {code}).")
                return False
        else:
            self.emit("Existing Equicord repository found. Fetching latest updates...")
            run_stream([git_cmd, "pull", "--ff-only"], target_dir, self.emit, self._cancel_event)

        (target_dir / "src" / "userplugins").mkdir(parents=True, exist_ok=True)
        return True

    def _install_dependencies(self, repo_dir: Path, pnpm_cmd: str) -> bool:
        code = run_stream(
            [pnpm_cmd, "install", "--frozen-lockfile"],
            repo_dir,
            self.emit,
            self._cancel_event,
        )
        if code == 0:
            return True
        if self._cancel_event.is_set():
            return False

        self.emit("Frozen lockfile install failed; retrying standard pnpm install...")
        retry_code = run_stream([pnpm_cmd, "install"], repo_dir, self.emit, self._cancel_event)
        return retry_code == 0

    def one_click_auto_setup(self) -> None:
        p = self.repo()
        if not p:
            p = Path.home() / "Equicord"
            self.repo_var.set(str(p))

        def task() -> None:
            self.emit("=== [1/5] Checking & Provisioning Tools ===")
            self.set_status("Provisioning Tools", "1/5")
            git, pnpm = self.ensure_all_tools()
            if not git or not pnpm:
                return

            self.emit("=== [2/5] Preparing Equicord Source ===")
            self.set_status("Syncing Repository", "2/5")
            if not self._prepare_repo(p, git):
                return

            self.emit("=== [3/5] Installing Dependencies ===")
            self.set_status("Installing Dependencies", "3/5")
            if not self._install_dependencies(p, pnpm):
                self.emit("Dependency installation failed.")
                return

            self.emit("=== [4/5] Building Equicord ===")
            self.set_status("Building Equicord", "4/5")
            code = run_stream([pnpm, "build"], p, self.emit, self._cancel_event)
            if code != 0:
                self.emit(f"Build failed (exit code {code}).")
                return

            self.emit("=== [5/5] Launching Interactive Installer ===")
            self.set_status("Launching Installer", "5/5")
            self.installer_command(p, pnpm)
            self.emit("Auto Setup complete! Use arrow keys and Enter in the installer terminal.")

        self.start_worker(task, "1-Click Auto Setup", "1/5")

    def check_tools(self) -> None:
        def task() -> None:
            self.ensure_all_tools()
            for tool in ("git", "node", "npm", "pnpm"):
                found = resolve_cmd(tool)
                if not found:
                    self.emit(f"{tool}: NOT FOUND")
                    continue
                try:
                    cmd = normalize_cmd_args([found, "--version"])
                    res = subprocess.run(
                        cmd,
                        capture_output=True,
                        text=True,
                        timeout=20,
                        creationflags=subprocess.CREATE_NO_WINDOW if WINDOWS else 0,
                    )
                    ver = (res.stdout or res.stderr).strip() or f"exit {res.returncode}"
                    self.emit(f"{tool}: {ver} ({found})")
                except Exception as exc:
                    self.emit(f"{tool}: check error: {exc}")

            p = self.repo()
            if p:
                pkg = (p / "package.json").exists()
                self.emit(f"Repo: {p} | package.json: {'found' if pkg else 'missing'}")

        self.start_worker(task, "Checking Tools", "TOOLS")

    def setup_repo(self) -> None:
        p = self.repo()
        if not p:
            p = Path.home() / "Equicord"
            self.repo_var.set(str(p))

        def task() -> None:
            git, pnpm = self.ensure_all_tools()
            if not git or not pnpm:
                return
            if not self._prepare_repo(p, git):
                return
            self.emit("Installing dependencies...")
            ok = self._install_dependencies(p, pnpm)
            self.emit("Repository setup finished." if ok else "Repository setup failed.")

        self.start_worker(task, "Setting Up Repository", "SETUP")

    def install_deps(self) -> None:
        p = self.valid_repo()
        if not p:
            return

        def task() -> None:
            pnpm = self.ensure_pnpm()
            if not pnpm:
                return
            ok = self._install_dependencies(p, pnpm)
            self.emit("Dependencies installed." if ok else "Dependency installation failed.")

        self.start_worker(task, "Installing Dependencies", "DEPS")

    def build(self) -> None:
        p = self.valid_repo()
        if not p:
            return

        def task() -> None:
            pnpm = self.ensure_pnpm()
            if not pnpm:
                return
            self.emit("Building Equicord...")
            code = run_stream([pnpm, "build"], p, self.emit, self._cancel_event)
            self.emit("Build successful." if code == 0 else f"Build failed (exit code {code}).")

        self.start_worker(task, "Building Equicord", "BUILD")

    def uninstall_client_mod(self) -> None:
        repo_path = self.valid_repo()
        if not repo_path:
            return

        package_file = repo_path / "package.json"
        try:
            manifest = json.loads(package_file.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            messagebox.showerror("Uninstall", f"Could not read the selected source package.json:\n{exc}")
            return

        scripts = manifest.get("scripts") if isinstance(manifest, dict) else None
        package_name = manifest.get("name") if isinstance(manifest, dict) else None
        if (
            package_name not in ("equicord", "vencord")
            or not isinstance(scripts, dict)
            or not isinstance(scripts.get("uninject"), str)
        ):
            messagebox.showerror(
                "Uninstall",
                "The selected folder is not a supported Equicord or Vencord source folder "
                "with an uninstaller script.",
            )
            return

        display_name = "EquiCord" if package_name == "equicord" else "Vencord"
        if not messagebox.askyesno(
            "Confirm uninstall",
            f"Run {display_name}'s official `pnpm uninject` command?\n\n"
            "This removes the client mod from Discord but keeps the source folder and plugins.",
        ):
            return

        def task() -> None:
            pnpm = self.ensure_pnpm()
            if not pnpm:
                return
            self.installer_command(repo_path, pnpm, command="uninject")

        self.start_worker(task, "Opening Uninstaller", "UNINSTALL")

    # ---------------- INSTALLER LAUNCHER ----------------

    def installer_command(self, repo_path: Path, pnpm_path: str, command: str = "inject") -> None:
        if command not in ("inject", "uninject"):
            raise ValueError(f"Unsupported repository command: {command}")

        if WINDOWS:
            launcher = Path(tempfile.gettempdir()) / f"rogueinjector_{command}_launch.cmd"
            script_lines = [
                "@echo off",
                f'cd /d "{repo_path}"',
                "if errorlevel 1 (",
                "    echo Failed to change directory to source folder.",
                "    pause",
                "    exit /b 1",
                ")",
                f'"{pnpm_path}" {command}',
                "echo.",
                f"echo {command.title()} command exited. Review the output above.",
                "cmd /k",
            ]
            launcher.write_text("\r\n".join(script_lines) + "\r\n", encoding="utf-8")
            self.emit(f"Launching pnpm {command} via script: {launcher}")
            subprocess.Popen(
                ["cmd.exe", "/c", str(launcher)],
                cwd=str(repo_path),
                creationflags=subprocess.CREATE_NEW_CONSOLE,
            )
            return

        for terminal in ("x-terminal-emulator", "gnome-terminal", "konsole", "xterm"):
            term_path = shutil.which(terminal)
            if term_path:
                shell_cmd = f"cd {str(repo_path)!r} && {str(pnpm_path)!r} {command}"
                if terminal == "gnome-terminal":
                    subprocess.Popen([term_path, "--", "bash", "-lc", shell_cmd], cwd=str(repo_path))
                else:
                    subprocess.Popen([term_path, "-e", "bash", "-lc", shell_cmd], cwd=str(repo_path))
                return

        self.emit(f"No terminal emulator detected; run 'pnpm {command}' manually.")

    def open_installer(self) -> None:
        p = self.valid_repo()
        if not p:
            return

        def task() -> None:
            pnpm = self.ensure_pnpm()
            if not pnpm:
                return
            try:
                self.installer_command(p, pnpm)
            except Exception as exc:
                self.emit(f"Installer launch failed: {exc}")

        self.start_worker(task, "Opening Installer", "INJECT")

    def build_then_installer(self) -> None:
        p = self.valid_repo()
        if not p:
            return

        def task() -> None:
            pnpm = self.ensure_pnpm()
            if not pnpm:
                return

            self.emit("Running build before installer...")
            code = run_stream([pnpm, "build"], p, self.emit, self._cancel_event)
            if code != 0:
                self.emit("Build failed; installer skipped.")
                return

            self.emit("Build succeeded. Opening installer...")
            try:
                self.installer_command(p, pnpm)
            except Exception as exc:
                self.emit(f"Installer launch error: {exc}")

        self.start_worker(task, "Build + Installer", "BUILD+INJECT")

    def build_web(self) -> None:
        p = self.valid_repo()
        if not p:
            return

        def task() -> None:
            pnpm = self.ensure_pnpm()
            if not pnpm:
                return
            self.emit("Building Equicord Web...")
            code = run_stream([pnpm, "buildWeb"], p, self.emit, self._cancel_event)
            self.emit("Web build successful." if code == 0 else f"Web build failed (exit code {code}).")

        self.start_worker(task, "Building Web", "WEB")

    # ---------------- PLUGIN IMPORT ----------------

    def plugin_dir(self) -> Path | None:
        p = self.valid_repo()
        if not p:
            return None
        dest = p / "src" / "userplugins"
        dest.mkdir(parents=True, exist_ok=True)
        return dest

    def import_zip(self, file_path: str | Path) -> None:
        zip_path = Path(file_path)
        if zip_path.suffix.lower() != ".zip" or not zip_path.is_file():
            messagebox.showerror("ZIP import", "Choose a valid .zip plugin archive.")
            return

        dest = self.plugin_dir()
        if not dest:
            return

        def task() -> None:
            staging = Path(tempfile.mkdtemp(prefix="equicord-plugin-stage-"))
            try:
                with zipfile.ZipFile(zip_path, "r") as zf:
                    for member in zf.infolist():
                        rel = Path(member.filename)
                        if rel.is_absolute() or ".." in rel.parts:
                            raise ValueError(f"Unsafe path in archive: {member.filename}")
                        out = staging / rel
                        if not is_within_directory(staging, out):
                            raise ValueError(f"Path traversal blocked: {member.filename}")
                    zf.extractall(staging)

                entries = [e for e in staging.iterdir() if e.name != "__MACOSX"]
                if not entries:
                    raise ValueError("ZIP archive is empty.")

                source = entries[0] if len(entries) == 1 and entries[0].is_dir() else staging
                folder_name = zip_path.stem.strip() or "imported-plugin"
                target = dest / folder_name

                if target.exists():
                    target = dest / f"{folder_name}_import"
                    if target.exists():
                        raise FileExistsError(f"Plugin target already exists: {target}")

                if source == staging:
                    target.mkdir(parents=True, exist_ok=False)
                    for child in list(entries):
                        shutil.move(str(child), str(target / child.name))
                else:
                    shutil.move(str(source), str(target))

                self.emit(f"Plugin extracted to: {target}")
                self.emit("Run 'Build + Installer' to compile and apply your plugin.")
            except Exception as exc:
                self.emit(f"ZIP import error: {exc}")
            finally:
                shutil.rmtree(staging, ignore_errors=True)

        self.start_worker(task, "Importing ZIP Plugin", "ZIP")

    def pick_zip(self) -> None:
        chosen = filedialog.askopenfilename(
            title="Select plugin ZIP archive",
            filetypes=[("ZIP archives", "*.zip")],
        )
        if chosen:
            self.import_zip(chosen)

    def drop_event(self, event) -> None:
        self._drop_leave(event)
        try:
            paths = self.tk.splitlist(event.data)
            if paths:
                self.import_zip(paths[0])
        except Exception as exc:
            messagebox.showerror("Drop error", str(exc))

    def clone_plugin(self) -> None:
        url = format_repo_url(self.plugin_url.get())
        parsed = urllib.parse.urlparse(url)

        if (
            parsed.scheme != "https"
            or parsed.netloc.lower() not in ("github.com", "www.github.com")
            or not GITHUB_REPO_RE.match(parsed.path)
        ):
            messagebox.showerror(
                "Invalid URL",
                "Enter a valid HTTPS GitHub repository URL (e.g., https://github.com/owner/repo).",
            )
            return

        dest = self.plugin_dir()
        if not dest:
            return

        repo_name = Path(parsed.path).name
        if repo_name.endswith(".git"):
            repo_name = repo_name[:-4]

        target = dest / repo_name
        if target.exists():
            messagebox.showerror("Already Exists", f"{target} already exists in userplugins.")
            return

        def task() -> None:
            git = self.ensure_git()
            if not git:
                return
            code = run_stream(
                [git, "clone", "--depth", "1", url, str(target)],
                dest,
                self.emit,
                self._cancel_event,
            )
            self.emit(
                f"Cloned plugin to {target}. Run 'Build + Installer' to apply."
                if code == 0
                else f"Plugin clone failed (exit code {code})."
            )

        self.start_worker(task, "Cloning GitHub Plugin", "CLONE")


if __name__ == "__main__":
    app = Manager()
    app.mainloop()