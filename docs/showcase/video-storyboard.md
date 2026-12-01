# Video storyboard

Planning document for a product video of the Supply Chain Control Tower. Scenes either reuse an existing capture
from `docs/assets/screenshots/` or are marked **TO RECORD**. A raw screen recording now exists: `docs/assets/videos/control-tower-walkthrough-1440.mp4` (63 s, 1440×900,
recorded 2026-12-01 with Playwright against the local app; no cursor is drawn, because the browser ran headless). It
covers scenes 2, 3, 4, 6, 7, 8 and 10 and can be cut into the edit below; `docs/assets/gifs/flows-map-rotate.gif` is
the 8 s map orbit. Scenes still marked **TO RECORD** need a cursor, hover tooltips or a terminal. Every recording uses the
local app on the embedded workshop dataset at 1440×900. Two rules apply to all footage:

- Do not show the Suppliers page tables, the supplier bar chart, the Data Manager Orders editor header, or the
  expected-format panel. One supplier in the dataset and one column header carry the workshop organiser's name, which
  must not appear on screen.
- Never call the topbar badges ("Live mode", "UTC 00:00", "All systems nominal") live status. They are static
  placeholders.

## Positioning line

A team-built planning cockpit that turns four retail tables into probabilistic demand forecasts, reorder points and
stockout costs.

## Audience

- Recruiters and engineers assessing full-stack data work (Python service layer, API, React visualisation).
- Supply-chain and operations students and practitioners curious about quantile forecasting.

## Three strongest selling points

1. **Forecasts as distributions.** Holt smoothing plus seasonal decomposition, with Monte Carlo P10–P90 bands from a
   fixed seed.
2. **From forecast to decision.** Safety stock, reorder point, ABC class and a recommendation for every store-level
   SKU, recomputed when lead time or service level changes.
3. **One service layer, two front ends.** A Streamlit prototype became a FastAPI + React app over SQLite, without
   rewriting the analysis code, and 41 pytest tests cover it.

## Opening hook (first 3 s)

Hard cut onto the forecast chart. The P10–P90 band fans out to the right as the cursor moves across the forecast
months. On-screen text: **"Not one number. A range you can plan with."**

## Scene list (long-form master)

| # | Shot | On-screen action | Caption | Voice-over | Camera move | Duration | Source |
|---|---|---|---|---|---|---|---|
| 1 | Forecast chart close-up | Cursor sweeps the forecast months; tooltip shows P10…P90 | "Not one number. A range you can plan with." | "Most dashboards forecast one number. This one forecasts a range." | Slow push-in on the band | 4 s | **TO RECORD** (still: `forecast-bands-monthly-1440.webp`) |
| 2 | Sign-in page | Click the Admin demo account, sign in | "Five demo roles, client-side only" | "We built it as a three-person school project, on an industry partner's forecasting workshops." | Static | 4 s | **TO RECORD** (still: `sign-in-demo-roles-1440.webp`) |
| 3 | Dashboard | KPI tiles load; switch Weekly → Monthly | "106K orders, 2019–2022" | "Four tables go in: catalogue, store SKUs, orders, stockouts." | Gentle scroll down | 6 s | **TO RECORD** (still: `dashboard-kpis-1440.webp`) |
| 4 | Forecast controls | Pick `10014552/Berlin`, set Monthly, horizon 12, click Run forecast | "Holt + seasonal + Monte Carlo" | "Holt smoothing tracks level and trend, a seasonal factor reshapes it, and 250 simulated futures give the quantiles." | Static, then zoom on chart | 10 s | **TO RECORD** |
| 5 | Forecast table | Scroll to the forecast rows showing P10–P90 values | "Seeded: same inputs, same answer" | "Results are seeded, so a forecast can be reproduced." | Scroll | 5 s | **TO RECORD** |
| 6 | Inventory overview | Change service level 95 % → 99 %; KPI tiles and charts update | "Service level in, reorder points out" | "Pick a lead time and a service level. Safety stock and reorder points follow." | Static | 8 s | **TO RECORD** (still: `inventory-abc-status-1440.webp`) |
| 7 | Recommendations table | Filter by ABC class A, then status "Below ROP" | "Every SKU gets a call" | "Each store-level SKU gets an ABC class and a recommendation." | Slow scroll | 8 s | **TO RECORD** (still: `inventory-recommendations-1440.webp`) |
| 8 | Stockouts | Switch Weekly → Monthly; hover the 2022 peak | "When shelves went empty" | "Stockout history shows when, where and for how long." | Push-in on peak | 7 s | **TO RECORD** (still: `stockouts-trend-impact-1440.webp`) |
| 9 | Revenue impact | Hover the top bar (`10095232/Berlin`) | "Estimated, not observed" | "A simple heuristic estimates the revenue those gaps cost." | Static | 6 s | **TO RECORD** (still: `stockouts-revenue-impact-1440.webp`) |
| 10 | Flows map | Set 2022 range, Load Lanes, click Tilt, hover an arc | "Supplier → store lanes in 3D" | "And the flows map shows where the volume moves." | Orbit via Tilt | 8 s | **TO RECORD** (still: `flows-map-2022-1440.webp`) |
| 11 | Data Manager (top panel only) | Click Reset to Embedded; show mode badge | "Bring your own TSVs" | "Upload new data, it is validated, stored in SQLite, and every page updates." | Static, cropped above the editor | 5 s | **TO RECORD** (still: `data-manager-import-1440.webp`) |
| 12 | Terminal + architecture | `pytest` output (41 passed) next to the README Mermaid diagram | "FastAPI · React · SQLite · 41 tests" | "Under the hood: a pandas service layer, FastAPI routes, a React front end." | Split screen | 6 s | **TO RECORD** |
| 13 | End card | Repo URL and team credits | "github.com/YoussefSah05/supply-chain-project" | "Built with Soufiane Sondali and Achraf Badali." | Fade | 4 s | **TO RECORD** |

Total: about 81 s of core footage. Extend to 2–3 min for the long-form cut below.

## Thumbnail concept

The forecast chart cropped to the last two years of history and the 12-month band. Bold overlay text: **"P10 → P90"**.
A small "FastAPI + React" tag sits in the corner, on the dark app background. Source frame:
`forecast-bands-monthly-1440.webp`.

## Vertical cut (30–45 s, 9:16)

Crop the centre column of each 1440×900 recording; the sidebar is not needed.

1. (0–3 s) Scene 1 hook, band close-up, caption "Not one number."
2. (3–10 s) Scene 4: Run forecast; the band appears.
3. (10–18 s) Scene 6: service level change; reorder points update.
4. (18–25 s) Scene 8: stockout peak.
5. (25–33 s) Scene 10: flows map tilt.
6. (33–40 s) End card: "Team school project · FastAPI + React · repo link".

## Long-form cut (2–3 min)

1. Hook (scene 1), 5 s.
2. Context, 20 s: the workshops, team of three, what the four input tables contain (scenes 2–3).
3. Forecasting deep dive, 45 s (scenes 4–5): explain Holt level/trend, the seasonal factor, Monte Carlo quantiles
   and why P10 clips at zero. State plainly that the repo has no backtest accuracy metric.
4. Inventory decisions, 35 s (scenes 6–7): formula overlay for safety stock and reorder point.
5. Stockouts and flows, 30 s (scenes 8–10).
6. Data and engineering, 25 s (scenes 11–12): SQLite as the single active dataset, a version-keyed cache, 41 tests,
   and Docker Compose. Mention that sign-in is a client-side demo.
7. Credits and repo, 10 s (scene 13).

## LinkedIn angles

1. **"Forecast ranges, not points."** A short post on why the project returns P10–P90 quantiles instead of a single
   forecast, with the forecast screenshot. Close with one honest limitation: lead time is approximated from order
   intervals because the data has no delivery dates.
2. **"From a Streamlit script to a FastAPI + React app, as a team of three."** A post about the refactor: pulling
   pandas logic into a reusable service layer, adding SQLite as one source of truth, and covering it with pytest.
   Credit Soufiane Sondali (SQLite integration, Inventory/Stockouts/Suppliers pages) and Achraf Badali (the original
   forecasting method).
