# CampusMind AI — AWS Deployment Guide (AWS Only)

This guide deploys **CampusMind AI** exclusively on **Amazon Web Services (AWS)**:
- **Amazon S3** — Static frontend hosting + private PDF document storage
- **Amazon CloudFront** — Global HTTPS delivery for the frontend
- **Amazon EC2** — FastAPI + Uvicorn backend hosting (persistent SQLite & ChromaDB on EBS)
- **AWS IAM** — Least-privilege EC2 IAM Role (no hardcoded AWS credentials)
- **Amazon CloudWatch** — Log collection, health monitoring, and alarms

> [!WARNING]
> **Cost Notice:** Do NOT provision paid AWS resources without reviewing the estimates below and confirming your budget. Always set an **AWS Budget Alert** (e.g., \$5/month) before deploying.

---

## 1. Estimated Monthly Cost (ap-south-1 Mumbai)

| AWS Service | Free Tier / Demo Option | Est. Monthly Cost (after Free Tier) | Notes |
| --- | --- | --- | --- |
| **EC2** (`t3.small`, 2 vCPU, 2 GB RAM) | Not Free Tier (use `t2.micro`/`t3.micro` + 2 GB swap for Free Tier demo) | ~\$15/month (`t3.micro`: ~\$8.50/month) | `t3.small` recommended for smooth Sentence Transformer inference |
| **EBS Volume** (`gp3`, 20 GB) | 30 GB Free Tier (12 months) | ~\$1.80/month | Persists SQLite (`campusmind.db`) & ChromaDB (`chroma_db/`) |
| **S3** (Frontend + PDFs, < 1 GB) | 5 GB Free Tier (12 months) | < \$0.10/month | Very low cost for student demos |
| **CloudFront** (< 10 GB transfer) | 1 TB/month Always Free | \$0.00 | Includes free HTTPS on `*.cloudfront.net` |
| **CloudWatch Logs & Alarms** | 5 GB logs + 10 alarms Free Tier | \$0.00 | Basic logs & CPU/health alarms |
| **LLM API** (`extractive` / Ollama / Gemini / OpenAI) | \$0.00 in `extractive` mode | Pay-per-token if enabled | Default `extractive` mode costs \$0 |

**Total for Free Tier demo:** **\$0.00/month** (using `t3.micro` + 2 GB swap + `extractive` mode).  
**Total for smoother always-on deployment:** **~\$16–\$18/month**.

---

## 2. Architecture Overview

```text
Student / Admin Browser
        │
        ├── HTTPS ──► Amazon CloudFront ──► Amazon S3 (private frontend bucket via OAC)
        │
        └── HTTPS ──► Nginx (EC2) ──► FastAPI / Uvicorn (127.0.0.1:8000)
                                          │
                                          ├── SQLite + ChromaDB (persistent EBS volume)
                                          ├── Amazon S3 (private PDF documents bucket via IAM Role)
                                          └── Amazon CloudWatch (logs & monitoring)
```

---

## 3. Step 1 — Create Two Private S3 Buckets

Use globally unique names in `ap-south-1` (Mumbai):

1. **Frontend bucket:** e.g., `campusmind-ai-frontend-<your-id>`
   - Keep **Block all public access = ON** (CloudFront accesses it via Origin Access Control).
2. **Documents bucket:** e.g., `campusmind-ai-documents-<your-id>`
   - Keep **Block all public access = ON**.
   - Enable **Default encryption (SSE-S3)**.
   - Recommended: Enable **Versioning** to protect against accidental deletions.

---

## 4. Step 2 — Create IAM Role for EC2 (No Hardcoded Keys!)

1. Go to **IAM → Policies → Create Policy → JSON**.
2. Paste `deployment/iam_policy_s3_cw.json` and replace `YOUR_DOCUMENTS_BUCKET_NAME` with your documents bucket name.
3. Name the policy `CampusMindEC2Policy`.
4. Go to **IAM → Roles → Create Role → AWS Service → EC2**.
5. Attach `CampusMindEC2Policy` (and `CloudWatchAgentServerPolicy` if shipping logs via CloudWatch Agent).
6. Name the role `CampusMindEC2Role`.

`boto3` inside `backend/app/services/storage_service.py` automatically uses this IAM Role. Never create or paste IAM access keys into `.env` or code.

---

## 5. Step 3 — Launch Amazon EC2 & Deploy Backend

1. Launch an **Ubuntu 24.04 LTS** EC2 instance:
   - Demo/Free Tier: `t3.micro` (1 GB RAM; setup script adds 2 GB swap)
   - Recommended: `t3.small` (2 GB RAM)
   - Storage: 20 GB `gp3` EBS volume (holds persistent SQLite & ChromaDB)
   - IAM Instance Profile: `CampusMindEC2Role`
   - Security Group inbound rules:
     - `SSH (22)` → **My IP only**
     - `HTTP (80)` → `0.0.0.0/0` (for Let's Encrypt validation / Nginx)
     - `HTTPS (443)` → `0.0.0.0/0`
     - Do **NOT** expose port `8000` publicly.
2. Copy the repository to `/opt/campusmind` (via `git clone` or `scp`).
3. Run the automated setup script:
   ```bash
   cd /opt/campusmind
   bash deployment/ec2_setup.sh
   ```
4. Configure `/opt/campusmind/backend/.env`:
   ```env
   APP_ENV=production
   ADMIN_API_KEY=<strong-random-secret>
   CORS_ORIGINS=https://YOUR_CLOUDFRONT_DOMAIN.cloudfront.net
   USE_S3=true
   S3_BUCKET_NAME=campusmind-ai-documents-<your-id>
   AWS_REGION=ap-south-1
   LLM_PROVIDER=extractive
   ```
5. Seed the sample PDFs (optional for demo):
   ```bash
   cd /opt/campusmind/backend
   source .venv/bin/activate
   python seed_knowledge_base.py
   ```
6. Restart the service and verify:
   ```bash
   sudo systemctl restart campusmind
   curl http://127.0.0.1:8000/health
   ```
7. **Enable HTTPS on the backend API:**
   - Recommended: Point a custom domain (e.g., `api.yourcollege.edu.in`) to the EC2 Elastic IP, update `server_name` in `/etc/nginx/sites-available/campusmind`, and run:
     ```bash
     sudo apt-get install -y certbot python3-certbot-nginx
     sudo certbot --nginx -d api.yourcollege.edu.in
     ```
   - *(Note: Browsers block HTTP API calls from an HTTPS CloudFront page due to Mixed Content. Use HTTPS on your API domain or place an API origin behavior in CloudFront.)*

---

## 6. Step 4 — Deploy Frontend to S3 & CloudFront

1. Edit `frontend/js/config.js` and set `API_BASE_URL` to your HTTPS backend endpoint (NO API keys here!):
   ```js
   window.CAMPUSMIND_CONFIG = {
     API_BASE_URL: "https://api.yourcollege.edu.in",
     MAX_UPLOAD_SIZE_MB: 10,
   };
   ```
2. Upload the static frontend files to S3:
   ```bash
   aws s3 sync frontend/ s3://campusmind-ai-frontend-<your-id>/ --delete
   ```
3. Create a **CloudFront Distribution**:
   - **Origin domain:** select your frontend S3 bucket
   - **Origin access:** **Origin access control settings (OAC)** → create OAC
   - **Default root object:** `index.html`
   - **Viewer protocol policy:** **Redirect HTTP to HTTPS**
   - After creation, click **Copy policy** and paste the generated bucket policy into your frontend S3 bucket permissions.
4. Update `CORS_ORIGINS` in `/opt/campusmind/backend/.env` with your exact `https://<id>.cloudfront.net` URL and restart `campusmind`.
5. After future frontend updates, invalidate cache:
   ```bash
   aws cloudfront create-invalidation --distribution-id <DIST_ID> --paths "/*"
   ```

---

## 7. Step 5 — CloudWatch Monitoring

1. **Install CloudWatch Agent** on EC2 to stream `/var/log/campusmind/api.log` and `/var/log/campusmind/api-error.log` into log group `/campusmind/backend`.
2. **Create CloudWatch Alarms:**
   - EC2 `CPUUtilization > 80%` for 5 minutes.
   - EC2 `StatusCheckFailed >= 1`.
   - Optional: AWS Lambda or CloudWatch Synthetics canary pinging `https://api.yourcollege.edu.in/health` every 5 minutes (note: Synthetics canaries have a small per-run cost after Free Tier).
3. **Persistence Backup:** Enable periodic EBS snapshots (AWS Data Lifecycle Manager) so SQLite tickets and ChromaDB embeddings are safely backed up.

---

## 8. Security Checklist Before Demo / Viva

- [ ] Changed default `ADMIN_API_KEY` to a strong random string
- [ ] `CORS_ORIGINS` restricted to exact CloudFront domain (no `*`)
- [ ] Zero OpenAI/Gemini/AWS keys inside `frontend/`
- [ ] Both S3 buckets have **Block Public Access = ON**
- [ ] EC2 uses IAM Role (`CampusMindEC2Role`) with least privilege
- [ ] Port `8000` closed in EC2 Security Group (Nginx handles 80/443)
- [ ] Demo data contains zero real student personal information
- [ ] Stop/terminate EC2 instance after demo if you want to avoid ongoing charges
