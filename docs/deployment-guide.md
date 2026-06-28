# RiskFusion AI Deployment Guide

This guide will walk you through deploying your AI engine (backend) to Render, and your React dashboard (frontend) to Vercel.

---

## Step 1: Push your latest changes to GitHub
First, you need to push the deployment configuration we just created (the `render.yaml`, `requirements.txt`, and `config.ts` changes) to your GitHub repository.

Run these commands in your terminal:
```bash
git add .
git commit -m "chore: prepare for production deployment"
git push
```

---

## Step 2: Deploy the Backend to Render

We have already configured a **Render Blueprint** (`render.yaml`) which makes deploying the backend completely automated.

1. Go to your [Render Dashboard](https://dashboard.render.com/).
2. Click **New +** and select **Blueprint**.
3. Connect your GitHub account (if you haven't already) and select the `RiskFusionAI` repository.
4. Render will automatically detect the `render.yaml` file in the root directory.
5. Click **Apply**. 
6. Render will automatically provision a Python Web Service, install your dependencies from `backend/requirements.txt`, and start the FastAPI server.
7. Wait for the deploy to succeed. Once it's live, copy the URL of your new Web Service (it will look something like `https://riskfusion-ai-backend.onrender.com`).

---

## Step 3: Deploy the Frontend to Vercel

Vercel is highly optimized for Vite React applications. 

1. Go to your [Vercel Dashboard](https://vercel.com/dashboard).
2. Click **Add New...** and select **Project**.
3. Import your `RiskFusionAI` GitHub repository.
4. Under the **Framework Preset**, ensure **Vite** is selected.
5. Under **Root Directory**, click edit and select the `frontend` folder.
6. Under **Environment Variables**, add the following variable:
   - **Name**: `VITE_API_URL`
   - **Value**: Paste the URL of your Render backend from Step 2 (e.g., `https://riskfusion-ai-backend.onrender.com`). *Make sure there is no trailing slash.*
7. Click **Deploy**.

Vercel will build your React app and wire it up to your live Render backend!

---

## Step 4: Verify the Deployment
1. Visit the live URL Vercel provided for your frontend.
2. Ensure you see the `Connected - Live Data` green status in the bottom left corner, proving the WebSocket successfully connected to Render.
3. Use your **Simulation Controls** panel to inject a Gas Leak or Permit Violation and ensure the AI successfully flags it in production!

> **Warning:**
> Because your Render backend is using the Free Tier, the server may go to "sleep" after 15 minutes of inactivity. If you open your Vercel frontend and it's stuck on "Loading...", just wait about 30-50 seconds for the Render backend to wake up!
