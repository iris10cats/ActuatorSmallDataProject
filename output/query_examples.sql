-- 1) Cost by supplier
SELECT supplier,
       SUM(quantity * unit_cost_eur) AS total_cost_eur
FROM bom_items
GROUP BY supplier
ORDER BY total_cost_eur DESC;

-- 2) High-cost BOM lines
SELECT item_id,
       part_name,
       quantity,
       unit_cost_eur,
       quantity * unit_cost_eur AS line_cost_eur
FROM bom_items
ORDER BY line_cost_eur DESC;

-- 3) Materials distribution
SELECT material,
       COUNT(*) AS line_count
FROM bom_items
GROUP BY material
ORDER BY line_count DESC;
