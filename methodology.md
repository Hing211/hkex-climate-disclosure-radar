# Methodology — HKEX Climate Disclosure Radar

> Version: 1.0 (2026-12-15)
> Status: public release — two complete case studies (China Resources Land and MTR), 24 verified score rows.
> This methodology records the research design used for the FY2025 baseline. Future updates should record rubric changes and new cases.

---

## 1. Research question

**How prepared are HSCLI constituents for their first mandatory climate-related disclosures under HKEX ESG Code Part D, and where are the main disclosure gaps?**

Sub-questions:

1. Which Part D components are most/least disclosed (Governance, Strategy, Risk management, Metrics & targets)?
2. Do patterns differ by sector (e.g., financials, property, utilities, industrials, technology)?
3. What changes between the FY2025 baseline and the first mandatory FY2026 reports?

## 2. Why this is relevant now

- For financial years commencing on or after **1 January 2025**, all listed issuers must disclose Scope 1 and Scope 2 GHG emissions on a mandatory basis. All Main Board issuers must report on Part D climate requirements on a **comply-or-explain** basis; GEM issuers are encouraged to do so.
- For financial years commencing on or after **1 January 2026**, all HSCLI constituents must report on the Part D climate requirements on a **mandatory** basis.
- The HKSAR Government's roadmap aims for large publicly accountable entities to adopt the ISSB Standards no later than 2028. HKEX is expected to consult in 2027 on mandating sustainability reporting against the Hong Kong Standards, with a possible effective date of 1 January 2028.
- Therefore, 2027 is the first year in which many large Hong Kong-listed companies publish their first mandatory climate disclosures. A rigorous baseline and first-year assessment is timely and useful.

## 3. Scope and sample

### 3.1 Population

HSCLI constituents. Use the latest official constituent list from Hang Seng Indexes and record the list date. Because constituent membership changes, use the list applicable to the reporting year and note the date accessed.

### 3.2 Sample

- v0.1 (MVP): 3–5 companies, at least 2–3 sectors.
- v1: 8–10 companies, at least 3 sectors (backup: 5 companies if time is tight).
- Prefer companies with December year-ends (reports usually published March–June) for comparability; note non-December year-ends.
- Select a mix of expected leaders and laggards **before** scoring (avoid selecting only companies whose reports you like).
- Sector coverage should include at least: financials, property/construction, utilities/energy, industrials/transport, technology/consumer.

### 3.3 Unit of analysis

Company-year. For FY2025 baseline, use the most recent report covering FY2025. For FY2026, use the first report covering FY2026. If a company publishes a separate climate report, include it as part of the assessment; record this.

### 3.4 What counts as "disclosure"

Information in the ESG report, annual report, or a clearly linked separate climate/sustainability report published for the same reporting period. General website statements or marketing material are excluded unless they are part of the report. Record the document(s) reviewed.

## 4. Rubric design

The 12 criteria are derived from HKEX ESG Code Part D (see `rubric.csv`). They cover:

- Governance: oversight body and information flow; board skills, strategy, targets and remuneration; management's role and controls.
- Strategy: risks/opportunities and time horizons; business model, value chain, response and transition plan; financial effects and resilience/scenario analysis.
- Risk management: processes for identifying, assessing, prioritising and monitoring risks and opportunities; integration into overall risk management.
- Metrics and targets: Scope 1 & 2 with methodology; Scope 3; exposure/capital/internal carbon price; targets and progress.

**Why three criteria for governance, three for strategy, two for risk management and four for metrics?** The weights reflect the number of distinct disclosure requirements and the amount of quantitative detail in Part D. They are a research choice, not a regulatory weighting. Alternative weightings should be tested in sensitivity analysis if used for ranking.

### 4.1 Scoring scale

Each criterion is scored 0–3 based on the completeness and specificity of disclosure. Anchors are in `rubric.md`.

- **0** = no disclosure of the required element.
- **1** = mentioned, mostly generic, few required elements.
- **2** = some company-specific content, but material gaps.
- **3** = most/all required elements, specific and verifiable, linked to strategy/performance; minor gaps allowed.

**Important:** a score of 3 is "strong disclosure" not "perfect". The rubric is about disclosure, not performance. A company may disclose poor performance well; it can score 3 on disclosure and still have a high emissions profile.

### 4.2 Required elements and reliefs

Part D includes implementation reliefs (e.g., reasonable information relief and capabilities relief) and notes allowing qualitative disclosure or negative statements in some circumstances. When scoring:

- Check whether the company explains why it cannot provide certain information and whether the explanation is consistent with the relief.
- Do not automatically penalise a company for using a relief; assess the clarity and completeness of the explanation. Record the relief in `notes`.
- Negative statements (e.g., "we do not use an internal carbon price") can satisfy a requirement if they are clear and specific. Note the requirement in the relevant criterion; do not score it 0 merely because the answer is negative.

### 4.3 Materiality and commercial sensitivity

Part D focuses on climate risks/opportunities that could reasonably be expected to affect cash flows, access to finance or cost of capital. Companies may omit commercially sensitive opportunity information in limited circumstances. Record any such statements and assess whether the disclosure is adequate.

## 5. Data collection procedure

1. **Document retrieval**
   - Find the latest ESG/sustainability report and annual report on HKEXnews and the company's investor relations site.
   - Record title, URL, publication date, reporting period, page count, language(s).
   - Save the PDF or a stable link. Do not rely on a search-result snippet.
2. **Initial reading**
   - Read the table of contents and climate-related sections.
   - Search for keywords: climate, GHG, Scope 1, Scope 2, Scope 3, scenario, resilience, transition plan, target, board, remuneration, carbon price, TCFD, ISSB, HKEX.
3. **Evidence capture**
   - For each criterion, copy the exact quote into `evidence`; add page/section to `source_ref`.
   - If no evidence, record what you searched and why you believe it is absent.
4. **Scoring**
   - Score against the anchors; write a short rationale in `notes` if the score is not obvious.
5. **QA**
   - Run `python3 src/score.py` to validate.
   - Check 10% of rows randomly against the report.
   - Have a second reviewer independently score a 20% sample; compare and discuss.
   - Revise the rubric only after recording disagreements; bump the rubric version and re-score affected companies if needed.

## 6. Evidence quality and source hierarchy

1. **Primary regulatory/company source**: the report itself, annual report, HKEXnews filing.
2. **Company supplementary documents**: climate report, TCFD index, data tables, CDP response (if public).
3. **External sources**: regulator announcements, third-party assurance statements.
4. **Secondary commentary**: media, NGOs, analysts — can inform questions but not used as evidence of the company's own disclosure.

Quotes must be traceable. If a quote is translated by you, mark it "[translation]" and keep the original in notes.

## 7. AI use and human verification

### 7.1 Where AI is used

- Locating likely passages ("find where the report discusses board oversight of climate").
- Drafting code and tests.
- Checking consistency of notes.
- Suggesting counter-arguments and alternative interpretations.

### 7.2 Where AI is not used

- Deciding scores without human reading.
- Generating quotes, page numbers or company facts.
- Replacing the second reviewer.

### 7.3 Verification protocol

- Every extracted quote compared to the original page.
- Every number checked for unit and period.
- AI use logged in `ai_use_log.csv`.
- The final author is responsible for all scores and claims.

## 8. Analysis plan

### 8.1 Descriptive

- Company-level total and pillar scores; coverage.
- Distribution of scores by criterion (which criteria have the most 0s/1s?).
- Sector averages, with sample size caveats.

### 8.2 Comparative

- Identify top/bottom performers within the sample; look for patterns.
- Compare FY2025 baseline vs FY2026 first mandatory reports for companies present in both.
- Avoid causal claims from a small non-random sample.

### 8.3 Qualitative

- Read the evidence notes for recurring gaps and good practices.
- Illustrative quotes (short, cited) to explain a pattern.

### 8.4 Limitations

- Small, non-random sample; not generalisable to all HSCLI constituents.
- Rubric design and coder judgement.
- Document availability and timing (reports published at different dates).
- Language and translation.
- Regulatory changes during the project.

### 8.5 No composite "ESG score" claims

Do not present the score as an overall measure of a company's ESG quality. It is a disclosure completeness/specificity measure. If ranking, clearly label it and explain the rubric limitations.

## 9. Publication plan

- GitHub repo with README, rubric, methodology, data, code, outputs.
- One-page English executive summary + one-page Chinese summary.
- 2–3 charts (pillar scores; criterion-level gaps; sector comparison).
- LinkedIn post with one concrete finding and a link.
- Optional: send a short note to 2–3 ESG professionals for feedback before publishing.

## 10. Timeline

| Phase | Dates | Output |
|---|---|---|
| Design | Dec 2026 | Rubric v0.1, sample list |
| Pilot | Jan–Feb 2027 | 3–5 companies; 1-page memo; rubric v0.2 |
| Build | Mar–May 2027 | 8–10 companies; second review; charts |
| Publish | May 2027 | v1 repo + summary + LinkedIn |
| Update | Jun–Jul 2027 | FY2026 first mandatory season snapshot |

## 11. Version history

| Version | Date | Change |
|---|---|---|
| 0.1 | 2026-12-14 | Initial design; 12 criteria; no scores |
| | | |

## 12. References

See [sources.md](sources.md). Key sources:

- HKEX ESG Reporting Code (Appendix C2), Part D.
- HKEX FAQ 17.2 (updated April 2026) on implementation timeline and reliefs.
- HKEX "Linking the ISSB Standards and HKEX ESG Reporting Code" (September 2025).
- HKSAR Government, "Government launches roadmap on sustainability disclosure in Hong Kong" (10 December 2024).
- IFRS S2 Climate-related Disclosures.
