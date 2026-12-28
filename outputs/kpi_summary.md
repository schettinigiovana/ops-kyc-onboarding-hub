# KPI summary (as of 2026-12-15, fictitious data)

## 01_onboarding_sla

| segment      |   requests |   decided |   pending_documents |   first_time_right_pct |   avg_tat_hours |   within_sla_pct |
|:-------------|-----------:|----------:|--------------------:|-----------------------:|----------------:|-----------------:|
| BR_CORPORATE |         45 |        35 |                  10 |                   77.8 |            41.1 |             80   |
| OFFSHORE_US  |         40 |        25 |                  15 |                   62.5 |           108.2 |             72   |
| SUPPLIER_KYS |         35 |        31 |                   4 |                   88.6 |            45.9 |             93.5 |

## 02_risk_and_decisions

| risk_rating   |   entities |   approved |   enhanced_review |   pending |   rejected |
|:--------------|-----------:|-----------:|------------------:|----------:|-----------:|
| PROHIBITED    |          1 |          0 |                 0 |         0 |          1 |
| HIGH          |          6 |          0 |                 3 |         3 |          0 |
| MEDIUM        |         35 |         21 |                 0 |        14 |          0 |
| LOW           |         78 |         66 |                 0 |        12 |          0 |

## 03_screening_hits

| list_name   | strength   |   hits |   entities_affected |   hit_rate_pct |
|:------------|:-----------|-------:|--------------------:|---------------:|
| INTERNAL    | STRONG     |      1 |                   1 |           0.28 |
| PEP         | STRONG     |      3 |                   3 |           0.84 |
| SANCTIONS   | POTENTIAL  |      1 |                   1 |           0.28 |
| SANCTIONS   | STRONG     |      1 |                   1 |           0.28 |

## 04_pldft_indicators

| rule                    |   alerts |   cases |   reported_to_coaf |   closed_no_suspicion |   open |   conversion_pct |   avg_analysis_days |
|:------------------------|---------:|--------:|-------------------:|----------------------:|-------:|-----------------:|--------------------:|
| R03_PASS_THROUGH        |       16 |      16 |                  7 |                     7 |      2 |             50   |                26.4 |
| R01_CASH_50K            |        9 |       9 |                  9 |                     0 |      0 |            100   |                 0   |
| R02_SPLIT_CASH          |        7 |       7 |                  4 |                     2 |      1 |             66.7 |                21.5 |
| R04_INCOMPATIBLE_VOLUME |        5 |       5 |                  1 |                     2 |      2 |             33.3 |                20.3 |
| R05_HIGH_RISK_COUNTRY   |        2 |       2 |                  1 |                     1 |      0 |             50   |                17.5 |

## 05_deadline_compliance

| flow   |   cases |   concluded |   within_deadline_pct |   reports |   reported_by_next_bday_pct |
|:-------|--------:|------------:|----------------------:|----------:|----------------------------:|
| COE    |       9 |           9 |                  88.9 |         9 |                        88.9 |
| COS    |      29 |          24 |                 100   |        12 |                        91.7 |

## 06_open_backlog_aging

| bucket               |   open_cases |   amount_under_review |   max_priority |
|:---------------------|-------------:|----------------------:|---------------:|
| 2. Due in 0-10 days  |            1 |       91819.4         |             31 |
| 3. Due in 11-25 days |            1 |      293703           |             35 |
| 4. Due in 26+ days   |            3 |           1.64506e+07 |             50 |
