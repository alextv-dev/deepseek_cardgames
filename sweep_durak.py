import tkinter as tk
from tkinter import messagebox
import random
import json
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


def is_same_rank_combo(cards_list):
    if len(cards_list) < 3:
        return False
    jokers = [c for c in cards_list if is_joker(c)]
    if len(jokers) > 1:
        return False
    non = [c for c in cards_list if not is_joker(c)]
    if not non:
        return False
    return len(set(c[0] for c in non)) == 1


def is_straight_combo(cards_list):
    if len(cards_list) < 3:
        return False
    jokers = [c for c in cards_list if is_joker(c)]
    if len(jokers) > 1:
        return False
    non = [c for c in cards_list if not is_joker(c)]
    if not non:
        return False
    vals = sorted(RANK_ORDER[c[0]] for c in non)
    if len(set(vals)) != len(vals):
        return False
    span = vals[-1] - vals[0]
    if len(jokers) == 0:
        return span == len(vals) - 1
    return span == len(vals) or span == len(vals) - 1


def is_four_same_suit_with_ace(cards_list):
    if len(cards_list) < 4:
        return False
    jokers = [c for c in cards_list if is_joker(c)]
    if len(jokers) > 1:
        return False
    non = [c for c in cards_list if not is_joker(c)]
    if not non:
        return False
    suits = set(c[1] for c in non)
    if len(suits) != 1:
        return False
    if len(jokers) == 1:
        return True
    return any(c[0] == 'A' for c in non)


def can_split_into_two(expanded):
    n = len(expanded)
    if n < 6:
        return False
    idx = list(range(n))
    for r in range(3, n - 2):
        for comb in combinations(idx, r):
            rest = [i for i in idx if i not in comb]
            a = [expanded[i] for i in comb]
            b = [expanded[i] for i in rest]
            if len(b) < 3:
                continue
            a_s = is_straight_combo(a)
            a_r = is_same_rank_combo(a)
            b_s = is_straight_combo(b)
            b_r = is_same_rank_combo(b)
            if (a_s and b_s) or (a_s and b_r) or (a_r and b_s):
                return True
    return False


def is_valid_combination(cards_list):
    if len(cards_list) < 3:
        return False
    if is_same_rank_combo(cards_list):
        return True
    if is_straight_combo(cards_list):
        return True
    if is_four_same_suit_with_ace(cards_list):
        return True
    if len(cards_list) >= 5:
        for card in cards_list:
            if is_joker(card):
                continue
            expanded = cards_list + [card]
            if can_split_into_two(expanded):
                return True
    return False


def swipe_partner(table_card, hand):
    """Индекс карты в руке для свипа со столом (1 карта) или None."""
    if is_joker(table_card):
        for i, c in enumerate(hand):
            if not is_joker(c):
                return i
        return None
    for i, c in enumerate(hand):
        if is_joker(c):
            continue
        if c[0] == table_card[0]:
            return i
    return None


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
        self.root.geometry("1100x820")
        self.root.title("Sweep Durak")

        self.scores = [0, 0, 0, 0]
        self.hands = [[], [], [], []]
        self.table = []
        self.reserve = []
        self.turn = 0
        self.first_player = 0
        self.phase = "play"
        self.deal_stage = 1
        self.last_take_player = None
        self.selected_hand = None
        self.selected_table = []

        self.max_deals = 4
        self.deal_index = 0

        self._anim_queue = []
        self._anim_running = False
        self.anim_delay = 450
        self.anim_pause = 250

        self._flash_text = None
        self._flash_after = None

        self._tooltip_text = None
        self._tooltip_xy = (0, 0)

        self._build_ui()
        self.new_game()

    # ---------- UI ----------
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

        tk.Button(top, text="Сохранить", command=self.save_game).pack(side="right", padx=2)
        tk.Button(top, text="Загрузить", command=self.load_game).pack(side="right", padx=2)

        tk.Button(top, text="Применить", command=self.apply_anim_settings).pack(side="right", padx=4)
        self.pause_var = tk.StringVar(value=str(self.anim_pause))
        tk.Entry(top, textvariable=self.pause_var, width=5).pack(side="right")
        tk.Label(top, text="Пауза:").pack(side="right", padx=(8, 2))
        self.delay_var = tk.StringVar(value=str(self.anim_delay))
        tk.Entry(top, textvariable=self.delay_var, width=5).pack(side="right")
        tk.Label(top, text="Шаг:").pack(side="right", padx=(8, 2))

        self.deals_var = tk.StringVar(value=str(self.max_deals))
        tk.Entry(top, textvariable=self.deals_var, width=4).pack(side="right")
        tk.Label(top, text="Сдач:").pack(side="right", padx=(8, 2))
        tk.Button(top, text="Применить сдач", command=self.apply_deals).pack(side="right", padx=4)

        self.canvas = tk.Canvas(self.root, width=CANVAS_W, height=CANVAS_H,
                                bg=BG, highlightthickness=0)
        self.canvas.pack(padx=8, pady=4)
        self.canvas.bind("<Button-1>", self.on_click)
        self.canvas.bind("<Motion>", self.on_motion)
        self.canvas.bind("<Leave>", lambda e: self.clear_tooltip())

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

    def apply_deals(self):
        try:
            n = int(self.deals_var.get())
            if n < 1:
                raise ValueError
            self.max_deals = n
            self.log_msg(f"Количество сдач: {n}")
        except ValueError:
            self.log_msg("Сдач: введите целое число")

    def apply_anim_settings(self):
        try:
            self.anim_delay = max(50, int(self.delay_var.get()))
            self.anim_pause = max(0, int(self.pause_var.get()))
            self.log_msg(f"Скорость: пауза {self.anim_pause} мс, шаг {self.anim_delay} мс")
        except ValueError:
            self.log_msg("Скорость: введите целые числа")

    def show_help(self):
        messagebox.showinfo(
            "Справка",
            "Цель — набрать больше очков, чем соперники.\n\n"
            "Ход: взять комбинацию (3+ карт, ровно 1 с руки) или сбросить карту.\n"
            "Комбинация: одинаковые достоинства, подряд (без переходов), "
            "4+ одной масти с тузом, или 5+ с дублированием одной карты "
            "(подряд+подряд / подряд+одинаковые).\n"
            "Джокер заменяет любую карту (не более 1 в комбинации).\n"
            "Свип: стол = 1 карта, в руке — та же масть/ранг (или стол-джокер — любая, кроме джокера) — "
            "взять 2 карты, +8.\n"
            "Если взять нечего — обязательный сброс.\n"
            "Веса: К♥=8, другие короли=4, Q♠=4, другие дамы=2, "
            "червы (кроме К♥)=2, остальные=1.\n"
            "Бонус +8: если после хода стол пуст."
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

    def flash_swipe_bonus(self, player):
        self._flash_text = f"Свип +8! ({NAMES[player]})"
        self.draw()
        if self._flash_after is not None:
            self.root.after_cancel(self._flash_after)
        self._flash_after = self.root.after(500, self.clear_flash)

    def clear_flash(self):
        self._flash_text = None
        self._flash_after = None
        self.draw()

    # ---------- Игра ----------
    def new_game(self):
        self.scores = [0, 0, 0, 0]
        self.deal_index = 0
        self.first_player = 0
        self._anim_queue = []
        self._anim_running = False
        self.log.config(state="normal")
        self.log.delete("1.0", "end")
        self.log.config(state="disabled")
        self.log_msg("Новая игра.")
        self.deal_round()

    def deal_round(self):
        deck = make_deck()
        self.hands = [[], [], [], []]
        self.table = []
        self.reserve = deck[:]
        self.turn = self.first_player
        self.phase = "play"
        self.deal_stage = 1
        self.last_take_player = None
        self.selected_hand = None
        self.selected_table = []
        self._anim_queue = []
        self._anim_running = False

        for _ in range(4):
            for p in range(4):
                self.hands[p].append(self.reserve.pop())
        self.table = [self.reserve.pop() for _ in range(4)]

        self.log_msg(f"Сдача {self.deal_index + 1}/{self.max_deals}. "
                     f"Ходит: {NAMES[self.first_player]}")
        self.update_score()
        self.draw()
        self.update_player_ui()
        if self.turn != 0:
            self.root.after(self.anim_pause, self.computer_turn)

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
                                text=f"Этап: {self.deal_stage}   Сдача: {self.deal_index + 1}/{self.max_deals}",
                                fill="white", anchor="ne",
                                font=("TkDefaultFont", 9))

        w_sel = 0
        if self.selected_hand is not None:
            w_sel += card_weight(self.hands[0][self.selected_hand])
        for i in self.selected_table:
            w_sel += card_weight(self.table[i])
        if w_sel:
            self.canvas.create_text(10, 28,
                                    text=f"Вес выделенных: {w_sel}",
                                    fill="#ffe082", anchor="nw",
                                    font=("TkDefaultFont", 10, "bold"))

        for i, (x, y) in enumerate(self.table_positions()):
            self.draw_card(x, y, self.table[i], highlight=(i in self.selected_table))

        for i, (x, y) in enumerate(self.hand_positions()):
            self.draw_card(x, y, self.hands[0][i], highlight=(i == self.selected_hand))

        if self._flash_text:
            self.canvas.create_text(CANVAS_W // 2, 60,
                                    text=self._flash_text,
                                    fill="#ffe082",
                                    font=("TkDefaultFont", 20, "bold"))

        if self._tooltip_text:
            tx, ty = self._tooltip_xy
            tw, th = 90, 24
            self.canvas.create_rectangle(tx - tw // 2, ty - th,
                                         tx + tw // 2, ty,
                                         fill="#222222", outline="#ffe082")
            self.canvas.create_text(tx, ty - th // 2,
                                    text=self._tooltip_text,
                                    fill="#ffe082",
                                    font=("TkDefaultFont", 10, "bold"))

    def card_str(self, card):
        rank, suit = card
        if rank == 'JOKER':
            return f"Джокер({suit})"
        return f"{rank}{SUIT_SYM[suit]}"

    def can_swipe_now(self):
        return all(len(h) <= 1 for h in self.hands)

    def has_swipe_take(self, player):
        if not self.can_swipe_now():
            return False
        if len(self.table) != 1:
            return False
        return swipe_partner(self.table[0], self.hands[player]) is not None

    def has_valid_take(self, player):
        if self.has_swipe_take(player):
            return True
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
        if self._anim_running:
            return

        hi = self.hand_card_at(event.x, event.y)
        if hi is not None:
            if self.selected_hand == hi:
                self.selected_hand = None
            else:
                self.selected_hand = hi
            self.draw()
            self.update_player_ui()
            return

        ti = self.table_card_at(event.x, event.y)
        if ti is not None:
            if ti in self.selected_table:
                self.selected_table.remove(ti)
            else:
                self.selected_table.append(ti)
            self.draw()
            self.update_player_ui()
            return

    def on_motion(self, event):
        card = None
        hi = self.hand_card_at(event.x, event.y)
        if hi is not None:
            card = self.hands[0][hi]
        else:
            ti = self.table_card_at(event.x, event.y)
            if ti is not None:
                card = self.table[ti]
        if card is not None and card_weight(card) > 1:
            w = card_weight(card)
            self._tooltip_text = f"Вес: {w}"
            if hi is not None:
                px, py = self.hand_positions()[hi]
            else:
                px, py = self.table_positions()[ti]
            self._tooltip_xy = (px + CARD_W // 2, py - 8)
        else:
            self._tooltip_text = None
        self.draw()

    def clear_tooltip(self):
        if self._tooltip_text is not None:
            self._tooltip_text = None
            self.draw()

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
                text="Выберите 1 карту из руки и 2+ со стола (или свип 1+1), затем «Взять»."
            )
        else:
            self.action_label.config(text="Взять нечего. Выберите карту для сброса.")

        take_enabled = False
        if (self.can_swipe_now() and self.selected_hand is not None
                and len(self.selected_table) == 1 and len(self.table) == 1):
            tc = self.table[self.selected_table[0]]
            hc = self.hands[0][self.selected_hand]
            if swipe_partner(tc, [hc]) == 0:
                take_enabled = True
        if (not take_enabled and self.selected_hand is not None
                and len(self.selected_table) >= 2):
            combo = [self.hands[0][self.selected_hand]] + \
                    [self.table[i] for i in self.selected_table]
            if is_valid_combination(combo):
                take_enabled = True
        self.btn_take.config(state="normal" if take_enabled else "disabled")

        discard_enabled = self.selected_hand is not None and len(self.selected_table) == 0
        self.btn_discard.config(state="normal" if discard_enabled else "disabled")

    def player_take(self):
        if self.selected_hand is None:
            return
        if (self.can_swipe_now() and len(self.table) == 1
                and len(self.selected_table) == 1):
            tc = self.table[self.selected_table[0]]
            hc = self.hands[0][self.selected_hand]
            if swipe_partner(tc, [hc]) == 0:
                self.do_take(0, self.selected_hand, [self.selected_table[0]])
                return
        if len(self.selected_table) < 2:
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

    def _finish_check(self):
        return all(len(h) == 0 for h in self.hands) and not self.reserve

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

        if not self.table:
            self.scores[player] += 8
            self.log_msg(f"Бонус +8 за пустой стол: {NAMES[player]}")
            self.update_score()
            self.flash_swipe_bonus(player)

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
        if self._finish_check():
            self.end_game()
            return
        if all(len(h) == 0 for h in self.hands):
            if self.deal_stage == 1 and self.reserve:
                self.deal_stage2()
                return
        self.turn = (self.turn + 1) % 4
        tries = 0
        while len(self.hands[self.turn]) == 0 and tries < 4:
            self.turn = (self.turn + 1) % 4
            tries += 1
        self.update_player_ui()
        if self.turn != 0:
            self.root.after(self.anim_pause, self.computer_turn)

    def deal_stage2(self):
        self.deal_stage = 2
        for _ in range(5):
            for p in range(4):
                if self.reserve:
                    self.hands[p].append(self.reserve.pop())
        self.log_msg("Этап 2: по 5 карт из резерва.")
        self.update_score()
        self.draw()
        self.turn = self.first_player
        self.update_player_ui()
        if self.turn != 0:
            self.root.after(self.anim_pause, self.computer_turn)

    def end_game(self):
        self.phase = "over"
        if self.table and self.last_take_player is not None:
            w = sum(card_weight(c) for c in self.table)
            self.scores[self.last_take_player] += w
            self.log_msg(f"Остаток стола ({len(self.table)} карт, {w}) уходит "
                         f"{NAMES[self.last_take_player]}")
        elif self.table:
            self.log_msg(f"Остаток стола ({len(self.table)} карт) остаётся без владельца")
        self.table = []
        self.update_score()
        self.draw()

        self.deal_index += 1
        if self.deal_index < self.max_deals:
            self.first_player = (self.first_player + 1) % 4
            self.root.after(800, self.deal_round)
            return

        self.phase = "over"
        best = max(self.scores)
        winners = [NAMES[i] for i in range(4) if self.scores[i] == best]
        msg = "Игра окончена!\n" + "\n".join(
            f"{NAMES[i]}: {self.scores[i]}" for i in range(4)
        ) + f"\n\nПобедитель: {', '.join(winners)}"
        messagebox.showinfo("Итог", msg)
        self.update_player_ui()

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

    def computer_turn(self):
        if self.phase != "play":
            return
        p = self.turn
        if p == 0:
            return
        if len(self.hands[p]) == 0:
            self.next_turn()
            return

        # свип: стол = 1 карта
        if self.can_swipe_now() and len(self.table) == 1:
            idx = swipe_partner(self.table[0], self.hands[p])
            if idx is not None:
                hand_card = self.hands[p][idx]
                table_card = self.table[0]

                def step_show():
                    self.hands[p].pop(idx)
                    self.table.append(hand_card)
                    self.selected_table = [len(self.table) - 1]

                def step_select():
                    self.selected_table = [0, len(self.table) - 1]

                def step_take():
                    for i in sorted([0, len(self.table) - 1], reverse=True):
                        self.table.pop(i)
                    w = card_weight(hand_card) + card_weight(table_card)
                    self.scores[p] += w
                    self.last_take_player = p
                    self.log_msg(f"{NAMES[p]} берёт (свип): "
                                 f"{self.card_str(hand_card)} + {self.card_str(table_card)} (+{w})")
                    self.selected_table = []
                    self.scores[p] += 8
                    self.log_msg(f"Бонус +8 за пустой стол: {NAMES[p]}")
                    self.update_score()
                    self.flash_swipe_bonus(p)
                    self.next_turn()

                self._schedule_steps([step_show, step_select, step_take])
                return

        combo = self.find_best_combo(p)
        if combo:
            hi, ti = combo
            hand_card = self.hands[p][hi]
            table_cards = [self.table[i] for i in ti]

            def step_show():
                self.hands[p].pop(hi)
                self.table.append(hand_card)
                self.selected_table = [len(self.table) - 1]

            def step_select_table():
                self.selected_table = list(ti) + [len(self.table) - 1]

            def step_take():
                for idx in sorted(list(ti) + [len(self.table) - 1], reverse=True):
                    self.table.pop(idx)
                w = card_weight(hand_card) + sum(card_weight(c) for c in table_cards)
                self.scores[p] += w
                self.last_take_player = p
                self.log_msg(f"{NAMES[p]} берёт: "
                             f"{', '.join(self.card_str(c) for c in [hand_card] + table_cards)} "
                             f"(+{w})")
                self.selected_table = []
                if not self.table:
                    self.scores[p] += 8
                    self.log_msg(f"Бонус +8 за пустой стол: {NAMES[p]}")
                    self.update_score()
                    self.flash_swipe_bonus(p)
                self.update_score()
                self.next_turn()

            self._schedule_steps([step_show, step_select_table, step_take])
        else:
            hand = self.hands[p]
            hi = min(range(len(hand)), key=lambda i: card_weight(hand[i]))
            card = hand[hi]

            def step_show():
                self.hands[p].pop(hi)
                self.table.append(card)
                self.selected_table = [len(self.table) - 1]

            def step_discard():
                self.selected_table = []
                self.log_msg(f"{NAMES[p]} сбрасывает: {self.card_str(card)}")
                self.next_turn()

            self._schedule_steps([step_show, step_discard])

    # ---------- Сохранение / загрузка ----------
    def serialize_state(self):
        def c2s(c):
            return f"{c[0]}|{c[1]}"

        return {
            "scores": self.scores,
            "hands": [[c2s(c) for c in h] for h in self.hands],
            "table": [c2s(c) for c in self.table],
            "reserve": [c2s(c) for c in self.reserve],
            "turn": self.turn,
            "first_player": self.first_player,
            "phase": self.phase,
            "deal_stage": self.deal_stage,
            "last_take_player": self.last_take_player,
            "selected_hand": self.selected_hand,
            "selected_table": self.selected_table,
            "max_deals": self.max_deals,
            "deal_index": self.deal_index,
        }

    def save_game(self, path="sweep_save.json"):
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(self.serialize_state(), f, ensure_ascii=False, indent=2)
            self.log_msg(f"Игра сохранена в {path}")
        except Exception as e:
            messagebox.showerror("Ошибка сохранения", str(e))

    def load_game(self, path="sweep_save.json"):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception as e:
            messagebox.showerror("Ошибка загрузки", str(e))
            return

        def s2c(s):
            r, suit = s.split("|")
            return (r, suit)

        self.scores = data["scores"]
        self.hands = [[s2c(c) for c in h] for h in data["hands"]]
        self.table = [s2c(c) for c in data["table"]]
        self.reserve = [s2c(c) for c in data["reserve"]]
        self.turn = data["turn"]
        self.first_player = data["first_player"]
        self.phase = data["phase"]
        self.deal_stage = data["deal_stage"]
        self.last_take_player = data["last_take_player"]
        self.selected_hand = data["selected_hand"]
        self.selected_table = data["selected_table"]
        self.max_deals = data.get("max_deals", self.max_deals)
        self.deal_index = data.get("deal_index", self.deal_index)
        self.deals_var.set(str(self.max_deals))

        self.update_score()
        self.draw()
        self.update_player_ui()
        self.log_msg("Игра загружена")


if __name__ == "__main__":
    root = tk.Tk()
    root.geometry("1100x820")
    app = SweepDurakApp(root)
    root.mainloop()