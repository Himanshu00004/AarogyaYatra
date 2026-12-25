"""All package arithmetic lives here, so the browser and the saved booking always agree."""
from datetime import date
from math import ceil
import db

MAX_COMPANIONS = 4


def to_int(value, default=None):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def hospital_cost(hospital_id, treatment):
    row = db.one("SELECT * FROM hospital_prices WHERE hospital_id=? AND treatment_id=?", (hospital_id, treatment["id"]))
    if row:
        return row["cost_low"], row["cost_high"], row["source"], True
    return treatment["cost_low"], treatment["cost_high"], "India-wide planning estimate; this hospital has not quoted", False


def estimate(args):
    """args: a werkzeug MultiDict (query string or form). Returns None until a treatment is chosen."""
    t = db.one("SELECT * FROM treatments WHERE id=?", (to_int(args.get("treatment"), 0),))
    if not t:
        return None
    companions = min(max(to_int(args.get("companions"), 0), 0), MAX_COMPANIONS)
    people = 1 + companions
    stay = min(max(to_int(args.get("stay_days"), t["stay_days"]), max(t["hospital_days"], 1)), 365)
    h = db.one("SELECT h.*, c.name AS city FROM hospitals h JOIN cities c ON c.id=h.city_id WHERE h.id=?",
               (to_int(args.get("hospital"), 0),))
    # A hospital that does not list the department cannot be priced for it.
    if h and t["department"] not in h["departments"].split("|"):
        h = None
    lines, warnings = [], []

    def add(group, label, low, high=None, detail=""):
        lines.append(dict(group=group, label=label, low=round(low), high=round(low if high is None else high), detail=detail))

    low, high, source = t["cost_low"], t["cost_high"], "India-wide planning estimate"
    if h:
        low, high, source, _ = hospital_cost(h["id"], t)
    add("Medical", t["name"] + (f" at {h['name']}" if h else ""), low, high, source)

    opts = {o["id"]: o for o in db.query("SELECT * FROM options WHERE active=1")}
    chosen = []
    flight = next((o for o in opts.values() if o["category"] == "flight" and o["code"] == args.get("country")), None)
    if flight:
        total = flight["price"] * people
        add("Travel", f"Return flights from {flight['name']}", total * .8, total * 1.3, f"{people} x about ${flight['price']}; check live fares")
    hotel = next((o for o in opts.values() if o["category"] == "hotel" and o["code"] == args.get("hotel")), None)
    if hotel:
        # A lone patient needs no room while admitted; companions need one for the whole stay.
        nights = stay if companions else max(stay - t["hospital_days"], 0)
        rooms = ceil(people / 2)  # two people share a room
        add("Stay", hotel["name"], hotel["price"] * nights * rooms, None, f"{nights} nights x {rooms} room(s) x ${hotel['price']}")
    for raw in args.getlist("extra"):
        o = opts.get(to_int(raw, 0))
        if o and o["category"] in ("transport", "service", "sightseeing") and o["id"] not in chosen:
            chosen.append(o["id"])
            qty = {"once": 1, "per_day": stay, "per_person": people, "per_person_day": people * stay}.get(o["unit"], 1)
            group = {"transport": "Transport", "service": "Services", "sightseeing": "Tourism"}[o["category"]]
            add(group, o["name"], o["price"] * qty, None, f"{qty} x ${o['price']}" if qty > 1 else "")

    travel_date = args.get("travel_date", "")
    if travel_date:
        try:
            if date.fromisoformat(travel_date) < date.today():
                warnings.append("Your travel date is in the past.")
        except ValueError:
            travel_date = ""
    if args.get("country") == "Bangladesh":
        warnings.append("Bangladeshi nationals apply through IVAC, where appointment slots have been limited. Book flights only after your visa is issued.")
    order = ["Medical", "Travel", "Stay", "Transport", "Services", "Tourism"]
    lines.sort(key=lambda x: order.index(x["group"]))
    return dict(treatment=t, hospital=h, lines=lines, warnings=warnings, companions=companions, stay_days=stay,
                travel_date=travel_date, low=sum(x["low"] for x in lines), high=sum(x["high"] for x in lines))
