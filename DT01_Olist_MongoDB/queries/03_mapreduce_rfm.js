// Chạy trực tiếp bằng: mongosh --quiet queries/03_mapreduce_rfm.js
// Tính RFM bằng MapReduce và đối chiếu tốc độ với Aggregation Pipeline ngay trong MongoDB Shell.

const olistDb = db.getSiblingDB("olist_bigdata_dt01");

const maxPurchase = olistDb.orders.aggregate([
  { $match: { order_status: "delivered" } },
  { $group: { _id: null, maxDt: { $max: "$order_purchase_timestamp" } } }
]).toArray()[0].maxDt;

const refDate = new Date(maxPurchase.getTime() + 86400000);
const refDateMs = refDate.getTime();

const mapRFM = function () {
  if (!this.customer_unique_id || !this.order_purchase_timestamp) return;
  emit(this.customer_unique_id, {
    last_ms: this.order_purchase_timestamp.getTime(),
    frequency: 1,
    monetary: this.order_total_value || 0
  });
};

const reduceRFM = function (key, values) {
  var max_ms = values[0].last_ms;
  var freq = 0;
  var mon = 0.0;
  for (var i = 0; i < values.length; i++) {
    if (values[i].last_ms > max_ms) max_ms = values[i].last_ms;
    freq += values[i].frequency;
    mon += values[i].monetary;
  }
  return { last_ms: max_ms, frequency: freq, monetary: mon };
};

const finalizeRFM = function (key, val) {
  var recency_days = Math.round(((refDateMs - val.last_ms) / 86400000.0) * 100) / 100;
  return {
    recency_days: recency_days,
    frequency: val.frequency,
    monetary: Math.round(val.monetary * 100) / 100
  };
};

const t1 = new Date();
olistDb.runCommand({
  mapReduce: "orders",
  map: mapRFM,
  reduce: reduceRFM,
  finalize: finalizeRFM,
  query: { order_status: "delivered" },
  scope: { refDateMs: refDateMs },
  out: { replace: "rfm_mapreduce_out" }
});
const mrSeconds = (new Date() - t1) / 1000.0;

const t2 = new Date();
olistDb.orders.aggregate([
  { $match: { order_status: "delivered" } },
  {
    $group: {
      _id: "$customer_unique_id",
      last_purchase: { $max: "$order_purchase_timestamp" },
      frequency: { $sum: 1 },
      monetary: { $sum: "$order_total_value" }
    }
  },
  {
    $project: {
      _id: 1,
      recency_days: {
        $round: [{ $divide: [{ $subtract: [refDate, "$last_purchase"] }, 86400000.0] }, 2]
      },
      frequency: 1,
      monetary: { $round: ["$monetary", 2] }
    }
  },
  { $out: "rfm_aggregation_out" }
], { allowDiskUse: true });
const aggSeconds = (new Date() - t2) / 1000.0;

printjson({
  snapshot_utc: refDate.toISOString(),
  mapreduce_docs: olistDb.rfm_mapreduce_out.countDocuments(),
  aggregation_docs: olistDb.rfm_aggregation_out.countDocuments(),
  mapreduce_seconds: mrSeconds,
  aggregation_seconds: aggSeconds,
  speedup_ratio: Math.round((mrSeconds / aggSeconds) * 100) / 100
});

print("=== 3 MẪU RFM TỪ rfm_mapreduce_out ===");
printjson(olistDb.rfm_mapreduce_out.find().limit(3).toArray());
