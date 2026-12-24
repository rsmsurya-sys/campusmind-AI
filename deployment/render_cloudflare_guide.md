# CampusMind AI — Render + Cloudflare Pages Quick Demo Guide

Use this **free 5-minute demo deployment** when you want a live shareable link (`*.pages.dev` + `*.onrender.com`).

> [!NOTE]
> - **Render Free Tier (512 MB RAM)** works smoothly with our lightweight mode (`requirements-render.txt` + `VECTOR_STORE_BACKEND=json_numpy` + `EMBEDDING_PROVIDER=auto` — uses **<100 MB RAM** and auto-seeds all 7 MCE PDFs on startup!).
> - Render Free Tier resets local files when sleeping, so uploaded PDFs/tickets persist only until the next sleep/redeploy (perfect for a live demo!).
> - For your final **AWS-only** submission, use [aws_deployment_guide.md](aws_deployment_guide.md) (`EC2 + S3 + CloudFront + IAM + CloudWatch`).

---

## Step 1 — Deploy Backend on Render (3 Minutes)

1. Go to **[render.com](https://render.com/)** and sign in with **GitHub**.
2. Click **New + → Blueprint** (or **Web Service**).
3. Select your repository: **`rsmsurya-sys/campusmind-AI`**.
4. Render automatically detects **`render.yaml`** with:
   - **Root Directory:** `backend`
   - **Build Command:** `pip install --no-cache-dir -r requirements-render.txt`
   - **Start Command:** `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - **Auto-seed:** `AUTO_SEED_ON_EMPTY=true` (automatically loads all 7 MCE PDFs on boot!)
   - **Admin Login:** `admin` / `MCE` *(change `ADMIN_PASSWORD` in Render env vars if public)*
5. *(Optional for even better Tamil + AI summaries)* Add your free Google AI Studio key in Render **Environment Variables**:
   - `GEMINI_API_KEY=<your-key>`
   - `LLM_PROVIDER=gemini`
   - `LLM_MODEL=gemini-2.0-flash`
6. Click **Apply / Deploy** and wait ~2 minutes.
7. Copy your live backend URL (example: **`https://campusmind-ai-backend.onrender.com`**).
8. Verify by opening **`https://campusmind-ai-backend.onrender.com/health`** — you should see `"status": "healthy"` and `"chunks_indexed": 43`!

---

## Step 2 — Point Frontend to Your Render Backend

Open **`frontend/js/config.js`** line 15 and replace `""` with your exact Render URL *(no trailing slash)*:

```js
const API_OVERRIDE = "https://campusmind-ai-backend.onrender.com";
```

Commit & push this change to GitHub:
```powershell
git add frontend/js/config.js
git commit -m "Point frontend API_OVERRIDE to Render backend"
git push origin main
```

---

## Step 3 — Deploy Frontend on Cloudflare Pages (2 Minutes)

1. Go to **[dash.cloudflare.com](https://dash.cloudflare.com/) → Workers & Pages → Create → Pages → Connect to Git**.
2. Select **`rsmsurya-sys/campusmind-AI`**.
3. Use these exact build settings:
   - **Framework preset:** `None`
   - **Build command:** *(leave empty)*
   - **Build output directory:** **`frontend`**
4. Click **Save and Deploy**.
5. Copy your live frontend URL (example: **`https://campusmind-ai.pages.dev`**).

---

## Step 4 — Connect CORS on Render

1. Go back to **Render → your backend service → Environment**.
2. Set **`CORS_ORIGINS`** to your exact Cloudflare Pages URL (no trailing slash):
   ```env
   CORS_ORIGINS=https://campusmind-ai.pages.dev
   ```
3. Click **Save Changes** (Render auto-restarts in ~20 seconds).

---

## Demo Ready!
Open **`https://campusmind-ai.pages.dev`** and test:
- **Student Chat:** Ask English & தமிழ் questions about Mahendra College of Engineering (MCE).
- **Support Tickets:** Submit a ticket & track it by ID (`CM-2026-XXXXXX`).
- **Admin Portal:** Sign in with **`admin`** / **`MCE`** to view analytics & upload PDFs!

*(Tip: Render Free sleeps after 15 min idle — open `/health` once 30 seconds before your presentation so it wakes up instantly!)*
