# Spendly Expense Tracker

Spendly is a Django web application for tracking a budget, expenses, and income. It provides forms for recording transactions and pages for reviewing and analyzing expense and income records.

> **Development status:** Email/password authentication and per-user financial data isolation are implemented. The project still uses Django development settings and SQLite by default; review deployment security, database backups, and hosting configuration before exposing it publicly.

## Features

- Add funds to the current budget and see the updated balance.
- Record expenses with a name, amount, category, date, and optional vendor, location, and description.
- View expenses, filter them by category, and compare category totals in a chart.
- Choose whether to refund an expense amount to the budget when deleting expense records.
- Record income by source, amount, category, account, date, and optional description.
- View income records, filter them by category, and compare category totals in a chart.
- Keep transaction data in the Django database (SQLite by default).
- Create an account and securely manage profile information.
- Keep each user's budget, income, and expenses separate.
- Reset financial data or delete an account from the profile page.
- Responsive interface styled with Bootstrap and project CSS.

## Technology

- Python
- Django 6.1.3
- SQLite
- HTML, CSS, and JavaScript
- Bootstrap 5 and Chart.js

## Requirements

- Python version supported by the installed Django release.
- pip

The deployment dependencies are listed in `expense_tracker/requirements.txt`.

## Run locally

Open a terminal in the `expense_tracker` directory (the directory containing `manage.py`).

### Windows PowerShell

From the repository root:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r .\expense_tracker\requirements.txt
cd .\expense_tracker
python manage.py migrate
# Optional: only for legacy unowned data when no initial account exists.
# python manage.py bootstrap_account
python manage.py runserver
```

The optional bootstrap command asks for a password interactively and assigns existing unowned financial data to the initial account. Do not run it if the account already exists. Then open <http://127.0.0.1:8000/> and sign in or register.

After the initial account is created, new users can register from the sign-in page.

If PowerShell prevents virtual environment activation, run the commands using the virtual environment's Python directly:

```powershell
cd .\expense_tracker
..\.venv\Scripts\python.exe manage.py migrate
..\.venv\Scripts\python.exe manage.py runserver
```

Stop the development server with `Ctrl+C`.

## Main pages

| Page | URL | Purpose |
| --- | --- | --- |
| Dashboard | `/` | View the current budget, income and expense totals, comparison chart, and recent transactions |
| Add transactions | `/inputs/` | Add budget funds, record income, and record expenses |
| Expense records | `/expense/` | Review, filter, chart, and delete expenses |
| Income records | `/income/records/` | Review, filter, chart, and delete income |

## Budget behavior

- Adding budget funds increases the balance.
- Recording income increases the balance.
- Recording an expense decreases the balance.
- Deleting an expense only restores its amount if the refund option is selected.
- Deleting an income record subtracts its amount from the balance.
- Resetting the budget sets the balance to zero; it does not delete transaction records.

The database stores money as decimal values. The user interface displays amounts in MMK.

## Database migrations

After pulling project changes that add or change database models, apply migrations:

```powershell
cd .\expense_tracker
python manage.py migrate
```

To see which migrations have been applied:

```powershell
python manage.py showmigrations
```

The local SQLite database is `expense_tracker/db.sqlite3`. It stays on your computer and is excluded from Git. Back it up before database changes, and do not share it if it contains private financial data.

## Tests and checks

From the `expense_tracker` directory:

```powershell
python manage.py test expense
python manage.py check
```

## Deploy to Vercel

The Django project root is the `expense_tracker` directory that contains
`manage.py`. When importing this repository into Vercel, set **Root Directory**
to `expense_tracker`. Vercel detects the Django WSGI application from
`manage.py` and `WSGI_APPLICATION`; no custom `vercel.json` is required for
this layout.

Before deploying:

1. Provision a persistent PostgreSQL database and make its connection URL
   available to the deployment as `DATABASE_URL`. The app intentionally refuses
   to start on Vercel without this variable; SQLite on a function is not durable.
2. Set `DJANGO_SECRET_KEY` to a newly generated, private value. Never use the
   local development fallback in production.
3. Set `DJANGO_ALLOWED_HOSTS` to the Vercel hostname and any custom domain,
   comma-separated and without schemes. Set `DJANGO_CSRF_TRUSTED_ORIGINS` to
   those HTTPS origins, comma-separated (for example,
   `https://spendly.example.com`).
4. Set `DJANGO_DEBUG=False` in Vercel. Secure session and CSRF cookies are
   enabled whenever debug mode is off. `VERCEL_URL` is also included
   automatically when Vercel provides it.
   Django redirects HTTP to HTTPS and enables HSTS in production settings;
   Vercel must pass the original HTTPS protocol to the app.
5. Apply migrations against the production database once, after configuring
   `DATABASE_URL` for that database:

   ```powershell
   python manage.py migrate
   ```

   Do not point this command at your local database by accident. The app's
   signup page can create the first production account. Use
   `bootstrap_account` only when intentionally assigning pre-existing,
   unowned database rows; it is not required for a fresh database.
6. Verify sign-in, signup, transaction creation, account isolation, and static
   assets on the deployed URL. Keep the local `db.sqlite3` as a private backup;
   it is excluded from Git and is not the production database.

The Python version is pinned in `.python-version`. Vercel collects Django static
files during its build because `STATIC_ROOT` is configured in the project
settings.

## Project layout

```text
expense_tracker/
├── manage.py
├── db.sqlite3
├── expense_tracker/       # Django project settings and root URLs
└── expense/               # Models, views, routes, migrations, templates, static files, and tests
```

## Future: multi-user authentication

The first version of multi-user support is implemented. Before production deployment:

1. Configure production secret keys, `DEBUG=False`, allowed hosts, HTTPS, and secure cookies.
2. Select a production database and establish encrypted, tested backups.
3. Add a password-reset flow and any required email verification.
4. Review privacy, data retention, and account-recovery requirements.

The Django development server and current development settings are not suitable for production.