import json, os, secrets, uuid
from datetime import date, datetime, timezone
from functools import wraps
from pathlib import Path
from tempfile import gettempdir

import click
from dotenv import load_dotenv
from flask import (Flask, abort, flash, g, jsonify, redirect, render_template, request,
                   send_from_directory, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

import db
from admin import bp as admin_bp
from pricing import estimate, hospital_cost, to_int
from seed import seed

load_dotenv()
ALLOWED = {".pdf": b"%PDF", ".png": b"\x89PNG", ".jpg": b"\xff\xd8\xff", ".jpeg": b"\xff\xd8\xff"}


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")


def _secret_key(instance):
    if os.getenv("SECRET_KEY"):
        return os.environ["SECRET_KEY"]
    path = Path(instance) / "secret_key"
    if not path.exists():
        path.write_text(secrets.token_hex(32))
    return path.read_text()


def create_app(config=None):
    instance_path = str(Path(gettempdir()) / "medyatra") if os.getenv("VERCEL") else None
    app = Flask(__name__, instance_path=instance_path)
    Path(app.instance_path).mkdir(exist_ok=True)
    app.config.update(SQLITE_PATH=str(Path(app.instance_path) / "medyatra.db"), DATABASE_URL=os.getenv("DATABASE_URL", ""),
                      UPLOAD_DIR=str(Path(app.instance_path) / "uploads"), MAX_CONTENT_LENGTH=8 * 1024 * 1024,
                      SESSION_COOKIE_SAMESITE="Lax", SESSION_COOKIE_SECURE=os.getenv("COOKIE_SECURE") == "1")
    app.config.update(config or {})
    app.config["SECRET_KEY"] = app.config.get("SECRET_KEY") or _secret_key(app.instance_path)
    Path(app.config["UPLOAD_DIR"]).mkdir(parents=True, exist_ok=True)
    app.teardown_appcontext(db.close_db)
    with app.app_context():
        db.init_db()
        seed()
    register_hooks(app)
    register_routes(app)
    app.register_blueprint(admin_bp)

    @app.cli.command("create-admin")
    @click.argument("email")
    @click.password_option()
    def create_admin(email, password):
        """Create an administrator (or promote an existing account)."""
        row = db.one("SELECT id FROM users WHERE email=?", (email.lower(),))
        data = dict(role="admin", password_hash=generate_password_hash(password))
        if row:
            db.update("users", row["id"], data)
        else:
            db.insert("users", dict(name="Administrator", email=email.lower(), created_at=now(), **data))
        click.echo(f"Admin ready: {email}")

    return app


def register_hooks(app):
    def csrf_token():
        session.setdefault("csrf", secrets.token_hex(16))
        return session["csrf"]

    @app.before_request
    def prepare():
        g.user = db.one("SELECT * FROM users WHERE id=?", (session["uid"],)) if session.get("uid") else None
        if request.method == "POST":
            sent = request.form.get("csrf", "")
            if not sent or not secrets.compare_digest(sent, session.get("csrf", "")):
                abort(400, "Your form expired. Go back, reload the page and try again.")

    @app.after_request
    def after(resp):
        if request.method == "GET" and resp.status_code == 200 and request.endpoint and \
                request.endpoint not in ("static", "api_estimate", "document") and not request.path.startswith("/admin"):
            db.execute("INSERT INTO page_views (path, day, views) VALUES (?,?,1) ON CONFLICT (path, day) "
                       "DO UPDATE SET views = page_views.views + 1", (request.url_rule.rule, date.today().isoformat()))
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["X-Frame-Options"] = "DENY"
        return resp

    app.jinja_env.globals["csrf_token"] = csrf_token
    app.jinja_env.filters["usd"] = lambda v: f"${v:,.0f}" if v is not None else "-"
    app.jinja_env.filters["pipes"] = lambda v: [x for x in (v or "").split("|") if x]


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not g.user:
            flash("Please sign in or create a free account to continue.", "info")
            return redirect(url_for("login", next=request.full_path))
        return view(*args, **kwargs)
    return wrapped


def safe_next():
    target = request.args.get("next", "")
    ok = target.startswith("/") and not target.startswith("//") and "\\" not in target
    return target if ok else url_for("dashboard")


HOSPITAL_SQL = "SELECT h.*, c.name AS city, c.slug AS city_slug FROM hospitals h JOIN cities c ON c.id=h.city_id"
DOCTOR_SQL = ("SELECT d.*, h.name AS hospital, h.slug AS hospital_slug, c.name AS city, c.slug AS city_slug "
              "FROM doctors d JOIN hospitals h ON h.id=d.hospital_id JOIN cities c ON c.id=h.city_id")


def all_cities():
    return db.query("SELECT * FROM cities ORDER BY name")


def all_treatments():
    return db.query("SELECT * FROM treatments ORDER BY department, name")


def has_dept(hospital, dept):
    return dept in hospital["departments"].split("|")


def departments():
    return sorted({t["department"] for t in all_treatments()})


def register_routes(app):
    @app.route("/")
    def home():
        featured = db.query(HOSPITAL_SQL + " WHERE h.slug IN (?,?,?,?,?,?)", (
            "medanta-gurugram", "apollo-chennai", "kokilaben-mumbai", "narayana-bengaluru", "marengo-cims", "aster-kochi"))
        stories = db.query("SELECT * FROM testimonials WHERE published=1 ORDER BY id DESC LIMIT 3")
        return render_template("home.html", treatments=all_treatments(), cities=all_cities(), featured=featured, stories=stories)

    @app.route("/search")
    def search():
        q = request.args.get("q", "").strip()[:80]
        city = request.args.get("city", "")
        like = f"%{q.lower()}%"
        cf, cp = (" AND c.slug=?", [city]) if city else ("", [])
        hospitals = db.query(HOSPITAL_SQL + " WHERE (lower(h.name) LIKE ? OR lower(h.departments) LIKE ? OR lower(c.name) LIKE ?)" + cf + " ORDER BY h.name", [like, like, like, *cp])
        doctors = db.query(DOCTOR_SQL + " WHERE (lower(d.name) LIKE ? OR lower(d.expertise) LIKE ? OR lower(d.department) LIKE ? OR lower(c.name) LIKE ?)" + cf, [like, like, like, like, *cp])
        treatments = db.query("SELECT * FROM treatments WHERE lower(name) LIKE ? OR lower(department) LIKE ? OR lower(summary) LIKE ?", (like, like, like))
        return render_template("search.html", q=q, hospitals=hospitals, doctors=doctors, treatments=treatments)

    @app.route("/hospitals")
    def hospitals():
        city, dept = request.args.get("city", ""), request.args.get("department", "")
        q = request.args.get("q", "").strip().lower()
        rows = [h for h in db.query(HOSPITAL_SQL + " ORDER BY c.name, h.name")
                if (not city or h["city_slug"] == city) and (not dept or has_dept(h, dept))
                and q in (h["name"] + h["area"]).lower()
                and (not request.args.get("jci") or h["jci"].startswith("Listed"))]
        return render_template("hospitals.html", hospitals=rows, cities=all_cities(), departments=departments())

    @app.route("/hospitals/<slug>")
    def hospital(slug):
        h = db.one(HOSPITAL_SQL + " WHERE h.slug=?", (slug,)) or abort(404)
        costs = []
        for t in all_treatments():
            if has_dept(h, t["department"]):
                low, high, source, own = hospital_cost(h["id"], t)
                costs.append(dict(t=t, low=low, high=high, own=own, source=source))
        reviews = db.query("SELECT r.*, u.name, u.country FROM reviews r JOIN users u ON u.id=r.user_id "
                           "WHERE r.hospital_id=? AND r.approved=1 ORDER BY r.id DESC", (h["id"],))
        can_review = bool(g.user and db.one("SELECT id FROM bookings WHERE user_id=? AND hospital_id=? AND status='Completed'",
                                            (g.user["id"], h["id"])))
        return render_template("hospital.html", h=h, costs=costs, reviews=reviews, can_review=can_review,
                               doctors=db.query(DOCTOR_SQL + " WHERE d.hospital_id=?", (h["id"],)),
                               outcomes=db.query("SELECT * FROM outcomes WHERE hospital_id=?", (h["id"],)))

    @app.route("/hospitals/<slug>/review", methods=["POST"])
    @login_required
    def review(slug):
        h = db.one("SELECT id FROM hospitals WHERE slug=?", (slug,)) or abort(404)
        if not db.one("SELECT id FROM bookings WHERE user_id=? AND hospital_id=? AND status='Completed'", (g.user["id"], h["id"])):
            abort(403)
        rating, body = to_int(request.form.get("rating")), request.form.get("body", "").strip()[:1500]
        if rating not in range(1, 6) or not body:
            flash("Choose a rating and write a few words.", "error")
        elif db.one("SELECT id FROM reviews WHERE user_id=? AND hospital_id=?", (g.user["id"], h["id"])):
            flash("You have already reviewed this hospital.", "info")
        else:
            db.insert("reviews", dict(user_id=g.user["id"], hospital_id=h["id"], rating=rating, body=body, approved=0, created_at=now()))
            flash("Thank you. Your review will appear after moderation.", "success")
        return redirect(url_for("hospital", slug=slug))

    @app.route("/compare")
    def compare():
        ids = [i for i in (to_int(x) for x in request.args.getlist("h")) if i][:4]
        chosen = [h for i in ids if (h := db.one(HOSPITAL_SQL + " WHERE h.id=?", (i,)))]
        t = db.one("SELECT * FROM treatments WHERE id=?", (to_int(request.args.get("treatment"), 0),))
        for h in chosen:
            docs = db.query("SELECT * FROM doctors WHERE hospital_id=?", (h["id"],))
            if t:
                docs = [d for d in docs if d["department"] == t["department"]]
            h["doctors"] = docs
            h["outcomes"] = db.query("SELECT * FROM outcomes WHERE hospital_id=?", (h["id"],))
            h["cost"] = hospital_cost(h["id"], t) if t and has_dept(h, t["department"]) else None
        return render_template("compare.html", hospitals=chosen, treatments=all_treatments(), t=t,
                               all_hospitals=db.query(HOSPITAL_SQL + " ORDER BY h.name"), ids=ids)

    @app.route("/treatments")
    def treatments():
        return render_template("treatments.html", treatments=all_treatments())

    @app.route("/treatments/<slug>")
    def treatment(slug):
        t = db.one("SELECT * FROM treatments WHERE slug=?", (slug,)) or abort(404)
        faqs = [f.split("::", 1) for f in t["faqs"].splitlines() if "::" in f]
        hs = [h for h in db.query(HOSPITAL_SQL + " ORDER BY c.name") if has_dept(h, t["department"])]
        return render_template("treatment.html", t=t, faqs=faqs, hospitals=hs,
                               doctors=db.query(DOCTOR_SQL + " WHERE d.department=?", (t["department"],)))

    @app.route("/doctors")
    def doctors():
        a = request.args
        q = a.get("q", "").strip().lower()
        rows = [d for d in db.query(DOCTOR_SQL + " ORDER BY d.name")
                if (not a.get("department") or d["department"] == a["department"])
                and (not a.get("city") or d["city_slug"] == a["city"])
                and (not to_int(a.get("experience")) or (d["experience_years"] or 0) >= to_int(a.get("experience")))
                and a.get("language", "").strip().lower() in d["languages"].lower()
                and q in " ".join((d["name"], d["expertise"], d["qualifications"], d["hospital"])).lower()]
        return render_template("doctors.html", doctors=rows, cities=all_cities(), departments=departments())

    @app.route("/doctors/<slug>")
    def doctor(slug):
        d = db.one(DOCTOR_SQL + " WHERE d.slug=?", (slug,)) or abort(404)
        return render_template("doctor.html", d=d)

    @app.route("/consult", methods=["GET", "POST"])
    @login_required
    def consult():
        source = request.form if request.method == "POST" else request.args
        d = db.one(DOCTOR_SQL + " WHERE d.id=?", (to_int(source.get("doctor"), 0),))
        if request.method == "POST":
            notes = request.form.get("notes", "").strip()[:3000]
            if not notes:
                flash("Tell us briefly about your condition.", "error")
            else:
                ref = "AY-" + secrets.token_hex(4).upper()
                bid = db.insert("bookings", dict(ref=ref, user_id=g.user["id"], kind="Consultation", notes=notes,
                                                 doctor_id=d["id"] if d else None, hospital_id=d["hospital_id"] if d else None,
                                                 travel_date=request.form.get("travel_date", "")[:10], created_at=now()))
                flash(f"Consultation request {ref} submitted.", "success")
                return redirect(url_for("booking", booking_id=bid))
        return render_template("consult.html", d=d)

    @app.route("/plan-trip")
    def plan_trip():
        a = request.args
        cities = all_cities()
        hs = db.query(HOSPITAL_SQL + " ORDER BY c.name, h.name")
        options = db.query("SELECT * FROM options WHERE active=1 ORDER BY id")
        return render_template("builder.html", treatments=all_treatments(), cities=cities, hospitals=hs,
                               doctors=db.query(DOCTOR_SQL), options=options, a=a, e=estimate(a))

    @app.route("/api/estimate")
    def api_estimate():
        e = estimate(request.args)
        return render_template("_summary.html", e=e)

    @app.route("/book", methods=["POST"])
    @login_required
    def book():
        e = estimate(request.form)
        if not e or not e["hospital"]:
            flash("Choose a treatment and a hospital that offers it before submitting.", "error")
            return redirect(url_for("plan_trip", treatment=request.form.get("treatment")))
        d = db.one("SELECT id FROM doctors WHERE id=? AND hospital_id=?", (to_int(request.form.get("doctor"), 0), e["hospital"]["id"]))
        ref = "AY-" + secrets.token_hex(4).upper()
        bid = db.insert("bookings", dict(
            ref=ref, user_id=g.user["id"], kind="Package", treatment_id=e["treatment"]["id"], hospital_id=e["hospital"]["id"],
            doctor_id=d["id"] if d else None, travel_date=e["travel_date"], companions=e["companions"],
            notes=request.form.get("notes", "").strip()[:3000], breakdown=json.dumps(e["lines"]),
            total_low=e["low"], total_high=e["high"], created_at=now()))
        flash(f"Request {ref} submitted. This is an enquiry, not a confirmed booking, and nothing has been charged.", "success")
        return redirect(url_for("booking", booking_id=bid))

    @app.route("/book", methods=["GET"])
    def book_resume():
        return redirect(url_for("plan_trip"))

    @app.route("/planner")
    def planner():
        a, plans = request.args, []
        t = db.one("SELECT * FROM treatments WHERE id=?", (to_int(a.get("treatment"), 0),))
        if t:
            city = a.get("city", "")
            hs = [h for h in db.query(HOSPITAL_SQL + " ORDER BY h.name")
                  if has_dept(h, t["department"]) and (not city or h["city_slug"] == city)]
            hs.sort(key=lambda h: (not h["jci"].startswith("Listed in two"), hospital_cost(h["id"], t)[0]))
            opts = db.query("SELECT * FROM options WHERE active=1")
            code = {o["code"]: str(o["id"]) for o in opts}
            tiers = [("Essential", "budget", ["diagnostics", "pickup", "coordinator"]),
                     ("Comfort", a.get("hotel") or "standard", ["diagnostics", "pickup", "local", "followup", "coordinator"]),
                     ("Premium", "premium", ["diagnostics", "pickup", "local", "followup", "airport", "interpreter", "food", "coordinator"])]
            from werkzeug.datastructures import MultiDict
            budget = to_int(a.get("budget"))
            for i, (name, hotel, extras) in enumerate(tiers):
                if not hs:
                    break
                h = hs[i % len(hs)]
                params = MultiDict([("treatment", t["id"]), ("hospital", h["id"]), ("city", h["city_slug"]), ("hotel", hotel),
                                    ("country", a.get("country", "")), ("companions", a.get("companions", "0")),
                                    ("travel_date", a.get("travel_date", "")), ("notes", a.get("notes", ""))]
                                   + [("extra", code[c]) for c in extras if c in code])
                params = MultiDict([(k, str(v)) for k, v in params.items(multi=True)])
                e = estimate(params)
                fit = None if not budget else ("Within budget" if e["high"] <= budget else "Tight" if e["low"] <= budget else "Above budget")
                plans.append(dict(name=name, e=e, fit=fit, link=url_for("plan_trip", **params.to_dict(flat=False))))
        return render_template("planner.html", treatments=all_treatments(), cities=all_cities(), a=a, t=t, plans=plans,
                               flights=db.query("SELECT * FROM options WHERE category='flight' AND active=1 ORDER BY id"))

    @app.route("/assistance")
    def assistance():
        return render_template("assistance.html")

    @app.route("/register", methods=["GET", "POST"])
    def register():
        if request.method == "POST":
            f = request.form
            email = f.get("email", "").strip().lower()
            if not f.get("name", "").strip() or "@" not in email or len(f.get("password", "")) < 8:
                flash("Enter your name, a valid email and a password of at least 8 characters.", "error")
            elif db.one("SELECT id FROM users WHERE email=?", (email,)):
                flash("That email is already registered. Please sign in.", "error")
            else:
                uid = db.insert("users", dict(name=f["name"].strip()[:80], email=email[:120], country=f.get("country", "")[:60],
                                              password_hash=generate_password_hash(f["password"]), created_at=now()))
                session.clear()
                session["uid"] = uid
                return redirect(safe_next())
        return render_template("auth.html", mode="register")

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            u = db.one("SELECT * FROM users WHERE email=?", (request.form.get("email", "").strip().lower(),))
            if u and check_password_hash(u["password_hash"], request.form.get("password", "")):
                session.clear()
                session["uid"] = u["id"]
                return redirect(safe_next())
            flash("Email or password is incorrect.", "error")
        return render_template("auth.html", mode="login")

    @app.route("/logout", methods=["POST"])
    def logout():
        session.clear()
        return redirect(url_for("home"))

    @app.route("/dashboard")
    @login_required
    def dashboard():
        rows = db.query("SELECT b.*, t.name AS treatment, h.name AS hospital FROM bookings b "
                        "LEFT JOIN treatments t ON t.id=b.treatment_id LEFT JOIN hospitals h ON h.id=b.hospital_id "
                        "WHERE b.user_id=? ORDER BY b.id DESC", (g.user["id"],))
        docs = db.query("SELECT * FROM documents WHERE user_id=? ORDER BY id DESC", (g.user["id"],))
        return render_template("dashboard.html", bookings=rows, documents=docs)

    @app.route("/dashboard/profile", methods=["POST"])
    @login_required
    def profile():
        f = request.form
        db.update("users", g.user["id"], dict(name=f.get("name", "").strip()[:80] or g.user["name"],
                  country=f.get("country", "")[:60], phone=f.get("phone", "")[:30], language=f.get("language", "")[:40]))
        flash("Profile saved.", "success")
        return redirect(url_for("dashboard"))

    @app.route("/dashboard/documents", methods=["POST"])
    @login_required
    def upload():
        file = request.files.get("file")
        name = secure_filename(file.filename) if file and file.filename else ""
        ext = Path(name).suffix.lower()
        if ext not in ALLOWED or not file.stream.read(4).startswith(ALLOWED[ext]):
            flash("Upload a PDF, JPG or PNG file (up to 8 MB).", "error")
        else:
            file.stream.seek(0)
            stored = uuid.uuid4().hex + ext
            file.save(Path(app.config["UPLOAD_DIR"]) / stored)
            db.insert("documents", dict(user_id=g.user["id"], filename=name[:150], stored=stored, created_at=now()))
            flash("Report uploaded.", "success")
        return redirect(url_for("dashboard"))

    @app.route("/documents/<int:doc_id>")
    @login_required
    def document(doc_id):
        d = db.one("SELECT * FROM documents WHERE id=?", (doc_id,))
        if not d or (d["user_id"] != g.user["id"] and g.user["role"] != "admin"):
            abort(404)
        return send_from_directory(app.config["UPLOAD_DIR"], d["stored"], as_attachment=True, download_name=d["filename"])

    @app.route("/documents/<int:doc_id>/delete", methods=["POST"])
    @login_required
    def delete_document(doc_id):
        d = db.one("SELECT * FROM documents WHERE id=? AND user_id=?", (doc_id, g.user["id"])) or abort(404)
        (Path(app.config["UPLOAD_DIR"]) / d["stored"]).unlink(missing_ok=True)
        db.execute("DELETE FROM documents WHERE id=?", (doc_id,))
        return redirect(url_for("dashboard"))

    @app.route("/bookings/<int:booking_id>", methods=["GET", "POST"])
    @login_required
    def booking(booking_id):
        b = db.one("SELECT b.*, t.name AS treatment, h.name AS hospital, d.name AS doctor, u.name AS patient, u.email, u.country "
                   "FROM bookings b JOIN users u ON u.id=b.user_id LEFT JOIN treatments t ON t.id=b.treatment_id "
                   "LEFT JOIN hospitals h ON h.id=b.hospital_id LEFT JOIN doctors d ON d.id=b.doctor_id WHERE b.id=?", (booking_id,))
        is_admin = g.user["role"] == "admin"
        if not b or (b["user_id"] != g.user["id"] and not is_admin):
            abort(404)
        if request.method == "POST":
            body = request.form.get("body", "").strip()[:2000]
            if body:
                db.insert("messages", dict(booking_id=booking_id, sender="Coordinator" if is_admin else "Patient", body=body, created_at=now()))
            if "flight_details" in request.form:
                db.update("bookings", booking_id, dict(flight_details=request.form["flight_details"].strip()[:300]))
            if is_admin and "status" in request.form:
                status = request.form["status"]
                if status in STAGES + ["Cancelled"]:
                    db.update("bookings", booking_id, dict(status=status, coordinator=request.form.get("coordinator", "")[:80],
                                                           appointment=request.form.get("appointment", "")[:120]))
            return redirect(url_for("booking", booking_id=booking_id))
        return render_template("booking.html", b=b, stages=STAGES, is_admin=is_admin,
                               lines=json.loads(b["breakdown"] or "[]"),
                               messages=db.query("SELECT * FROM messages WHERE booking_id=? ORDER BY id", (booking_id,)),
                               documents=db.query("SELECT * FROM documents WHERE user_id=?", (b["user_id"],)))

    @app.errorhandler(400)
    @app.errorhandler(403)
    @app.errorhandler(404)
    @app.errorhandler(413)
    def oops(err):
        return render_template("error.html", err=err), err.code


STAGES = ["Submitted", "Under review", "Estimate sent", "Confirmed", "Visa and travel", "In treatment", "Recovery", "Completed"]

if __name__ == "__main__":
    create_app().run(debug=os.getenv("FLASK_DEBUG") == "1")
