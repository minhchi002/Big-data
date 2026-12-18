# Big Data — Đề tài DT01: Phân tích Hành vi Mua sắm & Phân khúc Khách hàng Olist E-Commerce

![MongoDB](https://img.shields.io/badge/MongoDB-8.0.23-47A248?style=flat&logo=mongodb&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=flat&logo=python&logoColor=white)
![PyMongo](https://img.shields.io/badge/PyMongo-4.x-00684A?style=flat)
![Looker Studio](https://img.shields.io/badge/Looker_Studio-Interactive_Dashboard-4285F4?style=flat&logo=looker&logoColor=white)
![Dataset](https://img.shields.io/badge/Kaggle_Olist-9_Tables_%7C_1.55M_Rows-20BEFF?style=flat&logo=kaggle&logoColor=white)

> **Trường Đại học Nguyễn Tất Thành — Khoa Công nghệ Thông tin**  
> **Học phần:** Công nghệ phân tích dữ liệu lớn · **Giảng viên hướng dẫn:** Phạm Mạnh Trung Nguyên  
> **Nhóm thực hiện:** **Nhóm Yandex** — Nguyễn Minh Chí (`2400001670`) · Võ Trọng Phúc (`2400005755`)

### Truy cập nhanh sản phẩm bàn giao
- **Dashboard tương tác (Looker Studio — Công khai / Người xem):** [Mở Dashboard DT01 – Nhóm Yandex](https://datastudio.google.com/reporting/0f5f7f81-8546-4c67-82bf-870c1e86681f/page/QZlFG)
- **Slide thuyết trình Seminar (15 trang):** [`Slide_DT01_Olist_MongoDB_Nhom_Yandex.pptx`](./Slide_DT01_Olist_MongoDB_Nhom_Yandex.pptx)
- **Jupyter Notebook (đã chạy đầy đủ `5/5` cell):** [`olist_mongodb_analysis.ipynb`](./DT01_Olist_MongoDB/notebooks/olist_mongodb_analysis.ipynb)
- **3 kịch bản chạy trực tiếp trên MongoDB Shell (`mongosh`):** [`DT01_Olist_MongoDB/queries/`](./DT01_Olist_MongoDB/queries)

---

### Kết quả nổi bật (KPI cốt lõi đã đối chiếu chéo MongoDB ↔ Python ↔ Looker Studio)

| Tổng doanh thu (`delivered`) | Đơn hàng đã giao | Khách hàng duy nhất | Tỷ lệ giao trễ (theo ngày) | Tăng tốc Compound Index | Aggregation vs. MapReduce |
| :---: | :---: | :---: | :---: | :---: | :---: |
| **`15.419.773,75 BRL`** | **`96.478`** | **`93.358`** | **`6,77%`** | **`1,60× → 37,59×`** | **Nhanh hơn `3,27×`** |

---

### Mục lục
1. [Đối chiếu 5 yêu cầu đề tài DT01](#đối-chiếu-5-yêu-cầu-đề-tài-dt01)
2. [Kiến trúc hệ thống & Cấu trúc repository](#kiến-trúc-hệ-thống--cấu-trúc-repository)
3. [Mục 1. Thu thập & Tiền xử lý dữ liệu (ETL)](#mục-1-thu-thập--tiền-xử-lý-dữ-liệu-etl)
4. [Mục 2. Thiết kế NoSQL & Tối ưu MongoDB](#mục-2-thiết-kế-nosql--tối-ưu-mongodb)
5. [Mục 3. Xử lý & Phân tích Big Data (Aggregation & MapReduce RFM)](#mục-3-xử-lý--phân-tích-big-data-aggregation--mapreduce-rfm)
6. [Mục 4. Tích hợp Python & Dashboard Looker Studio](#mục-4-tích-hợp-python--dashboard-looker-studio)
7. [Mục 5. Hướng dẫn cài đặt, Kịch bản Demo, Tối ưu & Bài học rút ra](#mục-5-hướng-dẫn-cài-đặt-kịch-bản-demo-tối-ưu--bài-học-rút-ra)

---

## Đối chiếu 5 yêu cầu đề tài DT01

| Mục đề bài | Yêu cầu trọng tâm | Sản phẩm & mã nguồn trong repo | Trạng thái |
| :--- | :--- | :--- | :---: |
| **1. Thu thập & Tiền xử lý (ETL)** | Làm sạch 9 bảng Olist (khuyết/trùng lặp), chuẩn hóa ngày giao–nhận, xuất JSON chuẩn | [`etl_prepare_json.py`](./DT01_Olist_MongoDB/scripts/etl_prepare_json.py), [`data_json/`](./DT01_Olist_MongoDB/data_json), [`etl_quality_report.json`](./DT01_Olist_MongoDB/outputs/results/etl_quality_report.json) | ✅ Hoàn thành |
| **2. Thiết kế NoSQL & Tối ưu MongoDB** | Lược đồ Hybrid (nhúng `order_items` trong `orders`, tham chiếu `customers`/`products`), Compound Index, `explain()` `COLLSCAN` vs. `IXSCAN` | [`import_and_index.py`](./DT01_Olist_MongoDB/scripts/import_and_index.py), [`01_indexes_and_explain.js`](./DT01_Olist_MongoDB/queries/01_indexes_and_explain.js), [`explain_collscan_vs_ixscan.csv`](./DT01_Olist_MongoDB/outputs/results/explain_collscan_vs_ixscan.csv) | ✅ Hoàn thành |
| **3. Xử lý & Phân tích Big Data** | Aggregation (`$match`, `$lookup`, `$unwind`, `$group`) doanh thu bang/ngành/giao trễ; MapReduce RFM đối chiếu tốc độ với Aggregation | [`run_analytics_rfm.py`](./DT01_Olist_MongoDB/scripts/run_analytics_rfm.py), [`02_aggregation_pipelines.js`](./DT01_Olist_MongoDB/queries/02_aggregation_pipelines.js), [`03_mapreduce_rfm.js`](./DT01_Olist_MongoDB/queries/03_mapreduce_rfm.js) | ✅ Hoàn thành |
| **4. Tích hợp Python & Trực quan hóa** | Script Python (`PyMongo + Pandas`) tự động hóa truy vấn, xuất dữ liệu sạch, Dashboard tương tác `≥ 4` biểu đồ có bộ lọc | [`export_bi_and_charts.py`](./DT01_Olist_MongoDB/scripts/export_bi_and_charts.py), [`bi_exports/`](./DT01_Olist_MongoDB/outputs/bi_exports), [`olist_mongodb_analysis.ipynb`](./DT01_Olist_MongoDB/notebooks/olist_mongodb_analysis.ipynb), [Looker Studio](https://datastudio.google.com/reporting/0f5f7f81-8546-4c67-82bf-870c1e86681f/page/QZlFG) | ✅ Hoàn thành |
| **5. Seminar & Báo cáo** | Slide kiến trúc & mô hình dữ liệu, bàn giao mã nguồn demo, link Dashboard, thuyết minh tối ưu & bài học rút ra | [`Slide_DT01_Olist_MongoDB_Nhom_Yandex.pptx`](./Slide_DT01_Olist_MongoDB_Nhom_Yandex.pptx), [`README.md`](./README.md) & kịch bản demo | ✅ Hoàn thành |

---

## Kiến trúc hệ thống & Cấu trúc repository

```mermaid
flowchart LR
    A["1. Kaggle Olist<br/>9 tệp CSV · 1.550.922 dòng"] --> B["2. ETL Python/Pandas<br/>Làm sạch · Chuẩn hóa ngày · Nhúng"]
    B --> C["3. JSON (NDJSON)<br/>5 tệp dữ liệu chuẩn"]
    C --> D["4. MongoDB 8.0<br/>5 Collection + Compound Index"]
    D --> E["5. Aggregation Pipeline<br/>& MapReduce RFM"]
    E --> F["6. PyMongo + Pandas<br/>4 CSV BI · 6 biểu đồ 300 DPI"]
    F --> G["7. Looker Studio<br/>4 KPI · 4 biểu đồ · 5 bộ lọc"]
```

```text
Big-data/
├── README.md                                       # Tài liệu tổng hợp đầy đủ 5 mục đề tài DT01
├── .gitignore                                      # Loại trừ dữ liệu gốc >100 MB & tệp tạm
├── Slide_DT01_Olist_MongoDB_Nhom_Yandex.pptx       # Slide thuyết trình Seminar (15 trang)
└── DT01_Olist_MongoDB/
    ├── README.md                                   # Hướng dẫn nhanh trong thư mục mã nguồn
    ├── requirements.txt                            # Thư viện Python cần thiết
    ├── scripts/                                    # Pipeline Python tách rõ từng giai đoạn
    │   ├── db_config.py                            # Kết nối MongoDB, đường dẫn & ánh xạ 27 bang → 5 vùng
    │   ├── etl_prepare_json.py                     # Mục 1: Làm sạch 9 bảng CSV & xuất NDJSON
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
    │   ├── sample_documents.json                   # Cấu trúc document thực tế của các collection
    │   ├── customers.ndjson
    │   ├── products.ndjson
    │   ├── sellers.ndjson
    │   └── geolocation.ndjson                      # (orders.ndjson 130,3 MB vượt giới hạn 100 MB của GitHub)
    └── outputs/
        ├── results/                                # 13 tệp CSV/JSON kết quả thống kê & benchmark
        ├── bi_exports/                             # 4 tệp CSV sạch dùng trực tiếp cho Looker Studio / Tableau
        └── figures/                                # 6 biểu đồ 300 DPI
```

> **Lưu ý về giới hạn dung lượng GitHub:** Tệp dữ liệu gốc từ Kaggle (`olist-brazilian-ecommerce/`) và tệp `DT01_Olist_MongoDB/data_json/orders.ndjson` (`130,30 MB`, vượt mức `100 MB/tệp` của GitHub) được loại trừ qua [`.gitignore`](./.gitignore). Khi cần chạy lại toàn bộ từ đầu, tải [Kaggle Olist Brazilian E-Commerce](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) vào `olist-brazilian-ecommerce/data/` rồi chạy `python scripts/etl_prepare_json.py`. Toàn bộ bảng kết quả, CSV BI, tài liệu mẫu và biểu đồ đều đã có sẵn trong repository.

---

## Mục 1. Thu thập & Tiền xử lý dữ liệu (ETL)

Thực hiện bởi [`etl_prepare_json.py`](./DT01_Olist_MongoDB/scripts/etl_prepare_json.py); báo cáo kiểm định lưu tại [`etl_quality_report.json`](./DT01_Olist_MongoDB/outputs/results/etl_quality_report.json) và [`etl_table_summary.csv`](./DT01_Olist_MongoDB/outputs/results/etl_table_summary.csv).

### Bảng làm sạch đủ 9 bảng Olist (`1.550.922` dòng thô)

| Bảng nguồn | Dòng gốc | Sau làm sạch | Xử lý chính |
| :--- | ---: | ---: | :--- |
| `olist_orders_dataset` | `99.441` | `99.441` | Chuẩn hóa 5 mốc ngày sang ISO-8601 UTC; tính `delivery_days`, `delay_days`, `is_late_delivery` |
| `olist_order_items_dataset` | `112.650` | `112.650` | Chuẩn hóa `shipping_limit_date`, tính `item_total`, nhúng thành mảng `order_items[]` trong `orders` |
| `olist_order_payments_dataset` | `103.886` | `103.886` | Nhúng thành mảng `order_payments[]` trong `orders` |
| `olist_order_reviews_dataset` | `99.224` | `99.224` | Thay `145.903` ô comment rỗng bằng `""`, chuẩn hóa ngày đánh giá, nhúng thành `order_reviews[]` |
| `olist_customers_dataset` | `99.441` | `99.441` | Chuẩn hóa `city`/`state`/`zip` (`96.096` `customer_unique_id` duy nhất) |
| `olist_sellers_dataset` | `3.095` | `3.095` | Chuẩn hóa `seller_city`, `seller_state`, `seller_zip_code_prefix` |
| `olist_products_dataset` | `32.951` | `32.951` | Sửa lỗi chính tả tên cột `lenght` → `length`; gán `'unknown'` cho `610` sản phẩm thiếu danh mục |
| `product_category_name_translation` | `71` | `71` | Bổ sung `2` danh mục thiếu bản dịch tiếng Anh (`pc_gamer`, `portable_kitchen_food_preparers`) |
| `olist_geolocation_dataset` | `1.000.163` | `19.011` | Loại `261.831` dòng trùng lặp & `25` tọa độ ngoại lai ngoài Brazil; gom tâm tọa độ theo `zip_prefix` |
| **Tổng cộng** | **`1.550.922`** | — | **9 bảng CSV quan hệ → 5 tệp JSON (NDJSON) chuẩn** |

### Chuẩn hóa ngày giao – nhận & Quy ước giao trễ
- Toàn bộ `5` cột ngày giờ được chuyển về **ISO-8601 UTC** và nạp vào MongoDB dưới kiểu BSON `ISODate`.
- **`8` đơn `delivered` thiếu `order_delivered_customer_date`** (tổng giá trị `1.378,92 BRL`): vẫn được **giữ lại trong tổng doanh thu** (`15.419.773,75 BRL`), chỉ loại khỏi mẫu số khi tính tỷ lệ giao trễ (còn `96.470` đơn có đủ ngày giao).
- **Quy ước giao trễ theo ngày dương lịch (`6,77%`):** Vì `order_estimated_delivery_date` trong dữ liệu Olist luôn mặc định giờ `00:00:00`, bài toán so sánh theo ngày (`delivered_date > estimated_date`) cho kết quả **`6.534 / 96.470 = 6,77%`**. Nếu so sánh cả giờ phút giây, `1.292` đơn giao đúng ngày hẹn (sau `00:00`) bị tính nhầm là trễ, đẩy tỷ lệ lên `8,11%` (`7.826 / 96.470`).

---

## Mục 2. Thiết kế NoSQL & Tối ưu MongoDB

Thực hiện bởi [`import_and_index.py`](./DT01_Olist_MongoDB/scripts/import_and_index.py) và [`01_indexes_and_explain.js`](./DT01_Olist_MongoDB/queries/01_indexes_and_explain.js).

### 2.1. Lược đồ Hybrid Document (Nhúng + Tham chiếu)

```mermaid
erDiagram
    ORDERS ||--o{ ORDER_ITEMS_EMBEDDED : "nhúng mảng order_items[]"
    ORDERS ||--o{ ORDER_PAYMENTS_EMBEDDED : "nhúng mảng order_payments[]"
    ORDERS ||--o{ ORDER_REVIEWS_EMBEDDED : "nhúng mảng order_reviews[]"
    ORDERS }o--|| CUSTOMERS : "tham chiếu customer_id -> _id"
    ORDER_ITEMS_EMBEDDED }o--|| PRODUCTS : "tham chiếu product_id -> _id"
    ORDER_ITEMS_EMBEDDED }o--|| SELLERS : "tham chiếu seller_id -> _id"
    CUSTOMERS }o--|| GEOLOCATION : "zip_code_prefix -> _id"
    SELLERS }o--|| GEOLOCATION : "zip_code_prefix -> _id"
```

| Collection | Số document | Dung lượng | Kiểu thiết kế | Lý do thiết kế |
| :--- | ---: | ---: | :--- | :--- |
| `orders` | `99.441` | `114,79 MB` | **Gốc + Nhúng** | Nhúng `order_items[]`, `order_payments[]`, `order_reviews[]` (TB `1.210 byte/doc`, rất xa ngưỡng `16 MB`) → 1 lần đọc lấy trọn thông tin đơn hàng |
| `customers` | `99.441` | `20,37 MB` | **Tham chiếu** | Tách thông tin địa lý khách hàng, nối bằng `$lookup` khi thống kê theo bang/thành phố |
| `products` | `32.951` | `10,23 MB` | **Tham chiếu** | Danh mục sản phẩm dùng chung cho nhiều đơn, tránh trùng lặp khi cập nhật thuộc tính |
| `sellers` | `3.095` | `0,45 MB` | **Tham chiếu** | Quản lý nhà bán độc lập theo `seller_id` |
| `geolocation` | `19.011` | `2,81 MB` | **Tham chiếu** | Bảng tra cứu tọa độ theo `zip_code_prefix` |

Xem mẫu document thực tế tại [`data_json/sample_documents.json`](./DT01_Olist_MongoDB/data_json/sample_documents.json).

### 2.2. Compound Index & Đối chiếu `explain("executionStats")`: `COLLSCAN` vs. `IXSCAN`

Đo trung bình `5` lần chạy trước và sau khi tạo Compound / Multikey Index theo quy tắc **ESR (Equality → Sort → Range)** ([`explain_collscan_vs_ixscan.csv`](./DT01_Olist_MongoDB/outputs/results/explain_collscan_vs_ixscan.csv)):

| Truy vấn | Compound / Multikey Index | Trước (`COLLSCAN`) | Sau (`IXSCAN`) | Giảm docs quét | Tăng tốc |
| :--- | :--- | :--- | :--- | :---: | :---: |
| `Q1_Status_DateSort` (Đơn `delivered` nửa đầu 2018, sắp theo ngày) | `(order_status, order_purchase_timestamp)` | `99.441` docs · `210,00 ms` · có in-memory `SORT` | `40.273` docs · `131,60 ms` · bỏ `SORT` | `-59,50%` | **1,60×** |
| `Q2_Late_Delivery_2018` (Đơn giao trễ năm 2018) | `(order_status, is_late_delivery, order_purchase_timestamp)` | `99.441` docs · `128,20 ms` · có in-memory `SORT` | `4.078` docs · `14,00 ms` · bỏ `SORT` | `-95,90%` | **9,16×** |
| `Q3_Item_Product_Multikey` (Đơn chứa sản phẩm bán chạy nhất) | `(order_items.product_id, order_status)` | `99.441` docs · `165,40 ms` | `425` docs · `4,40 ms` | `-99,57%` | **37,59×** |
| `Q4_Customer_State_City` (Khách hàng tại `SP` – `sao paulo`) | `(customer_state, customer_city)` | `99.441` docs · `86,00 ms` | `15.540` docs · `32,80 ms` | `-84,37%` | **2,62×** |

![So sánh hiệu năng COLLSCAN vs IXSCAN](./DT01_Olist_MongoDB/outputs/figures/fig01_collscan_vs_ixscan.png)

---

## Mục 3. Xử lý & Phân tích Big Data (Aggregation & MapReduce RFM)

Thực hiện bởi [`run_analytics_rfm.py`](./DT01_Olist_MongoDB/scripts/run_analytics_rfm.py), [`02_aggregation_pipelines.js`](./DT01_Olist_MongoDB/queries/02_aggregation_pipelines.js) và [`03_mapreduce_rfm.js`](./DT01_Olist_MongoDB/queries/03_mapreduce_rfm.js).

### 3.1. Aggregation Pipeline (`$match` → `$lookup` → `$unwind` → `$group`)
- **Doanh thu tổng (`delivered`):** `96.478` đơn · `93.358` khách hàng · **`15.419.773,75 BRL`** (riêng `2017–2018`: **`15.373.120,01 BRL`**).
- **Theo bang (27 bang):** `SP` dẫn đầu **`5.769.703,15 BRL`** (`37,42%` doanh thu, trễ `4,49%`), tiếp theo `RJ` (`2.055.401,57 BRL`, trễ `12,11%`) và `MG` (`1.818.891,67 BRL`, trễ `4,57%`). Trong Top 12 bang, `CE` có tỷ lệ giao trễ cao nhất (**`13,76%`**).
- **Theo ngành hàng (74 ngành):** `#1 health_beauty` (**`1.412.089,53 BRL`**, `9.465` sản phẩm), `#2 watches_gifts` (`1.264.333,12 BRL`), `#3 bed_bath_table`.
- **Theo tháng (`2017-01` → `2018-08`):** Tỷ lệ giao trễ tổng thể **`6,77%`**, tăng mạnh vào đợt Black Friday `2017-11` (**`12,40%`**, doanh thu đỉnh `1.153.364,20 BRL`) và đạt đỉnh trễ tháng `2018-03` (**`18,96%`**); thấp nhất `2018-06` (`1,16%`) và `2017-01` (`2,93%`).
- **Thanh toán:** `credit_card` chiếm `74.586` giao dịch (`12.101.094,88 BRL`, trả góp TB `3,5` kỳ), `boleto` chiếm `19.191` giao dịch (`2.769.932,58 BRL`).

![Doanh thu và tỷ lệ giao trễ theo tháng](./DT01_Olist_MongoDB/outputs/figures/fig03_monthly_revenue_late_rate.png)
![Doanh thu và tỷ lệ giao trễ theo bang](./DT01_Olist_MongoDB/outputs/figures/fig04_state_revenue_late_rate.png)
![Top 15 ngành hàng theo doanh thu](./DT01_Olist_MongoDB/outputs/figures/fig05_top15_categories.png)

### 3.2. Benchmark MapReduce vs. Aggregation Pipeline (tính RFM trên `93.358` khách hàng)

Đo `5` lần liên tiếp trên cùng tập đơn `delivered` ([`rfm_benchmark.json`](./DT01_Olist_MongoDB/outputs/results/rfm_benchmark.json)):

| Tiêu chí | MapReduce (JavaScript) | Aggregation Pipeline (Native C++) |
| :--- | :---: | :---: |
| **Trung bình (5 lần chạy)** | `6,6098 s` | **`2,0230 s`** |
| **Trung vị** | `6,2182 s` | **`1,9194 s`** |
| **Nhanh nhất / Chậm nhất** | `5,7281 s` / `8,0095 s` | **`1,7755 s`** / **`2,5698 s`** |
| **Độ lệch chuẩn** | `0,8827` | **`0,3127`** |
| **Độ tăng tốc & Đối chiếu** | Ghi ra collection `rfm_mapreduce_out` | **Nhanh hơn `3,27×`** (`ΔF = 0`, `ΔM = 0,00`, `ΔR ≤ 0,01 ngày`) |

![So sánh tốc độ MapReduce vs Aggregation Pipeline](./DT01_Olist_MongoDB/outputs/figures/fig02_mapreduce_vs_aggregation.png)

### 3.3. Phân khúc khách hàng RFM (8 nhóm) & Khuyến nghị kinh doanh

Chấm điểm `R` và `M` theo 5 phân vị `qcut` (sắp xếp cố định theo `customer_unique_id` trước `rank(method="first")` để kết quả hoàn toàn tái lập); `F` chấm theo bậc nghiệp vụ (`1 → 1`, `2 → 3`, `3 → 4`, `≥ 4 → 5`) vì `97,00%` khách hàng chỉ mua 1 lần (`2.801` khách = `3,00%` mua lại). Nguồn: [`rfm_segment_summary.csv`](./DT01_Olist_MongoDB/outputs/results/rfm_segment_summary.csv).

| Phân khúc RFM | Khách hàng | % KH | Recency TB (ngày) | Freq TB | Chi tiêu TB (BRL) | Tổng doanh thu (BRL) | % DT | Gợi ý hành động |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :--- |
| **Hibernating / Lost** | `36.347` | `38,93%` | `395,46` | `1,00` | `161,81` | `5.881.480,97` | `38,14%` | Nhóm lớn nhất — gửi ưu đãi tái kích hoạt có chọn lọc |
| **High-Value New** | `14.413` | `15,44%` | `91,88` | `1,00` | `302,10` | `4.354.175,42` | `28,24%` | **Ưu tiên giữ chân số 1** (voucher đơn thứ 2, CSKH chủ động) |
| **Big Spenders (One-time)** | `6.911` | `7,40%` | `220,49` | `1,00` | `279,66` | `1.932.707,87` | `12,53%` | Gợi ý mua kèm theo ngành hàng giá trị cao |
| **Recent Customers** | `21.727` | `23,27%` | `90,32` | `1,00` | `72,90` | `1.583.995,91` | `10,27%` | Nuôi dưỡng mua lại qua email / thông báo khuyến mãi |
| **Potential / Promising** | `11.159` | `11,95%` | `220,45` | `1,00` | `71,98` | `803.226,12` | `5,21%` | Combo miễn phí vận chuyển để tăng giá trị giỏ hàng |
| **Champions** | `985` | `1,06%` | `88,87` | `2,18` | `372,46` | `366.874,34` | `2,38%` | Chi tiêu TB cao nhất — chương trình khách hàng thân thiết VIP |
| **At Risk (Repeat)** | `996` | `1,07%` | `381,91` | `2,08` | `293,87` | `292.694,83` | `1,90%` | Khách cũ có dấu hiệu rời bỏ — khảo sát chất lượng giao hàng |
| **Loyal Customers** | `820` | `0,88%` | `183,61` | `2,07` | `249,53` | `204.618,29` | `1,33%` | Giữ nhịp mua định kỳ & ưu đãi giới thiệu bạn bè |

![Phân khúc khách hàng RFM](./DT01_Olist_MongoDB/outputs/figures/fig06_rfm_segments.png)

---

## Mục 4. Tích hợp Python & Dashboard Looker Studio

- **Tự động hóa truy vấn & xuất dữ liệu sạch:** [`export_bi_and_charts.py`](./DT01_Olist_MongoDB/scripts/export_bi_and_charts.py) dùng `PyMongo + Pandas` xuất `6` biểu đồ `300 DPI` ([`outputs/figures/`](./DT01_Olist_MongoDB/outputs/figures)) và `4` tệp CSV sạch (không trùng lặp) tại [`outputs/bi_exports/`](./DT01_Olist_MongoDB/outputs/bi_exports):
  - `bi_looker_master.csv` (`110.197` dòng, UTF-8 không BOM — bảng dữ liệu chính nạp lên Looker Studio)
  - `bi_revenue_by_state.csv` (27 bang kèm tọa độ `state_lat`, `state_lng`)
  - `bi_customer_rfm_segments.csv` (`93.358` khách hàng kèm điểm R/F/M & phân khúc)
  - `bi_benchmark_summary.csv` (bảng tổng hợp hiệu năng Index & MapReduce vs. Aggregation)
- **Notebook tổng hợp:** [`olist_mongodb_analysis.ipynb`](./DT01_Olist_MongoDB/notebooks/olist_mongodb_analysis.ipynb) đã chạy hoàn chỉnh `5/5` cell, lưu sẵn bảng số liệu và biểu đồ.
- **Dashboard Looker Studio tương tác:** [https://datastudio.google.com/reporting/0f5f7f81-8546-4c67-82bf-870c1e86681f/page/QZlFG](https://datastudio.google.com/reporting/0f5f7f81-8546-4c67-82bf-870c1e86681f/page/QZlFG) *(quyền Công khai — Người xem)*:
  - **5 bộ lọc thả xuống:** `year`, `region`, `customer_state`, `category_en` (`Đơn hàng`) và `rfm_segment` (`Khách hàng`).
  - **4 thẻ KPI:** `15.419.773,75 BRL` | `96.478` đơn hàng | `93.358` khách hàng | `6,77%` tỷ lệ giao trễ.
  - **4 biểu đồ tương tác:** Xu hướng doanh thu & tỷ lệ giao trễ theo tháng (`2017–2018`), Top 12 bang Brazil theo doanh thu & tỷ lệ giao trễ, Top 10 ngành hàng theo doanh thu, Phân khúc khách hàng RFM (8 nhóm).
  - **Kiểm thử lọc tương tác:** Khi chọn `year = 2018` + `region = Southeast`, Dashboard cập nhật tức thời về `5.529.196,35 BRL` · `36.803` đơn · `35.956` khách · `6,95%` giao trễ (khớp `0,00` sai lệch với Pandas).

---

## Mục 5. Hướng dẫn cài đặt, Kịch bản Demo, Tối ưu & Bài học rút ra

### 5.1. Cài đặt & chạy lại pipeline từ đầu

1. Cài **MongoDB Community Server 8.0** (chạy dịch vụ tại `mongodb://localhost:27017`) và Python `>= 3.10`.
2. Cài thư viện phụ thuộc:
   ```powershell
   cd DT01_Olist_MongoDB
   pip install -r requirements.txt
   ```
3. Tải 9 tệp CSV từ [Kaggle Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) đặt vào `../olist-brazilian-ecommerce/data/`, sau đó chạy lần lượt 4 script:
   ```powershell
   python scripts/etl_prepare_json.py       # Mục 1: Làm sạch 9 CSV -> 5 NDJSON
   python scripts/import_and_index.py       # Mục 2: Nạp MongoDB, tạo Index & đo explain()
   python scripts/run_analytics_rfm.py      # Mục 3: Aggregation, MapReduce vs. Aggregation & RFM
   python scripts/export_bi_and_charts.py   # Mục 4: Xuất 4 CSV BI & vẽ 6 biểu đồ 300 DPI
   ```

### 5.2. Kịch bản Demo trực tiếp (~3–5 phút)

1. **MongoDB Compass:** Kết nối `mongodb://localhost:27017` → mở database `olist_bigdata_dt01` → trình chiếu 1 document nhúng trong `orders` và tab **Indexes**.
2. **MongoDB Shell (`mongosh`)** — chạy từ thư mục `DT01_Olist_MongoDB`:
   ```powershell
   mongosh --quiet queries/01_indexes_and_explain.js
   mongosh --quiet queries/02_aggregation_pipelines.js
   mongosh --quiet queries/03_mapreduce_rfm.js
   ```
   *(Hoặc chạy từng dòng một trong cửa sổ `mongosh` đang mở: `use olist_bigdata_dt01` → `show collections` → `db.orders.findOne()` → `load(".../queries/01_indexes_and_explain.js")`.)*
3. **Jupyter Notebook & Looker Studio:** Mở [`olist_mongodb_analysis.ipynb`](./DT01_Olist_MongoDB/notebooks/olist_mongodb_analysis.ipynb) và trình diễn lọc trực tiếp trên [Dashboard Looker Studio](https://datastudio.google.com/reporting/0f5f7f81-8546-4c67-82bf-870c1e86681f/page/QZlFG).

### 5.3. Thuyết minh tối ưu & Bài học rút ra

- **Các điểm tối ưu đã áp dụng:**
  - **Lược đồ nhúng:** 1 lần đọc `orders` lấy trọn đơn hàng + mặt hàng + thanh toán + đánh giá, bỏ được 3 phép join phức tạp.
  - **Compound Index theo quy tắc ESR:** Loại bỏ bước `SORT` trong RAM ở `Q1`/`Q2`, giảm tới `99,57%` số document phải quét (`Q3` đạt `37,59×`).
  - **Tối ưu Pipeline:** Đẩy `$match` lên đầu chuỗi trước `$lookup` và nối qua `foreignField: "_id"` (index mặc định).
  - **Chọn Aggregation thay MapReduce:** Aggregation chạy native nhanh hơn `3,27×`; MapReduce ghi kết quả ra collection (`replace`) để tránh giới hạn `16 MB` và chỉ dùng để đối chứng (vì đã bị đánh dấu deprecated từ MongoDB 5.0).
- **Bài học rút ra & Hướng phát triển:**
  - **Hiểu khóa thực thể:** `customer_id` thay đổi theo từng đơn, bắt buộc dùng `customer_unique_id` để tính đúng tần suất RFM.
  - **Thống nhất quy ước nghiệp vụ:** Rạch ròi giữa so sánh ngày (`6,77%`) và giờ phút (`8,11%`), tách riêng 8 đơn thiếu ngày giao khỏi mẫu số tỷ lệ trễ nhưng vẫn giữ trong doanh thu.
  - **Chuẩn hóa múi giờ & tính tái lập:** Gắn `tzinfo=timezone.utc` cho `datetime` PyMongo và sắp xếp cố định theo `customer_unique_id` trước `rank(method="first")` để kết quả nhất quán tuyệt đối.
  - **Hướng phát triển:** Triển khai **Replica Set / Sharding** khi mở rộng dữ liệu nhiều năm, kết nối trực tiếp BI vào nguồn dữ liệu động và xây dựng mô hình dự báo đơn giao trễ theo tuyến bang/ngành hàng.
