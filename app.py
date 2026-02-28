from flask import Flask, request, redirect, session
import sqlite3
import os
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
import smtplib
from email.mime.text import MIMEText

app = Flask(__name__)
app.secret_key = "supersecurekey123"
app.config['UPLOAD_FOLDER'] = 'uploads'

if not os.path.exists('uploads'):
    os.makedirs('uploads')

# ---------------- EMAIL FUNCTION ----------------
def send_selection_mail(student_email, student_name, company_name):

    sender_email = "yourgmail@gmail.com"
    sender_password = "your_app_password"

    subject = f"Selected by {company_name}"
    body = f"""
    Dear {student_name},

    Congratulations!

    You have been selected by {company_name}
    based on your skill match.

    HR will contact you soon.

    Regards,
    {company_name}
    """

    msg = MIMEText(body)
    msg['Subject'] = subject
    msg['From'] = sender_email
    msg['To'] = student_email

    server = smtplib.SMTP("smtp.gmail.com", 587)
    server.starttls()
    server.login(sender_email, sender_password)
    server.send_message(msg)
    server.quit()

# ---------------- DATABASE INIT ----------------
def init_db():
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    # Students Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS students(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        email TEXT,
        skills TEXT,
        resume TEXT
    )
    """)

    # Companies Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS companies(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        company_name TEXT,
        email TEXT UNIQUE,
        password TEXT,
        role TEXT,
        required_skills TEXT
    )
    """)

    # Insert default companies if empty
    cursor.execute("SELECT COUNT(*) FROM companies")
    count = cursor.fetchone()[0]

    if count == 0:
        companies_data = [
            ("Google","google@gmail.com","google123","ML Intern","python,machine learning,communication"),
            ("Amazon","amazon@gmail.com","amazon123","Data Analyst Intern","python,data analysis,sql"),
            ("Infosys","infosys@gmail.com","infosys123","Software Intern","python,communication,problem solving"),
            ("Microsoft","microsoft@gmail.com","microsoft123","AI Intern","python,deep learning,communication"),
            ("TCS","tcs@gmail.com","tcs123","Developer Intern","java,problem solving,communication"),
            ("Wipro","wipro@gmail.com","wipro123","Cloud Intern","aws,python,communication"),
            ("IBM","ibm@gmail.com","ibm123","Data Science Intern","python,data science,ml")
        ]

        for c in companies_data:
            cursor.execute("""
            INSERT INTO companies (company_name,email,password,role,required_skills)
            VALUES (?,?,?,?,?)
            """, (
                c[0],
                c[1],
                generate_password_hash(c[2]),
                c[3],
                c[4]
            ))

    conn.commit()
    conn.close()

init_db()

# ---------------- STYLE ----------------
STYLE = """
<style>
body { margin:0; font-family:'Segoe UI';
background: linear-gradient(135deg,#0f2027,#203a43,#2c5364); color:white;
background: url('/static/bg.png') no-repeat center center fixed; 

}

.glass { width:520px; margin:100px auto; padding:50px;
background:rgba(255,255,255,0.1);
backdrop-filter:blur(25px);
border-radius:25px;
border:2px solid #00c6ff;
box-shadow:0 0 20px #00c6ff;
text-align:center; }

.company-card {
width:350px; margin:20px; padding:30px;
background:rgba(255,255,255,0.1);
border-radius:20px; border:2px solid #00c6ff;
text-align:center; }

.card {
background:rgba(255,255,255,0.08);
padding:25px; margin:20px auto;
border-radius:15px; width:500px;
border:2px solid #00c6ff; }

input { width:100%; padding:10px; margin:10px 0;
border-radius:8px; border:none; }

button { padding:10px 20px;
background:#00c6ff; border:none;
border-radius:8px; cursor:pointer; }

.matched{color:#22c55e;font-weight:bold;}
.not-matched{color:#ef4444;font-weight:bold;}
.flex{display:flex;flex-wrap:wrap;justify-content:center;}
.center{text-align:center;}
a{text-decoration:none;color:white;}
</style>
"""

# ---------------- HOME ----------------
@app.route('/')
def home():
    return f"""
    {STYLE}
    <div class='glass'>
        <h1 style='font-size:42px;'>Skill Internship Platform</h1>
        <br>
        <a href='/student'><button>Student Portal</button></a>
        <br><br>
        <a href='/company_login'><button>Company Portal</button></a>
    </div>
    """

# ---------------- STUDENT ----------------
@app.route('/student', methods=['GET','POST'])
def student():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        skills = request.form['skills'].lower()
        file = request.files['resume']

        filename = secure_filename(file.filename)
        file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))

        conn = sqlite3.connect("database.db")
        cursor = conn.cursor()
        cursor.execute("""
        INSERT INTO students (name,email,skills,resume)
        VALUES (?,?,?,?)
        """,(name,email,skills,filename))
        conn.commit()
        conn.close()

        return redirect('/')

    return f"""
    {STYLE}
    <div class='glass'>
        <h2>Student Registration</h2>
        <form method='POST' enctype='multipart/form-data'>
            <input name='name' placeholder='Full Name' required>
            <input name='email' placeholder='Email' required>
            <input name='skills' placeholder='Skills (python,ml,communication)' required>
            <input type='file' name='resume' required>
            <button>Submit</button>
        </form>
    </div>
    """

# ---------------- COMPANY LOGIN ----------------
@app.route('/company_login', methods=['GET','POST'])
def company_login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        conn = sqlite3.connect("database.db")
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM companies WHERE email=?", (email,))
        company = cursor.fetchone()
        conn.close()

        if company and check_password_hash(company[3], password):
            session['general_access'] = True
            return redirect('/company_portal')
        else:
            return "Invalid Credentials"

    return f"""
    {STYLE}
    <div class='glass'>
        <h2>Company Portal Login</h2>
        <form method='POST'>
            <input name='email' placeholder='Email' required>
            <input type='password' name='password' placeholder='Password' required>
            <button>Login</button>
        </form>
    </div>
    """

# ---------------- COMPANY PORTAL ----------------
@app.route('/company_portal')
def company_portal():
    if 'general_access' not in session:
        return redirect('/company_login')

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM companies")
    companies = cursor.fetchall()
    conn.close()

    html = f"{STYLE}<h1 class='center'>All Companies</h1><div class='flex'>"

    for c in companies:
        html += f"""
        <div class='company-card'>
            <h2>{c[1]}</h2>
            <p>Role: {c[4]}</p>
            <a href='/company/{c[0]}'><button>Open</button></a>
        </div>
        """

    html += "</div>"
    return html

# ---------------- COMPANY SPECIFIC ----------------
@app.route('/company/<int:company_id>', methods=['GET','POST'])
def company_specific(company_id):
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        conn = sqlite3.connect("database.db")
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM companies WHERE id=?", (company_id,))
        company = cursor.fetchone()
        conn.close()

        if company and company[2] == email and check_password_hash(company[3], password):
            session['company_id'] = company_id
            return redirect(f'/company_dashboard/{company_id}')
        else:
            return "Invalid Credentials"

    return f"""
    {STYLE}
    <div class='glass'>
        <h2>Secure Company Login</h2>
        <form method='POST'>
            <input name='email' placeholder='Company Email' required>
            <input type='password' name='password' placeholder='Password' required>
            <button>Access Dashboard</button>
        </form>
    </div>
    """

# ---------------- COMPANY DASHBOARD ----------------
@app.route('/company_dashboard/<int:company_id>')
def company_dashboard(company_id):

    if 'company_id' not in session or session['company_id'] != company_id:
        return redirect(f'/company/{company_id}')

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM companies WHERE id=?", (company_id,))
    company = cursor.fetchone()

    cursor.execute("SELECT * FROM students")
    students = cursor.fetchall()
    conn.close()

    required = company[5].split(",")

    html = f"{STYLE}<h1 class='center'>{company[1]} Dashboard</h1>"

    for s in students:
        student_skills = s[3].split(",")
        match = len(set(required) & set(student_skills))
        score = round((match/len(required))*100,2)

        status = "Matched" if score>=60 else "Not Matched"
        status_class = "matched" if score>=60 else "not-matched"

        button_html = ""
        if score >= 60:
            button_html = f"""
            <button onclick="sendOffer('{s[2]}','{s[1]}','{company[1]}')">
            Send Offer
            </button>
            """

        html += f"""
        <div class='card'>
            <h3>{s[1]}</h3>
            <p>Email: {s[2]}</p>
            <p>Match Score: {score}%</p>
            <p class='{status_class}'>{status}</p>
            {button_html}
        </div>
        """

    html += """

<script src="https://cdn.jsdelivr.net/npm/emailjs-com@3/dist/email.min.js"></script>
<script>
(function(){
emailjs.init("gwvTS75-yShVDtR67");
})();

function sendOffer(studentEmail, studentName, companyName){
emailjs.send("service_gbwoitf","template_pjwoina",{
to_email: studentEmail,
to_name: studentName,
company_name: companyName
})
.then(function(response){
alert("Offer Sent Successfully ✅");
}, function(error){
alert("Email Failed ❌");
});
}
</script>
"""

    return html

if __name__ == "__main__":
    app.run(debug=True)