# Eval summary: all on the full corpus (dataset 2026-12-01.1, ablation none, model claude-sonnet-5-5)

224 graded, 0 skipped, 0 errors, of 224 items.

| Metric | Value |
|---|---|
| **Overall accuracy** | **91.5%** |
| Numeric accuracy (headline within 0.5% or rounding, and cited) | 100.0% |
| Qualitative pass (judge correct and grounded >= 4, and citations valid) | 36.7% |
| Qualitative judge means (correct / complete / grounded, 1-5) | 4.63 / 4.57 / 4.17 |
| Expected section cited (qualitative) | 96.7% |
| Refusal accuracy (should-refuse items; any figures stated are cited) | 100.0% |
| Refusal precision / recall | 100.0% / 100.0% |
| Citation valid (answers whose citations resolve and support them) | 90.9% |
| Citations that resolve | 100.0% |
| Latency p50 / p95 | 4.38 s / 15.12 s |
| Cost per query / total | $0.0126 / $2.8272 |

Numeric accuracy by template:

| Template | Accuracy |
|---|---|
| ev_to_revenue | 100.0% |
| fy_eps | 100.0% |
| fy_net_income | 100.0% |
| fy_revenue | 100.0% |
| operating_margin | 100.0% |
| q_revenue | 100.0% |
| revenue_cagr | 100.0% |
| revenue_growth | 100.0% |

## Failures (19)

- **qual-03-MSFT** (qualitative): judge correct 4, complete 5, grounded 4: Every gold key point is covered and correct: Consumer cloud +28% on revenue per user and subscriber growth, LinkedIn +11%, Dynamics 365 +18%, Copilot AI infrastructure driving cost of revenue, and the
  - Q: In its fiscal 2026 10-K MD&A, what product-level drivers does Microsoft give for its revenue and gross margin?
  - A: From the fiscal 2026 10-K MD&A (filed 2026-07-29): **Company-wide** - Revenue rose $50.1B, or 18%, driven by Microsoft Cloud growth [^1]. - Intelligent Cloud grew on Azure [^1]. Productivity and Business Processes grew on Microsoft 365 Commercial cloud [^1]. More Personal Computing fell on XBOX (formerly Gaming), partly offset by Search advertising growth [^1]. - Gross margin rose $31.6B, or 16%,
  - steps: resolve_company, search_filings, submit_answer, submit_answer
- **qual-05-AAPL** (qualitative): judge correct 5, complete 5, grounded 4: The answer matches all three gold key points: substantially all manufacturing is outsourced to partners in the named Asian countries, concentrated in a small number of partners often in single locatio
  - Q: What does Apple's 10-K say about its reliance on outsourcing partners for manufacturing?
  - A: Apple's 10-K risk factors describe heavy dependence on outsourcing partners: - **Dependence:** Apple depends on component and product manufacturing and logistics services from outsourcing partners, many outside the U.S. [^1] - **Scale and geography:** In the FY2024 10-K, substantially all manufacturing is done in whole or in part by partners located mainly in China mainland, India, Japan, South Ko
  - steps: resolve_company, search_filings, submit_answer
- **qual-06-AAPL** (qualitative): judge correct 5, complete 5, grounded 4: Every figure and percentage matches the gold key points and the passage: iPhone flat at $201,183M, Services +13% to $96,169M, Mac +2%, iPad -6%, Wearables -7%, and total +2% to $391,035M. The reasons
  - Q: How did Apple's net sales by product category change in fiscal 2024 compared with fiscal 2023?
  - A: Apple's total net sales rose 2% in fiscal 2024, to $391,035 million from $383,285 million [^1]. Services drove the increase [^1]. | Category | FY2024 ($M) | FY2023 ($M) | Change | |---|---|---|---| | iPhone | 201,183 | 200,583 | —% (relatively flat) [^1] | | Mac | 29,984 | 29,357 | +2% [^1] | | iPad | 26,694 | 28,300 | (6)% [^1] | | Wearables, Home and Accessories | 37,005 | 39,845 | (7)% [^1] | |
  - steps: resolve_company, search_filings, submit_answer, submit_answer
- **qual-07-JPM** (qualitative): judge correct 4, complete 5, grounded 3: The answer covers all four gold key points and matches the sources on them. The CTC Risk Committee sets policy and limits, subject to Board Risk Committee approval. Treasury and CIO calculate the prof
  - Q: How does JPMorgan Chase govern and measure its structural interest rate risk?
  - A: **Governance** - The CTC Risk Committee sets the interest rate risk policy and limits, which the Board Risk Committee approves. [^1] - Treasury and CIO, working with the lines of business, calculate the structural interest rate risk profile. They review it with senior management, including the CTC Risk Committee. [^1] - A dedicated risk function reports to the CTC CRO. It independently oversees as
  - steps: resolve_company, search_filings, submit_answer, submit_answer
- **qual-08-INTC** (qualitative): judge correct 5, complete 5, grounded 4: The answer matches all three gold key points: $18.4B total, down 17%; R&D decline driven by payroll cuts from the 2025 and 2024 Restructuring Plans; a further decline expected in 2026, citing the Alte
  - Q: What does Intel's 2025 10-K say about its R&D and MG&A expenses and why they changed?
  - A: Intel's 2025 10-K (filed 2026-01-23) reports the following. - **Combined R&D and MG&A:** Total R&D and MG&A expenses for 2025 were $18.4 billion, down 17% from 2024 [^1]. They were 34.8% of revenue in 2025, against 41.5% in 2024 [^1]. - **R&D:** R&D fell by $2.8 billion, or 17% [^1]. - Intel attributes the decline mainly to lower payroll-related spending after headcount reductions under the 2025 a
  - steps: resolve_company, search_filings, submit_answer, submit_answer
- **qual-11-QCOM** (qualitative): judge correct 4, complete 3, grounded 3: Sentences 3-14 match the cited passages. The answer covers the first two gold points: loss or reduced purchases hurting results, and vertical integration or competitors' chips. It omits the third gold
  - Q: What risks does Qualcomm's 10-K describe about depending on a small number of significant customers?
  - A: Qualcomm's 10-K lists customer concentration as a leading risk factor. The points below come from its two most recent annual filings. - **Concentrated revenue.** A significant portion of revenue comes from a small number of mobile handset customers and licensees, especially from sales of premium-tier handsets. A decline in those revenues, or changes in their timing, could hurt results [^1]. - **Sl
  - steps: resolve_company, search_filings, submit_answer, submit_answer
- **qual-12-TXN** (qualitative): judge correct 4, complete 3, grounded 2: Sentences 1, 2, 4-8 match the gold key points and passage [^1]. The answer covers the metric, the business-model element and all four advantages, including the manufacturing/technology one. Its main f
  - Q: What does Texas Instruments describe as the best measure of its progress, and what is its strategy built on?
  - A: **Best measure of progress:** TI says its objective, and "the best metric for owners to measure our progress," is the growth of free cash flow per share over the long term [^1]. **Strategy:** TI's strategy to maximize long-term free cash flow per share growth has three elements [^1]. The excerpt retrieved shows only the first element in full: 1. **A business model focused on analog and embedded pr
  - steps: resolve_company, search_filings, submit_answer, submit_answer
- **qual-15-ORCL** (qualitative): judge correct 5, complete 5, grounded 4: The figures match the gold points: cloud services $19,774M (+25%), license support +1%, cloud and on-premise license -12%, cloud and license total $44,464M (+8%), and total revenue $52.96B. The FY2023
  - Q: How did Oracle's revenue by offering change in fiscal 2024?
  - A: Oracle's total revenue was $52.96B in fiscal 2024, up from $49.95B in fiscal 2023 [^1][^2]. The filing excerpts I retrieved give the offering breakdown only for the cloud and license business, not for hardware or services. Figures below are in USD millions as reported [^3]. | Offering | FY2024 | FY2023 | Change | |---|---|---|---| | Cloud services | $19,774 [^3] | $15,881 [^3] | +25% [^3] | | Lice
  - steps: resolve_company, search_filings, search_filings, get_financials, submit_answer, submit_answer
- **qual-16-CRM** (qualitative): judge correct 5, complete 5, grounded 4: The answer covers all four gold key points accurately (single platform for workflows, apps and agents; no-code/low-code tools; Trust Layer guardrails; Hyperforce for local data governance and complian
  - Q: How does Salesforce's 10-K describe its Agentforce 360 Platform?
  - A: Salesforce's latest 10-K describes the Agentforce 360 Platform [^1] in these terms: - **Core positioning:** It is the AI-powered platform that unites Salesforce's offerings on "a single, intelligent platform for trusted enterprise execution." The offerings span sales, service, marketing, commerce, collaboration, data management, integration, analytics, IT service and industry verticals. [^1] - **S
  - steps: resolve_company, search_filings, submit_answer, submit_answer
- **qual-17-ADBE** (qualitative): judge correct 5, complete 5, grounded 4: The answer covers all three gold points: intensely competitive markets with competition expected to intensify, competitors ranging from large global firms to small specialized ones, and competitors de
  - Q: How does Adobe's 10-K describe the competitive risks it faces?
  - A: **Adobe's latest 10-K (filed Jan 2026) frames competition as a core risk.** The risk factor says Adobe participates in "rapidly evolving and intensely competitive markets" and that if it does not compete effectively, its "business and financial results could materially suffer." [^1] - **Who competes:** Adobe expects competition to keep intensifying. Competitors include large global companies and s
  - steps: resolve_company, search_filings, submit_answer
- **qual-18-NOW** (qualitative): judge correct 4, complete 4, grounded 4: The answer matches the gold points: the $336M rise, the headcount and regulated-markets drivers, the $85M data center increase, and subscription margin at 82% in both years. All of these are supported
  - Q: Why did ServiceNow's cost of subscription revenues rise in 2024, and what happened to its gross margin?
  - A: **Why cost of subscription revenues rose:** It rose by $336 million in 2024, a 21% increase [^1]. Management attributed this mainly to higher headcount and higher costs to support subscription growth, including support for customers in regulated markets [^1]. Two items drove it: - Personnel-related costs (including stock-based compensation and overhead) rose $230 million [^1]. - Software, maintena
  - steps: resolve_company, search_filings, compute, compute, submit_answer, submit_answer
- **qual-19-INTU** (qualitative): judge correct 5, complete 4, grounded 4: The answer matches the first two gold points: $7.2B at July 31, 2026, up $2.6B, driven by operations and partly offset by financing and investing. It omits the third point, that Intuit is assessing th
  - Q: What does Intuit's fiscal 2026 10-K say about its cash and investments?
  - A: Intuit's fiscal 2026 10-K (fiscal year ended July 31, 2026) says the following about cash and investments: - **Total liquidity:** Cash, cash equivalents, and investments totaled $7.2 billion at July 31, 2026 [^1]. That is $2.6 billion more than at July 31, 2025 [^1]. Management attributes the increase to cash from operations, partly offset by cash used in financing and investing activities [^1]. -
  - steps: resolve_company, get_financials, search_filings, submit_answer, submit_answer
- **qual-20-WDAY** (qualitative): judge correct 5, complete 5, grounded 4: The answer covers all three gold key points (unknown data provenance including copyrighted or confidential material, infringement claims, data poisoning and security vulnerabilities), and sentences 1-
  - Q: What risks does Workday's 10-K describe from using open source AI models?
  - A: Workday's latest 10-K (filed 2026-03-06) says its use of and investment in open source AI models and platforms create "distinct and significant risks" beyond licensing compliance [^1]: - **Unknown training data.** Open source models may be trained on data of unknown or uncertain provenance. That data could include copyrighted, proprietary, confidential or private information [^1]. - **Infringement
  - steps: resolve_company, search_filings, submit_answer
- **qual-21-ADSK** (qualitative): judge correct 5, complete 5, grounded 4: All gold key points are covered and the figures match: RPO of $6,938M vs $6,108M, current RPO of $4,457M, the shift from upfront multi-year billing to annual billing, and EBA fourth-quarter seasonalit
  - Q: What does Autodesk's fiscal 2025 10-K say about its remaining performance obligations and billing changes?
  - A: Autodesk's fiscal 2025 10-K (filed 2025-03-06) reports the following. **RPO at January 31, 2025 (in millions):** Total RPO was $6,938, against $6,108 a year earlier. It is made up of deferred revenue of $4,128 (prior year $4,264) and unbilled deferred revenue of $2,810 (prior year $1,844) [^1]. Current RPO was $4,457 (prior year $3,976) and non-current RPO was $2,481 (prior year $2,132) [^1]. **De
  - steps: resolve_company, search_filings, submit_answer, submit_answer
- **qual-22-BAC** (qualitative): judge correct 5, complete 5, grounded 4: The answer matches all four gold key points: net income up $489M to $6.1B, revenue up $2.3B to $24.1B with the same drivers, sales and trading up $2.1B in Equities and FICC, and noninterest expense up
  - Q: How did Bank of America's Global Markets segment perform in 2025?
  - A: Global Markets had a strong 2025, according to Bank of America's 2025 10-K. - Net income rose $489 million to $6.1 billion [^1]. Net DVA losses were $35 million, compared with $113 million in 2024 [^1]. Excluding net DVA, net income rose $430 million to $6.1 billion [^1]. - Revenue rose $2.3 billion to $24.1 billion [^1]. Management attributed this to higher sales and trading revenue, sales of cer
  - steps: resolve_company, search_filings, submit_answer, submit_answer
- **qual-26-MS** (qualitative): judge correct 5, complete 5, grounded 4: Sentence 1 matches the gold figures and is supported by passage 1. Sentence 3 is supported by passage 2, which shows $251.7 for 2024 and repeats $282.3 and $311.3. Sentence 2 says NNA fell in each of
  - Q: What were Morgan Stanley Wealth Management's net new assets in 2023, compared with prior years?
  - A: Morgan Stanley Wealth Management's net new assets, in $ billions, were $282.3 in 2023, $311.3 in 2022 and $437.7 in 2021 [^1]. Net new assets fell in each of those years. The 2024 10-K shows $251.7 for 2024 and repeats the 2023 and 2022 figures [^2].
  - steps: resolve_company, search_filings, submit_answer, submit_answer
- **qual-27-USB** (qualitative): judge correct 4, complete 5, grounded 3: The answer covers all three gold points: all assets, liabilities and off-balance sheet instruments under scenarios varying in direction, amount and speed; assumptions on loan and deposit volumes and p
  - Q: How does U.S. Bancorp's 10-Q describe its net interest income sensitivity analysis?
  - A: **How USB's 10-Q describes it (latest, filed 2026-11-05 for Q3 2026)** - **Scope:** The analysis covers all assets, liabilities and off-balance sheet instruments, including new business activity. It runs under scenarios that differ in direction, amount and speed of rate change, and in yield-curve shape. [^1] - **Assumptions:** Loan and deposit volumes and pricing come from quantitative analysis, h
  - steps: resolve_company, search_filings, submit_answer, submit_answer
- **qual-28-PNC** (qualitative): judge correct 3, complete 2, grounded 3: Sentences 1-13 match the cited passages, and the filing labels support the dates. The answer omits the regulatory-approval risk that appears in [^1], and it has nothing on competition or technological
  - Q: What risks does PNC's 10-K describe about growing through acquisitions?
  - A: PNC's most recent annual report (filed Feb 2026) says it grows partly by acquiring financial services businesses and businesses with valuable technologies or other assets. It says acquisitions carry risks both in the transactions themselves and in integrating the acquired businesses after closing [^1]. It adds that these risks come on top of those of the acquired business and may materially and ad
  - steps: resolve_company, search_filings, submit_answer, submit_answer
- **qual-30-MSFT** (qualitative): judge correct 5, complete 5, grounded 4: The answer matches all gold key points: the September 2026 announcement, the two segments (Agents and Infra, Devices and Consumer), and the composition of Agents and Infra. Sentences 2-10 are supporte
  - Q: How did Microsoft change its segment reporting in fiscal 2027?
  - A: Microsoft moved from three reportable segments to two beginning in fiscal 2027. - **Before:** Productivity and Business Processes, Intelligent Cloud, and More Personal Computing, as in the fiscal 2025 10-K. [^1] - **After:** Agents and Infra, and Devices and Consumer. [^2] - Agents and Infra brings together applications and agents, the multi-model system, and Azure infrastructure. [^2] - Devices a
  - steps: resolve_company, search_filings, submit_answer, submit_answer
