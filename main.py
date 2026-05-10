import mysql.connector
import tkinter as tk
from tkinter import ttk

class AKIDB:
    def __init__(self):
        self.conn = mysql.connector.connect(
            host="localhost",
            user="root",
            password="root",
            database="aki"
        )
        self.cursor = self.conn.cursor()
#cards
    def add_card(self, question:str, answer:str, folder_id:int) -> None:
        card_insert = ("INSERT INTO cards (card_question, card_answer) VALUES (%s, %s)")
        conn_insert = ("INSERT INTO folder_cards (conn_folder_id, conn_card_id) VALUES (%s, %s)")

        self.cursor.execute(card_insert, (question, answer))
        card_id = self.cursor.lastrowid

        self.cursor.execute(conn_insert, (folder_id, card_id))

        self.conn.commit()

    def delete_card(self, card_id:int) -> None:
        card_delete = "DELETE FROM cards WHERE card_id = %s"

        self.cursor.execute(card_delete, (card_id,))

        self.conn.commit()

    def update_card(self, card_id:int, new_question:str, new_answer:str) -> None:
        card_update = ("UPDATE cards SET card_question = %s, card_answer = %s WHERE card_id = %s")

        self.cursor.execute(card_update, (new_question, new_answer, card_id))

        self.conn.commit()

    def select_cards(self, folder_id:int = None) -> list[tuple[str]]:
        select_cards = ("SELECT card_id, card_question, card_answer FROM cards c INNER JOIN folder_cards fc ON c.card_id = fc.conn_card_id")
        if folder_id is None:
            self.cursor.execute(select_cards)
        else:
            select_cards += " WHERE fc.conn_folder_id = %s"
            self.cursor.execute(select_cards, (folder_id,))

        return self.cursor.fetchall()
#folders
    def add_folder(self, folder_name:str) -> None:
        folder_insert = "INSERT INTO folders (folder_name) VALUES (%s)"
        self.cursor.execute(folder_insert, (folder_name,))
        self.conn.commit()

    def delete_folder(self, folder_id:int) -> None:
        cards_delete = "DELETE c FROM cards c INNER JOIN folder_cards fc ON c.card_id = fc.conn_card_id WHERE fc.conn_folder_id = %s"
        folder_delete = "DELETE FROM folders WHERE folder_id = %s"

        self.cursor.execute(cards_delete, (folder_id,))
        self.cursor.execute(folder_delete, (folder_id,))

        self.conn.commit()

    def select_folders(self) -> list[tuple[str]]:
        select_folders = "SELECT * FROM folders"
        self.cursor.execute(select_folders)
        return self.cursor.fetchall()

class CardsWindow:
    def __init__(self, root: tk.Tk, db: "AKIDB"):
        self.root = root
        self.db = db
        self.style = ttk.Style(self.root)

        self.cards = []
        self.folders_dict = {}
        self.last_selected = None
        self.last_folder_id = None
        self.even_odd_list = ("evenrow", "oddrow")

        self.root.title("Вікно карток")
        self.root.geometry("700x600")
        self.root.resizable(False, False)
        self.root.protocol("WM_DELETE_WINDOW", self.root.destroy)

        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(4, weight=1)

        self.folder_frame = ttk.Frame(self.root)
        self.current_var = tk.StringVar(value="Папки")
        self.folders = ttk.Combobox(
            self.folder_frame,
            textvariable=self.current_var,
            state="readonly"
        )
        self.folder_add_button = ttk.Button(self.folder_frame, command=self.add_folder, text="ДОДАТИ ПАПКУ")
        self.folder_delete_button = ttk.Button(self.folder_frame, command=self.delete_folder, text="ВИДАЛИТИ ПАПКУ")
        self.folder_entry = ttk.Entry(self.folder_frame, width=29)

        self.question_label = ttk.Label(self.root, text="Питання:")
        self.question_entry = ttk.Entry(self.root, width=93)

        self.answer_label = ttk.Label(self.root, text="Відповідь:")
        self.answer_text = tk.Text(self.root, width=70, height=10)

        self.buttons_frame = ttk.Frame(self.root)
        self.update_button = ttk.Button(self.buttons_frame, command=self.update_one, text="ОНОВИТИ", width=20)
        self.add_button = ttk.Button(self.buttons_frame, command=self.add_one, text="ДОДАТИ", width=20)
        self.delete_button = ttk.Button(self.buttons_frame, command=self.delete_one, text="ВИДАЛИТИ", width=20)
        self.clear_button = ttk.Button(self.buttons_frame, command=self.clear_text, text="ПОЧИСТИТИ", width=10)
        self.questions_button = ttk.Button(self.buttons_frame, command=self.start_questions, text="ПОЧАТИ", width=10)

        self.tree_frame = ttk.Frame(self.root)
        self.tree_frame.columnconfigure(0, weight=1)
        self.tree_frame.rowconfigure(0, weight=1)

        self.tree_scroll = ttk.Scrollbar(self.tree_frame, orient="vertical")
        self.tree = ttk.Treeview(self.tree_frame, columns=("ID", "Question", "Answer"), yscrollcommand=self.tree_scroll.set, selectmode="extended", show="headings")
        self.tree.bind("<<TreeviewSelect>>", self.on_select)
        self.folders.bind("<<ComboboxSelected>>", self.on_folder_change)
        self.tree_scroll.config(command=self.tree.yview)

        self.set_style()
        self.set_tree()
        self.grid_place()

        self.update_folder()

    def grid_place(self):
        self.folder_frame.grid(column=0, row=0, sticky="ew", padx=5, pady=5)
        self.folder_frame.columnconfigure(1, weight=1)

        self.folder_delete_button.grid(column=0, row=0, sticky="ew", padx=5, pady=5)
        self.folders.grid(column=1, row=0, sticky="ew", padx=5, pady=5)
        self.folder_entry.grid(column=2, row=0, sticky="ew", padx=5, pady=5)
        self.folder_add_button.grid(column=3, row=0, sticky="ew", padx=5, pady=5)

        self.question_label.grid(column=0, row=1, sticky="w", padx=5, pady=5)
        self.question_entry.grid(column=0, row=2, sticky="ew", padx=5, pady=5)

        self.answer_label.grid(column=0, row=3, sticky="w", padx=5, pady=5)
        self.answer_text.grid(column=0, row=4, sticky="nsew", padx=5, pady=5)

        self.buttons_frame.grid(column=0, row=5, sticky="ew", padx=5, pady=5)
        for i in range(5):
            self.buttons_frame.columnconfigure(i, weight=1)

        self.update_button.grid(column=0, row=0, sticky="ew", padx=5, pady=5)
        self.add_button.grid(column=1, row=0, sticky="ew", padx=5, pady=5)
        self.delete_button.grid(column=2, row=0, sticky="ew", padx=5, pady=5)
        self.clear_button.grid(column=3, row=0, sticky="ew", padx=5, pady=5)
        self.questions_button.grid(column=4, row=0, sticky="ew", padx=5, pady=5)

        self.tree_frame.grid(column=0, row=6, sticky="nsew", padx=5, pady=5)
        self.tree.grid(column=0, row=0, sticky="nsew")
        self.tree_scroll.grid(column=1, row=0, sticky="ns")

        self.root.rowconfigure(6, weight=1)

    def set_style(self):
        self.style.theme_use("default")
        self.style.configure("Treeview", background="#D3D3D3", foreground="black", rowheight=25, fieldbackground="#D3D3D3")
        self.style.map("Treeview", background=[("selected", "#347083")])

    def set_tree(self):
        self.tree.column("ID", anchor="center", width=50, minwidth=50)
        self.tree.column("Question", anchor="w", width=480, minwidth=200)
        self.tree.column("Answer", anchor="w", width=0, stretch=False)

        self.tree.heading("ID", text="ID")
        self.tree.heading("Question", text="ПИТАННЯ", anchor="w")
        self.tree.heading("Answer", text="ВІДПОВІДЬ", anchor="w")

        self.tree.tag_configure("evenrow", background="lightblue")
        self.tree.tag_configure("oddrow", background="white")

    def clear_tree(self):
        self.tree.delete(*self.tree.get_children())

    def fill_tree(self, database_data):
        for count, data in enumerate(database_data):
            card_id, question, answer = data
            tag = self.even_odd_list[count % 2]
            self.tree.insert("", "end", iid=str(card_id), values=(card_id, question, answer), tags=(tag,))

    def clear_text(self):
        self.question_entry.delete(0, tk.END)
        self.answer_text.delete("1.0", tk.END)
        self.last_selected = None

    def on_select(self, event):
        selected = self.tree.selection()
        if not selected:
            return

        item_id = selected[0]
        values = self.tree.item(item_id, "values")
        if not values:
            return

        self.question_entry.delete(0, tk.END)
        self.question_entry.insert(0, values[1])

        self.answer_text.delete("1.0", tk.END)
        self.answer_text.insert("1.0", values[2])

        self.last_selected = values[0]

    def on_folder_change(self, event):
        self.last_folder_id = self.folders_dict.get(self.folders.get())
        self.update_tree()

    def update_tree(self):
        self.cards = self.db.select_cards(self.last_folder_id) or []
        self.clear_tree()
        self.fill_tree(self.cards)
        self.clear_text()

    def delete_one(self):
        if not self.last_selected:
            return

        self.db.delete_card(self.last_selected)
        self.update_tree()

    def update_one(self):
        if not self.last_selected:
            return

        new_question = self.question_entry.get().strip()
        new_answer = self.answer_text.get("1.0", "end-1c").strip()

        if not new_question or not new_answer:
            return

        self.db.update_card(self.last_selected, new_question, new_answer)
        self.update_tree()

    def add_one(self):
        if self.last_folder_id is None:
            return

        new_question = self.question_entry.get().strip()
        new_answer = self.answer_text.get("1.0", "end-1c").strip()

        if not new_question or not new_answer:
            return

        self.db.add_card(new_question, new_answer, self.last_folder_id)
        self.update_tree()

    def update_folder(self):
        self.folder_entry.delete(0, tk.END)
        self.folder_entry.insert(0, "Нова папка")

        self.folders_dict = {}
        for data in self.db.select_folders():
            folder_id, folder_name = data
            self.folders_dict[folder_name] = folder_id

        self.folders["values"] = list(self.folders_dict.keys())
        self.folders.set("Папки")
        self.last_folder_id = None

    def add_folder(self):
        new_folder_name = self.folder_entry.get().strip()
        if not new_folder_name:
            return

        self.db.add_folder(new_folder_name)
        self.update_folder()

    def delete_folder(self):
        if self.last_folder_id is None:
            return

        self.db.delete_folder(self.last_folder_id)
        self.update_folder()
        self.clear_tree()
        self.clear_text()

    def start_questions(self):
        if self.last_folder_id is None:
            return
        QuestionWindow(self.root, self.db, self.last_folder_id)

class QuestionWindow:
    def __init__(self, master: tk.Tk, db: "AKIDB", folder_id):
        self.db = db
        self.root = tk.Toplevel(master)
        self.root.title("Питання")
        self.root.resizable(False, False)
        self.root.transient(master)
        self.root.protocol("WM_DELETE_WINDOW", self.root.destroy)

        self.cards = self.db.select_cards(folder_id) or []
        self.index = 0

        self.root.columnconfigure(1, weight=1)

        self.question_label = ttk.Label(self.root, text="")
        self.question_label.grid(column=1, row=0, sticky="ew", padx=5, pady=5)

        self.show_answer_button = ttk.Button(self.root, text="Показати відповідь", command=self.show_answer)
        self.show_answer_button.grid(column=1, row=1, sticky="ew", padx=5, pady=5)

        self.answer_text = tk.Text(self.root, width=70, height=10)
        self.answer_text.grid(column=1, row=2, sticky="ew", padx=5, pady=5)

        self.continue_button = ttk.Button(self.root, text="Наступне", command=self.next_question)
        self.continue_button.grid(column=1, row=3, sticky="ew", padx=5, pady=5)

        self.exit_button = ttk.Button(self.root, text="Закрити", command=self.root.destroy)
        self.exit_button.grid(column=2, row=3, sticky="ew", padx=5, pady=5)

        if not self.cards:
            self.question_label.config(text="Немає карток у цій папці")
            self.show_answer_button.config(state="disabled")
            self.continue_button.config(state="disabled")
            return

        self.show_current_question()

    def show_current_question(self):
        if self.index >= len(self.cards):
            self.question_label.config(text="Картки закінчилися")
            self.answer_text.delete("1.0", tk.END)
            self.show_answer_button.config(state="disabled")
            self.continue_button.config(state="disabled")
            return

        self.question_label.config(text=self.cards[self.index][1])
        self.answer_text.delete("1.0", tk.END)

    def next_question(self):
        self.index += 1
        self.show_current_question()

    def show_answer(self):
        if self.index >= len(self.cards):
            return

        self.answer_text.delete("1.0", tk.END)
        self.answer_text.insert("1.0", self.cards[self.index][2].strip())

db = AKIDB()
root = tk.Tk()
app = CardsWindow(root, db)
root.mainloop()