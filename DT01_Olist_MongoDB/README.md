# Đề tài DT01 — Phân tích Hành vi Mua sắm và Phân khúc Khách hàng Olist E-Commerce

- **Học phần:** Công nghệ phân tích dữ liệu lớn — **Giảng viên hướng dẫn:** Phạm Mạnh Trung Nguyên
- **Nhóm thực hiện:** **Yandex**
- **Thành viên:** Nguyễn Minh Chí (`2400001670`) — Võ Trọng Phúc (`2400005755`)
- **Dashboard Looker Studio:** https://datastudio.google.com/reporting/0f5f7f81-8546-4c67-82bf-870c1e86681f/page/QZlFG
- **Slide thuyết trình:** [`../Slide_DT01_Olist_MongoDB_Nhom_Yandex.pptx`](../Slide_DT01_Olist_MongoDB_Nhom_Yandex.pptx)
- **Công nghệ sử dụng:** JSON (NDJSON), MongoDB 8.0.23, Compound Indexing (`explain()`), Aggregation Pipeline (`$match`, `$lookup`, `$unwind`, `$group`), MapReduce (`map`/`reduce`/`finalize`), PyMongo, Pandas, Matplotlib/Seaborn, Tableau Public / Looker Studio
- **Dữ liệu nguồn:** Kaggle Brazilian E-Commerce Public Dataset by Olist (9 bảng CSV, `1.550.922` dòng thô)

---

## 1. Cấu trúc thư mục

```text
DT01_Olist_MongoDB/
├── .gitignore
├── README.md
├── requirements.txt
├── queries/                                # Truy vấn chạy trực tiếp trong mongosh
│   ├── 01_indexes_and_explain.js
│   ├── 02_aggregation_pipelines.js
│   └── 03_mapreduce_rfm.js
├── scripts/                                # Các script Python tách riêng theo từng bước
│   ├── db_config.py
│   ├── etl_prepare_json.py
│   ├── import_and_index.py
│   ├── run_analytics_rfm.py
│   └── export_bi_and_charts.py
├── notebooks/
│   └── olist_mongodb_analysis.ipynb        # Notebook tổng hợp (đã chạy đầy đủ output)
├── data_json/                              # Dữ liệu JSON chuẩn (NDJSON) & bản mẫu
└── outputs/
    ├── results/                            # Bảng thống kê & file benchmark JSON/CSV
    ├── bi_exports/                         # 4 file CSV sạch (không trùng lặp) cho Looker Studio / Tableau Public
    └── figures/                            # 6 biểu đồ 300 DPI
```

---

## 2. Thiết kế lược đồ NoSQL (Hybrid Model)

Database `olist_bigdata_dt01` kết hợp **nhúng (Embedding)** và **tham chiếu (Referencing)**:

- **`orders` (`99.441` documents, `114,79 MB`):**
  - Nhúng trực tiếp `order_items`, `order_payments`, `order_reviews` thuộc đơn hàng.
  - Chuẩn hóa 5 mốc ngày giao–nhận sang BSON `ISODate` (`UTC`), bổ sung `delivery_days`, `delay_days`, `is_late_delivery` (so sánh theo ngày dương lịch) và `is_late_timestamp` (so sánh cả giờ phút giây).
  - Lưu khóa tham chiếu `customer_id` và `customer_unique_id` để phục vụ `$lookup` và tính RFM trên một collection.
- **Các collection tham chiếu:**
  - `customers` (`99.441` docs, `20,37 MB` — `96.096` `customer_unique_id` duy nhất)
  - `products` (`32.951` docs, `10,23 MB` — đã ghép tên ngành hàng tiếng Anh và bổ sung `pc_gamer`, `portable_kitchen_food_preparers`, `unknown`)
  - `sellers` (`3.095` docs, `0,45 MB`)
  - `geolocation` (`19.011` docs, `2,81 MB` — gom từ `1.000.163` dòng thô theo `zip_code_prefix` sau khi khử `261.831` dòng trùng lặp và `25` tọa độ ngoài lãnh thổ Brazil)

---

## 3. Cách chạy lại từng bước

Đảm bảo dịch vụ MongoDB Server đang chạy trên `localhost:27017`, sau đó chạy lần lượt từ thư mục `DT01_Olist_MongoDB`:

```powershell
# 1. Làm sạch 9 bảng CSV Olist và xuất ra NDJSON chuẩn
python scripts/etl_prepare_json.py

# 2. Nạp dữ liệu vào MongoDB, tạo Compound Index và chạy explain() so sánh COLLSCAN vs IXSCAN
python scripts/import_and_index.py

# 3. Chạy các Aggregation Pipeline, MapReduce RFM và đối chiếu tốc độ + phân khúc khách hàng
python scripts/run_analytics_rfm.py

# 4. Xuất 4 bảng CSV sạch cho Looker Studio / Tableau Public và vẽ 6 biểu đồ 300 DPI
python scripts/export_bi_and_charts.py
```

Có thể kiểm tra trực tiếp bằng MongoDB Shell (`mongosh`):

```powershell
mongosh --quiet queries/01_indexes_and_explain.js
mongosh --quiet queries/02_aggregation_pipelines.js
mongosh --quiet queries/03_mapreduce_rfm.js
```

---

## 4. Tóm tắt kết quả thực nghiệm

### 4.1. So sánh hiệu năng `COLLSCAN` vs. `IXSCAN` (`explain("executionStats")`, TB 5 lần chạy)
| Truy vấn | `COLLSCAN` (Trước Index) | `IXSCAN` (Sau Compound Index) | Giảm docs quét | Nhanh hơn |
| :--- | :--- | :--- | :---: | :---: |
| `Q1_Status_DateSort` | `99.441` docs / `210,00 ms` (có in-memory `SORT`) | `40.273` docs / `131,60 ms` (không `SORT`) | `-59,50%` | **1,60×** |
| `Q2_Late_Delivery_2018` | `99.441` docs / `128,20 ms` | `4.078` docs / `14,00 ms` | `-95,90%` | **9,16×** |
| `Q3_Item_Product_Multikey` | `99.441` docs / `165,40 ms` | `425` docs / `4,40 ms` | `-99,57%` | **37,59×** |
| `Q4_Customer_State_City` | `99.441` docs / `86,00 ms` | `15.540` docs / `32,80 ms` | `-84,37%` | **2,62×** |

### 4.2. Aggregation Pipeline & Đối chiếu MapReduce RFM
- **Đơn `delivered` phân tích:** `96.478` đơn | **Tổng doanh thu (gồm ship):** `15.419.773,75 BRL` (riêng giai đoạn `2017–2018` đạt `15.373.120,01 BRL`, giữ đủ cả 8 đơn giao thành công thiếu ngày giao trị giá `1.378,92 BRL`).
- **Quy ước tỷ lệ giao trễ:** So sánh theo **ngày dương lịch** (`delivered_date > estimated_date`, do `order_estimated_delivery_date` của Olist luôn mặc định `00:00:00`) cho kết quả **`6,77%`** (`6.534 / 96.470` đơn có đủ ngày giao). Nếu so sánh cả giờ giao hàng thì `1.292` đơn giao đúng ngày hẹn sau `00:00` bị tính là trễ, nâng tỷ lệ lên `8,11%` (`7.826 / 96.470`).
- **Bang dẫn đầu:** `SP` (`5.769.703,15 BRL`, trễ `4,49%`) | **Ngành hàng dẫn đầu:** `health_beauty` (`1.412.089,53 BRL`).
- **Benchmark RFM trên `93.358` khách hàng (TB 5 lần chạy):**
  - **MapReduce (JS):** `6,6098s`
  - **Aggregation Pipeline:** `2,0230s` (**Aggregation nhanh hơn `3,27×`**, kết quả khớp với sai lệch tối đa `dF = 0`, `dM = 0,0`, `dR ≤ 0,01`).
- **Phân khúc khách hàng RFM** *(sắp xếp cố định theo `customer_unique_id` trước khi xếp hạng)*: `3,00%` khách hàng mua lại từ 2 lần trở lên (`2.801 / 93.358`). Nhóm `High-Value New` chiếm `15,44%` khách hàng (`14.413`) nhưng đóng góp `28,24%` doanh thu; nhóm `Champions` có chi tiêu trung bình cao nhất (`372,46 BRL`); `Potential / Promising`: `11.159` KH, `Big Spenders (One-time)`: `6.911` KH, `Hibernating / Lost`: `36.347` KH (`5.881.480,97 BRL`).

---

## 5. Dashboard & Dữ liệu phục vụ BI (Looker Studio / Tableau Public)

- **Link Looker Studio Dashboard:** https://datastudio.google.com/reporting/0f5f7f81-8546-4c67-82bf-870c1e86681f/page/QZlFG *(gồm 5 bộ lọc thả xuống, 4 thẻ KPI và 4 biểu đồ tương tác; lưu ý bật quyền chia sẻ công khai trong mục Share -> Manage access khi nộp bài).*

Toàn bộ dữ liệu sạch (không trùng lặp) nằm trong `outputs/bi_exports/`:
- `bi_looker_master.csv` (`110.197` dòng, chuẩn UTF-8 không BOM — bảng tổng hợp chính đang dùng trên Looker Studio, có sẵn `purchase_date`, `year`, `year_month`, `customer_state`, `state_iso`, `region`, `category_en`, `rfm_segment`, `primary_payment_type`, `late_order_id`, `valid_delivery_order_id`)
- `bi_revenue_by_state.csv` (kèm tọa độ `state_lat`, `state_lng` để vẽ bản đồ)
- `bi_customer_rfm_segments.csv` (`93.358` khách hàng kèm điểm R/F/M và phân khúc)
- `bi_benchmark_summary.csv` (bảng tổng hợp hiệu năng `COLLSCAN vs. IXSCAN` và `MapReduce vs. Aggregation`)

*(Các bảng tổng hợp theo tháng, ngành hàng và phân khúc RFM nằm trực tiếp trong `outputs/results/`: `late_delivery_monthly.csv`, `revenue_by_category.csv`, `rfm_segment_summary.csv`.)*
