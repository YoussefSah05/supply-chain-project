# Use cases

Four workflows a retail supply-chain planner can run in the Supply Chain Control Tower. Every screenshot is a
capture of the real application, run locally at 1440×900 on the embedded workshop dataset (open data). The data
covers three stores (Paris, Berlin and Milan), seven suppliers, 639 SKUs and order lines from 2019-02-25 to
2022-12-31. Numbers quoted below are what the app computed on that dataset; they are not business results.

- [1. Read the state of the business](#1-read-the-state-of-the-business)
- [2. Forecast demand for one SKU with uncertainty bands](#2-forecast-demand-for-one-sku-with-uncertainty-bands)
- [3. Decide what to reorder](#3-decide-what-to-reorder)
- [4. Find stockouts that cost revenue](#4-find-stockouts-that-cost-revenue)
- [5. Load a new dataset](#5-load-a-new-dataset)

---

## 1. Read the state of the business

**Who:** a planner or manager opening the app at the start of a review.

1. Sign in with a demo account. The sign-in page lists five roles, and each role sees a different set of pages.
2. The Dashboard shows total revenue, units sold, distinct orders, and the SKU and item counts, above a weekly or
   monthly revenue and units chart.
3. Use the flows map to see which supplier→store lanes carried the most volume over a chosen date range.

![Sign-in page with an email and password form and the five demo accounts](../assets/screenshots/sign-in-demo-roles-1440.webp)

*Sign-in page. The demo accounts and roles exist only in the browser (localStorage). The README's
[security note](../../README.md#security-note) explains why this is a UI demo and not access control.*

![Dashboard with four KPI tiles and a weekly revenue and units line chart](../assets/screenshots/dashboard-kpis-1440.webp)

*Dashboard on the full dataset: 19.76M revenue, 602K units, 106K orders, 639 SKUs / 213 items. The weekly series
runs from 2019-02-25 to 2022-12-26.*

![Flows map with arcs from supplier locations to the Paris, Berlin and Milan stores](../assets/screenshots/flows-map-2022-1440.webp)

*Flows map for 2022-01-01 to 2022-12-31: 3 stores, 7 suppliers, 21 lanes. Arc width scales with delivered
quantity. Purple columns are stock on order at suppliers; green columns are stock on hand at stores. Rendered
headless with SwiftShader WebGL.*

## 2. Forecast demand for one SKU with uncertainty bands

**Who:** a planner preparing a replenishment decision for a specific item and store.

1. Open **Forecast** and pick a SKU from the list, or type one. Each SKU is an item in a store, for example
   `10014552/Berlin`.
2. Choose weekly or monthly buckets, the horizon, the number of Monte Carlo samples and the seed. Keep
   **Seasonal** on to use the multiplicative seasonal decomposition.
3. Click **Run forecast**. The chart shows recorded demand followed by P10, P25, median, P75 and P90 lines, and the
   table below lists every value.

![Forecast chart for SKU 10014552/Berlin with monthly history and a 12-month band](../assets/screenshots/forecast-bands-monthly-1440.webp)

*Monthly buckets, horizon 12, 250 samples, seed 42, seasonal on. The band widens with the horizon because the
sampling standard deviation grows with √h. P10 reaches zero because negative demand samples are clipped.*

**What it shows:** a forecast as a distribution. A planner can size stock against P75 or P90 for a high service level
instead of the mean. Fixing the seed makes the run reproducible.

## 3. Decide what to reorder

**Who:** an inventory planner deciding which store-level SKUs need a purchase order.

1. Open **Inventory**. Set the supplier lead time (days) and the target service level (90, 95 or 99 %).
2. The KPI tiles and charts summarise stock value, ABC classes and stock status.
3. The **Urgent actions** table and the filterable **Inventory recommendations** table list, for each SKU, the
   current stock, safety stock, reorder point, status, ABC class and a recommendation.

![Inventory page with KPI tiles, an ABC donut and a stock-status pie](../assets/screenshots/inventory-abc-status-1440.webp)

*Lead time 7 days, service level 95 %. ABC classes use cumulative revenue (A up to 80 %, B up to 95 %, C the rest).
Stock status comes from days of inventory.*

![Inventory recommendations table with safety stock, reorder point, status, ABC class and recommendation](../assets/screenshots/inventory-recommendations-1440.webp)

*Each row compares current stock with the reorder point. Reorder point = average daily demand × lead time + safety
stock, and safety stock = z × √(lead time in weeks) × the weekly forecast error.*

## 4. Find stockouts that cost revenue

**Who:** a planner or category manager looking for recurring availability problems.

1. Open **Stockouts** and choose weekly or monthly aggregation.
2. Read the KPI tiles (stockout days, SKUs affected, average and maximum duration, events, estimated lost revenue)
   and the trend of stockout days over time.
3. Use **Top stockout SKUs** and **Revenue impact** to see which store-level SKUs to fix first.

![Stockout page with KPI tiles and a weekly stockout trend chart](../assets/screenshots/stockouts-trend-impact-1440.webp)

*On this dataset: 8 SKUs affected, 11 stockout events, average duration 93.7 days, maximum 158 days.*

![Top stockout SKUs table next to a revenue impact bar chart and a details table](../assets/screenshots/stockouts-revenue-impact-1440.webp)

*Estimated lost revenue = stockout days × the SKU's average daily revenue on days without a stockout. This is a
heuristic estimate, not observed lost sales.*

## 5. Load a new dataset

**Who:** an analyst who wants to run the same analysis on another export with the same schema.

1. Open **Data Manager** (admin and manager roles).
2. Upload a CSV or TSV to replace one table, or call `POST /api/data/upload` with all four files. Required columns are
   checked first, and a file with missing columns is rejected with the list of what is missing.
3. Edit, add or remove rows in the table editor and save. Every page then reads the new active dataset from SQLite.
4. **Reset to Embedded** restores the bundled workshop data.

![Data Manager with the upload panel, table tabs and editor controls](../assets/screenshots/data-manager-import-1440.webp)

*Data Manager in embedded mode. This capture is cropped to the top 485 px of the 1440×900 viewport to show the upload
panel and table controls.*
