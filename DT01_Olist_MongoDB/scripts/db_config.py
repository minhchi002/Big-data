"""Cấu hình đường dẫn dữ liệu, kết nối MongoDB và ánh xạ khu vực Brazil."""

from pathlib import Path
from pymongo import MongoClient
from pymongo.errors import PyMongoError

PROJECT_DIR = Path(__file__).resolve().parent.parent
WORKSPACE_DIR = PROJECT_DIR.parent

_DEFAULT_RAW = WORKSPACE_DIR / "olist-brazilian-ecommerce" / "data"
_FALLBACK_RAW = WORKSPACE_DIR / "olist-brazilian-ecommerce" / "brazilian-ecommerce"
RAW_DATA_DIR = _DEFAULT_RAW if _DEFAULT_RAW.exists() else _FALLBACK_RAW

DATA_JSON_DIR = PROJECT_DIR / "data_json"
OUTPUTS_DIR = PROJECT_DIR / "outputs"
RESULTS_DIR = OUTPUTS_DIR / "results"
BI_EXPORTS_DIR = OUTPUTS_DIR / "bi_exports"
FIGURES_DIR = OUTPUTS_DIR / "figures"

for _folder in (DATA_JSON_DIR, RESULTS_DIR, BI_EXPORTS_DIR, FIGURES_DIR):
    _folder.mkdir(parents=True, exist_ok=True)

MONGO_URI = "mongodb://localhost:27017"
MONGO_DB = "olist_bigdata_dt01"

BRAZIL_REGIONS = {
    "SP": "Southeast",
    "RJ": "Southeast",
    "MG": "Southeast",
    "ES": "Southeast",
    "PR": "South",
    "SC": "South",
    "RS": "South",
    "BA": "Northeast",
    "PE": "Northeast",
    "CE": "Northeast",
    "MA": "Northeast",
    "PB": "Northeast",
    "RN": "Northeast",
    "AL": "Northeast",
    "SE": "Northeast",
    "PI": "Northeast",
    "DF": "Center-West",
    "GO": "Center-West",
    "MT": "Center-West",
    "MS": "Center-West",
    "PA": "North",
    "AM": "North",
    "RO": "North",
    "TO": "North",
    "AC": "North",
    "AP": "North",
    "RR": "North",
}


def connect_db(timeout_ms: int = 5000):
    """Mở kết nối tới MongoDB local và trả về cặp (client, db)."""
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=timeout_ms)
    try:
        client.admin.command("ping")
    except PyMongoError as exc:
        raise RuntimeError(
            "Không kết nối được MongoDB tại mongodb://localhost:27017. "
            "Hãy kiểm tra dịch vụ MongoDB Server đang chạy trên localhost:27017.\n"
            f"Chi tiết: {exc}"
        ) from exc
    return client, client[MONGO_DB]
