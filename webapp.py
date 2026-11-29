
from flask import Flask, render_template, render_template_string, request, jsonify, url_for
import sqlite3
import qrcode
import os
import uuid
import hashlib
from datetime import date

app = Flask(__name__)

# ----------------------------------
# PROJECT PATHS
# ----------------------------------

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, "occupancy.db")
QR_FOLDER = os.path.join(BASE_DIR, "static", "qrcodes")

os.makedirs(QR_FOLDER, exist_ok=True)


# ----------------------------------
# DATABASE CONNECTION
# ----------------------------------

def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


# ----------------------------------
# CREATE DATABASE TABLE
# ----------------------------------

def create_table():
    conn = get_db_connection()

    # Your existing registrations table code stays here

   
    conn.execute("""
        CREATE TABLE IF NOT EXISTS access_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id TEXT,
            block TEXT,
            login_time TEXT,
            logout_time TEXT,
            full_name TEXT,
            action TEXT,
            scan_time TEXT
        )
    """)

    # ADD THE NEW CODE HERE
    existing_columns = [
        row["name"]
        for row in conn.execute("PRAGMA table_info(access_logs)").fetchall()
    ]

    required_columns = {
        "person_id": "TEXT",
        "full_name": "TEXT",
        "action": "TEXT",
        "scan_time": "TEXT"
    }

    for column, data_type in required_columns.items():
        if column not in existing_columns:
            conn.execute(
                f"ALTER TABLE access_logs ADD COLUMN {column} {data_type}"
            )

    conn.execute("""
        UPDATE access_logs
        SET person_id = student_id
        WHERE person_id IS NULL
    """)

    # EXISTING CODE
    conn.commit()
    conn.close()


# ----------------------------------
# HOME PAGE
# ----------------------------------

@app.route("/")
def home():
    return render_template("index.html")


# ----------------------------------
# REGISTRATION PAGE
# ----------------------------------

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "GET":
        return render_template("register.html")

    full_name = request.form.get("full_name", "").strip()
    person_id = request.form.get("person_id", "").strip()
    category = request.form.get("category", "").strip()
    purpose = request.form.get("purpose", "").strip()
    department = request.form.get("department", "").strip()
    assigned_block = request.form.get("assigned_block", "").strip()
    clearance_level = request.form.get("clearance_level", "").strip()
    valid_from = request.form.get("valid_from", "").strip()
    valid_until = request.form.get("valid_until", "").strip()

    # Validate required fields
    if not all([
        full_name,
        person_id,
        category,
        purpose,
        assigned_block,
        clearance_level,
        valid_from,
        valid_until
    ]):
        return "Please fill all required fields."

    # Validate clearance level, block and dates
    try:
        clearance_level = int(clearance_level)

        if clearance_level not in [1, 2, 3, 4]:
            return "Invalid clearance level."

        if assigned_block not in [
            "Block A", "Block B", "Block C", "Block D"
        ]:
            return "Invalid assigned block."

        start_date = date.fromisoformat(valid_from)
        end_date = date.fromisoformat(valid_until)

        if end_date < start_date:
            return "Valid until date cannot be earlier than valid from date."

    except ValueError:
        return "Please enter valid dates and clearance level."

    # Generate unique QR token
    qr_token = str(uuid.uuid4())

    # Hash token before saving it
    token_hash = hashlib.sha256(
        qr_token.encode()
    ).hexdigest()

    # Generate QR image
    qr_filename = uuid.uuid4().hex + ".png"
    qr_path = os.path.join(QR_FOLDER, qr_filename)

    qr = qrcode.make(qr_token)
    qr.save(qr_path)

    # Save registration
    conn = get_db_connection()

    try:

        conn.execute("""
            INSERT INTO registrations (
                person_id,
                full_name,
                category,
                purpose,
                department,
                assigned_block,
                clearance_level,
                valid_from,
                valid_until,
                qr_token_hash,
                qr_image,
                status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            person_id,
            full_name,
            category,
            purpose,
            department,
            assigned_block,
            clearance_level,
            valid_from,
            valid_until,
            token_hash,
            qr_filename,
            "Approved"
        ))
        conn.commit()

    except sqlite3.IntegrityError:

        conn.close()

        if os.path.exists(qr_path):
            os.remove(qr_path)

        return "This Person ID is already registered."

    finally:
        try:
            conn.close()
        except Exception:
            pass

    # Display QR code
    return render_template_string("""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Registration Successful</title>

        <style>
            body {
                font-family: Arial;
                text-align: center;
                background: #f2f5f9;
                padding: 30px;
            }

            .container {
                background: white;
                padding: 25px;
                max-width: 500px;
                margin: auto;
                border-radius: 12px;
                box-shadow: 0 0 10px #ccc;
            }

            img {
                width: 220px;
                margin: 15px;
            }

            a, button {
                display: inline-block;
                padding: 10px 18px;
                margin: 8px;
                background: #1769aa;
                color: white;
                text-decoration: none;
                border: none;
                border-radius: 5px;
                cursor: pointer;
            }

            @media print {
                button, a {
                    display: none;
                }
            }
        </style>
    </head>

    <body>

        <div class="container">

            <h2>Registration Successful!</h2>

            <p><b>Name:</b> {{ name }}</p>
            <p><b>Person ID:</b> {{ person_id }}</p>
            <p><b>Category:</b> {{ category }}</p>
            <p><b>Assigned Block:</b> {{ block }}</p>
            <p><b>Clearance Level:</b> {{ level }}</p>

            <h3>Your QR Code</h3>

            <img src="{{ qr_url }}" alt="QR Code">

            <h3 style="color:green;">Status: APPROVED</h3>

            <p>Access is active according to your clearance level.</p>

            <button onclick="window.print()">Print QR Code</button>

            <br>

            <a href="/register">Register Another Person</a>
            <a href="/">Home</a>

        </div>

    </body>
    </html>
    """,
        name=full_name,
        person_id=person_id,
        category=category,
        block=assigned_block,
        level=clearance_level,
        qr_url=url_for(
            "static",
            filename="qrcodes/" + qr_filename
        )
    )


# ----------------------------------
# QR SCANNER PAGE
# ----------------------------------

@app.route("/scan")
def scan():
    return render_template("scan.html")


# ----------------------------------
# QR VERIFICATION AND BLOCK ACCESS
# ----------------------------------


@app.route("/verify", methods=["POST"])
def verify():
    from datetime import datetime

    data = request.get_json()
    qr_token = data.get("qr_token")
    block = data.get("block")

    if not qr_token or not block:
        return jsonify({"success": False, "message": "Missing QR token or block"})

    token_hash = hashlib.sha256(qr_token.encode()).hexdigest()

    conn = get_db_connection()

    person = conn.execute(
        "SELECT * FROM registrations WHERE qr_token_hash = ?",
        (token_hash,)
    ).fetchone()

    if not person:
        conn.close()
        return jsonify({"success": False, "message": "Invalid QR Code"})

    if person["status"] != "Approved":
        conn.close()
        return jsonify({"success": False, "message": "Access not approved"})

    today = date.today().isoformat()

    if today < person["valid_from"] or today > person["valid_until"]:
        conn.close()
        return jsonify({"success": False, "message": "QR Code expired or not yet valid"})

    if person["clearance_level"] != 4 and block != person["assigned_block"]:
        conn.close()
        return jsonify({"success": False, "message": "Access denied for this block"})

    last_log = conn.execute(
        """SELECT action FROM access_logs
           WHERE person_id = ?
           ORDER BY id DESC LIMIT 1""",
        (person["person_id"],)
    ).fetchone()

    action = "EXIT" if last_log and last_log["action"] == "ENTRY" else "ENTRY"

    scan_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    conn.execute(
        """INSERT INTO access_logs
           (person_id, full_name, block, action, scan_time)
           VALUES (?, ?, ?, ?, ?)""",
        (person["person_id"], person["full_name"], block, action, scan_time)
    )

    conn.commit()
    conn.close()

    return jsonify({
        "success": True,
        "message": "Access Granted - " + action,
        "name": person["full_name"],
        "person_id": person["person_id"],
        "category": person["category"],
        "block": block,
        "action": action,
        "scan_time": scan_time
    })

@app.route("/dashboard")
def dashboard():
    conn = get_db_connection()

    # Get the latest 100 entry/exit records
    logs = conn.execute("""
        SELECT * FROM access_logs
        ORDER BY id DESC
        LIMIT 100
    """).fetchall()

    # Get each person's latest access action
    latest_actions = conn.execute("""
        SELECT a.*
        FROM access_logs a
        INNER JOIN (
            SELECT person_id, MAX(id) AS latest_id
            FROM access_logs
            GROUP BY person_id
        ) latest
        ON a.id = latest.latest_id
    """).fetchall()

    # Count people currently inside each block
    occupancy = {
        "Block A": 0,
        "Block B": 0,
        "Block C": 0,
        "Block D": 0
    }

    for person in latest_actions:
        if person["action"] == "ENTRY":
            if person["block"] in occupancy:
                occupancy[person["block"]] += 1

    conn.close()

    return render_template(
        "dashboard.html",
        logs=logs,
        occupancy=occupancy
    )
if __name__ == "__main__":
    create_table()
    app.run(debug=True)