import tkinter as tk


class JokerApp:
    def __init__(self, root, on_exit=None):
        self.root = root
        self.on_exit = on_exit
        self.root.title("Японский джокер")

        top = tk.Frame(root, padx=8, pady=6)
        top.pack(fill="x")
        tk.Label(top, text="Японский джокер — заготовка",
                 font=("TkDefaultFont", 12, "bold")).pack(side="left")
        tk.Button(top, text="Меню", command=self.exit_to_menu).pack(side="right")

        self.canvas = tk.Canvas(root, bg="#1e5c3a", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True, padx=8, pady=8)
        self.canvas.create_text(550, 300, text="Правила будут здесь",
                                fill="white", font=("TkDefaultFont", 14))

    def exit_to_menu(self):
        if self.on_exit:
            self.on_exit()