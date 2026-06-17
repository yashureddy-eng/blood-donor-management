# Cursor AI Prompt — Blood Donor Management System

## Project Overview

This is a Django-based Blood Donor Management System with a custom blockchain audit trail.
Use this prompt when opening this project in Cursor to give the AI full context.

---

## Cursor Prompt (copy & paste into Cursor chat)

```
You are an expert Django developer helping me work on a Blood Donor Management System.

## Project Stack
- Backend: Django 3.2+, Python 3.8+
- Database: SQLite (dev), PostgreSQL (prod-ready)
- Frontend: Django Templates, HTML5, CSS3 (no JS framework)
- Auth: Django built-in authentication
- Special: Custom SHA-256 blockchain module for audit logging

## Project Structure
blood-donor-management/
├── core/                    → Django project settings, URLs, WSGI/ASGI
├── donor_management/        → Main app (models, views, urls, admin, services)
│   ├── models.py            → Donor, Patient, BloodDonation, BloodStock, BloodRequest, BloodIssue
│   ├── views.py             → All view functions (function-based, login_required)
│   ├── services.py          → Business logic: approve_donation, approve_request_with_priority, expire_old_stock, log_critical_event
│   └── templates/           → admin_dashboard, donor_list, donations, blood_requests, patients, stock_list, history
├── blockchain_logic/        → Custom blockchain (SHA-256 chain, JSON persistence)
├── static/css/              → Global stylesheet
└── templates/               → base.html, navbar.html, login.html

## Data Models
- Donor: full_name, age (18–60), blood_group, contact_number, address, last_donation_date, health_conditions, is_active
- Patient: full_name, blood_group, hospital_name
- BloodDonation: donor FK, units, status (Pending/Approved/Rejected), testing_status (Pending/Safe/Unsafe)
- BloodStock: blood_group, units, collection_date, expiry_date, testing_status, source_donation FK, is_expired
- BloodRequest: patient_name, hospital_name, blood_group, units_required, priority (Normal/Emergency), status (Pending/Approved/Rejected/Delivered)
- BloodIssue: blood_request OneToOne, issued_units, issued_to, delivery_status

## Business Rules
1. Donor can only donate again after 90 days from last_donation_date
2. Donor age must be 18–60
3. BloodStock is auto-expired when expiry_date < today (via expire_old_stock service)
4. Emergency requests take priority over Normal in the approval queue
5. Every critical action (donation approved, blood issued, emergency flagged) is logged to the blockchain
6. The blockchain uses SHA-256 hashing; each block stores previous_hash linking the chain

## Key Services (donor_management/services.py)
- approve_donation(donation_id) → approves donation, creates BloodStock entry, logs to blockchain
- approve_request_with_priority(request_id) → approves blood request, deducts from stock, creates BloodIssue
- expire_old_stock() → marks expired stock, returns count of expired batches
- log_critical_event(event_type, payload) → adds a block to the blockchain

## Blockchain (blockchain_logic/blockchain.py)
- BloodBlockchain class with SHA-256 hashing
- chain stored in blockchain_data.json (auto-created, gitignored)
- Global singleton: blood_blockchain = BloodBlockchain()
- Methods: create_block(previous_hash, data), get_last_block(), hash(block)

## Deployment Target
- Railway or Render (free tier)
- Needs: gunicorn, whitenoise for static files, environment variables for SECRET_KEY + ALLOWED_HOSTS
- DB: SQLite for now, can upgrade to PostgreSQL

## Author
Pandillapalli Yaswanth Reddy
GitHub: @yashureddy-eng
Email: yeswanthreddy547@gmail.com
LinkedIn: https://www.linkedin.com/in/pandillapalli-yaswanth-reddy-0399a1276/

## Current Task
[REPLACE THIS LINE with what you want to do — e.g.:
- "Add a REST API using Django REST Framework for donors endpoint"
- "Help me deploy this to Railway step by step"
- "Add email notifications when a blood request is approved"
- "Write unit tests for the approve_donation service"
- "Upgrade settings.py to use python-decouple for env variables"
]
```

---

## Common Tasks — Ready-to-Use Cursor Prompts

### Deploy to Railway
```
Help me deploy this Django Blood Donor Management System to Railway.
The project uses SQLite, gunicorn, and needs:
1. A Procfile
2. Updated settings.py with env variable support (SECRET_KEY, DEBUG, ALLOWED_HOSTS)
3. whitenoise for static file serving
4. requirements.txt updated with gunicorn and whitenoise
Walk me through every step.
```

### Add REST API
```
Add a Django REST Framework API to this project for the following endpoints:
- GET /api/donors/ — list all active donors
- POST /api/donors/ — create a new donor
- GET /api/stock/ — list available blood stock grouped by blood group
- GET /api/requests/ — list all pending blood requests
Use serializers, APIView or ViewSets, and add the urls to core/urls.py.
```

### Add Email Notifications
```
Add email notifications to this Django project so that:
1. When a BloodDonation is approved, the donor gets an email
2. When a BloodRequest is approved, the hospital gets an email
Use Django's send_mail, and configure EMAIL_BACKEND in settings.py.
Show me how to set this up with Gmail SMTP and store credentials in .env.
```

### Improve Settings for Production
```
Refactor core/settings.py in this Django project to:
1. Use python-decouple to read SECRET_KEY, DEBUG, ALLOWED_HOSTS from .env
2. Add whitenoise middleware for static file serving
3. Add a DATABASES config that switches to PostgreSQL when DATABASE_URL is set (using dj-database-url)
4. Set SECURE_SSL_REDIRECT, SESSION_COOKIE_SECURE, CSRF_COOKIE_SECURE for production
Keep SQLite working for local dev with no .env changes needed.
```

### Write Tests
```
Write Django unit tests for the donor_management app covering:
1. Donor model validation (age 18–60, future last_donation_date rejected)
2. can_donate_now() method (90-day cooldown logic)
3. expire_old_stock() service
4. approve_donation() service — check BloodStock is created
Use TestCase and a test database. Put tests in donor_management/tests.py.
```
