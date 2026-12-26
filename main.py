import math
import tkinter as tk
from tkinter import messagebox, ttk

from database import (add_transaction, delete_transaction, get_summary,
                      get_transactions, init_db)

BG ="#f796de"
CATEGORIES = {
    "income": ["Salary", "Allowance", "Freelance", "Other"],
    "expense": ["Food", "Travel", "Education", "Bills", "Other"],
}


def main():
    init_db()
    root = tk.Tk()
    root.title("Personal Expense Tracker")
    root.geometry("800x600")
    root.configure(bg=BG)

    tk.Label(root, text="Personal Expense Tracker", bg=BG,
             font=("Segoe UI", 20, "bold")).pack(pady=15)

    # Summary cards
    cards = tk.Frame(root, bg=BG)
    cards.pack()
    values = []
    for title, color in [("Income", "#87fd8d"), ("Expenses", "#f19595"),
                         ("Balance", "#72adf1")]:
        card = tk.Frame(cards, bg=color, padx=30, pady=12)
        card.pack(side="left", padx=10)
        tk.Label(card, text=title, bg=color, fg="white",
                 font=("Segoe UI", 12)).pack()
        value = tk.Label(card, bg=color, fg="white",
                         font=("Segoe UI", 16, "bold"))
        value.pack()
        values.append(value)

    # Form
    form = tk.Frame(root, bg=BG)
    form.pack(pady=15)
    for col, text in enumerate(["Type", "Category", "Amount", "Note"]):
        tk.Label(form, text=text, bg=BG).grid(row=0, column=col, sticky="w", padx=5)

    type_box = ttk.Combobox(form, values=list(CATEGORIES), state="readonly", width=10)
    category_box = ttk.Combobox(form, state="readonly", width=14)
    amount_entry = ttk.Entry(form, width=12)
    note_entry = ttk.Entry(form, width=25)
    for col, widget in enumerate([type_box, category_box, amount_entry, note_entry]):
        widget.grid(row=1, column=col, padx=5)

    def update_categories(event=None):
        category_box["values"] = CATEGORIES[type_box.get()]
        category_box.current(0)

    type_box.bind("<<ComboboxSelected>>", update_categories)
    type_box.set("expense")
    update_categories()

    # Table
    columns = ("Date", "Type", "Category", "Amount", "Note")
    table = ttk.Treeview(root, columns=columns, show="headings", height=10)
    for name in columns:
        table.heading(name, text=name)
        table.column(name, width=140)

    def refresh():
        for label, number in zip(values, get_summary()):
            label.config(text=f"Rs. {number:,.2f}")
        table.delete(*table.get_children())
        for t_id, t_date, t_type, category, amount, note in get_transactions():
            table.insert("", "end", iid=str(t_id),
                         values=(t_date, t_type, category, f"{amount:,.2f}", note))

    def add():
        try:
            amount = float(amount_entry.get())
            if not math.isfinite(amount) or amount <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Invalid amount", "Enter a number greater than 0.")
            return
        add_transaction(type_box.get(), category_box.get(), amount,
                        note_entry.get().strip())
        amount_entry.delete(0, "end")
        note_entry.delete(0, "end")
        refresh()

    def delete():
        selected = table.selection()
        if selected and messagebox.askyesno("Delete", "Delete selected record(s)?"):
            for t_id in selected:
                delete_transaction(int(t_id))
            refresh()

    ttk.Button(form, text="Add", command=add).grid(row=1, column=4, padx=5)
    def show_chart():
        import matplotlib.pyplot as plt

        totals = {}
        for _, _, t_type, category, amount, _ in get_transactions():
            if t_type == "expense":
                totals[category] = totals.get(category, 0) + amount
        if not totals:
            messagebox.showinfo("No data", "Add an expense first.")
            return
        plt.figure("Expense Chart")
        plt.pie(list(totals.values()), labels=list(totals.keys()), autopct="%1.1f%%")
        plt.title("Expenses by Category")
        plt.show()

    buttons = tk.Frame(root, bg=BG)
    buttons.pack(side="bottom", pady=10)
    ttk.Button(buttons, text="Delete Selected", command=delete).pack(side="left", padx=5)
    ttk.Button(buttons, text="Expense Chart", command=show_chart).pack(side="left", padx=5)
    table.pack(fill="both", expand=True, padx=20)

    refresh()
    root.mainloop()


if __name__ == "__main__":
    main()