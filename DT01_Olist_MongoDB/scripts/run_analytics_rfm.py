"""Chạy Aggregation Pipeline đa bảng, MapReduce tính RFM và so sánh tốc độ hai phương pháp."""

import json
import statistics
import time
from datetime import timedelta, timezone
import pandas as pd

from db_config import BRAZIL_REGIONS, RESULTS_DIR, connect_db


def _score_frequency(freq: int) -> int:
    if freq >= 4:
        return 5
    if freq == 3:
        return 4
    if freq == 2:
        return 3
    return 1


def _assign_segment(row) -> str:
    r, f, m = int(row["r_score"]), int(row["f_score"]), int(row["m_score"])
    if f >= 3 and r >= 4 and m >= 4:
        return "Champions"
    if f >= 3 and r >= 3:
        return "Loyal Customers"
    if f >= 3 and r <= 2:
        return "At Risk (Repeat)"
    if f == 1 and r >= 4 and m >= 4:
        return "High-Value New"
    if f == 1 and r >= 4:
        return "Recent Customers"
    if f == 1 and r == 3 and m >= 4:
        return "Big Spenders (One-time)"
    if f == 1 and r == 3:
        return "Potential / Promising"
    return "Hibernating / Lost"


def main() -> None:
    t0 = time.perf_counter()
    client, db = connect_db()

    # 1. Doanh thu & tỷ lệ giao trễ theo bang
    pipe_state = [
        {"$match": {"order_status": "delivered"}},
        {"$lookup": {"from": "customers", "localField": "customer_id", "foreignField": "_id", "as": "customer"}},
        {"$unwind": "$customer"},
        {
            "$group": {
                "_id": "$customer.customer_state",
                "orders_count": {"$sum": 1},
                "unique_customers_set": {"$addToSet": "$customer_unique_id"},
                "items_revenue": {"$sum": "$items_revenue"},
                "freight_total": {"$sum": "$freight_total"},
                "total_revenue": {"$sum": "$order_total_value"},
                "delivered_with_date_count": {"$sum": {"$cond": [{"$ne": ["$is_late_delivery", None]}, 1, 0]}},
                "late_orders_count": {"$sum": {"$cond": [{"$eq": ["$is_late_delivery", True]}, 1, 0]}},
                "avg_delivery_days": {"$avg": "$delivery_days"},
                "avg_review_score": {"$avg": "$avg_review_score"},
            }
        },
        {
            "$project": {
                "_id": 0,
                "customer_state": "$_id",
                "orders_count": 1,
                "unique_customers": {"$size": "$unique_customers_set"},
                "items_revenue": {"$round": ["$items_revenue", 2]},
                "freight_total": {"$round": ["$freight_total", 2]},
                "total_revenue": {"$round": ["$total_revenue", 2]},
                "avg_order_value": {"$round": [{"$divide": ["$total_revenue", "$orders_count"]}, 2]},
                "delivered_with_date_count": 1,
                "late_orders_count": 1,
                "late_delivery_rate_pct": {
                    "$round": [
                        {"$multiply": [{"$divide": ["$late_orders_count", {"$max": ["$delivered_with_date_count", 1]}]}, 100.0]},
                        2,
                    ]
                },
                "avg_delivery_days": {"$round": ["$avg_delivery_days", 2]},
                "avg_review_score": {"$round": ["$avg_review_score", 2]},
            }
        },
        {"$sort": {"total_revenue": -1}},
    ]
    df_state = pd.DataFrame(list(db.orders.aggregate(pipe_state, allowDiskUse=True)))
    df_state["region"] = df_state["customer_state"].map(BRAZIL_REGIONS).fillna("Other")
    df_state.to_csv(RESULTS_DIR / "revenue_by_state.csv", index=False, encoding="utf-8-sig")
    print(f"Aggregation bang: {len(df_state)} bang | Top 1: {df_state.iloc[0]['customer_state']} ({df_state.iloc[0]['total_revenue']:,.2f} BRL)")

    # 2. Doanh thu theo ngành hàng ($unwind order_items -> $lookup products)
    pipe_cat = [
        {"$match": {"order_status": "delivered"}},
        {"$unwind": "$order_items"},
        {"$lookup": {"from": "products", "localField": "order_items.product_id", "foreignField": "_id", "as": "product"}},
        {"$unwind": "$product"},
        {
            "$group": {
                "_id": "$product.product_category_name_english",
                "items_sold": {"$sum": 1},
                "distinct_orders_set": {"$addToSet": "$_id"},
                "product_revenue": {"$sum": "$order_items.price"},
                "freight_revenue": {"$sum": "$order_items.freight_value"},
                "total_revenue": {"$sum": "$order_items.item_total"},
                "valid_date_items": {"$sum": {"$cond": [{"$ne": ["$is_late_delivery", None]}, 1, 0]}},
                "late_items": {"$sum": {"$cond": [{"$eq": ["$is_late_delivery", True]}, 1, 0]}},
            }
        },
        {
            "$project": {
                "_id": 0,
                "category_en": "$_id",
                "items_sold": 1,
                "distinct_orders": {"$size": "$distinct_orders_set"},
                "product_revenue": {"$round": ["$product_revenue", 2]},
                "freight_revenue": {"$round": ["$freight_revenue", 2]},
                "total_revenue": {"$round": ["$total_revenue", 2]},
                "avg_item_price": {"$round": [{"$divide": ["$product_revenue", "$items_sold"]}, 2]},
                "late_items_rate_pct": {
                    "$round": [
                        {"$multiply": [{"$divide": ["$late_items", {"$max": ["$valid_date_items", 1]}]}, 100.0]},
                        2,
                    ]
                },
            }
        },
        {"$sort": {"total_revenue": -1}},
    ]
    df_cat = pd.DataFrame(list(db.orders.aggregate(pipe_cat, allowDiskUse=True)))
    df_cat.to_csv(RESULTS_DIR / "revenue_by_category.csv", index=False, encoding="utf-8-sig")
    print(f"Aggregation ngành hàng: {len(df_cat)} ngành | Top 1: {df_cat.iloc[0]['category_en']} ({df_cat.iloc[0]['total_revenue']:,.2f} BRL)")

    # 3. Doanh thu & tỷ lệ giao trễ theo tháng (tính đủ doanh thu 8 đơn thiếu ngày giao; chỉ loại khỏi mẫu số tỷ lệ trễ)
    pipe_monthly = [
        {"$match": {"order_status": "delivered"}},
        {
            "$project": {
                "year_month": {"$dateToString": {"format": "%Y-%m", "date": "$order_purchase_timestamp"}},
                "has_valid_date": {"$cond": [{"$ne": ["$is_late_delivery", None]}, 1, 0]},
                "is_late": {"$cond": [{"$eq": ["$is_late_delivery", True]}, 1, 0]},
                "delivery_days": 1,
                "delay_days": 1,
                "order_total_value": 1,
                "items_revenue": 1,
            }
        },
        {
            "$group": {
                "_id": "$year_month",
                "orders_count": {"$sum": 1},
                "valid_delivery_date_orders": {"$sum": "$has_valid_date"},
                "late_orders": {"$sum": "$is_late"},
                "items_revenue": {"$sum": "$items_revenue"},
                "total_revenue": {"$sum": "$order_total_value"},
                "avg_delivery_days": {"$avg": "$delivery_days"},
                "avg_delay_days": {"$avg": "$delay_days"},
            }
        },
        {
            "$project": {
                "_id": 0,
                "year_month": "$_id",
                "orders_count": 1,
                "valid_delivery_date_orders": 1,
                "late_orders": 1,
                "late_rate_pct": {
                    "$round": [
                        {"$multiply": [{"$divide": ["$late_orders", {"$max": ["$valid_delivery_date_orders", 1]}]}, 100.0]},
                        2,
                    ]
                },
                "items_revenue": {"$round": ["$items_revenue", 2]},
                "total_revenue": {"$round": ["$total_revenue", 2]},
                "avg_delivery_days": {"$round": ["$avg_delivery_days", 2]},
                "avg_delay_days": {"$round": ["$avg_delay_days", 2]},
            }
        },
        {"$sort": {"year_month": 1}},
    ]
    df_monthly = pd.DataFrame(list(db.orders.aggregate(pipe_monthly, allowDiskUse=True)))
    df_monthly.to_csv(RESULTS_DIR / "late_delivery_monthly.csv", index=False, encoding="utf-8-sig")
    rev_2017_2018 = float(df_monthly[df_monthly["year_month"] >= "2017-01"]["total_revenue"].sum())
    print(f"Aggregation tháng: {len(df_monthly)} tháng | Doanh thu 2017-2018: {rev_2017_2018:,.2f} BRL")

    # 4. Phương thức thanh toán
    pipe_pay = [
        {"$match": {"order_status": "delivered"}},
        {"$unwind": "$order_payments"},
        {
            "$group": {
                "_id": "$order_payments.payment_type",
                "transactions_count": {"$sum": 1},
                "total_payment_value": {"$sum": "$order_payments.payment_value"},
                "avg_installments": {"$avg": "$order_payments.payment_installments"},
            }
        },
        {
            "$project": {
                "_id": 0,
                "payment_type": "$_id",
                "transactions_count": 1,
                "total_payment_value": {"$round": ["$total_payment_value", 2]},
                "avg_installments": {"$round": ["$avg_installments", 2]},
            }
        },
        {"$sort": {"total_payment_value": -1}},
    ]
    pd.DataFrame(list(db.orders.aggregate(pipe_pay, allowDiskUse=True))).to_csv(
        RESULTS_DIR / "payment_methods.csv", index=False, encoding="utf-8-sig"
    )

    # 5. MapReduce RFM vs. Aggregation Pipeline
    max_dt_val = list(
        db.orders.aggregate([
            {"$match": {"order_status": "delivered"}},
            {"$group": {"_id": None, "max_dt": {"$max": "$order_purchase_timestamp"}}},
        ])
    )[0]["max_dt"]
    if max_dt_val.tzinfo is None:
        max_dt_val = max_dt_val.replace(tzinfo=timezone.utc)
    ref_dt = max_dt_val + timedelta(days=1)
    ref_ms = int(ref_dt.timestamp() * 1000)

    map_js = """
    function() {
        if (!this.customer_unique_id || !this.order_purchase_timestamp) return;
        emit(this.customer_unique_id, {
            last_ms: this.order_purchase_timestamp.getTime(),
            frequency: 1,
            monetary: this.order_total_value || 0
        });
    }
    """
    reduce_js = """
    function(key, values) {
        var max_ms = values[0].last_ms;
        var freq = 0;
        var mon = 0.0;
        for (var i = 0; i < values.length; i++) {
            if (values[i].last_ms > max_ms) max_ms = values[i].last_ms;
            freq += values[i].frequency;
            mon += values[i].monetary;
        }
        return { last_ms: max_ms, frequency: freq, monetary: mon };
    }
    """
    finalize_js = """
    function(key, val) {
        var recency_days = Math.round(((refDateMs - val.last_ms) / 86400000.0) * 100) / 100;
        return {
            recency_days: recency_days,
            frequency: val.frequency,
            monetary: Math.round(val.monetary * 100) / 100
        };
    }
    """

    agg_rfm = [
        {"$match": {"order_status": "delivered"}},
        {
            "$group": {
                "_id": "$customer_unique_id",
                "last_purchase": {"$max": "$order_purchase_timestamp"},
                "frequency": {"$sum": 1},
                "monetary": {"$sum": "$order_total_value"},
            }
        },
        {
            "$project": {
                "_id": 1,
                "recency_days": {"$round": [{"$divide": [{"$subtract": [ref_dt, "$last_purchase"]}, 86400000.0]}, 2]},
                "frequency": 1,
                "monetary": {"$round": ["$monetary", 2]},
            }
        },
        {"$out": "rfm_aggregation_out"},
    ]

    n_runs = 5
    mr_times, agg_times, run_rows = [], [], []
    print(f"\nBenchmark RFM ({n_runs} lần chạy):")
    for run_idx in range(1, n_runs + 1):
        t_mr = time.perf_counter()
        db.command({
            "mapReduce": "orders",
            "map": map_js,
            "reduce": reduce_js,
            "finalize": finalize_js,
            "query": {"order_status": "delivered"},
            "scope": {"refDateMs": ref_ms},
            "out": {"replace": "rfm_mapreduce_out"},
        })
        dur_mr = time.perf_counter() - t_mr
        mr_times.append(dur_mr)
        run_rows.append({"run": run_idx, "method": "MapReduce", "elapsed_sec": round(dur_mr, 4)})

        t_agg = time.perf_counter()
        list(db.orders.aggregate(agg_rfm, allowDiskUse=True))
        dur_agg = time.perf_counter() - t_agg
        agg_times.append(dur_agg)
        run_rows.append({"run": run_idx, "method": "Aggregation Pipeline", "elapsed_sec": round(dur_agg, 4)})
        print(f"  Lần {run_idx}: MapReduce={dur_mr:.3f}s | Aggregation={dur_agg:.3f}s")

    df_mr = pd.DataFrame([
        {
            "customer_unique_id": d["_id"],
            "mr_recency": float(d["value"]["recency_days"]),
            "mr_frequency": int(d["value"]["frequency"]),
            "mr_monetary": float(d["value"]["monetary"]),
        }
        for d in db.rfm_mapreduce_out.find({})
    ])
    df_agg = pd.DataFrame([
        {
            "customer_unique_id": d["_id"],
            "recency_days": float(d["recency_days"]),
            "frequency": int(d["frequency"]),
            "monetary": float(d["monetary"]),
        }
        for d in db.rfm_aggregation_out.find({}).sort("_id", 1)
    ])

    assert len(df_mr) == len(df_agg)
    chk = df_mr.merge(df_agg, on="customer_unique_id", how="inner")
    max_dr = float((chk["mr_recency"] - chk["recency_days"]).abs().max())
    max_df = int((chk["mr_frequency"] - chk["frequency"]).abs().max())
    max_dm = float((chk["mr_monetary"] - chk["monetary"]).abs().max())
    assert max_dr < 0.05 and max_df == 0 and max_dm < 0.05

    mr_mean = round(statistics.mean(mr_times), 4)
    agg_mean = round(statistics.mean(agg_times), 4)
    speedup = round(mr_mean / max(agg_mean, 1e-6), 2)
    print(f"Trung bình: MapReduce={mr_mean:.3f}s | Aggregation={agg_mean:.3f}s (nhanh hơn x{speedup})")

    # 6. Chấm điểm & phân khúc khách hàng RFM (sắp xếp cố định theo customer_unique_id để rank(first) hoàn toàn xác định)
    df_rfm = df_agg.sort_values("customer_unique_id", kind="mergesort").reset_index(drop=True)
    df_rfm["r_score"] = pd.qcut(df_rfm["recency_days"].rank(method="first"), q=5, labels=[5, 4, 3, 2, 1]).astype(int)
    df_rfm["f_score"] = df_rfm["frequency"].apply(_score_frequency).astype(int)
    df_rfm["m_score"] = pd.qcut(df_rfm["monetary"].rank(method="first"), q=5, labels=[1, 2, 3, 4, 5]).astype(int)
    df_rfm["rfm_code"] = df_rfm["r_score"].astype(str) + df_rfm["f_score"].astype(str) + df_rfm["m_score"].astype(str)
    df_rfm["segment"] = df_rfm.apply(_assign_segment, axis=1)

    cust_geo = list(db.customers.aggregate([
        {"$group": {"_id": "$customer_unique_id", "customer_state": {"$first": "$customer_state"}, "region": {"$first": "$region"}}}
    ]))
    df_rfm = df_rfm.merge(
        pd.DataFrame([{"customer_unique_id": r["_id"], "customer_state": r["customer_state"], "region": r["region"]} for r in cust_geo]),
        on="customer_unique_id",
        how="left",
    )

    db.rfm_customer_segments.drop()
    seg_records = [
        {
            "_id": r.customer_unique_id,
            "customer_unique_id": r.customer_unique_id,
            "customer_state": r.customer_state,
            "region": r.region,
            "recency_days": float(r.recency_days),
            "frequency": int(r.frequency),
            "monetary": float(r.monetary),
            "r_score": int(r.r_score),
            "f_score": int(r.f_score),
            "m_score": int(r.m_score),
            "rfm_code": r.rfm_code,
            "segment": r.segment,
        }
        for r in df_rfm.itertuples(index=False)
    ]
    for i in range(0, len(seg_records), 5000):
        db.rfm_customer_segments.insert_many(seg_records[i : i + 5000], ordered=False)
    db.rfm_customer_segments.create_index([("segment", 1), ("monetary", -1)], name="idx_rfm_segment_monetary")

    seg_summary = (
        df_rfm.groupby("segment", as_index=False)
        .agg(
            customers_count=("customer_unique_id", "count"),
            avg_recency_days=("recency_days", "mean"),
            avg_frequency=("frequency", "mean"),
            avg_monetary=("monetary", "mean"),
            total_monetary=("monetary", "sum"),
        )
        .sort_values("total_monetary", ascending=False)
    )
    total_cust = len(df_rfm)
    total_rev = float(df_rfm["monetary"].sum())
    seg_summary["customers_pct"] = (seg_summary["customers_count"] * 100.0 / total_cust).round(2)
    seg_summary["revenue_pct"] = (seg_summary["total_monetary"] * 100.0 / total_rev).round(2)
    for c in ("avg_recency_days", "avg_frequency", "avg_monetary", "total_monetary"):
        seg_summary[c] = seg_summary[c].round(2)

    seg_summary.to_csv(RESULTS_DIR / "rfm_segment_summary.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(run_rows).to_csv(RESULTS_DIR / "rfm_benchmark_runs.csv", index=False, encoding="utf-8-sig")

    (RESULTS_DIR / "rfm_benchmark.json").write_text(
        json.dumps(
            {
                "reference_snapshot_utc": ref_dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "customers_evaluated": total_cust,
                "iterations": n_runs,
                "mapreduce": {
                    "runs_sec": [round(x, 4) for x in mr_times],
                    "mean_sec": mr_mean,
                    "median_sec": round(statistics.median(mr_times), 4),
                    "min_sec": round(min(mr_times), 4),
                    "max_sec": round(max(mr_times), 4),
                    "std_sec": round(statistics.stdev(mr_times), 4),
                },
                "aggregation": {
                    "runs_sec": [round(x, 4) for x in agg_times],
                    "mean_sec": agg_mean,
                    "median_sec": round(statistics.median(agg_times), 4),
                    "min_sec": round(min(agg_times), 4),
                    "max_sec": round(max(agg_times), 4),
                    "std_sec": round(statistics.stdev(agg_times), 4),
                },
                "aggregation_speedup_vs_mapreduce": speedup,
                "cross_check_max_abs_diff": {"recency_days": max_dr, "frequency": max_df, "monetary": max_dm},
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    (RESULTS_DIR / "analytics_summary.json").write_text(
        json.dumps(
            {
                "delivered_orders_analyzed": int(df_state["orders_count"].sum()),
                "total_delivered_revenue_brl": round(float(df_state["total_revenue"].sum()), 2),
                "total_items_revenue_brl": round(float(df_state["items_revenue"].sum()), 2),
                "total_freight_brl": round(float(df_state["freight_total"].sum()), 2),
                "overall_late_orders": int(df_state["late_orders_count"].sum()),
                "overall_valid_delivered_with_dates": int(df_state["delivered_with_date_count"].sum()),
                "overall_late_rate_pct": round(
                    float(df_state["late_orders_count"].sum()) * 100.0 / float(df_state["delivered_with_date_count"].sum()),
                    2,
                ),
                "top_state": df_state.iloc[0]["customer_state"],
                "top_state_revenue_brl": float(df_state.iloc[0]["total_revenue"]),
                "top_category": df_cat.iloc[0]["category_en"],
                "top_category_revenue_brl": float(df_cat.iloc[0]["total_revenue"]),
                "rfm_customers_segmented": total_cust,
                "repeat_customers_count": int((df_rfm["frequency"] >= 2).sum()),
                "repeat_customers_pct": round(float((df_rfm["frequency"] >= 2).sum()) * 100.0 / total_cust, 2),
                "elapsed_seconds": round(time.perf_counter() - t0, 2),
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    client.close()
    print(f"Xong phân tích & RFM ({time.perf_counter() - t0:.2f}s).")


if __name__ == "__main__":
    main()
