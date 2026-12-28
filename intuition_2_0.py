import tkinter as tk
from tkinter import messagebox
import random

ANIMALS = [
    ("🐘", "Слон"), ("🦁", "Лев"), ("🐻", "Медведь"), ("🐴", "Лошадь"),
    ("🐬", "Дельфин"), ("🐵", "Обезьяна"), ("🐰", "Заяц"), ("🐓", "Петух"),
    ("🦢", "Лебедь"), ("🐢", "Черепаха"), ("🦀", "Краб"), ("🐭", "Мышь"),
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
        self.board = []
        self.owners = []
        self.opened = [False] * 16
        self.phase = "idle"
        self.current_player = 0
        self.selected_chip = None
        self.pending_animal = None
        self.pending_chip = None

        self.log_entries = []   # (chip_num, player, emoji, text)
        self.log_filter_var = tk.BooleanVar(value=False)

        self._build_ui()
        self.new_game()

    # ---------- UI ----------
    def _build_ui(self):
        top = tk.Frame(self.root, bg=BG, padx=10, pady=6)
        top.pack(fill="x")

        self.score_labels = []
        for i, (name, color) in enumerate(PLAYERS):
            lbl = tk.Label(top, text=f"{name}: 0", bg=BG, fg=color,
                           font=("TkDefaultFont", 13, "bold"))
            lbl.pack(side="left", padx=10)
            self.score_labels.append(lbl)

        tk.Button(top, text="Новая игра", command=self.new_game,
                  bg="#555555", fg="white", activebackground="#666666",
                  relief="flat").pack(side="right", padx=4)
        tk.Button(top, text="Показать все", command=self.reveal_all,
                  bg="#555555", fg="white", activebackground="#666666",
                  relief="flat").pack(side="right", padx=4)

        main = tk.Frame(self.root, bg=BG)
        main.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        # слева: лог + кнопка фильтра
        left = tk.Frame(main, bg=BG, width=300)
        left.pack(side="left", fill="y", padx=(0, 8))
        left.pack_propagate(False)
        tk.Label(left, text="Лог", bg=BG, fg=TEXT,
                 font=("TkDefaultFont", 13, "bold")).pack(anchor="w", pady=(0, 4))

        self.log = tk.Text(left, state="disabled", font=("TkDefaultFont", 11),
                           bg="#0e1220", fg="#cfcfcf", wrap="word",
                           highlightthickness=0, borderwidth=0)
        self.log.pack(fill="both", expand=True)

        self.log_filter_btn = tk.Button(
            left, text="Фильтр: выкл", command=self.toggle_log_filter,
            bg="#2a2f4a", fg="#cfcfcf", activebackground="#3a4060",
            relief="flat", font=("TkDefaultFont", 11, "bold"))
        self.log_filter_btn.pack(fill="x", pady=(4, 0))

        # центр: статус + доска
        center = tk.Frame(main, bg=BG)
        center.pack(side="left", fill="both", expand=True)

        self.status = tk.Label(center, text="Начните новую игру",
                               bg=BG, fg="#cfcfcf",
                               font=("TkDefaultFont", 14, "bold"))
        self.status.pack(fill="x", pady=(0, 6))

        self.cell_size = 90
        self.gap = 12
        w = 4 * self.cell_size + 5 * self.gap
        h = 4 * self.cell_size + 5 * self.gap
        self.canvas = tk.Canvas(center, width=w, height=h,
                                bg=BOARD_BG, highlightthickness=0)
        self.canvas.pack(anchor="center", expand=True)
        self.canvas.bind("<Button-1>", self.on_canvas_click)

        # справа: кнопки выбора
        right = tk.Frame(main, bg=BG, width=240)
        right.pack(side="right", fill="y", padx=(8, 0))
        right.pack_propagate(False)
        tk.Label(right, text="Кнопки выбора", bg=BG, fg=TEXT,
                 font=("TkDefaultFont", 12, "bold")).pack(anchor="w", pady=(0, 4))
        self.buttons_frame = tk.Frame(right, bg=BG)
        self.buttons_frame.pack(fill="both", expand=True)

        self.btn_start = tk.Button(right, text="Начать игру",
                                   command=self.start_game,
                                   font=("TkDefaultFont", 12, "bold"),
                                   bg="#6b8a3d", fg="white",
                                   padx=10, pady=6)
        self.btn_start.pack(fill="x", pady=(4, 0))

    def set_status(self, text):
        self.status.config(text=text)

    def log_msg(self, text, chip_num=None, player=None, emoji=None):
        self.log_entries.append((chip_num, player, emoji, text))
        self.refresh_log()

    def refresh_log(self):
        self.log.config(state="normal")
        self.log.delete("1.0", "end")
        if self.selected_chip is None:
            self.log_filter_var.set(False)
            self.log_filter_btn.config(text="Фильтр: выкл")
        filter_on = self.log_filter_var.get()
        sel_num = (self.selected_chip + 1) if self.selected_chip is not None else None
        sel_is_open = self.opened[self.selected_chip] if self.selected_chip is not None else False
        sel_owner = self.owners[self.selected_chip] if self.selected_chip is not None else None
        for chip_num, pl, emoji, text in self.log_entries:
            if filter_on:
                if sel_is_open:
                    if pl != sel_owner:
                        continue
                else:
                    if sel_num is None or chip_num != sel_num:
                        continue
            self.log.insert("end", text + "\n")
        self.log.see("end")
        self.log.config(state="disabled")

    def toggle_log_filter(self):
        self.log_filter_var.set(not self.log_filter_var.get())
        if self.log_filter_var.get():
            self.log_filter_btn.config(text="Фильтр: вкл")
        else:
            self.log_filter_btn.config(text="Фильтр: выкл")
        self.refresh_log()

    def update_scores(self):
        for i, (name, color) in enumerate(PLAYERS):
            self.score_labels[i].config(text=f"{name}: {self.scores[i]}")

    # ---------- Новая игра ----------
    def new_game(self):
        shuffled = [a for a in ANIMALS]
        random.shuffle(shuffled)
        self.owners = []
        for p in range(4):
            self.owners.extend([p] * 4)
        random.shuffle(self.owners)
        self.board = shuffled
        self.opened = [False] * 16
        self.scores = [0, 0, 0, 0]
        self.phase = "start"
        self.current_player = 0
        self.selected_chip = None
        self.pending_animal = None
        self.pending_chip = None
        self.log_entries = []

        for i in range(16):
            if self.owners[i] == 0:
                self.opened[i] = True

        self.update_scores()
        self.log.config(state="normal")
        self.log.delete("1.0", "end")
        self.log.config(state="disabled")
        self.log_msg("Новая игра. Фишки перемешаны.")
        self.set_status("Новая игра. Нажмите «Начать игру».")
        self.btn_start.pack(fill="x", pady=(4, 0))
        self.hide_buttons()
        self.draw()

    # ---------- Начать игру ----------
    def start_game(self):
        if self.phase != "start":
            return
        for i in range(16):
            if self.owners[i] == 0:
                self.opened[i] = False
        self.phase = "play"
        self.current_player = 0
        self.selected_chip = None
        self.btn_start.pack_forget()
        self.log_msg("Игра началась.")
        self.set_status("Ход: Я")
        self.show_buttons()
        self.draw()

    # ---------- Кнопки выбора ----------
    def hide_buttons(self):
        for w in self.buttons_frame.winfo_children():
            w.destroy()

    def show_buttons(self):
        self.rebuild_buttons()

    def rebuild_buttons(self):
        self.hide_buttons()

        if self.phase not in ("play",):
            return

        canvas = tk.Canvas(self.buttons_frame, bg=BG, highlightthickness=0)
        scrollbar = tk.Scrollbar(self.buttons_frame, orient="vertical",
                                 command=canvas.yview)
        inner = tk.Frame(canvas, bg=BG)
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        canvas.create_window((0, 0), window=inner, anchor="nw")
        inner.bind("<Configure>",
                   lambda e: canvas.configure(scrollregion=canvas.bbox("all")))

        opened_animals = {self.board[i][0] for i in range(16) if self.opened[i]}
        available = [(e, n) for e, n in ANIMALS if e not in opened_animals]

        for e, n in available:
            btn = tk.Button(inner, text=f"{e} {n}",
                            font=("TkDefaultFont", 11, "bold"),
                            padx=8, pady=4,
                            command=lambda emoji=e, name=n: self.on_animal(emoji, name))
            btn.pack(fill="x", pady=2, padx=4)

    # ---------- Обработка хода ----------
    def on_canvas_click(self, event):
        if self.phase != "play":
            return
        if self.current_player != 0:
            return
        idx = self.chip_at(event.x, event.y)
        if idx is None:
            return
        self.selected_chip = idx
        self.log_filter_var.set(True)
        self.log_filter_btn.config(text="Фильтр: вкл")
        self.draw()
        self.refresh_log()
        if self.opened[idx]:
            self.hide_buttons()
            self.set_status(f"Фишка {idx + 1} — игрок {PLAYERS[self.owners[idx]][0]}")
        else:
            self.show_buttons()
            self.set_status(f"Ход: Я — выберите животное для фишки {idx + 1}")

    def chip_at(self, x, y):
        for i in range(16):
            col = i % 4
            row = i // 4
            cx = self.gap + col * (self.cell_size + self.gap)
            cy = self.gap + row * (self.cell_size + self.gap)
            if cx <= x <= cx + self.cell_size and cy <= y <= cy + self.cell_size:
                return i
        return None

    def on_animal(self, emoji, name):
        if self.phase != "play":
            return
        if self.current_player != 0:
            return
        if self.selected_chip is None:
            self.set_status("Сначала выберите фишку")
            return
        idx = self.selected_chip
        self.make_move(0, idx, emoji, name)

    def make_move(self, player, chip_idx, emoji, name):
        version = name
        chip_num = chip_idx + 1
        owner = self.owners[chip_idx]
        real_emoji, real_name = self.board[chip_idx]

        status_base = f"{PLAYERS[player][0]} — {chip_num} — {version}"

        if emoji == real_emoji:
            self.set_status(status_base + " — Открыто")
            self.log_msg(status_base + " — Открыто", chip_num=chip_num,
                         player=player, emoji=emoji)
            self.opened[chip_idx] = True
            if owner != player:
                unopened = sum(1 for i in range(16)
                               if self.owners[i] == player and not self.opened[i])
                self.scores[player] += unopened
                self.update_scores()
            self.draw()
            self.rebuild_buttons()
            if not self.check_game_over():
                self.next_turn(keep=True)
        else:
            self.set_status(status_base + " — Не верно")
            self.log_msg(status_base + " — Не верно", chip_num=chip_num,
                         player=player, emoji=emoji)
            self.draw()
            self.rebuild_buttons()
            if not self.check_game_over():
                self.next_turn(keep=False)

    # ---------- Очередь ходов ----------
    def next_turn(self, keep=False):
        if self.phase != "play":
            return
        if not keep:
            self.current_player = (self.current_player + 1) % 4
        for _ in range(4):
            p = self.current_player
            unopened = [i for i in range(16) if not self.opened[i]]
            own_unopened = [i for i in unopened if self.owners[i] == p]
            if not unopened:
                break
            if len(own_unopened) == len(unopened) and len(unopened) > 0:
                self.current_player = (self.current_player + 1) % 4
            else:
                break
        self.selected_chip = None
        self.log_filter_var.set(False)
        self.log_filter_btn.config(text="Фильтр: выкл")
        self.set_status(f"Ход: {PLAYERS[self.current_player][0]}")
        self.draw()
        self.refresh_log()
        if self.current_player != 0:
            self.hide_buttons()
            self.root.after(500, self.computer_move)
        else:
            self.show_buttons()
            self.set_status("Ход: Я — выберите фишку")

    # ---------- Эвристика компьютера (уровень 4) ----------
    def choose_computer_move(self, p):
        unopened_chips = [i for i in range(16) if not self.opened[i]]
        if not unopened_chips:
            return None

        opened_animals = {self.board[i][0] for i in range(16) if self.opened[i]}
        available = [(e, n) for e, n in ANIMALS if e not in opened_animals]
        if not available:
            return None

        # история: chip_num -> set(emoji версий)
        history = {}
        for chip_num, pl, emoji, text in self.log_entries:
            if chip_num is None or emoji is None:
                continue
            history.setdefault(chip_num, set()).add(emoji)

        # число неоткрытых фишек у каждого игрока
        unopened_by_player = [0, 0, 0, 0]
        for i in unopened_chips:
            unopened_by_player[self.owners[i]] += 1

        best = None
        best_score = -1e9

        for chip_idx in unopened_chips:
            owner = self.owners[chip_idx]
            chip_num = chip_idx + 1
            is_mine = (owner == p)
            real_emoji = self.board[chip_idx][0]

            if is_mine:
                expected_points = 0
            else:
                expected_points = unopened_by_player[p]

            prob = 1.0 / max(1, len(available))

            for emoji, name in available:
                if is_mine and emoji == real_emoji:
                    continue  # обман: не называем своё

                penalty = 0
                if chip_num in history and emoji in history[chip_num]:
                    penalty -= 0.5

                bonus = 0
                for other_num, emojis in history.items():
                    if other_num != chip_num and emoji in emojis:
                        bonus += 0.05

                score = expected_points * prob + penalty + bonus

                if is_mine:
                    score -= 0.2

                if not is_mine:
                    score += unopened_by_player[owner] * 0.1

                if score > best_score:
                    best_score = score
                    best = (chip_idx, emoji, name)

        if best is None:
            chip_idx = random.choice(unopened_chips)
            emoji, name = random.choice(available)
            best = (chip_idx, emoji, name)
        return best

    def computer_move(self):
        if self.phase != "play":
            return
        p = self.current_player
        if p == 0:
            return
        self.log_filter_var.set(False)
        self.log_filter_btn.config(text="Фильтр: выкл")
        choice = self.choose_computer_move(p)
        if choice is None:
            self.check_game_over()
            return
        chip_idx, emoji, name = choice

        status_text = f"{PLAYERS[p][0]} — {chip_idx + 1} — {name}"
        self.set_status(status_text)
        self.selected_chip = chip_idx
        self.draw()
        self.refresh_log()
        self.root.after(1000, lambda: self._computer_finish(p, chip_idx, emoji, name))

    def _computer_finish(self, p, chip_idx, emoji, name):
        if self.phase != "play":
            return
        self.make_move(p, chip_idx, emoji, name)

    # ---------- Проверка конца игры ----------
    def check_game_over(self):
        if all(self.opened):
            self.phase = "over"
            self.set_status("Игра окончена!")
            best = max(self.scores)
            winners = [PLAYERS[i][0] for i in range(4) if self.scores[i] == best]
            msg = "Игра окончена!\n" + "\n".join(
                f"{PLAYERS[i][0]}: {self.scores[i]}" for i in range(4)
            ) + f"\n\nПобедитель: {', '.join(winners)}"
            messagebox.showinfo("Итог", msg)
            self.log_msg("Игра окончена.")
            self.hide_buttons()
            self.draw()
            return True
        return False

    # ---------- Показать все ----------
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
        self.set_status("Показаны все фишки")
        self.log_msg("Показаны все фишки. Счёт обнулён.")
        self.hide_buttons()
        self.draw()

    # ---------- Отрисовка ----------
    def draw(self):
        self.canvas.delete("all")
        w = 4 * self.cell_size + 5 * self.gap
        h = 4 * self.cell_size + 5 * self.gap

        for i in range(16):
            col = i % 4
            row = i // 4
            x = self.gap + col * (self.cell_size + self.gap)
            y = self.gap + row * (self.cell_size + self.gap)
            owner = self.owners[i]
            owner_color = PLAYERS[owner][1]

            self.canvas.create_oval(x + 4, y + 6,
                                    x + self.cell_size + 4, y + self.cell_size + 6,
                                    fill="#1a1d2e", outline="")
            self.canvas.create_oval(x, y,
                                    x + self.cell_size, y + self.cell_size,
                                    fill=CELL_RING, outline="")

            if self.opened[i]:
                self.canvas.create_oval(x + 4, y + 4,
                                        x + self.cell_size - 4,
                                        y + self.cell_size - 4,
                                        fill=owner_color, outline="")
                emoji, name = self.board[i]
                self.canvas.create_oval(x + 20, y + 20,
                                        x + self.cell_size - 20,
                                        y + self.cell_size - 20,
                                        fill="#e8d5b0", outline="")
                self.canvas.create_text(x + self.cell_size // 2,
                                        y + self.cell_size // 2 + 2,
                                        text=emoji,
                                        font=("TkDefaultFont", 34))
                self.canvas.create_text(x + self.cell_size - 12, y + 12,
                                        text=str(i + 1),
                                        fill="#2a1f14",
                                        font=("TkDefaultFont", 11, "bold"),
                                        anchor="ne")
            else:
                if owner == 0 and self.phase == "play":
                    self.draw_back(x, y, self.cell_size, color="#2ecc71")
                else:
                    self.draw_back(x, y, self.cell_size)
                self.canvas.create_text(x + self.cell_size // 2,
                                        y + self.cell_size // 2,
                                        text=str(i + 1),
                                        fill="#ffe082",
                                        font=("TkDefaultFont", 20, "bold"))

            if i == self.selected_chip:
                self.canvas.create_oval(x - 3, y - 3,
                                        x + self.cell_size + 3,
                                        y + self.cell_size + 3,
                                        outline="#00e676", width=4)

            self.canvas.create_arc(x + 8, y + 8,
                                   x + self.cell_size - 8,
                                   y + self.cell_size - 8,
                                   start=110, extent=70, style="arc",
                                   outline="#e8d5b0", width=3)

    def draw_back(self, x, y, size, color=None):
        cx = x + size // 2
        cy = y + size // 2
        r = size // 2 - 4

        fill = color if color else BACK
        self.canvas.create_oval(x + 4, y + 4, x + size - 4, y + size - 4,
                                fill=fill, outline="")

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