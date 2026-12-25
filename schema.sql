CREATE TABLE IF NOT EXISTS users (
  id SERIAL PRIMARY KEY, name TEXT NOT NULL, email TEXT NOT NULL UNIQUE, password_hash TEXT NOT NULL,
  role TEXT NOT NULL DEFAULT 'patient', country TEXT DEFAULT '', phone TEXT DEFAULT '', language TEXT DEFAULT '', created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS cities (
  id SERIAL PRIMARY KEY, slug TEXT UNIQUE NOT NULL, name TEXT NOT NULL, summary TEXT DEFAULT '', sights TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS hospitals (
  id SERIAL PRIMARY KEY, slug TEXT UNIQUE NOT NULL, name TEXT NOT NULL, city_id INTEGER NOT NULL REFERENCES cities(id),
  area TEXT DEFAULT '', website TEXT DEFAULT '', jci TEXT DEFAULT 'Not verified', nabh TEXT DEFAULT 'Not verified',
  departments TEXT DEFAULT '', facilities TEXT DEFAULT '', intl_services TEXT DEFAULT '', summary TEXT DEFAULT '', image_url TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS treatments (
  id SERIAL PRIMARY KEY, slug TEXT UNIQUE NOT NULL, name TEXT NOT NULL, department TEXT NOT NULL,
  summary TEXT DEFAULT '', when_needed TEXT DEFAULT '', options_text TEXT DEFAULT '', faqs TEXT DEFAULT '',
  hospital_days INTEGER NOT NULL DEFAULT 3, stay_days INTEGER NOT NULL DEFAULT 14, recovery TEXT DEFAULT '',
  cost_low INTEGER NOT NULL, cost_high INTEGER NOT NULL, cost_source TEXT DEFAULT '', cost_url TEXT DEFAULT '',
  us_cost INTEGER, th_cost INTEGER, tr_cost INTEGER, sg_cost INTEGER);
CREATE TABLE IF NOT EXISTS hospital_prices (
  id SERIAL PRIMARY KEY, hospital_id INTEGER NOT NULL REFERENCES hospitals(id) ON DELETE CASCADE,
  treatment_id INTEGER NOT NULL REFERENCES treatments(id) ON DELETE CASCADE,
  cost_low INTEGER NOT NULL, cost_high INTEGER NOT NULL, source TEXT NOT NULL, source_url TEXT DEFAULT '',
  UNIQUE (hospital_id, treatment_id));
CREATE TABLE IF NOT EXISTS doctors (
  id SERIAL PRIMARY KEY, slug TEXT UNIQUE NOT NULL, name TEXT NOT NULL,
  hospital_id INTEGER NOT NULL REFERENCES hospitals(id) ON DELETE CASCADE, department TEXT NOT NULL,
  title TEXT DEFAULT '', qualifications TEXT DEFAULT '', experience_years INTEGER, experience_note TEXT DEFAULT '',
  languages TEXT DEFAULT '', expertise TEXT DEFAULT '', source_url TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS outcomes (
  id SERIAL PRIMARY KEY, hospital_id INTEGER NOT NULL REFERENCES hospitals(id) ON DELETE CASCADE,
  metric TEXT NOT NULL, result TEXT NOT NULL, period TEXT NOT NULL, source_url TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS options (
  id SERIAL PRIMARY KEY, category TEXT NOT NULL, code TEXT DEFAULT '', name TEXT NOT NULL,
  unit TEXT NOT NULL DEFAULT 'once', price INTEGER NOT NULL DEFAULT 0, note TEXT DEFAULT '', active INTEGER NOT NULL DEFAULT 1);
CREATE TABLE IF NOT EXISTS bookings (
  id SERIAL PRIMARY KEY, ref TEXT UNIQUE NOT NULL, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  kind TEXT NOT NULL, treatment_id INTEGER REFERENCES treatments(id) ON DELETE SET NULL,
  hospital_id INTEGER REFERENCES hospitals(id) ON DELETE SET NULL,
  doctor_id INTEGER REFERENCES doctors(id) ON DELETE SET NULL,
  travel_date TEXT DEFAULT '', companions INTEGER DEFAULT 0, notes TEXT DEFAULT '', breakdown TEXT DEFAULT '',
  total_low INTEGER DEFAULT 0, total_high INTEGER DEFAULT 0, status TEXT NOT NULL DEFAULT 'Submitted',
  coordinator TEXT DEFAULT '', appointment TEXT DEFAULT '', flight_details TEXT DEFAULT '', created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS documents (
  id SERIAL PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  filename TEXT NOT NULL, stored TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS messages (
  id SERIAL PRIMARY KEY, booking_id INTEGER NOT NULL REFERENCES bookings(id) ON DELETE CASCADE,
  sender TEXT NOT NULL, body TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS reviews (
  id SERIAL PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  hospital_id INTEGER NOT NULL REFERENCES hospitals(id) ON DELETE CASCADE,
  rating INTEGER NOT NULL, body TEXT NOT NULL, approved INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL,
  UNIQUE (user_id, hospital_id));
CREATE TABLE IF NOT EXISTS testimonials (
  id SERIAL PRIMARY KEY, title TEXT NOT NULL, story TEXT NOT NULL, country TEXT DEFAULT '',
  consent_record TEXT NOT NULL, published INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS page_views (path TEXT NOT NULL, day TEXT NOT NULL, views INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (path, day));
