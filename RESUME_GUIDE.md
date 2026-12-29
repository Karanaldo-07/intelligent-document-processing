# Invoice and receipt extraction with visual verification

Turn one-page scans into checkable fields, item rows and machine-readable exports. Reviewers can locate a value on the source page and investigate inconsistent totals.

List under personal projects. This is AI-assisted work. Use these bullets after reproducing the results and checking that you can explain the code. No employment or production deployment is implied.

- Built an OCR pipeline for one-page PDF and image inputs with rotation correction and field location overlays.
- Matched 194 of 196 labeled fields on 28 synthetic fixtures and identified two noisy-scan total errors.
- Implemented opt-in SQLite history, JSON and CSV export and arithmetic validation with Decimal.

**Skills** — Python, OpenCV, Tesseract 5, SQLite, Pydantic, FastAPI, Plotly, ReportLab, pypdfium2, rule-based entity recognition, OCR validation.

## Evidence

194 of 196 field values matched exactly (98.98%). Initial testing on 16 fixtures found ten missing titles. After the heading fix, those 16 passed all fields. Twelve additional layouts yielded 82 of 84 correct fields. Small template-based regression suite, with 16 examples used for development. It cannot measure real-world accuracy. English, one page, simple item names and decimal USD layouts only. Confidence is the minimum OCR token score on a line, not a calibrated probability. History is unencrypted and local. Avoid private files and network exposure.

## Tailor the emphasis

- **AI Engineer** — Discuss token boxes, heuristic scoring and uncertainty.
- **Python Developer** — Explain multipart processing, local storage and API tests.
- **Data Engineer** — Demonstrate validation before structured export.

[GitHub repository](https://github.com/Karanaldo-07/intelligent-document-processing)
