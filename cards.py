import os
import sys
import tkinter as tk

try:
    from PIL import Image, ImageTk
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

CARD_W = 80
CARD_H = 120

_image_cache = {}
_back_cache = {}

def resource_path(relative_path):
    """Возвращает путь к ресурсу: в разработке и в собранном exe."""
    if getattr(sys, 'frozen', False):
        # Собранный exe: ресурсы распакованы в sys._MEIPASS
        base_path = sys._MEIPASS
    else:
        # Режим разработки: папка со скриптом
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, relative_path)

def card_image(rank, suit, w=CARD_W, h=CARD_H):
    key = (rank, suit, w, h)
    if key in _image_cache:
        return _image_cache[key]
    if rank == "JOKER":
        fname = f"joker_{suit}.png"
    else:
        fname = f"{rank}{suit}.png"
    path = resource_path(os.path.join("cards", fname))
    if not os.path.exists(path):
        _image_cache[key] = None
        return None
    try:
        if HAS_PIL:
            img = Image.open(path).convert("RGBA").resize((w, h), Image.LANCZOS)
            photo = ImageTk.PhotoImage(img)
        else:
            photo = tk.PhotoImage(file=path)
        _image_cache[key] = photo
        return photo
    except Exception:
        _image_cache[key] = None
        return None


def back_image(w=CARD_W, h=CARD_H):
    key = (w, h)
    if key in _back_cache:
        return _back_cache[key]
    path = resource_path(os.path.join("cards", "back.png"))
    if not os.path.exists(path):
        _back_cache[key] = None
        return None
    try:
        if HAS_PIL:
            img = Image.open(path).convert("RGBA").resize((w, h), Image.LANCZOS)
            photo = ImageTk.PhotoImage(img)
        else:
            photo = tk.PhotoImage(file=path)
        _back_cache[key] = photo
        return photo
    except Exception:
        _back_cache[key] = None
        return None


def draw_card(canvas, x, y, rank, suit, w=CARD_W, h=CARD_H, highlight=False):
    img = card_image(rank, suit, w, h)
    if img is not None:
        canvas.create_image(x, y, image=img, anchor="nw")
    else:
        color = "#c0392b" if suit in ("H", "♥", "D", "♦") else "#1c1c1c"
        canvas.create_rectangle(x, y, x + w, y + h, fill="white",
                                outline="#333333", width=2)
        label = rank if rank == "JOKER" else f"{rank}{suit}"
        canvas.create_text(x + w // 2, y + h // 2, text=label, fill=color,
                           font=("TkDefaultFont", 14, "bold"))
    if highlight:
        canvas.create_rectangle(x - 2, y - 2, x + w + 2, y + h + 2,
                                outline="#00e676", width=4)


def draw_back(canvas, x, y, w=CARD_W, h=CARD_H):
    img = back_image(w, h)
    if img is not None:
        canvas.create_image(x, y, image=img, anchor="nw")
        return
    canvas.create_rectangle(x, y, x + w, y + h, fill="#2c3e50",
                            outline="#1a252f", width=1)