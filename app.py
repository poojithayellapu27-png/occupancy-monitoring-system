import sqlite3
import cv2
from datetime import datetime

# Connect to database
connection = sqlite3.connect("occupancy.db")
cursor = connection.cursor()

# Create access log table
cursor.execute("""
CREATE TABLE IF NOT EXISTS access_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id TEXT,
    block TEXT,
    login_time TEXT,
    logout_time TEXT
)
""")

connection.commit()

# Read QR code image
image = cv2.imread("student_qr.png")
detector = cv2.QRCodeDetector()

student_id, points, straight_qrcode = detector.detectAndDecode(image)

if not student_id:
    print("QR code could not be read!")

else:
    # Find student in database
    cursor.execute(
        "SELECT * FROM students WHERE student_id = ?",
        (student_id,)
    )

    student = cursor.fetchone()

    if not student:
        print("ACCESS DENIED: Student not found!")

    else:
        print("\nStudent:", student[1])
        print("Student ID:", student[0])

        requested_block = input("Enter block (A/B/C/D): ").upper()

        permissions = {
            1: ["A"],
            2: ["A", "B"],
            3: ["A", "B", "C"],
            4: ["A", "B", "C", "D"]
        }

        clearance_level = student[3]
        allowed_blocks = permissions.get(clearance_level, [])

        if requested_block not in allowed_blocks:
            print("\nACCESS DENIED!")
            print("You do not have permission for this block.")

        else:
            # Check for an existing login
            cursor.execute("""
                SELECT id FROM access_logs
                WHERE student_id = ?
                AND block = ?
                AND logout_time IS NULL
            """, (student_id, requested_block))

            active_session = cursor.fetchone()

            current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            if active_session:
                # Record logout
                cursor.execute("""
                    UPDATE access_logs
                    SET logout_time = ?
                    WHERE id = ?
                """, (current_time, active_session[0]))

                print("\nLOGOUT SUCCESSFUL!")
                print("Exit Time:", current_time)

            else:
                # Record login
                cursor.execute("""
                    INSERT INTO access_logs
                    (student_id, block, login_time)
                    VALUES (?, ?, ?)
                """, (student_id, requested_block, current_time))

                print("\nLOGIN SUCCESSFUL!")
                print("Entry Time:", current_time)

            connection.commit()

connection.close()