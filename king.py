import tkinter as tk
from tkinter import messagebox
import random
import json

import cards
from cards import CARD_W, CARD_H

SUITS = ["♠", "♥", "♦", "♣"]
RED = {"♥", "♦"}
RANKS = ["7", "8", "9", "10", "J", "Q", "K", "A"]
RANK_VALUE = {r: i for i, r in enumerate(RANKS)}

SYMBOLS = {"J": "⚔", "Q": "👩", "K": "👑", "A": "1"}
SUIT_ORDER = {"♠": 0, "♥": 1, "♦": 2, "♣": 3}
SUIT_FILE = {"♠": "S", "♥": "H", "♦": "D", "♣": "C"}
SUIT_NAMES = {"♠": "Пики", "♥": "Червы", "♦": "Бубны", "♣": "Трефы"}

CONTRACTS = [
    ("no_tricks", "Не брать взяток"),
    ("no_hearts", "Не брать червей"),
    ("no_jacks", "Не брать вальтов"),
    ("no_queens", "Не брать дам"),
    ("no_king", "Не брать Кинга (К♥)"),
    ("no_last2", "Не брать 2 последние взятки"),
    ("take1", "Брать взятки ×1"),
    ("take2", "Брать взятки ×2"),
    ("take3", "Брать взятки ×3"),
]
TAKE_MULT = {"take1": 1, "take2": 2, "take3": 3}

CONTRACT_NAME_CLASSIC = {c[0]: c[1] for c in CONTRACTS}
CONTRACT_NAME_CLASSIC.update({
    "take1": "Козырь",
    "take2": "Козырь",
    "take3": "Козырь",
})
CONTRACT_NAME_ALT = {c[0]: c[1] for c in CONTRACTS}
CONTRACT_NAME_ALT.update({
    "take1": "Козырь",
    "take2": "Козырь ×2",
    "take3": "Козырь ×3",
})


def contract_name(code, variant):
    if variant == "alt":
        return CONTRACT_NAME_ALT.get(code, code)
    return CONTRACT_NAME_CLASSIC.get(code, code)


def sort_hand(hand):
    return sorted(hand, key=lambda c: (SUIT_ORDER[c[1]], RANK_VALUE[c[0]]))


def make_deck():
    deck = [(r, s) for s in SUITS for r in RANKS]
    random.shuffle(deck)
    return deck


def card_text(rank, suit):
    sym = SYMBOLS.get(rank, rank)
    return f"{sym}{suit}"


def card_str(card):
    return card_text(*card)


class KingApp:
    def __init__(self, root, on_exit=None):
        self.root = root
        self.on_exit = on_exit
        self.root.geometry("1100x820")
        self.root.title("Кинг — модифицированный")

        self.names = ["Вы", "Нарада", "Нанди"]
        self.scores = [0, 0, 0]
        self.played = [set(), set(), set()]
        self.total_deals = 0
        self.max_deals = 27

        self.rules_variant = "classic"
        self.first_chooser_setting = "Случайно"

        self.dealer = 0
        self.chooser = 0

        self.hands = [[], [], []]
        self.kitty = []
        self.contract = None
        self.trump = None
        self.declarer = None
        self.table = []
        self.leader = None
        self.turn = None
        self.trick_no = 0
        self.tricks = []
        self.phase = "idle"

        self.selected_card = None
        self.hover_index = None
        self.king_owner = None

        self.discarded = []
        self.kitty_highlight = []

        self._build_ui()
        self.dealer = (self.pick_first_chooser() - 1) % 3
        self.new_deal()

    # ---------- UI ----------
    def _build_ui(self):
        top = tk.Frame(self.root, padx=8, pady=6)
        top.pack(fill="x")
        self.info = tk.Label(top, text="", font=("TkDefaultFont", 11, "bold"))
        self.info.pack(side="left")
        self.score_label = tk.Label(top, text="", font=("TkDefaultFont", 11))
        self.score_label.pack(side="right")

        settings = tk.Frame(self.root, padx=8, pady=2)
        settings.pack(fill="x")

        tk.Label(settings, text="Правила:", font=("TkDefaultFont", 10)).pack(side="left")
        self.variant_var = tk.StringVar(value="Классика")
        self.variant_menu = tk.OptionMenu(settings, self.variant_var,
                                          "Классика", "Альтернатива",
                                          command=self.on_variant_change)
        self.variant_menu.pack(side="left", padx=(2, 12))

        tk.Label(settings, text="Первый ход:", font=("TkDefaultFont", 10)).pack(side="left")
        self.first_var = tk.StringVar(value=self.first_chooser_setting)
        self.first_menu = tk.OptionMenu(settings, self.first_var,
                                        "Вы", "Нарада", "Нанди", "Случайно",
                                        command=self.on_first_change)
        self.first_menu.pack(side="left", padx=(2, 12))

        tk.Button(settings, text="Сохранить", command=self.save_game).pack(side="right", padx=2)
        tk.Button(settings, text="Загрузить", command=self.load_game).pack(side="right", padx=2)
        tk.Button(settings, text="Меню", command=self.exit_to_menu).pack(side="right", padx=2)

        main = tk.Frame(self.root)
        main.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        self.canvas = tk.Canvas(main, bg="#1e5c3a", highlightthickness=0)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.canvas.bind("<Button-1>", self.on_click)
        self.canvas.bind("<Motion>", self.on_motion)
        self.canvas.bind("<Leave>", lambda e: self.set_hover_none())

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
    def set_hover_none(self):
        if getattr(self, "hover_index", None) is not None:
            self.hover_index = None
            self.draw()

    def card_at(self, x, y, hand, bottom=False):
        if not hand:
            return None
        w = max(self.canvas.winfo_width(), 800)
        h = max(self.canvas.winfo_height(), 520)
        cw, ch = CARD_W, CARD_H
        n = len(hand)
        total_w = n * (cw + 4)
        x0 = (w - total_w) // 2
        y0 = h - ch - 30
        for k in range(n):
            cx = x0 + k * (cw + 4)
            if cx <= x <= cx + cw and y0 <= y <= y0 + ch:
                return k
        return None

    def on_motion(self, event):
        if self.phase != "play" and not (self.phase == "discard" and self.declarer == 0):
            return
        idx = self.card_at(event.x, event.y, self.hands[0], bottom=True)
        if idx != getattr(self, "hover_index", None):
            self.hover_index = idx
            self.draw()

    def log_msg(self, text):
        self.log.config(state="normal")
        self.log.insert("end", text + "\n")
        self.log.see("end")
        self.log.config(state="disabled")

    def set_actions(self, label, buttons):
        self.action_label.config(text=label)
        for w in self.action_buttons.winfo_children():
            w.destroy()
        for text, cmd in buttons:
            tk.Button(self.action_buttons, text=text, command=cmd,
                      font=("TkDefaultFont", 12, "bold"),
                      padx=10, pady=8, wraplength=260,
                      justify="left", anchor="w").pack(fill="x", pady=2)

    def update_score(self):
        self.score_label.config(
            text="   |   ".join(f"{self.names[i]}: {self.scores[i]}" for i in range(3))
        )

    def forbidden_discard(self, card, contract):
        r, s = card
        if contract == "no_hearts":
            return s == "♥"
        if contract == "no_queens":
            return r == "Q"
        if contract == "no_jacks":
            return r == "J"
        if contract == "no_king":
            return (r, s) == ("K", "♥")
        if contract in TAKE_MULT:
            if self.trump is not None and s == self.trump:
                return True
        return False

    # ---------- Настройки ----------
    def exit_to_menu(self):
        if self.on_exit:
            self.on_exit()

    def on_variant_change(self, value):
        new_variant = "alt" if value == "Альтернатива" else "classic"
        if new_variant == self.rules_variant:
            return
        if not messagebox.askyesno(
                "Смена правил",
                "Смена варианта правил начнёт новую игру. Текущая партия будет потеряна. "
                "Продолжить?"
        ):
            self.variant_var.set("Альтернатива" if self.rules_variant == "alt" else "Классика")
            return
        self.rules_variant = new_variant
        self.log_msg(f"Вариант правил: {'Альтернатива' if new_variant == 'alt' else 'Классика'}")
        self.restart()

    def on_first_change(self, value):
        if value == self.first_chooser_setting:
            return
        if not messagebox.askyesno(
                "Смена первого хода",
                "Смена первого хода начнёт новую игру. Текущая партия будет потеряна. "
                "Продолжить?"
        ):
            self.first_var.set(self.first_chooser_setting)
            return
        self.first_chooser_setting = value
        self.log_msg(f"Первый ход: {value}")
        self.restart()

    def pick_first_chooser(self):
        mapping = {"Вы": 0, "Нарада": 1, "Нанди": 2}
        if self.first_chooser_setting in mapping:
            return mapping[self.first_chooser_setting]
        return random.randrange(3)

    # ---------- Новая сдача ----------
    def new_deal(self):
        if self.total_deals >= self.max_deals:
            self.finish_game()
            return

        deck = make_deck()
        self.hands = [deck[0:10], deck[10:20], deck[20:30]]
        self.hands[0] = sort_hand(self.hands[0])
        self.kitty = deck[30:32]
        self.table = []
        self.tricks = []
        self.trick_no = 0
        self.selected_card = None
        self.contract = None
        self.trump = None
        self.king_owner = None
        self.discarded = []
        self.kitty_highlight = []

        self.chooser = (self.dealer + 1) % 3
        self.declarer = self.chooser

        self.info.config(
            text=f"Сдача {self.total_deals + 1}/27   |   Сдаёт: {self.names[self.dealer]}   |   "
                 f"Контракт выбирает: {self.names[self.chooser]}"
        )
        self.update_score()
        self.draw()
        self.begin_choose()

    # ---------- Выбор контракта ----------
    def choose_contract_computer(self, chooser):
        hand = self.hands[chooser]
        avail = [c for c in CONTRACTS if c[0] not in self.played[chooser]]
        if not avail:
            return None

        # подсчёт карт
        hearts = sum(1 for c in hand if c[1] == "♥")
        jacks = sum(1 for c in hand if c[0] == "J")
        queens = sum(1 for c in hand if c[0] == "Q")
        has_king = ("K", "♥") in hand
        # «старшие» карты (A, K, Q, J) — для взяток
        high = sum(1 for c in hand if RANK_VALUE[c[0]] >= RANK_VALUE["J"])
        # масть с наибольшим количеством (для козыря)
        suit_counts = {s: sum(1 for c in hand if c[1] == s) for s in SUITS}
        best_suit = max(SUITS, key=lambda s: suit_counts[s])
        trump_cards = suit_counts[best_suit]

        def score(code):
            if code == "no_tricks":
                return -high * 2          # меньше старших — лучше
            if code == "no_hearts":
                return -hearts * 3        # меньше червей — лучше
            if code == "no_jacks":
                return -jacks * 3         # меньше вальтов — лучше
            if code == "no_queens":
                return -queens * 3        # меньше дам — лучше
            if code == "no_king":
                return -10 if has_king else 0   # К♥ — плохо
            if code == "no_last2":
                return -high * 0.5        # нейтрально, но старшие — риск
            if code in TAKE_MULT:
                return high * 1.5 + trump_cards * 1.0  # больше старших/козыря — лучше
            return 0

        best = max(avail, key=lambda c: score(c[0]))
        return best[0]

    def begin_choose(self):
        self.phase = "choose"
        chooser = self.chooser
        avail = [c for c in CONTRACTS if c[0] not in self.played[chooser]]

        if chooser == 0:
            btns = [(contract_name(c[0], self.rules_variant),
                     lambda code=c[0]: self.ask_contract(code)) for c in avail]
            self.set_actions("Выберите контракт:", btns)
        else:
            code = random.choice(avail)[0]
            self.set_actions(f"{self.names[chooser]} выбирает контракт…", [])
            self.root.after(400, lambda: self.choose_contract(code))

    def ask_contract(self, code):
        name = contract_name(code, self.rules_variant)
        if not messagebox.askyesno("Подтверждение", f"Выбрать контракт «{name}»?"):
            return
        self.choose_contract(code)

    def choose_contract(self, code):
        self.contract = code
        self.log_msg(f"Контракт: {contract_name(code, self.rules_variant)} "
                     f"(выбрал {self.names[self.chooser]})")
        self.set_actions("", [])

        if code in TAKE_MULT:
            self.begin_choose_trump()
            return

        self.trump = None
        self.after_contract_chosen()

    def begin_choose_trump(self):
        chooser = self.chooser
        if chooser == 0:
            self.action_label.config(text="Выберите козырь:")
            for w in self.action_buttons.winfo_children():
                w.destroy()
            row1 = tk.Frame(self.action_buttons)
            row1.pack(anchor="w")
            row2 = tk.Frame(self.action_buttons)
            row2.pack(anchor="w")
            for i, s in enumerate(SUITS):
                parent = row1 if i < 2 else row2
                tk.Button(parent, text=s, width=4, height=2,
                          font=("TkDefaultFont", 18, "bold"),
                          command=lambda suit=s: self.choose_trump(suit)).pack(side="left", padx=4, pady=4)
        else:
            hand = self.hands[chooser]
            counts = {s: sum(1 for c in hand if c[1] == s) for s in SUITS}
            suit = max(SUITS, key=lambda s: counts[s])
            self.set_actions(f"{self.names[chooser]} назначает козырь…", [])
            self.root.after(400, lambda: self.choose_trump(suit))

    def choose_trump(self, suit):
        self.trump = suit
        self.log_msg(f"Козырь: {SUIT_NAMES.get(suit, suit)} (назначил {self.names[self.chooser]})")
        self.set_actions("", [])
        self.after_contract_chosen()

    def after_contract_chosen(self):
        kitty_cards = list(self.kitty)
        self.hands[self.declarer].extend(self.kitty)
        self.kitty = []
        self.hands[0] = sort_hand(self.hands[0])
        self.kitty_highlight = []
        if self.declarer == 0:
            for i, c in enumerate(self.hands[0]):
                if c in kitty_cards:
                    self.kitty_highlight.append(i)
        self.draw()
        self.begin_discard()

    # ---------- Снос прикупа ----------
    def begin_discard(self):
        self.phase = "discard"
        d = self.declarer
        if d == 0:
            self.set_actions("Снесите 2 карты (клик по карте в руке):", [])
            self.draw()
        else:
            self.root.after(400, self.computer_discard)

    def computer_discard(self):
        d = self.declarer
        hand = self.hands[d]
        allowed = [c for c in hand if not self.forbidden_discard(c, self.contract)]
        if len(allowed) < 2:
            allowed = hand[:]
        to_discard = random.sample(allowed, 2)
        for c in to_discard:
            hand.remove(c)
        self.hands[0] = sort_hand(self.hands[0])
        self.start_play()

    def on_click(self, event):
        if self.phase == "wait_clear":
            self.clear_table()
            return

        if self.phase == "discard_done" and self.declarer == 0:
            idx = self.card_at(event.x, event.y, self.hands[0], bottom=True)
            if idx is None:
                return
            card = self.hands[0][idx]
            if self.contract in ("no_hearts", "no_king") and card[1] == "♥":
                if any(c[1] != "♥" for c in self.hands[0]):
                    self.log_msg("Нельзя: ход с червей запрещён")
                    return
            self.discarded = []
            self.start_play()
            self.play_card(0, idx)
            return

        if self.phase == "discard" and self.declarer == 0:
            idx = self.card_at(event.x, event.y, self.hands[0], bottom=True)
            if idx is not None:
                card = self.hands[0][idx]
                if self.forbidden_discard(card, self.contract):
                    self.log_msg(f"Нельзя сносить {card_str(card)} по контракту")
                    return
                self.hands[0].pop(idx)
                self.discarded.append(card)
                self.hands[0] = sort_hand(self.hands[0])
                self.log_msg(f"Вы сносите: {card_str(card)}")
                self.draw()
                if len(self.hands[0]) == 10:
                    self.phase = "discard_done"
                    self.show_discard_done_buttons()
                return

        elif self.phase == "play" and self.turn == 0:
            idx = self.card_at(event.x, event.y, self.hands[0], bottom=True)
            if idx is None:
                return
            card = self.hands[0][idx]
            if not self.is_legal(0, card):
                self.log_msg("Нельзя: ход не по правилам")
                return
            self.play_card(0, idx)

    def show_discard_done_buttons(self):
        self.set_actions("Снос сделан. Клик по карте в руке — начать розыгрыш.", [
            ("Вернуть снос", self.undo_discard),
        ])

    def undo_discard(self):
        if self.phase != "discard_done":
            return
        self.hands[0].extend(self.discarded)
        self.discarded = []
        self.hands[0] = sort_hand(self.hands[0])
        self.phase = "discard"
        self.set_actions("Снесите 2 карты (клик по карте в руке):", [])
        self.draw()

    # ---------- Розыгрыш ----------
    def start_play(self):
        self.phase = "play"
        self.leader = self.chooser
        self.turn = self.leader
        self.table = []
        self.trick_no = 0
        self.selected_card = None
        self.discarded = []
        self.kitty_highlight = []

        self.king_owner = None
        for i in range(3):
            if ("K", "♥") in self.hands[i]:
                self.king_owner = i
                break

        self.set_actions("", [])
        self.draw()
        self.step_play()

    def step_play(self):
        if self.trick_no == 10:
            self.finish_deal()
            return
        # пропуск игроков с пустой рукой
        tries = 0
        while len(self.hands[self.turn]) == 0 and tries < 3:
            self.turn = (self.turn + 1) % 3
            tries += 1
        if self.turn == 0:
            self.set_actions("Ваш ход — клик по карте в руке", [])
            self.draw()
        else:
            self.set_actions(f"Ходит {self.names[self.turn]}…", [])
            self.root.after(350, self.computer_move)

    def is_legal(self, player, card):
        if not self.table:
            if self.contract in ("no_hearts", "no_king"):
                if card[1] == "♥":
                    hand = self.hands[player]
                    if any(c[1] != "♥" for c in hand):
                        return False
            return True

        suit = self.table[0][1][1]
        if card[1] == suit:
            return True
        hand = self.hands[player]

        if any(c[1] == suit for c in hand):
            return False

        if self.contract in TAKE_MULT:
            if self.trump is not None and any(c[1] == self.trump for c in hand):
                return card[1] == self.trump
        return True

    def play_card(self, player, idx):
        card = self.hands[player].pop(idx)
        self.table.append((player, card))
        self.draw()

        if len(self.table) == 3:
            self.phase = "wait_clear"
            self.set_actions("Клик по столу — убрать карты", [])
            self.draw()
        else:
            self.turn = (self.turn + 1) % 3
            self.step_play()

    def clear_table(self):
        winner = self.trick_winner()
        cards_list = [c for _, c in self.table]
        self.tricks.append((winner, cards_list))
        self.log_msg(f"Взятка {self.trick_no + 1}: берёт {self.names[winner]} "
                     f"({', '.join(card_str(c) for c in cards_list)})")
        self.trick_no += 1
        self.table = []
        self.turn = winner
        self.leader = winner
        self.phase = "play"
        self.set_actions("", [])
        self.draw()

        if self.should_finish_early():
            self.log_msg("Розыгрыш завершён досрочно")
            self.finish_deal()
            return

        self.step_play()

    def should_finish_early(self):
        contract = self.contract
        all_cards = []
        for _, cards_list in self.tricks:
            all_cards.extend(cards_list)

        if contract == "no_hearts":
            return sum(1 for c in all_cards if c[1] == "♥") == 8
        if contract == "no_jacks":
            return sum(1 for c in all_cards if c[0] == "J") == 4
        if contract == "no_queens":
            return sum(1 for c in all_cards if c[0] == "Q") == 4
        if contract == "no_king":
            king_idx = None
            for i, (_, cards_list) in enumerate(self.tricks):
                if ("K", "♥") in cards_list:
                    king_idx = i
                    break
            if king_idx is None:
                return False
            if self.rules_variant == "classic":
                return True
            if king_idx == len(self.tricks) - 1:
                return self.trick_no == 10
            return len(self.tricks) > king_idx + 1
        return False

    def trick_winner(self):
        lead_suit = self.table[0][1][1]
        best = None
        best_key = None
        for p, card in self.table:
            r, s = card
            is_trump = (self.trump is not None and s == self.trump)
            if is_trump:
                key = (2, RANK_VALUE[r])
            elif s == lead_suit:
                key = (1, RANK_VALUE[r])
            else:
                key = (0, RANK_VALUE[r])
            if best_key is None or key > best_key:
                best_key = key
                best = p
        return best

    def computer_move(self):
        p = self.turn
        hand = self.hands[p]
        legal = [i for i, c in enumerate(hand) if self.is_legal(p, c)]
        if not legal:
            legal = list(range(len(hand)))
        idx = self.choose_computer_card(p, legal)
        self.play_card(p, idx)

    def choose_computer_card(self, p, legal):
        hand = self.hands[p]
        contract = self.contract

        def danger(card):
            r, s = card
            d = 0
            if contract == "no_hearts":
                d += 3 if (r, s) == ("K", "♥") else (1 if s == "♥" else 0)
            elif contract == "no_jacks" and r == "J":
                d += 2
            elif contract == "no_queens" and r == "Q":
                d += 4 if s == "♠" else 2
            elif contract == "no_king" and (r, s) == ("K", "♥"):
                d += 10
            elif contract == "no_tricks":
                d += RANK_VALUE[r] / 10.0
            return d

        if self.table:
            lead_suit = self.table[0][1][1]
            in_suit = [i for i in legal if hand[i][1] == lead_suit]
            if in_suit:
                if contract.startswith("take"):
                    return max(in_suit, key=lambda i: RANK_VALUE[hand[i][0]])
                else:
                    return min(in_suit, key=lambda i: RANK_VALUE[hand[i][0]])
            return max(legal, key=lambda i: danger(hand[i]))
        else:
            if contract.startswith("take"):
                return max(legal, key=lambda i: RANK_VALUE[hand[i][0]])
            else:
                return min(legal, key=lambda i: RANK_VALUE[hand[i][0]])

    # ---------- Подсчёт ----------
    def show_deal_table(self, before, delta, after):
        # очистить панель
        for w in self.action_buttons.winfo_children():
            w.destroy()
        # метка
        self.action_label.config(text="Итог сдачи:")
        # таблица — текстом (моноширинный)
        lines = []
        lines.append(f"{'Игрок':<10} {'До':>4} {'Сдача':>6} {'Итог':>5}")
        lines.append("-" * 32)
        for i in range(3):
            lines.append(f"{self.names[i]:<10} {before[i]:>4} {delta[i]:>+6} {after[i]:>5}")
        text = tk.Label(self.action_buttons, text="\n".join(lines),
                        font=("Courier", 11), justify="left", anchor="w",
                        bg=self.side_panel.cget("bg"))
        text.pack(anchor="w", pady=4)
        # кнопка "Продолжить"
        tk.Button(self.action_buttons, text="Продолжить",
                  command=self._after_deal_table,
                  font=("TkDefaultFont", 12, "bold"),
                  padx=10, pady=8).pack(fill="x", pady=4)

    def _after_deal_table(self):
        if self.total_deals >= self.max_deals:
            self.finish_game()
            return
        self.dealer = (self.dealer + 1) % 3
        self.root.after(600, self.new_deal)

    def finish_deal(self):
        contract = self.contract
        trick_counts = [0, 0, 0]
        for w, _ in self.tricks:
            trick_counts[w] += 1

        won_cards = [[], [], []]
        for w, cards_list in self.tricks:
            won_cards[w].extend(cards_list)

        delta = [0, 0, 0]

        if self.rules_variant == "classic":
            if contract == "no_tricks":
                for i in range(3):
                    delta[i] = -4 * trick_counts[i]
            elif contract == "no_hearts":
                for i in range(3):
                    for (r, s) in won_cards[i]:
                        if s == "♥":
                            delta[i] -= 5
            elif contract == "no_jacks":
                for i in range(3):
                    for (r, s) in won_cards[i]:
                        if r == "J":
                            delta[i] -= 10
            elif contract == "no_queens":
                for i in range(3):
                    for (r, s) in won_cards[i]:
                        if r == "Q":
                            delta[i] -= 10
            elif contract == "no_king":
                for i in range(3):
                    for (r, s) in won_cards[i]:
                        if (r, s) == ("K", "♥"):
                            delta[i] -= 40
            elif contract == "no_last2":
                last_two = self.tricks[-2:]
                for w, _ in last_two:
                    delta[w] -= 20
            elif contract in TAKE_MULT:
                for i in range(3):
                    delta[i] = trick_counts[i] * 8
        else:
            if contract == "no_tricks":
                for i in range(3):
                    delta[i] = -5 * trick_counts[i]
            elif contract == "no_hearts":
                for i in range(3):
                    for (r, s) in won_cards[i]:
                        if s == "♥":
                            delta[i] += -15 if r == "K" else -5
            elif contract == "no_jacks":
                jack_no = 0
                for w, cards_list in self.tricks:
                    for (r, s) in cards_list:
                        if r == "J":
                            jack_no += 1
                            delta[w] -= 5 * jack_no
            elif contract == "no_queens":
                for i in range(3):
                    for (r, s) in won_cards[i]:
                        if r == "Q":
                            delta[i] += -20 if s == "♠" else -10
            elif contract == "no_king":
                king_idx = None
                king_winner = None
                for idx, (w, cards_list) in enumerate(self.tricks):
                    if ("K", "♥") in cards_list:
                        king_idx = idx
                        king_winner = w
                        break
                if king_winner is not None:
                    if king_winner == self.king_owner:
                        delta[king_winner] -= 50
                    else:
                        if king_idx == len(self.tricks) - 1 and self.trick_no == 10:
                            delta[king_winner] -= 50
                        else:
                            delta[king_winner] -= 40
                            if king_idx + 1 < len(self.tricks):
                                next_winner = self.tricks[king_idx + 1][0]
                                delta[next_winner] -= 10
            elif contract == "no_last2":
                if len(self.tricks) >= 1:
                    delta[self.tricks[-1][0]] -= 30
                if len(self.tricks) >= 2:
                    delta[self.tricks[-2][0]] -= 20
            elif contract in TAKE_MULT:
                mult = TAKE_MULT[contract]
                for i in range(3):
                    delta[i] = trick_counts[i] * 5 * mult

        before = self.scores[:]
        for i in range(3):
            self.scores[i] += delta[i]
        after = self.scores[:]

        self.played[self.chooser].add(contract)
        self.total_deals += 1

        self.log_msg("Итог сдачи: " + ", ".join(
            f"{self.names[i]} {delta[i]:+d}" for i in range(3)
        ))
        self.update_score()
        self.draw()
        self.show_deal_table(before, delta, after)

    def finish_game(self):
        self.phase = "over"
        winner = max(range(3), key=lambda i: self.scores[i])
        msg = "Игра окончена!\n" + "\n".join(
            f"{self.names[i]}: {self.scores[i]}" for i in range(3)
        ) + f"\n\nПобедитель: {self.names[winner]}"
        messagebox.showinfo("Кинг", msg)
        self.set_actions("", [("Новая игра", self.restart)])

    def restart(self):
        self.scores = [0, 0, 0]
        self.played = [set(), set(), set()]
        self.dealer = (self.pick_first_chooser() - 1) % 3
        self.total_deals = 0
        self.log.config(state="normal")
        self.log.delete("1.0", "end")
        self.log.config(state="disabled")
        self.new_deal()

    # ---------- Сохранение / загрузка ----------
    def serialize_state(self):
        def card_to_str(card):
            return f"{card[0]}|{card[1]}"

        return {
            "rules_variant": self.rules_variant,
            "first_chooser_setting": self.first_chooser_setting,
            "scores": self.scores,
            "played": [sorted(list(s)) for s in self.played],
            "dealer": self.dealer,
            "total_deals": self.total_deals,
            "hands": [[card_to_str(c) for c in hand] for hand in self.hands],
            "kitty": [card_to_str(c) for c in self.kitty],
            "contract": self.contract,
            "chooser": self.chooser,
            "declarer": self.declarer,
            "trump": self.trump,
            "table": [[p, card_to_str(c)] for p, c in self.table],
            "tricks": [[w, [card_to_str(c) for c in cards_list]]
                       for w, cards_list in self.tricks],
            "trick_no": self.trick_no,
            "leader": self.leader,
            "turn": self.turn,
            "phase": self.phase,
            "king_owner": self.king_owner,
        }

    def save_game(self, path="king_save.json"):
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(self.serialize_state(), f, ensure_ascii=False, indent=2)
            self.log_msg(f"Игра сохранена в {path}")
        except Exception as e:
            messagebox.showerror("Ошибка сохранения", str(e))

    def load_game(self, path="king_save.json"):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception as e:
            messagebox.showerror("Ошибка загрузки", str(e))
            return

        def str_to_card(s):
            r, suit = s.split("|")
            return (r, suit)

        self.rules_variant = data.get("rules_variant", "classic")
        self.variant_var.set("Альтернатива" if self.rules_variant == "alt" else "Классика")
        self.first_chooser_setting = data.get("first_chooser_setting", "Случайно")
        self.first_var.set(self.first_chooser_setting)
        self.scores = data["scores"]
        self.played = [set(x) for x in data["played"]]
        self.dealer = data["dealer"]
        self.total_deals = data["total_deals"]
        self.hands = [[str_to_card(c) for c in hand] for hand in data["hands"]]
        self.kitty = [str_to_card(c) for c in data["kitty"]]
        self.contract = data["contract"]
        self.chooser = data["chooser"]
        self.declarer = data["declarer"]
        self.trump = data["trump"]
        self.table = [[p, str_to_card(c)] for p, c in data["table"]]
        self.tricks = [[w, [str_to_card(c) for c in cards_list]]
                       for w, cards_list in data["tricks"]]
        self.trick_no = data["trick_no"]
        self.leader = data["leader"]
        self.turn = data["turn"]
        self.phase = data["phase"]
        self.king_owner = data.get("king_owner")
        self.discarded = []
        self.kitty_highlight = []

        self.set_actions("", [])
        self.update_score()
        self.draw()
        self.log_msg("Игра загружена")

        if self.phase == "choose":
            self.begin_choose()
        elif self.phase == "discard":
            self.begin_discard()
        elif self.phase == "discard_done":
            self.show_discard_done_buttons()
        elif self.phase == "play":
            self.step_play()
        elif self.phase == "wait_clear":
            self.set_actions("Клик по столу — убрать карты", [])

    # ---------- Отрисовка ----------
    def draw(self):
        self.canvas.delete("all")
        w = max(self.canvas.winfo_width(), 800)
        h = max(self.canvas.winfo_height(), 520)
        cw, ch = CARD_W, CARD_H

        if self.contract:
            cname = contract_name(self.contract, self.rules_variant)
            if self.trump:
                trump_str = f"   |   Козырь: {SUIT_NAMES.get(self.trump, self.trump)}"
            else:
                trump_str = ""
            self.canvas.create_text(
                10, 10,
                text=f"Контракт: {cname}{trump_str}",
                fill="#ff9800",
                font=("TkDefaultFont", 13, "bold"),
                anchor="nw"
            )
        else:
            self.canvas.create_text(
                10, 10,
                text="Контракт ещё не выбран",
                fill="#cccccc",
                font=("TkDefaultFont", 10),
                anchor="nw"
            )

        if self.contract:
            lines = []
            if self.contract == "no_tricks" or self.contract in TAKE_MULT:
                counts = [0, 0, 0]
                for w_, _ in self.tricks:
                    counts[w_] += 1
                lines.append("Взятки: " + " | ".join(
                    f"{self.names[i]} {counts[i]}" for i in range(3)))
            elif self.contract == "no_hearts":
                counts = [0, 0, 0]
                for w_, cards_list in self.tricks:
                    for (r, s) in cards_list:
                        if s == "♥":
                            counts[w_] += 1
                lines.append("Черви: " + " | ".join(
                    f"{self.names[i]} {counts[i]}" for i in range(3)))
            elif self.contract == "no_jacks":
                counts = [0, 0, 0]
                for w_, cards_list in self.tricks:
                    for (r, s) in cards_list:
                        if r == "J":
                            counts[w_] += 1
                lines.append("Вальты: " + " | ".join(
                    f"{self.names[i]} {counts[i]}" for i in range(3)))
            elif self.contract == "no_queens":
                counts = [0, 0, 0]
                for w_, cards_list in self.tricks:
                    for (r, s) in cards_list:
                        if r == "Q":
                            counts[w_] += 1
                lines.append("Дамы: " + " | ".join(
                    f"{self.names[i]} {counts[i]}" for i in range(3)))
            if lines:
                self.canvas.create_text(
                    10, 32,
                    text="   ".join(lines),
                    fill="#ffffff",
                    font=("TkDefaultFont", 11, "bold"),
                    anchor="nw"
                )

        # масть хода — справа вверху, крупнее
        if self.table:
            lead_suit = self.table[0][1][1]
            self.canvas.create_text(
                w - 10, 10,
                text=f"Масть хода: {lead_suit}",
                fill="#ffe082",
                font=("TkDefaultFont", 16, "bold"),
                anchor="ne"
            )

        self.canvas.create_text(w // 2, 20, text=self.names[2], fill="white",
                                font=("TkDefaultFont", 11, "bold"))
        self.canvas.create_text(20, h // 2, text=self.names[1], fill="white",
                                font=("TkDefaultFont", 11, "bold"), angle=90)
        self.canvas.create_text(w // 2, h - 20, text=self.names[0], fill="white",
                                font=("TkDefaultFont", 11, "bold"))

        if self.table:
            for i, (p, card) in enumerate(self.table):
                if p == 0:
                    x, y = w // 2 - cw // 2, h // 2 + 20
                elif p == 1:
                    x, y = 100, h // 2 - ch // 2
                else:
                    x, y = w // 2 - cw // 2, h // 2 - ch - 20
                cards.draw_card(self.canvas, x, y, card[0], SUIT_FILE[card[1]], cw, ch)

        for p in (1, 2):
            count = len(self.hands[p])
            if p == 1:
                step = 18
                x0 = 40
                y0 = h // 2 - (count - 1) * step // 2 - ch // 2
                for k in range(count):
                    cards.draw_back(self.canvas, x0, y0 + k * step, cw, ch)
            else:
                step = 26
                x0 = w // 2 - (count - 1) * step // 2 - cw // 2
                y0 = 30
                for k in range(count):
                    cards.draw_back(self.canvas, x0 + k * step, y0, cw, ch)

        hand = self.hands[0]
        n = len(hand)
        if n:
            total_w = n * (cw + 4)
            x0 = (w - total_w) // 2
            y0 = h - ch - 30
            for k, card in enumerate(hand):
                cx = x0 + k * (cw + 4)
                hover = (getattr(self, "hover_index", None) == k)
                in_kitty = (k in getattr(self, "kitty_highlight", []))
                cards.draw_card(self.canvas, cx, y0, card[0], SUIT_FILE[card[1]],
                                cw, ch, highlight=(hover or in_kitty))


if __name__ == "__main__":
    root = tk.Tk()
    root.geometry("1100x820")
    app = KingApp(root)
    root.mainloop()