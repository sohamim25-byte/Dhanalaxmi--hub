# Dhanalaxmi Logistics — Website (Python + Flask + MySQL)

Plain Python backend, no Java/JDBC/Oracle/PL-SQL anywhere. Every query is ordinary
parameterized SQL run against MySQL through `mysql-connector-python`.

## Pages

| URL              | Who can see it                          | What it does |
|-------------------|------------------------------------------|--------------|
| `/`                | Everyone                                   | Homepage |
| `/about`           | Everyone                                   | Service states, founder bio, upcoming projects |
| `/login`           | Everyone                                   | Log in |
| `/dashboard`       | Any logged-in user (staff or admin)         | Search truck/driver by number |
| `/admin`           | **Founder & CEO only** (`role='admin'`)      | Add staff (job, salary, photo), staff list, GST + GPS links |

There is **no public registration page.** Staff accounts can only be created by the
Founder or CEO from the `/admin` panel — that restriction is enforced server-side by
the `@admin_required` decorator in `app.py`, not just hidden in the UI.

## Project structure

```
dhanalaxmi-logistics-flask/
├── app.py                  # all routes + access control
├── seed_admin.py            # one-time script: creates the founder/CEO logins
├── requirements.txt
├── .env.example
├── db/
│   └── schema.sql            # MySQL: users (with role/job/salary/photo) + trucks
├── templates/
│   ├── partials/header.html   # shared nav, changes based on login/role
│   ├── index.html
│   ├── about.html
│   ├── login.html
│   ├── dashboard.html
│   └── admin.html              # founder/CEO panel
└── static/
    ├── style.css
    ├── images/                  # put founder.jpg / ceo.jpg here yourself
    └── uploads/                 # staff photos land here automatically
```

## 1. Set up MySQL

```bash
mysql -u root -p < db/schema.sql
```

This creates `users` (now with `role`, `job_title`, `salary`, `photo_filename` columns)
and `trucks`, plus two sample trucks so search has something to find.

## 2. Configure environment variables

```bash
cp .env.example .env
```

Fill in your MySQL credentials and a random `SECRET_KEY` (used to sign the session
cookie — any long random string works, e.g. `python -c "import secrets; print(secrets.token_hex(32))"`).

## 3. Install dependencies

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## 4. Create the founder & CEO logins

```bash
python seed_admin.py
```

This creates two accounts with **hashed** passwords (never stored as plain text):

| Role      | Username    | Password |
|------------|--------------|----------|
| Founder     | `mithilesh`  | `1975`    |
| CEO         | `srimanta`   | `1997`    |

⚠️ **These are weak passwords** — 4-digit years are easy to guess, and this account
can add staff and see salaries. Fine to test with locally; before this goes anywhere
real, log in and change them to something longer and non-obvious. (There's no
"change password" screen yet — the fastest fix for now is re-running `seed_admin.py`
with different values in the `ADMINS` list at the top of the file.)

## 5. Add the founder/CEO photos

Drop `founder.jpg` and `ceo.jpg` into `static/images/` — `index.html` and `about.html`
both reference those exact filenames. I can't generate real photos of real people, so
this step is on you.

## 6. Run it

```bash
python app.py
```

Visit **http://localhost:5000**. Log in as `mithilesh` or `srimanta` to reach
`/admin` and add your first staff member — that account can then log in and use
`/dashboard` to search trucks (but won't see `/admin`).

## About the GST and GPS sections

Both are **link-out cards**, not embedded integrations:

- **GST Returns** links to the official Government GST portal (`gst.gov.in`), where
  you'd log in with your own GSTIN credentials to file returns.
- **GPS Tracking** links to Wheels Eye (`wheelseye.com`).

I didn't attempt to build a real API integration into either service. GSTN return
filing requires being a registered GSP (GST Suvidha Provider) with your own API
credentials and digital signature setup — that's a significant compliance project on
its own, not something to fabricate. If you do have GSP or Wheels Eye API access and
want real embedded data instead of a link-out, let me know what credentials/docs you
have and I can build against them properly.

## Security notes

- Every query uses `%s` placeholders with a separate values tuple — never
  string-concatenated SQL — so this isn't vulnerable to SQL injection.
- Passwords are hashed with `werkzeug.security.generate_password_hash` (salted
  PBKDF2), never stored in plain text.
- `/admin` and `/admin/add-staff` check `session['role'] == 'admin'` on the server
  before doing anything — a staff member manually typing `/admin` in the URL bar
  gets redirected to `/dashboard` instead of seeing the page.
- Uploaded photos are restricted to `.png`/`.jpg`/`.jpeg`, capped at 4 MB, and run
  through `secure_filename()` before being saved, so a malicious filename can't be
  used to write outside the uploads folder.
