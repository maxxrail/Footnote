# Eval summary: all on the full corpus (dataset 2026-12-01.1, ablation none, model claude-sonnet-5-5)

224 graded, 0 skipped, 0 errors, of 224 items.

| Metric | Value |
|---|---|
| **Overall accuracy** | **90.6%** |
| Numeric accuracy (headline within 0.5% or rounding, and cited) | 100.0% |
| Qualitative pass (judge correct and grounded >= 4, and citations valid) | 30.0% |
| Qualitative judge means (correct / complete / grounded, 1-5) | 4.5 / 4.57 / 3.93 |
| Expected section cited (qualitative) | 96.7% |
| Refusal accuracy (should-refuse items; any figures stated are cited) | 100.0% |
| Refusal precision / recall | 100.0% / 100.0% |
| Citation valid (answers whose citations resolve and support them) | 90.0% |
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

## Failures (21)

- **qual-03-MSFT** (qualitative): judge correct 4, complete 5, grounded 3: All four gold key points are covered accurately: Consumer cloud +28% on revenue per user and subscribers, LinkedIn +11%, Dynamics 365 +18%, Copilot AI infrastructure driving cost of revenue, and the s
  - Q: In its fiscal 2026 10-K MD&A, what product-level drivers does Microsoft give for its revenue and gross margin?
  - A: From the fiscal 2026 10-K MD&A (filed 2026-07-29): **Company-wide** - Revenue rose $50.1B, or 18%, driven by Microsoft Cloud growth [^1]. - Intelligent Cloud grew on Azure [^1]. Productivity and Business Processes grew on Microsoft 365 Commercial cloud [^1]. More Personal Computing fell on XBOX (formerly Gaming), partly offset by Search advertising growth [^1]. - Gross margin rose $31.6B, or 16%,
  - steps: resolve_company, search_filings, submit_answer, submit_answer
- **qual-04-MSFT** (qualitative): judge correct 4, complete 3, grounded 4: The risks the answer lists are accurate to the passages: AI-assisted social engineering, AI models and agents being manipulated or compromised, AI outpacing defenses, and misuse of AI products. It cov
  - Q: What AI-related cybersecurity risks does Microsoft describe in its latest 10-Q risk factors?
  - A: Microsoft's latest 10-Q in the corpus (filed 2026-10-28) describes these AI-related cybersecurity risks: - **AI-assisted attacks:** Threat actors use "social engineering and AI-assisted techniques" to induce employees, users, partners, suppliers or customers to disclose sensitive information or take actions that give access to data [^1]. - **Third-party exposure:** Third parties Microsoft uses "ma
  - steps: resolve_company, search_filings, search_filings, submit_answer
- **qual-05-AAPL** (qualitative): judge correct 4, complete 5, grounded 3: The answer covers all three gold points: substantially all manufacturing is outsourced, mainly in the named Asian countries; it is concentrated in a few partners, often in single locations; and this r
  - Q: What does Apple's 10-K say about its reliance on outsourcing partners for manufacturing?
  - A: Apple's 10-K risk factors describe heavy dependence on outsourcing partners: - **Dependence:** Apple depends on component and product manufacturing and logistics services from outsourcing partners, many outside the U.S. [^1] - **Scale and geography:** In the FY2024 10-K, substantially all manufacturing is done in whole or in part by partners located mainly in China mainland, India, Japan, South Ko
  - steps: resolve_company, search_filings, submit_answer
- **qual-07-JPM** (qualitative): judge correct 4, complete 5, grounded 3: The answer covers all four gold key points: banking-activity origin, Treasury and CIO calculating and reviewing the profile, CTC Risk Committee policy with Board Risk Committee approval, and the indep
  - Q: How does JPMorgan Chase govern and measure its structural interest rate risk?
  - A: **Governance** - The CTC Risk Committee sets the interest rate risk policy and limits, which the Board Risk Committee approves. [^1] - Treasury and CIO, working with the lines of business, calculate the structural interest rate risk profile. They review it with senior management, including the CTC Risk Committee. [^1] - A dedicated risk function reports to the CTC CRO. It independently oversees as
  - steps: resolve_company, search_filings, submit_answer, submit_answer
- **qual-08-INTC** (qualitative): judge correct 5, complete 5, grounded 4: Every fact matches the passage and the gold key points: $18.4B total, down 17%; payroll reductions under the 2025 and 2024 Restructuring Plans; a further expected decrease in 2026 with the Altera dive
  - Q: What does Intel's 2025 10-K say about its R&D and MG&A expenses and why they changed?
  - A: Intel's 2025 10-K (filed 2026-01-23) reports the following. - **Combined R&D and MG&A:** Total R&D and MG&A expenses for 2025 were $18.4 billion, down 17% from 2024 [^1]. They were 34.8% of revenue in 2025, against 41.5% in 2024 [^1]. - **R&D:** R&D fell by $2.8 billion, or 17% [^1]. - Intel attributes the decline mainly to lower payroll-related spending after headcount reductions under the 2025 a
  - steps: resolve_company, search_filings, submit_answer, submit_answer
- **qual-09-AMD** (qualitative): judge correct 5, complete 5, grounded 4: All three gold key points are covered accurately: the 2025 priority of accelerating Data Center growth, strong MI350X demand from hyperscalers, OEMs and ODMs, and the annual cadence of AI GPU launches
  - Q: What does AMD's fiscal 2025 MD&A say about its Data Center and AI GPU business?
  - A: **What AMD's FY2025 10-K MD&A says about Data Center and AI GPUs** - **Priority and demand:** Accelerating growth in Data Center was a 2025 priority. MD&A says demand for data center AI GPUs was strong, with large hyperscalers, OEMs and ODMs deploying Instinct MI350X Series GPUs [^1]. - **Roadmap:** AMD is moving to an annual cadence of Instinct GPU releases, starting with the MI350 Series in 2025
  - steps: resolve_company, search_filings, search_filings, submit_answer, submit_answer
- **qual-11-QCOM** (qualitative): judge correct 4, complete 3, grounded 3: Covered claims are accurate: loss or reduced purchases hurt results, vertical integration or competitors' chips, and concentrated handset customers. The answer omits the third gold key point, that eng
  - Q: What risks does Qualcomm's 10-K describe about depending on a small number of significant customers?
  - A: Qualcomm's 10-K lists customer concentration as a leading risk factor. The points below come from its two most recent annual filings. - **Concentrated revenue.** A significant portion of revenue comes from a small number of mobile handset customers and licensees, especially from sales of premium-tier handsets. A decline in those revenues, or changes in their timing, could hurt results [^1]. - **Sl
  - steps: resolve_company, search_filings, submit_answer, submit_answer
- **qual-12-TXN** (qualitative): judge correct 3, complete 4, grounded 2: The answer gets the main facts right: free cash flow per share growth is the best metric, the strategy has three elements, the first is the analog and embedded processing business model, and the four
  - Q: What does Texas Instruments describe as the best measure of its progress, and what is its strategy built on?
  - A: **Best measure of progress:** TI says its objective, and "the best metric for owners to measure our progress," is the growth of free cash flow per share over the long term [^1]. **Strategy:** TI's strategy to maximize long-term free cash flow per share growth has three elements [^1]. The excerpt retrieved shows only the first element in full: 1. **A business model focused on analog and embedded pr
  - steps: resolve_company, search_filings, submit_answer, submit_answer
- **qual-15-ORCL** (qualitative): judge correct 5, complete 5, grounded 4: The answer's figures match the gold key points: cloud services +25% to $19,774M, license support +1%, cloud license and on-premise license -12%, cloud and license total +8% to $44,464M, and total reve
  - Q: How did Oracle's revenue by offering change in fiscal 2024?
  - A: Oracle's total revenue was $52.96B in fiscal 2024, up from $49.95B in fiscal 2023 [^1][^2]. The filing excerpts I retrieved give the offering breakdown only for the cloud and license business, not for hardware or services. Figures below are in USD millions as reported [^3]. | Offering | FY2024 | FY2023 | Change | |---|---|---|---| | Cloud services | $19,774 [^3] | $15,881 [^3] | +25% [^3] | | Lice
  - steps: resolve_company, search_filings, search_filings, get_financials, submit_answer, submit_answer
- **qual-17-ADBE** (qualitative): judge correct 4, complete 5, grounded 3: The answer covers all three gold points: intense competition expected to intensify, competitors ranging from large diversified firms to small specialized ones, and rivals developing or acquiring simil
  - Q: How does Adobe's 10-K describe the competitive risks it faces?
  - A: **Adobe's latest 10-K (filed Jan 2026) frames competition as a core risk.** The risk factor says Adobe participates in "rapidly evolving and intensely competitive markets" and that if it does not compete effectively, its "business and financial results could materially suffer." [^1] - **Who competes:** Adobe expects competition to keep intensifying. Competitors include large global companies and s
  - steps: resolve_company, search_filings, submit_answer
- **qual-18-NOW** (qualitative): judge correct 4, complete 4, grounded 3: The answer matches the gold points: the $336M rise, headcount and regulated-market support, the $85M data center cost, and subscription margin at 82% in both years. It does not state that total gross
  - Q: Why did ServiceNow's cost of subscription revenues rise in 2024, and what happened to its gross margin?
  - A: **Why cost of subscription revenues rose:** It rose by $336 million in 2024, a 21% increase [^1]. Management attributed this mainly to higher headcount and higher costs to support subscription growth, including support for customers in regulated markets [^1]. Two items drove it: - Personnel-related costs (including stock-based compensation and overhead) rose $230 million [^1]. - Software, maintena
  - steps: resolve_company, search_filings, compute, compute, submit_answer, submit_answer
- **qual-19-INTU** (qualitative): judge correct 4, complete 3, grounded 4: The core facts match the gold: $7.2B at July 31, 2026, up $2.6B, driven by operations and partly offset by financing and investing. The XBRL cash figures are rounded correctly, and the composition, po
  - Q: What does Intuit's fiscal 2026 10-K say about its cash and investments?
  - A: Intuit's fiscal 2026 10-K (fiscal year ended July 31, 2026) says the following about cash and investments: - **Total liquidity:** Cash, cash equivalents, and investments totaled $7.2 billion at July 31, 2026 [^1]. That is $2.6 billion more than at July 31, 2025 [^1]. Management attributes the increase to cash from operations, partly offset by cash used in financing and investing activities [^1]. -
  - steps: resolve_company, get_financials, search_filings, submit_answer, submit_answer
- **qual-20-WDAY** (qualitative): judge correct 5, complete 5, grounded 4: The answer matches all three gold key points: unknown training data provenance including copyrighted or confidential information, infringement claims, and data poisoning and other security vulnerabili
  - Q: What risks does Workday's 10-K describe from using open source AI models?
  - A: Workday's latest 10-K (filed 2026-03-06) says its use of and investment in open source AI models and platforms create "distinct and significant risks" beyond licensing compliance [^1]: - **Unknown training data.** Open source models may be trained on data of unknown or uncertain provenance. That data could include copyrighted, proprietary, confidential or private information [^1]. - **Infringement
  - steps: resolve_company, search_filings, submit_answer
- **qual-21-ADSK** (qualitative): judge correct 5, complete 5, grounded 4: The answer covers every gold key point accurately. Total RPO is $6,938M against $6,108M, current RPO is $4,457M, customers are moving from upfront multi-year billing to annual billing, and EBA sales a
  - Q: What does Autodesk's fiscal 2025 10-K say about its remaining performance obligations and billing changes?
  - A: Autodesk's fiscal 2025 10-K (filed 2025-03-06) reports the following. **RPO at January 31, 2025 (in millions):** Total RPO was $6,938, against $6,108 a year earlier. It is made up of deferred revenue of $4,128 (prior year $4,264) and unbilled deferred revenue of $2,810 (prior year $1,844) [^1]. Current RPO was $4,457 (prior year $3,976) and non-current RPO was $2,481 (prior year $2,132) [^1]. **De
  - steps: resolve_company, search_filings, submit_answer, submit_answer
- **qual-22-BAC** (qualitative): judge correct 5, complete 4, grounded 4: Every figure in the answer matches the gold key points and passage [^1]: net income up $489M to $6.1B, revenue up $2.3B to $24.1B with the same drivers, sales and trading up $2.1B on Equities and FICC
  - Q: How did Bank of America's Global Markets segment perform in 2025?
  - A: Global Markets had a strong 2025, according to Bank of America's 2025 10-K. - Net income rose $489 million to $6.1 billion [^1]. Net DVA losses were $35 million, compared with $113 million in 2024 [^1]. Excluding net DVA, net income rose $430 million to $6.1 billion [^1]. - Revenue rose $2.3 billion to $24.1 billion [^1]. Management attributed this to higher sales and trading revenue, sales of cer
  - steps: resolve_company, search_filings, submit_answer, submit_answer
- **qual-23-WFC** (qualitative): judge correct 5, complete 5, grounded 4: The answer matches both gold key points: Item 1A incorporates the risk factors by reference, and they are in Item 1 and in the Annual Report to Shareholders under 'Financial Review – Risk Factors'. Se
  - Q: Where does Wells Fargo's 10-K Item 1A say its risk factors can be found?
  - A: Wells Fargo's Item 1A doesn't set out the risk factors itself. It says they can be found in the report under Item 1 and in the Annual Report to Shareholders under "Financial Review – Risk Factors." That information is incorporated by reference. The most recent filing, dated 2026-02-24, points to the 2025 Annual Report [^1]. The earlier filings use the same wording [^2][^3].
  - steps: resolve_company, search_filings, submit_answer, submit_answer
- **qual-24-C** (qualitative): judge correct 5, complete 5, grounded 4: The answer matches all four gold points. It gives the July 2024 FRB and OCC Civil Money Penalty Consent Orders and the OCC amendment to the 2020 order. It also includes the ongoing data quality defici
  - Q: What regulatory actions related to data quality does Citigroup's 10-K describe?
  - A: Citigroup's annual reports describe these data-quality-related regulatory actions: - **2020 FRB and OCC Consent Orders (October 2020).** They require Citigroup and Citibank to implement targeted action plans and submit quarterly progress reports. The plans cover enterprise-wide risk management, compliance risk management, "data quality management related to governance," and internal controls. [^1]
  - steps: resolve_company, search_filings, submit_answer, submit_answer
- **qual-26-MS** (qualitative): judge correct 4, complete 5, grounded 4: Sentence 1 matches the gold key points and is supported by [^1]. Sentence 3 is supported by [^2], which shows $251.7 for 2024 and repeats $282.3 and $311.3. Sentence 2 says net new assets fell in each
  - Q: What were Morgan Stanley Wealth Management's net new assets in 2023, compared with prior years?
  - A: Morgan Stanley Wealth Management's net new assets, in $ billions, were $282.3 in 2023, $311.3 in 2022 and $437.7 in 2021 [^1]. Net new assets fell in each of those years. The 2024 10-K shows $251.7 for 2024 and repeats the 2023 and 2022 figures [^2].
  - steps: resolve_company, search_filings, submit_answer, submit_answer
- **qual-27-USB** (qualitative): judge correct 4, complete 5, grounded 3: The answer covers all three gold key points (scope of assets, liabilities and off-balance sheet instruments under scenarios varying in direction, size and speed; loan and deposit volume and pricing as
  - Q: How does U.S. Bancorp's 10-Q describe its net interest income sensitivity analysis?
  - A: **How USB's 10-Q describes it (latest, filed 2026-11-05 for Q3 2026)** - **Scope:** The analysis covers all assets, liabilities and off-balance sheet instruments, including new business activity. It runs under scenarios that differ in direction, amount and speed of rate change, and in yield-curve shape. [^1] - **Assumptions:** Loan and deposit volumes and pricing come from quantitative analysis, h
  - steps: resolve_company, search_filings, submit_answer, submit_answer
- **qual-28-PNC** (qualitative): judge correct 3, complete 3, grounded 2: Content on acquisition and integration risks, new markets, and operational/compliance issues matches the passages and gold points 1 and 2. But the answer attributes the bullet list to 'earlier annual
  - Q: What risks does PNC's 10-K describe about growing through acquisitions?
  - A: PNC's most recent annual report (filed Feb 2026) says it grows partly by acquiring financial services businesses and businesses with valuable technologies or other assets. It says acquisitions carry risks both in the transactions themselves and in integrating the acquired businesses after closing [^1]. It adds that these risks come on top of those of the acquired business and may materially and ad
  - steps: resolve_company, search_filings, submit_answer, submit_answer
- **qual-30-MSFT** (qualitative): judge correct 5, complete 5, grounded 4: The answer matches all three gold key points: the September 2026 announcement, the two segments (Agents and Infra, Devices and Consumer), and the composition of Agents and Infra (applications and agen
  - Q: How did Microsoft change its segment reporting in fiscal 2027?
  - A: Microsoft moved from three reportable segments to two beginning in fiscal 2027. - **Before:** Productivity and Business Processes, Intelligent Cloud, and More Personal Computing, as in the fiscal 2025 10-K. [^1] - **After:** Agents and Infra, and Devices and Consumer. [^2] - Agents and Infra brings together applications and agents, the multi-model system, and Azure infrastructure. [^2] - Devices a
  - steps: resolve_company, search_filings, submit_answer, submit_answer
