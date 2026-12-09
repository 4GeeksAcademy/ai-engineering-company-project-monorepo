# Brasaland Backoffice — Supplier Directory

A lightweight internal procurement dashboard built with React, TypeScript, and Vite. It reads and updates live supplier data through the FastAPI backend; it does not contain mock supplier records.

## Requirements

- Node.js 18+ and npm
- The Brasaland supplier API running at `http://127.0.0.1:8000`

## Install and run

From this directory:

```bash
npm install
npm run dev
```

Open the URL printed by Vite (by default `http://localhost:5173`). Vite listens on `0.0.0.0:5173`, which also works with GitHub Codespaces port forwarding. Frontend API requests use relative `/api` paths; Vite forwards them to `http://127.0.0.1:8000` and removes the `/api` prefix.

Start the backend in a separate terminal from `services/api`:

```bash
uv run uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

## Production build

```bash
npm run build
npm run preview
```
