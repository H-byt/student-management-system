from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
import sqlite3
import hashlib
import os
from datetime import date

app = Flask(__name__)
app.secret_key = "sms_secret_key_2024"

DB = "students.db"

def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        role TEXT DEFAULT 'admin'
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS students (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        roll_no TEXT UNIQUE NOT NULL,
        name TEXT NOT NULL,
        email TEXT,
        phone TEXT,
        department TEXT,
        year INTEGER,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS attendance (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER,
        date TEXT,
        status TEXT,
        subject TEXT,
        FOREIGN KEY(student_id) REFERENCES students(id)
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS marks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER,
        subject TEXT,
        exam_type TEXT,
        marks INTEGER,
        max_marks INTEGER,
        FOREIGN KEY(student_id) REFERENCES students(id)
    )""")
    # Default admin
    pw = hashlib.sha256("admin123".encode()).hexdigest()
    c.execute("INSERT OR IGNORE INTO users (username, password, role) VALUES (?, ?, ?)", ("admin", pw, "admin"))
    conn.commit()
    conn.close()

def login_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user" not in session:
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated

# ── AUTH ──────────────────────────────────────────────
@app.route("/", methods=["GET", "POST"])
def login():
    if "user" in session:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        u = request.form["username"]
        p = hashlib.sha256(request.form["password"].encode()).hexdigest()
        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE username=? AND password=?", (u, p)).fetchone()
        conn.close()
        if user:
            session["user"] = u
            return redirect(url_for("dashboard"))
        flash("Invalid credentials", "error")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

# ── DASHBOARD ─────────────────────────────────────────
@app.route("/dashboard")
@login_required
def dashboard():
    conn = get_db()
    total = conn.execute("SELECT COUNT(*) FROM students").fetchone()[0]
    dept_data = conn.execute("SELECT department, COUNT(*) as cnt FROM students GROUP BY department").fetchall()
    today = date.today().isoformat()
    present = conn.execute("SELECT COUNT(*) FROM attendance WHERE date=? AND status='Present'", (today,)).fetchone()[0]
    absent  = conn.execute("SELECT COUNT(*) FROM attendance WHERE date=? AND status='Absent'",  (today,)).fetchone()[0]
    recent  = conn.execute("SELECT * FROM students ORDER BY id DESC LIMIT 5").fetchall()
    conn.close()
    return render_template("dashboard.html", total=total, dept_data=dept_data,
                           present=present, absent=absent, recent=recent, today=today)

# ── STUDENTS ──────────────────────────────────────────
@app.route("/students")
@login_required
def students():
    q = request.args.get("q", "")
    conn = get_db()
    if q:
        rows = conn.execute("SELECT * FROM students WHERE name LIKE ? OR roll_no LIKE ? OR department LIKE ?",
                            (f"%{q}%", f"%{q}%", f"%{q}%")).fetchall()
    else:
        rows = conn.execute("SELECT * FROM students ORDER BY id DESC").fetchall()
    conn.close()
    return render_template("students.html", students=rows, q=q)

@app.route("/students/add", methods=["GET", "POST"])
@login_required
def add_student():
    if request.method == "POST":
        data = (request.form["roll_no"], request.form["name"], request.form["email"],
                request.form["phone"], request.form["department"], request.form["year"])
        conn = get_db()
        try:
            conn.execute("INSERT INTO students (roll_no,name,email,phone,department,year) VALUES (?,?,?,?,?,?)", data)
            conn.commit()
            flash("Student added successfully!", "success")
            return redirect(url_for("students"))
        except sqlite3.IntegrityError:
            flash("Roll number already exists!", "error")
        finally:
            conn.close()
    return render_template("student_form.html", student=None, action="Add")

@app.route("/students/edit/<int:sid>", methods=["GET", "POST"])
@login_required
def edit_student(sid):
    conn = get_db()
    student = conn.execute("SELECT * FROM students WHERE id=?", (sid,)).fetchone()
    if request.method == "POST":
        data = (request.form["roll_no"], request.form["name"], request.form["email"],
                request.form["phone"], request.form["department"], request.form["year"], sid)
        conn.execute("UPDATE students SET roll_no=?,name=?,email=?,phone=?,department=?,year=? WHERE id=?", data)
        conn.commit()
        flash("Student updated!", "success")
        conn.close()
        return redirect(url_for("students"))
    conn.close()
    return render_template("student_form.html", student=student, action="Edit")

@app.route("/students/delete/<int:sid>")
@login_required
def delete_student(sid):
    conn = get_db()
    conn.execute("DELETE FROM students WHERE id=?", (sid,))
    conn.execute("DELETE FROM attendance WHERE student_id=?", (sid,))
    conn.execute("DELETE FROM marks WHERE student_id=?", (sid,))
    conn.commit()
    conn.close()
    flash("Student deleted.", "success")
    return redirect(url_for("students"))

@app.route("/students/view/<int:sid>")
@login_required
def view_student(sid):
    conn = get_db()
    student = conn.execute("SELECT * FROM students WHERE id=?", (sid,)).fetchone()
    att = conn.execute("SELECT * FROM attendance WHERE student_id=? ORDER BY date DESC", (sid,)).fetchall()
    marks = conn.execute("SELECT * FROM marks WHERE student_id=? ORDER BY subject", (sid,)).fetchall()
    total_att = len(att)
    present_att = sum(1 for a in att if a["status"] == "Present")
    pct = round((present_att / total_att * 100), 1) if total_att else 0
    conn.close()
    return render_template("student_view.html", student=student, attendance=att,
                           marks=marks, pct=pct, present_att=present_att, total_att=total_att)

# ── ATTENDANCE ────────────────────────────────────────
@app.route("/attendance", methods=["GET", "POST"])
@login_required
def attendance():
    conn = get_db()
    students = conn.execute("SELECT * FROM students ORDER BY name").fetchall()
    sel_date = request.args.get("date", date.today().isoformat())
    subject  = request.args.get("subject", "")
    existing = {}
    if subject:
        rows = conn.execute("SELECT student_id, status FROM attendance WHERE date=? AND subject=?", (sel_date, subject)).fetchall()
        existing = {r["student_id"]: r["status"] for r in rows}
    if request.method == "POST":
        sel_date = request.form["date"]
        subject  = request.form["subject"]
        conn.execute("DELETE FROM attendance WHERE date=? AND subject=?", (sel_date, subject))
        for s in students:
            status = request.form.get(f"att_{s['id']}", "Absent")
            conn.execute("INSERT INTO attendance (student_id,date,status,subject) VALUES (?,?,?,?)",
                         (s["id"], sel_date, status, subject))
        conn.commit()
        flash("Attendance saved!", "success")
        conn.close()
        return redirect(url_for("attendance", date=sel_date, subject=subject))
    conn.close()
    return render_template("attendance.html", students=students, sel_date=sel_date,
                           subject=subject, existing=existing)

# ── MARKS ─────────────────────────────────────────────
@app.route("/marks", methods=["GET", "POST"])
@login_required
def marks():
    conn = get_db()
    students = conn.execute("SELECT * FROM students ORDER BY name").fetchall()
    if request.method == "POST":
        sid     = request.form["student_id"]
        subject = request.form["subject"]
        etype   = request.form["exam_type"]
        m       = request.form["marks"]
        mx      = request.form["max_marks"]
        conn.execute("INSERT INTO marks (student_id,subject,exam_type,marks,max_marks) VALUES (?,?,?,?,?)",
                     (sid, subject, etype, m, mx))
        conn.commit()
        flash("Marks added!", "success")
    all_marks = conn.execute("""
        SELECT m.*, s.name, s.roll_no FROM marks m
        JOIN students s ON m.student_id = s.id
        ORDER BY m.id DESC LIMIT 50
    """).fetchall()
    conn.close()
    return render_template("marks.html", students=students, all_marks=all_marks)

@app.route("/marks/delete/<int:mid>")
@login_required
def delete_mark(mid):
    conn = get_db()
    conn.execute("DELETE FROM marks WHERE id=?", (mid,))
    conn.commit()
    conn.close()
    flash("Mark record deleted.", "success")
    return redirect(url_for("marks"))

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
