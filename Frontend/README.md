# Privacy Compliance Auditor — Frontend

React SPA for the Privacy Compliance Auditor backend.

## Project structure

```
your-project/
├── backend/
│   ├── main.py           ← your existing file
│   ├── pdf_generator.py  ← your existing file
│   ├── report_schema.py  ← your existing file
│   ├── api.py            ← NEW: copy from this zip
│   └── ...
└── frontend/             ← this folder
    ├── src/
    ├── package.json
    └── vite.config.js
```

## Backend setup

1. Copy `api.py` into your `backend/` folder (next to `main.py`).

2. Install FastAPI and uvicorn if you haven't:
   ```bash
   pip install fastapi uvicorn python-multipart
   ```

3. Start the API server:
   ```bash
   cd backend/
   uvicorn api:app --reload --port 8000
   ```

4. Test it's working:
   ```
   curl http://localhost:8000/health
   # → {"status":"ok"}
   ```

## Frontend setup

```bash
cd frontend/
npm install
npm run dev
```

Open [http://localhost:5173](http://localhost:5173)

## How PDF download works

When the backend runs `run_analyze()`, it saves the PDF to disk and then
`FileResponse` streams it back to the browser. The frontend receives it as a
blob, creates an object URL, and shows:

- **Download PDF** — triggers a browser file-save dialog
- **Preview in Browser** — opens the PDF in a new tab using the browser's built-in PDF viewer
- **Inline preview** — renders the PDF in an `<iframe>` directly in the page

## Production build

```bash
npm run build        # outputs to dist/
```

Serve `dist/` with nginx, Vercel, or any static host.
Point your CORS config in `api.py` to your production domain instead of `"*"`.
