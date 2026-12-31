import tkinter as tk
from tkinter import messagebox
import random

from PIL import Image, ImageTk
import os

# ---------- Колода ----------
SUITS = ["Oro", "Copa", "Espada", "Basta"]
SUIT_FILE = {"Oro": "O", "Copa": "C", "Espada": "E", "Basta": "B"}
SUIT_COLORS = {
    "Oro":    "#d4af37",
    "Copa":   "#c0392b",
    "Espada": "#2980b9",
    "Basta":  "#27ae60",
}
SUIT_TEXT = {
    "Oro":    "#000000",
    "Copa":   "#ffffff",
    "Espada": "#ffffff",
    "Basta":  "#ffffff",
}

RANKS = list(range(1, 11))
RANK_EMOJI = {
    1: "⚡", 2: "💗", 3: "☘", 4: "🗼", 5: "⭐",
    6: "🐍", 7: "👑", 8: "🌷", 9: "🐘", 10: "💎",
}

CARD_W, CARD_H = 80, 120
BACK_PATH = os.path.join("cards_spanish", "back.png")


def base_weight(rank):
    if rank == 7:
        return 4
    if rank in (1, 10):
        return 2
    return 1


def card_weight(card):
    rank, suit = card
    w = base_weight(rank)
    if suit == "Oro":
        w *= 2
    return w


def make_deck():
    deck = [(r, s) for s in SUITS for r in RANKS]
    random.shuffle(deck)
    return deck


class EscobaApp:
    def __init__(self, root, on_exit=None):
        self.root = root
        self.on_exit = on_exit
        self.root.title("Escoba")
        self.root.geometry("1100x820")

        self.names = ["Вы", "Нанди", "Нарада"]
        self.scores = [0, 0, 0]
        self.hands = [[], [], []]
        self.table = []
        self.deck = []
        self.turn = 0
        self.first_player = random.randrange(3)
        self.phase = "play"
        self.selected_hand = None
        self.selected_table = []
        self.deal_index = 0
        self.max_deals = 4

        self._anim_queue = []
        self._anim_running = False
        self.anim_delay = 450
        self.anim_pause = 250

        self._images = {}
        self._back_img = None

        self._build_ui()
        self.new_game()

    # ---------- UI ----------
    def _build_ui(self):
        top = tk.Frame(self.root, padx=8, pady=6)
        top.pack(fill="x")
        self.info = tk.Label(top, text="", font=("TkDefaultFont", 11, "bold"))
        self.info.pack(side="left")
        self.score_label = tk.Label(top, text="", font=("TkDefaultFont", 11))
        self.score_label.pack(side="right")

        tk.Button(top, text="Новая игра", command=self.new_game).pack(side="right", padx=6)

        main = tk.Frame(self.root)
        main.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        self.canvas = tk.Canvas(main, bg="#1e5c3a", highlightthickness=0)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.canvas.bind("<Button-1>", self.on_click)

        self.side_panel = tk.Frame(main, width=280)
        self.side_panel.pack(side="right", fill="y", padx=(8, 0))
        self.side_panel.pack_propagate(False)

        self.action_label = tk.Label(self.side_panel, text="",
                                     font=("TkDefaultFont", 12, "bold"),
                                     wraplength=270, justify="left")
        self.action_label.pack(anchor="w", pady=(0, 6))

        self.action_buttons = tk.Frame(self.side_panel)
        self.action_buttons.pack(fill="x")

        self.log = tk.Text(self.root, height=6, state="disabled",
                           font=("TkDefaultFont", 9))
        self.log.pack(fill="x", padx=8, pady=(0, 8))

    # ---------- Утилиты ----------
    def log_msg(self, text):
        self.log.config(state="normal")
        self.log.insert("end", text + "\n")
        self.log.see("end")
        self.log.config(state="disabled")

    def update_score(self):
        self.score_label.config(
            text="   |   ".join(f"{self.names[i]}: {self.scores[i]}" for i in range(3))
        )

    def set_actions(self, label, buttons):
        self.action_label.config(text=label)
        for w in self.action_buttons.winfo_children():
            w.destroy()
        for text, cmd in buttons:
            tk.Button(self.action_buttons, text=text, command=cmd,
                      font=("TkDefaultFont", 12, "bold"),
                      padx=10, pady=8, wraplength=260,
                      justify="left", anchor="w").pack(fill="x", pady=2)

    # ---------- Картинки ----------
    def card_image(self, card):
        if card in self._images:
            return self._images[card]
        rank, suit = card
        fname = f"{rank}{SUIT_FILE[suit]}.png"
        path = os.path.join("cards_spanish", fname)
        if not os.path.exists(path):
            self._images[card] = None
            return None
        try:
            img = Image.open(path).convert("RGBA").resize((CARD_W, CARD_H), Image.LANCZOS)
            photo = ImageTk.PhotoImage(img)
            self._images[card] = photo
            return photo
        except Exception:
            self._images[card] = None
            return None

    def back_image(self):
        if self._back_img is not None:
            return self._back_img
        if not os.path.exists(BACK_PATH):
            self._back_img = None
            return None
        try:
            img = Image.open(BACK_PATH).convert("RGBA").resize((CARD_W, CARD_H), Image.LANCZOS)
            self._back_img = ImageTk.PhotoImage(img)
            return self._back_img
        except Exception:
            self._back_img = None
            return None

    def draw_card(self, x, y, card, highlight=False):
        img = self.card_image(card)
        if img is not None:
            self.canvas.create_image(x, y, image=img, anchor="nw")
        else:
            rank, suit = card
            fill = SUIT_COLORS.get(suit, "#f5f5f5")
            text_color = SUIT_TEXT.get(suit, "#000000")
            self.canvas.create_rectangle(x, y, x + CARD_W, y + CARD_H,
                                         fill=fill, outline="#333333", width=2)
            self.canvas.create_text(x + CARD_W // 2, y + CARD_H // 2,
                                    text=RANK_EMOJI[rank], fill=text_color,
                                    font=("TkDefaultFont", 28, "bold"))
            self.canvas.create_text(x + 12, y + 12, text=str(rank),
                                    fill="#000000", font=("TkDefaultFont", 11, "bold"))
        if highlight:
            self.canvas.create_rectangle(x - 2, y - 2,
                                         x + CARD_W + 2, y + CARD_H + 2,
                                         outline="#00e676", width=4)

    def draw_back(self, x, y, w=CARD_W, h=CARD_H):
        img = self.back_image()
        if img is not None:
            self.canvas.create_image(x, y, image=img, anchor="nw")
        else:
            self.canvas.create_rectangle(x, y, x + w, y + h,
                                         fill="#2c3e50", outline="#1a252f", width=1)

    # ---------- Игра ----------
    def new_game(self):
        self.scores = [0, 0, 0]
        self.deal_index = 0
        self.first_player = random.randrange(3)
        self.log.config(state="normal")
        self.log.delete("1.0", "end")
        self.log.config(state="disabled")
        self.log_msg("Новая игра. Escoba.")
        self.deal_round()

    def deal_round(self):
        self.deck = make_deck()
        self.hands = [[], [], []]
        self.table = []
        self.turn = self.first_player
        self.phase = "play"
        self.selected_hand = None
        self.selected_table = []
        self._anim_queue = []
        self._anim_running = False

        for _ in range(4):
            for p in range(3):
                self.hands[p].append(self.deck.pop())
        self.table = [self.deck.pop() for _ in range(4)]

        self.log_msg(f"Раздача {self.deal_index + 1}/{self.max_deals}. "
                     f"Ходит: {self.names[self.first_player]}")
        self.update_score()
        self.draw()
        self.begin_turn()

    def begin_turn(self):
        self.selected_hand = None
        self.selected_table = []

        if all(len(h) == 0 for h in self.hands):
            self.end_round()
            return

        while len(self.hands[self.turn]) == 0:
            self.turn = (self.turn + 1) % 3
        self.info.config(text=f"Ход: {self.names[self.turn]}")
        self.update_score()
        self.draw()

        if self.turn == 0:
            self.player_turn_ui()
        else:
            self.set_actions(f"{self.names[self.turn]} думает…", [])
            self.root.after(self.anim_pause, self.computer_move)

    def player_turn_ui(self):
        for w in self.action_buttons.winfo_children():
            w.destroy()
        self.action_label.config(text="Выберите карту с руки и карты стола (сумма 15):")
        take_enabled = False
        if self.selected_hand is not None and len(self.selected_table) >= 1:
            total = sum(card_weight(self.hands[0][self.selected_hand]) for _ in [0])
            # сумма по рангам!
            total = self.hands[0][self.selected_hand][0] + sum(
                self.table[i][0] for i in self.selected_table)
            if total == 15:
                take_enabled = True
        tk.Button(self.action_buttons, text="🤝 Взять (15)",
                  command=self.player_take, state="normal" if take_enabled else "disabled",
                  font=("TkDefaultFont", 12, "bold")).pack(fill="x", pady=2)
        tk.Button(self.action_buttons, text="🗑 Сбросить (на стол)",
                  command=self.player_discard,
                  state="normal" if self.selected_hand is not None and not self.selected_table else "disabled",
                  font=("TkDefaultFont", 12, "bold")).pack(fill="x", pady=2)

    def on_click(self, event):
        if self.phase != "play" or self.turn != 0:
            return
        if self._anim_running:
            return
        changed = False
        idx = self.card_at(event.x, event.y, self.hands[0], bottom=True)
        if idx is not None:
            self.selected_hand = None if self.selected_hand == idx else idx
            self.selected_table = []
            changed = True
        tidx = self.table_card_at(event.x, event.y)
        if tidx is not None:
            if tidx in self.selected_table:
                self.selected_table.remove(tidx)
                changed = True
            else:
                if self.selected_hand is not None and len(self.selected_table) < 3:
                    self.selected_table.append(tidx)
                    changed = True
        if changed:
            self.draw()
            self.player_turn_ui()

    def card_at(self, x, y, hand, bottom=False, pad=12):
        if not hand:
            return None
        w = max(self.canvas.winfo_width(), 800)
        h = max(self.canvas.winfo_height(), 520)
        n = len(hand)
        total_w = n * (CARD_W + 4)
        x0 = (w - total_w) // 2
        y0 = h - CARD_H - 30
        for k in range(n):
            cx = x0 + k * (CARD_W + 4)
            if cx <= x <= cx + CARD_W and (y0 - pad) <= y <= (y0 + CARD_H):
                return k
        return None

    def table_card_at(self, x, y, pad=12):
        w = max(self.canvas.winfo_width(), 800)
        h = max(self.canvas.winfo_height(), 520)
        n = len(self.table)
        if not n:
            return None
        step = CARD_W + 8
        total_w = n * step - 8
        x0 = (w - total_w) // 2
        y0 = h // 2 - CARD_H // 2
        for k in range(n):
            cx = x0 + k * step
            if cx <= x <= cx + CARD_W and (y0 - pad) <= y <= (y0 + CARD_H):
                return k
        return None

    def player_take(self):
        if self.selected_hand is None or len(self.selected_table) < 1:
            return
        hand_card = self.hands[0][self.selected_hand]
        table_cards = [self.table[i] for i in self.selected_table]
        total = hand_card[0] + sum(c[0] for c in table_cards)
        if total != 15:
            self.log_msg("Сумма не 15")
            return
        self.do_take(0, self.selected_hand, list(self.selected_table))

    def player_discard(self):
        if self.selected_hand is None or self.selected_table:
            return
        self.do_discard(0, self.selected_hand)

    def do_take(self, player, hand_idx, table_indices):
        hand_card = self.hands[player].pop(hand_idx)
        table_indices = sorted(table_indices)
        table_cards = [self.table[i] for i in table_indices]
        for i in reversed(table_indices):
            self.table.pop(i)
        w = card_weight(hand_card) + sum(card_weight(c) for c in table_cards)
        self.scores[player] += w
        cards_str = ", ".join(self.card_str(c) for c in [hand_card] + table_cards)
        self.log_msg(f"{self.names[player]} берёт: {cards_str} (+{w})")
        escoba = (len(self.table) == 0)
        if escoba:
            self.scores[player] += 8
            self.log_msg(f"ESCOBA! +8 очков: {self.names[player]}")
        self.selected_hand = None
        self.selected_table = []
        self.update_score()
        self.draw()
        self.next_turn()

    def do_discard(self, player, hand_idx):
        card = self.hands[player].pop(hand_idx)
        self.table.append(card)
        self.log_msg(f"{self.names[player]} кладёт на стол: {self.card_str(card)}")
        self.selected_hand = None
        self.selected_table = []
        self.draw()
        self.next_turn()

    def next_turn(self):
        if all(len(h) == 0 for h in self.hands):
            if self.deck:
                self.deal_more()
                return
            self.end_round()
            return
        self.turn = (self.turn + 1) % 3
        tries = 0
        while len(self.hands[self.turn]) == 0 and tries < 3:
            self.turn = (self.turn + 1) % 3
            tries += 1
        self.begin_turn()

    def deal_more(self):
        for _ in range(4):
            for p in range(3):
                if self.deck:
                    self.hands[p].append(self.deck.pop())
        self.log_msg("Добор карт из колоды.")
        self.update_score()
        self.draw()
        self.begin_turn()

    def end_round(self):
        if self.table:
            p = self.turn
            w = sum(card_weight(c) for c in self.table)
            self.scores[p] += w
            self.log_msg(f"Остаток стола ({len(self.table)} карт, {w}) уходит {self.names[p]}")
            self.table = []
        self.update_score()
        self.draw()
        self.show_deal_result()

    def show_deal_result(self):
        for w in self.action_buttons.winfo_children():
            w.destroy()
        self.action_label.config(text="Промежуточный счёт:")
        text = tk.Text(self.action_buttons, font=("Courier", 11),
                       width=30, height=5,
                       bg="#0e1220", fg="#cfcfcf",
                       highlightthickness=0, borderwidth=0)
        text.pack(fill="x", pady=4)
        text.insert("end", "Игрок    | Счёт\n")
        text.insert("end", "-" * 26 + "\n")
        for i in range(3):
            text.insert("end", f"{self.names[i]:<8} | {self.scores[i]:>3}\n")
        text.config(state="disabled")

        def after_table():
            self.deal_index += 1
            if self.deal_index >= self.max_deals:
                self.finish_game()
                return
            self.first_player = (self.first_player + 1) % 3
            self.root.after(600, self.deal_round)

        tk.Button(self.action_buttons, text="OK", command=after_table,
                  font=("TkDefaultFont", 12, "bold")).pack(fill="x", pady=(4, 0))

    def finish_game(self):
        self.phase = "over"
        best = max(self.scores)
        winners = [self.names[i] for i in range(3) if self.scores[i] == best]
        msg = "Игра окончена!\n" + "\n".join(
            f"{self.names[i]}: {self.scores[i]}" for i in range(3)
        ) + f"\n\nПобедитель: {', '.join(winners)}"
        messagebox.showinfo("Escoba", msg)
        self.set_actions("", [("Новая игра", self.new_game)])

    # ---------- Анимация компьютера ----------
    def _schedule_steps(self, steps, delay=None):
        if delay is None:
            delay = self.anim_delay
        self._anim_queue = list(steps)
        self._anim_running = True
        self.root.after(self.anim_pause, lambda: self._run_next_step(delay))

    def _run_next_step(self, delay):
        if not self._anim_queue:
            self._anim_running = False
            return
        step = self._anim_queue.pop(0)
        step()
        self.draw()
        if self._anim_queue:
            self.root.after(delay, lambda: self._run_next_step(delay))
        else:
            self._anim_running = False

    def computer_move(self):
        if self.phase != "play":
            return
        p = self.turn
        hand = self.hands[p]
        if not hand:
            self.next_turn()
            return

        # ищем взятие (сумма = 15)
        best = None
        best_w = -1
        for hi, hc in enumerate(hand):
            # все подмножества стола
            n = len(self.table)
            for mask in range(1, 1 << n):
                subset = [i for i in range(n) if mask & (1 << i)]
                total = hc[0] + sum(self.table[i][0] for i in subset)
                if total == 15:
                    w = card_weight(hc) + sum(card_weight(self.table[i]) for i in subset)
                    if w > best_w:
                        best_w = w
                        best = (hi, subset)
        if best is not None:
            hi, subset = best
            hand_card = hand[hi]
            table_cards = [self.table[i] for i in subset]

            def step_show():
                hand.pop(hi)
                self.table.append(hand_card)
                self.selected_table = [len(self.table) - 1]

            def step_select():
                self.selected_table = list(subset) + [len(self.table) - 1]

            def step_take():
                for idx in sorted(list(subset) + [len(self.table) - 1], reverse=True):
                    self.table.pop(idx)
                w = card_weight(hand_card) + sum(card_weight(c) for c in table_cards)
                self.scores[p] += w
                self.log_msg(f"{self.names[p]} берёт: "
                             f"{', '.join(self.card_str(c) for c in [hand_card] + table_cards)} "
                             f"(+{w})")
                if not self.table:
                    self.scores[p] += 8
                    self.log_msg(f"ESCOBA! +8 очков: {self.names[p]}")
                self.selected_table = []
                self.update_score()
                self.next_turn()

            self._schedule_steps([step_show, step_select, step_take])
        else:
            hi = random.randrange(len(hand))
            card = hand[hi]

            def step_show():
                hand.pop(hi)
                self.table.append(card)
                self.selected_table = [len(self.table) - 1]

            def step_discard():
                self.selected_table = []
                self.log_msg(f"{self.names[p]} кладёт на стол: {self.card_str(card)}")
                self.next_turn()

            self._schedule_steps([step_show, step_discard])

    # ---------- Отрисовка ----------
    def card_str(self, card):
        rank, suit = card
        return f"{rank}{SUIT_FILE[suit]}"

    def draw(self):
        self.canvas.delete("all")
        w = max(self.canvas.winfo_width(), 800)
        h = max(self.canvas.winfo_height(), 520)

        self.canvas.create_text(w // 2, 20, text=f"{self.names[1]} (карт: {len(self.hands[1])})",
                                fill="white", font=("TkDefaultFont", 10, "bold"))
        self.canvas.create_text(20, h // 2, text=f"{self.names[2]} ({len(self.hands[2])})",
                                fill="white", font=("TkDefaultFont", 10, "bold"), angle=90)
        self.canvas.create_text(w // 2, h - 20, text=f"{self.names[0]} (карт: {len(self.hands[0])})",
                                fill="white", font=("TkDefaultFont", 10, "bold"))

        n = len(self.table)
        if n:
            step = CARD_W + 8
            total_w = n * step - 8
            x0 = (w - total_w) // 2
            y0 = h // 2 - CARD_H // 2
            for k, card in enumerate(self.table):
                self.draw_card(x0 + k * step, y0, card,
                               highlight=(k in self.selected_table))

        for p, (px, py, horiz) in {
            1: (w // 2 - len(self.hands[1]) * 12, 40, True),
            2: (50, h // 2 - len(self.hands[2]) * 10, False),
        }.items():
            cnt = len(self.hands[p])
            for k in range(cnt):
                if horiz:
                    self.draw_back(px + k * 24, py, 20, 30)
                else:
                    self.draw_back(px, py + k * 20, 30, 20)

        hand = self.hands[0]
        n = len(hand)
        if n:
            total_w = n * (CARD_W + 4)
            x0 = (w - total_w) // 2
            y0 = h - CARD_H - 30
            for k, card in enumerate(hand):
                cx = x0 + k * (CARD_W + 4)
                self.draw_card(cx, y0, card,
                               highlight=(self.selected_hand == k))


if __name__ == "__main__":
    root = tk.Tk()
    root.geometry("1100x820")
    app = EscobaApp(root)
    root.mainloop()