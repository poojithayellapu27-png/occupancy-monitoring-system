
from flask import Flask, render_template
import sqlite3

app = Flask(__name__)

def get_dashboard_data():
    connection = sqlite3.connect("occupancy.db")
    cursor = connection.cursor()

    blocks = ["A", "B", "C", "D"]
    occupancy = {}

    for block in blocks:
        cursor.execute("""
            SELECT COUNT(*)
            FROM access_logs
            WHERE block = ?
            AND logout_time IS NULL
        """, (block,))

        occupancy[block] = cursor.fetchone()[0]

    total = sum(occupancy.values())

    # Get recent student entry and exit records
    cursor.execute("""
        SELECT students.student_id,
               students.student_name,
               access_logs.block,
               access_logs.login_time,
               access_logs.logout_time
        FROM access_logs
        JOIN students
        ON students.student_id = access_logs.student_id
        ORDER BY access_logs.id DESC
        LIMIT 20
    """)

    records = cursor.fetchall()

    connection.close()

    return occupancy, total, records


@app.route("/")
def home():
    occupancy, total, records = get_dashboard_data()

    return render_template(
        "index.html",
        occupancy=occupancy,
        total=total,
        records=records
    )


if __name__ == "__main__":
    app.run(debug=True)
