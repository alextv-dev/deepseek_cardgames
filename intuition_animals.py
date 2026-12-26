import tkinter as tk
from tkinter import messagebox
import random

ANIMALS = ["🐘", "🦁", "🐻", "🦌", "🐬",
           "🐵", "🐰", "🐧", "🦉", "🐢",
           "🐷", "🦜", "🐍", "🦘"]

ANIMAL_NAMES = {
    "🐘": "Слон", "🦁": "Лев", "🐻": "Медведь", "🦌": "Олень",
    "🐬": "Дельфин", "🐵": "Обезьяна", "🐰": "Заяц", "🐧": "Пингвин",
    "🦉": "Сова", "🐢": "Черепаха",
    "🐷": "Свинья", "🦜": "Попугай", "🐍": "Змея", "🦘": "Кенгуру",
}

BG_SKY = "#0b1026"
CHIP = "#c8a97e"
CHIP_LIGHT = "#e8d5b0"
RING = "#8b6b3d"
CHIP_DARK = "#a67c52"
BACK = "#4a3520"
DONE_BG = "#6b8a3d"
DONE_RING = "#a8c95a"
DONE_TEXT = "#ffffff"

SIZE = 90
GAP = 18
COLS = 7
ROWS = 2
LOG_HEIGHT = 120

BTN_W = 146
BTN_H = 52
BTN_GAP = 6
BTN_COLS = 5


def attempt_plan(closed):
    if closed >= 11:
        return 3, [3, 2, 1], True
    if closed >= 8:
        return 2, [2, 1], True
    if closed >= 5:
        return 1, [1], True
    return 1, [1], False


class IntuitionAnimalsApp:
    def __init__(self, root, on_exit=None):
        self.root = root
        self.on_exit = on_exit
        self.root.title("🐘 Интуиция")
        self.root.geometry("1100x820")
        self.root.title("🐘 Интуиция")

        self.score = 0
        self.opened = [False] * 14
        self.board = []
        self.panel_order = []
        self.selected_chip = None
        self.phase = "choose_chip"

        self.attempt = 0
        self.max_attempts = 1
        self.points = [1]
        self.penalty_open = False
        self.used_animals = set()
        self.current_list = []
        self.available = []
        self._first_attempt_animal = None

        self.stats = {
            "games": 0,
            "first": 0,
            "second": 0,
            "third": 0,
            "penalty": 0,
            "miss": 0,
        }

        self._build_ui()
        self.new_game()

    # ---------- UI ----------
    def _build_ui(self):
        top = tk.Frame(self.root, padx=8, pady=6)
        top.pack(fill="x")
        self.info = tk.Label(top, text="", font=("TkDefaultFont", 12, "bold"))
        self.info.pack(side="left")
        self.score_label = tk.Label(top, text="", font=("TkDefaultFont", 12, "bold"))
        self.score_label.pack(side="right")
        tk.Button(top, text="Справка", command=self.show_help).pack(side="right", padx=6)
        tk.Button(top, text="Показать все", command=self.reveal_all).pack(side="right", padx=6)
        tk.Button(top, text="Новая игра", command=self.new_game).pack(side="right", padx=6)
        tk.Button(top, text="Меню", command=self.exit_to_menu).pack(side="right", padx=6)

        self.stats_label = tk.Label(top, text="", font=("TkDefaultFont", 10))
        self.stats_label.pack(side="right", padx=12)

        mid = tk.Frame(self.root, padx=8, pady=4)
        mid.pack(fill="x")
        self.action_label = tk.Label(mid, text="", fg="#333333")
        self.action_label.pack(anchor="w")

        log_frame = tk.Frame(self.root, height=LOG_HEIGHT)
        log_frame.pack(side="bottom", fill="x", padx=8, pady=(0, 8))
        log_frame.pack_propagate(False)
        self.log = tk.Text(log_frame, state="disabled", font=("TkDefaultFont", 9))
        self.log.pack(fill="both", expand=True)

        main = tk.Frame(self.root, bg=BG_SKY)
        main.pack(fill="both", expand=True, padx=10, pady=10)

        w = COLS * (SIZE + GAP) + GAP
        h = ROWS * (SIZE + GAP) + GAP
        self.canvas = tk.Canvas(main, width=w, height=h,
                                bg=BG_SKY, highlightthickness=0)
        self.canvas.pack(anchor="center")
        self.canvas.bind("<Button-1>", self.on_click)

        panel_w = BTN_COLS * (BTN_W + BTN_GAP) + BTN_GAP
        panel_h = 3 * (BTN_H + BTN_GAP) + BTN_GAP
        self.panel_frame = tk.Frame(main, bg=BG_SKY,
                                    width=panel_w, height=panel_h)
        self.panel_frame.pack(anchor="center", pady=(6, 0))
        self.panel_frame.pack_propagate(False)

    def exit_to_menu(self):
        if self.on_exit:
            self.on_exit()

    def log_msg(self, text):
        self.log.config(state="normal")
        self.log.insert("end", text + "\n")
        self.log.see("end")
        self.log.config(state="disabled")

    def update_score(self):
        self.score_label.config(text=f"Счёт: {self.score}")

    def update_stats(self):
        s = self.stats
        self.stats_label.config(
            text=f"Партий: {s['games']} | 1-я: {s['first']} | 2-я: {s['second']} | "
                 f"3-я: {s['third']} | штраф: {s['penalty']} | промах: {s['miss']}"
        )

    # ---------- Игра ----------
    def new_game(self):
        self.board = ANIMALS[:]
        random.shuffle(self.board)
        self.panel_order = ANIMALS[:]
        random.shuffle(self.panel_order)

        self.score = 0
        self.opened = [False] * 14
        self.selected_chip = None
        self.phase = "choose_chip"
        self.attempt = 0
        self.max_attempts = 1
        self.points = [1]
        self.penalty_open = False
        self.used_animals = set()
        self.current_list = []
        self.available = []
        self._first_attempt_animal = None

        self.log.config(state="normal")
        self.log.delete("1.0", "end")
        self.log.config(state="disabled")
        self.log_msg("Новая игра. Выберите фишку.")

        self.update_score()
        self.update_stats()
        self.action_label.config(text="Выберите закрытую фишку")
        self.rebuild_panel()
        self.draw()

    def closed_count(self):
        return sum(1 for x in self.opened if not x)

    def on_click(self, event):
        if self.phase not in ("choose_chip", "attempt_0"):
            return
        if self.phase == "attempt_0" and self.attempt != 0:
            return
        idx = self.chip_at(event.x, event.y)
        if idx is None or self.opened[idx]:
            return
        if self.phase == "attempt_0":
            if idx == self.selected_chip:
                return
            self.selected_chip = idx
            self.used_animals = set()
            self.current_list = []
            self._first_attempt_animal = None
            self.start_attempt()
            self.draw()
            return
        self.choose_chip(idx)

    def chip_at(self, x, y):
        for i in range(14):
            col = i % COLS
            row = i // COLS
            cx = GAP + col * (SIZE + GAP)
            cy = GAP + row * (SIZE + GAP)
            if cx <= x <= cx + SIZE and cy <= y <= cy + SIZE:
                return i
        return None

    # ---------- Ход ----------
    def choose_chip(self, idx):
        closed = self.closed_count()
        if closed == 1:
            self.auto_open_last()
            return

        self.selected_chip = idx
        self.attempt = 0
        self.max_attempts, self.points, self.penalty_open = attempt_plan(closed)
        self.used_animals = set()
        self.current_list = []
        self._first_attempt_animal = None
        self.start_attempt()
        self.draw()

    def start_attempt(self):
        opened_animals = {self.board[i] for i in range(14) if self.opened[i]}
        self.available = [a for a in ANIMALS
                          if a not in opened_animals and a not in self.used_animals]
        self.current_list = []
        need = 1 if self.attempt == 0 else 3
        self.phase = f"attempt_{self.attempt}"
        self.log_msg(f"Попытка {self.attempt + 1}/{self.max_attempts}: "
                     f"выберите {need} животных.")
        self.show_attempt_panel()

    def show_attempt_panel(self):
        need = 1 if self.attempt == 0 else 3
        self.action_label.config(
            text=f"Попытка {self.attempt + 1}: выберите {need} животных "
                 f"(выбрано {len(self.current_list)})"
        )
        self.rebuild_panel()

    def toggle_animal(self, animal):
        if self.phase not in ("attempt_0", "attempt_1", "attempt_2"):
            return
        if animal in self.current_list:
            self.current_list.remove(animal)
        else:
            need = 1 if self.attempt == 0 else 3
            if len(self.current_list) >= need:
                self.log_msg(f"На этой попытке можно выбрать ровно {need}")
                return
            self.current_list.append(animal)

        names = ", ".join(ANIMAL_NAMES[a] for a in self.current_list)
        if names:
            self.log_msg(f"Выбрано: {names}")
        else:
            self.log_msg("Ничего не выбрано")

        self.show_attempt_panel()

    def confirm_attempt(self):
        if self.phase not in ("attempt_0", "attempt_1", "attempt_2"):
            return
        need = 1 if self.attempt == 0 else 3
        if len(self.current_list) != need:
            messagebox.showwarning("Выбор",
                                   f"На этой попытке нужно выбрать ровно {need} животных")
            return
        real = self.board[self.selected_chip]
        if real in self.current_list:
            pts = self.points[self.attempt]
            self.score += pts
            self.log_msg(f"Угадал на попытке {self.attempt + 1}! "
                         f"{ANIMAL_NAMES[real]} {real} — +{pts}")
            if self.attempt == 0:
                self.stats["first"] += 1
            elif self.attempt == 1:
                self.stats["second"] += 1
            else:
                self.stats["third"] += 1
            self.opened[self.selected_chip] = True
            self.finish_move()
            return

        self.used_animals.update(self.current_list)
        if self.attempt == 0:
            self._first_attempt_animal = self.current_list[0] if self.current_list else None
        self.log_msg(f"Попытка {self.attempt + 1} не удалась.")
        self.attempt += 1

        if self.attempt < self.max_attempts:
            self.start_attempt()
            return

        if self.penalty_open:
            self.do_penalty_open()
        else:
            real_name = f"{ANIMAL_NAMES[real]} {real}"
            messagebox.showinfo("Результат", f"Не верно!\nВерно: {real_name}.")
            self.opened[self.selected_chip] = True
            self.stats["miss"] += 1
            self.log_msg(f"Фишка открыта: {real_name}. 0 очков.")
            self.finish_move()

    def do_penalty_open(self):
        first_animal = self._first_attempt_animal
        real_animal = self.board[self.selected_chip]

        real_name = f"{ANIMAL_NAMES[real_animal]} {real_animal}"
        extra_name = (f"{ANIMAL_NAMES[first_animal]} {first_animal}"
                      if first_animal else "—")

        messagebox.showinfo(
            "Результат",
            f"Не верно!\nВерно: {real_name}.\nДоп. открыто: {extra_name}"
        )

        if first_animal:
            for i in range(14):
                if self.board[i] == first_animal and not self.opened[i]:
                    self.opened[i] = True
                    self.log_msg(f"Штрафное открытие: "
                                 f"{ANIMAL_NAMES[first_animal]} {first_animal}")
                    break

        if self.selected_chip is not None and not self.opened[self.selected_chip]:
            self.opened[self.selected_chip] = True
            self.log_msg(f"Открыта выбранная фишка: {real_name}")

        self.stats["penalty"] += 1
        self.finish_move()

    def auto_open_last(self):
        if self.closed_count() != 1:
            return False
        for i in range(14):
            if not self.opened[i]:
                self.opened[i] = True
                self.log_msg(f"Осталась одна фишка — открывается: "
                             f"{ANIMAL_NAMES[self.board[i]]} {self.board[i]}")
                break
        self.draw()
        self.check_finish()
        return True

    def finish_move(self):
        self.selected_chip = None
        self.attempt = 0
        self.max_attempts = 1
        self.points = [1]
        self.penalty_open = False
        self.used_animals = set()
        self.current_list = []
        self.available = []
        self._first_attempt_animal = None
        self.phase = "choose_chip"
        self.update_score()
        self.update_stats()
        self.action_label.config(text="Выберите закрытую фишку")
        self.rebuild_panel()
        self.draw()
        if not self.auto_open_last():
            self.check_finish()

    def check_finish(self):
        if self.closed_count() == 0:
            self.phase = "over"
            self.stats["games"] += 1
            self.update_stats()
            self.action_label.config(text="Игра окончена")
            self.rebuild_panel()
            messagebox.showinfo("Игра окончена", f"Итоговый счёт: {self.score}")

    def reveal_all(self):
        if self.phase == "over":
            return
        if not messagebox.askyesno(
            "Показать все",
            "Все достижения будут потеряны. Счёт обнулится, все фишки откроются. "
            "Продолжить?"
        ):
            return
        self.opened = [True] * 14
        self.score = 0
        self.selected_chip = None
        self.phase = "over"
        self.update_score()
        self.action_label.config(text="Показаны все фишки")
        self.rebuild_panel()
        self.log_msg("Показаны все фишки. Счёт обнулён.")
        self.draw()

    def show_help(self):
        messagebox.showinfo(
            "Справка",
            "Цель — набрать максимум очков, открывая фишки с животными.\n\n"
            "• Выберите закрытую фишку.\n"
            "• На 1-й попытке выберите ровно 1 животное, на 2-й и 3-й — ровно 3.\n"
            "• Угадали с первой попытки — 3 очка, со второй — 2, с третьей — 1.\n"
            "• Не угадали — штрафное открытие: открываются две фишки "
            "(животное из 1-й попытки и выбранная).\n"
            "• Если закрыто 4 или меньше фишек — одна попытка, без штрафного открытия.\n"
            "• Последняя фишка открывается автоматически.\n\n"
            "Число попыток и очки за попытку зависят от числа закрытых фишек."
        )

    # ---------- Панель выбора ----------
    def rebuild_panel(self):
        for w in self.panel_frame.winfo_children():
            w.destroy()

        if self.phase not in ("attempt_0", "attempt_1", "attempt_2"):
            return

        available = set(self.available)
        selected = set(self.current_list)

        for i, animal in enumerate(self.panel_order):
            r, c_idx = divmod(i, BTN_COLS)
            if animal in available:
                state = "selected" if animal in selected else "available"
                btn = self._make_animal_button(animal, state)
                btn.bind("<Button-1>", lambda e, a=animal: self.toggle_animal(a))
            else:
                btn = self._make_animal_button(animal, "disabled")
            btn.grid(row=r, column=c_idx, padx=BTN_GAP // 2, pady=BTN_GAP // 2)

        done = self._make_done_button()
        done.grid(row=2, column=4, padx=BTN_GAP // 2, pady=BTN_GAP // 2)

    def _make_animal_button(self, animal, state):
        c = tk.Canvas(self.panel_frame, width=BTN_W, height=BTN_H,
                      bg=BG_SKY, highlightthickness=0)
        if state == "disabled":
            self._draw_rect_back(c, 0, 0, BTN_W, BTN_H)
        else:
            c.configure(cursor="hand2")
            c.create_rectangle(3, 3, BTN_W - 3, BTN_H - 3,
                               fill=CHIP, outline=RING, width=2)
            c.create_arc(8, 4, BTN_W - 8, BTN_H - 12, start=110, extent=70,
                         style="arc", outline=CHIP_LIGHT, width=2)
            c.create_text(BTN_W // 2, BTN_H // 2,
                          text=f"{animal} {ANIMAL_NAMES[animal]}",
                          fill="#2a1f14",
                          font=("TkDefaultFont", 9, "bold"))
            if state == "selected":
                c.create_oval(BTN_W - 26, 4, BTN_W - 4, 26,
                              fill="#00e676", outline="#00695c", width=2)
                c.create_text(BTN_W - 15, 15, text="✓",
                              fill="white", font=("TkDefaultFont", 15, "bold"))
        return c

    def _make_done_button(self):
        c = tk.Canvas(self.panel_frame, width=BTN_W, height=BTN_H,
                      bg=BG_SKY, highlightthickness=0, cursor="hand2")
        c.create_rectangle(3, 3, BTN_W - 3, BTN_H - 3,
                           fill=DONE_BG, outline=DONE_RING, width=3)
        c.create_text(BTN_W // 2, BTN_H // 2, text="✅ Готово",
                      fill=DONE_TEXT, font=("TkDefaultFont", 16, "bold"))
        c.bind("<Button-1>", lambda e: self.confirm_attempt())
        return c

    def _draw_rect_back(self, canvas, x, y, w, h):
        canvas.create_rectangle(x + 3, y + 3, x + w - 3, y + h - 3,
                                fill=BACK, outline="")
        step = 8
        for py in range(y + 6, y + h - 5, step):
            for px in range(x + 6, x + w - 5, step):
                s = 3
                canvas.create_polygon(px, py - s, px + s, py,
                                      px, py + s, px - s, py,
                                      fill=CHIP_DARK, outline="")
        canvas.create_rectangle(x + 3, y + 3, x + w - 3, y + h - 3,
                                fill="", outline=RING, width=2)

    # ---------- Отрисовка поля ----------
    def draw(self):
        self.canvas.delete("all")
        w = COLS * (SIZE + GAP) + GAP
        h = ROWS * (SIZE + GAP) + GAP

        random.seed(42)
        for _ in range(180):
            x = random.randint(0, w - 1)
            y = random.randint(0, h - 1)
            r = random.choice([1, 1, 1, 2, 2, 3])
            shade = random.choice(["#ffffff", "#f5f5dc", "#cfe8ff", "#fff4c2"])
            self.canvas.create_oval(x, y, x + r, y + r, fill=shade, outline="")

        for i in range(14):
            col = i % COLS
            row = i // COLS
            x = GAP + col * (SIZE + GAP)
            y = GAP + row * (SIZE + GAP)

            self.canvas.create_oval(x + 4, y + 6, x + SIZE + 4, y + SIZE + 6,
                                    fill="#2a2a2a", outline="")
            self.canvas.create_oval(x, y, x + SIZE, y + SIZE, fill=RING, outline="")
            self.canvas.create_oval(x + 4, y + 4, x + SIZE - 4, y + SIZE - 4,
                                    fill=CHIP, outline="")

            if self.opened[i]:
                self.canvas.create_oval(x + 24, y + 24, x + SIZE - 24, y + SIZE - 24,
                                        fill=CHIP_LIGHT, outline="")
                self.canvas.create_text(x + SIZE // 2, y + SIZE // 2 + 2,
                                        text=self.board[i],
                                        font=("TkDefaultFont", 38))
            else:
                self.draw_back(x, y, SIZE)

            if i == self.selected_chip:
                self.canvas.create_oval(x - 3, y - 3, x + SIZE + 3, y + SIZE + 3,
                                        outline="#00e676", width=4)

        for i in range(14):
            col = i % COLS
            row = i // COLS
            x = GAP + col * (SIZE + GAP)
            y = GAP + row * (SIZE + GAP)
            self.canvas.create_arc(x + 8, y + 8, x + SIZE - 8, y + SIZE - 8,
                                   start=110, extent=70, style="arc",
                                   outline=CHIP_LIGHT, width=3)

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
                        fill=CHIP_DARK, outline=""
                    )

        self.canvas.create_oval(x + 4, y + 4, x + size - 4, y + size - 4,
                                fill="", outline=RING, width=2)


if __name__ == "__main__":
    root = tk.Tk()
    root.title("🐘 Интуиция")
    root.geometry("1100x820")
    app = IntuitionAnimalsApp(root)
    root.mainloop()