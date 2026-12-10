<div align="center">

# ❄️ Frozen True

**Full-Stack Ice Supply Chain, Billing & Customer Portal**

[![Live Demo](https://img.shields.io/badge/Live_Demo-frosten--true.vercel.app-0284c7?style=for-the-badge&logo=vercel&logoColor=white)](https://frosten-true.vercel.app)
[![Django](https://img.shields.io/badge/Django-6.0-092E20?style=for-the-badge&logo=django&logoColor=white)](https://www.djangoproject.com/)
[![DRF](https://img.shields.io/badge/DRF-3.17-A30000?style=for-the-badge&logo=django&logoColor=white)](https://www.django-rest-framework.org/)
[![React](https://img.shields.io/badge/React-19-61DAFB?style=for-the-badge&logo=react&logoColor=black)](https://react.dev/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Neon_Serverless-00E599?style=for-the-badge&logo=postgresql&logoColor=black)](https://neon.tech/)

A production web application built for ice production and distribution businesses to manage sales invoices, customer credit balances, operational expenses, PDF statements, and role-isolated customer self-service portals.

</div>

---

## ✨ Key Features

### 📊 Manager Operations Dashboard
- **Real-Time Financial KPIs:** Monthly revenue, monthly expenses, net profit & margin percentage, and total pending receivables with month-over-month growth comparisons.
- **Interactive Sales Trends:** Switchable views across **Last 30 Days (Daily)**, **Last Month (Weekly)**, **Last 6 Months**, and **Last Year (Monthly)**.
- **Recent Activity Feed:** Instant search across recent customer invoices and payment states.

### 🧾 Sales, Invoicing & Statements
- **Quick-Add Sales:** Log deliveries in `Bags` or `Kg` with live total estimation and payment tracking (`Paid`, `Pending`, `Overdue`).
- **Live Balance Sync:** Updating an invoice status immediately recalculates the customer's outstanding balance and dashboard receivables.
- **Receipts & Exports:** Printable receipt preview, **date-range PDF customer statements** (`html2pdf.js`), and one-click CSV spreadsheet export.

### 👥 Customer Directory & Role-Isolated Portal
- **Customer Management:** Searchable directory with status filters (`All`, `Active`, `Cleared`, `Overdue`), direct click-to-call, and Google Maps hub navigation.
- **Automatic Customer Portal Accounts:** Adding an email to a customer automatically provisions a scoped user account (`email` + shop name) with strict backend queryset & permission isolation—customers only see their own purchases and balance, never company revenue, expenses, or other clients.

### 💸 Expense Tracker & Budgeting
- **Categorized Spend Tracking:** Log expenses across `Fuel`, `Electricity`, `Maintenance`, `Salary`, and `Other`.
- **Budget vs. Actuals:** Editable monthly expense budget with remaining budget calculation and interactive category breakdown bars.

### ⚙️ Profile & System Settings
- **Profile Management:** Authenticated users can update their username, name, email, and password (`PATCH /api/profile/`) while preserving their active session.
- **Configurable Invoices:** Customize business branding and bank wire details rendered on generated PDF statements.

---

## 🏗️ Architecture

```mermaid
flowchart LR
    Browser["Browser / Mobile SPA<br/>(React 19 + Vite)"] -->|"Same-origin /api/* & /admin/*"| VercelEdge["Vercel Edge & Routing"]
    VercelEdge -->|"Static SPA"| StaticCDN["frontend/dist"]
    VercelEdge -->|"WSGI Serverless (api/index.py)"| Django["Django 6.0 + DRF<br/>(Session Auth + CSRF + WhiteNoise)"]
    Django -->|"psycopg 3 + SSL"| Neon[("Neon Serverless<br/>PostgreSQL")]
```

- **Same-Origin Routing:** Both the React frontend and Django backend deploy together on Vercel (`vercel.json` + `api/index.py`), keeping session cookies and CSRF tokens same-origin without cross-domain cookie friction.
- **Serverless Database:** Connected to **Neon Serverless PostgreSQL** with connection health checks (`conn_health_checks=True`) and SSL enabled.

---

## 🛠️ Tech Stack

| Layer | Technology |
| :--- | :--- |
| **Frontend** | React 19, Vite 8, CSS3 (Glassmorphism UI), Material Symbols, `html2pdf.js`, Leaflet |
| **Backend** | Python 3.13+, Django 6.0.7, Django REST Framework 3.17, WhiteNoise 6.9 |
| **Database** | PostgreSQL via Neon (`psycopg[binary]` + `dj-database-url`) — SQLite fallback for local dev |
| **Testing & Linting** | Django `APITestCase` (12 automated API & permission tests), `oxlint` |
| **Deployment** | Vercel (Static SPA + Python WSGI Serverless Function) |

---

## 📁 Project Structure

```text
frozen/
├── api/
│   └── index.py                  # Vercel WSGI entrypoint exposing Django application
├── dashboard/
│   ├── management/commands/
│   │   └── seed_data.py          # Sample data seeder for local testing/demos
│   ├── migrations/               # Database schema migrations
│   ├── models.py                 # SoftDeleteModel, CustomerType, Customer, Sale, Expense
│   ├── serializers.py            # DRF serializers with dynamic balance/activity fields
│   ├── tests.py                  # Unit & integration tests (RBAC, CRUD, auth, health)
│   ├── urls.py                   # API route registrations
│   └── views.py                  # ViewSets, DashboardOverview, Auth & Profile endpoints
├── frozen_true_intelligence/
│   ├── settings.py               # Environment-driven Django settings (DB, CSRF, WhiteNoise)
│   ├── urls.py                   # Root URL configuration (/admin/, /api/)
│   └── wsgi.py                   # Standard WSGI application
├── frontend/
│   ├── src/                      # React application (App.jsx, styles)
│   ├── index.html
│   ├── package.json
│   └── vite.config.js            # Vite dev server proxy (/api -> localhost:8000)
├── build.sh                      # Render/PaaS build & migration helper script
├── manage.py
├── requirements.txt
└── vercel.json                   # Vercel build, outputDirectory & API/static rewrites
```

---

## 🔌 API Overview

| Endpoint | Methods | Access | Purpose |
| :--- | :--- | :--- | :--- |
| `/api/health/` | `GET` | Public | Lightweight liveness check (no DB query) |
| `/api/login/` | `POST` | Public | Session login & CSRF cookie issuance |
| `/api/logout/` | `POST` | Authenticated | Session logout |
| `/api/current-user/` | `GET` | Public / Session | Current authenticated user & role |
| `/api/profile/` | `PATCH` | Authenticated | Update user details & password |
| `/api/dashboard/overview/` | `GET` | Manager / Customer | Role-scoped KPIs, 30-day trend & recent logs |
| `/api/customers/` | `GET`, `POST`, `PATCH`, `DELETE` | Manager (full) / Customer (self read-only) | Customer CRUD & balance aggregation |
| `/api/sales/` | `GET`, `POST`, `PATCH`, `DELETE` | Manager (full) / Customer (own read-only) | Sales logs & payment status updates |
| `/api/expenses/` | `GET`, `POST`, `PATCH`, `DELETE` | Manager only | Operational expenses tracking |

---

## 🚀 Local Development Setup

### Prerequisites
- Python 3.12+
- Node.js 20+

### 1. Backend Setup
```bash
git clone https://github.com/swalihmgm/frostenTrue.git
cd frostenTrue

python -m venv venv
# Windows:
venv\Scripts\activate
# macOS/Linux:
# source venv/bin/activate

pip install -r requirements.txt
cp .env.example .env   # Optional locally (defaults to SQLite)

python manage.py migrate
python manage.py createsuperuser
# Optional: load sample demo records
python manage.py seed_data

python manage.py runserver
```

### 2. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` — Vite automatically proxies `/api/*` requests to `http://localhost:8000`.

### 3. Running Tests & Checks
```bash
# Backend test suite (12 tests)
python manage.py test dashboard.tests

# Frontend lint & production build
cd frontend
npm run lint
npm run build
```

---

## ☁️ Deployment (Vercel + Neon)

1. Provision a PostgreSQL database on [Neon](https://neon.tech) and copy the connection string.
2. Import the repository into [Vercel](https://vercel.com) (using repository root, configured by `vercel.json`).
3. Set environment variables in Vercel Project Settings:
   - `DATABASE_URL` — Neon PostgreSQL connection string (`?sslmode=require`)
   - `DJANGO_SECRET_KEY` — Strong random secret key
   - `DEBUG` — `False`
4. Run `python manage.py migrate` against `DATABASE_URL` and create your initial manager user via `createsuperuser`.

---

## 📄 License

This project is part of my personal software engineering portfolio. Built by **[swalihmgm](https://github.com/swalihmgm)**.
