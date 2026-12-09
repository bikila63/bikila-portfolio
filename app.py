
import os
import re
from datetime import datetime
from functools import wraps
from urllib.parse import urlparse

from flask import (
    Flask, render_template, request, redirect, url_for, flash,
    session
)
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash

db = SQLAlchemy()
csrf = CSRFProtect()


# =========================================================
# DATABASE MODELS
# =========================================================

class Project(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(140), nullable=False)
    category = db.Column(db.String(80), nullable=False, default="Data Analytics")
    summary = db.Column(db.String(280), nullable=False)
    description = db.Column(db.Text, nullable=False)
    technologies = db.Column(db.String(400), nullable=False, default="")
    image_url = db.Column(db.String(500), nullable=True)
    demo_url = db.Column(db.String(500), nullable=True)
    source_url = db.Column(db.String(500), nullable=True)
    featured = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)


class ContactMessage(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(160), nullable=False)
    subject = db.Column(db.String(160), nullable=False)
    message = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    is_read = db.Column(db.Boolean, default=False, nullable=False)


class Subscriber(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(160), unique=True, nullable=False, index=True)
    subscribed_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        nullable=False
    )


# =========================================================
# APPLICATION FACTORY
# =========================================================

def create_app():
    app = Flask(__name__)

    # Application security
    app.config["SECRET_KEY"] = os.environ.get(
        "SECRET_KEY",
        "dev-only-change-this-secret"
    )

    # Database configuration
    database_url = os.environ.get(
        "DATABASE_URL",
        "sqlite:///portfolio.db"
    )

    if database_url.startswith("postgres://"):
        database_url = database_url.replace(
            "postgres://",
            "postgresql://",
            1
        )

    app.config["SQLALCHEMY_DATABASE_URI"] = database_url
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
        "pool_pre_ping": True
    }

    # Admin configuration
    app.config["ADMIN_USERNAME"] = os.environ.get(
        "ADMIN_USERNAME",
        "admin"
    )

    app.config["ADMIN_PASSWORD_HASH"] = os.environ.get(
        "ADMIN_PASSWORD_HASH",
        ""
    )

    # Upload and session configuration
    app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    app.config["SESSION_COOKIE_SECURE"] = (
        os.environ.get("SESSION_COOKIE_SECURE", "false").lower() == "true"
    )

    os.makedirs(app.instance_path, exist_ok=True)

    db.init_app(app)
    csrf.init_app(app)

    # =====================================================
    # ADMIN ACCESS CONTROL
    # =====================================================

    def admin_required(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if not session.get("is_admin"):
                return redirect(
                    url_for("admin_login", next=request.path)
                )
            return view(*args, **kwargs)

        return wrapped

    # =====================================================
    # HELPER FUNCTIONS
    # =====================================================

    def safe_external_url(value):
        value = (value or "").strip()

        if not value:
            return None

        parsed = urlparse(value)

        if parsed.scheme in ("http", "https") and parsed.netloc:
            return value

        return None

    # =====================================================
    # GLOBAL TEMPLATE VARIABLES
    # =====================================================

    @app.context_processor
    def inject_globals():
        return {
            "current_year": datetime.now().year,

            # Live newsletter subscriber count
            "subscriber_count": Subscriber.query.count(),

            "profile": {
                "name": "Bikila Alemayehu Diba",
                "role": "Data Analyst · BI Developer · Python Developer",
                "email": os.environ.get(
                    "PUBLIC_EMAIL",
                    "alexbikila47cosc@gmail.com"
                ),
                "Phone": os.environ.get(
                    "PUBLIC_Phone",
                    "+251963838171"
                ),
                "linkedin": os.environ.get(
                    "LINKEDIN_URL",
                    "https://www.linkedin.com/"
                ),
                "github": os.environ.get(
                    "GITHUB_URL",
                    "https://github.com/"
                ),
                "location": "Addis Ababa, Ethiopia",
            },
        }

    # =====================================================
    # PUBLIC PAGES
    # =====================================================

    @app.route("/")
    def home():
        projects = (
            Project.query
            .order_by(
                Project.featured.desc(),
                Project.created_at.desc()
            )
            .limit(3)
            .all()
        )

        return render_template(
            "index.html",
            projects=projects
        )

    @app.route("/about")
    def about():
        return render_template("about.html")

    @app.route("/projects")
    def projects():
        all_projects = (
            Project.query
            .order_by(
                Project.featured.desc(),
                Project.created_at.desc()
            )
            .all()
        )

        return render_template(
            "projects.html",
            projects=all_projects
        )

    # =====================================================
    # CONTACT FORM
    # =====================================================

    @app.route("/contact", methods=["GET", "POST"])
    def contact():

        if request.method == "POST":

            # Honeypot field to discourage basic bots
            if request.form.get("website", "").strip():
                flash(
                    "Thank you. Your message has been received.",
                    "success"
                )
                return redirect(url_for("contact"))

            name = request.form.get("name", "").strip()
            email = request.form.get("email", "").strip()
            subject = request.form.get("subject", "").strip()
            message = request.form.get("message", "").strip()

            errors = []

            if not name or len(name) > 100:
                errors.append(
                    "Enter your name (maximum 100 characters)."
                )

            if (
                not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email)
                or len(email) > 160
            ):
                errors.append("Enter a valid email address.")

            if not subject or len(subject) > 160:
                errors.append(
                    "Enter a subject (maximum 160 characters)."
                )

            if len(message) < 10 or len(message) > 5000:
                errors.append(
                    "Your message must be between 10 and 5,000 characters."
                )

            if errors:
                for error in errors:
                    flash(error, "error")

                return render_template(
                    "contact.html",
                    form=request.form
                ), 400

            db.session.add(
                ContactMessage(
                    name=name,
                    email=email,
                    subject=subject,
                    message=message
                )
            )

            db.session.commit()

            flash(
                "Thank you! Your message has been sent.",
                "success"
            )

            return redirect(url_for("contact"))

        return render_template("contact.html", form={})

    # =====================================================
    # NEWSLETTER SUBSCRIPTION
    # =====================================================

    @app.route("/subscribe", methods=["POST"])
    def subscribe():

        email = request.form.get(
            "email",
            ""
        ).strip().lower()

        # Validate email address
        if (
            not email
            or len(email) > 160
            or not re.match(
                r"^[^@\s]+@[^@\s]+\.[^@\s]+$",
                email
            )
        ):
            flash(
                "Please enter a valid email address.",
                "error"
            )

            return redirect(url_for("home") + "#newsletter")

        # Check whether email already exists
        existing_subscriber = Subscriber.query.filter_by(
            email=email
        ).first()

        if existing_subscriber:
            flash(
                "This email address is already subscribed.",
                "error"
            )

            return redirect(url_for("home") + "#newsletter")

        # Save new subscriber
        new_subscriber = Subscriber(email=email)

        try:
            db.session.add(new_subscriber)
            db.session.commit()

            flash(
                "Thank you! You have successfully subscribed.",
                "success"
            )

        except IntegrityError:
            # Handles duplicate submissions arriving at the same time
            db.session.rollback()

            flash(
                "This email address is already subscribed.",
                "error"
            )

        except Exception:
            db.session.rollback()

            app.logger.exception(
                "Newsletter subscription failed."
            )

            flash(
                "Subscription could not be completed. Please try again.",
                "error"
            )

        return redirect(url_for("home") + "#newsletter")

    # =====================================================
    # ADMIN LOGIN
    # =====================================================

    @app.route("/admin/login", methods=["GET", "POST"])
    def admin_login():

        if session.get("is_admin"):
            return redirect(url_for("admin_dashboard"))

        if request.method == "POST":

            username = request.form.get("username", "")
            password = request.form.get("password", "")

            stored_hash = app.config["ADMIN_PASSWORD_HASH"]

            if (
                username == app.config["ADMIN_USERNAME"]
                and stored_hash
                and check_password_hash(stored_hash, password)
            ):
                session.clear()
                session["is_admin"] = True
                session.permanent = True

                flash(
                    "Welcome to your dashboard.",
                    "success"
                )

                return redirect(url_for("admin_dashboard"))

            flash(
                "Invalid username or password. Check your deployment environment settings.",
                "error"
            )

        return render_template("admin_login.html")

    # =====================================================
    # ADMIN LOGOUT
    # =====================================================

    @app.route("/admin/logout", methods=["POST"])
    @admin_required
    def admin_logout():

        session.clear()

        flash(
            "You have been logged out.",
            "success"
        )

        return redirect(url_for("home"))

    # =====================================================
    # ADMIN DASHBOARD
    # =====================================================

    @app.route("/admin")
    @admin_required
    def admin_dashboard():

        project_count = Project.query.count()
        message_count = ContactMessage.query.count()
        unread_count = ContactMessage.query.filter_by(
            is_read=False
        ).count()

        subscriber_count = Subscriber.query.count()

        latest_messages = (
            ContactMessage.query
            .order_by(ContactMessage.created_at.desc())
            .limit(5)
            .all()
        )

        return render_template(
            "admin_dashboard.html",
            project_count=project_count,
            message_count=message_count,
            unread_count=unread_count,
            subscriber_count=subscriber_count,
            latest_messages=latest_messages
        )
    
    # =====================================================
    # ADMIN NEWSLETTER SUBSCRIBERS
    # =====================================================

    @app.route("/admin/subscribers")
    @admin_required
    def admin_subscribers():

        subscribers = (
            Subscriber.query
            .order_by(Subscriber.subscribed_at.desc())
            .all()
        )

        return render_template(
            "admin_subscribers.html",
            subscribers=subscribers,
            subscriber_count=len(subscribers)
        )

    # =====================================================
    # ADMIN PROJECT MANAGEMENT
    # =====================================================

    @app.route("/admin/projects")
    @admin_required
    def admin_projects():

        items = (
            Project.query
            .order_by(Project.created_at.desc())
            .all()
        )

        return render_template(
            "admin_projects.html",
            projects=items
        )

    @app.route("/admin/projects/new", methods=["GET", "POST"])
    @admin_required
    def project_new():

        if request.method == "POST":

            item = project_from_form()

            if item:
                db.session.add(item)
                db.session.commit()

                flash("Project created.", "success")

                return redirect(url_for("admin_projects"))

        return render_template(
            "project_form.html",
            project=None
        )

    @app.route(
        "/admin/projects/<int:project_id>/edit",
        methods=["GET", "POST"]
    )
    @admin_required
    def project_edit(project_id):

        item = db.get_or_404(Project, project_id)

        if request.method == "POST":

            updated = project_from_form(existing=item)

            if updated:
                db.session.commit()

                flash("Project updated.", "success")

                return redirect(url_for("admin_projects"))

        return render_template(
            "project_form.html",
            project=item
        )

    def project_from_form(existing=None):

        title = request.form.get("title", "").strip()
        category = request.form.get("category", "").strip()
        summary = request.form.get("summary", "").strip()
        description = request.form.get("description", "").strip()
        technologies = request.form.get("technologies", "").strip()

        if not title or not summary or not description:
            flash(
                "Title, summary and description are required.",
                "error"
            )
            return None

        if len(title) > 140 or len(summary) > 280:
            flash(
                "Title or summary is too long.",
                "error"
            )
            return None

        item = existing or Project()

        item.title = title
        item.category = category[:80] or "Data Analytics"
        item.summary = summary
        item.description = description
        item.technologies = technologies[:400]

        item.image_url = safe_external_url(
            request.form.get("image_url")
        )

        item.demo_url = safe_external_url(
            request.form.get("demo_url")
        )

        item.source_url = safe_external_url(
            request.form.get("source_url")
        )

        item.featured = request.form.get("featured") == "on"

        return item

    @app.route(
        "/admin/projects/<int:project_id>/delete",
        methods=["POST"]
    )
    @admin_required
    def project_delete(project_id):

        item = db.get_or_404(Project, project_id)

        db.session.delete(item)
        db.session.commit()

        flash("Project deleted.", "success")

        return redirect(url_for("admin_projects"))

    # =====================================================
    # ADMIN CONTACT MESSAGES
    # =====================================================

    @app.route("/admin/messages")
    @admin_required
    def admin_messages():

        messages = (
            ContactMessage.query
            .order_by(ContactMessage.created_at.desc())
            .all()
        )

        return render_template(
            "admin_messages.html",
            messages=messages
        )

    @app.route(
        "/admin/messages/<int:message_id>/read",
        methods=["POST"]
    )
    @admin_required
    def message_read(message_id):

        item = db.get_or_404(
            ContactMessage,
            message_id
        )

        item.is_read = True
        db.session.commit()

        return redirect(url_for("admin_messages"))

    # =====================================================
    # HEALTH CHECK
    # =====================================================

    @app.route("/health")
    def health():
        return {"status": "ok"}, 200

    # =====================================================
    # 404 ERROR HANDLER
    # =====================================================

    @app.errorhandler(404)
    def not_found(error):
        return render_template("404.html"), 404

    # =====================================================
    # CREATE DATABASE TABLES AND DEMO PROJECTS
    # =====================================================

    with app.app_context():

        db.create_all()

        if Project.query.count() == 0:

            demo_projects = [
                Project(
                    title="Customer Data Quality Monitoring",
                    category="Data Quality",
                    summary=(
                        "A demonstration of data quality monitoring, "
                        "exception tracking and operational reporting."
                    ),
                    description=(
                        "A portfolio-safe concept showing how data quality "
                        "checks can be organized into a workflow. Replace "
                        "this with a public description of a project you are "
                        "authorized to share. Do not include real customer "
                        "records or internal banking information."
                    ),
                    technologies=(
                        "Python, Flask, SQL Server, SQL, Bootstrap"
                    ),
                    featured=True,
                ),

                Project(
                    title="Business Intelligence Dashboard",
                    category="Business Intelligence",
                    summary=(
                        "A sample BI solution that turns operational data "
                        "into clear management insights."
                    ),
                    description=(
                        "Describe the business question, data preparation, "
                        "KPIs, dashboard design and measurable outcome. "
                        "Use synthetic or public data and screenshots "
                        "that you have permission to publish."
                    ),
                    technologies=(
                        "Power BI, SQL, Data Modeling, DAX"
                    ),
                    featured=True,
                ),

                Project(
                    title="Predictive Analytics Workflow",
                    category="Machine Learning",
                    summary=(
                        "An end-to-end example of data preparation, "
                        "model training and evaluation."
                    ),
                    description=(
                        "Explain the dataset, feature engineering, "
                        "model selection, evaluation metrics and "
                        "limitations. Add a public repository or demo "
                        "link when available."
                    ),
                    technologies=(
                        "Python, Pandas, Scikit-learn, Jupyter"
                    ),
                    featured=True,
                ),
            ]

            db.session.add_all(demo_projects)
            db.session.commit()

    return app


app = create_app()


if __name__ == "__main__":
    app.run(
        debug=os.environ.get("FLASK_DEBUG") == "1"
    )
