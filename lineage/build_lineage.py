"""Build interactive model-level and column-level lineage from dbt artifacts.

Reads dbt's manifest.json, catalog.json, and run_results.json (plus optional live
row counts from the pipeline-exporter API or part1_validation.json) and emits:
- Normalized lineage JSON (nodes, edges, column_edges, test results, SQL)
- Optional self-contained interactive HTML file (--output)
"""

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import urllib.request

DEFAULT_SEARCH_DIRS = [
    "/artifacts/airflow-target",
    "/artifacts/dbt-target",
    "/artifacts/dbt-saved",
    "/artifacts/part4-dev",
    "dbt/target",
    "part4-artifacts/dev/dbt-docs",
    "part4-artifacts/dev",
    "dbt/artifacts",
]

LAYER_ORDER = {"source": 0, "bronze": 1, "silver": 2, "gold": 3, "other": 4}


def find_latest_file(search_dirs, filenames):
    candidates = []
    for raw_dir in search_dirs:
        base = Path(raw_dir)
        for name in filenames:
            path = base / name
            if path.is_file():
                candidates.append(path)
    if not candidates:
        return None
    return max(candidates, key=lambda p: p.stat().st_mtime)


def _detect_layer(node):
    rtype = node.get("resource_type")
    if rtype == "source":
        return "source"
    name = node.get("name", "")
    fqn = [part.lower() for part in node.get("fqn", [])]
    if "bronze" in fqn or name.startswith("brnz_"):
        return "bronze"
    if "silver" in fqn or name.startswith("slvr_"):
        return "silver"
    if "gold" in fqn or name.startswith("gld_"):
        return "gold"
    return "other"


def _split_top_level_csv(text):
    items = []
    buf = []
    depth = 0
    in_single = False
    for ch in text:
        if ch == "'" and not in_single:
            in_single = True
            buf.append(ch)
        elif ch == "'" and in_single:
            in_single = False
            buf.append(ch)
        elif not in_single:
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth = max(0, depth - 1)
            elif ch == "," and depth == 0:
                part = "".join(buf).strip()
                if part:
                    items.append(part)
                buf = []
                continue
            buf.append(ch)
        else:
            buf.append(ch)
    tail = "".join(buf).strip()
    if tail:
        items.append(tail)
    return items


def _strip_sql_comments_and_config(sql):
    cleaned = re.sub(
        r"\{\{\s*config\(.*?\)\s*\}\}", "", sql, flags=re.IGNORECASE | re.DOTALL
    )
    cleaned = re.sub(r"--[^\n]*", "", cleaned)
    cleaned = re.sub(r"/\*.*?\*/", "", cleaned, flags=re.DOTALL)
    return cleaned.strip()


def _extract_select_body(query):
    """Extract the top-level SELECT ... FROM segment of a query."""
    lower = query.lower()
    sel_idx = lower.find("select")
    if sel_idx == -1:
        return ""
    depth = 0
    in_single = False
    i = sel_idx + 6
    while i < len(query):
        ch = query[i]
        if ch == "'":
            in_single = not in_single
        elif not in_single:
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth = max(0, depth - 1)
            elif depth == 0 and lower[i : i + 4] == "from":
                prev_ok = i == 0 or not (lower[i - 1].isalnum() or lower[i - 1] == "_")
                next_ok = i + 4 >= len(lower) or not (
                    lower[i + 4].isalnum() or lower[i + 4] == "_"
                )
                if prev_ok and next_ok:
                    return query[sel_idx + 6 : i].strip()
        i += 1
    return query[sel_idx + 6 :].strip()


def _parse_projection_item(item):
    """Return (output_col_name_lower, expression_text)."""
    as_match = re.search(r"\bas\s+\[?([a-zA-Z_][a-zA-Z0-9_]*)\]?\s*$", item, flags=re.IGNORECASE)
    if as_match:
        col_name = as_match.group(1).lower()
        expr = item[: as_match.start()].strip()
        return col_name, expr
    plain_match = re.search(
        r"(?:[a-zA-Z_][a-zA-Z0-9_]*\.)?\[?([a-zA-Z_][a-zA-Z0-9_]*)\]?\s*$",
        item,
    )
    if plain_match and item.strip() != "*":
        return plain_match.group(1).lower(), item.strip()
    return None, item.strip()


def _extract_ctes_and_main(sql):
    """Split WITH cte1 AS (...), cte2 AS (...) SELECT ... into ({cte: body}, main_select)."""
    ctes = {}
    s = sql.strip()
    if not re.match(r"^with\b", s, flags=re.IGNORECASE):
        return ctes, s
    pos = re.match(r"^with\s+", s, flags=re.IGNORECASE).end()
    while pos < len(s):
        name_match = re.match(r"([a-zA-Z_][a-zA-Z0-9_]*)\s+as\s*\(", s[pos:], flags=re.IGNORECASE)
        if not name_match:
            break
        cte_name = name_match.group(1).lower()
        body_start = pos + name_match.end()
        depth = 1
        i = body_start
        in_single = False
        while i < len(s) and depth > 0:
            ch = s[i]
            if ch == "'":
                in_single = not in_single
            elif not in_single:
                if ch == "(":
                    depth += 1
                elif ch == ")":
                    depth -= 1
            i += 1
        ctes[cte_name] = s[body_start : i - 1].strip()
        pos = i
        ws = re.match(r"\s*,\s*", s[pos:])
        if ws:
            pos += ws.end()
            continue
        break
    return ctes, s[pos:].strip()


def _extract_alias_map(sql, parent_nodes_by_name):
    """Map SQL table aliases (e.g. 'c', 'p', 'h', 'd', 's') to parent unique_id or CTE name."""
    alias_map = {}
    ref_pattern = re.compile(
        r"(?:from|join)\s+\{\{\s*ref\(\s*['\"]([^'\"]+)['\"]\s*\)\s*\}\}"
        r"(?:\s+(?:as\s+)?([a-zA-Z_][a-zA-Z0-9_]*))?",
        flags=re.IGNORECASE,
    )
    for match in ref_pattern.finditer(sql):
        model_name = match.group(1).lower()
        alias = (match.group(2) or model_name).lower()
        if alias in ("on", "where", "left", "inner", "right", "full", "cross", "group", "order"):
            alias = model_name
        uid = parent_nodes_by_name.get(model_name)
        if uid:
            alias_map[alias] = uid

    src_pattern = re.compile(
        r"(?:from|join)\s+\{\{\s*source\(\s*['\"]([^'\"]+)['\"]\s*,\s*['\"]([^'\"]+)['\"]\s*\)"
        r"\s*\}\}(?:\s+(?:as\s+)?([a-zA-Z_][a-zA-Z0-9_]*))?",
        flags=re.IGNORECASE,
    )
    for match in src_pattern.finditer(sql):
        src_key = f"{match.group(1).lower()}.{match.group(2).lower()}"
        alias = (match.group(3) or match.group(2)).lower()
        if alias in ("on", "where", "left", "inner", "right", "full", "cross", "group", "order"):
            alias = match.group(2).lower()
        uid = parent_nodes_by_name.get(src_key)
        if uid:
            alias_map[alias] = uid

    cte_pattern = re.compile(
        r"(?:from|join)\s+([a-zA-Z_][a-zA-Z0-9_]*)(?:\s+(?:as\s+)?([a-zA-Z_][a-zA-Z0-9_]*))?",
        flags=re.IGNORECASE,
    )
    for match in cte_pattern.finditer(sql):
        tbl = match.group(1).lower()
        alias = (match.group(2) or tbl).lower()
        if alias in ("on", "where", "left", "inner", "right", "full", "cross", "group", "order"):
            alias = tbl
        if tbl not in ("select", "values") and alias not in alias_map:
            alias_map[alias] = f"cte:{tbl}"
    return alias_map


def _resolve_refs_in_expr(expr, alias_map, cte_col_map, parent_cols_map, default_parent_uids):
    """Find list of (parent_uid, parent_col) referenced by SQL expression."""
    found = []
    seen = set()

    def add_pair(uid, col):
        key = (uid, col)
        if key not in seen:
            seen.add(key)
            found.append({"node_id": uid, "column": col})

    # 1. Qualified identifiers: alias.column
    for alias, col in re.findall(r"\b([a-zA-Z_][a-zA-Z0-9_]*)\.([a-zA-Z_][a-zA-Z0-9_]*)\b", expr):
        a_low = alias.lower()
        c_low = col.lower()
        target = alias_map.get(a_low)
        if not target:
            continue
        if target.startswith("cte:"):
            cte_name = target[4:]
            for upstream in cte_col_map.get(cte_name, {}).get(c_low, []):
                add_pair(upstream["node_id"], upstream["column"])
        else:
            known = parent_cols_map.get(target, {})
            actual_col = known.get(c_low, c_low)
            add_pair(target, actual_col)

    # 2. Unqualified identifiers (e.g. Bronze single-table or CTE single-table SELECT)
    if not found:
        tokens = re.findall(r"\b([a-zA-Z_][a-zA-Z0-9_]*)\b", expr)
        # First check any referenced CTE
        cte_targets = [v[4:] for v in alias_map.values() if v.startswith("cte:")]
        for tok in tokens:
            t_low = tok.lower()
            matched_cte = False
            for cte_name in cte_targets:
                if t_low in cte_col_map.get(cte_name, {}):
                    for upstream in cte_col_map[cte_name][t_low]:
                        add_pair(upstream["node_id"], upstream["column"])
                    matched_cte = True
            if matched_cte:
                continue
            for p_uid in default_parent_uids:
                known = parent_cols_map.get(p_uid, {})
                if t_low in known:
                    add_pair(p_uid, known[t_low])

    return found


def build_column_lineage(nodes_by_id):
    """Build column-level lineage expressions and upstream links for every model."""
    parent_lookup = {}
    parent_cols_map = {}
    for uid, node in nodes_by_id.items():
        if node["layer"] == "source":
            parent_lookup[f"{node['source_name'].lower()}.{node['name'].lower()}"] = uid
        else:
            parent_lookup[node["name"].lower()] = uid
        parent_cols_map[uid] = {col["name"].lower(): col["name"] for col in node["columns"]}

    column_edges = []
    for uid, node in nodes_by_id.items():
        if node["layer"] == "source":
            continue
        sql = _strip_sql_comments_and_config(node.get("raw_code", ""))
        if not sql:
            continue
        ctes, main_sql = _extract_ctes_and_main(sql)
        default_parents = node["parents"]

        cte_col_map = {}
        for cte_name, cte_body in ctes.items():
            alias_map = _extract_alias_map(cte_body, parent_lookup)
            select_body = _extract_select_body(cte_body)
            cte_entries = {}
            for item in _split_top_level_csv(select_body):
                col_name, expr = _parse_projection_item(item)
                if not col_name:
                    continue
                refs = _resolve_refs_in_expr(
                    expr, alias_map, cte_col_map, parent_cols_map, default_parents
                )
                cte_entries[col_name] = refs
            cte_col_map[cte_name] = cte_entries

        main_alias_map = _extract_alias_map(main_sql, parent_lookup)
        main_select = _extract_select_body(main_sql)
        col_by_lower = {c["name"].lower(): c for c in node["columns"]}

        # Handle SELECT * from a CTE (e.g. gld_product_performance: select *, ... from metrics)
        cte_star_sources = [v[4:] for v in main_alias_map.values() if v.startswith("cte:")]
        for item in _split_top_level_csv(main_select):
            if item.strip() == "*" or item.strip().endswith(".*"):
                for cte_name in cte_star_sources:
                    for c_low, refs in cte_col_map.get(cte_name, {}).items():
                        if c_low in col_by_lower:
                            col_by_lower[c_low]["upstream"] = refs
                            col_by_lower[c_low]["expression"] = f"{cte_name}.{c_low}"
                continue
            col_name, expr = _parse_projection_item(item)
            if not col_name or col_name not in col_by_lower:
                continue
            refs = _resolve_refs_in_expr(
                expr, main_alias_map, cte_col_map, parent_cols_map, default_parents
            )
            # Resolve references to sibling CTE/output columns (e.g. estimated_profit)
            if not refs and cte_star_sources:
                for tok in re.findall(r"\b([a-zA-Z_][a-zA-Z0-9_]*)\b", expr):
                    t_low = tok.lower()
                    for cte_name in cte_star_sources:
                        if t_low in cte_col_map.get(cte_name, {}):
                            for upstream in cte_col_map[cte_name][t_low]:
                                if upstream not in refs:
                                    refs.append(upstream)
            col_by_lower[col_name]["upstream"] = refs
            col_by_lower[col_name]["expression"] = " ".join(expr.split())

        for col in node["columns"]:
            for up in col.get("upstream", []):
                column_edges.append(
                    {
                        "source_node": up["node_id"],
                        "source_column": up["column"],
                        "target_node": uid,
                        "target_column": col["name"],
                    }
                )

    return column_edges


def fetch_exporter_summary():
    exporter_url = os.getenv("EXPORTER_SUMMARY_URL", "").strip()
    if not exporter_url:
        return None
    try:
        with urllib.request.urlopen(exporter_url, timeout=2) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None


def load_fallback_row_counts(search_dirs):
    path = find_latest_file(search_dirs, ["part1_validation.json"])
    if not path:
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data.get("row_counts", {})
    except Exception:
        return {}


def find_latest_test_results(search_dirs):
    candidates = []
    for raw_dir in search_dirs:
        base = Path(raw_dir)
        for name in (
            "test_results.json",
            "run_results.json",
            "test-results.json",
            "part2-build-results.json",
        ):
            path = base / name
            if path.is_file():
                candidates.append(path)
    candidates.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    for path in candidates:
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        which = str(payload.get("args", {}).get("which", "")).lower()
        if which not in ("test", "build"):
            continue
        if any(r.get("unique_id", "").startswith("test.") for r in payload.get("results", [])):
            return path, payload
    return None, {}


def build_lineage_data(search_dirs=None):
    dirs = search_dirs or [
        p.strip()
        for p in os.getenv("LINEAGE_ARTIFACT_DIRS", ",".join(DEFAULT_SEARCH_DIRS)).split(",")
        if p.strip()
    ]

    manifest_path = find_latest_file(dirs, ["manifest.json"])
    if not manifest_path:
        raise FileNotFoundError(
            f"Could not locate dbt manifest.json in any of: {', '.join(dirs)}. "
            "Run 'dbt docs generate' first."
        )

    catalog_path = find_latest_file(dirs, ["catalog.json"])
    test_results_path, test_results = find_latest_test_results(dirs)

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    catalog = json.loads(catalog_path.read_text(encoding="utf-8")) if catalog_path else {}

    test_status_by_id = {}
    for row in test_results.get("results", []):
        uid = row.get("unique_id", "")
        if uid.startswith("test."):
            test_status_by_id[uid] = {
                "status": row.get("status", "unknown"),
                "execution_time": round(float(row.get("execution_time") or 0.0), 4),
                "failures": row.get("failures", 0),
            }

    exporter_summary = fetch_exporter_summary() or {}
    live_row_counts = exporter_summary.get("model_row_counts") or load_fallback_row_counts(dirs)
    freshness_hours = exporter_summary.get("source_freshness_hours") or {}

    # Collect tests attached to models & columns
    tests_by_model = {}
    tests_by_model_col = {}
    for test_uid, test_node in manifest.get("nodes", {}).items():
        if test_node.get("resource_type") != "test":
            continue
        if not test_node.get("config", {}).get("enabled", True):
            continue
        meta = test_node.get("test_metadata") or {}
        test_name = meta.get("name") or test_node.get("name")
        col_name = test_node.get("column_name")
        status_info = test_status_by_id.get(test_uid, {"status": "not_run", "execution_time": 0.0})
        entry = {
            "id": test_uid,
            "name": test_name,
            "full_name": test_node.get("name"),
            "column": col_name,
            "type": "generic" if meta else "singular",
            "status": status_info["status"],
            "execution_time": status_info["execution_time"],
        }
        attached_models = test_node.get("depends_on", {}).get("nodes", [])
        for target_uid in attached_models:
            tests_by_model.setdefault(target_uid, []).append(entry)
            if col_name:
                tests_by_model_col.setdefault((target_uid, col_name.lower()), []).append(entry)

    nodes_by_id = {}

    # 1. Sources
    for uid, src in manifest.get("sources", {}).items():
        if not src.get("config", {}).get("enabled", True):
            continue
        cat_cols = catalog.get("sources", {}).get(uid, {}).get("columns", {})
        cat_cols_lower = {k.lower(): v for k, v in cat_cols.items()}
        cols = []
        for col_name, col_meta in src.get("columns", {}).items():
            c_info = cat_cols_lower.get(col_name.lower(), {})
            cols.append(
                {
                    "name": col_name,
                    "type": c_info.get("type", ""),
                    "description": col_meta.get("description", ""),
                    "tests": [],
                    "upstream": [],
                    "expression": "",
                }
            )
        src_key = f"{src.get('schema')}.{src.get('name')}"
        nodes_by_id[uid] = {
            "id": uid,
            "name": src.get("name"),
            "display_name": src_key,
            "source_name": src.get("source_name", ""),
            "layer": "source",
            "resource_type": "source",
            "materialized": "source",
            "database": src.get("database", ""),
            "schema": src.get("schema", ""),
            "description": src.get("description", ""),
            "meta": src.get("meta", {}),
            "freshness_hours": freshness_hours.get(src_key),
            "row_count": None,
            "columns": cols,
            "tests": tests_by_model.get(uid, []),
            "parents": [],
            "children": [],
            "raw_code": "",
            "compiled_code": "",
            "file_path": src.get("original_file_path", ""),
        }

    # 2. Enabled Models
    for uid, node in manifest.get("nodes", {}).items():
        if node.get("resource_type") != "model":
            continue
        if not node.get("config", {}).get("enabled", True):
            continue
        layer = _detect_layer(node)
        cat_cols = catalog.get("nodes", {}).get(uid, {}).get("columns", {})
        cat_cols_lower = {k.lower(): v for k, v in cat_cols.items()}
        schema_cols = node.get("columns", {})
        ordered_col_names = list(schema_cols.keys())
        for cname in cat_cols.keys():
            if cname.lower() not in {c.lower() for c in ordered_col_names}:
                ordered_col_names.append(cname)

        cols = []
        for col_name in ordered_col_names:
            c_meta = schema_cols.get(col_name, {})
            c_cat = cat_cols_lower.get(col_name.lower(), {})
            cols.append(
                {
                    "name": col_name,
                    "type": c_cat.get("type", ""),
                    "description": c_meta.get("description", ""),
                    "tests": tests_by_model_col.get((uid, col_name.lower()), []),
                    "upstream": [],
                    "expression": "",
                }
            )

        model_name = node.get("name", "")
        nodes_by_id[uid] = {
            "id": uid,
            "name": model_name,
            "display_name": model_name,
            "source_name": "",
            "layer": layer,
            "resource_type": "model",
            "materialized": node.get("config", {}).get("materialized", "view"),
            "database": node.get("database", ""),
            "schema": node.get("schema", ""),
            "description": node.get("description", ""),
            "meta": node.get("meta", {}),
            "freshness_hours": None,
            "row_count": live_row_counts.get(model_name),
            "columns": cols,
            "tests": tests_by_model.get(uid, []),
            "parents": [],
            "children": [],
            "raw_code": node.get("raw_code", ""),
            "compiled_code": node.get("compiled_code", ""),
            "file_path": node.get("original_file_path", ""),
        }

    # 3. Edges between sources & enabled models
    edges = []
    for uid, node in nodes_by_id.items():
        if node["resource_type"] != "model":
            continue
        raw_parents = manifest["nodes"][uid].get("depends_on", {}).get("nodes", [])
        for p_uid in raw_parents:
            if p_uid in nodes_by_id:
                node["parents"].append(p_uid)
                nodes_by_id[p_uid]["children"].append(uid)
                edges.append({"source": p_uid, "target": uid})

    # 4. Column-level lineage
    column_edges = build_column_lineage(nodes_by_id)

    nodes_list = sorted(
        nodes_by_id.values(),
        key=lambda n: (LAYER_ORDER.get(n["layer"], 9), n["display_name"]),
    )

    total_tests = len(
        [
            t
            for t in manifest.get("nodes", {}).values()
            if t.get("resource_type") == "test" and t.get("config", {}).get("enabled", True)
        ]
    )
    passed_tests = sum(1 for v in test_status_by_id.values() if v["status"] == "pass")

    return {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "project_name": manifest.get("metadata", {}).get("project_name", "dbt_sqlserver_project"),
        "dbt_version": manifest.get("metadata", {}).get("dbt_version", ""),
        "artifact_sources": {
            "manifest": str(manifest_path),
            "catalog": str(catalog_path) if catalog_path else None,
            "test_results": str(test_results_path) if test_results_path else None,
            "live_exporter": bool(exporter_summary.get("sqlserver_up")),
        },
        "stats": {
            "sources": sum(1 for n in nodes_list if n["layer"] == "source"),
            "bronze": sum(1 for n in nodes_list if n["layer"] == "bronze"),
            "silver": sum(1 for n in nodes_list if n["layer"] == "silver"),
            "gold": sum(1 for n in nodes_list if n["layer"] == "gold"),
            "edges": len(edges),
            "column_edges": len(column_edges),
            "total_tests": total_tests,
            "passed_tests": passed_tests,
        },
        "nodes": nodes_list,
        "edges": edges,
        "column_edges": column_edges,
    }


def export_static_html(lineage_data, output_path):
    template_path = Path(__file__).parent / "static" / "index.html"
    html = template_path.read_text(encoding="utf-8")
    embedded = json.dumps(lineage_data, ensure_ascii=False).replace("</", "<\\/")
    marker = "window.__EMBEDDED_LINEAGE__ = null;"
    replacement = f"window.__EMBEDDED_LINEAGE__ = {embedded};"
    if marker not in html:
        raise RuntimeError("Template marker not found in lineage/static/index.html")
    rendered = html.replace(marker, replacement, 1)
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(rendered, encoding="utf-8")
    return out


def main():
    parser = argparse.ArgumentParser(description="Build interactive dbt data lineage artifacts.")
    parser.add_argument(
        "--json-out",
        default="",
        help="Optional path to write normalized lineage JSON.",
    )
    parser.add_argument(
        "--output",
        default="",
        help="Optional path to write a self-contained offline interactive HTML file.",
    )
    args = parser.parse_args()

    data = build_lineage_data()
    if args.json_out:
        out_json = Path(args.json_out)
        out_json.parent.mkdir(parents=True, exist_ok=True)
        out_json.write_text(json.dumps(data, indent=2), encoding="utf-8")
        print(f"Wrote lineage JSON: {out_json}")
    if args.output:
        out_html = export_static_html(data, args.output)
        print(f"Wrote standalone interactive HTML: {out_html}")
    if not args.json_out and not args.output:
        print(json.dumps(data["stats"], indent=2))


if __name__ == "__main__":
    main()
