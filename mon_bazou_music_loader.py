"""
Mon Bazou Music Loader
Import audio files -> converts them to .ogg -> drops them in the game's CDPlayer folder.

Setup:
    pip install customtkinter imageio-ffmpeg
Run:
    python mon_bazou_music_loader.py
"""

import os
import shutil
import subprocess
import tempfile
import threading
from pathlib import Path
from tkinter import filedialog

import customtkinter as ctk
from PIL import Image, ImageDraw

try:
    import imageio_ffmpeg
    BUNDLED_FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
except Exception:
    BUNDLED_FFMPEG = None

FFMPEG = shutil.which("ffmpeg") or BUNDLED_FFMPEG
DEFAULT_FOLDER = Path(os.path.expanduser("~")) / "AppData" / "LocalLow" / "Santa Goat" / "Mon Bazou" / "CDPlayer"
CONFIG = Path.home() / ".mon_bazou_loader"
AUDIO_TYPES = [("Audio files", "*.mp3 *.wav *.flac *.m4a *.aac *.ogg *.wma"), ("All files", "*.*")]

# Colors
BG = "#000000"
CARD = "#0f0f0f"
BORDER = "#2a2a2a"
FIELD = "#1a1a1a"
BTN_DARK = "#1c1c1c"
BLUE = "#1e3fae"
BLUE_HOVER = "#2a4fd0"
MUTED = "#6b6b6b"
FONT = "Segoe UI"

ctk.set_appearance_mode("dark")
ctk.set_widget_scaling(1.25)   # bigger, sharper UI
ctk.set_window_scaling(1.25)


def _font(px):
    from PIL import ImageFont
    for name in ("segoeuib.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf"):
        try:
            return ImageFont.truetype(name, px)
        except Exception:
            continue
    return ImageFont.load_default()


def make_logo(size=512):
    """Big M, 'CD' under it, and a little disc under that. Drawn at 4x then downsized so it's crisp."""
    k = 4
    S = size * k
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, S - 1, S - 1], radius=int(S * 0.24), fill="#3b82f6")

    def centered(text, font, cy, fill):
        box = d.textbbox((0, 0), text, font=font)
        w, h = box[2] - box[0], box[3] - box[1]
        d.text(((S - w) / 2 - box[0], cy - h / 2 - box[1]), text, font=font, fill=fill)

    centered("M", _font(int(S * 0.52)), S * 0.36, "white")
    centered("CD", _font(int(S * 0.20)), S * 0.66, "#dbeafe")

    # little CD disc
    cx, cy, r = S / 2, S * 0.84, S * 0.075
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill="#e5e7eb", outline="white", width=int(S * 0.006))
    d.ellipse([cx - r * 0.62, cy - r * 0.62, cx + r * 0.62, cy + r * 0.62], outline="#9ca3af", width=int(S * 0.005))
    h = r * 0.24
    d.ellipse([cx - h, cy - h, cx + h, cy + h], fill="#3b82f6")
    return img.resize((size, size), Image.LANCZOS)


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Mon Bazou Music Loader - Simple and Easy")
        self.geometry("920x720")
        self.minsize(820, 660)
        self.configure(fg_color=BG)
        self._set_window_icon()

        self.files: list[Path] = []
        self.dest = self._load_dest()

        # ---- header
        self.logo = ctk.CTkImage(light_image=make_logo(), dark_image=make_logo(), size=(96, 96))
        ctk.CTkLabel(self, image=self.logo, text="").pack(pady=(30, 12))

        ctk.CTkLabel(self, text="Mon Bazou Music Loader", font=(FONT, 30, "bold"), text_color="white").pack()
        ctk.CTkLabel(self, text="Put your own songs on the in-game CD player!",
                     font=(FONT, 15), text_color="#cfcfcf").pack(pady=(2, 20))

        # ---- cards
        cards = ctk.CTkFrame(self, fg_color="transparent")
        cards.pack(fill="both", expand=True, padx=28)
        cards.grid_columnconfigure((0, 1), weight=1, uniform="c")
        cards.grid_rowconfigure(0, weight=1)

        self._build_left(cards)
        self._build_right(cards)

        # ---- footer
        foot = ctk.CTkFrame(self, fg_color=CARD, corner_radius=14, border_width=1, border_color=BORDER)
        foot.pack(pady=18)
        ctk.CTkLabel(foot, text="\U0001F4C1  CD folder:", font=(FONT, 13), text_color="#bdbdbd").pack(padx=60, pady=(10, 0))
        self.dest_label = ctk.CTkLabel(foot, text=str(self.dest), font=(FONT, 13, "bold"), text_color="white")
        self.dest_label.pack(padx=30, pady=(0, 10))

        if not FFMPEG:
            self.status.configure(text="ffmpeg not found: pip install imageio-ffmpeg", text_color="orange")

    def _set_window_icon(self):
        """Title bar + taskbar icon = the logo (customtkinter resets its own icon, so set it after a delay)."""
        try:
            ico = Path(tempfile.gettempdir()) / "mon_bazou_loader_logo.ico"
            make_logo(256).save(ico, format="ICO", sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
            self.after(300, lambda: self.iconbitmap(str(ico)))
        except Exception:
            pass

    # ------------------------------------------------------------ UI builders
    def _card(self, parent, col, padx):
        c = ctk.CTkFrame(parent, fg_color=CARD, corner_radius=22, border_width=1, border_color=BORDER)
        c.grid(row=0, column=col, sticky="nsew", padx=padx)
        return c

    def _small_btn(self, parent, text, cmd):
        return ctk.CTkButton(parent, text=text, command=cmd, height=40, corner_radius=12,
                             fg_color=BTN_DARK, hover_color="#2a2a2a", border_width=1, border_color=BORDER,
                             font=(FONT, 14, "bold"), text_color="white")

    def _build_left(self, parent):
        card = self._card(parent, 0, (0, 10))
        ctk.CTkLabel(card, text="Import Section", font=(FONT, 22, "bold"), text_color="white").pack(pady=(26, 8))
        ctk.CTkLabel(card, text="Add your songs here", font=(FONT, 17, "bold"), text_color="white").pack(pady=(4, 10))

        self.add_box = ctk.CTkButton(
            card, text="Click to add songs\n(mp3, wav, flac, m4a, ogg...)", height=72, corner_radius=14,
            fg_color=FIELD, hover_color="#242424", border_width=1, border_color=BORDER,
            font=(FONT, 13), text_color=MUTED, command=self.add_files)
        self.add_box.pack(fill="x", padx=26)

        self.go = ctk.CTkButton(card, text="\u266B  Load Into Game", height=52, corner_radius=16,
                                fg_color=BLUE, hover_color=BLUE_HOVER, font=(FONT, 17, "bold"),
                                command=self.start)
        self.go.pack(fill="x", padx=26, pady=(18, 12))

        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack()
        b1 = self._small_btn(row, "Clear", self.clear)
        b1.configure(width=80)
        b1.pack(side="left", padx=5)
        b2 = self._small_btn(row, "\U0001F4C1  Open CD Folder", self.open_folder)
        b2.configure(width=170)
        b2.pack(side="left", padx=5)

        b3 = self._small_btn(card, "\u2699  Settings", self.open_settings)
        b3.configure(width=130)
        b3.pack(pady=(10, 0))

        self.progress = ctk.CTkProgressBar(card, height=6, progress_color="#3b82f6", fg_color=FIELD)
        self.progress.set(0)
        self.progress.pack(fill="x", padx=26, pady=(20, 6))
        self.status = ctk.CTkLabel(card, text="Add some songs to start", font=(FONT, 12),
                                   text_color=MUTED, wraplength=320)
        self.status.pack(pady=(0, 14))

    def _build_right(self, parent):
        card = self._card(parent, 1, (10, 0))
        ctk.CTkLabel(card, text="Song Queue", font=(FONT, 22, "bold"), text_color="white").pack(pady=(26, 10))

        self.queue = ctk.CTkScrollableFrame(card, fg_color="transparent", height=10)
        self.empty = ctk.CTkFrame(card, fg_color="transparent")

        tile = ctk.CTkFrame(self.empty, width=96, height=96, corner_radius=20, fg_color="#1a1a1a")
        tile.pack(pady=(26, 14))
        tile.pack_propagate(False)
        ctk.CTkLabel(tile, text="\u266B", font=(FONT, 40, "bold"), text_color="#5a2a3a").pack(expand=True)
        ctk.CTkLabel(self.empty, text="No songs loaded", font=(FONT, 18, "bold"), text_color="#8a8a8a").pack()
        ctk.CTkLabel(self.empty, text="Add songs and click Load Into Game\nto see them here",
                     font=(FONT, 12), text_color="#555555").pack(pady=6)
        self._refresh_queue()

    # ------------------------------------------------------------ queue view
    def _refresh_queue(self):
        for w in self.queue.winfo_children():
            w.destroy()
        if not self.files:
            self.queue.pack_forget()
            self.empty.pack(fill="both", expand=True)
            return
        self.empty.pack_forget()
        self.queue.pack(fill="both", expand=True, padx=14, pady=(0, 14))
        for f in list(self.files):
            row = ctk.CTkFrame(self.queue, fg_color=FIELD, corner_radius=10)
            row.pack(fill="x", pady=3)
            ctk.CTkLabel(row, text="\u266B", text_color="#3b82f6", font=(FONT, 14, "bold")).pack(side="left", padx=(10, 6))
            name = f.name if len(f.name) < 34 else f.name[:31] + "..."
            ctk.CTkLabel(row, text=name, anchor="w", font=(FONT, 12), text_color="white").pack(side="left", fill="x", expand=True, pady=8)
            ctk.CTkButton(row, text="\u2715", width=28, height=24, fg_color="transparent",
                          hover_color="#3a1a1a", text_color="#999999",
                          command=lambda p=f: self.remove(p)).pack(side="right", padx=6)

    # ------------------------------------------------------------ config
    def _load_dest(self) -> Path:
        try:
            p = Path(CONFIG.read_text().strip())
            if str(p):
                return p
        except Exception:
            pass
        return DEFAULT_FOLDER

    def _set_dest(self, d):
        self.dest = Path(d)
        try:
            CONFIG.write_text(str(self.dest))
        except Exception:
            pass
        self.dest_label.configure(text=str(self.dest))

    def open_settings(self):
        win = ctk.CTkToplevel(self)
        win.title("Settings")
        win.geometry("520x220")
        win.configure(fg_color=BG)
        win.transient(self)
        win.after(100, win.grab_set)

        ctk.CTkLabel(win, text="Settings", font=(FONT, 20, "bold"), text_color="white").pack(pady=(20, 10))
        ctk.CTkLabel(win, text="Mon Bazou CDPlayer folder", font=(FONT, 12), text_color=MUTED).pack()
        entry = ctk.CTkEntry(win, width=440, fg_color=FIELD, border_color=BORDER)
        entry.insert(0, str(self.dest))
        entry.configure(state="readonly")
        entry.pack(pady=8)

        def change():
            d = filedialog.askdirectory(parent=win, title="Pick your Mon Bazou CDPlayer folder",
                                        initialdir=str(self.dest if self.dest.exists() else Path.home()))
            if d:
                self._set_dest(d)
                entry.configure(state="normal")
                entry.delete(0, "end")
                entry.insert(0, str(self.dest))
                entry.configure(state="readonly")

        ctk.CTkButton(win, text="Change folder", command=change, fg_color=BLUE, hover_color=BLUE_HOVER,
                      font=(FONT, 14, "bold"), height=38).pack(pady=8)

    def open_folder(self):
        self.dest.mkdir(parents=True, exist_ok=True)
        try:
            if os.name == "nt":
                os.startfile(self.dest)
            else:
                subprocess.Popen(["xdg-open", str(self.dest)])
        except Exception:
            pass

    # ------------------------------------------------------------ list handling
    def add_files(self):
        for f in filedialog.askopenfilenames(title="Pick songs", filetypes=AUDIO_TYPES):
            p = Path(f)
            if p not in self.files:
                self.files.append(p)
        self._refresh_queue()
        self.progress.set(0)
        self.status.configure(text=f"{len(self.files)} song(s) ready", text_color=MUTED)

    def remove(self, p):
        if p in self.files:
            self.files.remove(p)
        self._refresh_queue()

    def clear(self):
        self.files.clear()
        self.progress.set(0)
        self._refresh_queue()
        self.status.configure(text="Add some songs to start", text_color=MUTED)

    # ------------------------------------------------------------ conversion
    def start(self):
        if not self.files:
            self.status.configure(text="Add some songs first", text_color="orange")
            return
        if not FFMPEG:
            return
        self.go.configure(state="disabled")
        threading.Thread(target=self.work, daemon=True).start()

    def work(self):
        self.dest.mkdir(parents=True, exist_ok=True)
        files = list(self.files)
        total, ok, failed = len(files), 0, []
        for n, src in enumerate(files, 1):
            self.after(0, lambda s=src, n=n: self.status.configure(
                text=f"Converting {n}/{total}: {s.name}", text_color=MUTED))
            out = self.dest / (src.stem + ".ogg")
            try:
                if src.suffix.lower() == ".ogg":
                    shutil.copy2(src, out)
                else:
                    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
                    r = subprocess.run(
                        [FFMPEG, "-y", "-i", str(src), "-vn", "-c:a", "libvorbis", "-q:a", "6", str(out)],
                        capture_output=True, creationflags=flags)
                    if r.returncode != 0:
                        raise RuntimeError(r.stderr.decode(errors="ignore")[-200:])
                ok += 1
            except Exception:
                failed.append(src.name)
            self.after(0, lambda v=n / total: self.progress.set(v))
        msg = f"Done: {ok}/{total} loaded. In game: Esc > CD Player > LOAD"
        if failed:
            msg += f" ({len(failed)} failed)"
        self.after(0, lambda: (self.status.configure(text=msg, text_color="#4ade80" if not failed else "orange"),
                               self.go.configure(state="normal")))


if __name__ == "__main__":
    App().mainloop()
