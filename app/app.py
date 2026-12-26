import os
import time
import pymysql
from flask import Flask, render_template, request, redirect, url_for, flash, abort

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret")

DB_CONFIG = dict(
    host=os.environ.get("DB_HOST", "db"),
    user=os.environ.get("DB_USER", "appuser"),
    password=os.environ.get("DB_PASSWORD", "apppass"),
    database=os.environ.get("DB_NAME", "studentdb"),
    cursorclass=pymysql.cursors.DictCursor,
    autocommit=True,
)



def read_delay():
    """Seconds the home page waits before responding (from the RESPONSE_DELAY file)."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "RESPONSE_DELAY")
    try:
        with open(path) as f:
            return max(0.0, float(f.read().strip()))
    except (OSError, ValueError):
        return 0.0


RESPONSE_DELAY = read_delay()

DEPARTMENTS = ["Computer Science", "Data Science", "Software Engineering", "Electrical Engineering"]


def query(sql, params=(), fetch=False):
    conn = pymysql.connect(**DB_CONFIG)
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            return cur.fetchall() if fetch else None
    finally:
        conn.close()


def init_db():
    for _ in range(30):
        try:
            query("""CREATE TABLE IF NOT EXISTS students (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(100) NOT NULL,
                email VARCHAR(100) NOT NULL UNIQUE,
                department VARCHAR(50) NOT NULL)""")
            return
        except pymysql.MySQLError:
            print("Waiting for database...", flush=True)
            time.sleep(2)
    raise RuntimeError("Database not reachable")


def validate(form):
    student = {
        "name": form.get("name", "").strip(),
        "email": form.get("email", "").strip(),
        "department": form.get("department", "").strip(),
    }
    if not student["name"] or not student["email"] or not student["department"]:
        return student, "All fields are required."
    email = student["email"]
    if "@" not in email or "." not in email.split("@")[-1]:
        return student, "Please enter a valid email address."
    if student["department"] not in DEPARTMENTS:
        return student, "Please select a valid department."
    return student, None


@app.route("/")
def index():
    time.sleep(RESPONSE_DELAY)
    q = request.args.get("q", "").strip()
    if q:
        like = f"%{q}%"
        students = query("SELECT * FROM students WHERE name LIKE %s OR department LIKE %s ORDER BY id",
                         (like, like), fetch=True)
    else:
        students = query("SELECT * FROM students ORDER BY id", fetch=True)
    return render_template("index.html", students=students, q=q)


@app.route("/add", methods=["GET", "POST"])
def add_student():
    student = {"name": "", "email": "", "department": ""}
    error = None
    if request.method == "POST":
        student, error = validate(request.form)
        if not error:
            try:
                query("INSERT INTO students (name, email, department) VALUES (%s, %s, %s)",
                      (student["name"], student["email"], student["department"]))
                flash(f"Student {student['name']} added successfully.")
                return redirect(url_for("index"))
            except pymysql.err.IntegrityError:
                error = "A student with this email already exists."
    return render_template("form.html", heading="Add Student", student=student,
                           error=error, departments=DEPARTMENTS)


@app.route("/edit/<int:sid>", methods=["GET", "POST"])
def edit_student(sid):
    rows = query("SELECT * FROM students WHERE id = %s", (sid,), fetch=True)
    if not rows:
        abort(404)
    student, error = rows[0], None
    if request.method == "POST":
        student, error = validate(request.form)
        if not error:
            try:
                query("UPDATE students SET name = %s, email = %s, department = %s WHERE id = %s",
                      (student["name"], student["email"], student["department"], sid))
                flash("Student updated successfully.")
                return redirect(url_for("index"))
            except pymysql.err.IntegrityError:
                error = "A student with this email already exists."
    return render_template("form.html", heading="Edit Student", student=student,
                           error=error, departments=DEPARTMENTS)


@app.route("/delete/<int:sid>", methods=["POST"])
def delete_student(sid):
    query("DELETE FROM students WHERE id = %s", (sid,))
    flash("Student deleted successfully.")
    return redirect(url_for("index"))


@app.route("/about")
def about():
    return render_template("about.html")


@app.route("/health")
def health():
    query("SELECT 1")
    return "OK"


@app.errorhandler(404)
def not_found(e):
    return render_template("404.html"), 404


init_db()
