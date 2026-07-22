from __future__ import annotations

import csv
import json
import sqlite3
from collections import Counter
from pathlib import Path

import pandas as pd

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "sample_bom.csv"
OUTPUT_DIR = Path(__file__).resolve().parent.parent / "output"
REQUIRED_COLUMNS = [
    "item_id",
    "part_name",
    "quantity",
    "material",
    "supplier",
    "unit_cost_eur",
    "revision",
    "linked_drawing",
]


def load_rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        rows = list(reader)
    missing = [column for column in REQUIRED_COLUMNS if column not in reader.fieldnames]
    if missing:
        raise ValueError(f"Missing required columns: {', '.join(missing)}")
    return rows


def validate_rows(rows: list[dict[str, str]]) -> list[str]:
    issues: list[str] = []
    seen_ids = set()

    for index, row in enumerate(rows, start=2):
        item_id = row["item_id"].strip()
        if item_id in seen_ids:
            issues.append(f"Row {index}: duplicate item_id {item_id}")
        seen_ids.add(item_id)

        for column in REQUIRED_COLUMNS:
            if not row[column].strip():
                issues.append(f"Row {index}: empty value in {column}")

        try:
            quantity = int(row["quantity"])
            if quantity <= 0:
                issues.append(f"Row {index}: quantity must be positive")
        except ValueError:
            issues.append(f"Row {index}: quantity is not an integer")

        try:
            cost = float(row["unit_cost_eur"])
            if cost <= 0:
                issues.append(f"Row {index}: unit cost must be positive")
        except ValueError:
            issues.append(f"Row {index}: unit_cost_eur is not numeric")

        if not row["linked_drawing"].endswith("-DRW"):
            issues.append(f"Row {index}: linked_drawing should end with -DRW")

    return issues


def build_summary(rows: list[dict[str, str]]) -> dict[str, object]:
    total_cost = 0.0
    supplier_counts = Counter()
    material_counts = Counter()

    for row in rows:
        quantity = int(row["quantity"])
        unit_cost = float(row["unit_cost_eur"])
        total_cost += quantity * unit_cost
        supplier_counts[row["supplier"]] += 1
        material_counts[row["material"]] += 1

    return {
        "item_count": len(rows),
        "total_estimated_cost_eur": round(total_cost, 2),
        "top_supplier": supplier_counts.most_common(1)[0][0] if supplier_counts else None,
        "materials": dict(material_counts),
    }


def export_clean_csv(rows: list[dict[str, str]]) -> Path:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    output_path = OUTPUT_DIR / "clean_bom.csv"

    with output_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=REQUIRED_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)

    return output_path


def export_issues_csv(issues: list[str]) -> Path:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    output_path = OUTPUT_DIR / "validation_issues.csv"

    with output_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["issue"])
        for issue in issues:
            writer.writerow([issue])

    return output_path


def export_summary_json(summary: dict[str, object]) -> Path:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    output_path = OUTPUT_DIR / "summary.json"

    with output_path.open("w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2)

    return output_path


def export_sqlite(rows: list[dict[str, str]], issues: list[str]) -> Path:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    output_path = OUTPUT_DIR / "engineering_data.db"

    with sqlite3.connect(output_path) as connection:
        cursor = connection.cursor()
        cursor.execute("DROP TABLE IF EXISTS bom_items")
        cursor.execute("DROP TABLE IF EXISTS validation_issues")

        cursor.execute(
            """
            CREATE TABLE bom_items (
                item_id TEXT PRIMARY KEY,
                part_name TEXT,
                quantity INTEGER,
                material TEXT,
                supplier TEXT,
                unit_cost_eur REAL,
                revision INTEGER,
                linked_drawing TEXT
            )
            """
        )

        cursor.execute(
            """
            CREATE TABLE validation_issues (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                issue TEXT NOT NULL
            )
            """
        )

        for row in rows:
            cursor.execute(
                """
                INSERT INTO bom_items (
                    item_id,
                    part_name,
                    quantity,
                    material,
                    supplier,
                    unit_cost_eur,
                    revision,
                    linked_drawing
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    row["item_id"],
                    row["part_name"],
                    int(row["quantity"]),
                    row["material"],
                    row["supplier"],
                    float(row["unit_cost_eur"]),
                    int(row["revision"]),
                    row["linked_drawing"],
                ),
            )

        for issue in issues:
            cursor.execute("INSERT INTO validation_issues (issue) VALUES (?)", (issue,))

        connection.commit()

    return output_path


def export_excel(rows: list[dict[str, str]], issues: list[str], summary: dict[str, object]) -> Path:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    output_path = OUTPUT_DIR / "report.xlsx"

    bom_df = pd.DataFrame(rows)
    issues_df = pd.DataFrame({"issue": issues if issues else ["none"]})
    summary_df = pd.DataFrame(
        [
            {
                "item_count": summary["item_count"],
                "total_estimated_cost_eur": summary["total_estimated_cost_eur"],
                "top_supplier": summary["top_supplier"],
                "materials": json.dumps(summary["materials"]),
            }
        ]
    )

    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
        bom_df.to_excel(writer, sheet_name="bom", index=False)
        issues_df.to_excel(writer, sheet_name="validation_issues", index=False)
        summary_df.to_excel(writer, sheet_name="summary", index=False)

    return output_path


def main() -> None:
    rows = load_rows(DATA_FILE)
    issues = validate_rows(rows)
    summary = build_summary(rows)

    clean_csv_path = export_clean_csv(rows)
    issues_csv_path = export_issues_csv(issues)
    summary_json_path = export_summary_json(summary)
    sqlite_path = export_sqlite(rows, issues)
    excel_path = export_excel(rows, issues, summary)

    print("Actuator BOM review")
    print("-------------------")
    print(f"Items: {summary['item_count']}")
    print(f"Estimated cost: EUR {summary['total_estimated_cost_eur']}")
    print(f"Top supplier: {summary['top_supplier']}")
    print(f"Materials: {summary['materials']}")
    print()

    if issues:
        print("Validation issues:")
        for issue in issues:
            print(f"- {issue}")
    else:
        print("Validation issues: none")

    print()
    print("Exports:")
    print(f"- Clean BOM CSV: {clean_csv_path}")
    print(f"- Validation issues CSV: {issues_csv_path}")
    print(f"- Summary JSON: {summary_json_path}")
    print(f"- SQLite database: {sqlite_path}")
    print(f"- Excel report: {excel_path}")


if __name__ == "__main__":
    main()
