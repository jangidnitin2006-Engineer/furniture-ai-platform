import sys
sys.path.insert(0, '.')
import numpy as np
from PIL import Image, ImageDraw
import io

# Create a synthetic floor plan: 4 rooms separated by black walls
img = Image.new('RGB', (600, 400), color=(255, 255, 255))
draw = ImageDraw.Draw(img)

# Draw outer border (black wall)
draw.rectangle([0, 0, 599, 399], outline='black', width=6)

# Vertical wall at x=300
draw.line([(300, 0), (300, 400)], fill='black', width=6)

# Horizontal wall at y=200 (left half only)
draw.line([(0, 200), (300, 200)], fill='black', width=6)

# Horizontal wall at y=150 (right side)
draw.line([(300, 150), (600, 150)], fill='black', width=6)
draw.line([(300, 300), (600, 300)], fill='black', width=6)

# Save to bytes
buf = io.BytesIO()
img.save(buf, format='PNG')
img_bytes = buf.getvalue()

from lib.floor_plan_analyzer import analyze_floor_plan
result = analyze_floor_plan(img_bytes, total_sqft=1200, floor_number=1)

print("Detected %d raw regions" % result.detected_count)
print("Classified %d rooms" % len(result.rooms))
print("Confidence: %.0f%%" % (result.confidence * 100))
print()
for r in result.rooms:
    print("  %-25s | %-10s | %4d sqft | Floor %d" % (
        r["Name"], r["Type"], r["Area (sqft)"], r["Floor"]
    ))
