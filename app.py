from flask import Flask, render_template, request, redirect, session
import sqlite3
from datetime import datetime, timedelta
import os


app = Flask(__name__)

app.secret_key = "saferoute_ai_hackathon_secret_key"

DATABASE = "database/saferoute.db"
os.makedirs("database", exist_ok=True)

# ---------------- DATABASE CONNECTION ---------------- #

def get_db_connection():

    connection = sqlite3.connect(DATABASE)

    connection.row_factory = sqlite3.Row

    return connection


# ---------------- RISK UPDATE LOGIC ---------------- #

def update_journey_risks():

    connection = get_db_connection()

    journeys = connection.execute(
        """
        SELECT *
        FROM safety_journeys
        WHERE status IN ('ACTIVE', 'MISSED CHECK-IN')
        """
    ).fetchall()

    current_time = datetime.now()


    for journey in journeys:

        try:

            expected_time = datetime.strptime(
                journey["expected_safe_time"],
                "%Y-%m-%dT%H:%M"
            )


            if current_time > expected_time:

                delay = current_time - expected_time


                if delay >= timedelta(minutes=2):

                    connection.execute(
                        """
                        UPDATE safety_journeys
                        SET status = ?, risk_level = ?
                        WHERE id = ?
                        """,
                        (
                            "MISSED CHECK-IN",
                            "HIGH",
                            journey["id"]
                        )
                    )


                else:

                    connection.execute(
                        """
                        UPDATE safety_journeys
                        SET status = ?, risk_level = ?
                        WHERE id = ?
                        """,
                        (
                            "MISSED CHECK-IN",
                            "MEDIUM",
                            journey["id"]
                        )
                    )


        except ValueError:

            pass


    connection.commit()

    connection.close()


# ---------------- HOME ---------------- #

@app.route("/")
def home():

    return render_template("index.html")


# ---------------- REGISTER ---------------- #

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form["name"].strip()

        email = request.form["email"].strip().lower()

        password = request.form["password"]

        confirm_password = request.form["confirm_password"]


        if password != confirm_password:

            return "❌ Passwords do not match!"


        connection = get_db_connection()


        existing_user = connection.execute(
            """
            SELECT *
            FROM users
            WHERE email = ?
            """,
            (email,)
        ).fetchone()


        if existing_user:

            connection.close()

            return "❌ Email already registered!"


        connection.execute(
            """
            INSERT INTO users
            (
                name,
                email,
                password
            )
            VALUES (?, ?, ?)
            """,
            (
                name,
                email,
                password
            )
        )


        connection.commit()

        connection.close()


        return redirect("/login")


    return render_template("register.html")


# ---------------- LOGIN ---------------- #

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"].strip().lower()

        password = request.form["password"]


        connection = get_db_connection()


        user = connection.execute(
            """
            SELECT *
            FROM users
            WHERE email = ?
            AND password = ?
            """,
            (
                email,
                password
            )
        ).fetchone()


        connection.close()


        if user:

            session["user_name"] = user["name"]

            session["user_email"] = user["email"]


            return redirect("/dashboard")


        return "❌ Invalid Email or Password!"


    return render_template("login.html")


# ---------------- DASHBOARD ---------------- #

@app.route("/dashboard")
def dashboard():

    if "user_email" not in session:

        return redirect("/login")


    update_journey_risks()


    connection = get_db_connection()


    active_journey = connection.execute(
        """
        SELECT *
        FROM safety_journeys
        WHERE user_email = ?
        AND status IN ('ACTIVE', 'MISSED CHECK-IN')
        ORDER BY id DESC
        LIMIT 1
        """,
        (
            session["user_email"],
        )
    ).fetchone()


    contacts_result = connection.execute(
        """
        SELECT COUNT(*) AS total
        FROM emergency_contacts
        WHERE user_email = ?
        """,
        (
            session["user_email"],
        )
    ).fetchone()


    contacts_count = contacts_result["total"]


    connection.close()


    return render_template(
        "dashboard.html",
        active_journey=active_journey,
        contacts_count=contacts_count
    )


# ---------------- START SAFETY MODE ---------------- #

@app.route("/start-safety", methods=["GET", "POST"])
def start_safety():

    if "user_email" not in session:

        return redirect("/login")


    if request.method == "POST":

        destination = request.form["destination"].strip()

        expected_safe_time = request.form["expected_safe_time"]

        latitude = request.form.get("latitude", "")

        longitude = request.form.get("longitude", "")

        accuracy = request.form.get("accuracy", "")


        connection = get_db_connection()


        existing_journey = connection.execute(
            """
            SELECT *
            FROM safety_journeys
            WHERE user_email = ?
            AND status IN ('ACTIVE', 'MISSED CHECK-IN')
            """,
            (
                session["user_email"],
            )
        ).fetchone()


        if existing_journey:

            connection.close()

            return redirect("/active-journey")


        connection.execute(
            """
            INSERT INTO safety_journeys
            (
                user_email,
                user_name,
                destination,
                expected_safe_time,
                latitude,
                longitude,
                accuracy,
                status,
                risk_level
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                session["user_email"],
                session["user_name"],
                destination,
                expected_safe_time,
                latitude,
                longitude,
                accuracy,
                "ACTIVE",
                "NORMAL"
            )
        )


        connection.commit()

        connection.close()


        return redirect("/active-journey")


    return render_template("start_safety.html")


# ---------------- ACTIVE JOURNEY ---------------- #

@app.route("/active-journey")
def active_journey():

    if "user_email" not in session:

        return redirect("/login")


    update_journey_risks()


    connection = get_db_connection()


    journey = connection.execute(
        """
        SELECT *
        FROM safety_journeys
        WHERE user_email = ?
        AND status IN ('ACTIVE', 'MISSED CHECK-IN')
        ORDER BY id DESC
        LIMIT 1
        """,
        (
            session["user_email"],
        )
    ).fetchone()


    connection.close()


    return render_template(
        "active_journey.html",
        journey=journey
    )


# ---------------- I'M SAFE ---------------- #

@app.route("/im-safe", methods=["POST"])
def im_safe():

    if "user_email" not in session:

        return redirect("/login")


    connection = get_db_connection()


    journey = connection.execute(
        """
        SELECT *
        FROM safety_journeys
        WHERE user_email = ?
        AND status IN ('ACTIVE', 'MISSED CHECK-IN')
        ORDER BY id DESC
        LIMIT 1
        """,
        (
            session["user_email"],
        )
    ).fetchone()


    if journey:

        connection.execute(
            """
            UPDATE safety_journeys
            SET status = ?, risk_level = ?
            WHERE id = ?
            """,
            (
                "SAFE",
                "NORMAL",
                journey["id"]
            )
        )


        connection.commit()


    connection.close()


    return redirect("/dashboard")


# ---------------- EMERGENCY SOS ---------------- #

@app.route("/sos", methods=["GET", "POST"])
def sos():

    if "user_email" not in session:

        return redirect("/login")


    if request.method == "POST":

        latitude = request.form.get("latitude", "")

        longitude = request.form.get("longitude", "")

        accuracy = request.form.get("accuracy", "")


        connection = get_db_connection()


        connection.execute(
            """
            INSERT INTO emergency_alerts
            (
                user_email,
                user_name,
                alert_type,
                latitude,
                longitude,
                accuracy,
                risk_level,
                status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                session["user_email"],
                session["user_name"],
                "EMERGENCY SOS",
                latitude,
                longitude,
                accuracy,
                "CRITICAL",
                "WAITING"
            )
        )


        connection.commit()

        connection.close()


        return redirect("/responder")


    return render_template("sos.html")


# ---------------- PROFILE ---------------- #

@app.route("/profile")
def profile():

    if "user_email" not in session:

        return redirect("/login")


    connection = get_db_connection()


    contacts = connection.execute(
        """
        SELECT *
        FROM emergency_contacts
        WHERE user_email = ?
        ORDER BY id DESC
        """,
        (
            session["user_email"],
        )
    ).fetchall()


    connection.close()


    return render_template(
        "profile.html",
        contacts=contacts
    )


# ---------------- ADD CONTACT ---------------- #

@app.route("/add-contact", methods=["POST"])
def add_contact():

    if "user_email" not in session:

        return redirect("/login")


    contact_name = request.form["contact_name"].strip()

    contact_phone = request.form["contact_phone"].strip()


    connection = get_db_connection()


    connection.execute(
        """
        INSERT INTO emergency_contacts
        (
            user_email,
            contact_name,
            contact_phone
        )
        VALUES (?, ?, ?)
        """,
        (
            session["user_email"],
            contact_name,
            contact_phone
        )
    )


    connection.commit()

    connection.close()


    return redirect("/profile")


# ---------------- EDIT CONTACT ---------------- #

@app.route("/edit-contact/<int:contact_id>", methods=["POST"])
def edit_contact(contact_id):

    if "user_email" not in session:

        return redirect("/login")


    contact_name = request.form["contact_name"].strip()

    contact_phone = request.form["contact_phone"].strip()


    connection = get_db_connection()


    connection.execute(
        """
        UPDATE emergency_contacts
        SET contact_name = ?,
            contact_phone = ?
        WHERE id = ?
        AND user_email = ?
        """,
        (
            contact_name,
            contact_phone,
            contact_id,
            session["user_email"]
        )
    )


    connection.commit()

    connection.close()


    return redirect("/profile")


# ---------------- DELETE CONTACT ---------------- #

@app.route("/delete-contact/<int:contact_id>", methods=["POST"])
def delete_contact(contact_id):

    if "user_email" not in session:

        return redirect("/login")


    connection = get_db_connection()


    connection.execute(
        """
        DELETE FROM emergency_contacts
        WHERE id = ?
        AND user_email = ?
        """,
        (
            contact_id,
            session["user_email"]
        )
    )


    connection.commit()

    connection.close()


    return redirect("/profile")


# ---------------- RESPONDER DASHBOARD ---------------- #

@app.route("/responder")
def responder():

    update_journey_risks()


    connection = get_db_connection()


    journeys = connection.execute(
        """
        SELECT *
        FROM safety_journeys
        WHERE status = 'MISSED CHECK-IN'
        ORDER BY
            CASE risk_level
                WHEN 'HIGH' THEN 1
                WHEN 'MEDIUM' THEN 2
                ELSE 3
            END,
            id DESC
        """
    ).fetchall()


    alerts = connection.execute(
        """
        SELECT *
        FROM emergency_alerts
        ORDER BY
            CASE status
                WHEN 'WAITING' THEN 1
                WHEN 'ACCEPTED' THEN 2
                ELSE 3
            END,
            id DESC
        """
    ).fetchall()


    connection.close()


    return render_template(
        "responder.html",
        journeys=journeys,
        alerts=alerts
    )


# ---------------- ACCEPT SAFETY CASE ---------------- #

@app.route(
    "/accept-journey/<int:journey_id>",
    methods=["POST"]
)
def accept_journey(journey_id):

    connection = get_db_connection()


    connection.execute(
        """
        UPDATE safety_journeys
        SET status = ?,
            risk_level = ?
        WHERE id = ?
        """,
        (
            "ACCEPTED",
            "HIGH",
            journey_id
        )
    )


    connection.commit()

    connection.close()


    return redirect("/responder")


# ---------------- ACCEPT SOS CASE ---------------- #

@app.route(
    "/accept-alert/<int:alert_id>",
    methods=["POST"]
)
def accept_alert(alert_id):

    connection = get_db_connection()


    connection.execute(
        """
        UPDATE emergency_alerts
        SET status = ?
        WHERE id = ?
        """,
        (
            "ACCEPTED",
            alert_id
        )
    )


    connection.commit()

    connection.close()


    return redirect("/responder")


# ---------------- LOGOUT ---------------- #

@app.route("/logout")
def logout():

    session.clear()

    return redirect("/login")


# ---------------- RUN ---------------- #

if __name__ == "__main__":

    app.run(debug=True)