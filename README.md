# Đề tài DT01 — Phân tích Hành vi Mua sắm và Phân khúc Khách hàng Thương mại Điện tử Đa bảng (Olist E-Commerce Big Data)

- **Trường:** Trường Đại học Nguyễn Tất Thành — Khoa Công nghệ Thông tin
- **Học phần:** Công nghệ phân tích dữ liệu lớn
- **Giảng viên hướng dẫn:** Phạm Mạnh Trung Nguyên
- **Nhóm thực hiện:** **Nhóm Yandex**
  - Nguyễn Minh Chí — MSSV: `2400001670`
  - Võ Trọng Phúc — MSSV: `2400005755`
- **Dashboard tương tác (Looker Studio):** [Mở Dashboard DT01 – Nhóm Yandex](https://datastudio.google.com/reporting/0f5f7f81-8546-4c67-82bf-870c1e86681f/page/QZlFG)
- **Slide thuyết trình Seminar (15 trang):** [Slide_DT01_Olist_MongoDB_Nhom_Yandex.pptx](./Slide_DT01_Olist_MongoDB_Nhom_Yandex.pptx)

---

## Tổng quan công nghệ & dữ liệu

| Hạng mục | Chi tiết |
| :--- | :--- |
| **Dữ liệu nguồn** | [Kaggle Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) (`9` bảng CSV, `99.441` đơn hàng, `1.550.922` dòng thô giai đoạn `2016–2018`) |
| **Cơ sở dữ liệu NoSQL** | MongoDB Community Server `8.0.23`, Database `olist_bigdata_dt01` (`5` collection nghiệp vụ + `3` collection kết quả RFM) |
| **Kỹ thuật Big Data** | Chuẩn hóa JSON (`NDJSON`), Hybrid Document Schema (nhúng + tham chiếu), Compound & Multikey Index (`explain("executionStats")`), Aggregation Pipeline (`$match`, `$lookup`, `$unwind`, `$group`), MapReduce (`map`/`reduce`/`finalize`) |
| **Ngôn ngữ & BI** | Python `3.12`, `PyMongo`, `Pandas`, `Matplotlib`/`Seaborn`, Jupyter Notebook, `mongosh`, **Looker Studio** |

---

## Cấu trúc repository

```text
.
├── README.md                                       # Tài liệu tổng hợp đầy đủ 5 mục đề tài DT01
├── .gitignore                                      # Loại trừ dữ liệu gốc >100 MB & tệp tạm
├── Slide_DT01_Olist_MongoDB_Nhom_Yandex.pptx       # Slide thuyết trình Seminar (15 trang)
└── DT01_Olist_MongoDB/
    ├── README.md                                   # Hướng dẫn nhanh trong thư mục mã nguồn
    ├── requirements.txt                            # Thư viện Python cần thiết
    ├── scripts/                                    # Pipeline Python tách theo từng mục
    │   ├── db_config.py                            # Kết nối MongoDB, đường dẫn & ánh xạ 27 bang → 5 vùng
    │   ├── etl_prepare_json.py                     # Mục 1: Làm sạch 9 bảng CSV & chuyển sang NDJSON
    │   ├── import_and_index.py                     # Mục 2: Nạp MongoDB, tạo Index & đo explain()
    │   ├── run_analytics_rfm.py                    # Mục 3: Aggregation Pipeline, MapReduce vs. Aggregation & RFM
    │   └── export_bi_and_charts.py                 # Mục 4: Xuất 4 CSV sạch cho BI & vẽ 6 biểu đồ 300 DPI
    ├── queries/                                    # 3 script chạy trực tiếp trên MongoDB Shell (mongosh)
    │   ├── 01_indexes_and_explain.js
    │   ├── 02_aggregation_pipelines.js
    │   └── 03_mapreduce_rfm.js
    ├── notebooks/
    │   └── olist_mongodb_analysis.ipynb            # Notebook tổng hợp (đã chạy đầy đủ 5/5 cell & biểu đồ)
    ├── data_json/                                  # Dữ liệu JSON chuẩn (NDJSON) & tài liệu mẫu
    │   ├── sample_documents.json                   # Cấu trúc mẫu đầy đủ của các collection
    │   ├── customers.ndjson
    │   ├── products.ndjson
    │   ├── sellers.ndjson
    │   └── geolocation.ndjson                      # (orders.ndjson 130,3 MB vượt giới hạn GitHub 100 MB, tái tạo bằng bước 1)
    └── outputs/
        ├── results/                                # 13 tệp CSV/JSON kết quả thống kê & benchmark
        ├── bi_exports/                             # 4 tệp CSV sạch dùng trực tiếp cho Looker Studio / Tableau
        └── figures/                                # 6 biểu đồ chất lượng cao 300 DPI
```

> **Lưu ý về tệp dung lượng lớn trên GitHub:** Tệp dữ liệu thô Kaggle (`olist-brazilian-ecommerce/`, ~120 MB) và tệp sinh ra `DT01_Olist_MongoDB/data_json/orders.ndjson` (`130,30 MB`, vượt giới hạn `100 MB/tệp` của GitHub) được loại trừ qua `.gitignore`. Chỉ cần tải 9 tệp CSV Olist từ Kaggle đặt vào `olist-brazilian-ecommerce/data/` và chạy `python scripts/etl_prepare_json.py` để tái tạo đầy đủ `orders.ndjson`. Toàn bộ kết quả tổng hợp (`outputs/results/`), dữ liệu BI (`outputs/bi_exports/`), tài liệu JSON mẫu (`data_json/sample_documents.json`) và biểu đồ (`outputs/figures/`) đều đã có sẵn trong repo.

---

## Mục 1. Thu thập & Tiền xử lý dữ liệu (ETL)

Thực hiện bởi [`DT01_Olist_MongoDB/scripts/etl_prepare_json.py`](./DT01_Olist_MongoDB/scripts/etl_prepare_json.py), báo cáo chất lượng lưu tại [`etl_quality_report.json`](./DT01_Olist_MongoDB/outputs/results/etl_quality_report.json) và [`etl_table_summary.csv`](./DT01_Olist_MongoDB/outputs/results/etl_table_summary.csv).

### Bảng tổng hợp làm sạch 9 bảng Olist

| Bảng nguồn | Dòng gốc | Sau làm sạch | Xử lý chính |
| :--- | ---: | ---: | :--- |
| `olist_orders_dataset` | `99.441` | `99.441` | Chuẩn hóa 5 mốc ngày sang ISO-8601 UTC; tính `delivery_days`, `delay_days`, `is_late_delivery` |
| `olist_order_items_dataset` | `112.650` | `112.650` | Chuẩn hóa `shipping_limit_date`, tính `item_total`, nhúng thành mảng `order_items` trong `orders` |
| `olist_order_payments_dataset` | `103.886` | `103.886` | Nhúng thành mảng `order_payments` trong `orders` |
| `olist_order_reviews_dataset` | `99.224` | `99.224` | Thay `145.903` ô comment rỗng bằng `""`, chuẩn hóa ngày đánh giá, nhúng thành `order_reviews` |
| `olist_customers_dataset` | `99.441` | `99.441` | Chuẩn hóa `city`/`state`/`zip` (`96.096` `customer_unique_id` duy nhất) |
| `olist_sellers_dataset` | `3.095` | `3.095` | Chuẩn hóa `seller_city`, `seller_state`, `seller_zip_code_prefix` |
| `olist_products_dataset` | `32.951` | `32.951` | Sửa lỗi chính tả cột `lenght` → `length`; gán `'unknown'` cho `610` sản phẩm thiếu danh mục |
| `product_category_name_translation` | `71` | `71` | Bổ sung `2` danh mục thiếu bản dịch tiếng Anh (`pc_gamer`, `portable_kitchen_food_preparers`) |
| `olist_geolocation_dataset` | `1.000.163` | `19.011` | Loại `261.831` dòng trùng lặp & `25` tọa độ ngoại lai ngoài Brazil; gom tâm tọa độ theo `zip_prefix` |
| **Tổng cộng** | **`1.550.922`** | — | **Chuyển đổi 9 bảng CSV quan hệ → 5 tệp JSON (NDJSON) chuẩn** |

### Chuẩn hóa ngày giao – nhận & Quy ước giao trễ
- Toàn bộ 5 cột thời gian của đơn hàng được chuẩn hóa sang **ISO-8601 UTC** và nạp vào MongoDB dưới dạng BSON `ISODate`.
- Phát hiện **`8` đơn `delivered` thiếu `order_delivered_customer_date`** (tổng doanh thu `1.378,92 BRL`): các đơn này **vẫn được giữ lại khi tính tổng doanh thu**, chỉ loại khỏi mẫu số khi tính tỷ lệ giao trễ (còn `96.470` đơn có đủ ngày giao).
- **Quy ước giao trễ thống nhất:** Do `order_estimated_delivery_date` trong dữ liệu Olist luôn mặc định giờ `00:00:00`, bài toán so sánh theo **ngày dương lịch** (`delivered_date > estimated_date`) cho tỷ lệ **`6,77%`** (`6.534 / 96.470` đơn). Nếu so sánh cả giờ phút giây thì `1.292` đơn giao đúng ngày hẹn sau `00:00` sẽ bị tính nhầm là trễ, đẩy tỷ lệ lên `8,11%` (`7.826 / 96.470`).

---

## Mục 2. Thiết kế NoSQL & Tối ưu hiệu năng MongoDB

Thực hiện bởi [`import_and_index.py`](./DT01_Olist_MongoDB/scripts/import_and_index.py) và [`01_indexes_and_explain.js`](./DT01_Olist_MongoDB/queries/01_indexes_and_explain.js).

### 2.1. Lược đồ Hybrid Document (Nhúng + Tham chiếu)

| Collection | Số document | Dung lượng dữ liệu | Kiểu thiết kế | Mô tả |
| :--- | ---: | ---: | :--- | :--- |
| `orders` | `99.441` | `114,79 MB` | **Gốc + Nhúng** | Nhúng 3 mảng `order_items[]`, `order_payments[]`, `order_reviews[]` (TB `1.210 byte/doc`, rất xa giới hạn `16 MB`) |
| `customers` | `99.441` | `20,37 MB` | **Tham chiếu** | Nối qua `orders.customer_id → customers._id` |
| `products` | `32.951` | `10,23 MB` | **Tham chiếu** | Nối qua `orders.order_items.product_id → products._id` |
| `sellers` | `3.095` | `0,45 MB` | **Tham chiếu** | Nối qua `orders.order_items.seller_id → sellers._id` |
| `geolocation` | `19.011` | `2,81 MB` | **Tham chiếu** | Tra cứu tọa độ theo `zip_code_prefix → geolocation._id` |

Xem cấu trúc chi tiết một document thực tế tại [`data_json/sample_documents.json`](./DT01_Olist_MongoDB/data_json/sample_documents.json).

### 2.2. Compound Index & Đối chiếu `explain("executionStats")`: `COLLSCAN` vs. `IXSCAN`

Đo trung bình `5` lần chạy trước và sau khi đánh chỉ mục theo quy tắc **ESR (Equality → Sort → Range)** ([`explain_collscan_vs_ixscan.csv`](./DT01_Olist_MongoDB/outputs/results/explain_collscan_vs_ixscan.csv)):

| Truy vấn | Compound / Multikey Index | Trước (`COLLSCAN`) | Sau (`IXSCAN`) | Giảm docs quét | Tăng tốc |
| :--- | :--- | :--- | :--- | :---: | :---: |
| `Q1_Status_DateSort` (Đơn `delivered` nửa đầu 2018, sắp theo ngày) | `(order_status, order_purchase_timestamp)` | `99.441` docs · `210,00 ms` · có in-memory `SORT` | `40.273` docs · `131,60 ms` · bỏ `SORT` | `-59,50%` | **1,60×** |
| `Q2_Late_Delivery_2018` (Đơn giao trễ năm 2018) | `(order_status, is_late_delivery, order_purchase_timestamp)` | `99.441` docs · `128,20 ms` · có in-memory `SORT` | `4.078` docs · `14,00 ms` · bỏ `SORT` | `-95,90%` | **9,16×** |
| `Q3_Item_Product_Multikey` (Đơn chứa sản phẩm bán chạy nhất) | `(order_items.product_id, order_status)` | `99.441` docs · `165,40 ms` | `425` docs · `4,40 ms` | `-99,57%` | **37,59×** |
| `Q4_Customer_State_City` (Khách hàng tại `SP` – `sao paulo`) | `(customer_state, customer_city)` | `99.441` docs · `86,00 ms` | `15.540` docs · `32,80 ms` | `-84,37%` | **2,62×** |

![So sánh hiệu năng COLLSCAN vs IXSCAN](./DT01_Olist_MongoDB/outputs/figures/fig01_collscan_vs_ixscan.png)

---

## Mục 3. Xử lý & Phân tích Big Data (Aggregation Pipeline & MapReduce RFM)

Thực hiện bởi [`run_analytics_rfm.py`](./DT01_Olist_MongoDB/scripts/run_analytics_rfm.py), [`02_aggregation_pipelines.js`](./DT01_Olist_MongoDB/queries/02_aggregation_pipelines.js) và [`03_mapreduce_rfm.js`](./DT01_Olist_MongoDB/queries/03_mapreduce_rfm.js).

### 3.1. Aggregation Pipeline (`$match` → `$lookup` → `$unwind` → `$group`)
- **Tổng quan đơn `delivered`:** `96.478` đơn hàng | `93.358` khách hàng duy nhất | Tổng doanh thu (gồm phí vận chuyển): **`15.419.773,75 BRL`** (riêng giai đoạn `2017–2018`: **`15.373.120,01 BRL`**).
- **Theo bang (27 bang):** `SP` dẫn đầu với **`5.769.703,15 BRL`** (`37,42%` tổng doanh thu, trễ `4,49%`); tiếp theo là `RJ` (`2.055.401,57 BRL`, trễ `12,11%`) và `MG` (`1.818.891,67 BRL`, trễ `4,57%`). Trong Top 12 bang, `CE` có tỷ lệ trễ cao nhất (`13,76%`).
- **Theo ngành hàng (74 ngành):** Dẫn đầu là `health_beauty` (**`1.412.089,53 BRL`**, `9.465` sản phẩm) và `watches_gifts` (`1.264.333,12 BRL`).
- **Theo tháng (23 tháng):** Tỷ lệ giao trễ tổng thể **`6,77%`**, tăng đột biến vào tháng `2017-11` (Black Friday: **`12,40%`**) và đạt đỉnh tháng `2018-03` (**`18,96%`**); thấp điểm tháng `2017-01` (`2,93%`).
- **Thanh toán:** `credit_card` chiếm áp đảo với `74.586` giao dịch (`12.101.094,88 BRL`, trả góp TB `3,5` kỳ), theo sau là `boleto` (`19.191` giao dịch, `2.769.932,58 BRL`).

![Doanh thu và tỷ lệ giao trễ theo tháng](./DT01_Olist_MongoDB/outputs/figures/fig03_monthly_revenue_late_rate.png)
![Doanh thu và tỷ lệ giao trễ theo bang](./DT01_Olist_MongoDB/outputs/figures/fig04_state_revenue_late_rate.png)
![Top 15 ngành hàng theo doanh thu](./DT01_Olist_MongoDB/outputs/figures/fig05_top15_categories.png)

### 3.2. Benchmark MapReduce vs. Aggregation Pipeline (tính RFM trên `93.358` khách hàng)

Đo `5` lần liên tiếp trên cùng tập đơn `delivered` ([`rfm_benchmark.json`](./DT01_Olist_MongoDB/outputs/results/rfm_benchmark.json)):

| Tiêu chí | MapReduce (JavaScript) | Aggregation Pipeline (Native) |
| :--- | :---: | :---: |
| **Trung bình (5 lần chạy)** | `6,6098 s` | **`2,0230 s`** |
| **Trung vị** | `6,2182 s` | **`1,9194 s`** |
| **Nhanh nhất / Chậm nhất** | `5,7281 s` / `8,0095 s` | **`1,7755 s`** / **`2,5698 s`** |
| **Độ lệch chuẩn** | `0,8827` | **`0,3127`** |
| **Độ tăng tốc & Đối chiếu** | Chuẩn đối chứng (`out: { replace: "rfm_mapreduce_out" }`) | **Nhanh hơn `3,27×`** (`ΔF = 0`, `ΔM = 0,00`, `ΔR ≤ 0,01 ngày`) |

![So sánh tốc độ MapReduce vs Aggregation Pipeline](./DT01_Olist_MongoDB/outputs/figures/fig02_mapreduce_vs_aggregation.png)

### 3.3. Phân khúc khách hàng RFM (8 nhóm)

Chấm điểm R và M theo 5 phân vị `qcut` (sắp xếp cố định theo `customer_unique_id` trước `rank(method="first")` để kết quả hoàn toàn tái lập); F chấm theo bậc nghiệp vụ (`1 → 1`, `2 → 3`, `3 → 4`, `≥ 4 → 5`) do `97,00%` khách chỉ mua 1 lần (`2.801` khách = `3,00%` mua lại). Nguồn: [`rfm_segment_summary.csv`](./DT01_Olist_MongoDB/outputs/results/rfm_segment_summary.csv).

| Phân khúc RFM | Khách hàng | % KH | Recency TB (ngày) | Freq TB | Chi tiêu TB (BRL) | Tổng doanh thu (BRL) | % DT |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Hibernating / Lost** | `36.347` | `38,93%` | `395,46` | `1,00` | `161,81` | `5.881.480,97` | `38,14%` |
| **High-Value New** | `14.413` | `15,44%` | `91,88` | `1,00` | `302,10` | `4.354.175,42` | `28,24%` |
| **Big Spenders (One-time)** | `6.911` | `7,40%` | `220,49` | `1,00` | `279,66` | `1.932.707,87` | `12,53%` |
| **Recent Customers** | `21.727` | `23,27%` | `90,32` | `1,00` | `72,90` | `1.583.995,91` | `10,27%` |
| **Potential / Promising** | `11.159` | `11,95%` | `220,45` | `1,00` | `71,98` | `803.226,12` | `5,21%` |
| **Champions** | `985` | `1,06%` | `88,87` | `2,18` | `372,46` | `366.874,34` | `2,38%` |
| **At Risk (Repeat)** | `996` | `1,07%` | `381,91` | `2,08` | `293,87` | `292.694,83` | `1,90%` |
| **Loyal Customers** | `820` | `0,88%` | `183,61` | `2,07` | `249,53` | `204.618,29` | `1,33%` |

![Phân khúc khách hàng RFM](./DT01_Olist_MongoDB/outputs/figures/fig06_rfm_segments.png)

---

## Mục 4. Tích hợp Python & Dashboard tương tác Looker Studio

- **Tự động hóa truy vấn & xuất dữ liệu:** [`export_bi_and_charts.py`](./DT01_Olist_MongoDB/scripts/export_bi_and_charts.py) kết nối MongoDB bằng `PyMongo`, xử lý bằng `Pandas`, vẽ `6` biểu đồ 300 DPI (`outputs/figures/`) và xuất `4` tệp CSV sạch (không trùng lặp) trong [`outputs/bi_exports/`](./DT01_Olist_MongoDB/outputs/bi_exports):
  - `bi_looker_master.csv` (`110.197` dòng, UTF-8 không BOM — nguồn chính của Dashboard Looker Studio)
  - `bi_revenue_by_state.csv` (27 bang kèm tọa độ `state_lat`, `state_lng`)
  - `bi_customer_rfm_segments.csv` (`93.358` khách hàng kèm điểm R/F/M & phân khúc)
  - `bi_benchmark_summary.csv` (bảng tổng hợp `COLLSCAN vs. IXSCAN` và `MapReduce vs. Aggregation`)
- **Notebook tổng hợp:** [`olist_mongodb_analysis.ipynb`](./DT01_Olist_MongoDB/notebooks/olist_mongodb_analysis.ipynb) đã thực thi đầy đủ `5/5` cell với số liệu và biểu đồ đồng bộ.
- **Dashboard Looker Studio tương tác:** [https://datastudio.google.com/reporting/0f5f7f81-8546-4c67-82bf-870c1e86681f/page/QZlFG](https://datastudio.google.com/reporting/0f5f7f81-8546-4c67-82bf-870c1e86681f/page/QZlFG)
  - **5 bộ lọc thả xuống:** `year`, `region`, `customer_state`, `category_en` (chỉ số `Đơn hàng`) và `rfm_segment` (chỉ số `Khách hàng`).
  - **4 thẻ KPI:** `15.419.773,75 BRL` | `96.478` đơn hàng | `93.358` khách hàng | `6,77%` tỷ lệ giao trễ.
  - **4 biểu đồ tương tác:** Doanh thu & tỷ lệ giao trễ theo tháng (`2017–2018`), Top 12 bang Brazil theo doanh thu & tỷ lệ giao trễ, Top 10 ngành hàng theo doanh thu, Phân khúc khách hàng RFM (8 nhóm) — toàn bộ số liệu đối chiếu khớp đến từng `0,01 BRL` và `0,01%` với MongoDB/Python.

---

## Mục 5. Seminar, Hướng dẫn chạy Demo, Tối ưu & Bài học rút ra

### 5.1. Sản phẩm bàn giao Seminar
- **Slide thuyết trình (15 trang):** [`Slide_DT01_Olist_MongoDB_Nhom_Yandex.pptx`](./Slide_DT01_Olist_MongoDB_Nhom_Yandex.pptx) (gồm kiến trúc hệ thống, lược đồ Hybrid, ảnh chụp code thực tế từ `queries/`, kết quả benchmark, phân khúc RFM và ảnh Dashboard).
- **Link Dashboard trực tuyến:** [Looker Studio – DT01 Nhóm Yandex](https://datastudio.google.com/reporting/0f5f7f81-8546-4c67-82bf-870c1e86681f/page/QZlFG).

### 5.2. Hướng dẫn cài đặt & chạy lại từ đầu

1. Cài đặt **MongoDB Community Server 8.0** (đang chạy trên `mongodb://localhost:27017`) và Python `>= 3.10`.
2. Cài thư viện Python:
   ```powershell
   cd DT01_Olist_MongoDB
   pip install -r requirements.txt
   ```
3. *(Nếu muốn chạy lại từ CSV thô)* Tải 9 tệp CSV Kaggle Olist vào `../olist-brazilian-ecommerce/data/`, sau đó chạy lần lượt 4 bước:
   ```powershell
   python scripts/etl_prepare_json.py       # Mục 1: Làm sạch CSV -> NDJSON
   python scripts/import_and_index.py       # Mục 2: Nạp MongoDB, tạo Index, đo explain()
   python scripts/run_analytics_rfm.py      # Mục 3: Aggregation, MapReduce vs. Aggregation, RFM
   python scripts/export_bi_and_charts.py   # Mục 4: Xuất CSV BI & vẽ 6 biểu đồ 300 DPI
   ```

### 5.3. Kịch bản Demo nhanh bằng `mongosh` (~3 phút)

Khi database `olist_bigdata_dt01` đã được nạp, mở terminal trong thư mục `DT01_Olist_MongoDB`:

```powershell
# 1. Kiểm tra danh sách Compound Index & explain("executionStats") IXSCAN
mongosh --quiet queries/01_indexes_and_explain.js

# 2. Chạy chuỗi Aggregation Pipeline ($match, $lookup, $unwind, $group)
mongosh --quiet queries/02_aggregation_pipelines.js

# 3. Chạy trực tiếp MapReduce vs. Aggregation tính RFM và in tốc độ đối chứng
mongosh --quiet queries/03_mapreduce_rfm.js
```

### 5.4. Thuyết minh tối ưu & Bài học rút ra
- **Tối ưu đã áp dụng:**
  - Thiết kế lược đồ **nhúng** giúp 1 lần đọc lấy đủ thông tin đơn hàng + sản phẩm + thanh toán + đánh giá, bỏ được 3 phép join phức tạp.
  - Đánh **Compound Index theo quy tắc ESR** loại bỏ hoàn toàn bước `SORT` trong RAM ở `Q1`/`Q2`, giảm tới `99,57%` số document phải quét (`Q3` nhanh `37,59×`).
  - Đặt `$match` ở đầu pipeline để lọc trước `$lookup`; dùng `_id` làm `foreignField` để tận dụng index mặc định.
  - Ưu tiên **Aggregation Pipeline** (nhanh hơn MapReduce `3,27×`) cho xử lý sản xuất; ghi kết quả MapReduce ra collection (`replace`) thay vì `inline` để tránh giới hạn `16 MB`.
- **Bài học rút ra:**
  - **Hiểu khóa dữ liệu trước khi tính:** `customer_id` thay đổi theo từng đơn hàng; phải dùng `customer_unique_id` để tính đúng chỉ số RFM.
  - **Thống nhất quy ước nghiệp vụ:** So sánh ngày giao trễ theo ngày dương lịch (`6,77%`) vs. theo giờ phút (`8,11%`) tạo chênh lệch `1.292` đơn — cần chốt rõ và giải trình trong báo cáo.
  - **Chuẩn hóa múi giờ UTC:** `datetime` từ PyMongo là UTC naive; cần gắn `tzinfo=timezone.utc` khi đổi timestamp để Recency khớp tuyệt đối giữa MapReduce và Aggregation.
  - **Tái lập phân khúc xác định:** Phải sắp xếp cố định theo `customer_unique_id` trước `rank(method="first")` để kết quả RFM không xê dịch khi thứ tự cursor thay đổi.
  - **Đối chiếu chéo đa tầng:** Luôn đối chiếu số liệu `Python ↔ MongoDB ↔ Looker Studio` đến từng `0,01 BRL` và `0,01%` trước khi báo cáo.
