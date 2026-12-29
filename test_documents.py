from fastapi.testclient import TestClient

import review
from app import app
from extract import parse, validate
from samples import sample
from source import load

client = TestClient(app)


def test_mismatch():
    fields, rows = parse(
        [
            (s, 97, [0, 0, 30, 10])
            for s in [
                "Subtotal 20.00",
                "Tax 1.00",
                "Total 10.00",
                "Date: 2020-02-30",
                "Paper 1 20.00 20.00",
            ]
        ]
    )
    warnings = validate(fields, rows)
    assert "Invalid date" in warnings and any("plus tax" in x for x in warnings)


def test_reject_invalid():
    assert (
        client.post("/extract", files={"file": ("bad.pdf", b"bad")}).status_code == 422
    )
    assert client.get("/example/44").status_code == 404
    assert review.safe("=1+1").startswith("'")


def test_pdf_and_image():
    for i in [0, 1, 2, 3]:
        assert len(load(sample(i)[0]).shape) == 2


def test_live_ocr(tmp_path, monkeypatch):
    monkeypatch.setattr(review, "DB", tmp_path / "check.sqlite")
    raw, gold, _ = sample(0)
    doc = client.post("/extract?save=true", files={"file": ("sample.pdf", raw)}).json()[
        "result"
    ]
    assert doc["fields"]["date"]["value"] == gold["date"]
    assert len(client.get("/history?q=2025").json()) == 1
    assert client.post("/export", json=doc).text.startswith("field,value")


def test_rotation():
    raw, gold, _ = sample(2)
    doc = client.post("/extract", files={"file": ("scan.jpg", raw)}).json()["result"]
    assert doc["rotation"] in [90, 270] and "vendor" in doc["fields"]


def test_benchmark():
    d = client.get("/report").json()
    assert sum(d["correct"].values()) == sum(7 - len(r["errors"]) for r in d["cases"])
