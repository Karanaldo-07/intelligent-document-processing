"""Group OCR tokens by baseline, retain locations and validate invoice arithmetic."""

import re
import shutil
from datetime import date
from decimal import Decimal
from pathlib import Path

import cv2
import numpy as np
import pytesseract as tess

from source import load

default = Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe")
if not shutil.which("tesseract") and default.is_file():
    tess.pytesseract.tesseract_cmd = str(default)


def lines(image):
    words = tess.image_to_data(
        image, lang="eng", config="--psm 6", output_type=tess.Output.DICT, timeout=12
    )
    blocks = []
    for i, text in enumerate(words["text"]):
        if not text.strip():
            continue
        x, y, w, h = [int(words[k][i]) for k in ["left", "top", "width", "height"]]
        blocks.append((y + h / 2, x, y, w, h, text, float(words["conf"][i])))
    groups = []
    for token in sorted(blocks):
        if not groups or abs(token[0] - groups[-1][0][0]) > max(7, 0.6 * token[4]):
            groups.append([])
        groups[-1].append(token)
    for row in groups:
        row.sort(key=lambda t: t[1])
        left = min(t[1] for t in row)
        top = min(t[2] for t in row)
        yield (
            " ".join(t[5] for t in row),
            round(min(t[6] for t in row), 1),
            [
                left,
                top,
                max(t[1] + t[3] for t in row) - left,
                max(t[2] + t[4] for t in row) - top,
            ],
        )


patterns = {
    "kind": r"\b(INVOICE|RECEIPT)\b",
    "number": r"(?:number|reference|no\.?)\s*[:#]?\s*([A-Z0-9-]+)",
    "date": r"\b(\d{4}-\d\d-\d\d)\b",
    "vendor": r"(?:vendor|seller|merchant)\s*:?\s+(.+)$",
}
for k in ("subtotal", "tax", "total"):
    patterns[k] = rf"^{k}\s*:?\s*\$?(\d+\.\d{{2}})\b"


def parse(rows):
    fields = {}
    items = []
    for text, conf, box in rows:
        for k, pattern in patterns.items():
            m = re.search(pattern, text, re.I)
            if m:
                fields[k] = dict(value=m[1].upper(), confidence=conf, box=box)
        m = re.fullmatch(r"([a-zA-Z ]+)\s+(\d+)\s+(\d+\.\d{2})\s+(\d+\.\d{2})", text)
        if m:
            items.append(dict(item=m[1], qty=int(m[2]), unit=m[3], amount=m[4]))
    return fields, items


def validate(fields, items):
    warnings = ["Missing " + k for k in patterns if k not in fields]
    for k, x in fields.items():
        if x["confidence"] < 75:
            warnings.append("Low OCR confidence for " + k)
    if "date" in fields:
        try:
            date.fromisoformat(fields["date"]["value"])
        except ValueError:
            warnings.append("Invalid date")
    if all(k in fields for k in ["subtotal", "tax", "total"]):
        sub, tax, total = [
            Decimal(fields[k]["value"]) for k in ["subtotal", "tax", "total"]
        ]
        if sub + tax != total:
            warnings.append("Subtotal plus tax differs from total")
        if sum(Decimal(r["amount"]) for r in items) != sub:
            warnings.append("Item sum differs from subtotal")
    if not items:
        warnings.append("No complete line items")
    if any(Decimal(r["unit"]) * r["qty"] != Decimal(r["amount"]) for r in items):
        warnings.append("Check unit arithmetic")
    return warnings


def extract(raw):
    img = load(raw)
    if min(img.shape) < 650:
        img = cv2.resize(img, None, fx=1.6, fy=1.6, interpolation=cv2.INTER_CUBIC)
    img = cv2.medianBlur(img, 3)
    img = cv2.threshold(img, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]
    best = None
    for k in [1, 3, 0, 2] if img.shape[1] > img.shape[0] else [0, 2, 1, 3]:
        frame = np.ascontiguousarray(np.rot90(img, k))
        fields, items = parse(lines(frame))
        score = len(fields) + 0.1 * len(items)
        if best is None or score > best[0]:
            best = (score, fields, items, k, frame)
        if len(fields) >= 5:
            break
    _, fields, items, k, frame = best
    # A large title may be ignored by single-block segmentation. Read the first ink band alone.
    if "kind" not in fields:
        ink = np.flatnonzero((frame < 128).mean(axis=1) > 0.012)
        breaks = np.flatnonzero(np.diff(ink) > max(6, frame.shape[0] * 0.009))
        if len(breaks):
            bottom = int(ink[breaks[0]]) + 6
            header = frame[:bottom]
            data = tess.image_to_data(
                header, config="--psm 7", output_type=tess.Output.DICT, timeout=10
            )
            for j, word in enumerate(data["text"]):
                if word.upper() in ("INVOICE", "RECEIPT"):
                    fields["kind"] = dict(
                        value=word.upper(),
                        confidence=float(data["conf"][j]),
                        box=[
                            int(data[a][j]) for a in ["left", "top", "width", "height"]
                        ],
                    )
                    break
    if len(fields) < 2:
        raise ValueError("No recognizable invoice or receipt fields")
    return dict(
        fields=fields, items=items, warnings=validate(fields, items), rotation=k * 90
    ), frame
