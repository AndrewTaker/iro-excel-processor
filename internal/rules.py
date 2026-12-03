import datetime
import operator
import re
from collections.abc import Callable
from typing import Any

from openpyxl.cell import Cell
from openpyxl.styles import PatternFill

RowCells = tuple[Cell, ...]
Rule = Callable[[RowCells], None]

FILL_RED = PatternFill(start_color="FF0000", end_color="FF0000", fill_type="solid")
FILL_YELLOW = PatternFill(start_color="FFFF00", end_color="FFFF00", fill_type="solid")
OPERATORS = {
    "eq": operator.eq,
    "neq": operator.ne,
    "gt": operator.gt,
    "lt": operator.lt,
    "gte": operator.ge,
    "lte": operator.le,
}


def make_generic_compare_rule(
    target_idx: int, op_key: str, threshold: Any, is_numeric: bool, fill: PatternFill
) -> Rule:
    compare_fn = OPERATORS.get(op_key)
    if not compare_fn:
        raise ValueError(f"unknown operator: {op_key}")

    def rule(row: RowCells) -> None:
        if target_idx >= len(row):
            return

        cell = row[target_idx]
        if cell.value is None:
            return

        val = cell.value
        thresh = threshold

        if is_numeric:
            try:
                val = float(val)
                thresh = float(thresh)
            except ValueError, TypeError:
                return
        else:
            val = str(val).strip()
            thresh = str(thresh).strip()

        if compare_fn(val, thresh):
            cell.fill = fill

    return rule


def make_age_verification_rule(
    trigger_idx: int,
    trigger_val_min: int,
    trigger_val_max: int,
    date_format: str,
    fill: PatternFill,
) -> Rule:
    def rule(row: RowCells) -> None:
        if trigger_idx >= len(row):
            return

        cell = row[trigger_idx]
        if cell.value is None:
            return

        dt = None
        if isinstance(cell.value, datetime.datetime):
            dt = cell.value
        elif isinstance(cell.value, str):
            try:
                dt = datetime.datetime.strptime(cell.value.strip(), date_format)
            except ValueError:
                return

        if dt:
            now = datetime.datetime.now()
            age = now.year - dt.year - ((now.month, now.day) < (dt.month, dt.day))

            if age > trigger_val_max or age < trigger_val_min:
                cell.fill = fill

    return rule


def make_conditional_rule(
    trigger_idx: int,
    trigger_val: Any,
    target_idx: int,
    fill: PatternFill,
) -> Rule:
    def rule(row: RowCells) -> None:
        if max(trigger_idx, target_idx) >= len(row):
            return

        if row[trigger_idx].value == trigger_val:
            row[target_idx].fill = fill

    return rule


def make_regex_rule(
    target_idx: int,
    pattern: str,
    fill: PatternFill,
) -> Rule:
    compiled = re.compile(pattern)

    def rule(row: RowCells) -> None:
        if target_idx >= len(row):
            return

        val = str(row[target_idx].value or "")
        if compiled.match(val):
            row[target_idx].fill = fill

    return rule


def make_int_under_threshold_rule(
    target_idx: int,
    threshold: int,
    fill: PatternFill,
) -> Rule:
    def rule(row: RowCells) -> None:
        if target_idx >= len(row):
            return

        cell = row[target_idx]
        if isinstance(cell.value, (int, float)) and cell.value < threshold:
            cell.fill = fill

    return rule


def make_empty_check_rule(
    target_idx: int,
    fill: PatternFill,
) -> Rule:
    def rule(row: RowCells) -> None:
        if target_idx >= len(row):
            return

        cell = row[target_idx]
        if cell.value is None or str(cell.value).strip() == "":
            cell.fill = fill

    return rule


def make_duplicate_rule(
    target_idx: int,
    fill: PatternFill,
    case_sensitive: bool = False,
) -> Rule:
    seen: dict[Any, Cell] = {}

    def rule(row: RowCells) -> None:
        if target_idx >= len(row):
            return

        cell = row[target_idx]
        if cell.value is None or str(cell.value).strip() == "":
            return

        key: Any = cell.value
        if isinstance(key, str):
            key = key.strip()
            if not case_sensitive:
                key = key.lower()

        if key in seen:
            # seen[key].fill = fill
            cell.fill = fill
        else:
            seen[key] = cell

    return rule
