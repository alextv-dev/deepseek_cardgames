import tkinter as tk

WINDOW_W = 1100
WINDOW_H = 820
LAUNCHER_W = 340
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
        for w in self.root.winfo_children():
            w.destroy()
        self.root.title("Карточные игры")
        self.root.geometry(f"{LAUNCHER_W}x{LAUNCHER_H}")
        self.frame = tk.Frame(self.root)
        self.frame.pack(fill="both", expand=True)

        tk.Label(self.frame, text="Выберите игру",
                 font=("TkDefaultFont", 16, "bold")).pack(pady=(20, 12))
        tk.Button(self.frame, text="Кинг", width=24, height=2,
                  font=("TkDefaultFont", 12),
                  command=self.start_king).pack(pady=3)
        tk.Button(self.frame, text="Свип-дурак", width=24, height=2,
                  font=("TkDefaultFont", 12),
                  command=self.start_durak).pack(pady=3)
        tk.Button(self.frame, text="🃏 Японский джокер", width=24, height=2,
                  font=("TkDefaultFont", 12),
                  command=self.start_joker).pack(pady=3)
        tk.Button(self.frame, text="🐘 Интуиция", width=24, height=2,
                  font=("TkDefaultFont", 12),
                  command=self.start_intuition).pack(pady=3)
        tk.Button(self.frame, text="Выход", width=24, height=2,
                  font=("TkDefaultFont", 12),
                  command=self.root.destroy).pack(pady=(12, 0))

    def _clear(self):
        for w in self.root.winfo_children():
            w.destroy()
        self.root.unbind("<Configure>")

    def start_king(self):
        from king import KingApp
        self._clear()
        self.root.title("👑 Кинг")
        KingApp(self.root, on_exit=self.build)

    def start_durak(self):
        from sweep_durak import SweepDurakApp
        self._clear()
        self.root.title("🧹 Свип-дурак")
        SweepDurakApp(self.root, on_exit=self.build)

    def start_joker(self):
        from jap_joker import JokerApp
        self._clear()
        self.root.title("🃏 Японский джокер")
        JokerApp(self.root, on_exit=self.build)

    def start_intuition(self):
        from intuition_animals import IntuitionAnimalsApp
        self._clear()
        self.root.title("🐘 Интуиция")
        IntuitionAnimalsApp(self.root, on_exit=self.build)


if __name__ == "__main__":
    root = tk.Tk()
    Launcher(root)
    root.mainloop()