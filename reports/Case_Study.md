# Case study: Purchase-to-Pay process mining

**Company (fictional):** Austrian manufacturing SME · **Data:** 2,000 purchase orders in 2025, 14,158 events, 12 activities, 5 departments, 25 suppliers.
**Question from the CFO:** *Why do purchases take so long, and why do we lose cash discounts (Skonto)?*

## 1. How the process really runs
![Process map](figures/process_map.png)

| KPI | Value |
|---|---|
| Process variants | 23 |
| Cases on the happy path | **60.6 %** |
| First time right (no rework) | 66.6 % |
| Median throughput (requisition → payment) | 20.8 days (P90: 29.9 days) |

![Variants](figures/variants.png)

## 2. Findings

| # | Finding | Evidence | Verdict |
|---|---|---|---|
| 1 | **Invoice blocks** are the main source of rework | 24.1 % of invoices fail the 3-way match; each block waits 4.9 days to be cleared and 6.2 days more until payment | 🔴 |
| 2 | **Three suppliers cause the price differences** | S13, S07, S21: 38–41 % of invoices blocked vs. 21.9 % for all other suppliers | 🔴 |
| 3 | **Missed cash discount** | assuming 2 % Skonto within 14 days: **€41,622 lost**, of which **€30,020 (72 %) on blocked invoices** | 🔴 |
| 4 | **Maverick buying** – goods ordered before a PO exists | 7.8 % of all cases, **16.3 % in Services**; all of them end in an invoice block | 🟡 |
| 5 | **Slow approvals for large orders and in August** | median approval 25.8 h (≤ €10k) vs. **72.2 h** (> €10k); August 90.8 h vs. 44.6 h in other months | 🟡 |
| 6 | Approval rejections and partial deliveries | 10.8 % rejected once, 8.7 % partial deliveries | 🟢 normal level |

![Bottlenecks](figures/bottlenecks.png)
![Throughput](figures/throughput.png)

## 3. Recommendations

| # | Action | Target | Expected effect |
|---|---|---|---|
| 1 | **Price agreements / catalogue** with S07, S13, S21; PO price taken from the contract | block rate of these suppliers → ≈ 22 % | ≈ 40 fewer blocked invoices per year (92 → ≈ 51) |
| 2 | **Tolerance rule + automated block worklist**: auto-clear price differences < 2 % (max. €50); daily list of open blocks to AP via Power Automate / Teams | clear blocks within 2 days | protects a large part of the **€30k** discount lost on blocked invoices |
| 3 | **Approval rules**: deputy approvers during holidays (August), mobile approval, reminder after 24 h | approval > €10k under 48 h | faster orders, fewer urgent maverick purchases |
| 4 | **Framework contracts for services** + simple "catch-all" requisition | maverick rate in Services < 5 % | fewer blocks, better spend control |
| 5 | **Monthly process KPI report** (Power BI): happy path %, block rate per supplier, discount captured | KPI owner per step | continuous improvement |

## 4. Method
1. Event log: case ID = purchase order, activity, timestamp, resource (+ case attributes: department, category, supplier, amount).
2. Variants and conformance against the defined happy path.
3. Directly-follows graph with frequency and **median waiting time** per transition → bottlenecks by **total waiting time**.
4. Root-cause analysis by supplier, amount band, month and category.
5. Financial impact: cash discount lost (assumption: 2 % / 14 days on all invoices).

**Limits:** synthetic data with planted patterns – the case shows the method, not real company results. Effects in section 3 are estimates to be validated in a pilot.
