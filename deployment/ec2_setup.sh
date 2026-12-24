#!/usr/bin/env bash
# ==========================================================
# CampusMind AI — Amazon EC2 (Ubuntu 22.04/24.04) Setup Script
# Run as: bash deployment/ec2_setup.sh
# Prerequisites:
#   - EC2 instance with an attached IAM Role (iam_policy_s3_cw.json)
#   - Recommended minimum RAM: 2 GB (t3.small) or 1 GB (t3.micro + 2 GB swap)
#   - Repo copied to /opt/campusmind
# ==========================================================
set -euo pipefail

APP_DIR="/opt/campusmind"
BACKEND_DIR="$APP_DIR/backend"

echo "[1/6] Updating system packages..."
sudo apt-get update -y
sudo apt-get install -y python3 python3-venv python3-pip nginx

echo "[2/6] Creating swap file (2 GB) if none exists (helps t3.micro/t3.small run embeddings)..."
if ! swapon --show | grep -q "/swapfile"; then
  sudo fallocate -l 2G /swapfile
  sudo chmod 600 /swapfile
  sudo mkswap /swapfile
  sudo swapon /swapfile
  echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
fi

echo "[3/6] Creating persistent log and data directories..."
sudo mkdir -p /var/log/campusmind "$BACKEND_DIR/data" "$BACKEND_DIR/uploads"
sudo chown -R ubuntu:ubuntu /var/log/campusmind "$APP_DIR"

echo "[4/6] Setting up Python virtual environment and installing dependencies..."
python3 -m venv "$BACKEND_DIR/.venv"
"$BACKEND_DIR/.venv/bin/pip" install --upgrade pip
"$BACKEND_DIR/.venv/bin/pip" install -r "$BACKEND_DIR/requirements.txt"

if [ ! -f "$BACKEND_DIR/.env" ]; then
  cp "$BACKEND_DIR/.env.example" "$BACKEND_DIR/.env"
  echo "IMPORTANT: Edit $BACKEND_DIR/.env to set ADMIN_API_KEY, CORS_ORIGINS, S3_BUCKET_NAME, and LLM_PROVIDER."
fi

echo "[5/6] Installing systemd service..."
sudo cp "$APP_DIR/deployment/campusmind.service" /etc/systemd/system/campusmind.service
sudo systemctl daemon-reload
sudo systemctl enable campusmind
sudo systemctl restart campusmind

echo "[6/6] Configuring Nginx reverse proxy..."
sudo cp "$APP_DIR/deployment/nginx_campusmind.conf" /etc/nginx/sites-available/campusmind
sudo ln -sf /etc/nginx/sites-available/campusmind /etc/nginx/sites-enabled/campusmind
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t
sudo systemctl restart nginx

echo "Setup complete! Check status with: sudo systemctl status campusmind"
echo "Test health check with: curl http://127.0.0.1:8000/health"
