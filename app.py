
from flask import Flask, render_template, request, redirect, url_for, flash, session
from database import create_database, DATABASE
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__, template_folder="../templates", static_folder="../static")
app.secret_key = "skillsync-development-key"

create_database()


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        college = request.form.get("college", "").strip()
        department = request.form.get("department", "")
        year = request.form.get("year", "")
        password = request.form.get("password", "")

        if not all([name, email, college, department, year, password]):
            flash("Please fill in all fields.")
            return redirect(url_for("register"))

        password_hash = generate_password_hash(password)

        try:
            connection = sqlite3.connect(DATABASE)

            connection.execute("""
                INSERT INTO students
                (name, email, college, department, year, password_hash)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (name, email, college, department, year, password_hash))

            connection.commit()
            connection.close()

            flash("Registration successful! Welcome to SkillSync.")

        except sqlite3.IntegrityError:
            connection.close()
            flash("This email is already registered.")

        return redirect(url_for("register"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        connection = sqlite3.connect(DATABASE)
        connection.row_factory = sqlite3.Row

        student = connection.execute(
            "SELECT * FROM students WHERE email = ?",
            (email,)
        ).fetchone()

        if student and check_password_hash(student["password_hash"], password):
            session["student_id"] = student["id"]

            skills_count = connection.execute(
                "SELECT COUNT(*) FROM skills WHERE student_id = ?",
                (student["id"],)
            ).fetchone()[0]

            skill_levels = connection.execute("""
                SELECT
                    SUM(CASE WHEN proficiency = 'Beginner' THEN 1 ELSE 0 END),
                    SUM(CASE WHEN proficiency = 'Intermediate' THEN 1 ELSE 0 END),
                    SUM(CASE WHEN proficiency = 'Advanced' THEN 1 ELSE 0 END)
                FROM skills
                WHERE student_id = ?
            """, (student["id"],)).fetchone()

            beginner_count = skill_levels[0] or 0
            intermediate_count = skill_levels[1] or 0
            advanced_count = skill_levels[2] or 0

            roadmap_completed = connection.execute(
                "SELECT COUNT(*) FROM roadmap_progress WHERE student_id = ? AND completed = 1",
                (student["id"],)
            ).fetchone()[0]

            roadmap_percentage = round((roadmap_completed / 6) * 100)

            unread_count = connection.execute(
                "SELECT COUNT(*) FROM notifications WHERE student_id = ? AND is_read = 0",
                (student["id"],)
            ).fetchone()[0]

            profile_fields = [
                student["name"],
                student["email"],
                student["college"],
                student["department"],
                student["year"]
            ]

            profile_percentage = round(
                (sum(bool(field) for field in profile_fields) / 5) * 100
            )

            connection.close()

            return render_template(
                "dashboard.html",
                student_name=student["name"],
                skills_count=skills_count,
                unread_count=unread_count,
                roadmap_percentage=roadmap_percentage,
                profile_percentage=profile_percentage,
                beginner_count=beginner_count,
                intermediate_count=intermediate_count,
                advanced_count=advanced_count
            )

        connection.close()
        flash("Invalid email or password.")
        return redirect(url_for("login"))

    return render_template("login.html")



@app.route("/dashboard")
def dashboard():

    if "student_id" not in session:
        return redirect(url_for("login"))

    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row

    student = connection.execute(
        "SELECT * FROM students WHERE id = ?",
        (session["student_id"],)
    ).fetchone()

    skills_count = connection.execute(
        "SELECT COUNT(*) FROM skills WHERE student_id = ?",
        (session["student_id"],)
    ).fetchone()[0]

    skill_levels = connection.execute("""
        SELECT
            SUM(CASE WHEN proficiency = 'Beginner' THEN 1 ELSE 0 END),
            SUM(CASE WHEN proficiency = 'Intermediate' THEN 1 ELSE 0 END),
            SUM(CASE WHEN proficiency = 'Advanced' THEN 1 ELSE 0 END)
        FROM skills
        WHERE student_id = ?
    """, (session["student_id"],)).fetchone()

    beginner_count = skill_levels[0] or 0
    intermediate_count = skill_levels[1] or 0
    advanced_count = skill_levels[2] or 0

    roadmap_completed = connection.execute(
        "SELECT COUNT(*) FROM roadmap_progress WHERE student_id = ? AND completed = 1",
        (session["student_id"],)
    ).fetchone()[0]

    roadmap_percentage = round((roadmap_completed / 6) * 100)

    unread_count = connection.execute(
        "SELECT COUNT(*) FROM notifications WHERE student_id = ? AND is_read = 0",
        (session["student_id"],)
    ).fetchone()[0]

    profile_fields = [
        student["name"],
        student["email"],
        student["college"],
        student["department"],
        student["year"]
    ]

    profile_percentage = round(
        (sum(bool(field) for field in profile_fields) / 5) * 100
    )

    connection.close()

    return render_template(
        "dashboard.html",
        student_name=student["name"],
        skills_count=skills_count,
        roadmap_percentage=roadmap_percentage,
        unread_count=unread_count,
        profile_percentage=profile_percentage,
        beginner_count=beginner_count,
        intermediate_count=intermediate_count,
        advanced_count=advanced_count
    )


@app.route("/profile")
def profile():

    if "student_id" not in session:
        return redirect(url_for("login"))

    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row

    student = connection.execute(
        "SELECT * FROM students WHERE id = ?",
        (session["student_id"],)
    ).fetchone()

    connection.close()

    return render_template("profile.html", student=student)




@app.route("/skills", methods=["GET", "POST"])
def skills():

    if "student_id" not in session:
        return redirect(url_for("login"))

    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row

    if request.method == "POST":

        skill_name = request.form.get("skill_name", "").strip()
        proficiency = request.form.get("proficiency", "")

        if skill_name and proficiency in ["Beginner", "Intermediate", "Advanced"]:
            connection.execute(
                "INSERT INTO skills (student_id, skill_name, proficiency) VALUES (?, ?, ?)",
                (session["student_id"], skill_name, proficiency)
            )
            connection.commit()

        connection.close()
        return redirect(url_for("skills"))

    student_skills = connection.execute(
        "SELECT * FROM skills WHERE student_id = ?",
        (session["student_id"],)
    ).fetchall()

    connection.close()

    return render_template("skills.html", skills=student_skills)


@app.route("/delete_skill/<int:skill_id>", methods=["POST"])
def delete_skill(skill_id):

    if "student_id" not in session:
        return redirect(url_for("login"))

    connection = sqlite3.connect(DATABASE)

    connection.execute(
        "DELETE FROM skills WHERE id = ? AND student_id = ?",
        (skill_id, session["student_id"])
    )

    connection.commit()
    connection.close()

    return redirect(url_for("skills"))


@app.route("/roadmap", methods=["GET", "POST"])
def roadmap():

    if "student_id" not in session:
        return redirect(url_for("login"))

    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row

    if request.method == "POST":
        topic_name = request.form.get("topic_name", "")
        completed = 1 if request.form.get("completed") == "on" else 0

        allowed_topics = [
            "Python Basics",
            "Variables and Data Types",
            "Conditional Statements",
            "Loops and Functions",
            "Object Oriented Programming",
            "Python Mini Project"
        ]

        if topic_name in allowed_topics:
            connection.execute("""
                INSERT INTO roadmap_progress
                (student_id, topic_name, completed)
                VALUES (?, ?, ?)
                ON CONFLICT(student_id, topic_name)
                DO UPDATE SET completed = excluded.completed
            """, (session["student_id"], topic_name, completed))

            connection.commit()

    progress = connection.execute(
        "SELECT * FROM roadmap_progress WHERE student_id = ?",
        (session["student_id"],)
    ).fetchall()

    connection.close()

    return render_template("roadmap.html", progress=progress)


@app.route("/opportunities")
def opportunities():
    if "student_id" not in session:
        return redirect(url_for("login"))

    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row

    internships = connection.execute(
        "SELECT * FROM internships ORDER BY id DESC"
    ).fetchall()

    connection.close()

    return render_template(
        "opportunities.html",
        internships=internships
    )


@app.route("/notifications")
def notifications():

    if "student_id" not in session:
        return redirect(url_for("login"))

    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row

    student_id = session["student_id"]

    existing = connection.execute(
        "SELECT COUNT(*) FROM notifications WHERE student_id = ?",
        (student_id,)
    ).fetchone()[0]

    if existing == 0:
        sample_notifications = [
            (
                "Internship Opportunities",
                "Explore new internship opportunities and develop your career."
            ),
            (
                "Learning Reminder",
                "Continue your Python learning roadmap and complete pending topics."
            ),
            (
                "Skill Development",
                "Keep adding new technical skills to improve your profile."
            )
        ]

        connection.executemany("""
            INSERT INTO notifications (student_id, title, message)
            VALUES (?, ?, ?)
        """, [
            (student_id, title, message)
            for title, message in sample_notifications
        ])

        connection.commit()

    notification_list = connection.execute(
        "SELECT * FROM notifications WHERE student_id = ? ORDER BY created_at DESC",
        (student_id,)
    ).fetchall()

    connection.close()

    return render_template(
        "notifications.html",
        notifications=notification_list
    )


@app.route("/mark_notification_read/<int:notification_id>", methods=["POST"])
def mark_notification_read(notification_id):

    if "student_id" not in session:
        return redirect(url_for("login"))

    connection = sqlite3.connect(DATABASE)

    connection.execute("""
        UPDATE notifications
        SET is_read = 1
        WHERE id = ? AND student_id = ?
    """, (notification_id, session["student_id"]))

    connection.commit()
    connection.close()

    return redirect(url_for("notifications"))


@app.route("/delete_notification/<int:notification_id>", methods=["POST"])
def delete_notification(notification_id):

    if "student_id" not in session:
        return redirect(url_for("login"))

    connection = sqlite3.connect(DATABASE)

    connection.execute("""
        DELETE FROM notifications
        WHERE id = ? AND student_id = ?
    """, (notification_id, session["student_id"]))

    connection.commit()
    connection.close()

    return redirect(url_for("notifications"))


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/admin-login", methods=["GET", "POST"])
def admin_login():

    if request.method == "POST":

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        connection = sqlite3.connect(DATABASE)
        connection.row_factory = sqlite3.Row

        admin = connection.execute(
            "SELECT * FROM admins WHERE username = ?",
            (username,)
        ).fetchone()

        connection.close()

        if admin and check_password_hash(admin["password_hash"], password):

            session.clear()
            session["admin_id"] = admin["id"]

            return redirect(url_for("admin_dashboard"))

        flash("Invalid admin username or password.")
        return redirect(url_for("admin_login"))

    return render_template("admin_login.html")

@app.route("/admin-dashboard")
def admin_dashboard():

    if "admin_id" not in session:
        return redirect(url_for("admin_login"))

    connection = sqlite3.connect(DATABASE)

    total_students = connection.execute(
        "SELECT COUNT(*) FROM students"
    ).fetchone()[0]

    total_skills = connection.execute(
        "SELECT COUNT(*) FROM skills"
    ).fetchone()[0]

    connection.close()

    return render_template(
        "admin_dashboard.html",
        total_students=total_students,
        total_skills=total_skills
    )

@app.route("/admin-students")
def admin_students():

    if "admin_id" not in session:
        return redirect(url_for("admin_login"))

    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row

    students = connection.execute(
        "SELECT id, name, email, college, department, year FROM students"
    ).fetchall()

    connection.close()

    return render_template(
        "admin_students.html",
        students=students
    )

@app.route("/admin-student-details/<int:student_id>")
def admin_student_details(student_id):
    if "admin_id" not in session:
        return redirect(url_for("admin_login"))

    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row

    student = connection.execute(
        """SELECT id, name, email, college, department, year
           FROM students WHERE id = ?""",
        (student_id,)
    ).fetchone()

    connection.close()

    if student is None:
        flash("Student not found.")
        return redirect(url_for("admin_students"))

    return render_template(
        "admin_student_details.html",
        student=student
    )


@app.route("/admin-add-internship", methods=["GET", "POST"])
def admin_add_internship():

    if "admin_id" not in session:
        return redirect(url_for("admin_login"))

    if request.method == "POST":

        title = request.form.get("title", "").strip()
        company = request.form.get("company", "").strip()
        description = request.form.get("description", "").strip()
        department = request.form.get("department", "").strip()
        deadline = request.form.get("deadline", "")
        apply_link = request.form.get("apply_link", "").strip()

        connection = sqlite3.connect(DATABASE)

        connection.execute("""
            INSERT INTO internships
            (title, company, description, department, deadline, apply_link)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            title,
            company,
            description,
            department,
            deadline,
            apply_link
        ))

        connection.commit()
        connection.close()

        flash("Internship added successfully!")
        return redirect(url_for("admin_add_internship"))

    # Fetch all internships
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row

    internships = connection.execute(
        "SELECT * FROM internships ORDER BY id DESC"
    ).fetchall()

    connection.close()

    return render_template(
        "admin_add_internship.html",
        internships=internships
    )


@app.route("/admin-delete-internship/<int:internship_id>", methods=["POST"])
def admin_delete_internship(internship_id):
    if "admin_id" not in session:
        return redirect(url_for("admin_login"))

    connection = sqlite3.connect(DATABASE)

    connection.execute(
        "DELETE FROM internships WHERE id = ?",
        (internship_id,)
    )

    connection.commit()
    connection.close()

    flash("Internship deleted successfully!")
    return redirect(url_for("admin_add_internship"))


@app.route("/admin-edit-internship/<int:internship_id>", methods=["GET", "POST"])
def admin_edit_internship(internship_id):

    if "admin_id" not in session:
        return redirect(url_for("admin_login"))

    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row

    if request.method == "POST":

        title = request.form.get("title", "").strip()
        company = request.form.get("company", "").strip()
        description = request.form.get("description", "").strip()
        department = request.form.get("department", "").strip()
        deadline = request.form.get("deadline", "")
        apply_link = request.form.get("apply_link", "").strip()

        connection.execute("""
            UPDATE internships
            SET title = ?, company = ?, description = ?,
                department = ?, deadline = ?, apply_link = ?
            WHERE id = ?
        """, (
            title, company, description,
            department, deadline, apply_link,
            internship_id
        ))

        connection.commit()
        connection.close()

        flash("Internship updated successfully!")
        return redirect(url_for("admin_add_internship"))

    internship = connection.execute(
        "SELECT * FROM internships WHERE id = ?",
        (internship_id,)
    ).fetchone()

    connection.close()

    if internship is None:
        flash("Internship not found!")
        return redirect(url_for("admin_add_internship"))

    return render_template(
        "admin_edit_internship.html",
        internship=internship
    )



@app.route("/admin-notifications", methods=["GET", "POST"])
def admin_notifications():

    if "admin_id" not in session:
        return redirect(url_for("admin_login"))

    if request.method == "POST":

        title = request.form.get("title", "").strip()
        message = request.form.get("message", "").strip()
        department = request.form.get("department", "").strip()

        if not title or not message or not department:
            flash("Please fill in all fields.")
            return redirect(url_for("admin_notifications"))

        connection = sqlite3.connect(DATABASE)

        if department == "ALL":
            students = connection.execute(
                "SELECT id FROM students"
            ).fetchall()
        else:
            students = connection.execute(
                "SELECT id FROM students WHERE department = ?",
                (department,)
            ).fetchall()

        if not students:
            connection.close()
            flash("No students found in the selected department.")
            return redirect(url_for("admin_notifications"))

        connection.executemany("""
            INSERT INTO notifications (student_id, title, message)
            VALUES (?, ?, ?)
        """, [
            (student[0], title, message)
            for student in students
        ])

        connection.commit()
        connection.close()

        flash(f"Notification sent to {len(students)} students!")
        return redirect(url_for("admin_notifications"))

    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row

    notifications = connection.execute("""
        SELECT
            MIN(id) AS id,
            title,
            message,
            created_at,
            COUNT(*) AS recipient_count
        FROM notifications
        GROUP BY title, message, created_at
        ORDER BY created_at DESC
    """).fetchall()

    connection.close()

    return render_template(
        "admin_notifications.html",
        notifications=notifications
    )


@app.route("/admin-edit-notification/<int:notification_id>", methods=["GET", "POST"])
def admin_edit_notification(notification_id):

    if "admin_id" not in session:
        return redirect(url_for("admin_login"))

    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row

    notification = connection.execute("""
        SELECT title, message, created_at
        FROM notifications
        WHERE id = ?
    """, (notification_id,)).fetchone()

    if notification is None:
        connection.close()
        flash("Notification not found.")
        return redirect(url_for("admin_notifications"))

    if request.method == "POST":

        title = request.form.get("title", "").strip()
        message = request.form.get("message", "").strip()

        if title and message:

            connection.execute("""
                UPDATE notifications
                SET title = ?, message = ?
                WHERE title = ? AND message = ? AND created_at = ?
            """, (
                title,
                message,
                notification["title"],
                notification["message"],
                notification["created_at"]
            ))

            connection.commit()
            flash("Notification updated successfully!")

        connection.close()
        return redirect(url_for("admin_notifications"))

    connection.close()

    return render_template(
        "admin_edit_notification.html",
        notification=notification,
        notification_id=notification_id
    )


@app.route("/admin-delete-notification/<int:notification_id>", methods=["POST"])
def admin_delete_notification(notification_id):

    if "admin_id" not in session:
        return redirect(url_for("admin_login"))

    connection = sqlite3.connect(DATABASE)

    notification = connection.execute("""
        SELECT title, message, created_at
        FROM notifications
        WHERE id = ?
    """, (notification_id,)).fetchone()

    if notification:
        connection.execute("""
            DELETE FROM notifications
            WHERE title = ? AND message = ? AND created_at = ?
        """, notification)

        connection.commit()
        flash("Notification deleted successfully!")

    connection.close()

    return redirect(url_for("admin_notifications"))

if __name__ == "__main__":
    app.run(debug=True)
