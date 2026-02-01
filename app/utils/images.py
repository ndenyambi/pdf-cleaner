from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional, Tuple

import cv2
import numpy as np


@dataclass(frozen=True)
class CleanOptions:
    mode: str = "color"  # "color" | "gray" | "bw"
    target_long_edge: int = 1800  # resize for stable contour detection
    do_perspective: bool = True
    do_deskew: bool = True


def _resize_long_edge(img: np.ndarray, target_long_edge: int) -> np.ndarray:
    h, w = img.shape[:2]
    long_edge = max(h, w)
    if long_edge <= target_long_edge:
        return img
    scale = target_long_edge / float(long_edge)
    return cv2.resize(img, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)


def _order_quad(pts: np.ndarray) -> np.ndarray:
    # pts shape: (4,2)
    s = pts.sum(axis=1)
    diff = np.diff(pts, axis=1).reshape(-1)
    tl = pts[np.argmin(s)]
    br = pts[np.argmax(s)]
    tr = pts[np.argmin(diff)]
    bl = pts[np.argmax(diff)]
    return np.array([tl, tr, br, bl], dtype=np.float32)


def _four_point_transform(img: np.ndarray, quad: np.ndarray) -> np.ndarray:
    quad = _order_quad(quad.astype(np.float32))

    (tl, tr, br, bl) = quad
    widthA = np.linalg.norm(br - bl)
    widthB = np.linalg.norm(tr - tl)
    maxW = int(max(widthA, widthB))

    heightA = np.linalg.norm(tr - br)
    heightB = np.linalg.norm(tl - bl)
    maxH = int(max(heightA, heightB))

    dst = np.array(
        [[0, 0], [maxW - 1, 0], [maxW - 1, maxH - 1], [0, maxH - 1]],
        dtype=np.float32,
    )

    M = cv2.getPerspectiveTransform(quad, dst)
    warped = cv2.warpPerspective(img, M, (maxW, maxH), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    return warped


def _find_document_quad(img_bgr: np.ndarray) -> Optional[np.ndarray]:
    # Work on a smaller copy for contour finding
    small = _resize_long_edge(img_bgr, 1200)
    gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)

    gray = cv2.GaussianBlur(gray, (5, 5), 0)
    edges = cv2.Canny(gray, 40, 120)

    edges = cv2.dilate(edges, np.ones((3, 3), np.uint8), iterations=2)
    edges = cv2.erode(edges, np.ones((3, 3), np.uint8), iterations=1)

    cnts, _ = cv2.findContours(edges, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    if not cnts:
        return None

    cnts = sorted(cnts, key=cv2.contourArea, reverse=True)[:10]
    for c in cnts:
        peri = cv2.arcLength(c, True)
        approx = cv2.approxPolyDP(c, 0.02 * peri, True)
        if len(approx) == 4 and cv2.contourArea(approx) > 0.15 * (small.shape[0] * small.shape[1]):
            quad_small = approx.reshape(4, 2).astype(np.float32)

            # Scale quad back to original image coordinates
            scale = img_bgr.shape[1] / float(small.shape[1])
            quad = quad_small * scale
            return quad

    return None


def _estimate_skew_angle(gray: np.ndarray) -> float:
    # Estimate skew angle from text-like edges (rough but effective)
    edges = cv2.Canny(gray, 50, 150)
    lines = cv2.HoughLinesP(edges, 1, np.pi / 180, threshold=120, minLineLength=gray.shape[1] // 3, maxLineGap=20)
    if lines is None:
        return 0.0

    angles = []
    for x1, y1, x2, y2 in lines.reshape(-1, 4):
        angle = math.degrees(math.atan2((y2 - y1), (x2 - x1)))
        if -45 < angle < 45:
            angles.append(angle)

    if not angles:
        return 0.0

    return float(np.median(angles))


def _rotate(img: np.ndarray, angle_deg: float) -> np.ndarray:
    if abs(angle_deg) < 0.2:
        return img
    h, w = img.shape[:2]
    center = (w // 2, h // 2)
    M = cv2.getRotationMatrix2D(center, angle_deg, 1.0)
    return cv2.warpAffine(img, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


def _normalize_background(gray: np.ndarray) -> np.ndarray:
    # Remove uneven lighting: estimate background via morphological close + divide
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31))
    bg = cv2.morphologyEx(gray, cv2.MORPH_CLOSE, kernel)
    # avoid division by zero
    norm = cv2.divide(gray, bg, scale=255)
    return norm


def clean_page(img_bgr: np.ndarray, opts: CleanOptions) -> np.ndarray:
    """
    Returns a processed BGR image (even for gray/bw modes we output BGR for easy PDF rebuild).
    """
    # 1) Optional perspective correction
    if opts.do_perspective:
        quad = _find_document_quad(img_bgr)
        if quad is not None:
            img_bgr = _four_point_transform(img_bgr, quad)

    # 2) Resize for stable processing (keep quality decent)
    img_bgr = _resize_long_edge(img_bgr, opts.target_long_edge)

    # 3) Convert to gray for most cleaning steps
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)

    # 4) Deskew (optional)
    if opts.do_deskew:
        angle = _estimate_skew_angle(gray)
        img_bgr = _rotate(img_bgr, angle)
        gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)

    # 5) Normalize background / lighting → whiter paper
    norm = _normalize_background(gray)

    # 6) Denoise a bit
    norm = cv2.bilateralFilter(norm, d=7, sigmaColor=50, sigmaSpace=50)

    # 7) Contrast boost (CLAHE)
    clahe = cv2.createCLAHE(clipLimit=2.2, tileGridSize=(8, 8))
    norm = clahe.apply(norm)

    if opts.mode == "bw":
        # Adaptive threshold → classic scanned B/W look
        bw = cv2.adaptiveThreshold(
            norm,
            255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY,
            31,
            10,
        )
        return cv2.cvtColor(bw, cv2.COLOR_GRAY2BGR)

    if opts.mode == "gray":
        return cv2.cvtColor(norm, cv2.COLOR_GRAY2BGR)

    # "color" mode: keep original colors but improve background + sharpness
    # Combine normalized gray as illumination guide with original via simple blend
    color = img_bgr.copy()

    # Unsharp mask for crisp text
    blur = cv2.GaussianBlur(color, (0, 0), 1.2)
    sharp = cv2.addWeighted(color, 1.25, blur, -0.25, 0)

    return sharp
