"""
Floor Plan Analyzer — Computer Vision Based Room Detection
===========================================================
Uses OpenCV to detect and classify rooms from uploaded floor plan images.

Algorithm:
  1. Preprocess: grayscale → blur → adaptive threshold (walls = black, rooms = white)
  2. Morphological close: seal tiny doorway gaps so each room becomes a closed region
  3. Contour detection: find all enclosed white regions
  4. Filter: remove exterior (largest region) and noise (too small)
  5. Classify rooms: by relative area rank and aspect ratio
  6. Scale: convert pixel areas → sqft using user-supplied total area
"""

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter
import io, math, logging
from typing import List, Dict, Tuple, Optional

logger = logging.getLogger(__name__)

# ── Try to import OpenCV ─────────────────────────────────────────────────────
try:
    import cv2
    HAS_OPENCV = True
except ImportError:
    HAS_OPENCV = False
    logger.warning("opencv-python-headless not found. Install it for accurate floor plan analysis.")


# ── Classification table ─────────────────────────────────────────────────────
# Rooms are sorted by area (rank 0 = largest). Aspect ratio = min_dim/max_dim.
# A room with aspect < 0.35 is treated as elongated (balcony / corridor).

_CLASSIFICATION = [
    # (rank,  area_ratio_min, elongated, room_type,  name_fn)
    (0,  0.20, False, "living",   lambda n: "Living Room"),
    (1,  0.12, False, "bedroom",  lambda n: "Master Bedroom"),
    (2,  0.08, False, "bedroom",  lambda n: "Bedroom 2"),
    (3,  0.06, False, "bedroom",  lambda n: "Bedroom 3"),
    (4,  0.05, False, "kitchen",  lambda n: "Kitchen"),
    (5,  0.03, False, "dining",   lambda n: "Dining Room"),
    (99, 0.00, True,  "balcony",  lambda n: "Balcony"),
    (99, 0.00, False, "bathroom", lambda n: f"Bathroom {n}"),
]


# ============================================================================
# Public API
# ============================================================================

class FloorPlanAnalysisResult:
    """Result returned by analyze_floor_plan()."""

    def __init__(self, rooms: List[Dict], confidence: float,
                 detected_count: int, annotated_image: Optional[bytes] = None):
        self.rooms          = rooms            # list of dicts: Name, Type, Area (sqft), Floor
        self.confidence     = confidence       # 0.0 – 1.0
        self.detected_count = detected_count   # raw contours found before classification
        self.annotated_image = annotated_image # PNG bytes of image with colored overlays


def analyze_floor_plan(
    image_bytes: bytes,
    total_sqft: float = 1200.0,
    floor_number: int = 1,
) -> FloorPlanAnalysisResult:
    """
    Main entry point. Accepts raw image bytes and returns a FloorPlanAnalysisResult.

    Parameters
    ----------
    image_bytes : bytes
        Raw bytes of the uploaded floor plan image (JPG / PNG / BMP).
    total_sqft : float
        Total carpet area of the flat / floor in sqft (user-supplied scale reference).
    floor_number : int
        Floor number to tag all detected rooms with.
    """
    pil_img = _load_and_resize(image_bytes)

    if HAS_OPENCV:
        regions, annotated = _detect_rooms_opencv(pil_img)
    else:
        regions, annotated = _detect_rooms_pillow(pil_img)

    if not regions:
        # Fallback: return a sensible default if detection fails
        return FloorPlanAnalysisResult(
            rooms=_fallback_rooms(total_sqft, floor_number),
            confidence=0.0,
            detected_count=0,
            annotated_image=annotated,
        )

    rooms = _classify_and_scale(regions, total_sqft, floor_number)
    confidence = _compute_confidence(regions, total_sqft)

    return FloorPlanAnalysisResult(
        rooms=rooms,
        confidence=confidence,
        detected_count=len(regions),
        annotated_image=annotated,
    )


# ============================================================================
# Detection Backends
# ============================================================================

def _load_and_resize(image_bytes: bytes, max_dim: int = 1024) -> Image.Image:
    """Load image and cap longest dimension at max_dim."""
    img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    w, h = img.size
    scale = min(max_dim / w, max_dim / h, 1.0)
    if scale < 1.0:
        img = img.resize((int(w * scale), int(h * scale)), Image.LANCZOS)
    return img


# ── OpenCV backend ───────────────────────────────────────────────────────────

def _detect_rooms_opencv(pil_img: Image.Image) -> Tuple[List[Dict], Optional[bytes]]:
    """
    Detect rooms using OpenCV.

    Strategy:
      Floor plans have DARK walls on a LIGHT background. Rooms are enclosed
      white areas. We:
        1. Threshold to get binary (white=open, dark=wall)
        2. INVERT so walls=white → floodfill finds room holes
        3. Use RETR_CCOMP: contours in the inverted image represent enclosed
           dark regions (original rooms) as external contours at level 1.
        Alternatively, detect on the wall-mask directly with RETR_LIST and
        find enclosed light blobs using connected-component labeling.

    Returns (regions, annotated_png_bytes).
    """
    bgr = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    h, w = gray.shape
    img_area = h * w

    # ── Step 1: Normalize + gentle blur to reduce JPEG artifacts ─────────────
    gray = cv2.normalize(gray, None, 0, 255, cv2.NORM_MINMAX)
    blurred = cv2.GaussianBlur(gray, (3, 3), 0)

    # ── Step 2: Binarize — make walls BLACK, open space WHITE ──────────────
    otsu_val, otsu = cv2.threshold(blurred, 0, 255,
                                   cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    # Decide if we need to invert (dark-background floor plan)
    white_ratio = np.mean(otsu) / 255.0
    if white_ratio < 0.30:          # mostly dark → invert
        binary = cv2.bitwise_not(otsu)
    else:
        binary = otsu

    # ── Step 3: Close doorway gaps in walls ──────────────────────────────
    # To seal doorways, we need to operate on the WALL mask (black walls).
    # Dilate the wall pixels slightly to bridge doorway openings.
    wall_mask = cv2.bitwise_not(binary)       # walls are now WHITE
    close_sz = max(7, int(min(w, h) * 0.018))
    close_sz = close_sz if close_sz % 2 == 1 else close_sz + 1
    kc = cv2.getStructuringElement(cv2.MORPH_RECT, (close_sz, close_sz))
    wall_closed = cv2.dilate(wall_mask, kc, iterations=1)  # grow walls to seal gaps
    # Rooms = everything NOT wall
    rooms_mask = cv2.bitwise_not(wall_closed)

    # ── Step 4: Connected-component labeling on the room mask ──────────────
    # Each isolated white blob = one room
    num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(
        rooms_mask, connectivity=8
    )

    # stats columns: CC_STAT_LEFT, CC_STAT_TOP, CC_STAT_WIDTH, CC_STAT_HEIGHT, CC_STAT_AREA
    min_px = img_area * 0.008    # smallest room ≥ 0.8% of image
    max_px = img_area * 0.75     # skip the exterior (usually >75% of image)

    regions = []
    for lbl in range(1, num_labels):   # skip label 0 = background
        area_px  = float(stats[lbl, cv2.CC_STAT_AREA])
        if area_px < min_px or area_px > max_px:
            continue
        x  = int(stats[lbl, cv2.CC_STAT_LEFT])
        y  = int(stats[lbl, cv2.CC_STAT_TOP])
        rw = int(stats[lbl, cv2.CC_STAT_WIDTH])
        rh = int(stats[lbl, cv2.CC_STAT_HEIGHT])
        aspect = min(rw, rh) / max(rw, rh) if max(rw, rh) > 0 else 1.0
        cx, cy = int(centroids[lbl][0]), int(centroids[lbl][1])
        # Rough circularity via bounding-box fill ratio
        fill = area_px / (rw * rh) if rw * rh > 0 else 0
        # Skip very sparse blobs (noise, thin lines)
        if fill < 0.20:
            continue
        regions.append({
            "area_px":     area_px,
            "x": x, "y": y, "w": rw, "h": rh,
            "aspect":      aspect,
            "circularity": fill,
            "cx":          cx,
            "cy":          cy,
            "label":       lbl,
        })

    # ── De-duplicate: remove regions substantially inside a larger one ─────
    regions = _deduplicate_regions(regions)

    # ── Step 5: Annotate image ───────────────────────────────────────────────
    annotated_bytes = None
    if regions:
        annotated_bgr = bgr.copy()
        sorted_r = sorted(regions, key=lambda r: r["area_px"], reverse=True)
        palette = [
            (86,  180, 233), (230, 159,   0), (0,  158, 115),
            (240, 228,  66), (0,  114, 178), (213,  94,   0),
            (204, 121, 167), (100, 180, 100),
        ]
        for idx, reg in enumerate(sorted_r):
            color = palette[idx % len(palette)]
            overlay = annotated_bgr.copy()
            cv2.rectangle(overlay,
                          (reg["x"], reg["y"]),
                          (reg["x"] + reg["w"], reg["y"] + reg["h"]),
                          color, -1)
            cv2.addWeighted(overlay, 0.25, annotated_bgr, 0.75, 0, annotated_bgr)
            cv2.rectangle(annotated_bgr,
                          (reg["x"], reg["y"]),
                          (reg["x"] + reg["w"], reg["y"] + reg["h"]),
                          color, 3)
            label_txt = "R%d" % (idx + 1)
            cv2.putText(annotated_bgr, label_txt,
                        (reg["cx"] - 12, reg["cy"]),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
        success, buf = cv2.imencode(".png", annotated_bgr)
        if success:
            annotated_bytes = bytes(buf)

    return regions, annotated_bytes



def _deduplicate_regions(regions: List[Dict]) -> List[Dict]:
    """
    Remove regions that are substantially contained within a larger region
    (i.e. a detected sub-rectangle of an already-detected room).
    Uses IoA (Intersection over Area-of-smaller) threshold of 0.70.
    """
    if len(regions) <= 1:
        return regions

    # Sort descending by area
    sorted_r = sorted(regions, key=lambda r: r["area_px"], reverse=True)
    keep = []

    for r in sorted_r:
        rx1, ry1 = r["x"], r["y"]
        rx2, ry2 = rx1 + r["w"], ry1 + r["h"]
        dominated = False
        for k in keep:
            kx1, ky1 = k["x"], k["y"]
            kx2, ky2 = kx1 + k["w"], ky1 + k["h"]
            # Intersection
            ix1, iy1 = max(rx1, kx1), max(ry1, ky1)
            ix2, iy2 = min(rx2, kx2), min(ry2, ky2)
            if ix2 > ix1 and iy2 > iy1:
                inter_area = (ix2 - ix1) * (iy2 - iy1)
                smaller_area = min(r["area_px"], k["area_px"])
                if smaller_area > 0 and (inter_area / smaller_area) > 0.70:
                    dominated = True
                    break
        if not dominated:
            keep.append(r)

    return keep


# ── Pillow / NumPy fallback backend ─────────────────────────────────────────

def _detect_rooms_pillow(pil_img: Image.Image) -> Tuple[List[Dict], Optional[bytes]]:
    """
    Fallback detector using only Pillow + NumPy.
    Less accurate than OpenCV but works without it installed.
    Uses row/column projection to find rectangular room candidates.
    """
    gray = np.array(pil_img.convert("L"), dtype=np.float32)
    h, w = gray.shape

    # Normalize
    gray = (gray - gray.min()) / (gray.max() - gray.min() + 1e-6) * 255
    gray = gray.astype(np.uint8)

    # Threshold: pixels brighter than 160 → open space (room interior)
    binary = (gray > 160).astype(np.uint8)

    # Simple 8-connected component labeling via numpy
    # We'll use a simple flood fill implemented via scipy if available,
    # otherwise fall back to sliding window region proposals.
    try:
        from scipy.ndimage import label as scipy_label
        labeled, num_features = scipy_label(binary)
        img_area = h * w
        min_px = img_area * 0.015
        max_px = img_area * 0.60

        regions = []
        for lbl in range(1, num_features + 1):
            mask = (labeled == lbl)
            area_px = float(mask.sum())
            if area_px < min_px or area_px > max_px:
                continue
            rows = np.where(mask.any(axis=1))[0]
            cols = np.where(mask.any(axis=0))[0]
            if len(rows) < 2 or len(cols) < 2:
                continue
            y0, y1 = int(rows[0]), int(rows[-1])
            x0, x1 = int(cols[0]), int(cols[-1])
            rh, rw = y1 - y0, x1 - x0
            # Skip border-touching regions
            border = 5
            if x0 <= border or y0 <= border:
                continue
            if x1 >= (w - border) or y1 >= (h - border):
                continue
            aspect = min(rw, rh) / max(rw, rh) if max(rw, rh) > 0 else 1.0
            regions.append({
                "area_px": area_px,
                "x": x0, "y": y0, "w": rw, "h": rh,
                "aspect": aspect,
                "circularity": 0.5,
                "cx": x0 + rw // 2,
                "cy": y0 + rh // 2,
            })
        return regions, None

    except ImportError:
        # No scipy either — use heuristic grid-based estimation
        logger.warning("scipy not available. Using heuristic room estimation.")
        return _heuristic_regions(binary, h, w), None


def _heuristic_regions(binary: np.ndarray, h: int, w: int) -> List[Dict]:
    """
    Very simple heuristic: divide the binary image into a 4×3 grid,
    measure white-pixel density in each cell; cells > 70% white = room.
    """
    rows, cols = 3, 4
    regions = []
    cell_h = h // rows
    cell_w = w // cols
    for r in range(rows):
        for c in range(cols):
            cell = binary[r*cell_h:(r+1)*cell_h, c*cell_w:(c+1)*cell_w]
            density = cell.mean()
            if density > 0.70:
                area_px = float(cell_h * cell_w * density)
                rw, rh = cell_w, cell_h
                x, y = c * cell_w, r * cell_h
                aspect = min(rw, rh) / max(rw, rh) if max(rw, rh) > 0 else 1.0
                regions.append({
                    "area_px": area_px,
                    "x": x, "y": y, "w": rw, "h": rh,
                    "aspect": aspect,
                    "circularity": 0.5,
                    "cx": x + rw // 2,
                    "cy": y + rh // 2,
                })
    return regions


# ============================================================================
# Classification & Scaling
# ============================================================================

def _classify_and_scale(
    regions: List[Dict],
    total_sqft: float,
    floor_number: int,
) -> List[Dict]:
    """
    Sort regions by area, classify into room types, scale pixel area → sqft.
    """
    sorted_r = sorted(regions, key=lambda r: r["area_px"], reverse=True)
    total_px  = sum(r["area_px"] for r in sorted_r)
    if total_px == 0:
        return _fallback_rooms(total_sqft, floor_number)

    rooms = []
    bathroom_counter = 0
    bedroom_counter  = 0

    for rank, region in enumerate(sorted_r):
        ratio    = region["area_px"] / total_px
        area_sqft = max(40.0, round(ratio * total_sqft, 0))
        aspect   = region["aspect"]          # 0=elongated, 1=square
        elongated = aspect < 0.35            # long narrow = balcony/corridor

        # ── Classify ─────────────────────────────────────────────────────
        if rank == 0:
            room_type, name = "living", "Living Room"

        elif rank == 1 and ratio > 0.14 and not elongated:
            bedroom_counter += 1
            room_type, name = "bedroom", "Master Bedroom"

        elif rank <= 4 and ratio > 0.08 and not elongated:
            bedroom_counter += 1
            room_type = "bedroom"
            name = f"Bedroom {bedroom_counter}" if bedroom_counter > 1 else "Master Bedroom"

        elif elongated and ratio > 0.03:
            room_type, name = "balcony", "Balcony"

        elif ratio > 0.07 and not elongated:
            room_type, name = "kitchen", "Kitchen"

        elif ratio > 0.05 and not elongated:
            room_type, name = "dining", "Dining Room"

        elif ratio > 0.02:
            bathroom_counter += 1
            room_type = "bathroom"
            name = "Bathroom" if bathroom_counter == 1 else f"Bathroom {bathroom_counter}"

        else:
            # Very small — toilet / utility
            bathroom_counter += 1
            room_type, name = "bathroom", f"Toilet {bathroom_counter}"

        rooms.append({
            "Name":         name,
            "Type":         room_type,
            "Area (sqft)":  int(area_sqft),
            "Floor":        floor_number,
        })

    return rooms


def _compute_confidence(regions: List[Dict], total_sqft: float) -> float:
    """
    Heuristic confidence score 0–1 based on:
    • Number of distinct rooms detected (3–8 is ideal)
    • Variety of room sizes (not all same size)
    """
    n = len(regions)
    if n == 0:
        return 0.0

    # Count confidence
    count_score = min(n / 7.0, 1.0)  # ideal ~7 rooms

    # Size variety score
    areas = [r["area_px"] for r in regions]
    if len(areas) > 1:
        std  = float(np.std(areas))
        mean = float(np.mean(areas))
        cv   = std / (mean + 1e-6)      # coefficient of variation
        variety_score = min(cv / 1.2, 1.0)
    else:
        variety_score = 0.3

    return round((count_score * 0.5 + variety_score * 0.5), 2)


# ============================================================================
# Fallback Rooms
# ============================================================================

def _fallback_rooms(total_sqft: float, floor_number: int) -> List[Dict]:
    """
    Return a sensible default room breakdown when detection fails.
    Proportions are typical for Indian 2BHK apartments.
    """
    base = [
        ("Living Room",    "living",   0.28),
        ("Master Bedroom", "bedroom",  0.22),
        ("Bedroom 2",      "bedroom",  0.18),
        ("Kitchen",        "kitchen",  0.12),
        ("Bathroom 1",     "bathroom", 0.07),
        ("Bathroom 2",     "bathroom", 0.06),
        ("Balcony",        "balcony",  0.07),
    ]
    return [
        {
            "Name":        name,
            "Type":        rtype,
            "Area (sqft)": int(ratio * total_sqft),
            "Floor":       floor_number,
        }
        for name, rtype, ratio in base
    ]
