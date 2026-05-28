"""
api.py — drop this into your backend/ folder alongside main.py
Run with: uvicorn api:app --reload --port 8000
"""

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
import tempfile, shutil
from pathlib import Path
from typing import Optional

# Import your existing run_analyze function
from main import run_analyze

app = FastAPI(title="Privacy Compliance Auditor API")

# Allow the React dev server (port 5173) and any other origin
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],          # tighten in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/analyze/file")
async def analyze_file(
    file: UploadFile = File(...),
    output_path: Optional[str] = Form(None),
):
    """Accept a CSV/Excel upload, run analysis, return the PDF as a download."""
    allowed = {".csv", ".xlsx", ".xls"}
    suffix = Path(file.filename).suffix.lower()
    if suffix not in allowed:
        raise HTTPException(400, f"Unsupported file type: {suffix}. Use {allowed}")

    with tempfile.TemporaryDirectory() as tmp:
        tmp_file = Path(tmp) / file.filename
        with open(tmp_file, "wb") as f:
            shutil.copyfileobj(file.file, f)

        # Determine output path
        out = Path(output_path) if output_path else None

        try:
            run_analyze(str(tmp_file), str(out) if out else None)
        except Exception as e:
            raise HTTPException(500, str(e))

        # Resolve the actual PDF path (mirrors main.py default logic)
        if not out:
            from config import REPORTS_DIR
            out = REPORTS_DIR / f"compliance_report_{tmp_file.stem}.pdf"

        if not out.exists():
            raise HTTPException(500, "PDF was not created. Check server logs.")

        return FileResponse(
            str(out),
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{out.name}"'},
        )


class MongoRequest(BaseModel):
    uri: str
    output_path: Optional[str] = None


@app.post("/analyze/mongo")
async def analyze_mongo(body: MongoRequest):
    """Accept a MongoDB URI, run analysis, return the PDF as a download."""
    uri = body.uri
    if not (uri.startswith("mongodb://") or uri.startswith("mongodb+srv://")):
        raise HTTPException(400, "URI must start with mongodb:// or mongodb+srv://")

    out = Path(body.output_path) if body.output_path else None

    try:
        run_analyze(uri, str(out) if out else None)
    except Exception as e:
        raise HTTPException(500, str(e))

    if not out:
        from config import REPORTS_DIR
        out = REPORTS_DIR / "compliance_report_mongodb_database.pdf"

    if not out.exists():
        raise HTTPException(500, "PDF was not created. Check server logs.")

    return FileResponse(
        str(out),
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="compliance_report.pdf"'},
    )
