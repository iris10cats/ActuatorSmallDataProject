# Linear Actuator Data Structuring Demo

A small Python project that simulates how engineering data from a simple linear actuator setup can be structured, checked, and summarized.

## What it does

- loads a sample BOM from CSV
- validates required fields, numeric values, and drawing links
- calculates an estimated total cost
- summarizes suppliers and materials

## Why this is useful for interview prep

It shows how you can work with engineering data in a structured way, keep technical scope traceable, and use automation to reduce manual checking.

## Run it

```bash
cd actuator-data-project
.venv/bin/python src/main.py
```

If the virtual environment does not exist yet:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

## SQL examples you can mention in interview

The script exports `output/engineering_data.db` (SQLite). You can query it directly.

1. Cost by supplier (commercial visibility)

```sql
SELECT supplier,
	   SUM(quantity * unit_cost_eur) AS total_cost_eur
FROM bom_items
GROUP BY supplier
ORDER BY total_cost_eur DESC;
```

2. High-cost lines (focus review effort)

```sql
SELECT item_id,
	   part_name,
	   quantity,
	   unit_cost_eur,
	   quantity * unit_cost_eur AS line_cost_eur
FROM bom_items
ORDER BY line_cost_eur DESC;
```

3. Materials breakdown (engineering overview)

```sql
SELECT material,
	   COUNT(*) AS line_count
FROM bom_items
GROUP BY material
ORDER BY line_count DESC;
```

Run one query from terminal:

```bash
.venv/bin/python -c "import sqlite3; c=sqlite3.connect('output/engineering_data.db').cursor(); c.execute('SELECT supplier, SUM(quantity*unit_cost_eur) FROM bom_items GROUP BY supplier'); print(c.fetchall())"
```

Interview line:
"I store validated BOM data in SQL so engineering and cost teams can run traceable queries like cost by supplier, high-cost lines, and material concentration."

## Files

- `data/sample_bom.csv` - example engineering dataset
- `src/main.py` - validation and summary script
- `output/engineering_data.db` - SQL-ready export after script run
- `README.md` - project overview
