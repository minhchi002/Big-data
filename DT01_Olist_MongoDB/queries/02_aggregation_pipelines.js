// Chạy trực tiếp bằng: mongosh --quiet queries/02_aggregation_pipelines.js
// Các chuỗi Aggregation Pipeline ($match, $lookup, $unwind, $group) trên Olist.

const olistDb = db.getSiblingDB("olist_bigdata_dt01");

print("=== 1. TOP 10 BANG THEO DOANH THU & TỶ LỆ GIAO TRỄ ===");
const stateAgg = olistDb.orders.aggregate([
  { $match: { order_status: "delivered" } },
  {
    $lookup: {
      from: "customers",
      localField: "customer_id",
      foreignField: "_id",
      as: "customer"
    }
  },
  { $unwind: "$customer" },
  {
    $group: {
      _id: "$customer.customer_state",
      orders_count: { $sum: 1 },
      total_revenue: { $sum: "$order_total_value" },
      valid_dates: { $sum: { $cond: [{ $ne: ["$is_late_delivery", null] }, 1, 0] } },
      late_orders: { $sum: { $cond: [{ $eq: ["$is_late_delivery", true] }, 1, 0] } }
    }
  },
  {
    $project: {
      _id: 0,
      state: "$_id",
      orders_count: 1,
      total_revenue: { $round: ["$total_revenue", 2] },
      late_rate_pct: {
        $round: [
          { $multiply: [{ $divide: ["$late_orders", { $max: ["$valid_dates", 1] }] }, 100] },
          2
        ]
      }
    }
  },
  { $sort: { total_revenue: -1 } },
  { $limit: 10 }
]).toArray();
printjson(stateAgg);

print("=== 2. TOP 10 NGÀNH HÀNG THEO DOANH THU ===");
const categoryAgg = olistDb.orders.aggregate([
  { $match: { order_status: "delivered" } },
  { $unwind: "$order_items" },
  {
    $lookup: {
      from: "products",
      localField: "order_items.product_id",
      foreignField: "_id",
      as: "product"
    }
  },
  { $unwind: "$product" },
  {
    $group: {
      _id: "$product.product_category_name_english",
      items_sold: { $sum: 1 },
      total_revenue: { $sum: "$order_items.item_total" }
    }
  },
  {
    $project: {
      _id: 0,
      category_en: "$_id",
      items_sold: 1,
      total_revenue: { $round: ["$total_revenue", 2] }
    }
  },
  { $sort: { total_revenue: -1 } },
  { $limit: 10 }
]).toArray();
printjson(categoryAgg);

print("=== 3. XU HƯỚNG DOANH THU & TỶ LỆ GIAO TRỄ THEO THÁNG (2017-2018) ===");
const monthlyAgg = olistDb.orders.aggregate([
  {
    $match: {
      order_status: "delivered",
      order_purchase_timestamp: { $gte: ISODate("2017-01-01T00:00:00Z") }
    }
  },
  {
    $group: {
      _id: { $dateToString: { format: "%Y-%m", date: "$order_purchase_timestamp" } },
      orders_count: { $sum: 1 },
      valid_dates: {
        $sum: {
          $cond: [
            {
              $and: [
                { $ne: ["$order_delivered_customer_date", null] },
                { $ne: ["$order_estimated_delivery_date", null] }
              ]
            },
            1,
            0
          ]
        }
      },
      late_orders: {
        $sum: {
          $cond: [
            {
              $and: [
                { $ne: ["$order_delivered_customer_date", null] },
                { $ne: ["$order_estimated_delivery_date", null] },
                {
                  $gt: [
                    { $dateTrunc: { date: "$order_delivered_customer_date", unit: "day" } },
                    { $dateTrunc: { date: "$order_estimated_delivery_date", unit: "day" } }
                  ]
                }
              ]
            },
            1,
            0
          ]
        }
      },
      total_revenue: { $sum: "$order_total_value" }
    }
  },
  {
    $project: {
      _id: 0,
      year_month: "$_id",
      orders_count: 1,
      valid_dates: 1,
      late_orders: 1,
      late_rate_pct: {
        $round: [{ $multiply: [{ $divide: ["$late_orders", { $max: ["$valid_dates", 1] }] }, 100] }, 2]
      },
      total_revenue: { $round: ["$total_revenue", 2] }
    }
  },
  { $sort: { year_month: 1 } }
]).toArray();
printjson(monthlyAgg);
