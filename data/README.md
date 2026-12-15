# Data

This folder contains the data behind [HKEX Climate Disclosure Radar](../README.md).

## `scores.csv`

**24 verified rows:** 2 companies × 12 criteria. Both companies were verified by the author on 2026-12-15.

| Company | Code | Sector | Total |
|---|---|---|---:|
| 華潤置地 | 1109 | 房地產 | 23/36 |
| 港鐵公司 | 0066 | 交通運輸 | 30/36 |

Columns:

| Column | Description |
|---|---|
| `company` | Company name as used in the report |
| `stock_code` | HKEX stock code |
| `sector` | Sector label |
| `fiscal_year` | Reporting year |
| `report_url` | Link to the report used for the assessment |
| `pillar` | `governance`, `strategy`, `risk_management` or `metrics_targets` |
| `criterion_id` | Rubric criterion (e.g., `GOV-1`, `MET-4`) |
| `score` | 0–3 researcher judgement |
| `evidence` | Quote or direct evidence from the report |
| `source_ref` | Page reference (PDF page and/or printed report page) |
| `reviewer` | Person who verified the score |
| `review_date` | Date of verification |
| `notes` | Score rationale, gaps and translation notes |

**Important:**

- Scores measure **disclosure completeness and specificity** against the project rubric, not climate performance and not legal compliance.
- The two companies have different ownership and sector profiles. Their scores are not a controlled ranking.
- MTR's report is in English; its evidence is translated into Chinese and the English originals appear in the case-study appendix. The MTR report is in both English and Chinese; the official Chinese version is linked in the sample data.
- Do not add fabricated rows or scores.

## `sample.csv`

Company-level metadata for the two cases: name, stock code, sector, HSCLI membership, report title, report year and report link.

The HSCLI membership was checked against the etnet constituent list dated 2026-12-14; readers should verify against the official Hang Seng Indexes factsheet before relying on it.

## Reproducing the summary

```bash
python3 src/score.py
```

This reads `data/scores.csv` and `rubric.csv`, validates them, and writes `outputs/summary.md`.
