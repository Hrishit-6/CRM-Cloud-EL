# Cloud-Based Customer Relationship Management System with Automated Lead Management and ML-Based Lead Conversion Prediction

A full-stack, cloud-ready CRM platform integrating React + Vite + Tailwind CSS, Flask RESTful APIs + JWT + SQLAlchemy, PostgreSQL/SQLite, a Scikit-learn ML Lead Conversion Prediction pipeline, automated 3-day follow-up reminders, and AWS Serverless deployment templates.

---

## Architecture

### Mode A: Local Development (Zero Paid Services Required)
```
React + Vite + Tailwind (5173) ──▶ Flask RESTful API + JWT + APScheduler (5000)
                                        ├──▶ SQLAlchemy ORM (SQLite fallback or Local PostgreSQL)
                                        └──▶ Scikit-learn Joblib Pipeline (ml/artifacts/)
```

### Mode B: AWS Serverless Production
- **Frontend**: Amazon S3 + Amazon CloudFront
- **API & Compute**: Amazon API Gateway + AWS Lambda (`customers_handler`, `leads_handler`, `predict_handler` container image)
- **Database**: Amazon RDS PostgreSQL or Supabase PostgreSQL
- **Automation**: Amazon EventBridge scheduled trigger → AWS Lambda (`followup_automation_handler`)
- **Security & Observability**: AWS IAM (`aws/iam/lambda-execution-policy.json`), Amazon CloudWatch, optional Amazon Cognito

---

## Core Modules Implemented

1. **Authentication & RBAC (`Admin`, `Sales Employee`, `Manager`)**
   - Password hashing (`pbkdf2:sha256`), JWT authentication with token revocation on logout, protected routes, and role-based endpoint enforcement.
2. **Customer Management**
   - Full CRUD, search, filtering by customer type/rep, customer profile view, and interaction history logging.
3. **Lead Management**
   - Pipeline stages (`New → Contacted → Interested → Negotiation → Converted / Lost`), assignment, search, filtering, priority sorting, stage history tracking, and automatic `Deal` creation on conversion.
4. **ML-Based Lead Conversion Prediction**
   - Documented CRM dataset (`ml/data/crm_leads_dataset.csv`) with leakage-free `train_test_split` → `ColumnTransformer` (`SimpleImputer`, `StandardScaler`, `OneHotEncoder`) → `SelectFromModel` → `LogisticRegression` vs. `RandomForestClassifier` comparison (Accuracy, Precision, Recall, F1, ROC-AUC, Confusion Matrix).
   - Auto-scores leads on creation/update, supports manual regeneration, displays configurable priority bands (`75–100%` High, `40–74%` Medium, `0–39%` Low) with explicit non-guarantee disclaimers.
5. **Automated Follow-up Management**
   - Manual & automated reminders (`Pending`, `Completed`, `Overdue`), duplicate prevention, and 3-day stale active lead automation via APScheduler locally and EventBridge + Lambda in AWS.
6. **Sales & Customer Analytics**
   - Live KPIs and Recharts visualizations (Lead Conversion Distribution, Monthly Sales Revenue, Lead Source Analysis, Lead Status Distribution, Employee Performance).

---

## Quick Start (Local Development)

### 1. Train the ML Model
```bash
python ml/generate_dataset.py
python ml/train.py
```

### 2. Start the Flask Backend
```bash
cd backend
pip install -r requirements.txt
flask --app app.py db upgrade
python seed.py
python app.py
```
Backend runs at `http://127.0.0.1:5000`.

### 3. Start the React Frontend
```bash
cd frontend
npm install
npm run dev
```
Frontend runs at `http://localhost:5173`.

### Demo Login Credentials (Seeded)
| Role | Email | Password |
| :--- | :--- | :--- |
| Admin | `admin@cloudcrm.io` | `Admin@123` |
| Manager | `manager@cloudcrm.io` | `Manager@123` |
| Sales Employee | `rohan@cloudcrm.io` | `Sales@123` |

---

## Running Automated Tests
```bash
pytest backend/tests/test_api.py -v
```

## AWS Serverless Deployment
See [aws/DEPLOY.md](aws/DEPLOY.md) and [aws/template.yaml](aws/template.yaml).

*(Note: Previous legacy Django starter files from the initial repository have been archived under `archive/legacy_django/`.)*
