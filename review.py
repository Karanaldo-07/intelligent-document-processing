"""Local document review API. Do not retain scans, file names or raw OCR."""

import base64
import csv
import io
import json
import sqlite3
from contextlib import closing

import cv2
from fastapi import APIRouter, HTTPException, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel

from extract import extract
from samples import sample
from source import CACHE

router = APIRouter()
DB = CACHE / "history.sqlite"


class FieldValue(BaseModel):
    value: str
    confidence: float
    box: list[int]


class Record(BaseModel):
    fields: dict[str, FieldValue]
    items: list[dict]
    warnings: list[str]
    rotation: int


def database():
    DB.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB)
    con.execute(
        "CREATE TABLE IF NOT EXISTS history(id INTEGER PRIMARY KEY, created TEXT DEFAULT CURRENT_TIMESTAMP, payload TEXT)"
    )
    return con


@router.get("/example/{i}")
def example(i: int):
    if not 0 <= i < 28:
        raise HTTPException(404, "Unknown sample")
    raw, _, variant = sample(i)
    return Response(
        raw,
        media_type={"PNG": "image/png", "PDF": "application/pdf"}.get(
            variant, "image/jpeg"
        ),
    )


@router.post("/extract")
def scan(file: UploadFile, save: bool = False):
    raw = file.file.read(8_000_001)
    if len(raw) > 8_000_000:
        raise HTTPException(413, "File too large")
    try:
        result, frame = extract(raw)
    except Exception as exc:
        raise HTTPException(
            422,
            "Cannot read this file. Use a clear one-page invoice, and verify Tesseract is installed.",
        ) from exc
    record = Record.model_validate(result)
    if save:
        with closing(database()) as con, con:
            con.execute(
                "INSERT INTO history(payload) VALUES (?)", (record.model_dump_json(),)
            )
    return {
        "result": record,
        "preview": base64.b64encode(cv2.imencode(".png", frame)[1]).decode(),
    }


@router.get("/history")
def history(q: str = ""):
    with closing(database()) as con:
        rows = con.execute(
            "SELECT id,created,payload FROM history WHERE instr(lower(payload),lower(?))>0 ORDER BY id DESC LIMIT 25",
            (q[:80],),
        )
        return [dict(id=i, created=t, result=json.loads(r)) for i, t, r in rows]


@router.post("/export")
def export(record: Record):
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["field", "value", "ocr_confidence"])
    for k, v in record.fields.items():
        writer.writerow([safe(k), safe(v.value), v.confidence])
    return Response(out.getvalue(), media_type="text/csv")


def safe(v):
    return "'" + v if v.lstrip().startswith(("=", "+", "-", "@")) else v
