import io
from typing import Any

from openpyxl import load_workbook


class Processor:
    def __init__(
        self,
        file: str | bytes | io.BytesIO,
        workbook_read_only: bool = False,
    ) -> None:
        self.file: str | bytes | io.BytesIO = file
        if self.file == "" or not self.file:
            raise ValueError(f"wrong or empty file: {self.file}")

        if isinstance(self.file, bytes):
            self.file = io.BytesIO(self.file)

        self.workbook = load_workbook(self.file, workbook_read_only)

    def get_headers(self, sheetname: str) -> list[tuple[int, Any]]:
        worksheet = self.workbook.get_sheet_by_name(sheetname)
        headers: list[tuple[int, Any]] = []

        for row in worksheet.iter_rows(1, 1, values_only=True):
            for i, cell in enumerate(row):
                headers.append((i, cell))

        return headers

    def __str__(self):
        return ";".join(self.workbook.sheetnames)
