"""Generate original fictitious stationery and pre-render field annotations."""

from io import BytesIO

import cv2
import numpy as np
from reportlab.pdfgen.canvas import Canvas

from source import load


def sample(i):
    kind = ["INVOICE", "RECEIPT"][i % 2]
    seller = ["MAPLE SUPPLY", "HARBOR MART", "CEDAR PRINT"][i % 3]
    no = str(64027 + i)
    date = f"2025-{i % 9 + 1:02d}-{10 + i % 16:02d}"
    rows = [
        ("Paper", 2, 320 + i * 10),
        ("Folders", 3, 155 + i * 17),
        ("Pens", 1, 215 + i * 5),
    ]
    sub = sum(q * p for _, q, p in rows)
    tax = round(sub * 0.08)
    money = lambda cents: f"{cents / 100:.2f}"
    gold = dict(
        kind=kind,
        vendor=seller,
        number=no,
        date=date,
        subtotal=money(sub),
        tax=money(tax),
        total=money(sub + tax),
    )
    buf = BytesIO()
    w = (440 if i % 2 == 0 else 350) + (30 if i >= 16 else 0)
    c = Canvas(buf, pagesize=(w, 490), invariant=1)

    def line(y, x, text, size=14, bold=False):
        c.setFont("Helvetica-Bold" if bold else "Helvetica", size)
        c.drawString(x, 490 - y, text)

    line(48, 28 if i < 16 else 95, kind, 24 if i < 16 else 19, True)
    line(82, 28, ("Vendor: " if i < 16 else "Merchant: ") + seller, 16, True)
    line(118, 28, "Number: " + no)
    line(147, 28, "Date: " + date)
    for x, t in zip([28, w - 210, w - 150, w - 85], ["Item", "Qty", "Unit", "Amount"]):
        line(205, x, t, 13, True)
    for j, (name, q, p) in enumerate(rows):
        for x, t in zip(
            [28, w - 210, w - 150, w - 85], [name, str(q), money(p), money(q * p)]
        ):
            line(235 + j * 28, x, t)
    for j, k in enumerate(["subtotal", "tax", "total"]):
        line(337 + j * 29, w - 215, k.title(), 15, j == 2)
        line(337 + j * 29, w - 85, gold[k], 15, j == 2)
    line(456, 28, "SYNTHETIC SAMPLE   /   USD", 11)
    c.save()
    raw = buf.getvalue()
    if (i + i // 16) % 4 == 0:
        return raw, gold, "PDF"
    img = load(raw)
    if (i + i // 16) % 4 == 1:
        return cv2.imencode(".png", img)[1].tobytes(), gold, "PNG"
    if (i + i // 16) % 4 == 2:
        img = np.rot90(img, 3 if i >= 16 else (1 if i % 8 == 2 else 2))
        variant = "Rotated"
    else:
        rng = np.random.default_rng(42 + i)
        img = cv2.resize(img, None, fx=0.43, fy=0.43, interpolation=cv2.INTER_AREA)
        img = np.clip(img.astype(float) + rng.normal(0, 18, img.shape), 0, 255).astype(
            np.uint8
        )
        variant = "Noisy"
    return (
        cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 68])[1].tobytes(),
        gold,
        variant,
    )
