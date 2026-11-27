
from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
import os
import fitz
from docx import Document
from werkzeug.utils import secure_filename
from datetime import date
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
def extract_resume_text(file_path):

    text = ""

    if file_path.lower().endswith(".pdf"):
        pdf = fitz.open(file_path)

        for page in pdf:
            text += page.get_text()

        pdf.close()

    elif file_path.lower().endswith(".docx"):
        document = Document(file_path)

        for paragraph in document.paragraphs:
            text += paragraph.text + "\n"

    return text
def analyze_skills(resume_text):

    skill_keywords = {
        "Python": ["python"],
        "Java": ["java"],
        "HTML": ["html"],
        "CSS": ["css"],
        "JavaScript": ["javascript"],
        "SQL": ["sql", "mysql"],
        "Excel": ["excel", "ms excel"],
        "Communication": ["communication", "presentation"],
        "Leadership": ["leadership", "team leader"],
        "Problem Solving": ["problem solving", "analytical skills"],
        "Teamwork": ["teamwork", "team work"],
        "Data Analysis": ["data analysis", "power bi"]
    }

    text = resume_text.lower()
    detected_skills = []

    for skill, keywords in skill_keywords.items():

        if any(keyword in text for keyword in keywords):
            detected_skills.append(skill)

    return detected_skills
def extract_resume_profile(resume_text):

    text = resume_text.lower()

    profile = {
        "technical_skills": [],
        "soft_skills": [],
        "education": [],
        "projects": [],
        "certifications": [],
        "experience": [],
        "department": []
    }

    technical = [
        "python", "java", "javascript", "html", "css",
        "sql", "mysql", "excel", "power bi", "tableau",
        "machine learning", "artificial intelligence",
        "data analysis", "aws", "azure", "cloud computing",
        "cybersecurity", "react", "flask", "c++"
    ]

    soft = [
        "communication", "leadership", "teamwork",
        "problem solving", "critical thinking",
        "adaptability", "time management",
        "presentation", "creativity"
    ]

    education = [
        "b.com", "bba", "bca", "b.sc", "b.e",
        "b.tech", "m.com", "mba", "mca", "m.sc",
        "m.e", "m.tech", "phd", "diploma"
    ]

    for skill in technical:
        if skill in text:
            profile["technical_skills"].append(skill)

    for skill in soft:
        if skill in text:
            profile["soft_skills"].append(skill)

    for degree in education:
        if degree in text:
            profile["education"].append(degree.upper())

    if any(x in text for x in ["python", "java", "programming", "software"]):
        profile["department"].append("IT / Computer Science")

    if any(x in text for x in ["accounting", "gst", "tally", "finance"]):
        profile["department"].append("Commerce / Finance")

    if any(x in text for x in ["marketing", "human resources", "management"]):
        profile["department"].append("Management / Business")

    if any(x in text for x in ["mechanical", "civil engineering", "electrical"]):
        profile["department"].append("Engineering")

    if any(x in text for x in ["biology", "chemistry", "physics", "research"]):
        profile["department"].append("Science / Research")

    if "project" in text or "projects" in text:
        profile["projects"].append("Project section detected")

    if "certification" in text or "certifications" in text:
        profile["certifications"].append("Certification section detected")

    if any(x in text for x in ["experience", "internship", "worked"]):
        profile["experience"].append("Experience section detected")

    return profile
app = Flask(__name__)
UPLOAD_FOLDER = "uploads"

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.secret_key = "change-this-to-a-long-random-secret"

DATABASE = "skillpath.db"


def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn



def create_database():
    conn = get_db()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            dob TEXT NOT NULL
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS quiz_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            score INTEGER NOT NULL,
            total INTEGER NOT NULL,
            date TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    """)

    conn.commit()
    conn.close()



def calculate_age(dob):
    today = date.today()
    birthday = date.fromisoformat(dob)

    if birthday > today:
        return -1

    return today.year - birthday.year - (
        (today.month, today.day) <
        (birthday.month, birthday.day)
    )


def login_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return func(*args, **kwargs)
    return wrapper


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/signup", methods=["GET", "POST"])
def signup():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")
        dob = request.form.get("dob", "")

        if not all([name, email, password, confirm_password, dob]):
            flash("Please fill in all fields.")
            return redirect(url_for("signup"))

        try:
            age = calculate_age(dob)
        except ValueError:
            flash("Please enter a valid date of birth.")
            return redirect(url_for("signup"))

        if age < 0:
            flash("Date of birth cannot be in the future.")
            return redirect(url_for("signup"))

        if age < 13:
            flash("You must be at least 13 years old to register.")
            return redirect(url_for("signup"))

        if password != confirm_password:
            flash("Passwords do not match.")
            return redirect(url_for("signup"))

        if len(password) < 8:
            flash("Password must contain at least 8 characters.")
            return redirect(url_for("signup"))

        hashed_password = generate_password_hash(password)

        conn = get_db()

        try:
            cursor = conn.execute("""
                INSERT INTO users (name, email, password, dob)
                VALUES (?, ?, ?, ?)
            """, (name, email, hashed_password, dob))

            conn.commit()
            user_id = cursor.lastrowid

            session["user_id"] = user_id
            session["user_name"] = name

            return redirect(url_for("dashboard"))

        except sqlite3.IntegrityError:
            flash("This email is already registered.")
            return redirect(url_for("signup"))

        finally:
            conn.close()

    return render_template("signup.html")


@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        conn = get_db()
        user = conn.execute(
            "SELECT * FROM users WHERE email = ?",
            (email,)
        ).fetchone()
        conn.close()

        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            return redirect(url_for("dashboard"))

        flash("Invalid email or password.")

    return render_template("login.html")


@app.route("/dashboard")
@login_required
def dashboard():
    conn = get_db()

    results = conn.execute(
        """
        SELECT score, total, date
        FROM quiz_results
        WHERE user_id = ?
        ORDER BY id DESC
        """,
        (session["user_id"],)
    ).fetchall()

    conn.close()

    total_score = sum(row["score"] for row in results)
    total_questions = sum(row["total"] for row in results)

    if total_questions > 0:
        progress_percentage = round(
            (total_score / total_questions) * 100
        )
    else:
        progress_percentage = 0

    latest_score = results[0]["score"] if results else 0
    latest_total = results[0]["total"] if results else 0
    total_attempts = len(results)

    return render_template(
        "dashboard.html",
        name=session.get("user_name"),
        progress_percentage=progress_percentage,
        latest_score=latest_score,
        latest_total=latest_total,
        total_attempts=total_attempts
    )
    
@app.route("/save-quiz-score", methods=["POST"])
@login_required
def save_quiz_score():

    data = request.get_json()

    score = data.get("score")
    total = data.get("total")

    if not isinstance(score, int) or not isinstance(total, int):
        return {"message": "Invalid score"}, 400

    if total <= 0 or score < 0 or score > total:
        return {"message": "Invalid score"}, 400

    from datetime import datetime

    conn = get_db()
    conn.execute(
        """
        INSERT INTO quiz_results (user_id, score, total, date)
        VALUES (?, ?, ?, ?)
        """,
        (
            session["user_id"],
            score,
            total,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        )
    )
    conn.commit()
    conn.close()

    return {"message": "Quiz score saved successfully!"}

    
@app.route("/learning")
@login_required
def learning():
    return render_template("learning.html")

@app.route("/python-basics")
@login_required
def python_basics():
    return render_template("python_basics.html")

@app.route("/variables")
@login_required
def variables():
    return render_template("variables.html")

@app.route("/conditional")
@login_required
def conditional():
    return render_template("conditional.html")

@app.route("/loops")
@login_required
def loops():
    return render_template("loops.html")

@app.route("/functions")
@login_required
def functions():
    return render_template("functions.html")

@app.route("/oop")
@login_required
def oop():
    return render_template("oop.html")

@app.route("/python-quiz")
@login_required
def python_quiz():
    return render_template("python_quiz.html")







@app.route("/python")
@login_required
def python_learning():
    return render_template("python.html")



@app.route("/progress")
@login_required
def progress():
    conn = get_db()

    results = conn.execute(
        """
        SELECT score, total, date
        FROM quiz_results
        WHERE user_id = ?
        ORDER BY id DESC
        """,
        (session["user_id"],)
    ).fetchall()

    conn.close()

    total_score = sum(row["score"] for row in results)
    total_questions = sum(row["total"] for row in results)

    if total_questions > 0:
        progress_percentage = round(
            (total_score / total_questions) * 100
        )
    else:
        progress_percentage = 0

    return render_template(
        "progress.html",
        results=results,
        progress_percentage=progress_percentage
    )

@app.route("/skills")
@login_required
def skills():
    return render_template("skills.html")
@app.route("/chatbot")
@login_required
def chatbot():
    return render_template("chatbot.html")

@app.route("/chatbot-ask", methods=["POST"])
@login_required
def chatbot_ask():
    data = request.get_json()
    message = data.get("message", "").strip().lower()

    if not message:
        return {"reply": "Please enter a question."}

    if "loop" in message:
        reply = """A loop in Python is used to execute a block of code repeatedly.

There are two main types of loops:

1. For loop: Repeats code for each item in a sequence.
2. While loop: Repeats code as long as a condition is True.

Example:

for i in range(1, 6):
    print(i)

Output:
1
2
3
4
5"""

    elif "function" in message:
        reply = """A function in Python is a reusable block of code.

Example:

def greet():
    print("Hello!")

greet()

Output:
Hello!"""

    elif "list" in message:
        reply = """A list in Python stores multiple items in one variable.

Example:

fruits = ["Apple", "Mango", "Orange"]

print(fruits)

Lists are ordered and changeable."""

    elif "variable" in message:
        reply = """A variable is a name used to store a value.

Example:

name = "Anu"
age = 17

print(name)
print(age)"""

    elif "python" in message:
        reply = """Python is a beginner-friendly programming language used in AI, Data Science, Web Development and Automation."""

    elif "artificial intelligence" in message or "what is ai" in message:
        reply = """Artificial Intelligence (AI) enables computers to perform tasks that normally require human intelligence."""

    elif "machine learning" in message:
        reply = """Machine Learning is a branch of AI that helps computers learn patterns from data and make predictions."""

    elif "data science" in message:
        reply = """Data Science involves collecting, analyzing and interpreting data to discover useful information."""

    else:
        reply = """I'm your SkillPath AI learning assistant.

I can currently answer questions about:
- Python
- Loops
- Functions
- Lists
- Variables
- Artificial Intelligence
- Machine Learning
- Data Science

Please ask a question about one of these topics."""

    return {"reply": reply}

@app.route("/skill-assessment")
@login_required
def skill_assessment():
    return render_template("skill_assessment.html")

@app.route("/upload-resume", methods=["POST"])
@login_required
def upload_resume():

    if "resume" not in request.files:
        return "Please select a resume."

    file = request.files["resume"]

    if file.filename == "":
        return "No file selected."

    filename = secure_filename(file.filename)
    extension = filename.rsplit(".", 1)[-1].lower()

    if extension not in ["pdf", "docx"]:
        return "Only PDF and DOCX files are allowed."

    saved_name = str(session["user_id"]) + "_" + filename

    file_path = os.path.join(
        app.config["UPLOAD_FOLDER"], saved_name
    )

    file.save(file_path)

    resume_text = extract_resume_text(file_path)

    detected_skills = analyze_skills(resume_text)
    resume_profile = extract_resume_profile(resume_text)
    return render_template(
    "skill_assessment.html",
    detected_skills=detected_skills,
    resume_profile=resume_profile
)

   





@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))


if __name__ == "__main__":
    create_database()
    app.run(debug=True)
