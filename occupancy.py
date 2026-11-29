import sqlite3

# Connect to student database
connection = sqlite3.connect("occupancy.db")
cursor = connection.cursor()

# Blocks in the building
blocks = ["A", "B", "C", "D"]

print("\nREAL-TIME OCCUPANCY MONITORING")
print("--------------------------------")

total_occupancy = 0

for block in blocks:

    # Count students currently inside each block
    cursor.execute("""
        SELECT COUNT(*)
        FROM access_logs
        WHERE block = ?
        AND logout_time IS NULL
    """, (block,))

    count = cursor.fetchone()[0]

    total_occupancy += count

    print("Block", block, "Occupancy:", count)

print("--------------------------------")
print("TOTAL OCCUPANCY:", total_occupancy)

# Display currently logged-in students
print("\nSTUDENTS CURRENTLY INSIDE:")

cursor.execute("""
    SELECT students.student_name,
           access_logs.block,
           access_logs.login_time
    FROM access_logs
    JOIN students
    ON students.student_id = access_logs.student_id
    WHERE access_logs.logout_time IS NULL
""")

records = cursor.fetchall()

if records:
    for record in records:
        print("Name:", record[0])
        print("Block:", record[1])
        print("Entry Time:", record[2])
        print("--------------------")
else:
    print("No students currently inside.")

connection.close()