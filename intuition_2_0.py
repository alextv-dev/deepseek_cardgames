import tkinter as tk
from tkinter import messagebox
import random

ANIMALS = [
    ("🐘", "Слон"), ("🦁", "Лев"), ("🐻", "Медведь"), ("🐴", "Лошадь"),
    ("🐬", "Дельфин"), ("🐵", "Обезьяна"), ("🐰", "Заяц"), ("🐓", "Петух"),
    ("🦢", "Лебедь"), ("🐢", "Черепаха"), ("🦀", "Рак"), ("🐭", "Мышь"),
    ("🐷", "Свинья"), ("🦜", "Попугай"), ("🐍", "Змея"), ("🦘", "Кенгуру"),
]

ANIMAL_NAMES = {e: n for e, n in ANIMALS}

PLAYERS = [
    ("Я", "#2ecc71"),
    ("Мира", "#e74c3c"),
    ("Лёва", "#f1c40f"),
    ("Тата", "#3498db"),
]

BG = "#1a1d2e"
BOARD_BG = "#2a2f4a"
CELL_BG = "#c8a97e"
CELL_RING = "#8b6b3d"
CELL_DARK = "#a67c52"
BACK = "#4a3520"
TEXT = "#ffffff"


class Intuition2App:
    def __init__(self, root):
        self.root = root
        self.root.title("🐘 Интуиция 2.0")
        self.root.geometry("1100x760")
        self.root.configure(bg=BG)

        self.scores = [0, 0, 0, 0]
        self.board = []          # 16 животных (пока скрыты)
        self.opened = [False] * 16

        self._build_ui()
        self.new_game()

    # ---------- UI ----------
    def _build_ui(self):
        # верхняя панель — счёт
        top = tk.Frame(self.root, bg=BG, padx=10, pady=6)
        top.pack(fill="x")

        self.score_labels = []
        for i, (name, color) in enumerate(PLAYERS):
            lbl = tk.Label(top, text=f"{name}: 0", bg=BG, fg=color,
                           font=("TkDefaultFont", 13, "bold"))
            lbl.pack(side="left", padx=10)
            self.score_labels.append(lbl)

        tk.Button(top, text="Показать все", command=self.reveal_all,
                  bg="#555555", fg="white", activebackground="#666666",
                  relief="flat").pack(side="right", padx=4)

        # основная область — три колонки
        main = tk.Frame(self.root, bg=BG)
        main.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        # --- слева: лог ---
        left = tk.Frame(main, bg=BG, width=240)
        left.pack(side="left", fill="y", padx=(0, 8))
        left.pack_propagate(False)
        tk.Label(left, text="Лог", bg=BG, fg=TEXT,
                 font=("TkDefaultFont", 12, "bold")).pack(anchor="w", pady=(0, 4))
        self.log = tk.Text(left, state="disabled", font=("TkDefaultFont", 9),
                           bg="#0e1220", fg="#cfcfcf", wrap="word",
                           highlightthickness=0, borderwidth=0)
        self.log.pack(fill="both", expand=True)

        # --- центр: доска 4×4 ---
        center = tk.Frame(main, bg=BG)
        center.pack(side="left", fill="both", expand=True)

        self.cell_size = 90
        self.gap = 12
        w = 4 * self.cell_size + 5 * self.gap
        h = 4 * self.cell_size + 5 * self.gap
        self.canvas = tk.Canvas(center, width=w, height=h,
                                bg=BOARD_BG, highlightthickness=0)
        self.canvas.pack(anchor="center", expand=True)

        # --- справа: кнопки выбора ---
        right = tk.Frame(main, bg=BG, width=240)
        right.pack(side="right", fill="y", padx=(8, 0))
        right.pack_propagate(False)
        tk.Label(right, text="Кнопки выбора", bg=BG, fg=TEXT,
                 font=("TkDefaultFont", 12, "bold")).pack(anchor="w", pady=(0, 4))
        self.buttons_frame = tk.Frame(right, bg=BG)
        self.buttons_frame.pack(fill="both", expand=True)
        # заглушка — пока пусто
        tk.Label(self.buttons_frame, text="(здесь будут кнопки)",
                 bg=BG, fg="#888888", font=("TkDefaultFont", 10)).pack(pady=20)

    def reveal_all(self):
        if self.phase == "over":
            return
        if not messagebox.askyesno(
            "Показать все",
            "Все достижения будут потеряны. Счёт обнулится, все фишки откроются. "
            "Продолжить?"
        ):
            return
        self.opened = [True] * 16
        self.scores = [0, 0, 0, 0]
        self.phase = "over"
        self.update_scores()
        self.log_msg("Показаны все фишки. Счёт обнулён.")
        self.draw()

    # ---------- Игра ----------
    def new_game(self):
        self.board = [a for a in ANIMALS]
        random.shuffle(self.board)
        self.opened = [False] * 16
        self.scores = [0, 0, 0, 0]
        self.update_scores()
        self.log.config(state="normal")
        self.log.delete("1.0", "end")
        self.log.config(state="disabled")
        self.log_msg("Новая игра. Доска 4×4.")
        self.phase = "play"
        self.draw()

    def update_scores(self):
        for i, (name, color) in enumerate(PLAYERS):
            self.score_labels[i].config(text=f"{name}: {self.scores[i]}")

    def log_msg(self, text):
        self.log.config(state="normal")
        self.log.insert("end", text + "\n")
        self.log.see("end")
        self.log.config(state="disabled")

    # ---------- Отрисовка доски ----------
    def draw(self):
        self.canvas.delete("all")
        w = 4 * self.cell_size + 5 * self.gap
        h = 4 * self.cell_size + 5 * self.gap

        random.seed(42)
        for _ in range(120):
            x = random.randint(0, w - 1)
            y = random.randint(0, h - 1)
            r = random.choice([1, 1, 2])
            shade = random.choice(["#ffffff", "#cfe8ff", "#fff4c2"])
            self.canvas.create_oval(x, y, x + r, y + r, fill=shade, outline="")

        for i in range(16):
            col = i % 4
            row = i // 4
            x = self.gap + col * (self.cell_size + self.gap)
            y = self.gap + row * (self.cell_size + self.gap)

            # тень
            self.canvas.create_oval(x + 4, y + 6,
                                    x + self.cell_size + 4, y + self.cell_size + 6,
                                    fill="#1a1d2e", outline="")
            # ободок
            self.canvas.create_oval(x, y,
                                    x + self.cell_size, y + self.cell_size,
                                    fill=CELL_RING, outline="")
            # тело
            self.canvas.create_oval(x + 4, y + 4,
                                    x + self.cell_size - 4, y + self.cell_size - 4,
                                    fill=CELL_BG, outline="")

            # рубашка (закрытая)
            if self.opened[i]:
                emoji, name = self.board[i]
                self.canvas.create_oval(x + 20, y + 20,
                                        x + self.cell_size - 20,
                                        y + self.cell_size - 20,
                                        fill="#e8d5b0", outline="")
                self.canvas.create_text(x + self.cell_size // 2,
                                        y + self.cell_size // 2 + 2,
                                        text=emoji,
                                        font=("TkDefaultFont", 34))
            else:
                self.draw_back(x, y, self.cell_size)

            # блик
            self.canvas.create_arc(x + 8, y + 8,
                                   x + self.cell_size - 8, y + self.cell_size - 8,
                                   start=110, extent=70, style="arc",
                                   outline="#e8d5b0", width=3)

    def draw_back(self, x, y, size):
        cx = x + size // 2
        cy = y + size // 2
        r = size // 2 - 4

        self.canvas.create_oval(x + 4, y + 4, x + size - 4, y + size - 4,
                                fill=BACK, outline="")

        step = 12
        for dy in range(-r, r + 1, step):
            for dx in range(-r, r + 1, step):
                if dx * dx + dy * dy <= (r - 6) ** 2:
                    px, py = cx + dx, cy + dy
                    s = 4
                    self.canvas.create_polygon(
                        px, py - s, px + s, py, px, py + s, px - s, py,
                        fill=CELL_DARK, outline=""
                    )

        self.canvas.create_oval(x + 4, y + 4, x + size - 4, y + size - 4,
                                fill="", outline=CELL_RING, width=2)


if __name__ == "__main__":
    root = tk.Tk()
    app = Intuition2App(root)
    root.mainloop()