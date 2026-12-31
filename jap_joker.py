import tkinter as tk
from tkinter import messagebox
import random
import json

import cards
from cards import CARD_W, CARD_H

SUITS = ["♠", "♥", "♦", "♣"]
RED = {"♥", "♦"}
RANKS = ["6", "7", "8", "9", "10", "J", "Q", "K", "A"]
RANK_VALUE = {r: i for i, r in enumerate(RANKS)}
SUIT_FILE = {"♠": "S", "♥": "H", "♦": "D", "♣": "C"}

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
        self.root.geometry("1100x920")

        self.target = 11
        self.scores = [0, 0]
        self.names = ["Вы", "Тануки"]

        self.hands = [[], []]
        self.stacks = [[], []]
        self.remaining_deck = []
        self.trump = None
        self.named_suit = None
        self.first_player = random.randrange(2)
        self.leader = None
        self.turn = None
        self.first_trick = True
        self.table = []
        self.trick_no = 0
        self.tricks = []
        self.phase = "idle"

        self.selected_stack = None
        self.selected_hand = None
        self._pending_joker = None
        self._suit_buttons = []
        self._trump_buttons = []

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
        tk.Button(top, text="Сохранить", command=self.save_game).pack(side="right", padx=2)
        tk.Button(top, text="Загрузить", command=self.load_game).pack(side="right", padx=2)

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
            text=f"Вы: {self.scores[0]}   |   Тануки: {self.scores[1]}   (цель {self.target})"
        )

    def set_actions(self, label, buttons=None):
        self.action_label.config(text=label)
        for w in self.action_buttons.winfo_children():
            w.destroy()
        if buttons:
            for text, cmd in buttons:
                tk.Button(self.action_buttons, text=text, command=cmd,
                          font=("TkDefaultFont", 12, "bold"),
                          padx=10, pady=8, wraplength=260,
                          justify="left", anchor="w").pack(fill="x", pady=2)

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
        self.named_suit = None
        self.first_trick = True
        self.selected_hand = None
        self.selected_stack = None
        self._pending_joker = None

        fp = self.first_player
        self.hands[fp] = [deck.pop() for _ in range(4)]
        self.remaining_deck = deck
        self.phase = "trump"
        self.leader = fp
        self.turn = fp

        self.draw()
        self.update_score()

        if fp == 0:
            self.set_actions("Выберите козырь:")
            self.show_trump_buttons()
        else:
            self.set_actions("Тануки выбирает козырь…")
            self.root.after(500, self._computer_choose_trump)

    def _computer_choose_trump(self):
        fp = self.first_player
        counts = {s: sum(1 for c in self.hands[fp] if c[1] == s) for s in SUITS}
        suit = max(SUITS, key=lambda s: counts[s])
        self.choose_trump(suit)

    def _suit_block(self, on_click, bottom_text, bottom_cmd):
        for w in self.action_buttons.winfo_children():
            w.destroy()
        block = tk.Frame(self.action_buttons)
        block.pack(anchor="w")
        row1 = tk.Frame(block)
        row1.pack(anchor="w")
        row2 = tk.Frame(block)
        row2.pack(anchor="w")
        for i, s in enumerate(SUITS):
            parent = row1 if i < 2 else row2
            tk.Button(parent, text=s, width=4, height=2,
                      font=("TkDefaultFont", 18, "bold"),
                      command=lambda suit=s: on_click(suit)).pack(side="left", padx=4, pady=4)
        tk.Button(block, text=bottom_text, font=("TkDefaultFont", 12, "bold"),
                  command=bottom_cmd).pack(fill="x", pady=(6, 2))

    def show_trump_buttons(self):
        self._suit_block(self.choose_trump, "Без козыря",
                         lambda: self.choose_trump(None))

    def choose_trump(self, suit):
        self.trump = suit
        self.log_msg(f"Козырь: {suit if suit else 'Без козыря'}")
        self.set_actions("")

        fp = self.first_player
        while len(self.hands[fp]) < 8:
            self.hands[fp].append(self.remaining_deck.pop())
        other = 1 - fp
        self.hands[other] = [self.remaining_deck.pop() for _ in range(8)]

        for p in (0, 1):
            for _ in range(5):
                top = self.remaining_deck.pop()
                bottom = self.remaining_deck.pop()
                self.stacks[p].append([top, bottom])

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
        self.selected_hand = None
        self.selected_stack = None
        self._pending_joker = None
        if self.turn == 0:
            self.set_actions("Ваш ход — клик по карте")
            self.draw()
        else:
            self.set_actions("Ходит Тануки…")
            self.root.after(400, self.computer_move)

    def is_first_trick_hand_only(self, player):
        return self.first_trick and self.trick_no == 0

    def legal_cards(self, player):
        cards_list = []
        for i, c in enumerate(self.hands[player]):
            cards_list.append(("hand", i, c))
        if not self.is_first_trick_hand_only(player):
            for si, st in enumerate(self.stacks[player]):
                if st:
                    cards_list.append((("stack", si), 0, st[0]))
        return cards_list

    def playable(self, player):
        legal = self.legal_cards(player)
        jokers = [x for x in legal if is_joker(x[2])]
        if not self.table:
            return legal
        lead_card = self.table[0][1]
        if is_joker(lead_card):
            ns = self.named_suit
            if ns is None:
                return legal
            in_suit = [x for x in legal if x[2][1] == ns and not is_joker(x[2])]
            if in_suit:
                best = max(in_suit, key=lambda x: RANK_VALUE[x[2][0]])
                return [best] + jokers
            if self.trump is not None:
                trumps = [x for x in legal if x[2][1] == self.trump and not is_joker(x[2])]
                if trumps:
                    return trumps + jokers
            return legal
        lead_suit = lead_card[1]
        in_suit = [x for x in legal if x[2][1] == lead_suit and not is_joker(x[2])]
        if in_suit:
            return in_suit + jokers
        if self.trump is not None:
            trumps = [x for x in legal if x[2][1] == self.trump and not is_joker(x[2])]
            if trumps:
                return trumps + jokers
        return legal

    def on_click(self, event):
        if self.phase == "wait_clear":
            self.clear_table()
            return
        if self.phase != "play" or self.turn != 0:
            return
        if self.table and self.table[0][0] == 0:
            return

        idx = self.hand_card_at(event.x, event.y)
        if idx is not None:
            self.selected_hand = idx
            self.selected_stack = None
            self.confirm_play()
            return
        si = self.stack_card_at(event.x, event.y, 0)
        if si is not None:
            self.selected_stack = si
            self.selected_hand = None
            self.confirm_play()
            return

    def hand_card_at(self, x, y):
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

    def confirm_play(self):
        if self.phase != "play" or self.turn != 0:
            return
        if self.table and self.table[0][0] == 0:
            return
        card = None
        source = None
        if self.selected_hand is not None:
            card = self.hands[0][self.selected_hand]
            source = "hand"
        elif self.selected_stack is not None:
            si = self.selected_stack
            if self.stacks[0][si]:
                card = self.stacks[0][si][0]
                source = ("stack", si)
        if card is None:
            return
        if card not in [x[2] for x in self.playable(0)]:
            self.log_msg("Нельзя: ход не по правилам")
            return
        self.selected_hand = None
        self.selected_stack = None
        if is_joker(card) and not self.table:
            self.ask_named_suit(card, source)
            return
        self.play_card(0, source, card)

    def ask_named_suit(self, card, source):
        self._pending_joker = (card, source)
        self.set_actions("Выберите масть для джокера:")
        self.show_suit_buttons()

    def show_suit_buttons(self):
        self._suit_block(self.choose_named_suit, "Отмена",
                         self.cancel_named_suit)

    def choose_named_suit(self, suit):
        self.named_suit = suit
        card, source = self._pending_joker
        self._pending_joker = None
        self.set_actions("")
        self.play_card(0, source, card)

    def cancel_named_suit(self):
        self._pending_joker = None
        self.set_actions("Ваш ход — клик по карте")

    def play_card(self, player, source, card):
        if source == "hand":
            self.hands[player].remove(card)
        else:
            si = source[1]
            self.stacks[player][si].pop(0)
        self.table.append((player, card))
        self.draw()

        if len(self.table) == 2:
            self.phase = "wait_clear"
            self.set_actions("Клик по столу — убрать карты")
            self.draw()
        else:
            self.turn = 1 - self.turn
            self.step_play()

    def clear_table(self):
        winner = self.trick_winner()
        cards_list = [c for _, c in self.table]
        self.tricks.append((winner, cards_list))
        self.log_msg(f"Взятка {self.trick_no + 1}: {self.names[winner]} "
                     f"({', '.join(card_str(c) for c in cards_list)})")
        self.trick_no += 1
        self.table = []
        self.first_trick = False
        self.named_suit = None
        self.turn = winner
        self.leader = winner
        self.phase = "play"
        self.set_actions("")
        self.draw()
        self.step_play()

    def trick_winner(self):
        p0, c0 = self.table[0]
        p1, c1 = self.table[1]

        if is_joker(c0) and is_joker(c1):
            return p1
        if is_joker(c0):
            if not is_joker(c1):
                r1, s1 = c1
                if self.trump is not None and s1 == self.trump and self.named_suit != self.trump:
                    return p1
            return p0
        if is_joker(c1):
            return p1

        lead_suit = c0[1]

        def key(card):
            r, s = card
            is_trump = (self.trump is not None and s == self.trump)
            if is_trump:
                return (2, RANK_VALUE[r])
            if s == lead_suit:
                return (1, RANK_VALUE[r])
            return (0, RANK_VALUE[r])

        if key(c1) > key(c0):
            return p1
        return p0

    def computer_move(self):
        p = self.turn
        options = self.playable(p)
        if not options:
            options = self.legal_cards(p)
        if not self.table:
            choice = min(options, key=lambda x: RANK_VALUE[x[2][0]] if not is_joker(x[2]) else 100)
        else:
            best = None
            for opt in options:
                src, idx, card = opt
                if self._beats(card, self.table[0][1]):
                    if best is None or (RANK_VALUE[card[0]] < RANK_VALUE[best[2][0]]
                                        if not is_joker(card) else False):
                        best = opt
            choice = best if best else min(
                options, key=lambda x: RANK_VALUE[x[2][0]] if not is_joker(x[2]) else 100)

        src, idx, card = choice
        if is_joker(card) and not self.table:
            if self.trump is not None:
                hand = self.hands[p]
                counts = {s: sum(1 for c in hand if c[1] == s) for s in SUITS}
                self.named_suit = max(SUITS, key=lambda s: counts[s])
            else:
                self.named_suit = random.choice(SUITS)
        self.play_card(p, src, card)

    def _beats(self, card, lead):
        if is_joker(card):
            return True
        if is_joker(lead):
            if self.named_suit is not None and self.trump is not None:
                r, s = card
                if s == self.trump and self.named_suit != self.trump:
                    return True
            return False
        r, s = card
        lr, ls = lead
        if s == ls:
            return RANK_VALUE[r] > RANK_VALUE[lr]
        if self.trump is not None and s == self.trump:
            return True
        return False

    # ---------- Подсчёт ----------
    def show_deal_result(self, before, delta, after, on_close):
        for w in self.action_buttons.winfo_children():
            w.destroy()
        self.action_label.config(text="Итог сдачи:")
        text = tk.Text(self.action_buttons, font=("Courier", 11),
                       width=36, height=5,
                       bg="#0e1220", fg="#cfcfcf",
                       highlightthickness=0, borderwidth=0)
        text.pack(fill="x", pady=4)
        text.insert("end", "Игрок     | До | Сдача | Итог\n")
        text.insert("end", "-" * 34 + "\n")
        for i in range(2):
            text.insert("end", f"{self.names[i]:<8} | {before[i]:>2} | "
                               f"{delta[i]:>+4} | {after[i]:>3}\n")
        text.config(state="disabled")
        tk.Button(self.action_buttons, text="OK", command=on_close,
                  font=("TkDefaultFont", 12, "bold")).pack(fill="x", pady=(4, 0))

    def finish_deal(self):
        counts = [0, 0]
        for w, _ in self.tricks:
            counts[w] += 1
        delta = [0, 0]
        if counts[0] > 9:
            delta[0] = counts[0] - 9
        elif counts[1] > 9:
            delta[1] = counts[1] - 9
        before = self.scores[:]
        for i in range(2):
            self.scores[i] += delta[i]
        after = self.scores[:]
        self.log_msg(f"Итог сдачи: Вы {delta[0]:+d}, Тануки {delta[1]:+d}")
        self.update_score()
        self.draw()

        def after_table():
            if max(self.scores) >= self.target:
                self.finish_game()
                return
            self.first_player = 1 - self.first_player
            self.root.after(600, self.new_deal)

        self.show_deal_result(before, delta, after, after_table)

    def finish_game(self):
        self.phase = "over"
        winner = 0 if self.scores[0] > self.scores[1] else 1
        msg = ("Игра окончена!\n"
               f"Вы: {self.scores[0]}\nТануки: {self.scores[1]}\n\n"
               f"Победитель: {self.names[winner]}")
        messagebox.showinfo("Японский джокер", msg)
        self.set_actions("")

    def restart(self):
        self.scores = [0, 0]
        self.first_player = random.randrange(2)
        self.log.config(state="normal")
        self.log.delete("1.0", "end")
        self.log.config(state="disabled")
        self.new_deal()

    # ---------- Сохранение / загрузка ----------
    def serialize_state(self):
        def c2s(c):
            return f"{c[0]}|{c[1]}"
        return {
            "target": self.target,
            "scores": self.scores,
            "hands": [[c2s(c) for c in h] for h in self.hands],
            "stacks": [[[c2s(c) for c in st] for st in stacks_p] for stacks_p in self.stacks],
            "remaining_deck": [c2s(c) for c in self.remaining_deck],
            "trump": self.trump,
            "named_suit": self.named_suit,
            "first_player": self.first_player,
            "leader": self.leader,
            "turn": self.turn,
            "first_trick": self.first_trick,
            "table": [[p, c2s(c)] for p, c in self.table],
            "trick_no": self.trick_no,
            "tricks": [[w, [c2s(c) for c in cards_list]] for w, cards_list in self.tricks],
            "phase": self.phase,
            "selected_hand": self.selected_hand,
            "selected_stack": self.selected_stack,
        }

    def save_game(self, path="joker_save.json"):
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(self.serialize_state(), f, ensure_ascii=False, indent=2)
            self.log_msg(f"Игра сохранена в {path}")
        except Exception as e:
            messagebox.showerror("Ошибка сохранения", str(e))

    def load_game(self, path="joker_save.json"):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception as e:
            messagebox.showerror("Ошибка загрузки", str(e))
            return

        def s2c(s):
            r, suit = s.split("|")
            return (r, suit)

        self.target = data["target"]
        self.target_var.set(str(self.target))
        self.scores = data["scores"]
        self.hands = [[s2c(c) for c in h] for h in data["hands"]]
        self.stacks = [[[s2c(c) for c in st] for st in stacks_p]
                       for stacks_p in data["stacks"]]
        self.remaining_deck = [s2c(c) for c in data["remaining_deck"]]
        self.trump = data["trump"]
        self.named_suit = data["named_suit"]
        self.first_player = data["first_player"]
        self.leader = data["leader"]
        self.turn = data["turn"]
        self.first_trick = data["first_trick"]
        self.table = [[p, s2c(c)] for p, c in data["table"]]
        self.trick_no = data["trick_no"]
        self.tricks = [[w, [s2c(c) for c in cards_list]]
                       for w, cards_list in data["tricks"]]
        self.phase = data["phase"]
        self.selected_hand = data["selected_hand"]
        self.selected_stack = data["selected_stack"]
        self._pending_joker = None

        self.update_score()
        self.draw()
        self.set_actions("")
        self.log_msg("Игра загружена")

        if self.phase == "play":
            self.step_play()
        elif self.phase == "wait_clear":
            self.set_actions("Клик по столу — убрать карты")
        elif self.phase == "trump":
            if self.first_player == 0:
                self.set_actions("Выберите козырь:")
                self.show_trump_buttons()
            else:
                self.set_actions("Тануки выбирает козырь…")
                self.root.after(500, self._computer_choose_trump)

    # ---------- Отрисовка ----------
    def draw(self):
        self.canvas.delete("all")
        w = max(self.canvas.winfo_width(), 800)
        h = max(self.canvas.winfo_height(), 520)

        self.canvas.create_text(w // 2, 15, text=self.names[1], fill="white",
                                font=("TkDefaultFont", 11, "bold"))
        self.canvas.create_text(w // 2, h - 15, text=self.names[0], fill="white",
                                font=("TkDefaultFont", 11, "bold"))

        if self.trump is not None:
            self.canvas.create_text(10, 10, text=f"Козырь: {self.trump}",
                                    fill="#ff9800", anchor="nw",
                                    font=("TkDefaultFont", 13, "bold"))
        elif self.phase == "play":
            self.canvas.create_text(10, 10, text="Козырь: нет",
                                    fill="#ff9800", anchor="nw",
                                    font=("TkDefaultFont", 13, "bold"))

        my_tricks = sum(1 for w_, _ in self.tricks if w_ == 0)
        tanuki_tricks = sum(1 for w_, _ in self.tricks if w_ == 1)
        self.canvas.create_text(10, 34,
                                text=f"Взятки: Вы {my_tricks} / Тануки {tanuki_tricks}",
                                fill="#ffffff", anchor="nw",
                                font=("TkDefaultFont", 11, "bold"))

        if self.table:
            for i, (p, card) in enumerate(self.table):
                x = w // 2 - CARD_W // 2 + (i - 0.5) * (CARD_W + 10)
                y = h // 2 - CARD_H // 2
                cards.draw_card(self.canvas, x, y, card[0],
                                SUIT_FILE.get(card[1], card[1]), CARD_W, CARD_H)

        hand_w, hand_h = CARD_W // 2, CARD_H // 2
        n_hand = len(self.hands[1])
        if n_hand:
            step = hand_w // 2
            total = step * (n_hand - 1) + hand_w
            x0 = (w - total) // 2
            y0 = 30
            for k in range(n_hand):
                cards.draw_back(self.canvas, x0 + k * step, y0, hand_w, hand_h)

        stack_w, stack_h = 70, 110
        n_st = len(self.stacks[1])
        if n_st:
            step = stack_w + 12
            total = step * (n_st - 1) + stack_w
            x0 = (w - total) // 2
            y0 = 30 + hand_h + 16
            for k, st in enumerate(self.stacks[1]):
                if st:
                    if len(st) > 1:
                        cards.draw_back(self.canvas, x0 + k * step + 3, y0 + 5,
                                        stack_w, stack_h)
                    top = st[0]
                    cards.draw_card(self.canvas, x0 + k * step, y0,
                                    top[0], SUIT_FILE.get(top[1], top[1]),
                                    stack_w, stack_h)

        n = len(self.stacks[0])
        if n:
            step = CARD_W + 20
            total = n * step - 20
            x0 = (w - total) // 2
            y0 = h - CARD_H - 30 - 140
            for k, st in enumerate(self.stacks[0]):
                if st:
                    if len(st) > 1:
                        cards.draw_back(self.canvas, x0 + k * step + 4, y0 + 6,
                                        CARD_W, CARD_H)
                    top = st[0]
                    cards.draw_card(self.canvas, x0 + k * step, y0,
                                    top[0], SUIT_FILE.get(top[1], top[1]),
                                    CARD_W, CARD_H,
                                    highlight=(self.selected_stack == k))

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


if __name__ == "__main__":
    root = tk.Tk()
    root.geometry("1100x920")
    app = JokerApp(root)
    root.mainloop()