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

The project currently has no dependency manifest. The setup command below installs the Django version used by this project.

## Run locally

Open a terminal in the `expense_tracker` directory (the directory containing `manage.py`).

### Windows PowerShell

From the repository root:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install "Django==6.1.3"
cd .\expense_tracker
python manage.py migrate
python manage.py bootstrap_account
python manage.py runserver
```

The first-account command asks for a password interactively and associates existing unowned financial data with the initial account. Choose a new password at the prompt; passwords are not stored in source code or migrations. Then open <http://127.0.0.1:8000/> and sign in.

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

The local SQLite database is `expense_tracker/db.sqlite3`. Back it up before making database or migration changes, and do not share it if it contains private financial data.

## Tests and checks

From the `expense_tracker` directory:

```powershell
python manage.py test expense
python manage.py check
```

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