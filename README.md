# AarogyaYatra - medical travel to India (academic project)

## Run it
```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
flask --app app create-admin you@example.com   # asks for a password
flask --app app run
```
Open http://127.0.0.1:5000. SQLite is created and seeded on first start, so no database setup is needed.
If `psycopg` fails to install and you only want SQLite, delete that line from `requirements.txt`.

## Use Supabase / PostgreSQL
1. Create a project, copy `.env.example` to `.env`, and set `DATABASE_URL` to the connection string from **Connect**
   (the pooler string works on networks without IPv6).
2. Set a long random `SECRET_KEY`, then run the same commands. Tables are created and seeded automatically,
   with row-level security enabled and no policies, so Supabase's public API cannot read them.
3. Production: `gunicorn --preload 'app:create_app()'`, `COOKIE_SECURE=1`, HTTPS.

## Why Flask, not Django
The project is small, and every route, query and permission check in Flask is visible code that you can explain
in a viva. Django would give you an admin, authentication and CSRF protection ready-made and is the better choice
if the project grows. Here those are written by hand (see `admin.py` and `register_hooks` in `app.py`).
The frontend uses one custom stylesheet instead of Bootstrap, for a less generic look.

## Layout
| File | Purpose |
|---|---|
| `app.py` | Public pages, accounts, dashboard, booking |
| `admin.py` | Admin dashboard and create/edit/delete |
| `pricing.py` | Package cost calculation |
| `db.py`, `schema.sql` | Database (13 tables) |
| `seed.py` | Starter data with sources |
| `templates/`, `static/` | Frontend |
| `tests/test_app.py` | `python -m unittest tests.test_app` |

## Where the data comes from (checked 25 December 2026)
| Data | Source | Caveat |
|---|---|---|
| Most surgery starting prices | [Max Healthcare](https://www.maxhealthcare.in/international/en/costs) | "Onwards" prices. LASIK is per-eye doubled. |
| IVF, dental, cataract, rhinoplasty, country comparison | [MedicalTourism.com](https://medicaltourism.com/compare-prices) | 2021 figures |
| JCI listing | [Directory 1](https://hospitals.indiahealthcaretourism.com/public/assets/frontend/images/JCI_Accredited_Hospitals_India_List.pdf), [Directory 2](https://doctorvisitbangalore.com/jci-accredited-hospitals-in-india/) | Third-party, not JCI itself |
| Visa change | [Business Today](https://www.businesstoday.in/nri/story/india-extends-e-medical-visa-validity-to-one-year-allows-multiple-entries-for-foreign-patients-575043-2026-12-22) | No effective date reported |
| Doctors | Linked on each profile (hospital pages and Wikipedia) | Confirm current affiliation |

**These are assumptions, not data:** the upper end of every price range (starting price x 1.6); flight, hotel,
transport and service prices; days in hospital and in India; recovery times; treatment descriptions and FAQs
(general knowledge, not medically reviewed); hospital department lists and facilities.

## Not included - do these before any real launch
- NABH status (all shown "Not verified") and clinical outcome figures (none loaded). Admin can add them.
- Real photos, patient reviews and testimonials.
- Live flight/hotel APIs, payments, email notifications, password reset, login rate limiting.
- A translated interface and a staffed helpline.
- Verify JCI on the official JCI site and get hospitals' and doctors' permission to list them.
- Medical reports are stored in `instance/uploads` on the server. Use private cloud storage with encryption
  for real patient data, and take legal advice (India's Digital Personal Data Protection Act).
## Deploy to Vercel
1. Push the project to GitHub.
2. Import the repository in Vercel and select the Flask project root.
3. Create a Supabase project and add these Vercel environment variables:
   - `DATABASE_URL`: the Supabase PostgreSQL connection string
   - `SECRET_KEY`: a long random secret
   - `COOKIE_SECURE=1`
4. Deploy the project. Vercel uses `api/index.py` and `vercel.json` to route requests to the Flask app.

Do not rely on SQLite or local uploads for Vercel production data: serverless filesystem storage is temporary. Use
Supabase/PostgreSQL for persistent accounts, bookings, and reviews. Uploaded medical documents need private cloud storage
before collecting real patient data.
