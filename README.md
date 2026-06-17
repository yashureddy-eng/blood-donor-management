# 🩸 Blood Donor Management System

A full-stack **Django** web application for managing blood donors, donations, blood stock, patient requests, and delivery — with a built-in **blockchain audit trail** for critical events.

[![Python](https://img.shields.io/badge/Python-3.8%2B-blue?logo=python)](https://www.python.org/)
[![Django](https://img.shields.io/badge/Django-3.2%2B-green?logo=django)](https://www.djangoproject.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## 📌 Features

| Module | Description |
|---|---|
| 🧑‍🤝‍🧑 **Donor Management** | Register, view, and manage blood donors with eligibility checks |
| 💉 **Donation Tracking** | Submit, approve, and test blood donations |
| 🏥 **Patient & Request Management** | Handle blood requests with Normal / Emergency priority queuing |
| 🧪 **Blood Stock Inventory** | Track units by blood group, expiry dates, and testing status |
| 📦 **Blood Issue & Delivery** | Issue blood to approved requests and track delivery status |
| 🔗 **Blockchain Audit Log** | SHA-256 linked chain logs all critical events (immutable) |
| 📊 **Admin Dashboard** | At-a-glance stats — total donors, available units, pending emergencies |
| 🔐 **Auth System** | Login-protected views with Django's built-in authentication |

---

## 🗂 Project Structure

```
blood-donor-management/
│
├── core/                         # Django project config
│   ├── settings.py
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
│
├── donor_management/             # Main application
│   ├── models.py                 # Donor, Patient, BloodDonation, BloodStock, BloodRequest, BloodIssue
│   ├── views.py                  # All view logic
│   ├── urls.py                   # App-level URL routing
│   ├── admin.py                  # Django admin registration
│   ├── services.py               # Business logic (approve, expire stock, priority queue)
│   ├── signals.py                # Django signals
│   ├── tests.py                  # Unit tests
│   ├── migrations/               # Database migrations
│   └── templates/                # HTML templates per feature
│       ├── admin_dashboard.html
│       ├── donor_list.html
│       ├── donations.html
│       ├── blood_requests.html
│       ├── patients.html
│       ├── stock_list.html
│       └── history.html
│
├── blockchain_logic/             # Custom blockchain module
│   ├── blockchain.py             # SHA-256 chain, block creation, persistence
│   └── blockchain_data.json      # Auto-generated chain storage (gitignored)
│
├── static/
│   └── css/
│       └── styles.css
│
├── templates/                    # Global templates
│   ├── base.html
│   ├── navbar.html
│   └── registration/
│       └── login.html
│
├── docs/
│   └── REAL_WORLD_WORKFLOW_AND_CSV.md
│
├── manage.py
├── requirements.txt
├── .env.example                  # Template for environment variables
└── .gitignore
```

---

## ⚙️ Local Setup

### Prerequisites
- Python 3.8 or above
- pip

### 1. Clone the repository

```bash
git clone https://github.com/yashureddy-eng/blood-donor-management.git
cd blood-donor-management
```

### 2. Create a virtual environment

```bash
python -m venv .venv

# On Windows
.venv\Scripts\activate

# On macOS/Linux
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

```bash
cp .env.example .env
# Edit .env and set your SECRET_KEY
```

### 5. Apply migrations

```bash
python manage.py migrate
```

### 6. Create a superuser (admin account)

```bash
python manage.py createsuperuser
```

### 7. Collect static files (optional for local dev)

```bash
python manage.py collectstatic
```

### 8. Run the development server

```bash
python manage.py runserver
```

Visit: **http://127.0.0.1:8000**

---

## 🔗 URL Routes

| URL | Description |
|---|---|
| `/` | Home → redirects to login or dashboard |
| `/login/` | Login page |
| `/logout/` | Logout |
| `/dashboard/` | Admin dashboard with stats |
| `/donors/` | Donor list & registration |
| `/donations/` | Donation tracking |
| `/blood-requests/` | Blood request management |
| `/patients/` | Patient list |
| `/stock/` | Blood stock inventory |
| `/history/` | Blockchain audit history |

---

## 🔗 Blockchain Audit Trail

Every critical event (donation approved, blood issued, emergency request, etc.) is recorded as a block in a custom SHA-256 blockchain. Each block stores:

- Index, timestamp
- Previous block hash
- Event type & payload
- SHA-256 current hash

This provides a **tamper-evident log** of all system actions. The chain is stored in `blockchain_logic/blockchain_data.json` (excluded from git — regenerated at runtime).

---

## 🚀 Deployment (Railway / Render)

### Using Railway

1. Push code to GitHub
2. Go to [railway.app](https://railway.app) → **New Project → Deploy from GitHub Repo**
3. Set environment variables in Railway dashboard:
   - `SECRET_KEY` — generate with `python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"`
   - `DEBUG` = `False`
   - `ALLOWED_HOSTS` = your Railway domain (e.g. `blood-donor.up.railway.app`)
4. Add a `Procfile` (see below) and Railway auto-detects Python

**Procfile:**
```
web: gunicorn core.wsgi --log-file -
```

Install gunicorn:
```bash
pip install gunicorn
pip freeze > requirements.txt
```

### Using Render

1. Push to GitHub
2. Create a **Web Service** on [render.com](https://render.com)
3. Build command: `pip install -r requirements.txt && python manage.py collectstatic --noinput && python manage.py migrate`
4. Start command: `gunicorn core.wsgi`
5. Add the same environment variables

---

## 🧪 Running Tests

```bash
python manage.py test donor_management
```

---

## 🛠 Tech Stack

- **Backend:** Django 3.2+, Python 3.8+
- **Database:** SQLite (dev) / PostgreSQL (production)
- **Frontend:** HTML5, CSS3, Django Templates
- **Security:** Django Auth, CSRF protection, login-required decorators
- **Audit Trail:** Custom SHA-256 Blockchain (no external library)

---

## 📄 License

This project is licensed under the [MIT License](LICENSE).

---

## 👤 Author

**Pandillapalli Yaswanth Reddy**

- 📧 Email: [yeswanthreddy547@gmail.com](mailto:yeswanthreddy547@gmail.com)
- 🐙 GitHub: [@yashureddy-eng](https://github.com/yashureddy-eng)
- 💼 LinkedIn: [Pandillapalli Yaswanth Reddy](https://www.linkedin.com/in/pandillapalli-yaswanth-reddy-0399a1276/)

---

> Built with ❤️ to help save lives through better blood bank management.
