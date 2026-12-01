# AWS Serverless Deployment Guide (Mode B)

This guide gives the exact steps to deploy **CloudPulse CRM** to AWS using [template.yaml](file:///c:/Users/verma/Desktop/CRM-Project/aws/template.yaml).

---

## Prerequisites
1. **AWS Account** + **AWS CLI v2** configured (`aws configure` with Access Key, Secret Key, and region e.g. `us-east-1`).
2. **AWS SAM CLI** (`sam --version`) and **Docker Desktop** running (required to build the Lambda container images defined in [Dockerfile](file:///c:/Users/verma/Desktop/CRM-Project/aws/container/Dockerfile) and [Dockerfile.api](file:///c:/Users/verma/Desktop/CRM-Project/aws/container/Dockerfile.api)).
3. **Node.js 20+** and **Python 3.12**.
4. A cloud **PostgreSQL** database URL (either **Supabase PostgreSQL** free tier or **Amazon RDS PostgreSQL**):
   - Format: `postgresql+psycopg://USER:PASSWORD@HOST:5432/DBNAME?sslmode=require`

> **Why Cloud PostgreSQL is required in AWS mode:** AWS Lambda filesystems are ephemeral; SQLite cannot persist data across Lambda invocations.

---

## Step-by-Step Deployment

### Step 1: Train the ML Model Locally
```powershell
python ml/generate_dataset.py
python ml/train.py
```
Verify `ml/artifacts/lead_conversion_model.joblib` exists.

### Step 2: Build & Deploy the AWS Stack (S3, CloudFront, API Gateway, Lambdas, EventBridge)
From the project root (`CRM-Project/`):
```powershell
sam build --template-file aws/template.yaml
sam deploy --guided --template-file .aws-sam/build/template.yaml
```
During `sam deploy --guided`, provide:
- **Stack Name**: `cloudpulse-crm`
- **AWS Region**: e.g. `us-east-1`
- **DatabaseUrl**: your Supabase or Amazon RDS `postgresql+psycopg://...` connection string
- **JwtSecretKey**: a long random secret string (e.g. 32+ chars)
- **AllowPublicRegistration**: `true` (for demo/self-signup) or `false` (Admin-only user creation)
- Confirm **Create/resolve ECR repositories** = `Y` and **Allow SAM CLI IAM role creation** = `Y`.

When `sam deploy` completes, note the **Outputs**:
- `ApiGatewayUrl` (e.g. `https://abc123.execute-api.us-east-1.amazonaws.com`)
- `FrontendBucketName`
- `CloudFrontDistributionId`
- `CloudFrontUrl` (e.g. `https://d123456.cloudfront.net`)
- `MlModelsBucketName`

### Step 3: Upload the Trained ML Model to S3
```powershell
aws s3 cp ml/artifacts/lead_conversion_model.joblib s3://<MlModelsBucketName>/models/lead_conversion_model.joblib
```

### Step 4: Initialize Cloud PostgreSQL Schema & Seed Data
Run migrations and seed once from your machine against your cloud PostgreSQL URL:

**PowerShell:**
```powershell
cd backend
$env:DATABASE_URL="postgresql+psycopg://USER:PASSWORD@HOST:5432/DBNAME?sslmode=require"
$env:FLASK_APP="app.py"
flask db upgrade
python seed.py
cd ..
```

### Step 5: Build & Deploy the React Frontend to S3 + CloudFront
Point `VITE_API_BASE_URL` to your `ApiGatewayUrl` + `/api`:

**PowerShell:**
```powershell
cd frontend
$env:VITE_API_BASE_URL="https://abc123.execute-api.us-east-1.amazonaws.com/api"
npm install
npm run build
aws s3 sync dist/ s3://<FrontendBucketName>/ --delete
aws cloudfront create-invalidation --distribution-id <CloudFrontDistributionId> --paths "/*"
cd ..
```

### Step 6: Open & Verify
Open `https://<CloudFrontUrl>` in your browser and verify:
1. Health check: `https://<ApiGatewayUrl>/api/health`
2. Log in with the seeded Admin/Manager/Sales accounts (and **immediately change default passwords** if the deployment is public).
3. Check **Amazon CloudWatch Logs** for `/aws/lambda/...` and **Amazon EventBridge** rule `CrmStaleLeadFollowupRule-*`.

---

## Who Can Access the CRM Once Deployed?
- **Publicly reachable URLs**: By default, both CloudFront (`https://*.cloudfront.net`) and API Gateway (`https://*.execute-api.*.amazonaws.com`) are accessible from anywhere on the internet.
- **Data protection**: Unauthenticated visitors can only load the Login/Register UI. Every `/api/*` data endpoint (Customers, Leads, Predictions, Follow-ups, Analytics, Users, Settings) requires a valid JWT (`Authorization: Bearer <token>`) and enforces RBAC (`Admin`, `Sales Employee`, `Manager`).
- **Important security step before sharing publicly**:
  1. Set `AllowPublicRegistration=false` in SAM parameters so strangers cannot register their own accounts (especially `Admin`).
  2. Change or delete the seeded demo accounts (`admin@cloudcrm.io` / `Admin@123`, etc.) in **User Management**.
  3. Restrict API Gateway `CorsConfiguration.AllowOrigins` in [template.yaml](file:///c:/Users/verma/Desktop/CRM-Project/aws/template.yaml) from `'*'` to your exact `https://<CloudFrontUrl>`.
  4. Optionally restrict CloudFront/API Gateway by IP with AWS WAF or attach an API Gateway JWT Authorizer backed by `CrmUserPool` (Amazon Cognito).
