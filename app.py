"""
app.py - Tkinter Desktop GUI

A modern, dark-themed desktop application for the Smart To-Do List
Manager.  Reuses TaskManager / StorageManager so the GUI and CLI
share the same data layer.
"""

from __future__ import annotations

import logging
import os
import sys
import tkinter as tk
from tkinter import font as tkfont
from tkinter import messagebox, ttk
from datetime import date, datetime
from typing import Optional

# ── Ensure project root is importable ──────────────────────────────
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from task import Task
from task_manager import TaskManager
from storage import StorageManager

# ── Logging ────────────────────────────────────────────────────────
os.makedirs("logs", exist_ok=True)
logging.basicConfig(
    filename=os.path.join("logs", "app.log"),
    level=logging.DEBUG,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

# ══════════════════════════════════════════════════════════════════
# COLOUR PALETTE  (dark theme)
# ══════════════════════════════════════════════════════════════════
BG_DARK       = "#0f1117"
BG_SIDEBAR    = "#161822"
BG_CARD       = "#1c1f2e"
BG_INPUT      = "#252838"
BG_HOVER      = "#2a2d40"
FG_PRIMARY    = "#e4e6f0"
FG_SECONDARY  = "#8b8fa3"
FG_MUTED      = "#5c6078"
ACCENT        = "#6c63ff"     # purple accent
ACCENT_HOVER  = "#7f78ff"
GREEN         = "#2ecc71"
RED           = "#e74c3c"
YELLOW        = "#f1c40f"
ORANGE        = "#e67e22"
CYAN          = "#00bcd4"
PINK          = "#e84393"

PRIORITY_COLOURS = {"High": RED, "Medium": YELLOW, "Low": GREEN}

# ══════════════════════════════════════════════════════════════════
# HELPER WIDGETS
# ══════════════════════════════════════════════════════════════════

class RoundedButton(tk.Canvas):
    """A flat button rendered on a Canvas for a modern look."""

    def __init__(
        self, parent: tk.Widget, text: str, command, *,
        bg: str = ACCENT, fg: str = "#ffffff",
        hover_bg: str = ACCENT_HOVER,
        width: int = 140, height: int = 36,
        font_size: int = 11, **kw,
    ):
        super().__init__(
            parent, width=width, height=height,
            bg=parent["bg"], highlightthickness=0, **kw,
        )
        self._bg = bg
        self._hover_bg = hover_bg
        self._fg = fg
        self._command = command
        self._text = text
        self._font = ("Segoe UI", font_size, "bold")

        self._rect = self.create_rectangle(
            0, 0, width, height, fill=bg, outline="", width=0,
        )
        self._label = self.create_text(
            width // 2, height // 2, text=text,
            fill=fg, font=self._font,
        )

        self.bind("<Enter>", lambda e: self._on_enter())
        self.bind("<Leave>", lambda e: self._on_leave())
        self.bind("<ButtonRelease-1>", lambda e: self._command())

    def _on_enter(self):
        self.itemconfig(self._rect, fill=self._hover_bg)
        self.config(cursor="hand2")

    def _on_leave(self):
        self.itemconfig(self._rect, fill=self._bg)
        self.config(cursor="")


class PlaceholderEntry(tk.Entry):
    """Entry widget with greyed-out placeholder text."""

    def __init__(self, master, placeholder: str = "", **kw):
        super().__init__(master, **kw)
        self._placeholder = placeholder
        self._ph_colour = FG_MUTED
        self._fg_colour = kw.get("fg", FG_PRIMARY)
        self._show_placeholder()
        self.bind("<FocusIn>", self._on_focus_in)
        self.bind("<FocusOut>", self._on_focus_out)

    def _show_placeholder(self):
        self.insert(0, self._placeholder)
        self.config(fg=self._ph_colour)

    def _on_focus_in(self, _event):
        if self.get() == self._placeholder:
            self.delete(0, tk.END)
            self.config(fg=self._fg_colour)

    def _on_focus_out(self, _event):
        if not self.get():
            self._show_placeholder()

    def get_value(self) -> str:
        """Return the real value (empty string if only placeholder)."""
        val = self.get()
        return "" if val == self._placeholder else val


# ══════════════════════════════════════════════════════════════════
# MAIN APPLICATION
# ══════════════════════════════════════════════════════════════════

class TodoApp(tk.Tk):
    """Root application window."""

    def __init__(self) -> None:
        super().__init__()
        self.title("Smart To-Do List Manager")
        self.geometry("1100x700")
        self.minsize(900, 550)
        self.configure(bg=BG_DARK)
        self.manager = TaskManager()
        logger.info("GUI application started — %d tasks loaded.", len(self.manager.tasks))

        # ── Try to set icon silently ──
        try:
            self.iconbitmap(default="")
        except Exception:
            pass

        # ── Fonts ──
        self.font_title  = ("Segoe UI", 22, "bold")
        self.font_heading = ("Segoe UI", 14, "bold")
        self.font_body   = ("Segoe UI", 11)
        self.font_small  = ("Segoe UI", 9)

        # ── Ttk style (for Treeview / Scrollbar) ──
        self._setup_styles()

        # ── Layout skeleton ──
        self._build_sidebar()
        self._build_main_area()

        # ── Show dashboard on launch ──
        self._show_dashboard()

    # ──────────────────────────────────────────────────────────────
    # TTK STYLES
    # ──────────────────────────────────────────────────────────────
    def _setup_styles(self):
        style = ttk.Style(self)
        style.theme_use("clam")

        style.configure("Treeview",
            background=BG_CARD, foreground=FG_PRIMARY,
            fieldbackground=BG_CARD, rowheight=32,
            font=("Segoe UI", 10),
            borderwidth=0,
        )
        style.configure("Treeview.Heading",
            background=BG_SIDEBAR, foreground=FG_SECONDARY,
            font=("Segoe UI", 10, "bold"), borderwidth=0,
        )
        style.map("Treeview",
            background=[("selected", ACCENT)],
            foreground=[("selected", "#ffffff")],
        )
        style.configure("Vertical.TScrollbar",
            background=BG_CARD, troughcolor=BG_DARK,
            arrowcolor=FG_SECONDARY, borderwidth=0,
        )

    # ──────────────────────────────────────────────────────────────
    # SIDEBAR
    # ──────────────────────────────────────────────────────────────
    def _build_sidebar(self):
        self.sidebar = tk.Frame(self, bg=BG_SIDEBAR, width=220)
        self.sidebar.pack(side=tk.LEFT, fill=tk.Y)
        self.sidebar.pack_propagate(False)

        # Brand
        tk.Label(
            self.sidebar, text="📝 To-Do", font=("Segoe UI", 18, "bold"),
            bg=BG_SIDEBAR, fg=ACCENT,
        ).pack(pady=(28, 4))
        tk.Label(
            self.sidebar, text="Smart Manager", font=("Segoe UI", 10),
            bg=BG_SIDEBAR, fg=FG_SECONDARY,
        ).pack(pady=(0, 24))

        # Divider
        tk.Frame(self.sidebar, bg=BG_HOVER, height=1).pack(fill=tk.X, padx=18)

        # Nav items
        nav_items: list[tuple[str, str, callable]] = [
            ("📊", "Dashboard",    self._show_dashboard),
            ("📋", "All Tasks",    self._show_all_tasks),
            ("➕", "Add Task",     self._show_add_task),
            ("🔍", "Search",       self._show_search),
            ("🗂️", "Filter",       self._show_filter),
            ("📈", "Sort",         self._show_sort),
        ]

        self._nav_buttons: list[tk.Frame] = []
        for icon, label, cmd in nav_items:
            btn = self._sidebar_button(icon, label, cmd)
            self._nav_buttons.append(btn)

        # Bottom spacer + version
        self.sidebar.pack_propagate(False)
        tk.Label(
            self.sidebar, text="v1.0.0", font=("Segoe UI", 8),
            bg=BG_SIDEBAR, fg=FG_MUTED,
        ).pack(side=tk.BOTTOM, pady=12)

    def _sidebar_button(self, icon: str, text: str, command) -> tk.Frame:
        frm = tk.Frame(self.sidebar, bg=BG_SIDEBAR, cursor="hand2")
        frm.pack(fill=tk.X, padx=10, pady=2)

        lbl = tk.Label(
            frm, text=f"  {icon}  {text}", font=("Segoe UI", 12),
            bg=BG_SIDEBAR, fg=FG_PRIMARY, anchor="w",
        )
        lbl.pack(fill=tk.X, ipady=8, padx=4)

        for widget in (frm, lbl):
            widget.bind("<Enter>", lambda e, f=frm, l=lbl: (
                f.config(bg=BG_HOVER), l.config(bg=BG_HOVER),
            ))
            widget.bind("<Leave>", lambda e, f=frm, l=lbl: (
                f.config(bg=BG_SIDEBAR), l.config(bg=BG_SIDEBAR),
            ))
            widget.bind("<Button-1>", lambda e, c=command: c())

        return frm

    # ──────────────────────────────────────────────────────────────
    # MAIN CONTENT AREA
    # ──────────────────────────────────────────────────────────────
    def _build_main_area(self):
        self.main_area = tk.Frame(self, bg=BG_DARK)
        self.main_area.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

    def _clear_main(self):
        """Destroy all children of the main content area."""
        for child in self.main_area.winfo_children():
            child.destroy()

    def _page_title(self, text: str) -> tk.Label:
        lbl = tk.Label(
            self.main_area, text=text, font=self.font_title,
            bg=BG_DARK, fg=FG_PRIMARY, anchor="w",
        )
        lbl.pack(fill=tk.X, padx=30, pady=(24, 6))
        return lbl

    def _page_subtitle(self, text: str) -> tk.Label:
        lbl = tk.Label(
            self.main_area, text=text, font=self.font_body,
            bg=BG_DARK, fg=FG_SECONDARY, anchor="w",
        )
        lbl.pack(fill=tk.X, padx=30, pady=(0, 16))
        return lbl

    # ──────────────────────────────────────────────────────────────
    # PAGE: DASHBOARD
    # ──────────────────────────────────────────────────────────────
    def _show_dashboard(self):
        self._clear_main()
        self._page_title("Dashboard")
        self._page_subtitle("Overview of your tasks at a glance")

        stats = self.manager.get_statistics()

        # ── Stat cards ──
        cards_frame = tk.Frame(self.main_area, bg=BG_DARK)
        cards_frame.pack(fill=tk.X, padx=30, pady=(0, 10))

        card_data: list[tuple[str, str, str]] = [
            (str(stats["total"]),     "Total Tasks",   CYAN),
            (str(stats["completed"]), "Completed",     GREEN),
            (str(stats["pending"]),   "Pending",       YELLOW),
            (str(stats["overdue"]),   "Overdue",       RED),
            (str(stats["due_today"]), "Due Today",     PINK),
            (str(stats["high_priority_pending"]), "High Priority", ORANGE),
        ]

        for i, (value, label, colour) in enumerate(card_data):
            card = tk.Frame(cards_frame, bg=BG_CARD, padx=16, pady=12)
            card.grid(row=i // 3, column=i % 3, padx=8, pady=8, sticky="nsew")
            cards_frame.columnconfigure(i % 3, weight=1)

            tk.Label(card, text=value, font=("Segoe UI", 28, "bold"),
                     bg=BG_CARD, fg=colour).pack(anchor="w")
            tk.Label(card, text=label, font=("Segoe UI", 10),
                     bg=BG_CARD, fg=FG_SECONDARY).pack(anchor="w")

        # ── Progress bar ──
        prog_frame = tk.Frame(self.main_area, bg=BG_CARD, padx=20, pady=16)
        prog_frame.pack(fill=tk.X, padx=30, pady=(4, 10))

        pct = stats["completion_pct"]
        tk.Label(prog_frame, text=f"Completion: {pct}%",
                 font=self.font_heading, bg=BG_CARD, fg=FG_PRIMARY).pack(anchor="w")

        bar_bg = tk.Frame(prog_frame, bg=BG_INPUT, height=18)
        bar_bg.pack(fill=tk.X, pady=(8, 0))
        bar_bg.update_idletasks()
        bar_width = max(bar_bg.winfo_width(), 1)
        fill_width = max(int(bar_width * pct / 100), 0)

        bar_fill = tk.Frame(bar_bg, bg=GREEN, height=18, width=fill_width)
        bar_fill.place(x=0, y=0, height=18, width=fill_width)

        # Animate the bar after render
        def _animate_bar(current=0):
            target = int(bar_bg.winfo_width() * pct / 100)
            if current < target:
                step = max(1, (target - current) // 10)
                current = min(current + step, target)
                bar_fill.place_configure(width=current)
                self.after(16, _animate_bar, current)
        self.after(200, _animate_bar)

        # ── Recent tasks ──
        recent_lbl = tk.Label(self.main_area, text="Recent Tasks",
                              font=self.font_heading, bg=BG_DARK, fg=FG_PRIMARY, anchor="w")
        recent_lbl.pack(fill=tk.X, padx=30, pady=(10, 4))

        recent = sorted(self.manager.tasks, key=lambda t: t.created_at, reverse=True)[:5]
        if recent:
            self._build_task_table(recent)
        else:
            tk.Label(self.main_area, text="No tasks yet — add one to get started!",
                     font=self.font_body, bg=BG_DARK, fg=FG_MUTED).pack(padx=30, pady=20)

    # ──────────────────────────────────────────────────────────────
    # PAGE: ALL TASKS
    # ──────────────────────────────────────────────────────────────
    def _show_all_tasks(self):
        self._clear_main()
        self._page_title("All Tasks")
        self._page_subtitle(f"{len(self.manager.tasks)} task(s) in total")

        if not self.manager.tasks:
            tk.Label(self.main_area, text="No tasks. Click ➕ Add Task to create one.",
                     font=self.font_body, bg=BG_DARK, fg=FG_MUTED).pack(pady=40)
            return

        # Action bar
        bar = tk.Frame(self.main_area, bg=BG_DARK)
        bar.pack(fill=tk.X, padx=30, pady=(0, 8))

        RoundedButton(bar, "✔ Complete", self._action_complete,
                      bg=GREEN, hover_bg="#27ae60", width=130).pack(side=tk.LEFT, padx=(0,6))
        RoundedButton(bar, "↩ Pending", self._action_pending,
                      bg=YELLOW, hover_bg="#d4ac0d", fg="#000", width=130).pack(side=tk.LEFT, padx=(0,6))
        RoundedButton(bar, "✏ Edit", self._action_edit,
                      bg=CYAN, hover_bg="#0097a7", width=100).pack(side=tk.LEFT, padx=(0,6))
        RoundedButton(bar, "🗑 Delete", self._action_delete,
                      bg=RED, hover_bg="#c0392b", width=110).pack(side=tk.LEFT, padx=(0,6))
        RoundedButton(bar, "🧹 Bulk Delete Done", self._action_bulk_delete,
                      bg="#8e44ad", hover_bg="#7d3c98", width=175).pack(side=tk.RIGHT)

        self._build_task_table(self.manager.tasks)

    # ──────────────────────────────────────────────────────────────
    # SHARED: TASK TABLE
    # ──────────────────────────────────────────────────────────────
    def _build_task_table(self, tasks: list[Task]):
        """Build a Treeview table showing the given tasks."""
        container = tk.Frame(self.main_area, bg=BG_DARK)
        container.pack(fill=tk.BOTH, expand=True, padx=30, pady=(0, 16))

        columns = ("id", "title", "priority", "category", "due", "status")
        self.tree = ttk.Treeview(container, columns=columns, show="headings", selectmode="browse")

        col_cfg = [
            ("id",       "ID",       50,  tk.CENTER),
            ("title",    "Title",    260, tk.W),
            ("priority", "Priority", 90,  tk.CENTER),
            ("category", "Category", 120, tk.CENTER),
            ("due",      "Due Date", 120, tk.CENTER),
            ("status",   "Status",   100, tk.CENTER),
        ]
        for cid, heading, width, anchor in col_cfg:
            self.tree.heading(cid, text=heading)
            self.tree.column(cid, width=width, anchor=anchor, minwidth=50)

        vsb = ttk.Scrollbar(container, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)

        # Tag colours
        self.tree.tag_configure("completed",  foreground=GREEN)
        self.tree.tag_configure("overdue",    foreground=RED)
        self.tree.tag_configure("pending",    foreground=YELLOW)
        self.tree.tag_configure("pri_high",   foreground=RED)
        self.tree.tag_configure("pri_medium", foreground=YELLOW)
        self.tree.tag_configure("pri_low",    foreground=GREEN)

        for t in tasks:
            status = t.status_label
            tag = status.lower()
            due_display = t.due_date if t.due_date else "—"
            self.tree.insert("", tk.END, iid=str(t.id), values=(
                t.id, t.title, t.priority, t.category, due_display, status,
            ), tags=(tag,))

        # Double-click to view details
        self.tree.bind("<Double-1>", self._on_tree_double_click)

    def _selected_task_id(self) -> Optional[int]:
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("No Selection", "Please select a task first.")
            return None
        return int(sel[0])

    def _on_tree_double_click(self, _event):
        task_id = self._selected_task_id()
        if task_id is None:
            return
        task = self.manager.get_task_by_id(task_id)
        if task is None:
            return
        self._show_task_detail(task)

    # ──────────────────────────────────────────────────────────────
    # TASK DETAIL POPUP
    # ──────────────────────────────────────────────────────────────
    def _show_task_detail(self, task: Task):
        win = tk.Toplevel(self)
        win.title(f"Task #{task.id}")
        win.geometry("480x420")
        win.configure(bg=BG_CARD)
        win.resizable(False, False)
        win.grab_set()

        tk.Label(win, text=task.title, font=("Segoe UI", 16, "bold"),
                 bg=BG_CARD, fg=FG_PRIMARY, wraplength=440).pack(padx=20, pady=(20, 6), anchor="w")

        fields = [
            ("Description", task.description or "—"),
            ("Priority",    task.priority),
            ("Category",    task.category),
            ("Due Date",    task.due_date or "No due date"),
            ("Status",      task.status_label),
            ("Created",     _fmt_dt(task.created_at)),
            ("Completed At", _fmt_dt(task.completed_at) if task.completed_at else "—"),
        ]
        for label, value in fields:
            row = tk.Frame(win, bg=BG_CARD)
            row.pack(fill=tk.X, padx=20, pady=3)
            tk.Label(row, text=f"{label}:", font=("Segoe UI", 10, "bold"),
                     bg=BG_CARD, fg=FG_SECONDARY, width=14, anchor="w").pack(side=tk.LEFT)
            fg = GREEN if label == "Status" and task.completed else (
                 RED if label == "Status" and task.is_overdue() else FG_PRIMARY)
            tk.Label(row, text=value, font=("Segoe UI", 10),
                     bg=BG_CARD, fg=fg, anchor="w", wraplength=300).pack(side=tk.LEFT, fill=tk.X)

        RoundedButton(win, "Close", win.destroy, width=100).pack(pady=20)

    # ──────────────────────────────────────────────────────────────
    # ACTION HANDLERS (from task list)
    # ──────────────────────────────────────────────────────────────
    def _action_complete(self):
        tid = self._selected_task_id()
        if tid is None:
            return
        result = self.manager.mark_complete(tid)
        if result:
            messagebox.showinfo("Done", f"Task [{tid}] marked as completed!")
            self._show_all_tasks()
        else:
            messagebox.showerror("Error", f"Task [{tid}] not found.")

    def _action_pending(self):
        tid = self._selected_task_id()
        if tid is None:
            return
        result = self.manager.mark_pending(tid)
        if result:
            messagebox.showinfo("Done", f"Task [{tid}] reverted to pending.")
            self._show_all_tasks()
        else:
            messagebox.showerror("Error", f"Task [{tid}] not found.")

    def _action_delete(self):
        tid = self._selected_task_id()
        if tid is None:
            return
        task = self.manager.get_task_by_id(tid)
        if not task:
            messagebox.showerror("Error", f"Task [{tid}] not found.")
            return
        if messagebox.askyesno("Confirm Delete", f"Delete task [{tid}] '{task.title}'?"):
            self.manager.delete_task(tid)
            messagebox.showinfo("Deleted", f"Task [{tid}] deleted.")
            self._show_all_tasks()

    def _action_bulk_delete(self):
        count = len(self.manager.filter_completed())
        if count == 0:
            messagebox.showinfo("Nothing to Delete", "No completed tasks found.")
            return
        if messagebox.askyesno("Confirm", f"Delete all {count} completed task(s)?"):
            removed = self.manager.bulk_delete_completed()
            messagebox.showinfo("Done", f"{removed} completed task(s) deleted.")
            self._show_all_tasks()

    def _action_edit(self):
        tid = self._selected_task_id()
        if tid is None:
            return
        task = self.manager.get_task_by_id(tid)
        if not task:
            messagebox.showerror("Error", f"Task [{tid}] not found.")
            return
        self._show_edit_task(task)

    # ──────────────────────────────────────────────────────────────
    # PAGE: ADD TASK
    # ──────────────────────────────────────────────────────────────
    def _show_add_task(self):
        self._clear_main()
        self._page_title("Add New Task")
        self._page_subtitle("Fill in the details below to create a task")
        self._build_task_form()

    def _build_task_form(self, task: Optional[Task] = None):
        """Build the add / edit form.  If *task* is given, pre-fill."""
        form = tk.Frame(self.main_area, bg=BG_CARD, padx=28, pady=24)
        form.pack(fill=tk.X, padx=30, pady=(0, 16))

        entries: dict[str, tk.Widget] = {}

        def _add_field(label: str, key: str, default: str = "", row: int = 0):
            tk.Label(form, text=label, font=("Segoe UI", 11, "bold"),
                     bg=BG_CARD, fg=FG_SECONDARY).grid(row=row, column=0, sticky="w", pady=6)
            e = tk.Entry(form, font=self.font_body, bg=BG_INPUT, fg=FG_PRIMARY,
                         insertbackground=FG_PRIMARY, relief="flat", bd=0)
            e.grid(row=row, column=1, sticky="ew", padx=(12, 0), pady=6, ipady=6)
            if default:
                e.insert(0, default)
            entries[key] = e

        form.columnconfigure(1, weight=1)

        _add_field("Title *",        "title",       task.title if task else "", 0)
        _add_field("Description",    "description", task.description if task else "", 1)
        _add_field("Category",       "category",    task.category if task else "General", 3)
        _add_field("Due Date",       "due_date",    task.due_date if task and task.due_date else "", 4)

        # Priority combo
        tk.Label(form, text="Priority", font=("Segoe UI", 11, "bold"),
                 bg=BG_CARD, fg=FG_SECONDARY).grid(row=2, column=0, sticky="w", pady=6)
        pri_var = tk.StringVar(value=task.priority if task else "Medium")
        pri_combo = ttk.Combobox(form, textvariable=pri_var,
                                  values=["High", "Medium", "Low"],
                                  state="readonly", font=self.font_body)
        pri_combo.grid(row=2, column=1, sticky="ew", padx=(12, 0), pady=6, ipady=4)
        entries["priority"] = pri_var

        # Hint
        tk.Label(form, text="Date format: YYYY-MM-DD", font=self.font_small,
                 bg=BG_CARD, fg=FG_MUTED).grid(row=5, column=1, sticky="w", padx=(12, 0))

        # Buttons
        btn_frame = tk.Frame(self.main_area, bg=BG_DARK)
        btn_frame.pack(fill=tk.X, padx=30, pady=(0, 16))

        if task:
            RoundedButton(btn_frame, "💾 Save Changes",
                          lambda: self._submit_edit(task.id, entries),
                          width=180).pack(side=tk.LEFT)
            RoundedButton(btn_frame, "Cancel", self._show_all_tasks,
                          bg=FG_MUTED, hover_bg=FG_SECONDARY, width=100).pack(side=tk.LEFT, padx=8)
        else:
            RoundedButton(btn_frame, "➕ Add Task",
                          lambda: self._submit_add(entries),
                          width=160).pack(side=tk.LEFT)

    def _submit_add(self, entries: dict):
        title = entries["title"].get().strip()
        if not title:
            messagebox.showwarning("Validation", "Title is required.")
            return
        due = entries["due_date"].get().strip() or None
        if due and not _valid_date(due):
            messagebox.showwarning("Validation", "Invalid date. Use YYYY-MM-DD.")
            return

        self.manager.add_task(
            title=title,
            description=entries["description"].get().strip(),
            priority=entries["priority"].get(),
            category=entries["category"].get().strip() or "General",
            due_date=due,
        )
        messagebox.showinfo("Success", f"Task '{title}' created!")
        self._show_all_tasks()

    # ──────────────────────────────────────────────────────────────
    # PAGE: EDIT TASK
    # ──────────────────────────────────────────────────────────────
    def _show_edit_task(self, task: Task):
        self._clear_main()
        self._page_title(f"Edit Task #{task.id}")
        self._page_subtitle("Modify the fields below and save")
        self._build_task_form(task)

    def _submit_edit(self, task_id: int, entries: dict):
        title = entries["title"].get().strip()
        if not title:
            messagebox.showwarning("Validation", "Title is required.")
            return
        due = entries["due_date"].get().strip() or None
        if due and not _valid_date(due):
            messagebox.showwarning("Validation", "Invalid date. Use YYYY-MM-DD.")
            return

        self.manager.edit_task(
            task_id=task_id,
            title=title,
            description=entries["description"].get().strip(),
            priority=entries["priority"].get(),
            category=entries["category"].get().strip() or "General",
            due_date=due,
        )
        messagebox.showinfo("Saved", f"Task [{task_id}] updated!")
        self._show_all_tasks()

    # ──────────────────────────────────────────────────────────────
    # PAGE: SEARCH
    # ──────────────────────────────────────────────────────────────
    def _show_search(self):
        self._clear_main()
        self._page_title("Search Tasks")
        self._page_subtitle("Find tasks by title or keyword")

        search_bar = tk.Frame(self.main_area, bg=BG_DARK)
        search_bar.pack(fill=tk.X, padx=30, pady=(0, 12))

        entry = PlaceholderEntry(search_bar, placeholder="Type to search...",
                                  font=self.font_body, bg=BG_INPUT, fg=FG_PRIMARY,
                                  insertbackground=FG_PRIMARY, relief="flat", bd=0)
        entry.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=8, padx=(0, 8))

        mode_var = tk.StringVar(value="keyword")
        tk.Radiobutton(search_bar, text="Keyword", variable=mode_var, value="keyword",
                       bg=BG_DARK, fg=FG_PRIMARY, selectcolor=BG_INPUT,
                       activebackground=BG_DARK, activeforeground=FG_PRIMARY,
                       font=self.font_small).pack(side=tk.LEFT, padx=4)
        tk.Radiobutton(search_bar, text="Title", variable=mode_var, value="title",
                       bg=BG_DARK, fg=FG_PRIMARY, selectcolor=BG_INPUT,
                       activebackground=BG_DARK, activeforeground=FG_PRIMARY,
                       font=self.font_small).pack(side=tk.LEFT, padx=4)

        results_frame_ref = [None]  # mutable ref for the results area

        def do_search():
            query = entry.get_value()
            if not query:
                messagebox.showinfo("Search", "Enter a search term.")
                return
            if results_frame_ref[0]:
                results_frame_ref[0].destroy()
            if mode_var.get() == "title":
                matches = self.manager.search_by_title(query)
            else:
                matches = self.manager.search_by_keyword(query)

            results_frame_ref[0] = tk.Frame(self.main_area, bg=BG_DARK)
            results_frame_ref[0].pack(fill=tk.BOTH, expand=True)

            if matches:
                tk.Label(results_frame_ref[0], text=f"{len(matches)} result(s) for \"{query}\"",
                         font=self.font_body, bg=BG_DARK, fg=GREEN, anchor="w").pack(
                    fill=tk.X, padx=30, pady=(0, 4))
                # Build table inside results_frame
                old_main = self.main_area
                self.main_area = results_frame_ref[0]
                self._build_task_table(matches)
                self.main_area = old_main
            else:
                tk.Label(results_frame_ref[0], text=f"No results for \"{query}\".",
                         font=self.font_body, bg=BG_DARK, fg=RED).pack(pady=20)

        RoundedButton(search_bar, "🔍 Search", do_search, width=110).pack(side=tk.LEFT, padx=(8, 0))

    # ──────────────────────────────────────────────────────────────
    # PAGE: FILTER
    # ──────────────────────────────────────────────────────────────
    def _show_filter(self):
        self._clear_main()
        self._page_title("Filter Tasks")
        self._page_subtitle("Narrow down tasks by status, priority, or category")

        ctrl = tk.Frame(self.main_area, bg=BG_CARD, padx=16, pady=14)
        ctrl.pack(fill=tk.X, padx=30, pady=(0, 12))

        buttons_data: list[tuple[str, str, callable]] = [
            ("Completed",  GREEN,  lambda: self._apply_filter(self.manager.filter_completed(), "Completed")),
            ("Pending",    YELLOW, lambda: self._apply_filter(self.manager.filter_pending(), "Pending")),
            ("Overdue",    RED,    lambda: self._apply_filter(self.manager.filter_overdue(), "Overdue")),
            ("Due Today",  PINK,   lambda: self._apply_filter(self.manager.filter_due_today(), "Due Today")),
        ]
        for text, colour, cmd in buttons_data:
            RoundedButton(ctrl, text, cmd, bg=colour,
                          hover_bg=colour, fg="#000" if colour == YELLOW else "#fff",
                          width=120, height=34).pack(side=tk.LEFT, padx=4)

        # Priority filter row
        pri_frame = tk.Frame(self.main_area, bg=BG_DARK)
        pri_frame.pack(fill=tk.X, padx=30, pady=(0, 6))
        tk.Label(pri_frame, text="Priority:", font=self.font_body,
                 bg=BG_DARK, fg=FG_SECONDARY).pack(side=tk.LEFT)
        for pri in ("High", "Medium", "Low"):
            col = PRIORITY_COLOURS[pri]
            RoundedButton(pri_frame, pri,
                          lambda p=pri: self._apply_filter(self.manager.filter_by_priority(p), f"Priority: {p}"),
                          bg=col, hover_bg=col, fg="#000" if pri != "High" else "#fff",
                          width=90, height=30, font_size=10).pack(side=tk.LEFT, padx=4)

        # Category filter row
        cat_frame = tk.Frame(self.main_area, bg=BG_DARK)
        cat_frame.pack(fill=tk.X, padx=30, pady=(0, 12))
        tk.Label(cat_frame, text="Category:", font=self.font_body,
                 bg=BG_DARK, fg=FG_SECONDARY).pack(side=tk.LEFT)
        for cat in self.manager.get_categories():
            RoundedButton(cat_frame, cat,
                          lambda c=cat: self._apply_filter(self.manager.filter_by_category(c), f"Category: {c}"),
                          bg=BG_HOVER, hover_bg=ACCENT, width=max(80, len(cat)*10),
                          height=30, font_size=10).pack(side=tk.LEFT, padx=4)

        # Placeholder for results
        self._filter_results = tk.Frame(self.main_area, bg=BG_DARK)
        self._filter_results.pack(fill=tk.BOTH, expand=True)

    def _apply_filter(self, tasks: list[Task], label: str):
        # Clear old results only
        if hasattr(self, "_filter_results") and self._filter_results.winfo_exists():
            for child in self._filter_results.winfo_children():
                child.destroy()

            if tasks:
                tk.Label(self._filter_results, text=f"{len(tasks)} result(s) — {label}",
                         font=self.font_body, bg=BG_DARK, fg=GREEN, anchor="w").pack(
                    fill=tk.X, padx=30, pady=(0, 4))
                old_main = self.main_area
                self.main_area = self._filter_results
                self._build_task_table(tasks)
                self.main_area = old_main
            else:
                tk.Label(self._filter_results, text=f"No tasks match: {label}",
                         font=self.font_body, bg=BG_DARK, fg=RED).pack(pady=20)

    # ──────────────────────────────────────────────────────────────
    # PAGE: SORT
    # ──────────────────────────────────────────────────────────────
    def _show_sort(self):
        self._clear_main()
        self._page_title("Sort Tasks")
        self._page_subtitle("Re-order tasks by different criteria")

        ctrl = tk.Frame(self.main_area, bg=BG_CARD, padx=16, pady=14)
        ctrl.pack(fill=tk.X, padx=30, pady=(0, 12))

        sorts: list[tuple[str, callable]] = [
            ("Due Date ↑",     lambda: self._apply_sort(self.manager.sorted_by_due_date(), "Due Date")),
            ("Priority ↓",     lambda: self._apply_sort(self.manager.sorted_by_priority(), "Priority")),
            ("Created ↑",      lambda: self._apply_sort(self.manager.sorted_by_creation_date(), "Created")),
            ("Status",         lambda: self._apply_sort(self.manager.sorted_by_completion_status(), "Status")),
        ]
        for label, cmd in sorts:
            RoundedButton(ctrl, label, cmd, width=130, height=34).pack(side=tk.LEFT, padx=4)

        self._sort_results = tk.Frame(self.main_area, bg=BG_DARK)
        self._sort_results.pack(fill=tk.BOTH, expand=True)

        # Show default (by priority)
        self._apply_sort(self.manager.sorted_by_priority(), "Priority")

    def _apply_sort(self, tasks: list[Task], label: str):
        if hasattr(self, "_sort_results") and self._sort_results.winfo_exists():
            for child in self._sort_results.winfo_children():
                child.destroy()
            if tasks:
                old_main = self.main_area
                self.main_area = self._sort_results
                self._build_task_table(tasks)
                self.main_area = old_main
            else:
                tk.Label(self._sort_results, text="No tasks to sort.",
                         font=self.font_body, bg=BG_DARK, fg=FG_MUTED).pack(pady=20)


# ══════════════════════════════════════════════════════════════════
# UTILITY FUNCTIONS
# ══════════════════════════════════════════════════════════════════

def _valid_date(s: str) -> bool:
    try:
        date.fromisoformat(s)
        return True
    except ValueError:
        return False


def _fmt_dt(iso: Optional[str]) -> str:
    if not iso:
        return "—"
    try:
        dt = datetime.fromisoformat(iso)
        return dt.strftime("%b %d, %Y  %I:%M %p")
    except ValueError:
        return iso


# ══════════════════════════════════════════════════════════════════
# ENTRY POINT
# ══════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    app = TodoApp()
    app.mainloop()
