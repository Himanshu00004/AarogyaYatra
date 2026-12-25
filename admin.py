"""One generic create/edit/delete screen driven by the RESOURCES table below."""
from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

import db

bp = Blueprint("admin", __name__, url_prefix="/admin")


def ref(table):
    return ("ref", table)


# field: (column, type, required)
def F(col, kind="text", req=False):
    return (col, kind, req)


RESOURCES = {
 "hospitals": [F("name",req=True),F("slug","slug",True),F("city_id",ref("cities"),True),F("area"),F("website","url"),F("jci"),F("nabh"),F("departments","list"),F("facilities","list"),F("intl_services","long"),F("summary","long"),F("image_url","url")],
 "doctors": [F("name",req=True),F("slug","slug",True),F("hospital_id",ref("hospitals"),True),F("department",req=True),F("title"),F("qualifications"),F("experience_years","int"),F("experience_note"),F("languages"),F("expertise","list"),F("source_url","url",True)],
 "treatments": [F("name",req=True),F("slug","slug",True),F("department",req=True),F("summary","long"),F("when_needed","long"),F("options_text","list"),F("faqs","long"),F("hospital_days","int",True),F("stay_days","int",True),F("recovery"),F("cost_low","int",True),F("cost_high","int",True),F("cost_source",req=True),F("cost_url","url"),F("us_cost","int"),F("th_cost","int"),F("tr_cost","int"),F("sg_cost","int")],
 "hospital_prices": [F("hospital_id",ref("hospitals"),True),F("treatment_id",ref("treatments"),True),F("cost_low","int",True),F("cost_high","int",True),F("source",req=True),F("source_url","url")],
 "outcomes": [F("hospital_id",ref("hospitals"),True),F("metric",req=True),F("result",req=True),F("period",req=True),F("source_url","url",True)],
 "options": [F("category",("choice",["flight","hotel","transport","service","sightseeing"]),True),F("code"),F("name",req=True),F("unit",("choice",["once","per_day","per_night","per_person","per_person_day"]),True),F("price","int",True),F("note"),F("active","bool")],
 "cities": [F("name",req=True),F("slug","slug",True),F("summary","long"),F("sights","list")],
 "testimonials": [F("title",req=True),F("story","long",True),F("country"),F("consent_record",req=True),F("published","bool")],
}
LABELS = {"hospital_prices": "Treatment costs", "options": "Hotels, transport, flights and services", "outcomes": "Clinical outcomes"}


@bp.before_request
def guard():
    if not g.user or g.user["role"] != "admin":
        abort(403)


@bp.app_context_processor
def helpers():
    return dict(resource_labels={r: LABELS.get(r, r.title()) for r in RESOURCES})


@bp.route("/")
def index():
    counts = {t: db.one(f"SELECT COUNT(*) AS n FROM {t}")["n"] for t in ("users", "bookings", "hospitals", "doctors", "documents")}
    return render_template("admin/index.html", counts=counts,
        bookings=db.query("SELECT b.*, u.name AS patient, t.name AS treatment FROM bookings b JOIN users u ON u.id=b.user_id LEFT JOIN treatments t ON t.id=b.treatment_id ORDER BY b.id DESC LIMIT 100"),
        users=db.query("SELECT name,email,country,role,created_at FROM users ORDER BY id DESC LIMIT 100"),
        reviews=db.query("SELECT r.*, u.name, h.name AS hospital FROM reviews r JOIN users u ON u.id=r.user_id JOIN hospitals h ON h.id=r.hospital_id ORDER BY r.approved, r.id DESC"),
        views=db.query("SELECT path, SUM(views) AS n FROM page_views GROUP BY path ORDER BY n DESC LIMIT 10"),
        demand=db.query("SELECT t.name, COUNT(*) AS n FROM bookings b JOIN treatments t ON t.id=b.treatment_id GROUP BY t.name ORDER BY n DESC LIMIT 8"))


@bp.route("/reviews/<int:row_id>/<action>", methods=["POST"])
def moderate(row_id, action):
    if action == "approve":
        db.update("reviews", row_id, dict(approved=1))
    elif action == "delete":
        db.execute("DELETE FROM reviews WHERE id=?", (row_id,))
    return redirect(url_for("admin.index"))


def label_of(row):
    return row.get("name") or row.get("title") or row.get("metric") or f"#{row['id']}"


@bp.route("/<resource>")
def listing(resource):
    fields = RESOURCES.get(resource) or abort(404)
    rows = db.query(f"SELECT * FROM {resource} ORDER BY id")
    names = {col: {r["id"]: r["name"] for r in db.query(f"SELECT id,name FROM {kind[1]}")}
             for col, kind, _ in fields if isinstance(kind, tuple) and kind[0] == "ref"}
    for row in rows:
        row["_label"] = " / ".join(str(names[c].get(row[c])) for c in names) if resource == "hospital_prices" else label_of(row)
    return render_template("admin/list.html", resource=resource, rows=rows)


def parse(fields, form):
    data, errors = {}, []
    for col, kind, required in fields:
        raw = form.get(col, "").strip()
        if kind == "bool":
            data[col] = 1 if raw else 0
            continue
        if required and not raw:
            errors.append(f"{col} is required")
        if kind == "int" or (isinstance(kind, tuple) and kind[0] == "ref"):
            if raw and not raw.isdigit():
                errors.append(f"{col} must be a whole number")
            data[col] = int(raw) if raw.isdigit() else None
        else:
            if raw and kind == "url" and not raw.startswith(("https://", "http://")):
                errors.append(f"{col} must start with http:// or https://")
            if raw and kind == "slug" and not all(c.isalnum() or c == "-" for c in raw):
                errors.append(f"{col} may use letters, numbers and hyphens only")
            if isinstance(kind, tuple) and kind[0] == "choice" and raw not in kind[1]:
                errors.append(f"{col} is not a valid choice")
            data[col] = raw
    if data.get("cost_low") and data.get("cost_high") and data["cost_low"] > data["cost_high"]:
        errors.append("cost_low cannot exceed cost_high")
    return data, errors


@bp.route("/<resource>/new", methods=["GET", "POST"])
@bp.route("/<resource>/<int:row_id>", methods=["GET", "POST"])
def edit(resource, row_id=None):
    fields = RESOURCES.get(resource) or abort(404)
    row = db.one(f"SELECT * FROM {resource} WHERE id=?", (row_id,)) if row_id else {}
    if row is None:
        abort(404)
    if request.method == "POST":
        data, errors = parse(fields, request.form)
        if not errors:
            try:
                db.update(resource, row_id, data) if row_id else db.insert(resource, data)
                flash("Saved.", "success")
                return redirect(url_for("admin.listing", resource=resource))
            except Exception as exc:  # duplicate slug, missing reference, etc.
                db.get_db().rollback()
                errors = [f"Could not save: {exc}"]
        for e in errors:
            flash(e, "error")
        row = {**row, **data}
    refs = {col: db.query(f"SELECT id,name FROM {kind[1]} ORDER BY name")
            for col, kind, _ in fields if isinstance(kind, tuple) and kind[0] == "ref"}
    return render_template("admin/edit.html", resource=resource, fields=fields, row=row, row_id=row_id, refs=refs)


@bp.route("/<resource>/<int:row_id>/delete", methods=["POST"])
def delete(resource, row_id):
    if resource not in RESOURCES:
        abort(404)
    try:
        db.execute(f"DELETE FROM {resource} WHERE id=?", (row_id,))
        flash("Deleted.", "success")
    except Exception:
        db.get_db().rollback()
        flash("Cannot delete: other records still depend on it.", "error")
    return redirect(url_for("admin.listing", resource=resource))
