import sys

import openpyxl

from internal import rules


def process_excel(
    input_path: str,
    output_path: str,
    rules: list[rules.Rule],
    skip_header: bool = True,
) -> None:
    wb = openpyxl.load_workbook(input_path)
    sheet = wb.active

    if not sheet:
        return

    max_rows = sheet.max_row
    for row in sheet.iter_rows(2):
        print(f"\r{row[0].row}/{max_rows}", end="", flush=True)
        for rule in rules:
            rule(row)

    wb.save(output_path)
    print(f"\nValidation complete. Saved to {output_path}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("provide path")

    active_rules: list[rules.Rule] = [
        rules.make_age_verification_rule(6, 6, 18, "%d/%m/%Y", rules.FILL_RED)
    ]

    process_excel(
        sys.argv[1],
        "validated_output.xlsx",
        active_rules,
    )
