from __future__ import annotations

from pathlib import Path
from typing import Literal, Optional

from fastapi import FastAPI, File, UploadFile, HTTPException, Query
from fastapi.responses import JSONResponse

from app.services.cleaner import clean_pdf
from app.utils.images import CleanOptions

APP_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = APP_ROOT / "outputs"
TMP_DIR = APP_ROOT / "tmp"

app = FastAPI(title="PDF Cleaner API", version="1.0.0")


@app.post("/clean")
async def clean_endpoint(
    file: UploadFile = File(...),
    mode: Literal["color", "gray", "bw"] = Query("bw"),
    dpi: int = Query(220, ge=120, le=400),
    perspective: bool = Query(True),
    deskew: bool = Query(True),
):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Please upload a PDF file")

    TMP_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    input_path = TMP_DIR / f"input_{file.filename}"
    try:
        content = await file.read()
        input_path.write_bytes(content)

        result = clean_pdf(
            input_pdf_path=input_path,
            output_dir=OUTPUT_DIR,
            tmp_dir=TMP_DIR,
            opts=CleanOptions(mode=mode, do_perspective=perspective, do_deskew=deskew),
            dpi=dpi,
        )

        return JSONResponse(
            {
                "ok": True,
                "pages": result.pages,
                "output_file": str(result.output_pdf_path),
            }
        )
    finally:
        try:
            input_path.unlink()
        except OSError:
            pass
