# RK Hospital - Hospital Management System (Main Project 2026)

One Django project that combines the two earlier projects (**Veda hospital** full-stack site and **Mahima HMS** DBMS project).
Django + SQLite (`db.sqlite3`) + HTML/CSS/JavaScript, baby-pink and navy-blue theme with a left sidebar.
All data is **synthetic**. Hospital: RK Hospital, HR Layout, Visakhapatnam - veda@gmail.com - 9845678901.

## What is inside
**From the Veda project:** signup/login/logout with 5 roles, doctor login, patient registration with doctor availability,
online appointments, nurse/compounder signup, ambulance availability, upload/download of health reports, EHS, health card,
Arogya Sri documents and Arogya Sri finance files, sessions + cookies, success stories, ratings and feedback,
`lab1_static_site/` (3-page HTML/CSS site with JavaScript).

**From the Mahima project:** Departments, Medicines, Prescriptions (with medicine lines), Billing, unique doctor time-slot rule,
CHECK / UNIQUE / FOREIGN KEY constraints, live patient search and status change with fetch/AJAX, booked-slot lookup,
password reset, `sql/queries.sql`, ER diagram.

## Run (Windows / VS Code)
```
python -m venv venv
venv\Scripts\activate            (macOS/Linux: source venv/bin/activate)
pip install -r requirements.txt
python manage.py makemigrations core
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```
Open http://127.0.0.1:8000/  -  `makemigrations core` creates `core/migrations/0001_initial.py`; commit that file to Git.

## Demo logins (password for all: `RK@1234`)
| Role | Username |
|---|---|
| Admin | admin |
| Doctor (Cardiology) | drrao (doctor login page: /doctor-login/) |
| Nurse | nurse1 |
| Compounder | compounder1 |
| Patient | patient1 ... patient10 |

Seed data: 10 doctors, 10 patients, 10 prescriptions, 8 medicines, 7 departments, 14 appointments, 9 bills, 3 ambulances.

## New: profile images, external API, Git
* **My Profile** (`/profile/`) - every logged-in user can edit name/e-mail/phone and upload, replace or remove a profile photo
  (JPG/PNG/WEBP, max 2 MB). Old photos are deleted from `media/profiles/`; the photo shows in the sidebar. Needs **Pillow**.
* **Health Updates (API)** (`/health-updates/`) - `core/external_api.py` fetches live weather (Open-Meteo) and COVID-19 statistics
  (disease.sh) with `requests`, a 6 s timeout, 10 min cache and a friendly message if the API is unreachable. No API key needed.
* **Git** - repository is initialised; see "Git workflow" below. After pulling these changes run
  `pip install -r requirements.txt`, `python manage.py makemigrations core` and `python manage.py migrate`
  (the User model gained a `profile_image` field).

## Git workflow
```
git add .
git commit -m "Describe the change"
git push
```
First-time connection to GitHub: create an empty repository on github.com, then
`git remote add origin https://github.com/<your-username>/rk-hospital.git` and `git push -u origin main`.

## Roles (server-side RBAC)
| Role | Can do |
|---|---|
| Admin | everything: doctors, staff, patients, departments, medicines, billing, ambulances, stories, finance files |
| Doctor | own appointments and availability, write prescriptions, view patients, patient reports |
| Nurse | view/book appointments, change appointment status, update ambulances, view patients/prescriptions |
| Compounder | appointments, medicines (stock), billing, patient files + Arogya Sri finance files |
| Patient | own registration, appointments, prescriptions, bills, file uploads, feedback |

## DB Browser for SQLite
Open `db.sqlite3`, run `sql/queries.sql` one query at a time. Back up the file before the INSERT/UPDATE/DELETE and
constraint demos. Table names start with `core_` (for example `core_appointment`, `core_bill`).

## Folder structure
```
manage.py   config/ (settings, urls)   core/ (models, forms, views, urls, admin, seed_demo)
templates/  static/ (css, js, img)     media/ (uploaded files)   sql/queries.sql
docs/er_diagram.png (+ make_er.py)     lab1_static_site/         requirements.txt, Procfile
```

## Optional deployment
Set `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=False`, `DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_TRUSTED_ORIGINS`, then run
`collectstatic`, `migrate`, `seed_demo`. Uploaded files live in `media/` (use persistent storage on a real host).
