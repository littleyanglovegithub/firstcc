import tkinter as tk
import time
import threading
import platform
import subprocess

WORK_MIN = 25
SHORT_BREAK_MIN = 5
LONG_BREAK_MIN = 15
LONG_BREAK_INTERVAL = 4

MODE_DURATION_MIN = {"work": WORK_MIN, "short_break": SHORT_BREAK_MIN, "long_break": LONG_BREAK_MIN}
MODE_START_LABEL = {"work": "开始专注", "short_break": "开始休息", "long_break": "开始休息"}

COLORS = {
    "work": {
        "bg": "#D95525",
        "fg": "#FFFFFF",
        "tab_active_bg": "#FFFFFF",   "tab_active_fg": "#D95525",
        "tab_inactive_bg": "#B5451E", "tab_inactive_fg": "#F5D5C8",
        "btn_bg": "#FFFFFF",          "btn_fg": "#D95525",
        "btn_reset_bg": "#B5451E",    "btn_reset_fg": "#F5D5C8",
        "progress_bg": "#B5451E",     "progress_fg": "#FFFFFF",
    },
    "short_break": {
        "bg": "#4C9C6E",
        "fg": "#FFFFFF",
        "tab_active_bg": "#FFFFFF",   "tab_active_fg": "#4C9C6E",
        "tab_inactive_bg": "#3A7B55", "tab_inactive_fg": "#C8E8D5",
        "btn_bg": "#FFFFFF",          "btn_fg": "#4C9C6E",
        "btn_reset_bg": "#3A7B55",    "btn_reset_fg": "#C8E8D5",
        "progress_bg": "#3A7B55",     "progress_fg": "#FFFFFF",
    },
    "long_break": {
        "bg": "#457CA3",
        "fg": "#FFFFFF",
        "tab_active_bg": "#FFFFFF",   "tab_active_fg": "#457CA3",
        "tab_inactive_bg": "#366182", "tab_inactive_fg": "#C8DDE8",
        "btn_bg": "#FFFFFF",          "btn_fg": "#457CA3",
        "btn_reset_bg": "#366182",    "btn_reset_fg": "#C8DDE8",
        "progress_bg": "#366182",     "progress_fg": "#FFFFFF",
    },
}


class FlatButton(tk.Frame):
    """用 Frame + Label 实现的自定义按钮，macOS 上颜色可靠生效。"""

    def __init__(self, parent, text="", font=("PingFang SC", 12),
                 bg="#FFFFFF", fg="#000000", command=None, **kw):
        super().__init__(parent, bg=bg, cursor="hand2", **kw)
        self._cmd = command
        self._label = tk.Label(
            self, text=text, font=font,
            bg=bg, fg=fg,
        )
        self._label.pack(padx=16, pady=8)
        for w in (self, self._label):
            w.bind("<Button-1>", self._on_click)
            w.bind("<Enter>", self._on_enter)
            w.bind("<Leave>", self._on_leave)

        self._bg = bg
        self._fg = fg

    def _on_click(self, _e):
        if self._cmd:
            self._cmd()

    def _on_enter(self, _e):
        self.configure(bg=self._fg)
        self._label.configure(bg=self._fg, fg=self._bg)

    def _on_leave(self, _e):
        self.configure(bg=self._bg)
        self._label.configure(bg=self._bg, fg=self._fg)

    def configure_colors(self, bg=None, fg=None):
        if bg:
            self._bg = bg
            self.configure(bg=bg)
            self._label.configure(bg=bg)
        if fg:
            self._fg = fg
            self._label.configure(fg=fg)

    def configure_text(self, text=None, font=None):
        if text is not None:
            self._label.configure(text=text)
        if font is not None:
            self._label.configure(font=font)


class PomodoroApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("番茄钟")
        self.root.geometry("380x520")
        self.root.resizable(False, False)
        self.mode = "work"
        self.rounds_completed = 0
        self.seconds_left = WORK_MIN * 60
        self.running = False

        self._build_ui()
        self._apply_theme()

    def _build_ui(self):
        tab_bar = tk.Frame(self.root)
        tab_bar.pack(fill="x", padx=16, pady=(18, 0))
        self._tab_bar = tab_bar

        tabs = [
            ("tab_work", "专 注", "work", (0, 5)),
            ("tab_short", "短休息", "short_break", 5),
            ("tab_long", "长休息", "long_break", (5, 0)),
        ]
        for attr, text, mode, padx in tabs:
            tab = FlatButton(
                tab_bar, text=text, font=("PingFang SC", 13),
                command=lambda m=mode: self._switch_mode(m),
            )
            tab.pack(side="left", padx=padx, expand=True, fill="x")
            setattr(self, attr, tab)

        self.lbl_time = tk.Label(
            self.root, text=self._fmt_time(self.seconds_left),
            font=("Menlo", 72, "bold"),
        )
        self.lbl_time.pack(pady=(40, 16))

        self.btn_start = FlatButton(
            self.root, text="开始专注", font=("PingFang SC", 18, "bold"),
            command=self._toggle,
        )
        self.btn_start.pack(pady=12, ipadx=30)

        self.btn_reset = FlatButton(
            self.root, text="重  置", font=("PingFang SC", 12),
            command=self._reset,
        )
        self.btn_reset.pack(pady=6)

        self.lbl_rounds = tk.Label(
            self.root, text=self._rounds_text(),
            font=("PingFang SC", 13),
        )
        self.lbl_rounds.pack(pady=(28, 4))

        self._progress_canvas = tk.Canvas(self.root, height=8, highlightthickness=0)
        self._progress_canvas.pack(fill="x", padx=40)

    def _apply_theme(self):
        c = COLORS[self.mode]
        self.root.configure(bg=c["bg"])
        self._tab_bar.configure(bg=c["bg"])

        for w in (self.lbl_time, self.lbl_rounds):
            w.configure(bg=c["bg"], fg=c["fg"])

        for tab, m in [
            (self.tab_work, "work"),
            (self.tab_short, "short_break"),
            (self.tab_long, "long_break"),
        ]:
            if m == self.mode:
                tab.configure_colors(bg=c["tab_active_bg"], fg=c["tab_active_fg"])
                tab.configure_text(font=("PingFang SC", 13, "bold"))
            else:
                tab.configure_colors(bg=c["tab_inactive_bg"], fg=c["tab_inactive_fg"])
                tab.configure_text(font=("PingFang SC", 13))

        self.btn_start.configure_colors(bg=c["btn_bg"], fg=c["btn_fg"])
        self.btn_reset.configure_colors(bg=c["btn_reset_bg"], fg=c["btn_reset_fg"])

        self._draw_progress()

    def _switch_mode(self, mode: str):
        self.mode = mode
        self.running = False
        self.seconds_left = MODE_DURATION_MIN[mode] * 60
        self._update_display()
        self.btn_start.configure_text(text=self._start_label())
        self._apply_theme()

    def _toggle(self):
        if self.running:
            self.running = False
            self.btn_start.configure_text(text=self._start_label())
        else:
            self.running = True
            self.btn_start.configure_text(text="暂  停")
            threading.Thread(target=self._countdown, daemon=True).start()

    def _countdown(self):
        while self.running and self.seconds_left > 0:
            time.sleep(1)
            if not self.running:
                return
            self.seconds_left -= 1
            self.root.after(0, self._update_display)

        if self.seconds_left == 0:
            self.root.after(0, self._on_round_end)

    def _on_round_end(self):
        self.running = False
        self._beep()
        if self.mode == "work":
            self.rounds_completed += 1
            next_mode = "long_break" if self.rounds_completed % LONG_BREAK_INTERVAL == 0 else "short_break"
        else:
            next_mode = "work"
        self._switch_mode(next_mode)

    def _reset(self):
        self.running = False
        self.seconds_left = MODE_DURATION_MIN[self.mode] * 60
        self._update_display()
        self.btn_start.configure_text(text=self._start_label())

    def _update_display(self):
        text = self._fmt_time(self.seconds_left)
        self.lbl_time.configure(text=text)
        self.root.title(f"{text} - 番茄钟")

    @staticmethod
    def _fmt_time(seconds: int) -> str:
        m, s = divmod(seconds, 60)
        return f"{m:02d}:{s:02d}"

    def _rounds_text(self) -> str:
        progress = self.rounds_completed % LONG_BREAK_INTERVAL
        return f"已完成 {self.rounds_completed} 轮  {progress}/{LONG_BREAK_INTERVAL}"

    def _draw_progress(self):
        canvas = self._progress_canvas
        canvas.delete("all")
        c = COLORS[self.mode]
        canvas.configure(bg=c["bg"])
        canvas.update_idletasks()
        w = canvas.winfo_width()
        if w < 2:
            return
        progress = self.rounds_completed % LONG_BREAK_INTERVAL
        fill_w = int(w * progress / LONG_BREAK_INTERVAL)
        canvas.create_rectangle(0, 0, w, 8, fill=c["progress_bg"], outline="")
        if fill_w > 0:
            canvas.create_rectangle(0, 0, fill_w, 8, fill=c["progress_fg"], outline="")

    def _start_label(self) -> str:
        return MODE_START_LABEL[self.mode]

    @staticmethod
    def _beep():
        sys = platform.system()
        try:
            if sys == "Darwin":
                subprocess.Popen(["afplay", "/System/Library/Sounds/Glass.aiff"])
            elif sys == "Windows":
                import winsound
                winsound.Beep(800, 400)
            else:
                print("\a", end="", flush=True)
        except Exception:
            print("\a", end="", flush=True)


def main():
    root = tk.Tk()
    PomodoroApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
