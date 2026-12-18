"""Làm sạch 9 bảng CSV của Kaggle Olist, chuẩn hóa ngày giao-nhận và xuất ra NDJSON."""

import json
import time
from collections import defaultdict
from pathlib import Path
import pandas as pd

from db_config import BRAZIL_REGIONS, DATA_JSON_DIR, RAW_DATA_DIR, RESULTS_DIR

EXTRA_TRANSLATIONS = {
    "pc_gamer": "pc_gamer",
    "portateis_cozinha_e_preparadores_de_alimentos": "portable_kitchen_food_preparers",
}


def _clean_str(val, default=None, upper=False, lower=False):
    if pd.isna(val):
        return default
    text = str(val).strip()
    if not text or text.lower() == "nan":
        return default
    if upper:
        return text.upper()
    if lower:
        return text.lower()
    return text


def _clean_int(val):
    return None if pd.isna(val) else int(val)


def _clean_float(val, ndigits=None):
    if pd.isna(val):
        return None
    f = float(val)
    return round(f, ndigits) if ndigits is not None else f


def _to_iso_utc(ts) -> str | None:
    return None if pd.isna(ts) else ts.strftime("%Y-%m-%dT%H:%M:%SZ")


def _save_ndjson(path: Path, docs: list[dict]) -> None:
    with path.open("w", encoding="utf-8") as f:
        for doc in docs:
            f.write(json.dumps(doc, ensure_ascii=False) + "\n")


def main() -> None:
    t0 = time.perf_counter()
    print(f"Đang đọc dữ liệu Olist từ: {RAW_DATA_DIR}")
    table_stats = []

    # 1. Bảng dịch tên ngành hàng & sản phẩm
    df_trans = pd.read_csv(RAW_DATA_DIR / "product_category_name_translation.csv")
    trans_raw = len(df_trans)
    df_trans = df_trans.drop_duplicates(subset=["product_category_name"]).copy()
    trans_map = {
        str(r["product_category_name"]).strip(): str(r["product_category_name_english"]).strip()
        for _, r in df_trans.iterrows()
    }
    trans_map.update(EXTRA_TRANSLATIONS)
    table_stats.append({
        "table": "product_category_name_translation",
        "raw_rows": int(trans_raw),
        "clean_rows": int(len(df_trans)),
        "duplicates_removed": int(trans_raw - len(df_trans)),
        "nulls_handled": 0,
        "notes": "Bổ sung 2 danh mục thiếu bản dịch: pc_gamer, portateis_cozinha_e_preparadores_de_alimentos",
    })

    df_prod = pd.read_csv(RAW_DATA_DIR / "olist_products_dataset.csv")
    prod_raw = len(df_prod)
    prod_null_cat = int(df_prod["product_category_name"].isna().sum())
    df_prod = df_prod.drop_duplicates(subset=["product_id"]).copy()
    df_prod = df_prod.rename(columns={
        "product_name_lenght": "product_name_length",
        "product_description_lenght": "product_description_length",
    })
    df_prod["product_category_name"] = (
        df_prod["product_category_name"].fillna("unknown").astype(str).str.strip()
    )
    df_prod["product_category_name_english"] = (
        df_prod["product_category_name"].map(trans_map).fillna("unknown")
    )

    product_docs = [
        {
            "_id": str(r.product_id).strip(),
            "product_category_name": r.product_category_name,
            "product_category_name_english": r.product_category_name_english,
            "product_name_length": _clean_int(r.product_name_length),
            "product_description_length": _clean_int(r.product_description_length),
            "product_photos_qty": _clean_int(r.product_photos_qty),
            "product_weight_g": _clean_float(r.product_weight_g, ndigits=2),
            "product_length_cm": _clean_float(r.product_length_cm, ndigits=2),
            "product_height_cm": _clean_float(r.product_height_cm, ndigits=2),
            "product_width_cm": _clean_float(r.product_width_cm, ndigits=2),
        }
        for r in df_prod.itertuples(index=False)
    ]
    table_stats.append({
        "table": "olist_products_dataset",
        "raw_rows": int(prod_raw),
        "clean_rows": int(len(product_docs)),
        "duplicates_removed": int(prod_raw - len(df_prod)),
        "nulls_handled": prod_null_cat,
        "notes": "Sửa tên cột lenght->length; gán 'unknown' cho 610 sản phẩm thiếu danh mục",
    })

    # 2. Bảng tọa độ geolocation (khử trùng lặp & ngoại lai ngoài Brazil)
    df_geo = pd.read_csv(RAW_DATA_DIR / "olist_geolocation_dataset.csv")
    geo_raw = len(df_geo)
    df_geo = df_geo.drop_duplicates().copy()
    geo_dups = geo_raw - len(df_geo)
    valid_geo = (
        df_geo["geolocation_lat"].between(-35.0, 6.0)
        & df_geo["geolocation_lng"].between(-75.0, -30.0)
    )
    geo_outliers = int((~valid_geo).sum())
    df_geo = df_geo[valid_geo].copy()
    df_geo["zip_prefix"] = df_geo["geolocation_zip_code_prefix"].astype(int).astype(str).str.zfill(5)
    df_geo["city_clean"] = df_geo["geolocation_city"].astype(str).str.strip().str.lower()
    df_geo["state_clean"] = df_geo["geolocation_state"].astype(str).str.strip().str.upper()

    geo_agg = (
        df_geo.groupby("zip_prefix", as_index=False)
        .agg(
            avg_lat=("geolocation_lat", "mean"),
            avg_lng=("geolocation_lng", "mean"),
            city=("city_clean", "first"),
            state=("state_clean", "first"),
            point_count=("geolocation_lat", "size"),
        )
    )
    geo_docs = [
        {
            "_id": r.zip_prefix,
            "zip_code_prefix": r.zip_prefix,
            "avg_lat": round(float(r.avg_lat), 6),
            "avg_lng": round(float(r.avg_lng), 6),
            "city": r.city,
            "state": r.state,
            "region": BRAZIL_REGIONS.get(r.state, "Other"),
            "point_count": int(r.point_count),
        }
        for r in geo_agg.itertuples(index=False)
    ]
    table_stats.append({
        "table": "olist_geolocation_dataset",
        "raw_rows": int(geo_raw),
        "clean_rows": int(len(geo_docs)),
        "duplicates_removed": int(geo_dups),
        "nulls_handled": geo_outliers,
        "notes": f"Loại {geo_dups:,} dòng trùng và {geo_outliers} tọa độ ngoại lai; gom theo {len(geo_docs):,} zip_prefix",
    })

    # 3. Bảng customers & sellers
    df_cust = pd.read_csv(RAW_DATA_DIR / "olist_customers_dataset.csv")
    cust_raw = len(df_cust)
    df_cust = df_cust.drop_duplicates(subset=["customer_id"]).copy()
    df_cust["zip_prefix"] = df_cust["customer_zip_code_prefix"].astype(int).astype(str).str.zfill(5)
    df_cust["city_clean"] = df_cust["customer_city"].astype(str).str.strip().str.lower()
    df_cust["state_clean"] = df_cust["customer_state"].astype(str).str.strip().str.upper()

    cust_unique_map = {}
    customer_docs = []
    for r in df_cust.itertuples(index=False):
        cid = str(r.customer_id).strip()
        cuid = str(r.customer_unique_id).strip()
        cust_unique_map[cid] = cuid
        customer_docs.append({
            "_id": cid,
            "customer_unique_id": cuid,
            "customer_zip_code_prefix": r.zip_prefix,
            "customer_city": r.city_clean,
            "customer_state": r.state_clean,
            "region": BRAZIL_REGIONS.get(r.state_clean, "Other"),
        })
    table_stats.append({
        "table": "olist_customers_dataset",
        "raw_rows": int(cust_raw),
        "clean_rows": int(len(customer_docs)),
        "duplicates_removed": int(cust_raw - len(customer_docs)),
        "nulls_handled": 0,
        "notes": f"Chuẩn hóa city/state/zip; {df_cust['customer_unique_id'].nunique():,} customer_unique_id",
    })

    df_sell = pd.read_csv(RAW_DATA_DIR / "olist_sellers_dataset.csv")
    sell_raw = len(df_sell)
    df_sell = df_sell.drop_duplicates(subset=["seller_id"]).copy()
    df_sell["zip_prefix"] = df_sell["seller_zip_code_prefix"].astype(int).astype(str).str.zfill(5)
    df_sell["city_clean"] = df_sell["seller_city"].astype(str).str.strip().str.lower()
    df_sell["state_clean"] = df_sell["seller_state"].astype(str).str.strip().str.upper()
    seller_docs = [
        {
            "_id": str(r.seller_id).strip(),
            "seller_zip_code_prefix": r.zip_prefix,
            "seller_city": r.city_clean,
            "seller_state": r.state_clean,
            "region": BRAZIL_REGIONS.get(r.state_clean, "Other"),
        }
        for r in df_sell.itertuples(index=False)
    ]
    table_stats.append({
        "table": "olist_sellers_dataset",
        "raw_rows": int(sell_raw),
        "clean_rows": int(len(seller_docs)),
        "duplicates_removed": int(sell_raw - len(seller_docs)),
        "nulls_handled": 0,
        "notes": "Chuẩn hóa seller_city, seller_state, seller_zip_code_prefix",
    })

    # 4. Các bảng nhúng vào orders: order_items, order_payments, order_reviews
    df_items = pd.read_csv(RAW_DATA_DIR / "olist_order_items_dataset.csv")
    items_raw = len(df_items)
    df_items = df_items.drop_duplicates(subset=["order_id", "order_item_id"]).copy()
    df_items["shipping_limit_dt"] = pd.to_datetime(df_items["shipping_limit_date"], errors="coerce", utc=True)
    items_by_order = defaultdict(list)
    for r in df_items.itertuples(index=False):
        price = round(float(r.price), 2)
        freight = round(float(r.freight_value), 2)
        items_by_order[str(r.order_id).strip()].append({
            "order_item_id": int(r.order_item_id),
            "product_id": str(r.product_id).strip(),
            "seller_id": str(r.seller_id).strip(),
            "shipping_limit_date": _to_iso_utc(r.shipping_limit_dt),
            "price": price,
            "freight_value": freight,
            "item_total": round(price + freight, 2),
        })
    table_stats.append({
        "table": "olist_order_items_dataset",
        "raw_rows": int(items_raw),
        "clean_rows": int(len(df_items)),
        "duplicates_removed": int(items_raw - len(df_items)),
        "nulls_handled": 0,
        "notes": "Nhúng thành mảng order_items trong orders; chuẩn hóa shipping_limit_date",
    })

    df_pay = pd.read_csv(RAW_DATA_DIR / "olist_order_payments_dataset.csv")
    pay_raw = len(df_pay)
    df_pay = df_pay.drop_duplicates(subset=["order_id", "payment_sequential"]).copy()
    payments_by_order = defaultdict(list)
    for r in df_pay.itertuples(index=False):
        payments_by_order[str(r.order_id).strip()].append({
            "payment_sequential": int(r.payment_sequential),
            "payment_type": _clean_str(r.payment_type, default="unknown", lower=True),
            "payment_installments": int(r.payment_installments),
            "payment_value": round(float(r.payment_value), 2),
        })
    table_stats.append({
        "table": "olist_order_payments_dataset",
        "raw_rows": int(pay_raw),
        "clean_rows": int(len(df_pay)),
        "duplicates_removed": int(pay_raw - len(df_pay)),
        "nulls_handled": 0,
        "notes": "Nhúng thành mảng order_payments trong orders",
    })

    df_rev = pd.read_csv(RAW_DATA_DIR / "olist_order_reviews_dataset.csv")
    rev_raw = len(df_rev)
    rev_nulls = int(df_rev["review_comment_title"].isna().sum() + df_rev["review_comment_message"].isna().sum())
    df_rev = df_rev.drop_duplicates(subset=["order_id", "review_id"]).copy()
    df_rev["review_creation_dt"] = pd.to_datetime(df_rev["review_creation_date"], errors="coerce", utc=True)
    df_rev["review_answer_dt"] = pd.to_datetime(df_rev["review_answer_timestamp"], errors="coerce", utc=True)
    reviews_by_order = defaultdict(list)
    for r in df_rev.itertuples(index=False):
        reviews_by_order[str(r.order_id).strip()].append({
            "review_id": str(r.review_id).strip(),
            "review_score": int(r.review_score),
            "review_comment_title": _clean_str(r.review_comment_title, default=""),
            "review_comment_message": _clean_str(r.review_comment_message, default=""),
            "review_creation_date": _to_iso_utc(r.review_creation_dt),
            "review_answer_timestamp": _to_iso_utc(r.review_answer_dt),
        })
    table_stats.append({
        "table": "olist_order_reviews_dataset",
        "raw_rows": int(rev_raw),
        "clean_rows": int(len(df_rev)),
        "duplicates_removed": int(rev_raw - len(df_rev)),
        "nulls_handled": rev_nulls,
        "notes": "Chuẩn hóa ngày đánh giá; thay comment rỗng bằng ''; nhúng vào orders",
    })

    # 5. Bảng orders (trung tâm mô hình Hybrid)
    df_ord = pd.read_csv(RAW_DATA_DIR / "olist_orders_dataset.csv")
    ord_raw = len(df_ord)
    df_ord = df_ord.drop_duplicates(subset=["order_id"]).copy()

    date_cols = [
        "order_purchase_timestamp",
        "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ]
    null_dates = {c: int(df_ord[c].isna().sum()) for c in date_cols}
    for c in date_cols:
        df_ord[c] = pd.to_datetime(df_ord[c], errors="coerce", utc=True)

    delivered_missing_date = 0
    anomalous_dates = 0
    late_orders = 0
    late_orders_timestamp = 0
    valid_delivered = 0

    order_docs = []
    for r in df_ord.itertuples(index=False):
        oid = str(r.order_id).strip()
        cid = str(r.customer_id).strip()
        status = _clean_str(r.order_status, default="unknown", lower=True)

        purchase_dt = r.order_purchase_timestamp
        delivered_dt = r.order_delivered_customer_date
        estimated_dt = r.order_estimated_delivery_date

        delivery_days = None
        delay_days = None
        is_late = None
        is_late_ts = None

        if status == "delivered":
            if pd.isna(delivered_dt) or pd.isna(estimated_dt):
                delivered_missing_date += 1
            elif pd.notna(purchase_dt) and delivered_dt < purchase_dt:
                anomalous_dates += 1
            else:
                valid_delivered += 1
                delivery_days = round((delivered_dt - purchase_dt).total_seconds() / 86400.0, 2)
                # Quy ước chính: so sánh theo ngày dương lịch vì order_estimated_delivery_date luôn có giờ 00:00:00
                delay_days = int((delivered_dt.date() - estimated_dt.date()).days)
                is_late = bool(delivered_dt.date() > estimated_dt.date())
                is_late_ts = bool(delivered_dt > estimated_dt)
                if is_late:
                    late_orders += 1
                if is_late_ts:
                    late_orders_timestamp += 1

        emb_items = items_by_order.get(oid, [])
        emb_payments = payments_by_order.get(oid, [])
        emb_reviews = reviews_by_order.get(oid, [])

        items_rev = round(sum(x["price"] for x in emb_items), 2)
        freight_tot = round(sum(x["freight_value"] for x in emb_items), 2)
        order_tot = round(items_rev + freight_tot, 2)
        pay_tot = round(sum(x["payment_value"] for x in emb_payments), 2)
        avg_rev = (
            round(sum(x["review_score"] for x in emb_reviews) / len(emb_reviews), 2)
            if emb_reviews
            else None
        )

        order_docs.append({
            "_id": oid,
            "customer_id": cid,
            "customer_unique_id": cust_unique_map.get(cid),
            "order_status": status,
            "order_purchase_timestamp": _to_iso_utc(purchase_dt),
            "order_approved_at": _to_iso_utc(r.order_approved_at),
            "order_delivered_carrier_date": _to_iso_utc(r.order_delivered_carrier_date),
            "order_delivered_customer_date": _to_iso_utc(delivered_dt),
            "order_estimated_delivery_date": _to_iso_utc(estimated_dt),
            "delivery_days": delivery_days,
            "delay_days": delay_days,
            "is_late_delivery": is_late,
            "is_late_timestamp": is_late_ts,
            "items_count": len(emb_items),
            "items_revenue": items_rev,
            "freight_total": freight_tot,
            "order_total_value": order_tot,
            "payment_total": pay_tot,
            "avg_review_score": avg_rev,
            "order_items": emb_items,
            "order_payments": emb_payments,
            "order_reviews": emb_reviews,
        })

    table_stats.append({
        "table": "olist_orders_dataset",
        "raw_rows": int(ord_raw),
        "clean_rows": int(len(order_docs)),
        "duplicates_removed": int(ord_raw - len(order_docs)),
        "nulls_handled": int(sum(null_dates.values())),
        "notes": (
            f"Chuẩn hóa 5 mốc ngày ISO-8601 UTC; {delivered_missing_date} đơn delivered thiếu ngày giao; "
            f"tính is_late_delivery theo ngày dương lịch ({late_orders:,}/{valid_delivered:,} đơn trễ; "
            f"{late_orders_timestamp - late_orders:,} đơn giao đúng ngày hẹn sau 00:00)"
        ),
    })

    # 6. Ghi ra NDJSON + mẫu document + báo cáo ETL
    _save_ndjson(DATA_JSON_DIR / "orders.ndjson", order_docs)
    _save_ndjson(DATA_JSON_DIR / "customers.ndjson", customer_docs)
    _save_ndjson(DATA_JSON_DIR / "products.ndjson", product_docs)
    _save_ndjson(DATA_JSON_DIR / "sellers.ndjson", seller_docs)
    _save_ndjson(DATA_JSON_DIR / "geolocation.ndjson", geo_docs)

    sample_order = next((o for o in order_docs if o["items_count"] >= 2 and o["order_reviews"]), order_docs[0])
    sample_docs = {
        "orders_sample": sample_order,
        "customers_sample": customer_docs[0],
        "products_sample": product_docs[0],
        "sellers_sample": seller_docs[0],
        "geolocation_sample": geo_docs[0],
    }
    (DATA_JSON_DIR / "sample_documents.json").write_text(
        json.dumps(sample_docs, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    df_summary = pd.DataFrame(table_stats)
    df_summary.to_csv(RESULTS_DIR / "etl_table_summary.csv", index=False, encoding="utf-8-sig")

    elapsed = round(time.perf_counter() - t0, 2)
    report = {
        "elapsed_seconds": elapsed,
        "raw_tables_processed": 9,
        "total_raw_records_all_tables": int(df_summary["raw_rows"].sum()),
        "total_duplicates_removed": int(df_summary["duplicates_removed"].sum()),
        "collections_generated": {
            "orders": len(order_docs),
            "customers": len(customer_docs),
            "products": len(product_docs),
            "sellers": len(seller_docs),
            "geolocation": len(geo_docs),
        },
        "orders_delivery_audit": {
            "late_delivery_convention": "So sánh theo ngày dương lịch (delivered_date > estimated_date) vì order_estimated_delivery_date trong Olist luôn có mốc giờ 00:00:00",
            "null_date_columns_raw": null_dates,
            "delivered_missing_customer_date": delivered_missing_date,
            "anomalous_delivery_before_purchase": anomalous_dates,
            "valid_delivered_orders_with_dates": valid_delivered,
            "late_delivered_orders": late_orders,
            "overall_late_rate_pct": round(late_orders * 100.0 / valid_delivered, 2),
            "late_by_timestamp_orders": late_orders_timestamp,
            "late_by_timestamp_rate_pct": round(late_orders_timestamp * 100.0 / valid_delivered, 2),
            "same_day_after_midnight_orders": late_orders_timestamp - late_orders,
        },
        "table_summary": table_stats,
    }
    (RESULTS_DIR / "etl_quality_report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"Xong ETL ({elapsed}s): {len(order_docs):,} orders, {len(customer_docs):,} customers, {len(product_docs):,} products, {len(seller_docs):,} sellers, {len(geo_docs):,} geolocation.")


if __name__ == "__main__":
    main()
