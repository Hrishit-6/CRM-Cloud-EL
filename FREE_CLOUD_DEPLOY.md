# Free Cloud Deployment Guide (No Credit Card Needed)

This guide deploys **CloudPulse CRM** completely free using:
- **Supabase** — Free Cloud PostgreSQL Database
- **Render** — Free Python Flask Backend + Scikit-learn ML Inference + APScheduler
- **Vercel** — Free React + Vite Frontend

---

## Step 1: Push Your Code to GitHub
Make sure your updated project (including `render.yaml`, `.python-version`, `frontend/vercel.json`, and `ml/artifacts/lead_conversion_model.joblib`) is pushed to your GitHub repository.

---

## Step 2: Create Free Cloud PostgreSQL on Supabase
1. Sign in at **supabase.com** (free, no credit card) and click **New Project**.
2. Save your **Database Password** and wait ~2 minutes for provisioning.
3. Click **Connect** at the top → **Connection String** → select **Session pooler** (port `5432`, IPv4-compatible with Render free tier).
4. Copy the URI and ensure it starts with `postgresql+psycopg://` (or `postgresql://`, which `backend/config.py` converts automatically):
   ```text
   postgresql://postgres.<PROJECT_REF>:<YOUR_PASSWORD>@aws-0-<REGION>.pooler.supabase.com:5432/postgres
   ```

---

## Step 3: Deploy the Flask Backend + ML Service on Render (Free)
1. Sign in at **render.com** with GitHub (no credit card required for free Web Services).
2. Click **New +** → **Web Service** → select your GitHub repository.
   *(Or use **New + → Blueprint** to auto-read `render.yaml`!)*
3. If configuring manually:
   - **Runtime**: `Python 3`
   - **Build Command**: `pip install -r backend/requirements.txt`
   - **Start Command**: `gunicorn --chdir backend --workers 1 --threads 4 --bind 0.0.0.0:$PORT app:app`
   - **Instance Type**: **Free**
4. Under **Environment Variables**, add:
   - `DATABASE_URL` = your Supabase **Session pooler** URI from Step 2
   - `JWT_SECRET_KEY` = any random 32+ character secret
   - `SECRET_KEY` = any random 32+ character secret
   - `CORS_ORIGINS` = `*` *(after Step 4, you can change this to your Vercel URL)*
   - `AUTO_INIT_DB` = `true` *(automatically creates all 7 PostgreSQL tables and seeds demo data on first boot)*
   - `ENABLE_LOCAL_SCHEDULER` = `true`
   - `ALLOW_PUBLIC_REGISTRATION` = `true`
5. Click **Deploy Web Service**.
6. Once live, open `https://<your-render-service>.onrender.com/api/health` and confirm you see:
   ```json
   {"database":"postgresql+psycopg","service":"crm-backend","status":"ok"}
   ```

---

## Step 4: Deploy the React Frontend on Vercel (Free)
1. Sign in at **vercel.com** with GitHub (Hobby plan is free, no credit card).
2. Click **Add New... → Project** → import your GitHub repository.
3. Configure:
   - **Framework Preset**: `Vite`
   - **Root Directory**: `frontend`
   - **Build Command**: `npm run build`
   - **Output Directory**: `dist`
4. Under **Environment Variables**, add:
   - `VITE_API_BASE_URL` = `https://<your-render-service>.onrender.com/api`
5. Click **Deploy**.
6. Open your Vercel URL (`https://<your-app>.vercel.app`)!

---

## Presentation Checklist for Tomorrow
1. **Wake up Render 2 minutes before presenting:** Render's free tier sleeps after 15 minutes of inactivity and takes ~30–50 seconds on the first request. Open `https://<your-render-service>.onrender.com/api/health` before your presentation starts so the live demo responds instantly.
2. **Use the 1-click Demo Login buttons** on the Login page (`Admin`, `Manager`, `Sales Rep`).
3. **Demo flow to show every module:**
   - **Dashboard**: Live KPIs from Supabase PostgreSQL + Recharts charts.
   - **Customers → Customer Details**: Add a customer and log an interaction.
   - **Leads Pipeline → Lead Details**: Create a lead → show automatic ML Conversion Probability & Priority badge → change stage to `Converted` (creates a Deal and updates Revenue).
   - **ML Predictions**: Show Logistic Regression vs. Random Forest metrics (Accuracy, Precision, Recall, F1, ROC-AUC, Confusion Matrix) and click **Regenerate**.
   - **Follow-ups**: Click **Run 3-Day Automation** to demonstrate automated deduplicated reminders.
   - **Sales Analytics**: Show all 5 Recharts visualizations.
   - **User Management & Settings**: Show Admin RBAC and configurable ML priority thresholds.
4. **After your presentation (optional):** You can delete the Render web service, Vercel project, and Supabase project (or leave them paused—they won't charge you anything).
