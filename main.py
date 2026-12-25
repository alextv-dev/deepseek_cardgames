import tkinter as tk

WINDOW_W = 1100
WINDOW_H = 820

LAUNCHER_W = 420
LAUNCHER_H = 380


class Launcher:
    def __init__(self, root):
        self.root = root
        self.root.title("Карточные игры")
        self.root.geometry(f"{LAUNCHER_W}x{LAUNCHER_H}")
        self.game_window = None

        self.frame = tk.Frame(root)
        self.frame.pack(fill="both", expand=True)
        self.build()

    def build(self):
        for w in self.frame.winfo_children():
            w.destroy()
        self.root.title("Карточные игры")
        self.root.geometry(f"{LAUNCHER_W}x{LAUNCHER_H}")
        tk.Label(self.frame, text="Выберите игру",
                 font=("TkDefaultFont", 16, "bold")).pack(pady=(24, 14))
        tk.Button(self.frame, text="Кинг", width=24, height=2,
                  font=("TkDefaultFont", 12),
                  command=self.start_king).pack(pady=4)
        tk.Button(self.frame, text="Свип-дурак", width=24, height=2,
                  font=("TkDefaultFont", 12),
                  command=self.start_durak).pack(pady=4)
        tk.Button(self.frame, text="Японский джокер", width=24, height=2,
                  font=("TkDefaultFont", 12),
                  command=self.start_joker).pack(pady=4)
        tk.Button(self.frame, text="Выход", width=24, height=2,
                  font=("TkDefaultFont", 12),
                  command=self.root.destroy).pack(pady=(14, 0))

    def _open_game(self, cls, title):
        if self.game_window is not None and self.game_window.winfo_exists():
            self.game_window.destroy()
        self.root.withdraw()
        win = tk.Toplevel(self.root)
        win.title(title)
        win.geometry(f"{WINDOW_W}x{WINDOW_H}")
        win.protocol("WM_DELETE_WINDOW", lambda: self._close_game(win))
        self.game_window = win

        def on_exit():
            self._close_game(win)

        cls(win, on_exit=on_exit)

    def _close_game(self, win):
        if win.winfo_exists():
            win.destroy()
        self.game_window = None
        self.root.deiconify()

    def start_king(self):
        from king import KingApp
        self._open_game(KingApp, "Кинг")

    def start_durak(self):
        from sweep_durak import SweepDurakApp
        self._open_game(SweepDurakApp, "Свип-дурак")

    def start_joker(self):
        from jap_joker import JokerApp
        self._open_game(JokerApp, "Японский джокер")


if __name__ == "__main__":
    root = tk.Tk()
    Launcher(root)
    root.mainloop()