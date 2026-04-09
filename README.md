# ICP Automation Dashboard

This project now includes:

- A FastAPI backend for company analysis jobs
- A Vue 3 + TypeScript SaaS-style dashboard frontend

## Backend

Run the API server from the project root:

```bash
uv run python main.py
```

The backend starts at `http://127.0.0.1:8000`.

## Frontend (Vue + TypeScript)

Open a second terminal and run:

```bash
cd frontend
npm install
npm run dev
```

The dashboard runs at `http://127.0.0.1:5173`.

## Dashboard Flow

1. Enter only company name and website.
2. Click **Run Analysis**.
3. The UI polls live status and shows:
	- Current job progress
	- Summary
	- Full ICP report JSON fields
4. Completed reports are listed in the saved company history panel.
