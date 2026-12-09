# Bikila Diba — Flask Portfolio

A responsive personal portfolio website built with Python, Flask, Flask-SQLAlchemy and custom CSS. Includes a public portfolio, project management dashboard, and contact-message inbox.

## Features

- Responsive public pages: Home, About, Projects and Contact
- Projects stored in a database and managed through the admin dashboard
- Contact form with server-side validation and database storage
- Admin login using Werkzeug password hashing
- Featured projects on the home page
- Health endpoint at `/health`
- SQLite for local development; PostgreSQL supported through `DATABASE_URL`
- Gunicorn start command for Linux hosting

## 1. Run locally on Windows

Install Python 3.11 or newer.

```powershell
py -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

Create a `.env` file by copying `.env.example`, then set your own secret and admin password hash. PowerShell example:

```powershell
python -c "from werkzeug.security import generate_password_hash; print(generate_password_hash('Choose-A-Long-Unique-Password'))"
```

Copy the generated hash into `ADMIN_PASSWORD_HASH` in `.env`. Do not put your real password in source code or commit `.env` to GitHub.

Set environment variables in PowerShell for the current terminal session:

```powershell
$env:SECRET_KEY = "replace-with-a-long-random-secret"
$env:ADMIN_USERNAME = "your-admin-username"
$env:ADMIN_PASSWORD_HASH = "paste-generated-hash"
$env:PUBLIC_EMAIL = "your.email@example.com"
$env:LINKEDIN_URL = "https://www.linkedin.com/in/your-profile/"
$env:GITHUB_URL = "https://github.com/your-username/"
python app.py
```

Open `http://127.0.0.1:5000`.

Admin page: `http://127.0.0.1:5000/admin/login`

## 2. First setup checklist

1. Update your email, LinkedIn and GitHub environment variables.
2. Replace the sample project descriptions with projects you can publicly discuss.
3. Add real project demo/repository links from the admin dashboard.
4. Add your CV PDF at `static/files/resume.pdf` if you want a downloadable CV link; the current UI does not yet expose a CV download button.
5. Review all employment descriptions and dates before publishing.
6. Never publish customer records, internal bank screenshots, credentials, private source code or confidential system details.

## 3. Create a GitHub repository

```bash
git init
git add .
git commit -m "Initial Flask portfolio"
```

Create an empty repository on GitHub, then add its URL:

```bash
git remote add origin https://github.com/YOUR-USERNAME/YOUR-REPOSITORY.git
git branch -M main
git push -u origin main
```

Do not commit `.env`, database files, passwords or confidential data.

## 4. Deploy

The included `Procfile` starts the app with Gunicorn:

```bash
gunicorn app:app
```

For a hosting provider that supports environment variables, configure:

- `SECRET_KEY`: a long random secret
- `ADMIN_USERNAME`: your private admin username
- `ADMIN_PASSWORD_HASH`: the generated Werkzeug hash, not the plain password
- `PUBLIC_EMAIL`: public contact email
- `LINKEDIN_URL`: full profile URL
- `GITHUB_URL`: full profile URL
- `SESSION_COOKIE_SECURE=true`: set this on HTTPS hosting so session cookies are sent only over HTTPS
- `DATABASE_URL`: managed PostgreSQL URL if the host provides one

For a production deployment, set a persistent database. Some free web services use temporary filesystems, so SQLite data can disappear after a restart or redeploy. Do not rely on local SQLite storage on an ephemeral host.

## 5. Important security and production notes

This is a strong starter portfolio, but before treating it as a hardened production service:
- Use a unique, long `SECRET_KEY`; never use the development default.
- Use HTTPS.
- Keep admin credentials and database URLs in host environment variables.
- Use PostgreSQL or another persistent database for hosted data.
- Login rate limiting is not included yet; add it before exposing the admin login to sustained public traffic.
- Consider email verification/notifications and backups.
- Keep dependencies updated.
- The project image field accepts external HTTPS URLs; use images you own or are licensed to use.
- POST forms are protected with Flask-WTF CSRF tokens. Login rate limiting and automated database backups are not included; consider adding them before relying on the admin area for important content.

## Routes

- `/` — Home
- `/about` — About
- `/projects` — Project gallery
- `/contact` — Contact form
- `/admin/login` — Admin sign-in
- `/admin` — Admin dashboard
- `/admin/projects` — Project management
- `/admin/messages` — Contact inbox
- `/health` — Health check
