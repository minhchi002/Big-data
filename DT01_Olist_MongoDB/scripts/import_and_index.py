"""Nạp 5 tệp NDJSON vào MongoDB, tạo Compound Index và chạy explain() so sánh COLLSCAN vs IXSCAN."""

import json
import time
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd

from db_config import DATA_JSON_DIR, MONGO_DB, RESULTS_DIR, connect_db

ORDER_DATE_FIELDS = (
    "order_purchase_timestamp",
    "order_approved_at",
    "order_delivered_carrier_date",
    "order_delivered_customer_date",
    "order_estimated_delivery_date",
)


def _to_dt(val):
    if val is None or not isinstance(val, str):
        return val
    return datetime.fromisoformat(val.replace("Z", "+00:00"))


def _convert_order_dates(doc: dict) -> dict:
    for field in ORDER_DATE_FIELDS:
        if doc.get(field):
            doc[field] = _to_dt(doc[field])
    for item in doc.get("order_items", []):
        if item.get("shipping_limit_date"):
            item["shipping_limit_date"] = _to_dt(item["shipping_limit_date"])
    for rev in doc.get("order_reviews", []):
        if rev.get("review_creation_date"):
            rev["review_creation_date"] = _to_dt(rev["review_creation_date"])
        if rev.get("review_answer_timestamp"):
            rev["review_answer_timestamp"] = _to_dt(rev["review_answer_timestamp"])
    return doc


def _load_ndjson(db, col_name: str, path: Path, transform=None, batch_size: int = 5000) -> int:
    col = db[col_name]
    col.drop()
    batch = []
    count = 0
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            doc = json.loads(line)
            if transform:
                doc = transform(doc)
            batch.append(doc)
            if len(batch) >= batch_size:
                col.insert_many(batch, ordered=False)
                count += len(batch)
                batch.clear()
        if batch:
            col.insert_many(batch, ordered=False)
            count += len(batch)
    return count


def _walk_stages(node: dict, stages: list[str], index_names: list[str]) -> None:
    if not isinstance(node, dict):
        return
    if node.get("stage"):
        stages.append(node["stage"])
    if node.get("indexName"):
        index_names.append(node["indexName"])
    if "inputStage" in node:
        _walk_stages(node["inputStage"], stages, index_names)
    for child in node.get("inputStages", []):
        _walk_stages(child, stages, index_names)
    for shard in node.get("shards", []):
        _walk_stages(shard.get("executionStages", {}), stages, index_names)


def _explain_metrics(explain_doc: dict) -> dict:
    stats = explain_doc.get("executionStats", {})
    stages: list[str] = []
    index_names: list[str] = []
    _walk_stages(stats.get("executionStages", {}), stages, index_names)

    if "IXSCAN" in stages:
        scan_type = "IXSCAN"
    elif "COLLSCAN" in stages:
        scan_type = "COLLSCAN"
    else:
        scan_type = stages[-1] if stages else "UNKNOWN"

    return {
        "scan_type": scan_type,
        "stage_chain": " -> ".join(stages),
        "has_in_memory_sort": "SORT" in stages,
        "index_name": index_names[0] if index_names else None,
        "execution_time_ms": int(stats.get("executionTimeMillis", 0)),
        "total_docs_examined": int(stats.get("totalDocsExamined", 0)),
        "total_keys_examined": int(stats.get("totalKeysExamined", 0)),
        "n_returned": int(stats.get("nReturned", 0)),
    }


def _benchmark_explain(db, col_name: str, query_filter: dict, sort_spec: dict | None, runs: int = 5) -> dict:
    cmd = {"find": col_name, "filter": query_filter}
    if sort_spec:
        cmd["sort"] = sort_spec

    times = []
    last = None
    for _ in range(runs):
        res = db.command({"explain": cmd, "verbosity": "executionStats"})
        m = _explain_metrics(res)
        times.append(m["execution_time_ms"])
        last = m
    last["execution_time_ms_avg"] = round(sum(times) / len(times), 2)
    last["execution_time_ms_runs"] = times
    return last


def main() -> None:
    t0 = time.perf_counter()
    client, db = connect_db()
    client.drop_database(MONGO_DB)
    db = client[MONGO_DB]

    specs = [
        ("customers", DATA_JSON_DIR / "customers.ndjson", None),
        ("products", DATA_JSON_DIR / "products.ndjson", None),
        ("sellers", DATA_JSON_DIR / "sellers.ndjson", None),
        ("geolocation", DATA_JSON_DIR / "geolocation.ndjson", None),
        ("orders", DATA_JSON_DIR / "orders.ndjson", _convert_order_dates),
    ]

    col_stats = {}
    for col_name, path, fn in specs:
        t_c = time.perf_counter()
        n = _load_ndjson(db, col_name, path, transform=fn)
        cs = db.command("collStats", col_name)
        col_stats[col_name] = {
            "documents": int(cs.get("count", n)),
            "data_size_mb": round(cs.get("size", 0) / (1024 * 1024), 2),
            "storage_size_mb": round(cs.get("storageSize", 0) / (1024 * 1024), 2),
            "avg_obj_size_bytes": int(cs.get("avgObjSize", 0)),
            "load_seconds": round(time.perf_counter() - t_c, 2),
        }
        print(f"Đã nạp {col_name:<11}: {col_stats[col_name]['documents']:>6,} docs ({col_stats[col_name]['data_size_mb']:.2f} MB)")

    top_prod = list(db.orders.aggregate([
        {"$match": {"order_status": "delivered"}},
        {"$unwind": "$order_items"},
        {"$group": {"_id": "$order_items.product_id", "cnt": {"$sum": 1}}},
        {"$sort": {"cnt": -1}},
        {"$limit": 1},
    ]))[0]["_id"]

    queries = [
        {
            "query_id": "Q1_Status_DateSort",
            "description": "Lọc đơn delivered trong nửa đầu 2018 và sắp xếp giảm dần theo ngày mua",
            "collection": "orders",
            "filter": {
                "order_status": "delivered",
                "order_purchase_timestamp": {
                    "$gte": datetime(2018, 1, 1, tzinfo=timezone.utc),
                    "$lt": datetime(2018, 7, 1, tzinfo=timezone.utc),
                },
            },
            "sort": {"order_purchase_timestamp": -1},
            "index_keys": [("order_status", 1), ("order_purchase_timestamp", -1)],
            "index_name": "idx_orders_status_purchase_ts",
        },
        {
            "query_id": "Q2_Late_Delivery_2018",
            "description": "Truy vấn các đơn delivered bị giao trễ trong năm 2018",
            "collection": "orders",
            "filter": {
                "order_status": "delivered",
                "is_late_delivery": True,
                "order_purchase_timestamp": {"$gte": datetime(2018, 1, 1, tzinfo=timezone.utc)},
            },
            "sort": {"order_purchase_timestamp": -1},
            "index_keys": [("order_status", 1), ("is_late_delivery", 1), ("order_purchase_timestamp", -1)],
            "index_name": "idx_orders_status_late_ts",
        },
        {
            "query_id": "Q3_Item_Product_Multikey",
            "description": f"Lọc đơn delivered chứa sản phẩm bán chạy nhất ({top_prod[:10]}...)",
            "collection": "orders",
            "filter": {
                "order_items.product_id": top_prod,
                "order_status": "delivered",
            },
            "sort": None,
            "index_keys": [("order_items.product_id", 1), ("order_status", 1)],
            "index_name": "idx_orders_item_product_status",
        },
        {
            "query_id": "Q4_Customer_State_City",
            "description": "Lọc khách hàng tại bang SP và thành phố sao paulo",
            "collection": "customers",
            "filter": {"customer_state": "SP", "customer_city": "sao paulo"},
            "sort": None,
            "index_keys": [("customer_state", 1), ("customer_city", 1)],
            "index_name": "idx_customers_state_city",
        },
    ]

    print("\nĐo explain() trước khi tạo index (COLLSCAN):")
    before_map = {}
    for q in queries:
        m = _benchmark_explain(db, q["collection"], q["filter"], q["sort"], runs=5)
        assert m["scan_type"] == "COLLSCAN" and m["total_keys_examined"] == 0
        before_map[q["query_id"]] = m
        print(f"  {q['query_id']:<25} | {m['scan_type']} | docs={m['total_docs_examined']:>6,} | {m['execution_time_ms_avg']:>6.2f} ms")

    created_indexes = []
    for q in queries:
        name = db[q["collection"]].create_index(q["index_keys"], name=q["index_name"])
        created_indexes.append({"collection": q["collection"], "name": name, "keys": str(q["index_keys"])})

    for col_name, keys, name in (
        ("orders", [("customer_id", 1)], "idx_orders_customer_id"),
        ("orders", [("customer_unique_id", 1)], "idx_orders_customer_unique_id"),
        ("orders", [("order_items.seller_id", 1)], "idx_orders_item_seller_id"),
        ("products", [("product_category_name_english", 1)], "idx_products_category_en"),
        ("customers", [("customer_unique_id", 1)], "idx_customers_unique_id"),
    ):
        db[col_name].create_index(keys, name=name)
        created_indexes.append({"collection": col_name, "name": name, "keys": str(keys)})

    print("\nĐo explain() sau khi tạo Compound Index (IXSCAN):")
    after_map = {}
    rows = []
    for q in queries:
        m_after = _benchmark_explain(db, q["collection"], q["filter"], q["sort"], runs=5)
        m_before = before_map[q["query_id"]]
        assert m_after["scan_type"] == "IXSCAN"
        after_map[q["query_id"]] = m_after

        docs_red = round((1.0 - m_after["total_docs_examined"] / max(m_before["total_docs_examined"], 1)) * 100.0, 2)
        speedup = round(m_before["execution_time_ms_avg"] / max(m_after["execution_time_ms_avg"], 0.1), 2)
        print(f"  {q['query_id']:<25} | {m_after['scan_type']} | docs={m_after['total_docs_examined']:>6,} (-{docs_red}%) | {m_after['execution_time_ms_avg']:>5.2f} ms (x{speedup})")

        rows.append({
            "query_id": q["query_id"],
            "collection": q["collection"],
            "description": q["description"],
            "compound_index": str(q["index_keys"]),
            "before_stage": m_before["scan_type"],
            "before_in_memory_sort": m_before["has_in_memory_sort"],
            "before_docs_examined": m_before["total_docs_examined"],
            "before_keys_examined": m_before["total_keys_examined"],
            "before_exec_ms_avg": m_before["execution_time_ms_avg"],
            "after_stage": m_after["scan_type"],
            "after_in_memory_sort": m_after["has_in_memory_sort"],
            "after_index_used": m_after["index_name"],
            "after_docs_examined": m_after["total_docs_examined"],
            "after_keys_examined": m_after["total_keys_examined"],
            "after_exec_ms_avg": m_after["execution_time_ms_avg"],
            "n_returned": m_after["n_returned"],
            "docs_reduction_pct": docs_red,
            "speedup_ratio": speedup,
        })

    pd.DataFrame(rows).to_csv(RESULTS_DIR / "explain_collscan_vs_ixscan.csv", index=False, encoding="utf-8-sig")
    (RESULTS_DIR / "explain_details.json").write_text(
        json.dumps(
            {
                "database": MONGO_DB,
                "top_product_id_tested": top_prod,
                "created_indexes": created_indexes,
                "comparison": rows,
                "before_raw": before_map,
                "after_raw": after_map,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    (RESULTS_DIR / "collection_stats.json").write_text(
        json.dumps(
            {
                "database": MONGO_DB,
                "architecture": "Hybrid Document Model (nhúng order_items/order_payments/order_reviews trong orders; tham chiếu customers, products, sellers, geolocation)",
                "collections": col_stats,
                "elapsed_seconds": round(time.perf_counter() - t0, 2),
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    client.close()
    print(f"\nXong nạp MongoDB & benchmark index ({time.perf_counter() - t0:.2f}s).")


if __name__ == "__main__":
    main()
