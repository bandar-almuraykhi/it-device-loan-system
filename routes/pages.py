# Import Flask Components
from flask import Blueprint, render_template, session, redirect, url_for

# Create Pages Blueprint
pages_bp = Blueprint("pages", __name__)


# Home Page
@pages_bp.route("/")
def home():
    if "user_id" not in session:
        return redirect(url_for("pages.login_page"))

    if session.get("role") == "IT_OFFICER":
        return redirect(url_for("pages.it_dashboard"))

    return redirect(url_for("pages.department_dashboard"))


# Login Page
@pages_bp.route("/login")
def login_page():
    return render_template("login.html")


# Registration Page
@pages_bp.route("/register")
def register_page():
    return render_template("register.html")


# Department Dashboard
@pages_bp.route("/department")
def department_dashboard():
    if "user_id" not in session:
        return redirect(url_for("pages.login_page"))

    if session.get("role") != "DEPARTMENT_USER":
        return redirect(url_for("pages.home"))

    return render_template("department_dashboard.html")


# IT Officer Dashboard
@pages_bp.route("/it-dashboard")
def it_dashboard():
    if "user_id" not in session:
        return redirect(url_for("pages.login_page"))

    if session.get("role") != "IT_OFFICER":
        return redirect(url_for("pages.home"))

    return render_template("it_dashboard.html")


# Request Details Page
@pages_bp.route("/requests/<int:request_id>")
def request_details_page(request_id):
    if "user_id" not in session:
        return redirect(url_for("pages.login_page"))

    return render_template(
        "request_details.html",
        request_id=request_id
    )

# Reports Page
@pages_bp.route("/reports")
def reports_page():

    # Check User Authentication
    if not session.get("user_id"):
        return redirect(url_for("pages.login_page"))

    # Restrict Access to IT Officers
    if session.get("role") != "IT_OFFICER":
        return redirect(url_for("pages.home"))

    return render_template("reports.html")