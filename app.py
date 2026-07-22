import os
from functools import wraps

from dotenv import load_dotenv
from flask import Flask, render_template, request, redirect, url_for, session
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import mysql.connector
from mysql.connector import errorcode

load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-change-me")

UPLOAD_FOLDER = os.path.join(app.root_path, "static", "uploads")
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg"}
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 4 * 1024 * 1024  # 4 MB max upload

# Ensure the upload directory exists
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


# ---------------------------------------------------------
# Database helper — opens a fresh connection per request.
# ---------------------------------------------------------
def get_db_connection():
    return mysql.connector.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        user=os.environ.get("DB_USER", "root"),
        password=os.environ.get("DB_PASSWORD", ""),
        database=os.environ.get("DB_NAME", "dhanalaxmi_logistics"),
    )


def init_db():
    """Ensure table exists and force-add any missing columns safely."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        # Ensure table exists
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                username VARCHAR(50) NOT NULL UNIQUE,
                password_hash VARCHAR(255) NOT NULL,
                role ENUM('admin', 'staff') NOT NULL DEFAULT 'staff',
                full_name VARCHAR(100),
                job_title VARCHAR(100),
                salary DECIMAL(10, 2),
                photo_filename VARCHAR(255),
                email VARCHAR(100),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)

        # Safely attempt to add missing columns in case table was created with an old schema
        columns_to_add = [
            ("job_title", "VARCHAR(100)"),
            ("salary", "DECIMAL(10, 2)"),
            ("photo_filename", "VARCHAR(255)"),
            ("email", "VARCHAR(100)")
        ]

        for col_name, col_type in columns_to_add:
            try:
                cursor.execute(f"ALTER TABLE users ADD COLUMN {col_name} {col_type};")
            except mysql.connector.Error:
                pass  # Ignored if column already exists

        conn.commit()
        cursor.close()
        conn.close()
    except Exception as e:
        print(f"Database setup note: {e}")


# Run DB initialization when starting
init_db()


# ---------------------------------------------------------
# Access-control decorators
# ---------------------------------------------------------
def login_required(view_func):
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if "username" not in session:
            return redirect(url_for("login"))
        return view_func(*args, **kwargs)
    return wrapped


def admin_required(view_func):
    """Only the founder/CEO (role='admin') may pass — everyone
    else gets bounced to the regular dashboard, not the login
    page, since they ARE logged in, just not authorized here."""
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if "username" not in session:
            return redirect(url_for("login"))
        if session.get("role") != "admin":
            return redirect(url_for("dashboard"))
        return view_func(*args, **kwargs)
    return wrapped


# ---------------------------------------------------------
# Public pages
# ---------------------------------------------------------
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/about")
def about():
    return render_template("about.html")


# ---------------------------------------------------------
# Login / Logout
# ---------------------------------------------------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("login.html", logged_out=request.args.get("logged_out"))

    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        "SELECT password_hash, role, full_name FROM users WHERE username = %s",
        (username,),
    )
    user = cursor.fetchone()
    cursor.close()
    conn.close()

    if user and check_password_hash(user["password_hash"], password):
        session["username"] = username
        session["role"] = user["role"]
        session["full_name"] = user["full_name"] or username
        return redirect(url_for("dashboard"))

    return render_template("login.html", error="Invalid username or password.")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login", logged_out=1))


# ---------------------------------------------------------
# Dashboard + truck search — any logged-in user (staff or admin)
# ---------------------------------------------------------
@app.route("/dashboard")
@login_required
def dashboard():
    truck_no = request.args.get("truck_no", "").strip().upper()
    truck = None
    searched = False

    if truck_no:
        searched = True
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT truck_no, driver_name, driver_phone, route, status "
            "FROM trucks WHERE truck_no = %s",
            (truck_no,),
        )
        truck = cursor.fetchone()
        cursor.close()
        conn.close()

    return render_template(
        "dashboard.html",
        truck=truck,
        searched=searched,
        truck_no=truck_no,
    )


# ---------------------------------------------------------
# Founder / CEO panel — admin only
# ---------------------------------------------------------
@app.route("/admin")
@admin_required
def admin_panel():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        "SELECT username, full_name, job_title, salary, photo_filename "
        "FROM users WHERE role = 'staff' ORDER BY full_name"
    )
    staff = cursor.fetchall()
    cursor.close()
    conn.close()

    return render_template("admin.html", staff=staff)


@app.route("/admin/add-staff", methods=["POST"])
@admin_required
def add_staff():
    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")
    full_name = request.form.get("full_name", "").strip()
    job_title = request.form.get("job_title", "").strip()
    salary = request.form.get("salary", "").strip()
    photo = request.files.get("photo")

    if not username or not password or not full_name:
        return _admin_panel_with_error("Username, password, and full name are required.")

    photo_filename = None
    if photo and photo.filename:
        if not allowed_file(photo.filename):
            return _admin_panel_with_error("Photo must be a .png, .jpg, or .jpeg file.")
        photo_filename = secure_filename(f"{username}_{photo.filename}")
        photo.save(os.path.join(app.config["UPLOAD_FOLDER"], photo_filename))

    password_hash = generate_password_hash(password)

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            """
            INSERT INTO users (username, password_hash, role, full_name, job_title, salary, photo_filename)
            VALUES (%s, %s, 'staff', %s, %s, %s, %s)
            """,
            (username, password_hash, full_name, job_title, salary or None, photo_filename),
        )
        conn.commit()
    except mysql.connector.Error as err:
        cursor.close()
        conn.close()
        if err.errno == errorcode.ER_DUP_ENTRY:
            return _admin_panel_with_error("That username is already taken.")
        return _admin_panel_with_error("Could not add staff member. Please try again.")

    cursor.close()
    conn.close()
    return redirect(url_for("admin_panel"))


def _admin_panel_with_error(message):
    """Re-render the admin panel (with the current staff list) alongside an error."""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        "SELECT username, full_name, job_title, salary, photo_filename "
        "FROM users WHERE role = 'staff' ORDER BY full_name"
    )
    staff = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template("admin.html", staff=staff, error=message)


if __name__ == "__main__":
    app.run(debug=True, port=5000)
