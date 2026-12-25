import io, json, re, sys, tempfile, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from werkzeug.security import generate_password_hash
from app import create_app
import db


class AppTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.app = create_app(dict(TESTING=True, DATABASE_URL="", SECRET_KEY="test",
                                   SQLITE_PATH=f"{self.tmp.name}/t.db", UPLOAD_DIR=f"{self.tmp.name}/up"))
        self.c = self.app.test_client()

    def tearDown(self):
        self.tmp.cleanup()

    def q(self, sql, params=()):
        with self.app.app_context():
            return db.query(sql, params)

    def ident(self, table, slug):
        return self.q(f"SELECT id FROM {table} WHERE slug=?", (slug,))[0]["id"]

    def csrf(self, client):
        client.get("/login")
        with client.session_transaction() as s:
            return s["csrf"]

    def post(self, client, url, data=None, **kw):
        return client.post(url, data={**(data or {}), "csrf": self.csrf(client)}, **kw)

    def register(self, client, email):
        return self.post(client, "/register", dict(name="Amina Test", email=email, password="password123", country="Kenya"))

    def knee(self, **extra):
        return dict(treatment=self.ident("treatments", "knee-replacement"), hospital=self.ident("hospitals", "max-saket"),
                    country="Kenya", hotel="standard", companions="1", **extra)

    def test_every_public_page_loads(self):
        urls = ["/", "/hospitals", "/doctors", "/treatments", "/compare", "/planner", "/plan-trip", "/assistance",
                "/search?q=knee", "/login", "/register", "/api/estimate"]
        for table, prefix in (("hospitals", "/hospitals/"), ("treatments", "/treatments/"), ("doctors", "/doctors/")):
            urls += [prefix + r["slug"] for r in self.q(f"SELECT slug FROM {table}")]
        for url in urls:
            self.assertEqual(self.c.get(url).status_code, 200, url)
        self.assertEqual(self.c.get("/hospitals/nope").status_code, 404)

    def test_package_arithmetic(self):
        # surgery 4800-7680; flights 2x700 (-20%/+30%); 18 nights x $60 x 1 room
        html = self.c.get("/api/estimate", query_string=self.knee()).get_data(as_text=True)
        low, high = 4800 + 1120 + 1080, 7680 + 1820 + 1080
        self.assertIn(f"${low:,} - ${high:,}", html)

    def test_wrong_department_hospital_is_not_priced_or_bookable(self):
        self.register(self.c, "a@example.com")
        data = self.knee()
        data["hospital"] = self.ident("hospitals", "asian-heart-mumbai")
        self.post(self.c, "/book", data)
        self.assertEqual(self.q("SELECT * FROM bookings"), [])

    def test_planner_gives_three_options(self):
        html = self.c.get("/planner", query_string=dict(treatment=self.ident("treatments", "knee-replacement"),
                          country="Kenya", companions=1, budget=12000)).get_data(as_text=True)
        self.assertEqual(html.count("Customise this"), 3)

    def test_booking_journey_and_privacy(self):
        self.assertEqual(self.post(self.c, "/book", self.knee()).status_code, 302)
        self.assertEqual(self.q("SELECT * FROM bookings"), [], "guests cannot book")
        self.register(self.c, "a@example.com")
        res = self.post(self.c, "/book", self.knee(), follow_redirects=True)
        self.assertIn("nothing has been charged", res.get_data(as_text=True))
        b = self.q("SELECT * FROM bookings")[0]
        self.assertEqual(b["total_low"], sum(x["low"] for x in json.loads(b["breakdown"])))
        self.post(self.c, "/dashboard/documents", dict(file=(io.BytesIO(b"%PDF-1.4 x"), "report.pdf")),
                  content_type="multipart/form-data")
        self.post(self.c, "/dashboard/documents", dict(file=(io.BytesIO(b"<html>"), "fake.pdf")),
                  content_type="multipart/form-data")
        docs = self.q("SELECT * FROM documents")
        self.assertEqual(len(docs), 1, "fake PDF rejected")
        with self.c.get(f"/documents/{docs[0]['id']}") as r:
            self.assertEqual(r.status_code, 200)
        other = self.app.test_client()
        self.register(other, "b@example.com")
        self.assertEqual(other.get(f"/documents/{docs[0]['id']}").status_code, 404)
        self.assertEqual(other.get(f"/bookings/{b['id']}").status_code, 404)
        self.assertEqual(other.get("/admin/").status_code, 403)
        self.assertEqual(self.post(other, "/hospitals/max-saket/review", dict(rating=5, body="x")).status_code, 403)
        # a patient cannot change their own status
        self.post(self.c, f"/bookings/{b['id']}", dict(status="Completed"))
        self.assertEqual(self.q("SELECT status FROM bookings")[0]["status"], "Submitted")

    def test_admin_crud_review_flow(self):
        with self.app.app_context():
            db.insert("users", dict(name="Admin", email="admin@example.com", role="admin",
                                    password_hash=generate_password_hash("password123"), created_at="x"))
        patient, admin = self.app.test_client(), self.app.test_client()
        self.register(patient, "a@example.com")
        self.post(patient, "/book", self.knee())
        self.post(admin, "/login", dict(email="admin@example.com", password="password123"))
        for r in ("hospitals", "doctors", "treatments", "hospital_prices", "outcomes", "options", "cities", "testimonials"):
            self.assertEqual(admin.get(f"/admin/{r}").status_code, 200, r)
            self.assertEqual(admin.get(f"/admin/{r}/new").status_code, 200, r)
            rows = self.q(f"SELECT id FROM {r} LIMIT 1")
            if rows:
                self.assertEqual(admin.get(f"/admin/{r}/{rows[0]['id']}").status_code, 200, r)
        self.assertEqual(admin.get("/admin/").status_code, 200)
        # outcome without a source is refused, with a source accepted
        data = dict(hospital_id=self.ident("hospitals", "max-saket"), metric="m", result="r", period="2025")
        self.post(admin, "/admin/outcomes/new", data)
        self.assertEqual(self.q("SELECT * FROM outcomes"), [])
        self.post(admin, "/admin/outcomes/new", {**data, "source_url": "https://example.org/r"})
        self.assertEqual(len(self.q("SELECT * FROM outcomes")), 1)
        dup = self.post(admin, "/admin/cities/new", dict(name="X", slug="mumbai"))
        self.assertIn("Could not save", dup.get_data(as_text=True))
        bid = self.q("SELECT id FROM bookings")[0]["id"]
        self.post(admin, f"/bookings/{bid}", dict(status="Completed", coordinator="Ravi", appointment="soon", body="Hello"))
        self.post(patient, "/hospitals/max-saket/review", dict(rating=4, body="Clear communication"))
        self.assertNotIn("Clear communication", self.c.get("/hospitals/max-saket").get_data(as_text=True))
        rid = self.q("SELECT id FROM reviews")[0]["id"]
        self.post(admin, f"/admin/reviews/{rid}/approve")
        self.assertIn("Clear communication", self.c.get("/hospitals/max-saket").get_data(as_text=True))

    def test_csrf_and_open_redirect(self):
        self.assertEqual(self.c.post("/login", data={}).status_code, 400)
        self.register(self.c, "a@example.com")
        res = self.post(self.c, "/login?next=//evil.example", dict(email="a@example.com", password="password123"))
        self.assertEqual(res.headers["Location"], "/dashboard")


if __name__ == "__main__":
    unittest.main()
