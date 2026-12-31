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
    root.geometry("1220x780")
    root.minsize(980, 650)
    root.configure(bg=BG)
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(
        "Treeview",
        background=PANEL,
        fieldbackground=PANEL,
        foreground=TEXT,
        rowheight=29,
        borderwidth=0,
    )
    style.configure(
        "Treeview.Heading",
        background="#1a2130",
        foreground=TEXT,
        relief="flat",
        font=("Segoe UI", 9, "bold"),
    )
    style.map("Treeview", background=[("selected", "#27354b")])

    header = tk.Frame(root, bg=BG, padx=24, pady=20)
    header.pack(fill="x")
    tk.Label(header, text="LARP / SNIPER", bg=BG, fg=TEXT, font=("Segoe UI", 20, "bold")).pack(
        side="left"
    )
    tk.Label(
        header, text="PUMP.FUN  •  PAPER EXECUTION", bg=BG, fg=GREEN, font=("Segoe UI", 9, "bold")
    ).pack(side="right", pady=9)

    metrics = tk.Frame(root, bg=BG, padx=18)
    metrics.pack(fill="x")
    values = {}
    for title in ("EVENTS", "LAUNCHES", "PAPER FILLS", "REJECTS"):
        card = tk.Frame(metrics, bg=PANEL, padx=16, pady=13)
        card.pack(side="left", fill="x", expand=True, padx=6)
        tk.Label(card, text=title, bg=PANEL, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(
            anchor="w"
        )
        value = tk.Label(card, text="0", bg=PANEL, fg=TEXT, font=("Segoe UI", 22, "bold"))
        value.pack(anchor="w", pady=(5, 0))
        values[title] = value

    body = tk.Frame(root, bg=BG, padx=24, pady=18)
    body.pack(fill="both", expand=True)
    left = tk.Frame(body, bg=BG)
    left.pack(side="left", fill="both", expand=True)
    right = tk.Frame(body, bg=PANEL, width=245, padx=16, pady=16)
    right.pack(side="right", fill="y", padx=(16, 0))
    right.pack_propagate(False)

    tk.Label(left, text="LIVE ACTIVITY", bg=BG, fg=TEXT, font=("Segoe UI", 10, "bold")).pack(
        anchor="w", pady=(0, 9)
    )
    columns = ("time", "event", "mint", "score", "detail")
    table = ttk.Treeview(left, columns=columns, show="headings", height=12)
    for key, label, width in zip(
        columns, ("TIME", "EVENT", "MINT", "SCORE", "DETAIL"), (135, 105, 220, 65, 300), strict=True
    ):
        table.heading(key, text=label)
        table.column(key, width=width, anchor="w")
    table.pack(fill="both", expand=True)

    tk.Label(left, text="SCORE HISTORY", bg=BG, fg=TEXT, font=("Segoe UI", 9, "bold")).pack(
        anchor="w", pady=(18, 7)
    )
    chart = tk.Canvas(left, height=105, bg=PANEL, highlightthickness=0)
    chart.pack(fill="x")

    tk.Label(right, text="ENGINE SETTINGS", bg=PANEL, fg=TEXT, font=("Segoe UI", 10, "bold")).pack(
        anchor="w", pady=(0, 14)
    )
    setting_lines = [
        ("Mode", "PAPER ONLY"),
        ("Max token age", f"{settings.sniper_max_token_age_seconds}s"),
        ("Minimum buys", str(settings.sniper_min_buys)),
        ("Minimum buy flow", f"{settings.sniper_min_buy_sol:.2f} SOL"),
        ("Minimum score", f"{settings.sniper_min_score:.0f}/100"),
        ("Trade budget", f"{settings.risk_max_trade_sol:.3f} SOL"),
        ("Max positions", str(settings.risk_max_open_positions)),
        ("Slippage model", f"{settings.paper_slippage_bps} bps"),
        ("Fee model", f"{settings.paper_fee_bps} bps"),
    ]
    for key, value in setting_lines:
        tk.Label(right, text=key.upper(), bg=PANEL, fg=MUTED, font=("Segoe UI", 7, "bold")).pack(
            anchor="w", pady=(5, 0)
        )
        tk.Label(
            right,
            text=value,
            bg=PANEL,
            fg=GREEN if key == "Mode" else TEXT,
            font=("Segoe UI", 10, "bold"),
        ).pack(anchor="w")

    tk.Label(right, text="PAPER POSITIONS", bg=PANEL, fg=TEXT, font=("Segoe UI", 9, "bold")).pack(
        anchor="w", pady=(22, 8)
    )
    positions = tk.Listbox(
        right,
        bg="#0b1018",
        fg=TEXT,
        relief="flat",
        highlightthickness=0,
        height=7,
        font=("Consolas", 8),
    )
    positions.pack(fill="x")
    tk.Label(
        right,
        text="Positions are simulated entries; no live wallet.",
        bg=PANEL,
        fg=MUTED,
        wraplength=205,
        justify="left",
        font=("Segoe UI", 8),
    ).pack(anchor="w", pady=(8, 0))

    footer = tk.Label(
        root,
        text="READ-ONLY MONITOR  /  NO WALLET CONNECTED  /  NO LIVE ORDERS",
        bg=BG,
        fg=PURPLE,
        font=("Segoe UI", 8, "bold"),
        pady=10,
    )
    footer.pack()

    journal = Path(settings.journal_path)

    def refresh():
        rows = []
        if journal.exists():
            try:
                rows = [
                    json.loads(line)
                    for line in journal.read_text(encoding="utf-8").splitlines()[-500:]
                    if line.strip()
                ]
            except (OSError, json.JSONDecodeError):
                rows = []
        counts = Counter(row.get("event", "unknown") for row in rows)
        values["EVENTS"].configure(text=str(len(rows)))
        values["LAUNCHES"].configure(text=str(counts["launch"]))
        values["PAPER FILLS"].configure(text=str(counts["paper_fill"]))
        values["REJECTS"].configure(text=str(counts["paper_reject"]))
        for item in table.get_children():
            table.delete(item)
        for row in rows[-100:]:
            table.insert(
                "",
                "end",
                values=(
                    str(row.get("ts", ""))[-15:],
                    row.get("event", ""),
                    str(row.get("mint", ""))[:15],
                    row.get("score", ""),
                    row.get("reason", row.get("tx_type", "")),
                ),
            )
        positions.delete(0, "end")
        for row in [item for item in rows if item.get("event") == "paper_fill"][-12:]:
            mint = str(row.get("mint", ""))[:10]
            spent = row.get("spent_sol", 0)
            positions.insert("end", f"{mint}  {spent:.4f} SOL")
        chart.delete("all")
        score_rows = [
            row
            for row in rows
            if row.get("event") == "candidate" and isinstance(row.get("score"), (int, float))
        ][-45:]
        chart.create_text(
            10, 10, anchor="nw", text="Recent candidate score", fill=MUTED, font=("Segoe UI", 8)
        )
        if score_rows:
            points = []
            width = max(chart.winfo_width(), 300)
            for index, row in enumerate(score_rows):
                x = 12 + index * (width - 24) / max(1, len(score_rows) - 1)
                y = 88 - float(row["score"]) * 0.65
                points.extend((x, y))
            if len(points) >= 4:
                chart.create_line(*points, fill=GREEN, width=2, smooth=True)
        root.after(settings.dashboard_refresh_ms, refresh)

    refresh()
    root.mainloop()
