// Chạy trực tiếp bằng: mongosh --quiet queries/01_indexes_and_explain.js
// Kiểm tra danh sách Compound Index và chạy explain("executionStats") trên 4 truy vấn chuẩn.
// Muốn test lại trạng thái COLLSCAN thủ công trong mongosh, có thể chạy db.orders.dropIndexes() trước rồi tạo lại index.

const olistDb = db.getSiblingDB("olist_bigdata_dt01");

function collectStages(node, list) {
  if (!node || typeof node !== "object") return;
  if (node.stage) list.push(node.stage);
  if (node.inputStage) collectStages(node.inputStage, list);
  if (Array.isArray(node.inputStages)) {
    node.inputStages.forEach(s => collectStages(s, list));
  }
}

function summarizeExplain(label, exp) {
  const stats = exp.executionStats || {};
  const stages = [];
  collectStages(stats.executionStages, stages);
  printjson({
    query: label,
    stages: stages.join(" -> "),
    executionTimeMillis: stats.executionTimeMillis,
    totalDocsExamined: stats.totalDocsExamined,
    totalKeysExamined: stats.totalKeysExamined,
    nReturned: stats.nReturned
  });
}

print("=== INDEXES ON orders ===");
printjson(olistDb.orders.getIndexes().map(i => ({ name: i.name, key: i.key })));

print("=== INDEXES ON customers ===");
printjson(olistDb.customers.getIndexes().map(i => ({ name: i.name, key: i.key })));

const q1 = olistDb.orders.find({
  order_status: "delivered",
  order_purchase_timestamp: {
    $gte: ISODate("2018-01-01T00:00:00Z"),
    $lt: ISODate("2018-07-01T00:00:00Z")
  }
}).sort({ order_purchase_timestamp: -1 }).explain("executionStats");
summarizeExplain("Q1_Status_DateSort", q1);

const q2 = olistDb.orders.find({
  order_status: "delivered",
  is_late_delivery: true,
  order_purchase_timestamp: { $gte: ISODate("2018-01-01T00:00:00Z") }
}).sort({ order_purchase_timestamp: -1 }).explain("executionStats");
summarizeExplain("Q2_Late_Delivery_2018", q2);

const topProd = olistDb.orders.aggregate([
  { $match: { order_status: "delivered" } },
  { $unwind: "$order_items" },
  { $group: { _id: "$order_items.product_id", cnt: { $sum: 1 } } },
  { $sort: { cnt: -1 } },
  { $limit: 1 }
]).toArray()[0]._id;

const q3 = olistDb.orders.find({
  "order_items.product_id": topProd,
  order_status: "delivered"
}).explain("executionStats");
summarizeExplain("Q3_Item_Product_Multikey", q3);

const q4 = olistDb.customers.find({
  customer_state: "SP",
  customer_city: "sao paulo"
}).explain("executionStats");
summarizeExplain("Q4_Customer_State_City", q4);
