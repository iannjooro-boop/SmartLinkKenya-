import os
from datetime import datetime
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash, session, abort
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-this-before-deployment")
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL", "sqlite:///smart_link_kenya.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = os.environ.get("HTTPS_ONLY", "0") == "1"
db = SQLAlchemy(app)
csrf = CSRFProtect(app)

class Member(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(160), unique=True, nullable=False, index=True)
    country = db.Column(db.String(80), default="Kenya")
    department = db.Column(db.String(40), nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), default="member", nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Record(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    member_id = db.Column(db.Integer, db.ForeignKey("member.id"), nullable=False)
    category = db.Column(db.String(40), nullable=False)
    title = db.Column(db.String(160), nullable=False)
    details = db.Column(db.Text, default="")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    member = db.relationship("Member", backref="records")

class Partnership(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    organisation = db.Column(db.String(160), nullable=False)
    contact_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(160), nullable=False)
    country = db.Column(db.String(80), default="")
    proposal = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

def login_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if "member_id" not in session:
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapped

def admin_required(fn):
    @wraps(fn)
    @login_required
    def wrapped(*args, **kwargs):
        member = db.session.get(Member, session["member_id"])
        if not member or member.role != "admin":
            abort(403)
        return fn(*args, **kwargs)
    return wrapped

@app.context_processor
def inject_user():
    user = db.session.get(Member, session["member_id"]) if session.get("member_id") else None
    return {"current_user": user}

@app.route("/")
def home():
    return render_template("home.html", member_count=Member.query.count(),
                           partner_count=Partnership.query.count())

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        country = request.form.get("country", "Kenya").strip()
        department = request.form.get("department", "")
        password = request.form.get("password", "")
        if not name or not email or department not in ["Finance & Savings", "Social Enterprise", "Investments", "Sports & Athletics"] or len(password) < 10:
            flash("Complete all fields. Passwords must be at least 10 characters.", "error")
            return render_template("register.html")
        if Member.query.filter_by(email=email).first():
            flash("An account with that email already exists.", "error")
            return render_template("register.html")
        member = Member(full_name=name, email=email, country=country, department=department,
                        password_hash=generate_password_hash(password))
        db.session.add(member); db.session.commit()
        session["member_id"] = member.id
        flash("Welcome to Smart Link Kenya. Your profile has been created.", "success")
        return redirect(url_for("dashboard"))
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        member = Member.query.filter_by(email=email).first()
        if member and check_password_hash(member.password_hash, password):
            session.clear(); session["member_id"] = member.id
            return redirect(url_for("admin" if member.role == "admin" else "dashboard"))
        flash("Email or password was not recognised.", "error")
    return render_template("login.html")

@app.route("/logout", methods=["POST"])
@login_required
def logout():
    session.clear()
    return redirect(url_for("home"))

@app.route("/dashboard")
@login_required
def dashboard():
    member = db.session.get(Member, session["member_id"])
    records = Record.query.filter_by(member_id=member.id).order_by(Record.created_at.desc()).all()
    return render_template("dashboard.html", member=member, records=records)

@app.route("/records", methods=["POST"])
@login_required
def add_record():
    title = request.form.get("title", "").strip()
    details = request.form.get("details", "").strip()
    category = request.form.get("category", "")
    if category not in ["Finance & Savings", "Social Enterprise", "Investments", "Sports & Athletics"] or not title:
        flash("Please provide a title and select a valid department.", "error")
    else:
        db.session.add(Record(member_id=session["member_id"], category=category, title=title, details=details))
        db.session.commit()
        flash("Record saved to your account.", "success")
    return redirect(url_for("dashboard"))

@app.route("/partner", methods=["GET", "POST"])
def partner():
    if request.method == "POST":
        fields = [request.form.get(k, "").strip() for k in ["organisation", "contact_name", "email", "country", "proposal"]]
        if not all(fields[i] for i in [0,1,2,4]):
            flash("Please complete the required fields.", "error")
        else:
            db.session.add(Partnership(organisation=fields[0], contact_name=fields[1],
                         email=fields[2], country=fields[3], proposal=fields[4]))
            db.session.commit()
            flash("Thank you. Your partnership enquiry has been received.", "success")
            return redirect(url_for("partner"))
    return render_template("partner.html")

@app.route("/admin")
@admin_required
def admin():
    members = Member.query.order_by(Member.created_at.desc()).all()
    records = Record.query.order_by(Record.created_at.desc()).limit(100).all()
    partnerships = Partnership.query.order_by(Partnership.created_at.desc()).all()
    return render_template("admin.html", members=members, records=records, partnerships=partnerships)

@app.cli.command("create-admin")
def create_admin():
    """Create the first administrator using ADMIN_NAME, ADMIN_EMAIL and ADMIN_PASSWORD."""
    name = os.environ.get("ADMIN_NAME", "Portal Administrator")
    email = os.environ.get("ADMIN_EMAIL")
    password = os.environ.get("ADMIN_PASSWORD")
    if not email or not password or len(password) < 12:
        raise SystemExit("Set ADMIN_EMAIL and ADMIN_PASSWORD (at least 12 characters).")
    if Member.query.filter_by(email=email.lower()).first():
        raise SystemExit("That admin email already exists.")
    admin_user = Member(full_name=name, email=email.lower(), department="Finance & Savings",
                        password_hash=generate_password_hash(password), role="admin")
    db.session.add(admin_user); db.session.commit()
    print("Administrator account created.")

with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(debug=False)
