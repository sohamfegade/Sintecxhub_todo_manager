# 📝 Smart To-Do List Manager

A production-quality **desktop task manager** built with Python, featuring both a **Tkinter GUI** and a **menu-driven CLI**. Designed to demonstrate clean architecture, OOP principles, and professional code quality — ideal for **GitHub portfolios** and **internship interviews**.

---

## ✨ Features

### Core Task Management
- **Add** tasks with title, description, priority, category, and due date
- **Edit** existing task fields interactively
- **Delete** tasks with confirmation prompt
- **Mark Complete** / **Mark Pending** — toggle task status
- **Bulk Delete** all completed tasks at once

### Search & Filter
- Search by **title** or **keyword** (scans title + description)
- Filter by **priority** (High / Medium / Low)
- Filter by **category**
- Filter by **due date**
- View **completed**, **pending**, or **overdue** tasks

### Sorting
- Sort by **due date**, **priority**, **creation date**, or **completion status**

### Dashboard
- Total / Completed / Pending task counts
- Visual **progress bar**
- Overdue & due-today alerts
- High-priority pending count

### Dual Interface
- 🖥️ **Tkinter Desktop GUI** — modern dark-themed window with sidebar navigation, stat cards, animated progress bar, and interactive task table
- ⌨️ **Coloured CLI** (via `colorama`) — green, red, yellow, cyan indicators with `tqdm` progress bars

### Professional Extras
- 📁 **JSON persistence** — auto-creates data file, prevents corruption via atomic writes
- 🔄 **Automatic backups** — timestamped + latest snapshot before every save
- 📝 **Logging** — all operations written to `logs/app.log`
- 🛡️ **Input validation** — dates, priorities, empty fields, numeric IDs
- 🎨 **Dark theme GUI** — colour-coded statuses (green = completed, red = overdue, yellow = pending)

---

## 📂 Project Structure

```
To_Do_manager/
│
├── app.py               # 🖥️  Tkinter desktop GUI (run this for the GUI)
├── main.py              # ⌨️  CLI entry point — menus & user interaction
├── task.py              # Task data model
├── task_manager.py      # Business logic (CRUD, search, filter, stats)
├── storage.py           # JSON I/O, backup, corrupt-file recovery
├── utils.py             # Validation, formatting, coloured output helpers
│
├── tasks.json           # Persistent task data (auto-created)
├── requirements.txt     # Python dependencies
├── README.md            # This file
│
├── logs/
│   └── app.log          # Application log (auto-created)
│
└── backups/
    ├── tasks_backup.json              # Latest backup
    └── tasks_backup_YYYYMMDD_HHMMSS.json  # Timestamped backups
```

---

## 🛠️ Installation

### Prerequisites
- **Python 3.10+** (uses `match` expressions via `if/elif`, `date.fromisoformat`, type hints)

### Steps

```bash
# 1. Clone the repository
git clone https://github.com/<your-username>/To_Do_manager.git
cd To_Do_manager

# 2. (Recommended) Create a virtual environment
python -m venv venv
# Windows
venv\Scripts\activate
# macOS / Linux
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt
```

---

## 🚀 Usage

### Desktop GUI (Recommended)

```bash
python app.py
```

A modern **dark-themed window** opens with sidebar navigation:

| Sidebar Page | What You Can Do |
|--------------|-----------------|
| 📊 Dashboard | View stat cards, animated progress bar, and recent tasks |
| 📋 All Tasks | Full task table — Complete, Pending, Edit, Delete, Bulk Delete |
| ➕ Add Task  | Form with title, description, priority dropdown, category, due date |
| 🔍 Search    | Keyword or title search with instant results |
| 🗂️ Filter    | One-click buttons for status, priority, and category filters |
| 📈 Sort      | Sort by due date, priority, creation date, or status |

**Tip:** Double-click any task row to see its full details.

### Terminal CLI

```bash
python main.py
```

You will see a coloured, menu-driven interface:

```
╔════════════════════════════════════════════════════╗
║          Smart To-Do List Manager                  ║
╚════════════════════════════════════════════════════╝
   1. Add Task
   2. View All Tasks
   3. Edit Task
   4. Delete Task
   5. Mark Task Complete
   6. Mark Task Pending
   7. Bulk Delete Completed
   8. Search & Filter
   9. Sort Tasks
  10. Dashboard
  11. Exit
```

Navigate by entering the menu number. All operations loop until you choose **Exit**.

> **Note:** Both interfaces share the same `tasks.json` — changes in the GUI are visible in the CLI and vice versa.

---

## 📸 Screenshots

> *Replace the placeholders below with actual screenshots from your machine.*

### Desktop GUI

| Feature | Screenshot |
|---------|-----------|
| Dashboard | `screenshots/gui_dashboard.png` |
| All Tasks | `screenshots/gui_all_tasks.png` |
| Add Task | `screenshots/gui_add_task.png` |
| Search | `screenshots/gui_search.png` |
| Filter | `screenshots/gui_filter.png` |

### Terminal CLI

| Feature | Screenshot |
|---------|-----------|
| Main Menu | `screenshots/cli_main_menu.png` |
| Dashboard | `screenshots/cli_dashboard.png` |

---

## 🏗️ Architecture

```
┌───────────┐
│  app.py   │──────┐
│ (Tkinter) │      │
└───────────┘      ▼
              ┌───────────────┐       ┌────────────────┐
┌───────────┐ │ TaskManager   │──────▶│ StorageManager │
│  main.py  │─▶ (Business     │       │ (JSON I/O,     │
│  (CLI)    │ │  Logic)       │       │  Backups)      │
└───────────┘ └───────────────┘       └────────────────┘
                    │
                    ▼
              ┌────────────┐
              │   Task     │
              │   (Model)  │
              └────────────┘
```

- **app.py** — Tkinter desktop GUI (sidebar, dashboard, forms, task table).
- **main.py** — Terminal CLI with coloured menus and progress bars.
- **TaskManager** — Pure business logic (CRUD, search, filter, sort, stats) — no I/O.
- **StorageManager** — File read/write, atomic saves, automatic backups.
- **Task** — Data model with serialisation, status helpers, overdue detection.
- **utils.py** — Shared validators and formatters (used by CLI).

> Both `app.py` and `main.py` are thin presentation layers. All logic lives in `TaskManager`.

---

## 🧪 Code Quality

| Practice | Details |
|----------|---------|
| **PEP 8** | Fully compliant naming, spacing, line length |
| **Type Hints** | Every function signature annotated |
| **Docstrings** | Google-style docstrings on all public methods |
| **Logging** | Structured file logging with rotation-ready format |
| **Error Handling** | Graceful recovery from corrupt JSON, invalid input, OS errors |
| **No Duplication** | Shared utilities in `utils.py`; single-responsibility classes |

---

## 🔮 Future Enhancements

- [x] **GUI** — Tkinter desktop front-end with dark theme ✅
- [ ] **Recurring tasks** — daily, weekly, monthly schedules
- [ ] **Sub-tasks** — nested task hierarchies
- [ ] **Tags** — multi-label tagging for flexible categorisation
- [ ] **Export** — generate PDF or CSV reports
- [ ] **Notifications** — desktop reminders for upcoming due dates
- [ ] **REST API** — expose task CRUD via Flask / FastAPI
- [ ] **Database backend** — migrate from JSON to SQLite / PostgreSQL
- [ ] **Unit tests** — pytest suite with full coverage
- [ ] **Web front-end** — browser-based UI with responsive design

---

## 📄 License

This project is open-source and available under the [MIT License](LICENSE).

---

## 🤝 Contributing

Contributions, issues, and feature requests are welcome! Feel free to fork the repo and submit a pull request.

---

> Built with ❤️ in Python — designed for learning, showcasing, and real-world productivity.
