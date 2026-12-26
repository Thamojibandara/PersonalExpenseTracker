import calendar
import json
import math
from datetime import date, timedelta
from pathlib import Path
from tkinter import messagebox, ttk

import customtkinter as ctk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from database import (add_transaction, delete_transaction,
                      get_transactions, init_db)

BG, SIDE, ACCENT, HOVER = "#150a2e", "#1f1040", "#a23bd6", "#7e2aab"
CARD, TEXT, MUTED = "#24134a", "#ffffff", "#b8a9d9"
GREEN, RED, BLUE = "#3ddc97", "#ff5c7a", "#6c63ff"
SETTINGS = Path(__file__).with_name("settings.json")
CATEGORIES = {
    "income": ["Salary", "Allowance", "Freelance", "Other"],
    "expense": ["Food", "Travel", "Education", "Bills", "Other"],
}


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        init_db()
        try:
            self.limit = float(json.loads(SETTINGS.read_text())["limit"])
        except (OSError, ValueError, KeyError, TypeError):
            self.limit = 40000.0
        self.title("Personal Expense Tracker")
        self.geometry("1150x700")
        self.configure(fg_color=BG)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Sidebar
        side = ctk.CTkFrame(self, fg_color=SIDE, corner_radius=0, width=190)
        side.grid(row=0, column=0, sticky="ns")
        ctk.CTkLabel(side, text="💰 Expense\nTracker", text_color="white",
                     font=("Segoe UI", 22, "bold")).pack(padx=25, pady=30)
        self.pages = {}
        for name in ("Dashboard", "Transactions", "Categories", "Limit", "Help"):
            self.button(side, name, lambda n=name: self.show(n)).pack(padx=20, pady=6)
            page = ctk.CTkFrame(self, fg_color=BG)
            page.grid(row=0, column=1, sticky="nsew", padx=20, pady=20)
            self.pages[name] = page
        ctk.CTkLabel(side, text="Month", text_color="white").pack(pady=(30, 5))
        self.month = ctk.CTkOptionMenu(side, values=["All"], fg_color=ACCENT,
                                       button_color=HOVER,
                                       command=lambda _: self.refresh())
        self.month.pack(padx=20)

        self.build_dashboard(self.pages["Dashboard"])
        self.build_transactions(self.pages["Transactions"])
        self.build_extra()
        self.refresh()
        self.show("Dashboard")

    def button(self, parent, text, command):
        return ctk.CTkButton(parent, text=text, command=command,
                             fg_color=ACCENT, hover_color=HOVER)

    def show(self, name):
        self.pages[name].tkraise()

    def card(self, parent, row, col, title, span=1):
        box = ctk.CTkFrame(parent, fg_color=CARD, corner_radius=14)
        box.grid(row=row, column=col, columnspan=span, sticky="nsew", padx=6, pady=6)
        ctk.CTkLabel(box, text=title, text_color=MUTED).pack(anchor="w", padx=14, pady=(8, 0))
        return box

    def build_dashboard(self, page):
        page.grid_columnconfigure((0, 1, 2, 3), weight=1, uniform="c")
        page.grid_rowconfigure(1, weight=1)
        self.values = []
        for col, (title, color) in enumerate([("Income", GREEN), ("Expenses", RED),
                                              ("Balance", TEXT)]):
            box = self.card(page, 0, col, title)
            value = ctk.CTkLabel(box, text="", text_color=color,
                                 font=("Segoe UI", 20, "bold"))
            value.pack(anchor="w", padx=14, pady=(0, 10))
            self.values.append(value)

        box = self.card(page, 0, 3, "Limit (this month)")
        self.limit_bar = ctk.CTkProgressBar(box, progress_color=ACCENT)
        self.limit_bar.pack(fill="x", padx=14, pady=6)
        self.limit_text = ctk.CTkLabel(box, text="", text_color=TEXT)
        self.limit_text.pack(anchor="w", padx=14, pady=(0, 6))

        charts = self.card(page, 1, 0, "Analytics", span=3)
        self.figure = Figure(figsize=(6, 4), facecolor=CARD)
        self.canvas = FigureCanvasTkAgg(self.figure, master=charts)
        self.canvas.get_tk_widget().pack(fill="both", expand=True, padx=8, pady=8)

        charts.grid_configure(rowspan=2)
        page.grid_rowconfigure(2, weight=1)
        box = self.card(page, 1, 3, date.today().strftime("%B %Y"))
        self.calendar = ctk.CTkFrame(box, fg_color="transparent")
        self.calendar.pack(padx=6, pady=6)
        self.recent = self.card(page, 2, 3, "Recent transactions")

    def build_extra(self):
        def heading(name):
            ctk.CTkLabel(self.pages[name], text=name, text_color=TEXT,
                         font=("Segoe UI", 24, "bold")).pack(anchor="w", pady=(0, 15))

        for name in ("Categories", "Limit", "Help"):
            heading(name)
        self.categories = ctk.CTkFrame(self.pages["Categories"], fg_color=CARD)
        self.categories.pack(fill="x")

        page = self.pages["Limit"]
        self.limit_entry = ctk.CTkEntry(page, width=220,
                                        placeholder_text="New monthly limit")
        self.limit_entry.pack(anchor="w")
        self.button(page, "Save limit", self.save_limit).pack(anchor="w", pady=10)

        ctk.CTkLabel(self.pages["Help"], text_color=TEXT, justify="left", text=(
            "Transactions: add, search and delete records.\n\n"
            "Month (sidebar): filter the data by month.\n\n"
            "Categories: see spending for each category.\n\n"
            "Limit: set your monthly budget.")).pack(anchor="w")

    def save_limit(self):
        try:
            value = float(self.limit_entry.get())
            if not math.isfinite(value) or value <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Invalid limit", "Enter a number greater than 0.")
            return
        self.limit = value
        SETTINGS.write_text(json.dumps({"limit": value}))
        self.limit_entry.delete(0, "end")
        self.refresh()
        messagebox.showinfo("Saved", f"Monthly limit: Rs. {value:,.0f}")

    def draw_extra(self, rows, all_rows):
        for widget in self.calendar.winfo_children() + self.categories.winfo_children():
            widget.destroy()
        today = date.today()
        used = {r[1] for r in all_rows}
        weeks = [["Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"]]
        weeks += calendar.monthcalendar(today.year, today.month)
        for row, week in enumerate(weeks):
            for col, day in enumerate(week):
                if not day:
                    continue
                color, back = MUTED, "transparent"
                if row and f"{today:%Y-%m}-{day:02d}" in used:
                    color = GREEN
                if day == today.day:
                    color, back = TEXT, ACCENT
                ctk.CTkLabel(self.calendar, text=str(day), width=26, height=20,
                             text_color=color, fg_color=back, corner_radius=6,
                             font=("Segoe UI", 11)).grid(row=row, column=col)

        totals = {}
        for r in rows:
            if r[2] == "expense":
                totals[r[3]] = totals.get(r[3], 0) + r[4]
        everything = sum(totals.values())
        if not totals:
            ctk.CTkLabel(self.categories, text="No expenses yet",
                         text_color=MUTED).pack(pady=20)
        for name, amount in sorted(totals.items(), key=lambda t: -t[1]):
            ctk.CTkLabel(self.categories, text=f"{name}  -  Rs. {amount:,.2f}",
                         text_color=TEXT).pack(anchor="w", padx=15, pady=(10, 2))
            bar = ctk.CTkProgressBar(self.categories, progress_color=ACCENT)
            bar.set(amount / everything)
            bar.pack(fill="x", padx=15, pady=(0, 8))

    def build_transactions(self, page):
        form = ctk.CTkFrame(page, fg_color=CARD, corner_radius=15)
        form.pack(fill="x")
        self.category = ctk.CTkOptionMenu(form, width=130, values=CATEGORIES["expense"],
                                          fg_color=ACCENT, button_color=HOVER)
        self.type = ctk.CTkOptionMenu(form, width=110, values=list(CATEGORIES),
                                      fg_color=ACCENT, button_color=HOVER,
                                      command=self.change_type)
        self.type.set("expense")
        self.amount = ctk.CTkEntry(form, width=110, placeholder_text="Amount")
        self.note = ctk.CTkEntry(form, width=170, placeholder_text="Note")
        for widget in (self.type, self.category, self.amount, self.note):
            widget.pack(side="left", padx=6, pady=12)
        self.button(form, "+ Add", self.add).pack(side="left", padx=6)

        self.search = ctk.CTkEntry(page, placeholder_text="Search...")
        self.search.pack(fill="x", pady=10)
        self.search.bind("<KeyRelease>", lambda _: self.refresh())

        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("Treeview", background=CARD, fieldbackground=CARD,
                        foreground=TEXT, rowheight=30, font=("Segoe UI", 10))
        style.configure("Treeview.Heading", background=SIDE, foreground="white",
                        font=("Segoe UI", 10, "bold"))
        style.map("Treeview", background=[("selected", ACCENT)],
                  foreground=[("selected", "white")])

        self.button(page, "Delete Selected", self.delete).pack(side="bottom", pady=(10, 0))
        columns = ("Date", "Type", "Category", "Amount", "Note")
        self.table = ttk.Treeview(page, columns=columns, show="headings")
        for name in columns:
            self.table.heading(name, text=name)
            self.table.column(name, width=120)
        self.table.tag_configure("income", foreground=GREEN)
        self.table.tag_configure("expense", foreground=RED)
        self.table.pack(fill="both", expand=True)

    def change_type(self, value):
        self.category.configure(values=CATEGORIES[value])
        self.category.set(CATEGORIES[value][0])

    def refresh(self):
        all_rows = get_transactions()
        months = sorted({r[1][:7] for r in all_rows}, reverse=True)
        self.month.configure(values=["All"] + months)
        month = self.month.get()
        rows = [r for r in all_rows if month == "All" or r[1].startswith(month)]

        income = sum(r[4] for r in rows if r[2] == "income")
        expense = sum(r[4] for r in rows if r[2] == "expense")
        for label, number in zip(self.values, (income, expense, income - expense)):
            label.configure(text=f"Rs. {number:,.2f}")

        text = self.search.get().strip().lower()
        self.table.delete(*self.table.get_children())
        for t_id, t_date, t_type, category, amount, note in rows:
            if text in f"{t_date} {t_type} {category} {note}".lower():
                self.table.insert("", "end", iid=str(t_id), tags=(t_type,),
                                  values=(t_date, t_type, category, f"{amount:,.2f}", note))
        self.draw_charts(rows, income, expense)

    def draw_charts(self, rows, income, expense):
        all_rows = get_transactions()
        self.draw_extra(rows, all_rows)
        this_month = date.today().isoformat()[:7]
        spent = sum(r[4] for r in all_rows
                    if r[2] == "expense" and r[1].startswith(this_month))
        self.limit_bar.set(min(spent / self.limit, 1))
        self.limit_bar.configure(progress_color=RED if spent > self.limit else ACCENT)
        self.limit_text.configure(text=f"{spent:,.0f} / {self.limit:,.0f}")

        for widget in self.recent.winfo_children()[1:]:
            widget.destroy()
        for _, t_date, t_type, category, amount, _ in rows[:4]:
            sign, color = ("+", GREEN) if t_type == "income" else ("-", RED)
            ctk.CTkLabel(self.recent, text=f"{category}  {sign}{amount:,.0f}\n{t_date}",
                         text_color=color, justify="left").pack(anchor="w", padx=14, pady=2)

        self.figure.clear()
        grid = self.figure.add_gridspec(2, 2)
        donut = self.figure.add_subplot(grid[0, 0])
        week = self.figure.add_subplot(grid[0, 1])
        trend = self.figure.add_subplot(grid[1, :])
        for axis in (donut, week, trend):
            axis.set_facecolor(CARD)
            axis.tick_params(colors=MUTED, labelsize=8)
            for spine in axis.spines.values():
                spine.set_visible(False)

        totals = {}
        for r in rows:
            if r[2] == "expense":
                totals[r[3]] = totals.get(r[3], 0) + r[4]
        donut.set_title("All expenses", color=TEXT)
        if totals:
            donut.pie(list(totals.values()), labels=list(totals),
                      colors=[ACCENT, BLUE, "#ff7ac6", "#4cc9f0", "#8d6adf"],
                      wedgeprops={"width": 0.3}, textprops={"color": TEXT, "fontsize": 8})
        else:
            donut.text(0.5, 0.5, "No expenses yet", color=MUTED, ha="center")
            donut.axis("off")

        def total(kind, day):
            return sum(r[4] for r in all_rows if r[2] == kind and r[1] == day)

        days = [date.today() - timedelta(days=i) for i in range(6, -1, -1)]
        names = [d.strftime("%a") for d in days]
        out = [total("expense", d.isoformat()) for d in days]
        came = [total("income", d.isoformat()) for d in days]
        week.set_title("Last 7 days spending", color=TEXT)
        week.bar(names, out, color=ACCENT)
        for values, color, label in ((came, BLUE, "Income"), (out, ACCENT, "Expense")):
            trend.plot(names, values, color=color, marker="o", label=label)
            trend.fill_between(names, values, color=color, alpha=0.3)
        trend.legend(facecolor=CARD, labelcolor=TEXT, fontsize=8)
        self.figure.tight_layout()
        self.canvas.draw()

    def add(self):
        try:
            amount = float(self.amount.get())
            if not math.isfinite(amount) or amount <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Invalid amount", "Enter a number greater than 0.")
            return
        add_transaction(self.type.get(), self.category.get(), amount,
        self.note.get().strip())
        self.note.delete(0, "end")
        self.refresh()
        if self.type.get() == "expense":
            self.check_limit()

    def check_limit(self):
        this_month = date.today().isoformat()[:7]
        spent = sum(r[4] for r in get_transactions()
                    if r[2] == "expense" and r[1].startswith(this_month))
        if spent > self.limit:
            messagebox.showwarning(
                "Limit exceeded",
                f"You have spent Rs. {spent:,.2f} this month.\n"
                f"That is Rs. {spent - self.limit:,.2f} over your limit.")

    def delete(self):
        selected = self.table.selection()
        if selected and messagebox.askyesno("Delete", "Delete selected record(s)?"):
            for t_id in selected:
                delete_transaction(int(t_id))
            self.refresh()


if __name__ == "__main__":
    ctk.set_appearance_mode("dark")
    App().mainloop()
