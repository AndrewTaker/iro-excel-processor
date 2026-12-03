import json
import os
import shutil
import sqlite3
import uuid
from contextlib import contextmanager
from typing import Any

import openpyxl
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from internal.processor import process_excel
from internal.rules import (
    FILL_RED,
    FILL_YELLOW,
    make_age_verification_rule,
    make_conditional_rule,
    make_duplicate_rule,
    make_empty_check_rule,
    make_generic_compare_rule,
    make_int_under_threshold_rule,
    make_regex_rule,
)

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

DATA_DIR = os.getenv("DATA_DIR", ".")
DB_PATH = os.getenv("DB_PATH", os.path.join(DATA_DIR, "app.db"))
UPLOADS_DIR = os.getenv("UPLOADS_DIR", os.path.join(DATA_DIR, "uploads"))

os.makedirs(os.path.dirname(os.path.abspath(DB_PATH)), exist_ok=True)
os.makedirs(UPLOADS_DIR, exist_ok=True)

RULE_SCHEMAS = {
    "generic_compare": {
        "label": "Сравнение значений",
        "fields": [
            {
                "name": "operator",
                "label": "Оператор",
                "type": "select",
                "options": [
                    {"value": "eq", "label": "Равно (==)"},
                    {"value": "neq", "label": "Не равно (!=)"},
                    {"value": "gt", "label": "Больше (>)"},
                    {"value": "lt", "label": "Меньше (<)"},
                    {"value": "gte", "label": "Больше или равно (>=)"},
                    {"value": "lte", "label": "Меньше или равно (<=)"},
                ],
            },
            {
                "name": "threshold",
                "label": "Значение для сравнения",
                "type": "text",
            },
            {
                "name": "is_numeric",
                "label": "Сравнивать как числа (вместо текста)",
                "type": "boolean",
            },
        ],
    },
    "regex": {
        "label": "Совпадение по регулярному выражению (RegEx)",
        "fields": [
            {
                "name": "pattern",
                "label": "Шаблон RegEx (например, ^ERR)",
                "type": "text",
            }
        ],
    },
    "age_verification": {
        "label": "Проверка возраста",
        "fields": [
            {"name": "min_age", "label": "Минимальный возраст", "type": "number"},
            {"name": "max_age", "label": "Максимальный возраст", "type": "number"},
            {
                "name": "date_format",
                "label": "Формат даты (например, %d/%m/%Y)",
                "type": "text",
            },
        ],
    },
    "conditional": {
        "label": "Условие (по значению из другой колонки)",
        "fields": [
            {
                "name": "trigger_idx",
                "label": "Индекс колонки-триггера (начиная с 0)",
                "type": "number",
            },
            {
                "name": "trigger_val",
                "label": "Значение триггера (точное совпадение)",
                "type": "text",
            },
        ],
    },
    "empty_check": {
        "label": "Проверка на пустую ячейку",
        "fields": [],
    },
    "duplicate": {
        "label": "Поиск дубликатов",
        "fields": [
            {
                "name": "case_sensitive",
                "label": "Учитывать регистр",
                "type": "boolean",
            }
        ],
    },
}


@contextmanager
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def init_db():
    with get_db() as conn:
        conn.execute("""
            create table if not exists workbooks (
                id text primary key,
                filename text not null,
                filepath text not null
            )
        """)
        conn.execute("""
            create table if not exists rules (
                id text primary key,
                name text not null,
                rule_type text not null,
                config text not null
            )
        """)
        conn.commit()


init_db()


class RuleCreate(BaseModel):
    name: str
    rule_type: str
    config: dict[str, Any]


class ProcessRequest(BaseModel):
    mappings: list[dict[str, Any]]


@app.get("/api/rule-schemas")
def get_rule_schemas():
    return RULE_SCHEMAS


def build_rule_closure(rule_type: str, target_idx: int, config: dict):
    if rule_type == "int_under_threshold":
        return make_int_under_threshold_rule(
            target_idx, int(config["threshold"]), FILL_RED
        )

    elif rule_type == "regex":
        return make_regex_rule(target_idx, config["pattern"], FILL_RED)

    elif rule_type == "conditional":
        return make_conditional_rule(
            trigger_idx=int(config["trigger_idx"]),
            trigger_val=config["trigger_val"],
            target_idx=target_idx,
            fill=FILL_YELLOW,
        )

    elif rule_type == "age_verification":
        return make_age_verification_rule(
            trigger_idx=target_idx,
            trigger_val_min=int(config["min_age"]),
            trigger_val_max=int(config["max_age"]),
            date_format=config["date_format"],
            fill=FILL_RED,
        )

    elif rule_type == "generic_compare":
        return make_generic_compare_rule(
            target_idx=target_idx,
            op_key=config["operator"],
            threshold=config["threshold"],
            is_numeric=config.get("is_numeric", False),
            fill=FILL_RED,
        )
    elif rule_type == "empty_check":
        return make_empty_check_rule(
            target_idx=target_idx,
            fill=FILL_RED,
        )

    elif rule_type == "duplicate":
        return make_duplicate_rule(
            target_idx=target_idx,
            fill=FILL_YELLOW,
            case_sensitive=config.get("case_sensitive", False),
        )
    else:
        raise ValueError(f"Unknown rule type: {rule_type}")


@app.post("/api/workbooks/{workbook_id}/process")
def process_workbook(workbook_id: str, req: ProcessRequest):
    with get_db() as conn:
        wb_row = conn.execute(
            "SELECT * FROM workbooks WHERE id = ?", (workbook_id,)
        ).fetchone()
        if not wb_row:
            raise HTTPException(404, "Workbook not found")

        rule_ids = list({m["rule_id"] for m in req.mappings})
        if not rule_ids:
            return {"status": "success", "message": "No rules applied."}

        placeholders = ",".join("?" for _ in rule_ids)
        rules_rows = conn.execute(
            f"SELECT * FROM rules WHERE id IN ({placeholders})", rule_ids
        ).fetchall()
        rules_dict = {r["id"]: dict(r) for r in rules_rows}

    active_rules = []
    for mapping in req.mappings:
        target_idx = mapping["header_index"]
        rule_id = mapping["rule_id"]
        db_rule = rules_dict.get(rule_id)

        if not db_rule:
            continue

        config = json.loads(db_rule["config"])
        try:
            rule_closure = build_rule_closure(db_rule["rule_type"], target_idx, config)
            active_rules.append(rule_closure)
        except Exception as e:
            print(f"Failed to build rule {rule_id}: {e!s}")

    original_path = wb_row["filepath"]
    output_filename = f"processed_{workbook_id}.xlsx"
    output_path = os.path.join(UPLOADS_DIR, output_filename)

    process_excel(original_path, output_path, active_rules, skip_header=True)

    return {"status": "success", "download_url": f"/api/download/{output_filename}"}


@app.get("/api/download/{filename}")
def download_file(filename: str):
    filepath = os.path.join(UPLOADS_DIR, filename)
    if not os.path.exists(filepath):
        raise HTTPException(404, "File not found")
    return FileResponse(
        filepath,
        filename=filename,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


@app.post("/api/workbooks")
async def upload_workbook(file: UploadFile = File(...)):
    file_id = str(uuid.uuid4())
    ext = os.path.splitext(file.filename)[1]
    if ext.lower() != ".xlsx":
        raise HTTPException(400, "Only .xlsx files are supported")

    filepath = os.path.join(UPLOADS_DIR, f"{file_id}{ext}")

    with open(filepath, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    with get_db() as conn:
        conn.execute(
            "INSERT INTO workbooks (id, filename, filepath) VALUES (?, ?, ?)",
            (file_id, file.filename, filepath),
        )
        conn.commit()

    return {"id": file_id, "filename": file.filename}


@app.get("/api/workbooks")
def list_workbooks():
    with get_db() as conn:
        rows = conn.execute("SELECT id, filename FROM workbooks").fetchall()
        return [dict(r) for r in rows]


@app.get("/api/workbooks/{workbook_id}")
def get_workbook_headers(workbook_id: str):
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM workbooks WHERE id = ?", (workbook_id,)
        ).fetchone()

    if not row:
        raise HTTPException(404, "Workbook not found")

    wb = openpyxl.load_workbook(row["filepath"], read_only=True)
    sheet = wb.active

    headers = []
    for row_cells in sheet.iter_rows(min_row=1, max_row=1):
        for idx, cell in enumerate(row_cells):
            headers.append(
                {
                    "index": idx,
                    "name": str(cell.value)
                    if cell.value is not None
                    else f"Column {idx + 1}",
                }
            )
        break

    wb.close()

    return {"id": row["id"], "filename": row["filename"], "headers": headers}


@app.get("/api/rules")
def list_rules():
    with get_db() as conn:
        rows = conn.execute("SELECT * FROM rules").fetchall()
        return [{**dict(r), "config": json.loads(r["config"])} for r in rows]


@app.post("/api/rules")
def create_rule(rule: RuleCreate):
    rule_id = str(uuid.uuid4())
    with get_db() as conn:
        conn.execute(
            "INSERT INTO rules (id, name, rule_type, config) VALUES (?, ?, ?, ?)",
            (rule_id, rule.name, rule.rule_type, json.dumps(rule.config)),
        )
        conn.commit()
    return {"id": rule_id}


@app.delete("/api/workbooks/{workbook_id}")
def delete_workbook(workbook_id: str):
    with get_db() as conn:
        row = conn.execute(
            "SELECT filepath FROM workbooks WHERE id = ?", (workbook_id,)
        ).fetchone()
        if not row:
            raise HTTPException(404, "Workbook not found")

        try:
            os.remove(row["filepath"])
        except FileNotFoundError:
            pass

        conn.execute("DELETE FROM workbooks WHERE id = ?", (workbook_id,))
        conn.commit()

    return {"status": "success"}


@app.put("/api/rules/{rule_id}")
def update_rule(rule_id: str, rule: RuleCreate):
    with get_db() as conn:
        conn.execute(
            "UPDATE rules SET name = ?, rule_type = ?, config = ? WHERE id = ?",
            (rule.name, rule.rule_type, json.dumps(rule.config), rule_id),
        )
        conn.commit()
    return {"status": "success"}


@app.delete("/api/rules/{rule_id}")
def delete_rule(rule_id: str):
    with get_db() as conn:
        conn.execute("DELETE FROM rules WHERE id = ?", (rule_id,))
        conn.commit()
    return {"status": "success"}


STATIC_DIR = os.getenv("STATIC_DIR", "/app/static")

if os.path.isdir(STATIC_DIR):
    # 1. Mount static build assets (JS, CSS, images) under _app
    app_assets_dir = os.path.join(STATIC_DIR, "_app")
    if os.path.isdir(app_assets_dir):
        app.mount("/_app", StaticFiles(directory=app_assets_dir), name="static_assets")

    # 2. SPA fallback: any non-API route returns index.html for Svelte router
    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        file_path = os.path.join(STATIC_DIR, full_path)
        if os.path.isfile(file_path):
            return FileResponse(file_path)
        return FileResponse(os.path.join(STATIC_DIR, "200.html"))
