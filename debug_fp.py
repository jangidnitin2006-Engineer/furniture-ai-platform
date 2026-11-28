"""Debug script to visualize each processing step of the floor plan analyzer."""
import sys
sys.path.insert(0, '.')
import numpy as np
from PIL import Image, ImageDraw
import io, cv2, math

# Create synthetic floor plan
img = Image.new('RGB', (600, 400), color=(255, 255, 255))
draw = ImageDraw.Draw(img)
draw.rectangle([0, 0, 599, 399], outline='black', width=6)
draw.line([(300, 0), (300, 400)], fill='black', width=6)
draw.line([(0, 200), (300, 200)], fill='black', width=6)
draw.line([(300, 150), (600, 150)], fill='black', width=6)
draw.line([(300, 300), (600, 300)], fill='black', width=6)

bgr = cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)
gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
h, w = gray.shape

# Step 1: Normalize
gray_norm = cv2.normalize(gray, None, 0, 255, cv2.NORM_MINMAX)
blurred = cv2.GaussianBlur(gray_norm, (5, 5), 0)

# Step 2: Threshold
_, otsu = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
print("Otsu ratio: %.2f" % (np.mean(otsu) / 255.0))
print("Image size: %dx%d, area=%d" % (w, h, w*h))

# Step 3: Morphological
close_sz = max(5, int(min(w, h) * 0.015))
close_sz = close_sz if close_sz % 2 == 1 else close_sz + 1
kernel_close = cv2.getStructuringElement(cv2.MORPH_RECT, (close_sz, close_sz))
kernel_open  = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
closed  = cv2.morphologyEx(otsu, cv2.MORPH_CLOSE, kernel_close, iterations=2)
cleaned = cv2.morphologyEx(closed, cv2.MORPH_OPEN, kernel_open, iterations=1)

# Step 4: Contours
contours, hierarchy = cv2.findContours(cleaned, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
print("Total contours found: %d" % len(contours))

img_area = h * w
min_px = img_area * 0.008
max_px = img_area * 0.55
all_areas = [cv2.contourArea(c) for c in contours]
print("Max contour area: %.0f (%.1f%% of image)" % (max(all_areas) if all_areas else 0, 
      100*max(all_areas)/img_area if all_areas else 0))

print("\nAll contours (sorted by area):")
for idx, (cnt, area) in enumerate(sorted(zip(contours, all_areas), key=lambda x: -x[1])):
    x, y, rw, rh = cv2.boundingRect(cnt)
    pct = 100 * area / img_area
    perimeter = cv2.arcLength(cnt, True)
    circ = (4 * math.pi * area / (perimeter**2)) if perimeter > 0 else 0
    aspect = min(rw,rh)/max(rw,rh) if max(rw,rh)>0 else 1.0
    skip_reason = ""
    if area < min_px: skip_reason = "too_small"
    elif area > max_px: skip_reason = "too_large"
    elif area >= max(all_areas)*0.90: skip_reason = "is_exterior"
    elif circ < 0.05: skip_reason = "not_convex"
    print("  Contour %-3d | area=%7.0f (%5.1f%%) | aspect=%.2f | circ=%.3f | %s" % (
        idx, area, pct, aspect, circ, skip_reason or "KEEP"
    ))
