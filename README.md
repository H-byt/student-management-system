# Student Management System 🎓

A full-featured Student Management System built with **Python + Flask + HTML/CSS + SQLite**.

## Features
- 🔐 Login / Logout (Admin auth)
- 📊 Dashboard with stats & department breakdown
- 👥 Students — Add, Edit, Delete, Search, View detail
- 📅 Attendance — Mark per subject per date (Present/Absent), "All Present" shortcut
- 📈 Marks — Add/delete marks, see percentage, per-student history
- 🎨 Dark mode UI with modern design

## Setup & Run

```bash
# 1. Install dependency
pip install flask

# 2. Run the app
python app.py

# 3. Open browser
http://127.0.0.1:5000
```

## Login
- Username: `admin`
- Password: `admin123`

## Project Structure
```
student_management/
├── app.py               ← Flask backend + SQLite
├── requirements.txt
├── students.db          ← Auto-created on first run
├── static/
│   ├── css/style.css    ← All styling
│   └── js/main.js
└── templates/
    ├── base.html        ← Sidebar layout
    ├── login.html
    ├── dashboard.html
    ├── students.html
    ├── student_form.html
    ├── student_view.html
    ├── attendance.html
    └── marks.html
```

## Tech Stack
| Layer    | Technology          |
|----------|---------------------|
| Backend  | Python 3, Flask     |
| Database | SQLite (built-in)   |
| Frontend | HTML5, CSS3, Jinja2 |
| Icons    | Tabler Icons        |
| Font     | Outfit (Google)     |
