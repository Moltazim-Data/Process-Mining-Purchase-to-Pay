# Power BI – process KPI report

**Tables:** `data/case_table.csv` (one row per purchase order) and `data/event_log.csv` (one row per event), related by `case_id`.

```DAX
Cases              = COUNTROWS ( case_table )
Happy path %       = DIVIDE ( CALCULATE ( [Cases], case_table[happy_path] = TRUE () ), [Cases] )
First time right % = DIVIDE ( CALCULATE ( [Cases], case_table[rework] = FALSE () ), [Cases] )
Invoice block %    = DIVIDE ( CALCULATE ( [Cases], case_table[invoice_blocked] = TRUE () ), [Cases] )
Maverick %         = DIVIDE ( CALCULATE ( [Cases], case_table[maverick] = TRUE () ), [Cases] )
Median throughput  = MEDIAN ( case_table[throughput_days] )
Discount lost €    = SUM ( case_table[discount_missed_eur] )
```

| Page | Visuals |
|---|---|
| Overview | KPI cards (above) · trend per month · happy path % by department |
| Suppliers | invoice block % per supplier (bar, sorted) · discount lost € per supplier |
| Approvals | median `approval_hours` by amount band and month |
| Detail | table of open/blocked cases with supplier, amount, days waiting |
