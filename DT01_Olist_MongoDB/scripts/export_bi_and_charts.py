"""Xuất 4 bảng CSV sạch phục vụ BI (Looker Studio / Tableau Public) và vẽ 6 biểu đồ 300 DPI."""

import json
import time
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
import seaborn as sns
import pandas as pd

from db_config import BI_EXPORTS_DIR, FIGURES_DIR, RESULTS_DIR, connect_db

sns.set_theme(style="whitegrid", context="notebook")
plt.rcParams["font.sans-serif"] = ["DejaVu Sans", "Arial", "Segoe UI"]
plt.rcParams["axes.unicode_minus"] = False

COLORS = {
    "navy": "#0F172A",
    "blue": "#2563EB",
    "teal": "#0D9488",
    "amber": "#D97706",
    "red": "#DC2626",
    "purple": "#7C3AED",
    "orange": "#F97316",
}


def _export_bi_csvs(db) -> dict:
    fact_pipeline = [
        {"$match": {"order_status": "delivered"}},
        {"$unwind": "$order_items"},
        {"$lookup": {"from": "customers", "localField": "customer_id", "foreignField": "_id", "as": "cust"}},
        {"$unwind": "$cust"},
        {"$lookup": {"from": "products", "localField": "order_items.product_id", "foreignField": "_id", "as": "prod"}},
        {"$unwind": "$prod"},
        {
            "$project": {
                "_id": 0,
                "order_id": "$_id",
                "order_item_id": "$order_items.order_item_id",
                "customer_unique_id": "$customer_unique_id",
                "purchase_date": {"$dateToString": {"format": "%Y-%m-%d", "date": "$order_purchase_timestamp"}},
                "year": {"$year": "$order_purchase_timestamp"},
                "year_month": {"$dateToString": {"format": "%Y-%m", "date": "$order_purchase_timestamp"}},
                "customer_state": "$cust.customer_state",
                "customer_city": "$cust.customer_city",
                "region": "$cust.region",
                "product_id": "$order_items.product_id",
                "seller_id": "$order_items.seller_id",
                "category_en": "$prod.product_category_name_english",
                "price": "$order_items.price",
                "freight_value": "$order_items.freight_value",
                "item_total": "$order_items.item_total",
                "is_late_delivery": "$is_late_delivery",
                "delivery_days": "$delivery_days",
                "delay_days": "$delay_days",
                "avg_review_score": "$avg_review_score",
                "primary_payment_type": {"$ifNull": [{"$arrayElemAt": ["$order_payments.payment_type", 0]}, "unknown"]},
            }
        },
    ]
    df_fact = pd.DataFrame(list(db.orders.aggregate(fact_pipeline, allowDiskUse=True)))

    df_state = pd.read_csv(RESULTS_DIR / "revenue_by_state.csv")
    geo_rows = list(db.geolocation.aggregate([
        {"$group": {"_id": "$state", "state_lat": {"$avg": "$avg_lat"}, "state_lng": {"$avg": "$avg_lng"}}},
        {"$project": {"_id": 0, "customer_state": "$_id", "state_lat": {"$round": ["$state_lat", 4]}, "state_lng": {"$round": ["$state_lng", 4]}}},
    ]))
    df_state_bi = df_state.merge(pd.DataFrame(geo_rows), on="customer_state", how="left")
    df_state_bi.to_csv(BI_EXPORTS_DIR / "bi_revenue_by_state.csv", index=False, encoding="utf-8-sig")

    df_cat = pd.read_csv(RESULTS_DIR / "revenue_by_category.csv")
    df_monthly = pd.read_csv(RESULTS_DIR / "late_delivery_monthly.csv")

    df_rfm_cust = pd.DataFrame(list(db.rfm_customer_segments.find({}, {"_id": 0})))
    df_rfm_cust.to_csv(BI_EXPORTS_DIR / "bi_customer_rfm_segments.csv", index=False, encoding="utf-8-sig")

    # Xuất thêm bảng tổng hợp chuẩn UTF-8 không BOM dành riêng cho Looker Studio File Upload
    df_looker = df_fact.merge(
        df_rfm_cust[["customer_unique_id", "segment"]].rename(columns={"segment": "rfm_segment"}),
        on="customer_unique_id",
        how="left",
    )
    df_looker["rfm_segment"] = df_looker["rfm_segment"].fillna("Unknown")
    df_looker["state_iso"] = "BR-" + df_looker["customer_state"].astype(str)
    df_looker["is_late_num"] = df_looker["is_late_delivery"].map({True: 1, False: 0}).astype("Int64")
    df_looker["late_order_id"] = df_looker["order_id"].where(df_looker["is_late_delivery"] == True, "")
    df_looker["valid_delivery_order_id"] = df_looker["order_id"].where(df_looker["is_late_delivery"].notna(), "")
    looker_cols = [
        "order_id",
        "customer_unique_id",
        "purchase_date",
        "year",
        "year_month",
        "region",
        "customer_state",
        "state_iso",
        "category_en",
        "rfm_segment",
        "primary_payment_type",
        "price",
        "freight_value",
        "item_total",
        "is_late_num",
        "late_order_id",
        "valid_delivery_order_id",
        "delivery_days",
        "avg_review_score",
    ]
    df_looker[looker_cols].to_csv(BI_EXPORTS_DIR / "bi_looker_master.csv", index=False, encoding="utf-8")

    df_rfm_seg = pd.read_csv(RESULTS_DIR / "rfm_segment_summary.csv")

    df_idx = pd.read_csv(RESULTS_DIR / "explain_collscan_vs_ixscan.csv")
    bench_mr = json.loads((RESULTS_DIR / "rfm_benchmark.json").read_text(encoding="utf-8"))
    bench_rows = [
        {
            "benchmark_group": "Index Optimization (explain)",
            "task_name": r.query_id,
            "baseline_label": r.before_stage,
            "baseline_value": r.before_exec_ms_avg,
            "optimized_label": r.after_stage,
            "optimized_value": r.after_exec_ms_avg,
            "unit": "ms",
            "speedup_ratio": r.speedup_ratio,
            "extra_note": f"Docs: {r.before_docs_examined:,} -> {r.after_docs_examined:,} (-{r.docs_reduction_pct}%)",
        }
        for r in df_idx.itertuples(index=False)
    ]
    bench_rows.append({
        "benchmark_group": "RFM Computation",
        "task_name": "RFM_93K_Customers",
        "baseline_label": "MapReduce (JS Engine)",
        "baseline_value": bench_mr["mapreduce"]["mean_sec"],
        "optimized_label": "Aggregation Pipeline",
        "optimized_value": bench_mr["aggregation"]["mean_sec"],
        "unit": "sec",
        "speedup_ratio": bench_mr["aggregation_speedup_vs_mapreduce"],
        "extra_note": f"{bench_mr['customers_evaluated']:,} customers; avg of {bench_mr['iterations']} runs",
    })
    pd.DataFrame(bench_rows).to_csv(BI_EXPORTS_DIR / "bi_benchmark_summary.csv", index=False, encoding="utf-8-sig")
    print(f"Đã xuất 4 tệp CSV BI (bảng Looker master: {len(df_looker):,} dòng) vào {BI_EXPORTS_DIR}")

    return {
        "df_idx": df_idx,
        "bench_mr": bench_mr,
        "df_monthly": df_monthly,
        "df_state": df_state_bi,
        "df_cat": df_cat,
        "df_rfm_seg": df_rfm_seg,
    }


def _plot_figures(data: dict) -> None:
    df_idx = data["df_idx"]
    bench_mr = data["bench_mr"]
    df_monthly = data["df_monthly"]
    df_state = data["df_state"]
    df_cat = data["df_cat"]
    df_rfm_seg = data["df_rfm_seg"]

    comma_fmt = FuncFormatter(lambda v, _: f"{int(v):,}")

    # 1. COLLSCAN vs IXSCAN
    short_labels = ["Q1\nStatus + Date", "Q2\nLate 2018", "Q3\nItem Product", "Q4\nState + City"]
    x = list(range(len(short_labels)))
    w = 0.36
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.6))

    ax1.bar([i - w / 2 for i in x], df_idx["before_exec_ms_avg"], width=w, label="COLLSCAN (Before)", color=COLORS["red"])
    ax1.bar([i + w / 2 for i in x], df_idx["after_exec_ms_avg"], width=w, label="IXSCAN (After Index)", color=COLORS["teal"])
    ax1.set_xticks(x)
    ax1.set_xticklabels(short_labels, fontsize=9.5)
    ax1.set_ylabel("Avg Execution Time (ms)")
    ax1.set_ylim(0, df_idx["before_exec_ms_avg"].max() * 1.24)
    ax1.set_title("Query Latency: COLLSCAN vs. IXSCAN", fontweight="bold")
    ax1.legend(loc="upper right")
    for i, r in enumerate(df_idx.itertuples(index=False)):
        ax1.text(i + w / 2, r.after_exec_ms_avg + 4, f"x{r.speedup_ratio}", ha="center", fontsize=9, fontweight="bold", color=COLORS["navy"])

    ax2.bar([i - w / 2 for i in x], df_idx["before_docs_examined"], width=w, label="COLLSCAN Docs", color=COLORS["orange"])
    ax2.bar([i + w / 2 for i in x], df_idx["after_docs_examined"], width=w, label="IXSCAN Docs", color=COLORS["blue"])
    ax2.set_xticks(x)
    ax2.set_xticklabels(short_labels, fontsize=9.5)
    ax2.yaxis.set_major_formatter(comma_fmt)
    ax2.set_ylabel("Total Documents Examined")
    ax2.set_ylim(0, df_idx["before_docs_examined"].max() * 1.24)
    ax2.set_title("Documents Scanned Reduction (-59.5% to -99.6%)", fontweight="bold")
    ax2.legend(loc="upper right")

    fig.suptitle("MongoDB Compound Index Optimization (explain executionStats)", fontsize=13, fontweight="bold")
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "fig01_collscan_vs_ixscan.png", dpi=300)
    plt.close(fig)

    # 2. MapReduce vs Aggregation RFM
    df_runs = pd.read_csv(RESULTS_DIR / "rfm_benchmark_runs.csv")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.8, 5.2))
    for method, color in [("MapReduce", COLORS["red"]), ("Aggregation Pipeline", COLORS["blue"])]:
        sub = df_runs[df_runs["method"] == method]
        ax1.plot(sub["run"], sub["elapsed_sec"], marker="o", linewidth=2.2, label=method, color=color)
    ax1.set_xticks(sorted(df_runs["run"].unique()))
    ax1.set_xlabel("Iteration")
    ax1.set_ylabel("Elapsed Time (seconds)")
    ax1.set_ylim(0, df_runs["elapsed_sec"].max() * 1.18)
    ax1.set_title("5-Run Execution Latency (RFM on 93K+ Customers)", fontweight="bold")
    ax1.legend(loc="upper left")

    means = [bench_mr["mapreduce"]["mean_sec"], bench_mr["aggregation"]["mean_sec"]]
    bars = ax2.bar(["MapReduce\n(JavaScript)", "Aggregation Pipeline\n(Native C++)"], means, color=[COLORS["red"], COLORS["teal"]], width=0.48)
    ax2.set_ylabel("Mean Runtime (seconds)")
    ax2.set_ylim(0, max(means) * 1.22)
    ax2.set_title(f"Mean Speedup: Aggregation is x{bench_mr['aggregation_speedup_vs_mapreduce']} Faster", fontweight="bold")
    for bar, val in zip(bars, means):
        ax2.text(bar.get_x() + bar.get_width() / 2, val + max(means) * 0.03, f"{val:.3f}s", ha="center", fontweight="bold")

    fig.suptitle("Olist RFM Calculation: MongoDB MapReduce vs. Aggregation Pipeline", fontsize=13, fontweight="bold")
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "fig02_mapreduce_vs_aggregation.png", dpi=300)
    plt.close(fig)

    # 3. Monthly Revenue & Late Delivery Rate (continuous active months 2017-01..2018-08)
    df_m_active = df_monthly[
        (df_monthly["orders_count"] >= 100) & (df_monthly["year_month"] >= "2017-01")
    ].copy()
    fig, ax1 = plt.subplots(figsize=(13.5, 5.5))
    ax1.bar(df_m_active["year_month"], df_m_active["total_revenue"] / 1000.0, color=COLORS["blue"], alpha=0.82, label="Total Revenue (k BRL)")
    ax1.set_ylabel("Total Revenue (Thousand BRL)", color=COLORS["blue"], fontweight="bold")
    ax1.set_ylim(0, (df_m_active["total_revenue"].max() / 1000.0) * 1.22)
    ax1.tick_params(axis="x", rotation=45)

    ax2 = ax1.twinx()
    ax2.plot(df_m_active["year_month"], df_m_active["late_rate_pct"], color=COLORS["red"], marker="o", linewidth=2.2, label="Late Delivery Rate (%)")
    ax2.set_ylabel("Late Delivery Rate (%)", color=COLORS["red"], fontweight="bold")
    ax2.set_ylim(0, df_m_active["late_rate_pct"].max() * 1.32)
    ax2.grid(False)

    ax1.set_title("Olist Monthly Revenue & Late Delivery Rate (2017-01 to 2018-08, >= 100 orders/month)", fontsize=12.5, fontweight="bold")
    l1, lb1 = ax1.get_legend_handles_labels()
    l2, lb2 = ax2.get_legend_handles_labels()
    ax1.legend(l1 + l2, lb1 + lb2, loc="upper left", ncol=2, frameon=True)
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "fig03_monthly_revenue_late_rate.png", dpi=300)
    plt.close(fig)

    # 4. Top 12 States Revenue & Late Rate
    top12_state = df_state.head(12).copy()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.5))
    s_rev = top12_state.sort_values("total_revenue", ascending=True)
    ax1.barh(s_rev["customer_state"], s_rev["total_revenue"] / 1e6, color=COLORS["navy"])
    ax1.set_xlabel("Total Revenue (Million BRL)")
    ax1.set_xlim(0, (s_rev["total_revenue"].max() / 1e6) * 1.20)
    ax1.set_title("Top 12 States by Revenue", fontweight="bold")
    for idx, val in enumerate(s_rev["total_revenue"] / 1e6):
        ax1.text(val + 0.1, idx, f"{val:.2f}M", va="center", fontsize=8.5)

    s_late = top12_state.sort_values("late_delivery_rate_pct", ascending=True)
    late_colors = [COLORS["red"] if v >= 12.0 else COLORS["amber"] if v >= 8.0 else COLORS["teal"] for v in s_late["late_delivery_rate_pct"]]
    ax2.barh(s_late["customer_state"], s_late["late_delivery_rate_pct"], color=late_colors)
    ax2.set_xlabel("Late Delivery Rate (%)")
    ax2.set_xlim(0, s_late["late_delivery_rate_pct"].max() * 1.18)
    ax2.set_title("Late Delivery Rate Across Top 12 States", fontweight="bold")
    for idx, val in enumerate(s_late["late_delivery_rate_pct"]):
        ax2.text(val + 0.25, idx, f"{val:.1f}%", va="center", fontsize=8.5)

    fig.suptitle("Regional Revenue Concentration & Delivery SLA Performance (Brazil)", fontsize=13, fontweight="bold")
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "fig04_state_revenue_late_rate.png", dpi=300)
    plt.close(fig)

    # 5. Top 15 Categories
    top15 = df_cat.head(15).sort_values("total_revenue", ascending=True)
    fig, ax = plt.subplots(figsize=(12.8, 6.2))
    bars = ax.barh(top15["category_en"], top15["total_revenue"] / 1000.0, color=COLORS["teal"])
    ax.set_xlabel("Total Revenue including Freight (Thousand BRL)")
    ax.set_xlim(0, (top15["total_revenue"].max() / 1000.0) * 1.26)
    ax.set_title("Top 15 Product Categories by Total Revenue (Delivered Orders)", fontsize=13, fontweight="bold")
    for bar, row in zip(bars, top15.itertuples(index=False)):
        ax.text(
            bar.get_width() + 18,
            bar.get_y() + bar.get_height() / 2,
            f"{row.total_revenue / 1000.0:,.0f}k ({row.items_sold:,} items)",
            va="center",
            fontsize=8.5,
        )
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "fig05_top15_categories.png", dpi=300)
    plt.close(fig)

    # 6. RFM Segments
    seg_sorted = df_rfm_seg.sort_values("revenue_pct", ascending=True)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.5))
    y = list(range(len(seg_sorted)))
    h = 0.36
    ax1.barh([i - h / 2 for i in y], seg_sorted["customers_pct"], height=h, label="% Customers", color=COLORS["blue"])
    ax1.barh([i + h / 2 for i in y], seg_sorted["revenue_pct"], height=h, label="% Revenue", color=COLORS["amber"])
    ax1.set_yticks(y)
    ax1.set_yticklabels(seg_sorted["segment"], fontsize=9)
    ax1.set_xlabel("Share (%)")
    ax1.set_title("Customer Share vs. Revenue Share by Segment", fontweight="bold")
    ax1.legend(loc="lower right")

    ax2.barh(seg_sorted["segment"], seg_sorted["avg_monetary"], color=COLORS["purple"])
    ax2.set_xlabel("Average Monetary Value (BRL)")
    ax2.set_xlim(0, seg_sorted["avg_monetary"].max() * 1.24)
    ax2.set_title("Average Spend per Customer by Segment", fontweight="bold")
    for idx, val in enumerate(seg_sorted["avg_monetary"]):
        ax2.text(val + 8, idx, f"{val:,.1f} BRL", va="center", fontsize=8.5)

    fig.suptitle("Olist Customer Segmentation (RFM Model on 93,358 Delivered Customers)", fontsize=13, fontweight="bold")
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "fig06_rfm_segments.png", dpi=300)
    plt.close(fig)
    print(f"Đã tạo 6 biểu đồ 300 DPI vào {FIGURES_DIR}")


def main() -> None:
    t0 = time.perf_counter()
    client, db = connect_db()
    data = _export_bi_csvs(db)
    _plot_figures(data)
    client.close()
    print(f"Xong xuất BI & biểu đồ ({time.perf_counter() - t0:.2f}s).")


if __name__ == "__main__":
    main()
