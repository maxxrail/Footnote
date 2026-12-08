# Eval summary: all on the full corpus (dataset 2026-12-01.1, ablation none, model claude-sonnet-5-5)

224 graded, 0 skipped, 0 errors, of 224 items.

| Metric | Value |
|---|---|
| **Overall accuracy** | **92.0%** |
| Numeric accuracy (headline within 0.5% or rounding, and cited) | 99.4% |
| Qualitative pass (judge correct and grounded >= 4, and citations valid) | 43.3% |
| Qualitative judge means (correct / complete / grounded, 1-5) | 4.73 / 4.77 / 4.27 |
| Expected section cited (qualitative) | 96.7% |
| Refusal accuracy (should-refuse items; any figures stated are cited) | 100.0% |
| Refusal precision / recall | 100.0% / 100.0% |
| Citation valid (answers whose citations resolve and support them) | 91.4% |
| Citations that resolve | 100.0% |
| Latency p50 / p95 | 3.64 s / 13.12 s |
| Cost per query / total | $0.0132 / $2.9476 |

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
| revenue_growth | 96.0% |

## Failures (18)

- **num-revenue_growth-INTU** (numeric): expected 0.1389729701024905740534225479; headline 13.9% vs expected 0.1389729701024905740534225479 ratio
  - Q: By what percentage did INTUIT INC.'s revenue change from the fiscal year ended July 31, 2025 to the fiscal year ended July 31, 2026?
  - A: Intuit's revenue grew 13.9% from FY2025 to FY2026. It rose from $18.83B in the fiscal year ended July 31, 2025 [^1] to $21.45B in the fiscal year ended July 31, 2026 [^2]. The growth figure is from the compute tool [^3].
  - steps: resolve_company, get_financials, compute, submit_answer
- **qual-03-MSFT** (qualitative): judge correct 5, complete 5, grounded 5: The answer covers all four gold points and matches passage [^1]. Microsoft 365 Consumer cloud grew 28% on revenue per user and subscriber growth. LinkedIn grew 11% and Dynamics 365 grew 18%. Cost of r
  - Q: In its fiscal 2026 10-K MD&A, what product-level drivers does Microsoft give for its revenue and gross margin?
  - A: Drivers named in the fiscal 2026 10-K MD&A, by segment: **Productivity and Business Processes** - Microsoft 365 Consumer revenue rose 24% [^1]. - Consumer cloud revenue grew 28% on higher revenue per user and 7% subscriber growth [^1]. - LinkedIn revenue rose 11% [^1]. - Dynamics revenue rose 15%, and Dynamics 365 grew 18% across all workloads [^1]. - Cost of revenue rose 12% on AI infrastructure
  - steps: resolve_company, search_filings, read_section, submit_answer, submit_answer
- **qual-04-MSFT** (qualitative): judge correct 4, complete 3, grounded 4: Answer facts match the passages and cover two of three gold points. It covers AI models/agents being manipulated or misused (sentences 6-8) and AI-assisted attacks and AI used to find and exploit vuln
  - Q: What AI-related cybersecurity risks does Microsoft describe in its latest 10-Q risk factors?
  - A: In Microsoft's latest 10-Q (filed 2026-10-28), the risk factors describe these AI-related cybersecurity risks: - **AI-assisted attacks:** Threat actors, including nation-states and cybercriminal groups, use social engineering and "AI-assisted techniques" to get employees, partners, suppliers or customers to disclose passwords or other sensitive information [^1]. - **Security may lag AI:** AI techn
  - steps: resolve_company, search_filings, search_filings, submit_answer
- **qual-05-AAPL** (qualitative): judge correct 4, complete 5, grounded 4: The answer covers all three gold key points (substantially all manufacturing outsourced in the named countries, concentration in a few partners often in single locations, reduced control affecting qua
  - Q: What does Apple's 10-K say about its reliance on outsourcing partners for manufacturing?
  - A: Apple's 10-K risk factors say it depends heavily on outsourcing partners for manufacturing. [^1] - **Dependence:** Apple "depends on component and product manufacturing and logistical services provided by outsourcing partners, many of which are located outside of the U.S." The FY2024 10-K says substantially all manufacturing is done in whole or in part by partners located mainly in China mainland,
  - steps: resolve_company, search_filings, submit_answer, submit_answer
- **qual-06-AAPL** (qualitative): judge correct 5, complete 5, grounded 4: Every figure and percentage in the answer matches the gold key points and the cited table: iPhone flat at $201,183M, Mac +2%, iPad (6)%, Wearables (7)%, Services +13% to $96,169M, and total +2% to $39
  - Q: How did Apple's net sales by product category change in fiscal 2024 compared with fiscal 2023?
  - A: Apple's total net sales rose 2% in fiscal 2024 [^1]. Figures below are in $ millions, from the 10-K table. | Category | FY2024 | FY2023 | Change | |---|---|---|---| | iPhone | $201,183 [^1] | $200,583 [^1] | —% (flat) [^1] | | Mac | $29,984 [^1] | $29,357 [^1] | +2% [^1] | | iPad | $26,694 [^1] | $28,300 [^1] | (6)% [^1] | | Wearables, Home and Accessories | $37,005 [^1] | $39,845 [^1] | (7)% [^1]
  - steps: resolve_company, search_filings, submit_answer, submit_answer
- **qual-07-JPM** (qualitative): judge correct 5, complete 5, grounded 4: The answer matches all four gold key points: banking activities as the source, Treasury and CIO calculating the profile, the CTC Risk Committee setting policy with Board Risk Committee approval, and t
  - Q: How does JPMorgan Chase govern and measure its structural interest rate risk?
  - A: **Governance** - The CTC Risk Committee sets the interest rate risk policy and limits, which the Board Risk Committee approves. Treasury and CIO, working with the lines of business, calculate the structural interest rate risk profile and review it with senior management and the CTC Risk Committee. [^1] - A dedicated risk function reporting to the CTC CRO provides independent oversight of assumptio
  - steps: resolve_company, search_filings, submit_answer, submit_answer
- **qual-08-INTC** (qualitative): judge correct 5, complete 5, grounded 4: The answer matches all three gold key points: $18.4B total, down 17%; R&D decline driven by payroll cuts from the 2025 and 2024 Restructuring Plans; and an expected 2026 decrease helped by the Altera
  - Q: What does Intel's 2025 10-K say about its R&D and MG&A expenses and why they changed?
  - A: Intel's fiscal 2025 10-K says R&D and MG&A expenses both fell in 2025 [^1]. It attributes the drops mainly to headcount reductions under its restructuring plans [^1]. - **Total:** R&D plus MG&A was $18.4 billion in 2025 [^1]. That was down 17% from 2024 [^1]. It was 34.8% of revenue, against 41.5% in 2024 [^1]. - **R&D:** Expenses fell $2.8 billion, or 17% [^1]. Intel cites lower payroll-related s
  - steps: resolve_company, search_filings, read_section, submit_answer
- **qual-12-TXN** (qualitative): judge correct 4, complete 5, grounded 3: The answer matches all gold key points: free cash flow per share growth as the best metric, three strategy elements starting with the analog and embedded processing business model, and four advantages
  - Q: What does Texas Instruments describe as the best measure of its progress, and what is its strategy built on?
  - A: **Best measure of progress:** TI says its objective, and "the best metric for owners to measure our progress," is the long-term growth of free cash flow per share [^1]. It adds that long-term growth of free cash flow per share is "the ultimate measure to generate value" [^2]. **Strategy:** The strategy to maximize that growth has three elements [^1]: 1. **A business model built on four sustainable
  - steps: resolve_company, search_filings, read_section, submit_answer
- **qual-15-ORCL** (qualitative): judge correct 4, complete 5, grounded 2: The figures match the gold key points: cloud services +25% to $19,774M, license support +1%, cloud and on-premise license -12%, cloud and license total +8% to $44,464M, and total revenue +6% to $52.96
  - Q: How did Oracle's revenue by offering change in fiscal 2024?
  - A: Oracle's total revenues grew 6.0% in fiscal 2024, from $49.95B to $52.96B [^1][^2][^3]. Within the cloud and license business, which totalled $44,464M, up 8% from $41,086M, growth was driven by cloud services (amounts in $ millions) [^4]: | Offering | FY2024 | FY2023 | Change (USD) | |---|---|---|---| | Cloud services | 19,774 | 15,881 | +25% [^4] | | License support | 19,609 | 19,426 | +1% [^4] |
  - steps: resolve_company, search_filings, search_filings, search_filings, search_filings, get_financials, search_filings, compute, submit_answer
- **qual-18-NOW** (qualitative): judge correct 4, complete 4, grounded 3: The answer matches the gold on the $336M increase and its drivers, the $85M data center cost, and the 82% subscription margin. It does not state that total gross profit grew 23%, although the filing p
  - Q: Why did ServiceNow's cost of subscription revenues rise in 2024, and what happened to its gross margin?
  - A: **Why the cost rose:** Cost of subscription revenues increased by $336 million in 2024, primarily due to increased headcount and increased costs to support growth of subscription offerings, including costs to support customers in regulated markets [^1]. Personnel-related costs, including stock-based compensation and overhead, increased by $230 million [^1]. Software, maintenance and other costs su
  - steps: resolve_company, search_filings, compute, compute, submit_answer, submit_answer
- **qual-19-INTU** (qualitative): judge correct 5, complete 4, grounded 4: The key facts are right: $7.2B at July 31, 2026, up $2.6B and driven by operations, partly offset by financing and investing. The cash figures ($4.705B vs $2.884B), the long-term debt figures and the
  - Q: What does Intuit's fiscal 2026 10-K say about its cash and investments?
  - A: Intuit's FY2026 10-K (fiscal year ended July 31, 2026) says: - **Total liquidity:** cash, cash equivalents, and investments were $7.2 billion at July 31, 2026 [^1]. That is up $2.6 billion from July 31, 2025, "driven by cash from operations partially offset by cash used in financing and investing activities" [^1]. - **Cash and cash equivalents alone:** $4.70B at FY2026 year-end, against $2.88B in
  - steps: resolve_company, get_financials, search_filings, submit_answer, submit_answer
- **qual-21-ADSK** (qualitative): judge correct 5, complete 5, grounded 4: The answer matches all gold key points: RPO of $6,938M vs $6,108M, current RPO of $4,457M, the shift from upfront multi-year billing to annual billing, and Q4 EBA seasonality. The figures are accurate
  - Q: What does Autodesk's fiscal 2025 10-K say about its remaining performance obligations and billing changes?
  - A: **RPO at Jan 31, 2025 (FY2025 10-K):** Total RPO was $6,938 million, versus $6,108 million a year earlier. It was made up of deferred revenue of $4,128 million and unbilled deferred revenue of $2,810 million [^1]. By timing, current RPO was $4,457 million (prior year $3,976 million) and non-current RPO was $2,481 million (prior year $2,132 million) [^1]. **Definition:** RPO is deferred revenue plu
  - steps: resolve_company, search_filings, submit_answer, submit_answer
- **qual-24-C** (qualitative): judge correct 5, complete 5, grounded 4: The answer covers all four gold points: the July 10, 2024 FRB and OCC Civil Money Penalty Consent Orders, the OCC Amendment to the 2020 order, the data quality deficiencies the FRB found, and the Reso
  - Q: What regulatory actions related to data quality does Citigroup's 10-K describe?
  - A: Citigroup's 10-Ks describe two sets of regulatory actions touching data quality [^1][^2]. **October 2020 FRB and OCC Consent Orders (Citigroup and Citibank).** They require extensive targeted action plans and quarterly progress reports on improvements relating principally to enterprise-wide risk management, compliance risk management, data quality management related to governance, and internal con
  - steps: resolve_company, search_filings, submit_answer, submit_answer
- **qual-26-MS** (qualitative): judge correct 5, complete 5, grounded 4: Sentence 1 matches the gold figures and is supported by [^1]. Sentence 3 is supported by [^2], which shows $251.7 for 2024 against $282.3 for 2023. Sentence 2 is covered only by [^2], which has 2023 a
  - Q: What were Morgan Stanley Wealth Management's net new assets in 2023, compared with prior years?
  - A: Morgan Stanley Wealth Management's net new assets, in $ billions, were $282.3 in 2023, $311.3 in 2022 and $437.7 in 2021 [^1]. So 2023 was lower than 2022 and well below 2021. The FY2024 10-K shows $251.7 for 2024, which continues the decline [^2].
  - steps: resolve_company, search_filings, submit_answer, submit_answer
- **qual-27-USB** (qualitative): judge correct 3, complete 5, grounded 3: The answer covers all three gold points (scope and scenarios, loan/deposit assumptions, deposit beta) and matches [^1] on them. Several sentences are not supported by their covering passages.

Sentenc
  - Q: How does U.S. Bancorp's 10-Q describe its net interest income sensitivity analysis?
  - A: **How USB's 10-Q describes it (Q3 filing, latest)** - Scope: the analysis covers all assets, liabilities and off-balance-sheet instruments, including new business activity. It runs under rate scenarios that differ in direction, amount, speed and yield-curve shape. Balance-sheet assumptions on loan and deposit volumes and pricing come from quantitative analysis, historical trends and management out
  - steps: resolve_company, search_filings, submit_answer, submit_answer
- **qual-28-PNC** (qualitative): judge correct 4, complete 3, grounded 3: The answer matches gold points 1 and 2: acquisition and new-market risks, integration, and regulatory approval. It misses gold point 3 on competition and technological change affecting customer acquis
  - Q: What risks does PNC's 10-K describe about growing through acquisitions?
  - A: PNC's 2025 10-K says it grows partly by acquiring financial services businesses and businesses with technology or other valuable assets. It says acquisitions carry risks in the deals themselves and in integrating the businesses after closing. These risks could materially and adversely affect results of operations [^1]. The main risks it lists: - **Limited information and wrong assumptions.** PNC m
  - steps: resolve_company, search_filings, read_section, submit_answer
- **qual-29-NVDA** (qualitative): judge correct 5, complete 5, grounded 5: The answer matches all gold key points: $96.2B revenue up 106%, Data Center $89.0B up 117% on Blackwell Ultra, Hyperscale more than doubled, ACIE up 138%. Each sentence is supported by its covering pa
  - Q: What drove NVIDIA's revenue in the second quarter of fiscal 2027, according to its 10-Q?
  - A: Per NVIDIA's Q2 FY2027 10-Q, revenue was $96.2 billion, up 106% year over year and 18% sequentially. [^1] Management says growth was driven by data center products for accelerated computing and AI, with Blackwell the majority of system shipments. [^2] - **Data Center:** revenue was $89.0 billion, up 117% year over year and up 18% sequentially, driven by the ramp of Blackwell Ultra infrastructure.
  - steps: resolve_company, search_filings, submit_answer, submit_answer
- **qual-30-MSFT** (qualitative): judge correct 5, complete 5, grounded 4: The answer covers all three gold points: the September 2026 announcement, the two new segments (Agents and Infra, Devices and Consumer), and the composition of Agents and Infra. It has no factual erro
  - Q: How did Microsoft change its segment reporting in fiscal 2027?
  - A: Beginning in fiscal 2027, Microsoft moved from three reportable segments to two. The earlier structure was Productivity and Business Processes, Intelligent Cloud, and More Personal Computing [^1]. In September 2026 it announced a new structure [^2]: - **Agents and Infra** brings together applications and agents, the multi-model system, and Azure infrastructure [^2]. - **Devices and Consumer** comp
  - steps: resolve_company, search_filings, submit_answer, submit_answer
