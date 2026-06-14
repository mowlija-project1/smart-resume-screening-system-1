from flask import Flask, render_template, request
import os
import sqlite3
from PyPDF2 import PdfReader

app = Flask(__name__)

UPLOAD_FOLDER = "uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)


# ---------------- DATABASE ----------------

def init_db():
    conn = sqlite3.connect("resume.db")
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS candidates (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        email TEXT,
        phone TEXT,
        resume_name TEXT,
        skills TEXT,
        score INTEGER
    )
    """)

    conn.commit()
    conn.close()


init_db()


# ---------------- HOME ----------------

@app.route("/")
def home():
    return render_template("index.html")


# ---------------- UPLOAD ----------------

@app.route("/upload", methods=["POST"])
def upload():

    file = request.files["resume"]
    job_description = request.form["job_description"]

    if file.filename == "":
        return "No File Selected"

    if not file.filename.lower().endswith(".pdf"):
        return """
        <h1>Error</h1>
        <p>Please upload PDF only</p>
        <a href="/">Go Back</a>
        """

    filepath = os.path.join(
        app.config["UPLOAD_FOLDER"],
        file.filename
    )

    file.save(filepath)

    # Read PDF
    reader = PdfReader(filepath)

    resume_text = ""

    for page in reader.pages:
        text = page.extract_text()
        if text:
            resume_text += text

    resume_lower = resume_text.lower()
    jd_lower = job_description.lower()

    # Extract basic details
    lines = resume_text.split("\n")

    name = "Not Found"
    email = "Not Found"
    phone = "Not Found"

    if len(lines) > 0:
        name = lines[0]

    for line in lines:

        if "@" in line and email == "Not Found":
            email = line.strip()

        digits = "".join(filter(str.isdigit, line))

        if len(digits) >= 10 and phone == "Not Found":
            phone = digits[:10]

    # Skills
    skill_list = [
        "python",
        "java",
        "c",
        "sql",
        "html",
        "css",
        "javascript",
        "machine learning",
        "artificial intelligence",
        "cloud computing",
        "ui/ux"
    ]

    found_skills = []

    for skill in skill_list:
        if skill in resume_lower:
            found_skills.append(skill.title())

    matched_skills = []

    for skill in found_skills:
        if skill.lower() in jd_lower:
            matched_skills.append(skill)

    if len(found_skills) > 0:
        score = int(
            (len(matched_skills) / len(found_skills)) * 100
        )
    else:
        score = 0

    # Save to database
    conn = sqlite3.connect("resume.db")
    cursor = conn.cursor()

    cursor.execute("""
    INSERT INTO candidates
    (name,email,phone,resume_name,skills,score)
    VALUES (?,?,?,?,?,?)
    """, (
        name,
        email,
        phone,
        file.filename,
        ", ".join(found_skills),
        score
    ))

    conn.commit()
    conn.close()

    return f"""
    <html>
    <head>
        <title>Resume Analysis</title>
        <link rel="stylesheet"
        href="/static/style.css">
    </head>

    <body>
    <div class="container">

    <div class="card">

    <h1>Resume Analysis Result</h1>

    <h2>Name</h2>
    <p>{name}</p>

    <h2>Email</h2>
    <p>{email}</p>

    <h2>Phone</h2>
    <p>{phone}</p>

    <h2>Skills Found</h2>
    <ul>
    {''.join(f'<li>{s}</li>' for s in found_skills)}
    </ul>

    <h2>Matched Skills</h2>
    <ul>
    {''.join(f'<li>{s}</li>' for s in matched_skills)}
    </ul>

    <h2 style="color:green;">
    Match Score: {score}%
    </h2>

    <br>

    <a href="/">Go Back</a>
    <br><br>
    <a href="/candidates">View Rankings</a>

    </div>
    </div>
    </body>
    </html>
    """


# ---------------- RANKINGS ----------------

@app.route("/candidates")
def candidates():

    conn = sqlite3.connect("resume.db")
    cursor = conn.cursor()

    cursor.execute("""
    SELECT *
    FROM candidates
    ORDER BY score DESC
    """)

    rows = cursor.fetchall()

    conn.close()

    html = """
    <html>
    <head>
    <title>Candidate Rankings</title>
    <link rel="stylesheet" href="/static/style.css">
    </head>
    <body>

    <div class="container">
    <div class="card">

    <h1>Candidate Rankings</h1>

    <table border="1" cellpadding="10">

    <tr>
    <th>ID</th>
    <th>Name</th>
    <th>Email</th>
    <th>Phone</th>
    <th>Resume</th>
    <th>Skills</th>
    <th>Score</th>
    </tr>
    """

    for row in rows:
        html += f"""
        <tr>
        <td>{row[0]}</td>
        <td>{row[1]}</td>
        <td>{row[2]}</td>
        <td>{row[3]}</td>
        <td>{row[4]}</td>
        <td>{row[5]}</td>
        <td>{row[6]}%</td>
        </tr>
        """

    html += """
    </table>

    <br><br>

    <a href="/">Go Back</a>

    </div>
    </div>

    </body>
    </html>
    """

    return html

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)