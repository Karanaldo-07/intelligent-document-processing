"""Local-only rendering of single-page public demo inputs."""

from io import BytesIO
from pathlib import Path
from threading import Lock

import numpy as np
import pypdfium2 as pdfium
from PIL import Image, ImageOps

CACHE = Path(__file__).resolve().parent / ".cache"
LOCK = Lock()
LIMIT = 6000000


def load(raw):
    if len(raw) > 8_000_000:
        raise ValueError("Files must be under 8 MB")
    if raw.startswith(b"%PDF"):
        with LOCK:
            doc = pdfium.PdfDocument(raw)
            try:
                if len(doc) != 1:
                    raise ValueError("Use one PDF page")
                page = doc[0]
                w, h = page.get_size()
                if min(w, h) < 50 or max(w, h) > 2500:
                    raise ValueError("Unsupported page size")
                scale = min(3.0, (LIMIT / (w * h)) ** 0.5)
                return np.array(page.render(scale=scale).to_pil().convert("L"))
            finally:
                doc.close()
    with Image.open(BytesIO(raw)) as im:
        if (
            im.format not in ("PNG", "JPEG")
            or im.width * im.height > LIMIT
            or min(im.size) < 140
        ):
            raise ValueError("Use a PNG or JPEG up to 6 megapixels")
        return np.array(ImageOps.exif_transpose(im).convert("L"))
