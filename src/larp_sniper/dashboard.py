import json
import tkinter as tk
from collections import Counter
from pathlib import Path
from tkinter import ttk


BG = "#090b10"
PANEL = "#11151d"
TEXT = "#e8edf5"
MUTED = "#8793a5"
GREEN = "#21d19f"
PURPLE = "#8b7cff"


def launch(settings) -> None:
    root = tk.Tk()
    root.title("LarpSniper AI")
    root.geometry("1120x720")
    root.minsize(900, 600)
    root.configure(bg=BG)
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure("Treeview", background=PANEL, fieldbackground=PANEL,
                    foreground=TEXT, rowheight=30, borderwidth=0)
    style.configure("Treeview.Heading", background="#1a2130", foreground=TEXT,
                    relief="flat", font=("Segoe UI", 9, "bold"))
    style.map("Treeview", background=[("selected", "#27354b")])

    header = tk.Frame(root, bg=BG, padx=24, pady=20)
    header.pack(fill="x")
    tk.Label(header, text="LARP / SNIPER", bg=BG, fg=TEXT,
             font=("Segoe UI", 20, "bold")).pack(side="left")
    tk.Label(header, text="PUMP.FUN  •  PAPER EXECUTION", bg=BG, fg=GREEN,
             font=("Segoe UI", 9, "bold")).pack(side="right", pady=9)

    metrics = tk.Frame(root, bg=BG, padx=18)
    metrics.pack(fill="x")
    values = {}
    for title in ("EVENTS", "CANDIDATES", "PAPER FILLS", "REJECTS"):
        card = tk.Frame(metrics, bg=PANEL, padx=16, pady=13)
        card.pack(side="left", fill="x", expand=True, padx=6)
        tk.Label(card, text=title, bg=PANEL, fg=MUTED,
                 font=("Segoe UI", 8, "bold")).pack(anchor="w")
        value = tk.Label(card, text="0", bg=PANEL, fg=TEXT,
                         font=("Segoe UI", 22, "bold"))
        value.pack(anchor="w", pady=(5, 0))
        values[title] = value

    body = tk.Frame(root, bg=BG, padx=24, pady=20)
    body.pack(fill="both", expand=True)
    tk.Label(body, text="LIVE ACTIVITY", bg=BG, fg=TEXT,
             font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(0, 10))
    columns = ("time", "event", "mint", "score", "detail")
    table = ttk.Treeview(body, columns=columns, show="headings")
    for key, label, width in zip(columns, ("TIME", "EVENT", "MINT", "SCORE", "DETAIL"),
                                 (150, 130, 270, 80, 380)):
        table.heading(key, text=label)
        table.column(key, width=width, anchor="w")
    table.pack(fill="both", expand=True)
    footer = tk.Label(root, text="READ-ONLY MONITOR  /  NO WALLET CONNECTED  /  NO LIVE ORDERS",
                      bg=BG, fg=PURPLE, font=("Segoe UI", 8, "bold"), pady=12)
    footer.pack()

    journal = Path(settings.journal_path)
    def refresh():
        rows = []
        if journal.exists():
            try:
                rows = [json.loads(line) for line in journal.read_text(
                    encoding="utf-8").splitlines()[-300:] if line.strip()]
            except (OSError, json.JSONDecodeError):
                rows = []
        counts = Counter(row.get("event", "unknown") for row in rows)
        values["EVENTS"].configure(text=str(len(rows)))
        values["CANDIDATES"].configure(text=str(counts["candidate"]))
        values["PAPER FILLS"].configure(text=str(counts["paper_fill"]))
        values["REJECTS"].configure(text=str(counts["paper_reject"]))
        for item in table.get_children():
            table.delete(item)
        for row in rows[-100:]:
            table.insert("", "end", values=(
                str(row.get("ts", ""))[-15:], row.get("event", ""),
                str(row.get("mint", ""))[:18], row.get("score", ""),
                row.get("reason", row.get("ok", "")),
            ))
        root.after(settings.dashboard_refresh_ms, refresh)

    refresh()
    root.mainloop()
