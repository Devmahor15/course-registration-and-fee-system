from flask import Flask, render_template, request, redirect, session, flash, g
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
import os
import random
 
app = Flask(__name__)
app.secret_key = os.urandom(24)  # Secure random secret key
 
DATABASE = "database.db"
 
# ---------------- DATABASE HELPER ---------------- #
 
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row  # Access columns by name
    return g.db
 
@app.teardown_appcontext
def close_db(error):
    db = g.pop("db", None)
    if db is not None:
        db.close()
 
def init_db():
    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()
 
    c.execute("""CREATE TABLE IF NOT EXISTS students(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        phone TEXT,
        gender TEXT,
        dob TEXT,
        address TEXT,
        qualification TEXT,
        course TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""")
 
    c.execute("""CREATE TABLE IF NOT EXISTS skill_tests(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER,
        course TEXT,
        score INTEGER,
        recommendation TEXT,
        taken_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""")
 
    c.execute("""CREATE TABLE IF NOT EXISTS registrations(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER,
        course TEXT,
        branch TEXT,
        fee INTEGER,
        status TEXT DEFAULT 'Pending',
        registered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""")
 
    c.execute("""CREATE TABLE IF NOT EXISTS payments(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER,
        registration_id INTEGER,
        amount INTEGER,
        mode TEXT,
        status TEXT DEFAULT 'Paid',
        paid_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""")
 
    c.execute("""CREATE TABLE IF NOT EXISTS admin(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        password TEXT)""")
 
    # Admin with hashed password
    hashed_admin_pw = generate_password_hash("admin123")
    c.execute("INSERT OR IGNORE INTO admin(id,username,password) VALUES(1,'admin',?)", (hashed_admin_pw,))
 
    conn.commit()
    conn.close()
 
init_db()
 
# ---------------- DECORATORS ---------------- #
 
def login_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            flash("Please login first!", "warning")
            return redirect("/login")
        return f(*args, **kwargs)
    return decorated
 
def admin_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if "admin" not in session:
            return redirect("/admin")
        return f(*args, **kwargs)
    return decorated
 
# ---------------- QUESTIONS DATA ---------------- #
 
QUESTIONS = {
    "BTech": [
        {"question": "CPU stands for?", "options": ["Central Process Unit", "Central Processing Unit", "Computer Personal Unit", "Control Unit"], "answer": "Central Processing Unit"},
        {"question": "1 Byte = ? bits", "options": ["4", "8", "16", "32"], "answer": "8"},
        {"question": "HTML is used for?", "options": ["Styling", "Programming", "Web Structure", "Database"], "answer": "Web Structure"},
        {"question": "CSS is used for?", "options": ["Design", "Storage", "Logic", "Security"], "answer": "Design"},
        {"question": "Python is?", "options": ["Language", "Hardware", "OS", "Browser"], "answer": "Language"},
        {"question": "Binary of 2?", "options": ["10", "11", "01", "100"], "answer": "10"},
        {"question": "RAM is?", "options": ["Permanent", "Temporary", "CPU", "Software"], "answer": "Temporary"},
        {"question": "AI stands for?", "options": ["Artificial Intelligence", "Auto Info", "Advanced Internet", "None"], "answer": "Artificial Intelligence"},
        {"question": "OOP stands for?", "options": ["Object Oriented Programming", "Only One Program", "Over Output Process", "None"], "answer": "Object Oriented Programming"},
        {"question": "Database example?", "options": ["MySQL", "Chrome", "Windows", "Excel"], "answer": "MySQL"},
    ],
    "MBA": [
        {"question": "ROI stands for?", "options": ["Return on Investment", "Rate of Income", "Return on Income", "None"], "answer": "Return on Investment"},
        {"question": "GDP means?", "options": ["Gross Domestic Product", "General Demand Price", "Gross Demand Profit", "None"], "answer": "Gross Domestic Product"},
        {"question": "SWOT means?", "options": ["Strength Weakness Opportunity Threat", "Sales Work Output Test", "None", "System Work Output"], "answer": "Strength Weakness Opportunity Threat"},
        {"question": "Inflation means?", "options": ["Price Rise", "Price Fall", "Profit", "Loss"], "answer": "Price Rise"},
        {"question": "HR stands for?", "options": ["Human Resource", "High Return", "Home Rule", "None"], "answer": "Human Resource"},
        {"question": "Marketing is?", "options": ["Selling", "Promotion", "Selling & Promotion", "None"], "answer": "Selling & Promotion"},
        {"question": "Balance sheet shows?", "options": ["Assets & Liabilities", "Profit only", "Loss only", "None"], "answer": "Assets & Liabilities"},
        {"question": "Demand means?", "options": ["Desire + Ability to pay", "Desire only", "Supply", "None"], "answer": "Desire + Ability to pay"},
        {"question": "Accounting is?", "options": ["Financial Recording", "Gaming", "Driving", "None"], "answer": "Financial Recording"},
        {"question": "Leadership means?", "options": ["Guiding Team", "Sleeping", "Working Alone", "None"], "answer": "Guiding Team"},
    ],
    "MTech": [
        {"question": "Machine Learning is part of?", "options": ["AI", "MBA", "Civil", "None"], "answer": "AI"},
        {"question": "Algorithm is?", "options": ["Step by Step Process", "Game", "OS", "None"], "answer": "Step by Step Process"},
        {"question": "Cloud computing provides?", "options": ["Storage", "Car", "Food", "None"], "answer": "Storage"},
        {"question": "IoT stands for?", "options": ["Internet of Things", "Internal Org Tech", "None", "Input Output Tech"], "answer": "Internet of Things"},
        {"question": "Blockchain is?", "options": ["Distributed Ledger", "Game", "Browser", "None"], "answer": "Distributed Ledger"},
        {"question": "Big Data means?", "options": ["Large Data", "Small Data", "None", "Office File"], "answer": "Large Data"},
        {"question": "Neural Network inspired from?", "options": ["Human Brain", "Computer", "Phone", "None"], "answer": "Human Brain"},
        {"question": "Cybersecurity protects?", "options": ["Data", "Food", "Water", "None"], "answer": "Data"},
        {"question": "Data Mining is?", "options": ["Pattern Extraction", "Cooking", "Mining Coal", "None"], "answer": "Pattern Extraction"},
        {"question": "AI used for?", "options": ["Automation", "Driving Only", "None", "Music Only"], "answer": "Automation"},
    ],
}
 
FEE_STRUCTURE = {"BTech": 100000, "MBA": 80000, "MTech": 90000}
 
# ---------------- STUDENT ROUTES ---------------- #
 
@app.route("/")
def home():
    return render_template("index.html")
 
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name          = request.form.get("name", "").strip()
        email         = request.form.get("email", "").strip()
        password      = request.form.get("password", "")
        confirm       = request.form.get("confirm_password", "")
        phone         = request.form.get("phone", "").strip()
        gender        = request.form.get("gender", "")
        dob           = request.form.get("dob", "")
        address       = request.form.get("address", "").strip()
        qualification = request.form.get("qualification", "")
 
        # Validation
        if not name or not email or not password:
            flash("Name, Email aur Password zaroori hain!", "danger")
            return render_template("register.html")
 
        if password != confirm:
            flash("Passwords match nahi kar rahe!", "danger")
            return render_template("register.html")
 
        if len(password) < 6:
            flash("Password kam se kam 6 characters ka hona chahiye!", "danger")
            return render_template("register.html")
 
        if phone and (not phone.isdigit() or len(phone) != 10):
            flash("Mobile number 10 digits ka hona chahiye!", "danger")
            return render_template("register.html")
 
        db = get_db()
        existing = db.execute("SELECT id FROM students WHERE email=?", (email,)).fetchone()
        if existing:
            flash("Yeh email pehle se registered hai! Please login karein.", "warning")
            return redirect("/login")
 
        hashed_pw = generate_password_hash(password)
        db.execute("""INSERT INTO students(name,email,password,phone,gender,dob,address,qualification)
                      VALUES(?,?,?,?,?,?,?,?)""",
                   (name, email, hashed_pw, phone, gender, dob, address, qualification))
        db.commit()
 
        flash("🎉 Registration Successful! Please login karein.", "success")
        return redirect("/login")
 
    return render_template("register.html")
 
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
 
        if not email or not password:
            flash("Please fill all fields!", "danger")
            return render_template("login.html")
 
        db = get_db()
        user = db.execute("SELECT * FROM students WHERE email=?", (email,)).fetchone()
 
        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            flash(f"Welcome back, {user['name']}! 👋", "success")
            return redirect("/dashboard")
        else:
            flash("Invalid email or password!", "danger")
 
    return render_template("login.html")
 
@app.route("/dashboard")
@login_required
def dashboard():
    db = get_db()
    user = db.execute("SELECT * FROM students WHERE id=?", (session["user_id"],)).fetchone()
    reg = db.execute("SELECT * FROM registrations WHERE student_id=?", (session["user_id"],)).fetchone()
    skill = db.execute("SELECT * FROM skill_tests WHERE student_id=? ORDER BY id DESC LIMIT 1", (session["user_id"],)).fetchone()
    return render_template("dashboard.html", user=user, registration=reg, skill=skill)
 
# ---------------- PROFILE ---------------- #
 
@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    db = get_db()
    if request.method == "POST":
        phone = request.form.get("phone", "").strip()
        gender = request.form.get("gender", "")
        dob = request.form.get("dob", "")
        address = request.form.get("address", "").strip()
        qualification = request.form.get("qualification", "").strip()
 
        db.execute("""UPDATE students SET phone=?,gender=?,dob=?,address=?,qualification=?
                      WHERE id=?""",
                   (phone, gender, dob, address, qualification, session["user_id"]))
        db.commit()
        flash("✅ Profile updated successfully!", "success")
        return redirect("/profile")
 
    user = db.execute("SELECT * FROM students WHERE id=?", (session["user_id"],)).fetchone()
    return render_template("profile.html", user=user)
 
# ---------------- SKILL TEST ---------------- #
 
@app.route("/skill_test_select", methods=["GET", "POST"])
@login_required
def skill_test_select():
    if request.method == "POST":
        session["selected_course"] = request.form["course"]
        return redirect("/skill_test")
    return render_template("skill_select.html")
 
@app.route("/skill_test", methods=["GET", "POST"])
@login_required
def skill_test():
    if "selected_course" not in session:
        return redirect("/skill_test_select")
 
    course = session["selected_course"]
 
    if request.method == "POST":
        # Session se shuffled questions lo scoring ke liye
        selected_questions = session.get("shuffled_questions", QUESTIONS.get(course, []))
        score = sum(
            10 for i, q in enumerate(selected_questions)
            if request.form.get(f"q{i}") == q["answer"]
        )
 
        db = get_db()
        if score >= 80:
            suggestion = "Advanced Level Course Recommended 🏆"
        elif score >= 50:
            suggestion = "Intermediate Level Course Recommended 📘"
        else:
            suggestion = "Basic Level Course Recommended 📗"
 
        db.execute("INSERT INTO skill_tests(student_id,course,score,recommendation) VALUES(?,?,?,?)",
                   (session["user_id"], course, score, suggestion))
        db.commit()
 
        rank = db.execute("SELECT COUNT(*) FROM skill_tests WHERE score > ?", (score,)).fetchone()[0] + 1
        total = db.execute("SELECT COUNT(*) FROM skill_tests").fetchone()[0]
        remaining = 100 - score
 
        # Session se shuffled questions clear karo
        session.pop("shuffled_questions", None)
 
        return render_template("skill_result.html",
                               score=score, remaining=remaining,
                               rank=rank, total=total,
                               suggestion=suggestion, course=course)
 
    # GET request — questions aur options dono shuffle karo
    original = QUESTIONS.get(course, [])
    shuffled = []
    for q in original:
        shuffled_opts = q["options"][:]   # copy
        random.shuffle(shuffled_opts)
        shuffled.append({
            "question": q["question"],
            "options": shuffled_opts,
            "answer": q["answer"]         # answer same rehta hai
        })
    random.shuffle(shuffled)              # questions ka order bhi shuffle
 
    # Session mein save karo taaki POST mein sahi scoring ho
    session["shuffled_questions"] = shuffled
 
    return render_template("skill_test.html", questions=shuffled, course=course)
 
# ---------------- COURSE REGISTRATION ---------------- #
 
@app.route("/course_registration", methods=["GET", "POST"])
@login_required
def course_registration():
    db = get_db()
 
    # Check if already registered
    existing = db.execute("SELECT id FROM registrations WHERE student_id=?", (session["user_id"],)).fetchone()
    if existing:
        flash("⚠ You are already registered for a course!", "warning")
        return redirect("/my_courses")
 
    if request.method == "POST":
        course = request.form.get("course")
        branch = request.form.get("branch")
 
        if not course or not branch:
            flash("Please select course and branch!", "danger")
            return render_template("course_registration.html")
 
        fee = FEE_STRUCTURE.get(course, 0)
        db.execute("INSERT INTO registrations(student_id,course,branch,fee,status) VALUES(?,?,?,?,?)",
                   (session["user_id"], course, branch, fee, "Pending"))
        db.commit()
 
        flash("🎓 Course Registration Successful!", "success")
        return redirect("/registration_success")
 
    return render_template("course_registration.html")
 
@app.route("/registration_success")
@login_required
def registration_success():
    return render_template("registration_success.html")
 
@app.route("/my_courses")
@login_required
def my_courses():
    db = get_db()
    courses = db.execute("SELECT course,branch,fee,status,registered_at FROM registrations WHERE student_id=?",
                         (session["user_id"],)).fetchall()
    return render_template("my_courses.html", courses=courses)
 
# ---------------- PAYMENT ---------------- #
 
@app.route("/payment", methods=["GET", "POST"])
@login_required
def payment():
    db = get_db()
    registration = db.execute("SELECT * FROM registrations WHERE student_id=?",
                               (session["user_id"],)).fetchone()
 
    if not registration:
        flash("⚠ Please register for a course first!", "danger")
        return redirect("/course_registration")
 
    if registration["status"] == "Paid":
        flash("✅ Fee already paid!", "success")
        return redirect("/fee_receipt")
 
    if request.method == "POST":
        mode = request.form.get("mode")
        if not mode:
            flash("Please select payment mode!", "danger")
            return render_template("payment.html", registration=registration)
 
        db.execute("INSERT INTO payments(student_id,registration_id,amount,mode,status) VALUES(?,?,?,?,?)",
                   (session["user_id"], registration["id"], registration["fee"], mode, "Paid"))
        db.execute("UPDATE registrations SET status='Paid' WHERE id=?", (registration["id"],))
        db.commit()
 
        flash("💳 Payment Successful!", "success")
        return redirect("/fee_receipt")
 
    return render_template("payment.html", registration=registration)
 
# ---------------- FEE RECEIPT (NEW FEATURE) ---------------- #
 
@app.route("/fee_receipt")
@login_required
def fee_receipt():
    db = get_db()
    student = db.execute("SELECT * FROM students WHERE id=?", (session["user_id"],)).fetchone()
    payment = db.execute("""SELECT p.*, r.course, r.branch FROM payments p
                            JOIN registrations r ON p.registration_id = r.id
                            WHERE p.student_id=? ORDER BY p.id DESC LIMIT 1""",
                         (session["user_id"],)).fetchone()
    if not payment:
        flash("No payment found!", "warning")
        return redirect("/dashboard")
    return render_template("fee_receipt.html", student=student, payment=payment)
 
# ---------------- ADMIN ROUTES ---------------- #
 
@app.route("/admin", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
 
        db = get_db()
        admin = db.execute("SELECT * FROM admin WHERE username=?", (username,)).fetchone()
 
        if admin:
            stored_pw = admin["password"]
            # Hashed password check karo
            try:
                pw_ok = check_password_hash(stored_pw, password)
            except Exception:
                pw_ok = False
 
            # Agar hash check fail hua toh plain text bhi try karo (purani DB ke liye)
            if not pw_ok:
                pw_ok = (stored_pw == password)
 
            if pw_ok:
                session["admin"] = True
                return redirect("/admin_dashboard")
 
        flash("❌ Invalid username ya password!", "danger")
 
    return render_template("admin_login.html")
 
@app.route("/admin_dashboard")
@admin_required
def admin_dashboard():
    db = get_db()
    stats = {
        "students": db.execute("SELECT COUNT(*) FROM students").fetchone()[0],
        "registrations": db.execute("SELECT COUNT(*) FROM registrations").fetchone()[0],
        "payments": db.execute("SELECT COUNT(*) FROM payments").fetchone()[0],
        "total_revenue": db.execute("SELECT SUM(amount) FROM payments WHERE status='Paid'").fetchone()[0] or 0,
    }
    recent_students = db.execute("SELECT name,email,created_at FROM students ORDER BY id DESC LIMIT 5").fetchall()
    recent_payments = db.execute("""SELECT s.name, p.amount, p.mode, p.paid_at
                                    FROM payments p JOIN students s ON p.student_id=s.id
                                    ORDER BY p.id DESC LIMIT 5""").fetchall()
    return render_template("admin_dashboard.html", stats=stats,
                           recent_students=recent_students,
                           recent_payments=recent_payments)
 
@app.route("/admin_students")
@admin_required
def admin_students():
    db = get_db()
    students = db.execute("""SELECT s.id, s.name, s.email, s.phone, r.course, r.branch, r.status
                              FROM students s
                              LEFT JOIN registrations r ON s.id = r.student_id
                              ORDER BY s.id DESC""").fetchall()
    return render_template("admin_students.html", students=students)
 
@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out successfully!", "info")
    return redirect("/")
 
if __name__ == "__main__":
    app.run(debug=True)
 