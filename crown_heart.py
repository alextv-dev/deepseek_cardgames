import tkinter as tk
from tkinter import messagebox
import random

# ---------- Колода ----------
SUITS = ["gold", "black", "red", "blue"]
SUIT_RANK = {"gold": 4, "black": 3, "red": 2, "blue": 1}

SUIT_COLORS = {
    "gold":  "#d4af37",
    "black": "#2c2c2c",
    "red":   "#c0392b",
    "blue":  "#2980b9",
}

SUIT_TEXT = {
    "gold":  "#000000",
    "black": "#ffffff",
    "red":   "#ffffff",
    "blue":  "#ffffff",
}

RANK_EMOJI = {
    1: "⚡",
    2: "💗",
    3: "☘",
    4: "🗼",
    5: "⭐",
    6: "🐍",
    7: "👑",
    8: "🌷",
    9: "🐘",
    10: "💎",
}

RANKS = list(range(1, 11))


def base_weight(rank):
    if rank == 7:
        return 4
    if rank in (1, 10):
        return 2
    return 1


def card_weight(card):
    rank, suit, _ = card
    w = base_weight(rank)
    if suit == "gold":
        w *= 2
    return w


def merge_suit(s1, s2):
    return s1 if SUIT_RANK[s1] >= SUIT_RANK[s2] else s2


def make_deck():
    deck = []
    for s in SUITS:
        for r in RANKS:
            deck.append((r, s, False))
    random.shuffle(deck)
    return deck


def can_merge(a, b):
    ra, sa, fa = a
    rb, sb, fb = b
    if fa and fb:
        return None
    flag = fa or fb
    s = ra + rb
    if not (1 <= s <= 10):
        return None
    return (s, merge_suit(sa, sb), flag)


def can_merge_with_hand(table_card, hand_card, table):
    if table_card[2]:
        return None
    for c in table:
        if c[2]:
            return None
    return can_merge(table_card, hand_card)


def is_pair(a, b):
    return a[0] + b[0] == 15


def can_take_pair_hand(hand_card, table_card):
    return is_pair(hand_card, table_card)


def can_take_pair_table(a, b):
    if not is_pair(a, b):
        return False
    return a[2] or b[2]


class CardsApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Карточная игра — нестандартная колода")

        self.names = ["Вы", "Нанди", "Нарада"]
        self.scores = [0, 0, 0]
        self.hands = [[], [], []]
        self.table = []
        self.turn = 0
        self.phase = "play"
        self.selected_hand = None
        self.selected_table = []
        self.last_pair_player = None
        self.reserve = []
        self.deal_stage = 1
        self._computer_actions = 0

        self._anim_queue = []
        self._anim_running = False
        self.anim_delay = 450
        self.anim_pause = 250

        self.turn_snapshot = None

        self._flash_text = None
        self._flash_after = None

        top = tk.Frame(root, padx=8, pady=6)
        top.pack(fill="x")
        self.info = tk.Label(top, text="", font=("TkDefaultFont", 11, "bold"))
        self.info.pack(side="left")
        self.score_label = tk.Label(top, text="", font=("TkDefaultFont", 11))
        self.score_label.pack(side="right")
        tk.Button(top, text="Новая игра", command=self.new_game).pack(side="right", padx=6)

        tk.Button(top, text="Применить", command=self.apply_anim_settings).pack(side="right", padx=4)
        self.pause_var = tk.StringVar(value=str(self.anim_pause))
        tk.Entry(top, textvariable=self.pause_var, width=5).pack(side="right")
        tk.Label(top, text="Пауза:").pack(side="right", padx=(8, 2))
        self.delay_var = tk.StringVar(value=str(self.anim_delay))
        tk.Entry(top, textvariable=self.delay_var, width=5).pack(side="right")
        tk.Label(top, text="Шаг:").pack(side="right", padx=(8, 2))

        mid = tk.Frame(root, padx=8, pady=4)
        mid.pack(fill="x")
        self.action_label = tk.Label(mid, text="", fg="#333333")
        self.action_label.pack(side="left")
        self.action_buttons = tk.Frame(mid)
        self.action_buttons.pack(side="left", padx=8)

        self.canvas = tk.Canvas(root, bg="#1e5c3a", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        self.canvas.bind("<Button-1>", self.on_click)

        self.log = tk.Text(root, height=6, state="disabled", font=("TkDefaultFont", 9))
        self.log.pack(fill="x", padx=8, pady=(0, 8))

        self.deal()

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
            tk.Button(self.action_buttons, text=text, command=cmd).pack(side="left", padx=2)

    def new_game(self):
        if not messagebox.askyesno("Новая игра", "Начать заново? Текущая партия будет потеряна."):
            return
        self.deal()

    def apply_anim_settings(self):
        try:
            self.anim_delay = max(50, int(self.delay_var.get()))
            self.anim_pause = max(0, int(self.pause_var.get()))
            self.log_msg(f"Скорость: пауза {self.anim_pause} мс, шаг {self.anim_delay} мс")
        except ValueError:
            self.log_msg("Скорость: введите целые числа")

    # ---------- Вспышка свипа ----------
    def flash_swipe_bonus(self, player):
        self._flash_text = f"Свип +8! ({self.names[player]})"
        self.draw()
        if self._flash_after is not None:
            self.root.after_cancel(self._flash_after)
        self._flash_after = self.root.after(500, self.clear_flash)

    def clear_flash(self):
        self._flash_text = None
        self._flash_after = None
        self.draw()

    # ---------- Раздача ----------
    def deal(self):
        deck = make_deck()
        self.hands = [[], [], []]
        self.table = []
        self.reserve = deck[:]

        self.scores = [0, 0, 0]
        self.turn = 0
        self.phase = "play"
        self.deal_stage = 1
        self.selected_hand = None
        self.selected_table = []
        self.last_pair_player = None
        self._anim_queue = []
        self._anim_running = False
        self._computer_actions = 0
        self.turn_snapshot = None
        self._flash_text = None
        self._flash_after = None

        self.log.config(state="normal")
        self.log.delete("1.0", "end")
        self.log.config(state="disabled")

        for _ in range(4):
            for p in range(3):
                self.hands[p].append(self.reserve.pop())
        self.table = [self.reserve.pop() for _ in range(4)]
        self.log_msg("Этап 1: по 4 карты на руки, 4 на стол. Ходит: Вы")
        self.update_score()
        self.draw()
        self.begin_turn()

    def next_deal(self):
        self.deal_stage += 1
        for _ in range(4):
            for p in range(3):
                if self.reserve:
                    self.hands[p].append(self.reserve.pop())
        self.log_msg(f"Этап {self.deal_stage}: по 4 карты из остатка")
        self.update_score()
        self.draw()

    # ---------- Ход ----------
    def begin_turn(self):
        self.selected_hand = None
        self.selected_table = []
        self.turn_snapshot = (
            [list(h) for h in self.hands],
            list(self.table),
            list(self.scores),
        )

        if all(len(h) == 0 for h in self.hands):
            self.finish()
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
            self._computer_actions = 0
            self.root.after(self.anim_pause, self.computer_move)

    def undo_turn(self):
        if self.turn_snapshot is None:
            return
        if self._anim_running:
            return
        hands, table, scores = self.turn_snapshot
        self.hands = [list(h) for h in hands]
        self.table = list(table)
        self.scores = list(scores)
        self.selected_hand = None
        self.selected_table = []
        self._anim_queue = []
        self._anim_running = False
        self.update_score()
        self.draw()
        self.player_turn_ui()

    def player_turn_ui(self):
        for w in self.action_buttons.winfo_children():
            w.destroy()
        self.action_label.config(text="Выберите действие:")
        tk.Button(self.action_buttons, text="↩ Отменить",
                  command=self.undo_turn).pack(side="left", padx=2)
        tk.Button(self.action_buttons, text="🗑 Сбросить",
                  command=self.player_discard).pack(side="left", padx=2)
        if self.can_merge_available():
            tk.Button(self.action_buttons, text="🔗 Объединить",
                      command=self.player_merge).pack(side="left", padx=2)
        if self.can_take_now():
            tk.Button(self.action_buttons, text="🤝 Взять",
                      command=self.player_take).pack(side="left", padx=2)

    def can_take_now(self):
        if self.selected_hand is not None and len(self.selected_table) == 1:
            hc = self.hands[0][self.selected_hand]
            tc = self.table[self.selected_table[0]]
            if can_take_pair_hand(hc, tc):
                return True
        if len(self.selected_table) == 2 and self.selected_hand is None:
            i, j = sorted(self.selected_table)
            if can_take_pair_table(self.table[i], self.table[j]):
                return True
        return False

    def player_take(self):
        if self.selected_hand is not None and len(self.selected_table) == 1:
            hc = self.hands[0][self.selected_hand]
            tc = self.table[self.selected_table[0]]
            if is_pair(hc, tc):
                if not self.can_finish_by_take(hc, tc):
                    messagebox.showinfo("Нельзя завершить ход",
                                        "На столе останутся карты с флагом «рука»")
                    return
                self.take_pair(0, self.selected_hand, self.selected_table[0])
                return
        if len(self.selected_table) == 2 and self.selected_hand is None:
            i, j = sorted(self.selected_table)
            if can_take_pair_table(self.table[i], self.table[j]):
                if not self.can_finish_by_take_table(self.table[i], self.table[j]):
                    messagebox.showinfo("Нельзя завершить ход",
                                        "На столе останутся карты с флагом «рука»")
                    return
                self.take_pair_from_table(0, i, j)
                return
        self.log_msg("Эти карты не образуют пару")

    def on_click(self, event):
        if self.phase != "play" or self.turn != 0:
            return
        if self._anim_running:
            return
        changed = False
        idx = self.card_at(event.x, event.y, self.hands[0], bottom=True)
        if idx is not None:
            if self.selected_hand == idx:
                self.selected_hand = None
            else:
                self.selected_hand = idx
                if len(self.selected_table) >= 2:
                    self.selected_table = []
            changed = True
        tidx = self.table_card_at(event.x, event.y)
        if tidx is not None:
            if self.selected_hand is not None:
                # рука выбрана — только 1 стол
                if tidx in self.selected_table:
                    self.selected_table.remove(tidx)
                else:
                    self.selected_table = [tidx]
            else:
                if tidx in self.selected_table:
                    self.selected_table.remove(tidx)
                elif len(self.selected_table) < 2:
                    self.selected_table.append(tidx)
            changed = True
        if changed:
            self.draw()
            self.player_turn_ui()

    def player_discard(self):
        if self.selected_hand is None:
            self.log_msg("Сначала выберите карту в руке")
            return
        if not self.can_finish_by_discard():
            messagebox.showinfo("Нельзя завершить ход",
                                "На столе есть карты с флагом «рука» — сначала заберите их")
            return
        self.discard(0, self.selected_hand)

    def take_pair(self, player, hand_idx, table_idx):
        card = self.hands[player].pop(hand_idx)
        target = self.table.pop(table_idx)
        w = card_weight(card) + card_weight(target)
        self.scores[player] += w
        self.last_pair_player = player
        self.log_msg(
            f"{self.names[player]} берёт пару: {self.card_str(card)} + "
            f"{self.card_str(target)} (+{w})"
        )
        self.selected_hand = None
        self.selected_table = []
        if not self.table:
            self.scores[player] += 8
            self.log_msg(f"Свип +8: {self.names[player]}")
            self.flash_swipe_bonus(player)
        self.update_score()
        self.draw()
        self.next_turn()

    def take_pair_from_table(self, player, i, j):
        a = self.table[i]
        b = self.table[j]
        if not can_take_pair_table(a, b):
            self.log_msg("Эти карты не образуют пару")
            return
        for idx in sorted([i, j], reverse=True):
            self.table.pop(idx)
        w = card_weight(a) + card_weight(b)
        self.scores[player] += w
        self.last_pair_player = player
        self.log_msg(
            f"{self.names[player]} берёт пару со стола: {self.card_str(a)} + "
            f"{self.card_str(b)} (+{w})"
        )
        self.selected_hand = None
        self.selected_table = []
        if not self.table:
            self.scores[player] += 8
            self.log_msg(f"Свип +8: {self.names[player]}")
            self.flash_swipe_bonus(player)
        self.update_score()
        self.draw()
        self.next_turn()

    def discard(self, player, hand_idx):
        card = self.hands[player].pop(hand_idx)
        self.table.append(card)
        self.log_msg(f"{self.names[player]} кладёт на стол: {self.card_str(card)}")
        self.selected_hand = None
        self.selected_table = []
        self.next_turn()

    # ---------- Проверки завершения хода ----------
    def hand_flags_on_table(self):
        return [c for c in self.table if c[2]]

    def can_finish_by_take(self, hand_card, table_card):
        if not is_pair(hand_card, table_card):
            return False
        rest = [c for c in self.table if c is not table_card]
        return not any(c[2] for c in rest)

    def can_finish_by_take_table(self, a, b):
        if not can_take_pair_table(a, b):
            return False
        rest = [c for c in self.table if c is not a and c is not b]
        return not any(c[2] for c in rest)

    def can_finish_by_discard(self):
        return not any(c[2] for c in self.table)

    def _has_finish_option(self, player, hand, table):
        flags = [c for c in table if c[2]]
        if not flags:
            if hand:
                return True
            for i, c in enumerate(hand):
                for j, t in enumerate(table):
                    if is_pair(c, t):
                        return True
            for i in range(len(table)):
                for j in range(i + 1, len(table)):
                    if can_take_pair_table(table[i], table[j]):
                        return True
            return False
        if len(flags) == 1:
            f = flags[0]
            for i, c in enumerate(hand):
                if is_pair(c, f):
                    rest = [c2 for c2 in table if c2 is not f]
                    if not any(c2[2] for c2 in rest):
                        return True
            for j, t in enumerate(table):
                if t is f:
                    continue
                if can_take_pair_table(f, t):
                    rest = [c2 for c2 in table if c2 is not f and c2 is not t]
                    if not any(c2[2] for c2 in rest):
                        return True
            return False
        return False

    def can_finish_after_merge_hand(self, player, hand_idx, table_idx, result):
        hc = self.hands[player][hand_idx]
        tc = self.table[table_idx]
        new_table = [c for i, c in enumerate(self.table) if i != table_idx]
        new_table.append((result[0], result[1], True))
        new_hand = [c for i, c in enumerate(self.hands[player]) if i != hand_idx]
        return self._has_finish_option(player, new_hand, new_table)

    def can_finish_after_merge_table(self, player, i, j, result):
        new_table = [c for k, c in enumerate(self.table) if k not in (i, j)]
        new_table.append((result[0], result[1], result[2]))
        return self._has_finish_option(player, self.hands[player], new_table)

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
        p = self.turn
        hand = self.hands[p]

        self._computer_actions += 1
        if self._computer_actions > 20:
            self.log_msg(f"{self.names[p]}: слишком много действий — пропуск хода")
            self.next_turn()
            return

        for i, c in enumerate(hand):
            for j, t in enumerate(self.table):
                res = can_merge_with_hand(t, c, self.table)
                if res is not None and self.can_finish_after_merge_hand(p, i, j, res):
                    self._anim_merge_hand(p, i, j, res)
                    return

        for i in range(len(self.table)):
            for j in range(i + 1, len(self.table)):
                res = can_merge(self.table[i], self.table[j])
                if res is not None and self.can_finish_after_merge_table(p, i, j, res):
                    self._anim_merge_table(p, i, j, res)
                    return

        for i, c in enumerate(hand):
            for j, t in enumerate(self.table):
                if self.can_finish_by_take(c, t):
                    self._anim_take_pair_hand(p, i, j)
                    return

        for i in range(len(self.table)):
            for j in range(i + 1, len(self.table)):
                if self.can_finish_by_take_table(self.table[i], self.table[j]):
                    self._anim_take_pair_table(p, i, j)
                    return

        if hand and self.can_finish_by_discard():
            self.discard(p, random.randrange(len(hand)))
        else:
            self.log_msg(f"{self.names[p]}: нет корректного завершения хода — пропуск")
            self.next_turn()

    def _anim_merge_hand(self, player, hand_idx, table_idx, result):
        hand_card = self.hands[player].pop(hand_idx)
        result_card = (result[0], result[1], True)

        def step_show():
            self.table.append(hand_card)
            self.selected_table = [len(self.table) - 1]
            self.log_msg(f"{self.names[player]} выкладывает {self.card_str(hand_card)}")

        def step_select():
            self.selected_table = [table_idx, len(self.table) - 1]

        def step_merge():
            a = self.table[table_idx]
            b = self.table[-1]
            for idx in sorted([table_idx, len(self.table) - 1], reverse=True):
                self.table.pop(idx)
            self.table.append(result_card)
            self.selected_table = []
            self.log_msg(
                f"{self.names[player]} объединяет {self.card_str(a)} + {self.card_str(b)} "
                f"→ {self.card_str(result_card)}"
            )
            self.root.after(self.anim_pause, self.computer_move)

        self._schedule_steps([step_show, step_select, step_merge])

    def _anim_merge_table(self, player, i, j, result):
        a = self.table[i]
        b = self.table[j]
        result_card = (result[0], result[1], result[2])

        def step_select():
            self.selected_table = [i, j]

        def step_merge():
            for idx in sorted([i, j], reverse=True):
                self.table.pop(idx)
            self.table.append(result_card)
            self.selected_table = []
            self.log_msg(
                f"Объединение на столе: {self.card_str(a)} + {self.card_str(b)} "
                f"→ {self.card_str(result_card)}"
            )
            self.root.after(self.anim_pause, self.computer_move)

        self._schedule_steps([step_select, step_merge])

    def _anim_take_pair_hand(self, player, hand_idx, table_idx):
        hand_card = self.hands[player].pop(hand_idx)
        target_card = self.table[table_idx]

        def step_show():
            self.table.append(hand_card)
            self.selected_table = [len(self.table) - 1]

        def step_select():
            self.selected_table = [table_idx, len(self.table) - 1]

        def step_take():
            for idx in sorted([table_idx, len(self.table) - 1], reverse=True):
                self.table.pop(idx)
            w = card_weight(hand_card) + card_weight(target_card)
            self.scores[player] += w
            self.last_pair_player = player
            self.selected_table = []
            self.log_msg(
                f"{self.names[player]} берёт пару: {self.card_str(hand_card)} + "
                f"{self.card_str(target_card)} (+{w})"
            )
            if not self.table:
                self.scores[player] += 8
                self.log_msg(f"Свип +8: {self.names[player]}")
                self.flash_swipe_bonus(player)
            self.update_score()
            self.draw()
            self.next_turn()

        self._schedule_steps([step_show, step_select, step_take])

    def _anim_take_pair_table(self, player, i, j):
        a = self.table[i]
        b = self.table[j]

        def step_select():
            self.selected_table = [i, j]

        def step_take():
            for idx in sorted([i, j], reverse=True):
                self.table.pop(idx)
            w = card_weight(a) + card_weight(b)
            self.scores[player] += w
            self.last_pair_player = player
            self.selected_table = []
            self.log_msg(
                f"{self.names[player]} берёт пару со стола: {self.card_str(a)} + "
                f"{self.card_str(b)} (+{w})"
            )
            if not self.table:
                self.scores[player] += 8
                self.log_msg(f"Свип +8: {self.names[player]}")
                self.flash_swipe_bonus(player)
            self.update_score()
            self.draw()
            self.next_turn()

        self._schedule_steps([step_select, step_take])

    # ---------- Доступность действий ----------
    def can_merge_available(self):
        if self.selected_hand is not None and len(self.selected_table) == 1:
            hc = self.hands[0][self.selected_hand]
            tc = self.table[self.selected_table[0]]
            if can_merge_with_hand(tc, hc, self.table) is not None:
                return True
        if len(self.selected_table) == 2 and self.selected_hand is None:
            i, j = sorted(self.selected_table)
            if can_merge(self.table[i], self.table[j]) is not None:
                return True
        for i, c in enumerate(self.hands[0]):
            for j, t in enumerate(self.table):
                if can_merge_with_hand(t, c, self.table) is not None:
                    return True
        for i in range(len(self.table)):
            for j in range(i + 1, len(self.table)):
                if can_merge(self.table[i], self.table[j]) is not None:
                    return True
        return False

    def player_merge(self):
        if self.selected_hand is not None and len(self.selected_table) == 1:
            hc = self.hands[0][self.selected_hand]
            tc = self.table[self.selected_table[0]]
            res = can_merge_with_hand(tc, hc, self.table)
            if res is not None:
                self.do_merge(0, self.selected_hand, self.selected_table[0], res)
                return
            self.log_msg("Эти карты нельзя объединить")
            return
        if len(self.selected_table) == 2 and self.selected_hand is None:
            i, j = sorted(self.selected_table)
            res = can_merge(self.table[i], self.table[j])
            if res is not None:
                self.do_merge_table(i, j, res)
                return
            self.log_msg("Эти карты нельзя объединить")
            return
        self.log_msg("Выберите карты для объединения")

    def do_merge(self, player, hand_idx, table_idx, result):
        hc = self.hands[player].pop(hand_idx)
        tc = self.table.pop(table_idx)
        result_card = (result[0], result[1], True)
        self.table.append(result_card)
        self.log_msg(
            f"{self.names[player]} объединяет {self.card_str(hc)} + {self.card_str(tc)} "
            f"→ {self.card_str(result_card)}"
        )
        self.selected_hand = None
        self.selected_table = []
        self.draw()
        if self.turn == 0:
            self.player_turn_ui()
        else:
            self.root.after(self.anim_pause, self.computer_move)

    def do_merge_table(self, i, j, result):
        a = self.table[i]
        b = self.table[j]
        for idx in sorted([i, j], reverse=True):
            self.table.pop(idx)
        result_card = (result[0], result[1], result[2])
        self.table.append(result_card)
        self.log_msg(
            f"Объединение на столе: {self.card_str(a)} + {self.card_str(b)} "
            f"→ {self.card_str(result_card)}"
        )
        self.selected_hand = None
        self.selected_table = []
        self.draw()
        if self.turn == 0:
            self.player_turn_ui()
        else:
            self.root.after(self.anim_pause, self.computer_move)

    def next_turn(self):
        if all(len(h) == 0 for h in self.hands):
            if self.deal_stage < 3 and self.reserve:
                self.next_deal()
            else:
                self.finish()
                return
        self.turn = (self.turn + 1) % 3
        self.begin_turn()

    def finish(self):
        self.phase = "over"
        if self.table:
            if self.last_pair_player is not None:
                p = self.last_pair_player
                add = sum(card_weight(c) for c in self.table)
                self.scores[p] += add
                self.log_msg(
                    f"Остаток стола ({len(self.table)} карт, вес {add}) уходит {self.names[p]}"
                )
            self.table = []
            self.draw()
        best = max(self.scores)
        winners = [self.names[i] for i in range(3) if self.scores[i] == best]
        msg = "Игра окончена!\n" + "\n".join(
            f"{self.names[i]}: {self.scores[i]}" for i in range(3)
        ) + f"\n\nПобедитель: {', '.join(winners)}"
        messagebox.showinfo("Итог", msg)
        self.set_actions("", [("Новая игра", self.deal)])

    # ---------- Отрисовка ----------
    def card_str(self, card):
        rank, suit, flag = card
        s = f"{RANK_EMOJI[rank]}{suit}"
        if flag:
            s += "✋"
        return s

    def draw(self):
        self.canvas.delete("all")
        w = max(self.canvas.winfo_width(), 800)
        h = max(self.canvas.winfo_height(), 520)
        cw, ch = 70, 100

        self.canvas.create_text(w // 2, 20, text=f"{self.names[1]} (карт: {len(self.hands[1])})",
                                fill="white", font=("TkDefaultFont", 10, "bold"))
        self.canvas.create_text(20, h // 2, text=f"{self.names[2]} ({len(self.hands[2])})",
                                fill="white", font=("TkDefaultFont", 10, "bold"), angle=90)
        self.canvas.create_text(w // 2, h - 20, text=f"{self.names[0]} (карт: {len(self.hands[0])})",
                                fill="white", font=("TkDefaultFont", 10, "bold"))

        n = len(self.table)
        if n:
            tw = n * (cw + 8)
            x0 = (w - tw) // 2
            y0 = h // 2 - ch // 2
            for k, card in enumerate(self.table):
                self.draw_card(x0 + k * (cw + 8), y0, card, cw, ch,
                               highlight=(k in self.selected_table), table=True)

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
            total_w = n * (cw + 4)
            x0 = (w - total_w) // 2
            y0 = h - ch - 30
            for k, card in enumerate(hand):
                cx = x0 + k * (cw + 4)
                self.draw_card(cx, y0, card, cw, ch,
                               highlight=(self.selected_hand == k))

        if self._flash_text:
            self.canvas.create_text(w // 2, 60,
                                    text=self._flash_text,
                                    fill="#ffe082",
                                    font=("TkDefaultFont", 20, "bold"))

    def draw_card(self, x, y, card, w, h, highlight=False, table=False):
        rank, suit, flag = card
        fill = SUIT_COLORS.get(suit, "#f5f5f5")
        text_color = SUIT_TEXT.get(suit, "#000000")

        if table:
            outline = "#f1c40f"
            width = 2
        else:
            outline = "#333333"
            width = 2

        if highlight:
            x, y = x, y - 8
            outline = "#00e676"
            width = 4

        self.canvas.create_rectangle(x, y, x + w, y + h, fill=fill,
                                     outline=outline, width=width)

        self.canvas.create_text(x + w // 2, y + h // 2, text=RANK_EMOJI[rank],
                                fill=text_color,
                                font=("TkDefaultFont", 30, "bold"))

        self.canvas.create_rectangle(x + 3, y + 3, x + 25, y + 21,
                                     fill="#ffffff", outline="#333333", width=1)
        self.canvas.create_text(x + 14, y + 12, text=str(rank),
                                fill="#000000", font=("TkDefaultFont", 11, "bold"))

        wt = card_weight(card)
        self.canvas.create_text(x + w - 6, y + 6, text=str(wt),
                                fill="#ffe082",
                                font=("TkDefaultFont", 11, "bold"),
                                anchor="ne")

        if flag:
            self.canvas.create_text(x + w - 6, y + h - 6, text="✋",
                                    fill="#ff9800",
                                    font=("TkDefaultFont", 12, "bold"),
                                    anchor="se")

        if highlight:
            self.canvas.create_oval(x + w - 22, y + h - 22, x + w - 4, y + h - 4,
                                    fill="#00e676", outline="#00695c", width=2)
            self.canvas.create_text(x + w - 13, y + h - 13, text="✓",
                                    fill="#ffffff", font=("TkDefaultFont", 11, "bold"))

    def draw_back(self, x, y, w, h):
        self.canvas.create_rectangle(x, y, x + w, y + h, fill="#2c3e50",
                                     outline="#1a252f", width=1)

    def card_at(self, x, y, hand, bottom=False, pad=12):
        if not hand:
            return None
        w = max(self.canvas.winfo_width(), 800)
        h = max(self.canvas.winfo_height(), 520)
        cw, ch = 70, 100
        n = len(hand)
        total_w = n * (cw + 4)
        x0 = (w - total_w) // 2
        y0 = h - ch - 30
        for k in range(n):
            cx = x0 + k * (cw + 4)
            if cx <= x <= cx + cw and (y0 - pad) <= y <= (y0 + ch):
                return k
        return None

    def table_card_at(self, x, y, pad=12):
        w = max(self.canvas.winfo_width(), 800)
        h = max(self.canvas.winfo_height(), 520)
        cw, ch = 70, 100
        n = len(self.table)
        if not n:
            return None
        tw = n * (cw + 8)
        x0 = (w - tw) // 2
        y0 = h // 2 - ch // 2
        for k in range(n):
            cx = x0 + k * (cw + 8)
            if cx <= x <= cx + cw and (y0 - pad) <= y <= (y0 + ch):
                return k
        return None


if __name__ == "__main__":
    root = tk.Tk()
    root.geometry("900x680")
    app = CardsApp(root)
    root.bind("<Configure>", lambda e: app.draw() if e.widget is root else None)
    root.mainloop()