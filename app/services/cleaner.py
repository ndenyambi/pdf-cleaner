from __future__ import annotations

import os
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import List

import cv2
import img2pdf
import numpy as np
from pdf2image import convert_from_path
from PIL import Image

from app.utils.images import CleanOptions, clean_page


@dataclass(frozen=True)
class CleanResult:
    output_pdf_path: Path
    pages: int


def _pil_to_bgr(pil_img: Image.Image) -> np.ndarray:
    rgb = np.array(pil_img.convert("RGB"))
    return cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)


def _bgr_to_pil(img_bgr: np.ndarray) -> Image.Image:
    rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
    return Image.fromarray(rgb)


def clean_pdf(
    input_pdf_path: Path,
    output_dir: Path,
    tmp_dir: Path,
    opts: CleanOptions,
    dpi: int = 220,
) -> CleanResult:
    output_dir.mkdir(parents=True, exist_ok=True)
    tmp_dir.mkdir(parents=True, exist_ok=True)

    job_id = uuid.uuid4().hex
    page_imgs: List[Path] = []

    # 1) Render PDF pages to PIL images
    pil_pages = convert_from_path(str(input_pdf_path), dpi=dpi)

    # 2) Process each page
    for i, pil_img in enumerate(pil_pages, start=1):
        bgr = _pil_to_bgr(pil_img)
        cleaned_bgr = clean_page(bgr, opts)
        cleaned_pil = _bgr_to_pil(cleaned_bgr)

        page_path = tmp_dir / f"{job_id}_page_{i:04d}.jpg"
        cleaned_pil.save(page_path, format="JPEG", quality=92, optimize=True)
        page_imgs.append(page_path)

    # 3) Rebuild PDF (image-based)
    output_pdf_path = output_dir / f"cleaned_{job_id}.pdf"
    with open(output_pdf_path, "wb") as f:
        f.write(img2pdf.convert([str(p) for p in page_imgs]))

    # 4) Cleanup tmp images
    for p in page_imgs:
        try:
            p.unlink()
        except OSError:
            pass

    return CleanResult(output_pdf_path=output_pdf_path, pages=len(pil_pages))
