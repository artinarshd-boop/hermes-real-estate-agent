# ==============================================================================
# Hermes Real Estate AI Dashboard Deployment Script (PowerShell for Windows)
# Securely deploys Streamlit to Google Cloud Run utilizing GCP Secret Manager.
# ==============================================================================

$ErrorActionPreference = "Stop"

# --- CONFIGURATION VARIABLES ---
$PROJECT_ID = "real-sate-agent-work-flow"
$REGION = "us-central1"
$SERVICE_NAME = "hermes-dashboard"
$REPOSITORY_NAME = "hermes-repo"

Write-Host "========================================================" -ForegroundColor Cyan
Write-Host "Initiating Hermes Deployment to Google Cloud Run (PowerShell)" -ForegroundColor Cyan
Write-Host "Project: $PROJECT_ID | Region: $REGION" -ForegroundColor Cyan
Write-Host "========================================================" -ForegroundColor Cyan

# 1. Set the active gcloud project
Write-Host "Setting active gcloud project to $PROJECT_ID..." -ForegroundColor Yellow
gcloud config set project $PROJECT_ID
if ($LASTEXITCODE -ne 0) { Throw "Failed to set active gcloud project." }

# 2. Enable Required APIs
Write-Host "Enabling required GCP APIs..." -ForegroundColor Yellow
gcloud services enable `
  run.googleapis.com `
  artifactregistry.googleapis.com `
  cloudbuild.googleapis.com `
  secretmanager.googleapis.com
if ($LASTEXITCODE -ne 0) { Throw "Failed to enable required GCP APIs." }

# 3. Create Artifact Registry Repository if not exists
Write-Host "Setting up Artifact Registry..." -ForegroundColor Yellow
$oldPreference = $ErrorActionPreference
$ErrorActionPreference = "SilentlyContinue"
$repoCheck = gcloud artifacts repositories describe $REPOSITORY_NAME --location=$REGION 2>&1
$ErrorActionPreference = $oldPreference

if ($repoCheck -match "NOT_FOUND" -or $repoCheck -match "Failed" -or $LASTEXITCODE -ne 0) {
    gcloud artifacts repositories create $REPOSITORY_NAME `
      --repository-format=docker `
      --location=$REGION `
      --description="Docker repository for Hermes CRM Dashboard"
    if ($LASTEXITCODE -ne 0) { Throw "Failed to create Artifact Registry repository." }
    Write-Host "Created Artifact Registry repository: $REPOSITORY_NAME" -ForegroundColor Green
} else {
    Write-Host "Artifact Registry repository already exists." -ForegroundColor Green
}

# 4. Create Secrets in Secret Manager if they do not exist
Write-Host "Configuring Secret Manager secrets..." -ForegroundColor Yellow
$secrets = @(
  "HERMES_GEMINI_API_KEY",
  "HERMES_SUPABASE_URL",
  "HERMES_SUPABASE_KEY",
  "HERMES_GMAIL_TOKEN_JSON"
)

foreach ($secret in $secrets) {
    $oldPreference = $ErrorActionPreference
    $ErrorActionPreference = "SilentlyContinue"
    $secretCheck = gcloud secrets describe $secret 2>&1
    $ErrorActionPreference = $oldPreference

    if ($secretCheck -match "NOT_FOUND" -or $secretCheck -match "Failed" -or $LASTEXITCODE -ne 0) {
        gcloud secrets create $secret --replication-policy="automatic"
        if ($LASTEXITCODE -ne 0) { Throw "Failed to create secret: $secret" }
        Write-Host "Created secret: $secret" -ForegroundColor Green
    } else {
        Write-Host "Secret $secret already exists." -ForegroundColor Green
    }
}

# Automatically upload local token.json if present
if (Test-Path "token.json") {
    Write-Host "Found local token.json. Uploading it as a version of HERMES_GMAIL_TOKEN_JSON..." -ForegroundColor Yellow
    gcloud secrets versions add HERMES_GMAIL_TOKEN_JSON --data-file="token.json"
    if ($LASTEXITCODE -ne 0) { Throw "Failed to upload token.json to Secret Manager." }
} else {
    Write-Host "No local token.json found. You will need to manually upload it to Secret Manager." -ForegroundColor Red
}

# 5. Grant Service Account access to Secrets
$PROJECT_NUMBER = (gcloud projects describe $PROJECT_ID --format="value(projectNumber)").Trim()
$RUN_SERVICE_ACCOUNT = "${PROJECT_NUMBER}-compute@developer.gserviceaccount.com"

# Grant Secret Access
Write-Host "Granting Secret Manager Accessor role to Compute Service Account: $RUN_SERVICE_ACCOUNT..." -ForegroundColor Yellow
foreach ($secret in $secrets) {
    gcloud secrets add-iam-policy-binding $secret `
      --member="serviceAccount:$RUN_SERVICE_ACCOUNT" `
      --role="roles/secretmanager.secretAccessor" `
      --quiet
    if ($LASTEXITCODE -ne 0) { Throw "Failed to bind IAM policy for secret: $secret" }
}

# 6. Build the container image using Google Cloud Build
Write-Host "Building container image with Google Cloud Build..." -ForegroundColor Yellow
$IMAGE_TAG = "$($REGION)-docker.pkg.dev/$($PROJECT_ID)/$($REPOSITORY_NAME)/$($SERVICE_NAME):latest"
gcloud builds submit --tag $IMAGE_TAG .
if ($LASTEXITCODE -ne 0) { Throw "Cloud Build compilation failed. Please resolve permissions/code issues and try again." }

# 7. Deploy to Google Cloud Run mapping Secrets to Environment Variables
Write-Host "Deploying container to Google Cloud Run..." -ForegroundColor Yellow
gcloud run deploy $SERVICE_NAME `
  --image=$IMAGE_TAG `
  --region=$REGION `
  --platform="managed" `
  --allow-unauthenticated `
  --set-secrets="GOOGLE_API_KEY=HERMES_GEMINI_API_KEY:latest,SUPABASE_URL=HERMES_SUPABASE_URL:latest,SUPABASE_KEY=HERMES_SUPABASE_KEY:latest,GMAIL_TOKEN_JSON=HERMES_GMAIL_TOKEN_JSON:latest"
if ($LASTEXITCODE -ne 0) { Throw "Cloud Run deployment failed." }

Write-Host "========================================================" -ForegroundColor Green
Write-Host "Hermes Real Estate CRM Dashboard successfully deployed!" -ForegroundColor Green
Write-Host "========================================================" -ForegroundColor Green
