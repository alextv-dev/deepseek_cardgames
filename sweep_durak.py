import tkinter as tk
from tkinter import messagebox
import random
from itertools import combinations

import cards
from cards import CARD_W, CARD_H

RANKS = ['6', '7', '8', '9', '10', 'J', 'Q', 'K', 'A']
SUITS = ['S', 'H', 'D', 'C']
SUIT_SYM = {'S': '♠', 'H': '♥', 'D': '♦', 'C': '♣'}
RANK_ORDER = {r: i for i, r in enumerate(RANKS)}

CANVAS_W = 900
CANVAS_H = 600
TABLE_Y = 230
HAND_Y = 460
BG = '#1a4d2e'
SELECTED = '#00e676'

NAMES = ["Вы", "Нанди", "Триджата", "Нарада"]


def card_weight(card):
    rank, suit = card
    if rank == 'JOKER':
        return 1
    if rank == 'K' and suit == 'H':
        return 8
    if rank == 'K':
        return 4
    if rank == 'Q' and suit == 'S':
        return 4
    if rank == 'Q':
        return 2
    if suit == 'H':
        return 2
    return 1


def is_joker(card):
    return card[0] == 'JOKER'


def is_valid_combination(cards_list):
    if len(cards_list) < 3:
        return False
    jokers = [c for c in cards_list if is_joker(c)]
    if len(jokers) > 1:
        return False
    non_jokers = [c for c in cards_list if not is_joker(c)]
    if len(non_jokers) == 0:
        return False

    ranks = set(c[0] for c in non_jokers)
    if len(ranks) == 1:
        return True

    if len(jokers) == 0:
        vals = sorted(RANK_ORDER[c[0]] for c in non_jokers)
        if len(set(vals)) == len(vals) and vals[-1] - vals[0] == len(vals) - 1:
            return True
    else:
        vals = sorted(RANK_ORDER[c[0]] for c in non_jokers)
        if len(set(vals)) == len(vals):
            span = vals[-1] - vals[0]
            if span == len(vals) or span == len(vals) - 1:
                return True

    if len(cards_list) >= 4:
        suits = set(c[1] for c in non_jokers)
        if len(suits) == 1:
            if len(jokers) == 1:
                return True
            if any(c[0] == 'A' for c in non_jokers):
                return True

    return False


def make_deck():
    deck = []
    for s in SUITS:
        for r in RANKS:
            deck.append((r, s))
    deck.extend([('JOKER', 'red'), ('JOKER', 'red'),
                 ('JOKER', 'black'), ('JOKER', 'black')])
    random.shuffle(deck)
    return deck


class SweepDurakApp:
    def __init__(self, root, on_exit=None):
        self.root = root
        self.on_exit = on_exit
        self.root.title("Sweep Durak")
        self.scores = [0, 0, 0, 0]
        self.hands = [[], [], [], []]
        self.table = []
        self.reserve = []
        self.turn = 0
        self.phase = "play"
        self.deal_stage = 1
        self.last_take_player = None
        self.selected_hand = None
        self.selected_table = []
        self._build_ui()
        self.new_game()

    def _build_ui(self):
        top = tk.Frame(self.root, padx=8, pady=6)
        top.pack(fill="x")
        self.info = tk.Label(top, text="", font=("TkDefaultFont", 12, "bold"))
        self.info.pack(side="left")
        self.score_label = tk.Label(top, text="", font=("TkDefaultFont", 11))
        self.score_label.pack(side="right")
        tk.Button(top, text="Новая игра", command=self.new_game).pack(side="right", padx=6)
        tk.Button(top, text="Справка", command=self.show_help).pack(side="right", padx=6)
        tk.Button(top, text="Меню", command=self.exit_to_menu).pack(side="right", padx=6)

        self.canvas = tk.Canvas(self.root, width=CANVAS_W, height=CANVAS_H,
                                bg=BG, highlightthickness=0)
        self.canvas.pack(padx=8, pady=4)
        self.canvas.bind("<Button-1>", self.on_click)

        mid = tk.Frame(self.root, padx=8, pady=4)
        mid.pack(fill="x")
        self.action_label = tk.Label(mid, text="", fg="#333")
        self.action_label.pack(side="left")
        self.btn_take = tk.Button(mid, text="Взять", command=self.player_take, state="disabled")
        self.btn_take.pack(side="right", padx=2)
        self.btn_discard = tk.Button(mid, text="Сбросить", command=self.player_discard, state="disabled")
        self.btn_discard.pack(side="right", padx=2)

        self.log = tk.Text(self.root, height=5, state="disabled", font=("TkDefaultFont", 9))
        self.log.pack(fill="x", padx=8, pady=(0, 8))

    def exit_to_menu(self):
        if self.on_exit:
            self.on_exit()

    def show_help(self):
        messagebox.showinfo(
            "Справка",
            "Цель — набрать больше очков, чем соперники.\n\n"
            "Ход: взять комбинацию (3+ карт, ровно 1 с руки) или сбросить карту.\n"
            "Комбинация: одинаковые достоинства, подряд (без переходов), "
            "или 4+ одной масти с тузом.\n"
            "Джокер заменяет любую карту (не более 1 в комбинации).\n"
            "Если взять нечего — обязательный сброс.\n"
            "Веса: К♥=8, другие короли=4, Q♠=4, другие дамы=2, "
            "червы (кроме К♥)=2, остальные=1."
        )

    def log_msg(self, text):
        self.log.config(state="normal")
        self.log.insert("end", text + "\n")
        self.log.see("end")
        self.log.config(state="disabled")

    def update_score(self):
        self.score_label.config(
            text="   |   ".join(f"{NAMES[i]}: {self.scores[i]}" for i in range(4))
        )

    def new_game(self):
        self.scores = [0, 0, 0, 0]
        self.hands = [[], [], [], []]
        self.table = []
        self.reserve = []
        self.turn = 0
        self.phase = "play"
        self.deal_stage = 1
        self.last_take_player = None
        self.selected_hand = None
        self.selected_table = []

        deck = make_deck()
        for _ in range(4):
            for p in range(4):
                self.hands[p].append(deck.pop())
        self.table = [deck.pop() for _ in range(4)]
        self.reserve = deck[:]

        self.log.config(state="normal")
        self.log.delete("1.0", "end")
        self.log.config(state="disabled")
        self.log_msg("Новая игра. Этап 1: по 4 карты, 4 на стол.")

        self.update_score()
        self.draw()
        self.update_player_ui()

    def table_positions(self):
        n = len(self.table)
        if n == 0:
            return []
        step = min(CARD_W + 6, (CANVAS_W - 40 - CARD_W) / max(1, n - 1)) if n > 1 else 0
        total = CARD_W + (n - 1) * step
        x_start = (CANVAS_W - total) / 2
        return [(x_start + i * step, TABLE_Y) for i in range(n)]

    def hand_positions(self):
        n = len(self.hands[0])
        if n == 0:
            return []
        step = min(CARD_W + 6, (CANVAS_W - 40 - CARD_W) / max(1, n - 1)) if n > 1 else 0
        total = CARD_W + (n - 1) * step
        x_start = (CANVAS_W - total) / 2
        return [(x_start + i * step, HAND_Y) for i in range(n)]

    def draw_card(self, x, y, card, highlight=False):
        rank, suit = card
        cards.draw_card(self.canvas, x, y, rank, suit, CARD_W, CARD_H,
                        highlight=highlight)

    def draw(self):
        self.canvas.delete("all")

        self.canvas.create_text(CANVAS_W // 2, 15,
                                text=f"{NAMES[2]} ({len(self.hands[2])})",
                                fill="white", font=("TkDefaultFont", 11, "bold"))
        self.canvas.create_text(10, 100,
                                text=f"{NAMES[1]}\n({len(self.hands[1])})",
                                fill="white", font=("TkDefaultFont", 11, "bold"),
                                anchor="nw")
        self.canvas.create_text(CANVAS_W - 10, 100,
                                text=f"{NAMES[3]}\n({len(self.hands[3])})",
                                fill="white", font=("TkDefaultFont", 11, "bold"),
                                anchor="ne")
        self.canvas.create_text(CANVAS_W // 2, CANVAS_H - 15,
                                text=f"{NAMES[0]} ({len(self.hands[0])})",
                                fill="white", font=("TkDefaultFont", 11, "bold"))
        self.canvas.create_text(10, 10,
                                text=f"Резерв: {len(self.reserve)}",
                                fill="white", anchor="nw",
                                font=("TkDefaultFont", 9))
        self.canvas.create_text(CANVAS_W - 10, 10,
                                text=f"Этап: {self.deal_stage}",
                                fill="white", anchor="ne",
                                font=("TkDefaultFont", 9))

        for i, (x, y) in enumerate(self.table_positions()):
            self.draw_card(x, y, self.table[i], highlight=(i in self.selected_table))

        for i, (x, y) in enumerate(self.hand_positions()):
            self.draw_card(x, y, self.hands[0][i], highlight=(i == self.selected_hand))

    def card_str(self, card):
        rank, suit = card
        if rank == 'JOKER':
            return f"Джокер({suit})"
        return f"{rank}{SUIT_SYM[suit]}"

    def has_valid_take(self, player):
        hand = self.hands[player]
        if not hand or len(self.table) < 2:
            return False
        for hc in hand:
            for k in range(2, len(self.table) + 1):
                for subset in combinations(range(len(self.table)), k):
                    combo = [hc] + [self.table[i] for i in subset]
                    if is_valid_combination(combo):
                        return True
        return False

    def find_best_combo(self, player):
        hand = self.hands[player]
        if not hand or len(self.table) < 2:
            return None
        best = None
        best_w = -1
        for hi, hc in enumerate(hand):
            for k in range(2, len(self.table) + 1):
                for subset in combinations(range(len(self.table)), k):
                    combo = [hc] + [self.table[i] for i in subset]
                    if is_valid_combination(combo):
                        w = sum(card_weight(c) for c in combo)
                        if w > best_w:
                            best_w = w
                            best = (hi, list(subset))
        return best

    def on_click(self, event):
        if self.phase != "play" or self.turn != 0:
            return
        hi = self.hand_card_at(event.x, event.y)
        if hi is not None:
            if self.selected_hand == hi:
                self.selected_hand = None
            else:
                self.selected_hand = hi
                self.selected_table = []
            self.draw()
            self.update_player_ui()
            return
        ti = self.table_card_at(event.x, event.y)
        if ti is not None:
            if self.selected_hand is None:
                return
            if ti in self.selected_table:
                self.selected_table.remove(ti)
            else:
                self.selected_table.append(ti)
            self.draw()
            self.update_player_ui()
            return

    def hand_card_at(self, x, y):
        positions = self.hand_positions()
        for i in range(len(positions) - 1, -1, -1):
            px, py = positions[i]
            if px <= x <= px + CARD_W and py <= y <= py + CARD_H:
                return i
        return None

    def table_card_at(self, x, y):
        positions = self.table_positions()
        for i in range(len(positions) - 1, -1, -1):
            px, py = positions[i]
            if px <= x <= px + CARD_W and py <= y <= py + CARD_H:
                return i
        return None

    def update_player_ui(self):
        self.info.config(text=f"Ход: {NAMES[self.turn]}")
        if self.phase != "play":
            self.action_label.config(text="")
            self.btn_take.config(state="disabled")
            self.btn_discard.config(state="disabled")
            return
        if self.turn != 0:
            self.action_label.config(text=f"Ход: {NAMES[self.turn]}")
            self.btn_take.config(state="disabled")
            self.btn_discard.config(state="disabled")
            return

        has_take = self.has_valid_take(0)
        if has_take:
            self.action_label.config(
                text="Выберите 1 карту из руки и 2+ со стола, затем «Взять»."
            )
        else:
            self.action_label.config(text="Взять нечего. Выберите карту для сброса.")

        take_enabled = False
        if self.selected_hand is not None and len(self.selected_table) >= 2:
            combo = [self.hands[0][self.selected_hand]] + \
                    [self.table[i] for i in self.selected_table]
            if is_valid_combination(combo):
                take_enabled = True
        self.btn_take.config(state="normal" if take_enabled else "disabled")

        discard_enabled = self.selected_hand is not None and len(self.selected_table) == 0
        self.btn_discard.config(state="normal" if discard_enabled else "disabled")

    def player_take(self):
        if self.selected_hand is None or len(self.selected_table) < 2:
            return
        combo = [self.hands[0][self.selected_hand]] + \
                [self.table[i] for i in self.selected_table]
        if not is_valid_combination(combo):
            self.log_msg("Неверная комбинация")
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
        self.last_take_player = player
        cards_str = ", ".join(self.card_str(c) for c in [hand_card] + table_cards)
        self.log_msg(f"{NAMES[player]} берёт: {cards_str} (+{w})")
        self.selected_hand = None
        self.selected_table = []
        self.update_score()
        self.draw()
        self.next_turn()

    def do_discard(self, player, hand_idx):
        card = self.hands[player].pop(hand_idx)
        self.table.append(card)
        self.log_msg(f"{NAMES[player]} сбрасывает: {self.card_str(card)}")
        self.selected_hand = None
        self.selected_table = []
        self.draw()
        self.next_turn()

    def next_turn(self):
        if all(len(h) == 0 for h in self.hands):
            if self.deal_stage == 1 and self.reserve:
                self.deal_stage2()
                return
            else:
                self.end_game()
                return
        self.turn = (self.turn + 1) % 4
        tries = 0
        while len(self.hands[self.turn]) == 0 and tries < 4:
            self.turn = (self.turn + 1) % 4
            tries += 1
        self.update_player_ui()
        if self.turn != 0:
            self.root.after(500, self.computer_turn)

    def deal_stage2(self):
        self.deal_stage = 2
        for _ in range(5):
            for p in range(4):
                if self.reserve:
                    self.hands[p].append(self.reserve.pop())
        self.log_msg("Этап 2: по 5 карт из резерва.")
        self.update_score()
        self.draw()
        self.turn = 0
        self.update_player_ui()

    def end_game(self):
        self.phase = "over"
        if self.table and self.last_take_player is not None:
            w = sum(card_weight(c) for c in self.table)
            self.scores[self.last_take_player] += w
            self.log_msg(f"Остаток стола ({len(self.table)} карт, {w}) уходит "
                         f"{NAMES[self.last_take_player]}")
        self.table = []
        self.draw()
        best = max(self.scores)
        winners = [NAMES[i] for i in range(4) if self.scores[i] == best]
        msg = "Игра окончена!\n" + "\n".join(
            f"{NAMES[i]}: {self.scores[i]}" for i in range(4)
        ) + f"\n\nПобедитель: {', '.join(winners)}"
        messagebox.showinfo("Итог", msg)
        self.update_player_ui()

    def computer_turn(self):
        if self.phase != "play":
            return
        p = self.turn
        if p == 0:
            return
        if len(self.hands[p]) == 0:
            self.next_turn()
            return
        combo = self.find_best_combo(p)
        if combo:
            hi, ti = combo
            self.do_take(p, hi, ti)
        else:
            hand = self.hands[p]
            hi = min(range(len(hand)), key=lambda i: card_weight(hand[i]))
            self.do_discard(p, hi)


if __name__ == "__main__":
    root = tk.Tk()
    root.geometry("1100x820")
    app = SweepDurakApp(root)
    root.mainloop()