#!/bin/bash
# ==============================================================================
# Hermes Real Estate AI Dashboard Deployment Script
# Securely deploys Streamlit to Google Cloud Run utilizing GCP Secret Manager.
# ==============================================================================

# Exit immediately if a command exits with a non-zero status
set -euo pipefail

# --- CONFIGURATION VARIABLES ---
PROJECT_ID="real-sate-agent-work-flow"
REGION="us-central1"
SERVICE_NAME="hermes-dashboard"
REPOSITORY_NAME="hermes-repo"

echo "========================================================"
echo "🚀 Initiating Hermes Deployment to Google Cloud Run"
echo "Project: $PROJECT_ID | Region: $REGION"
echo "========================================================"

# 1. Set the active gcloud project
echo "🎯 Setting active gcloud project to $PROJECT_ID..."
gcloud config set project "$PROJECT_ID"

# 2. Enable Required APIs
echo "🔌 Enabling required GCP APIs..."
gcloud services enable \
  run.googleapis.com \
  artifactregistry.googleapis.com \
  cloudbuild.googleapis.com \
  secretmanager.googleapis.com

# 3. Create Artifact Registry Repository if not exists
echo "📦 Setting up Artifact Registry..."
if ! gcloud artifacts repositories describe "$REPOSITORY_NAME" --location="$REGION" &>/dev/null; then
  gcloud artifacts repositories create "$REPOSITORY_NAME" \
    --repository-format=docker \
    --location="$REGION" \
    --description="Docker repository for Hermes CRM Dashboard"
  echo "✅ Created Artifact Registry repository: $REPOSITORY_NAME"
else
  echo "✅ Artifact Registry repository already exists."
fi

# 4. Create Secrets in Secret Manager if they do not exist
echo "🛡️ Configuring Secret Manager secrets..."
SECRETS=(
  "HERMES_GEMINI_API_KEY"
  "HERMES_SUPABASE_URL"
  "HERMES_SUPABASE_KEY"
  "HERMES_GMAIL_TOKEN_JSON"
)

for secret in "${SECRETS[@]}"; do
  if ! gcloud secrets describe "$secret" &>/dev/null; then
    gcloud secrets create "$secret" --replication-policy="automatic"
    echo "🆕 Created secret: $secret"
  else
    echo "✅ Secret $secret already exists."
  fi
done

# Automatically upload local token.json if present
if [ -f "token.json" ]; then
  echo "📥 Found local token.json. Uploading it as a version of HERMES_GMAIL_TOKEN_JSON..."
  gcloud secrets versions add HERMES_GMAIL_TOKEN_JSON --data-file="token.json"
else
  echo "⚠️  No local token.json found. You will need to manually upload it to Secret Manager."
fi

# 5. Grant Service Account access to Secrets
PROJECT_NUMBER=$(gcloud projects describe "$PROJECT_ID" --format="value(projectNumber)")
RUN_SERVICE_ACCOUNT="${PROJECT_NUMBER}-compute@developer.gserviceaccount.com"

echo "🔐 Granting Secret Manager Accessor role to default Compute Service Account: $RUN_SERVICE_ACCOUNT..."
for secret in "${SECRETS[@]}"; do
  gcloud secrets add-iam-policy-binding "$secret" \
    --member="serviceAccount:$RUN_SERVICE_ACCOUNT" \
    --role="roles/secretmanager.secretAccessor" \
    --quiet
done
# 6. Build the container image using Google Cloud Build
echo "🏗️ Building container image with Google Cloud Build..."
IMAGE_TAG="$REGION-docker.pkg.dev/$PROJECT_ID/$REPOSITORY_NAME/$SERVICE_NAME:latest"
gcloud builds submit --tag "$IMAGE_TAG" .

# 7. Deploy to Google Cloud Run mapping Secrets to Environment Variables
echo "🚢 Deploying container to Google Cloud Run..."
gcloud run deploy "$SERVICE_NAME" \
  --image="$IMAGE_TAG" \
  --region="$REGION" \
  --platform="managed" \
  --allow-unauthenticated \
  --set-secrets="GEMINI_API_KEY=HERMES_GEMINI_API_KEY:latest,SUPABASE_URL=HERMES_SUPABASE_URL:latest,SUPABASE_KEY=HERMES_SUPABASE_KEY:latest,GMAIL_TOKEN_JSON=HERMES_GMAIL_TOKEN_JSON:latest"

echo "========================================================"
echo "🎉 Hermes Real Estate CRM Dashboard successfully deployed!"
echo "You can access your Streamlit dashboard from the service URL above."
echo "========================================================"
