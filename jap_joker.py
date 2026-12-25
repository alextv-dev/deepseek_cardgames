import tkinter as tk
from tkinter import messagebox
import random

import cards
from cards import CARD_W, CARD_H

SUITS = ["♠", "♥", "♦", "♣"]
RED = {"♥", "♦"}
RANKS = ["6", "7", "8", "9", "10", "J", "Q", "K", "A"]
RANK_VALUE = {r: i for i, r in enumerate(RANKS)}
SUIT_FILE = {"♠": "S", "♥": "H", "♦": "D", "♣": "C"}

# 36 карт: 6♣ и 6♠ убраны, добавлены 2 джокера
DECK_RANKS = ["6", "7", "8", "9", "10", "J", "Q", "K", "A"]
EXCLUDED = {("6", "♣"), ("6", "♠")}


def make_deck():
    deck = []
    for s in SUITS:
        for r in DECK_RANKS:
            if (r, s) in EXCLUDED:
                continue
            deck.append((r, s))
    deck.append(("JOKER", "black"))
    deck.append(("JOKER", "red"))
    random.shuffle(deck)
    return deck


def is_joker(card):
    return card[0] == "JOKER"


def card_str(card):
    r, s = card
    if r == "JOKER":
        return "Джокер"
    return f"{r}{s}"


class JokerApp:
    def __init__(self, root, on_exit=None):
        self.root = root
        self.on_exit = on_exit
        self.root.title("Японский джокер")

        self.target = 11
        self.scores = [0, 0]
        self.names = ["Вы", "Тануки"]

        self.hands = [[], []]
        self.stacks = [[], []]   # у каждого 5 стопок: список [верх, низ] или [верх] / []
        self.trump = None        # масть или None ("Без козыря")
        self.first_player = random.randrange(2)
        self.dealer = 0          # сдающий (для раздачи, не критично)
        self.leader = None       # кто ходит первым в текущей взятке
        self.turn = None
        self.first_trick = True
        self.table = []          # карты текущей взятки: [(player, card), ...]
        self.trick_no = 0
        self.tricks = []         # (winner, [cards])
        self.phase = "idle"      # idle / trump / play / over

        self.selected_stack = None   # (player, stack_idx)
        self.selected_hand = None

        self._build_ui()
        self.new_deal()

    # ---------- UI ----------
    def _build_ui(self):
        top = tk.Frame(self.root, padx=8, pady=6)
        top.pack(fill="x")
        self.info = tk.Label(top, text="", font=("TkDefaultFont", 11, "bold"))
        self.info.pack(side="left")

        self.score_label = tk.Label(top, text="", font=("TkDefaultFont", 11))
        self.score_label.pack(side="right")

        tk.Label(top, text="Цель:", font=("TkDefaultFont", 10)).pack(side="right", padx=(8, 2))
        self.target_var = tk.StringVar(value=str(self.target))
        tk.Entry(top, textvariable=self.target_var, width=4).pack(side="right")
        tk.Button(top, text="Применить", command=self.apply_target).pack(side="right", padx=4)

        tk.Button(top, text="Меню", command=self.exit_to_menu).pack(side="right", padx=4)

        self.canvas = tk.Canvas(self.root, bg="#1e5c3a", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        self.canvas.bind("<Button-1>", self.on_click)

        self.action_label = tk.Label(self.root, text="", fg="#333333")
        self.action_label.pack(anchor="w", padx=8)
        self.action_buttons = tk.Frame(self.root)
        self.action_buttons.pack(fill="x", padx=8, pady=(0, 4))

        self.log = tk.Text(self.root, height=5, state="disabled",
                           font=("TkDefaultFont", 9))
        self.log.pack(fill="x", padx=8, pady=(0, 8))

    def log_msg(self, text):
        self.log.config(state="normal")
        self.log.insert("end", text + "\n")
        self.log.see("end")
        self.log.config(state="disabled")

    def update_score(self):
        self.score_label.config(
            text=f"Вы: {self.scores[0]}   |   Тануки: {self.scores[1]}   "
                 f"(цель {self.target})"
        )

    def set_actions(self, label, buttons):
        self.action_label.config(text=label)
        for w in self.action_buttons.winfo_children():
            w.destroy()
        for text, cmd in buttons:
            tk.Button(self.action_buttons, text=text, command=cmd,
                      font=("TkDefaultFont", 11), padx=8, pady=4).pack(side="left", padx=2)

    def exit_to_menu(self):
        if self.on_exit:
            self.on_exit()

    def apply_target(self):
        try:
            t = int(self.target_var.get())
            if t < 1:
                raise ValueError
            self.target = t
            self.update_score()
            self.log_msg(f"Цель: {t}")
        except ValueError:
            self.log_msg("Цель: введите целое число")

    # ---------- Сдача ----------
    def new_deal(self):
        deck = make_deck()
        self.hands = [[], []]
        self.stacks = [[], []]
        self.table = []
        self.tricks = []
        self.trick_no = 0
        self.trump = None
        self.first_trick = True

        # первому ходящему — 4 карты, выбор козыря
        fp = self.first_player
        self.hands[fp] = [deck.pop() for _ in range(4)]
        self.remaining_deck = deck
        self.phase = "trump"
        self.leader = fp
        self.turn = fp

        self.draw()
        self.update_score()

        if fp == 0:
            self.set_actions("Выберите козырь:", [
                ("♠", lambda s="♠": self.choose_trump(s)),
                ("♥", lambda s="♥": self.choose_trump(s)),
                ("♦", lambda s="♦": self.choose_trump(s)),
                ("♣", lambda s="♣": self.choose_trump(s)),
                ("Без козыря", lambda: self.choose_trump(None)),
            ])
        else:
            # Тануки выбирает козырь — случайно (или по большинству масти)
            counts = {s: sum(1 for c in self.hands[fp] if c[1] == s) for s in SUITS}
            suit = max(SUITS, key=lambda s: counts[s])
            self.set_actions("Тануки выбирает козырь…", [])
            self.root.after(500, lambda: self.choose_trump(suit))

    def choose_trump(self, suit):
        self.trump = suit
        self.log_msg(f"Козырь: {suit if suit else 'Без козыря'}")
        self.set_actions("", [])

        # додаём всем до 8 на руки, 5 стопок по 2 на стол
        fp = self.first_player
        while len(self.hands[fp]) < 8:
            self.hands[fp].append(self.remaining_deck.pop())
        other = 1 - fp
        self.hands[other] = [self.remaining_deck.pop() for _ in range(8)]

        for p in (0, 1):
            for _ in range(5):
                top = self.remaining_deck.pop()
                bottom = self.remaining_deck.pop()
                self.stacks[p].append([top, bottom])  # [верх, низ]

        self.phase = "play"
        self.leader = fp
        self.turn = fp
        self.first_trick = True
        self.draw()
        self.step_play()

    # ---------- Ход ----------
    def step_play(self):
        if self.trick_no == 18:
            self.finish_deal()
            return
        if self.turn == 0:
            self.set_actions("Ваш ход", [])
            self.draw()
        else:
            self.set_actions("Ходит Тануки…", [])
            self.root.after(400, self.computer_move)

    def legal_cards(self, player):
        """Список (source, idx, card): source 'hand' или ('stack', i)."""
        cards_list = []
        for i, c in enumerate(self.hands[player]):
            cards_list.append(("hand", i, c))
        for si, st in enumerate(self.stacks[player]):
            if st:
                cards_list.append((("stack", si), 0, st[0]))
        return cards_list

    def is_first_trick_hand_only(self, player):
        return self.first_trick and self.trick_no == 0

    def playable(self, player):
        """Легальные карты с учётом масти/козыря/джокера и первого хода."""
        all_cards = self.legal_cards(player)
        if self.is_first_trick_hand_only(player):
            all_cards = [x for x in all_cards if x[0] == "hand"]
        if not self.table:
            return all_cards
        lead_suit = self.table[0][1][1]
        lead_joker = is_joker(self.table[0][1])
        # если ход был джокером — особые правила (требование масти)
        # для простоты: если в столе джокер, отвечающий может играть что угодно
        # (детали требования масти — в play_card)
        in_suit = [x for x in all_cards if x[2][1] == lead_suit and not is_joker(x[2])]
        if lead_joker:
            return all_cards
        if in_suit:
            return in_suit
        if self.trump is not None:
            trumps = [x for x in all_cards if x[2][1] == self.trump]
            if trumps:
                return trumps
        return all_cards

    def on_click(self, event):
        if self.phase != "play" or self.turn != 0 or self.table:
            return
        # клик по руке
        idx = self.hand_card_at(event.x, event.y)
        if idx is not None:
            self.selected_hand = idx
            self.selected_stack = None
            self.draw()
            return
        # клик по стопке
        si = self.stack_card_at(event.x, event.y, 0)
        if si is not None:
            self.selected_stack = si
            self.selected_hand = None
            self.draw()
            return

    def hand_card_at(self, x, y):
        # рука игрока внизу
        w = max(self.canvas.winfo_width(), 800)
        h = max(self.canvas.winfo_height(), 520)
        n = len(self.hands[0])
        if n == 0:
            return None
        step = min(CARD_W - 20, (w - 40 - CARD_W) / max(1, n - 1)) if n > 1 else 0
        total = CARD_W + (n - 1) * step
        x0 = (w - total) // 2
        y0 = h - CARD_H - 30
        for k in range(n):
            cx = x0 + k * step
            if cx <= x <= cx + CARD_W and y0 <= y <= y0 + CARD_H:
                return k
        return None

    def stack_card_at(self, x, y, player):
        # стопки игрока — в ряд над рукой
        w = max(self.canvas.winfo_width(), 800)
        h = max(self.canvas.winfo_height(), 520)
        n = len(self.stacks[player])
        if n == 0:
            return None
        step = CARD_W + 20
        total = n * step - 20
        x0 = (w - total) // 2
        y0 = h - CARD_H - 30 - 140
        for k in range(n):
            cx = x0 + k * step
            if cx <= x <= cx + CARD_W and y0 <= y <= y0 + CARD_H:
                return k
        return None

    def play_card(self, player, source, card):
        if source == "hand":
            self.hands[player].remove(card)
        else:
            si = source[1]
            self.stacks[player][si].pop(0)  # убираем верх
        self.table.append((player, card))
        self.draw()

        if len(self.table) == 2:
            winner = self.trick_winner()
            cards_list = [c for _, c in self.table]
            self.tricks.append((winner, cards_list))
            self.log_msg(f"Взятка {self.trick_no + 1}: {self.names[winner]} "
                         f"({', '.join(card_str(c) for c in cards_list)})")
            self.trick_no += 1
            self.table = []
            self.first_trick = False
            self.turn = winner
            self.leader = winner
            self.draw()
            self.step_play()
        else:
            self.turn = 1 - self.turn
            self.step_play()

    def trick_winner(self):
        p0, c0 = self.table[0]
        p1, c1 = self.table[1]
        if is_joker(c0) and is_joker(c1):
            return p1
        if is_joker(c0):
            return p0
        if is_joker(c1):
            return p1
        lead_suit = c0[1]
        def key(card):
            r, s = card
            is_trump = (self.trump is not None and s == self.trump)
            return (2 if is_trump else 1, RANK_VALUE[r]) if s == lead_suit or is_trump else (0, RANK_VALUE[r])
        if key(c1) > key(c0):
            return p1
        return p0

    def computer_move(self):
        p = self.turn
        options = self.playable(p)
        if not options:
            options = self.legal_cards(p)
        # простая эвристика: если ведём — младшая; если отвечаем — минимально бьющая
        if not self.table:
            # ведём: младшая
            choice = min(options, key=lambda x: RANK_VALUE[x[2][0]] if not is_joker(x[2]) else 100)
        else:
            # отвечаем: пытаемся побить минимальной
            best = None
            for opt in options:
                src, idx, card = opt
                if self._beats(card, self.table[0][1]):
                    if best is None or RANK_VALUE[card[0]] < RANK_VALUE[best[2][0]]:
                        best = opt
            choice = best if best else min(options, key=lambda x: RANK_VALUE[x[2][0]] if not is_joker(x[2]) else 100)
        self.play_card(p, choice[0], choice[2])

    def _beats(self, card, lead):
        if is_joker(card):
            return True
        if is_joker(lead):
            return False
        r, s = card
        lr, ls = lead
        if s == ls:
            return RANK_VALUE[r] > RANK_VALUE[lr]
        if self.trump is not None and s == self.trump:
            return True
        return False

    # ---------- Подсчёт ----------
    def finish_deal(self):
        counts = [0, 0]
        for w, _ in self.tricks:
            counts[w] += 1
        delta = [0, 0]
        if counts[0] > 9:
            delta[0] = counts[0] - 9
        elif counts[1] > 9:
            delta[1] = counts[1] - 9
        for i in range(2):
            self.scores[i] += delta[i]
        self.log_msg(f"Итог сдачи: Вы {delta[0]:+d}, Тануки {delta[1]:+d}")
        self.update_score()
        self.draw()

        if max(self.scores) >= self.target:
            self.finish_game()
            return
        # следующий первым ходит другой
        self.first_player = 1 - self.first_player
        self.root.after(800, self.new_deal)

    def finish_game(self):
        self.phase = "over"
        winner = 0 if self.scores[0] > self.scores[1] else 1
        msg = "Игра окончена!\n" + f"Вы: {self.scores[0]}\nТануки: {self.scores[1]}\n\n" \
              f"Победитель: {self.names[winner]}"
        messagebox.showinfo("Японский джокер", msg)
        self.set_actions("", [("Новая игра", self.restart)])

    def restart(self):
        self.scores = [0, 0]
        self.first_player = random.randrange(2)
        self.log.config(state="normal")
        self.log.delete("1.0", "end")
        self.log.config(state="disabled")
        self.new_deal()

    # ---------- Отрисовка ----------
    def draw(self):
        self.canvas.delete("all")
        w = max(self.canvas.winfo_width(), 800)
        h = max(self.canvas.winfo_height(), 520)

        self.canvas.create_text(w // 2, 20, text=self.names[1], fill="white",
                                font=("TkDefaultFont", 11, "bold"))
        self.canvas.create_text(w // 2, h - 20, text=self.names[0], fill="white",
                                font=("TkDefaultFont", 11, "bold"))

        if self.trump is not None:
            self.canvas.create_text(10, 10, text=f"Козырь: {self.trump}",
                                    fill="#ffe082", anchor="nw",
                                    font=("TkDefaultFont", 11, "bold"))
        elif self.phase == "play":
            self.canvas.create_text(10, 10, text="Козырь: нет",
                                    fill="#ffe082", anchor="nw",
                                    font=("TkDefaultFont", 11, "bold"))

        # стол
        if self.table:
            for i, (p, card) in enumerate(self.table):
                x = w // 2 - CARD_W // 2 + (i - 0.5) * (CARD_W + 10)
                y = h // 2 - CARD_H // 2
                cards.draw_card(self.canvas, x, y, card[0], SUIT_FILE.get(card[1], card[1]),
                                CARD_W, CARD_H)

        # стопки игрока 0 (в ряд над рукой)
        n = len(self.stacks[0])
        if n:
            step = CARD_W + 20
            total = n * step - 20
            x0 = (w - total) // 2
            y0 = h - CARD_H - 30 - 140
            for k, st in enumerate(self.stacks[0]):
                if st:
                    top = st[0]
                    cards.draw_card(self.canvas, x0 + k * step, y0,
                                    top[0], SUIT_FILE.get(top[1], top[1]),
                                    CARD_W, CARD_H,
                                    highlight=(self.selected_stack == k))
                    if len(st) > 1:
                        cards.draw_back(self.canvas, x0 + k * step + 4, y0 + 6,
                                        CARD_W, CARD_H)

        # рука игрока
        hand = self.hands[0]
        nn = len(hand)
        if nn:
            step = min(CARD_W - 20, (w - 40 - CARD_W) / max(1, nn - 1)) if nn > 1 else 0
            total = CARD_W + (nn - 1) * step
            x0 = (w - total) // 2
            y0 = h - CARD_H - 30
            for k, card in enumerate(hand):
                cards.draw_card(self.canvas, x0 + k * step, y0,
                                card[0], SUIT_FILE.get(card[1], card[1]),
                                CARD_W, CARD_H,
                                highlight=(self.selected_hand == k))

        # стопки Тануки (рубашки) — сверху
        for k, st in enumerate(self.stacks[1]):
            if st:
                x0 = w // 2 - (5 * (CARD_W // 2 + 6)) // 2 + k * (CARD_W // 2 + 6)
                cards.draw_back(self.canvas, x0, 40, CARD_W // 2, CARD_H // 2)

        # рука Тануки (рубашки)
        for k in range(len(self.hands[1])):
            x0 = w // 2 - (len(self.hands[1]) * (CARD_W // 3)) // 2 + k * (CARD_W // 3)
            cards.draw_back(self.canvas, x0, 100, CARD_W // 2, CARD_H // 2)


if __name__ == "__main__":
    root = tk.Tk()
    root.geometry("1100x820")
    app = JokerApp(root)
    root.mainloop()