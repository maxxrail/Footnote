# Eval summary: all on the full corpus (dataset 2026-12-01.1, ablation none, model claude-sonnet-5-5)

224 graded, 0 skipped, 0 errors, of 224 items.

| Metric | Value |
|---|---|
| **Overall accuracy** | **90.6%** |
| Numeric accuracy (headline within 0.5% or rounding, and cited) | 100.0% |
| Qualitative pass (judge correct and grounded >= 4, and citations valid) | 30.0% |
| Qualitative judge means (correct / complete / grounded, 1-5) | 4.57 / 4.6 / 3.97 |
| Expected section cited (qualitative) | 96.7% |
| Refusal accuracy (should-refuse items; any figures stated are cited) | 100.0% |
| Refusal precision / recall | 100.0% / 100.0% |
| Citation valid (answers whose citations resolve and support them) | 90.0% |
| Citations that resolve | 100.0% |
| Latency p50 / p95 | 3.8 s / 13.96 s |
| Cost per query / total | $0.0129 / $2.8994 |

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

- **qual-03-MSFT** (qualitative): judge correct 5, complete 5, grounded 2: The answer matches all four gold key points: M365 Consumer cloud +28% on revenue per user and subscriber growth; LinkedIn +11% and Dynamics 365 +18%; cost of revenue up on AI infrastructure for Copilo
  - Q: In its fiscal 2026 10-K MD&A, what product-level drivers does Microsoft give for its revenue and gross margin?
  - A: Microsoft's fiscal 2026 10-K MD&A gives these product-level drivers for revenue and gross margin [^1]. **Company level** - Revenue rose $50.1 billion, or 18% [^1]. Microsoft attributes this to growth in Microsoft Cloud [^1]. - Intelligent Cloud revenue grew on Azure [^1]. Productivity and Business Processes grew on Microsoft 365 Commercial cloud [^1]. More Personal Computing declined on XBOX (form
  - steps: resolve_company, search_filings, submit_answer
- **qual-04-MSFT** (qualitative): judge correct 5, complete 5, grounded 4: The answer covers all three gold key points accurately: AI used to speed and scale attacks and automate reconnaissance and exploitation, attacks that use, manipulate or misuse AI models or agents, and
  - Q: What AI-related cybersecurity risks does Microsoft describe in its latest 10-Q risk factors?
  - A: In Microsoft's latest 10-Q (filed 2026-10-28), the risk factors describe these AI-related cybersecurity risks: - **AI-enabled attackers.** Threat actors use AI to increase the speed and scale of attacks. They generate and refine malicious content and code, automate reconnaissance and targeting, speed up the detection and exploitation of vulnerabilities, and iterate rapidly on attack techniques. Mi
  - steps: resolve_company, search_filings, search_filings, submit_answer, submit_answer
- **qual-05-AAPL** (qualitative): judge correct 4, complete 5, grounded 4: The answer covers all three gold key points: substantially all manufacturing is outsourced primarily to the six named locations, concentration is in a small number of partners often in single location
  - Q: What does Apple's 10-K say about its reliance on outsourcing partners for manufacturing?
  - A: Apple's 10-K risk factors describe heavy reliance on outsourcing partners: - **Dependence:** Apple depends on component and product manufacturing and logistics services from outsourcing partners, many outside the U.S. [^1] - **Scale and geography:** Substantially all manufacturing is performed in whole or in part by partners located primarily in China mainland, India, Japan, South Korea, Taiwan an
  - steps: resolve_company, search_filings, submit_answer
- **qual-06-AAPL** (qualitative): judge correct 5, complete 5, grounded 4: All figures match the gold key points and passage [^1]: iPhone flat at $201,183M, Mac +2%, iPad (6)%, Wearables (7)%, Services +13% to $96,169M, total +2% to $391,035M. The explanations for Mac, iPad
  - Q: How did Apple's net sales by product category change in fiscal 2024 compared with fiscal 2023?
  - A: Apple's total net sales rose 2% in fiscal 2024 compared with fiscal 2023 [^1]. Services drove the growth, while iPad and Wearables fell. | Category | FY2024 ($M) | FY2023 ($M) | Change | |---|---|---|---| | iPhone | 201,183 | 200,583 | —% (relatively flat) [^1] | | Mac | 29,984 | 29,357 | +2% [^1] | | iPad | 26,694 | 28,300 | (6)% [^1] | | Wearables, Home and Accessories | 37,005 | 39,845 | (7)% [
  - steps: resolve_company, search_filings, submit_answer, submit_answer
- **qual-07-JPM** (qualitative): judge correct 3, complete 5, grounded 2: The answer covers all four gold points: banking-activity sources, Treasury and CIO calculating and reviewing the profile, CTC Risk Committee policy and limits approved by the Board Risk Committee, and
  - Q: How does JPMorgan Chase govern and measure its structural interest rate risk?
  - A: **Governance** - The CTC Risk Committee sets the interest rate risk policy and limits, which the Board Risk Committee approves [^1]. - Treasury and CIO, working with the lines of business, calculate the structural interest rate risk profile and review it with senior management, including the CTC Risk Committee [^1]. - A dedicated risk function reports to the CTC CRO. It gives independent oversight
  - steps: resolve_company, search_filings, submit_answer, submit_answer
- **qual-08-INTC** (qualitative): judge correct 5, complete 5, grounded 3: The answer matches all three gold key points: $18.4B total, down 17%; R&D decline driven by payroll cuts from headcount reductions under the 2025 and 2024 Restructuring Plans; and a further decrease e
  - Q: What does Intel's 2025 10-K say about its R&D and MG&A expenses and why they changed?
  - A: Intel's 2025 10-K (filed Jan 2026) reports that combined R&D and MG&A expenses fell in 2025: - **Total:** R&D plus MG&A was $18.4 billion [^1], down 17% from 2024 [^1]. That was 34.8% of revenue, against 41.5% in 2024 [^1]. - **R&D:** Expenses fell $2.8 billion, or 17% [^1]. Intel attributes this mainly to lower payroll costs from headcount reductions under the 2025 and 2024 Restructuring Plans an
  - steps: resolve_company, search_filings, submit_answer, submit_answer
- **qual-09-AMD** (qualitative): judge correct 4, complete 5, grounded 4: The answer covers all three gold points: Data Center growth as a 2025 priority (3), strong MI350X demand from hyperscalers, OEMs and ODMs (4), and the annual cadence of Instinct launches (5), all supp
  - Q: What does AMD's fiscal 2025 MD&A say about its Data Center and AI GPU business?
  - A: AMD's fiscal 2025 10-K MD&A says the following about Data Center and AI GPUs [^1]. The Data Center segment revenue figure is not in the filings I retrieved. - **Strategy and demand:** Accelerating Data Center growth was a 2025 priority. Demand for data center AI GPUs was strong, as hyperscalers, OEMs and ODMs deployed Instinct MI350X Series GPUs. AMD committed to an annual Instinct cadence, starti
  - steps: resolve_company, search_filings, search_filings, submit_answer, submit_answer
- **qual-10-AVGO** (qualitative): judge correct 5, complete 5, grounded 4: The answer matches all three gold key points: semiconductor revenue up 7% on AI networking demand, partly offset by lower broadband and server storage demand, and infrastructure software up 181% to $2
  - Q: Why did Broadcom's segment revenues change in fiscal 2024?
  - A: Both segments grew in fiscal 2024, and the filing gives different reasons for each. - Semiconductor solutions revenue was $30,096 million, up 7% from $28,182 million [^1]. Broadcom attributes the increase to strong demand for networking products, mainly AI networking products. Lower demand for broadband and server storage products partly offset it [^1]. - Infrastructure software revenue was $21,47
  - steps: resolve_company, search_filings, submit_answer, submit_answer
- **qual-11-QCOM** (qualitative): judge correct 5, complete 5, grounded 4: The answer covers all three gold points: loss or reduction of a significant customer (sentences 5-7), vertical integration and competitors' chips (sentence 8), and engineering work that may not lead t
  - Q: What risks does Qualcomm's 10-K describe about depending on a small number of significant customers?
  - A: Qualcomm's 10-K risk factors, under "Risks related to revenue and customer concentration", describe these risks from relying on a few customers: - **Concentration in premium handsets.** A significant portion of revenue comes from a small number of mobile handset customers and licensees, especially from their sales of premium-tier devices. Qualcomm expects automotive, IoT and data center to grow as
  - steps: resolve_company, search_filings, submit_answer, submit_answer
- **qual-12-TXN** (qualitative): judge correct 4, complete 4, grounded 3: Sentences 1-8 and 10 match the passages and the gold points: free cash flow per share growth, three elements, the analog/embedded business model, and four advantages including manufacturing and techno
  - Q: What does Texas Instruments describe as the best measure of its progress, and what is its strategy built on?
  - A: **Best measure of progress:** TI says its objective, and "the best metric for owners to measure our progress," is the long-term growth of free cash flow per share [^1]. **What the strategy is built on:** The strategy to maximize long-term free cash flow per share growth has three elements [^1]. The first is a business model focused on analog and embedded processing, built around four sustainable c
  - steps: resolve_company, search_filings, submit_answer, submit_answer
- **qual-15-ORCL** (qualitative): judge correct 4, complete 4, grounded 4: The offering figures in the table match the gold: cloud services $19,774M (+25%), license support (+1%), cloud and on-premise license (-12%), and cloud and license total $44,464M (+8%). The total of $
  - Q: How did Oracle's revenue by offering change in fiscal 2024?
  - A: Oracle's total revenue rose to $52.96B in FY2024 from $49.95B in FY2023 [^1][^2]. Revenue by offering in the FY2024 10-K (USD millions, FY2024 vs FY2023): | Offering | FY2024 | FY2023 | Change | |---|---|---|---| | Cloud services | $19,774 [^3] | $15,881 [^3] | +25% [^3] | | License support | $19,609 [^3] | $19,426 [^3] | +1% [^3] | | Cloud license and on-premise license | $5,081 [^3] | $5,779 [^3
  - steps: resolve_company, search_filings, get_financials, search_filings, search_filings, submit_answer, submit_answer
- **qual-16-CRM** (qualitative): judge correct 5, complete 5, grounded 5: The answer covers all four gold key points: a single platform for workflows, apps and agents (sentences 7 and 2), no-code and low-code tools (8), the built-in Trust Layer with guardrails on agents' us
  - Q: How does Salesforce's 10-K describe its Agentforce 360 Platform?
  - A: Salesforce describes the Agentforce 360 Platform as follows in its 10-K filed 2026-03-02 [^1]: - **Unifying platform:** The AI-powered platform "unites our offerings" on "a single, intelligent platform for trusted enterprise execution". Those offerings span sales, service, marketing, commerce, collaboration, data management, integration, analytics, IT service and industry verticals. [^1] - **Agent
  - steps: resolve_company, search_filings, submit_answer, submit_answer
- **qual-17-ADBE** (qualitative): judge correct 4, complete 4, grounded 3: The answer covers all three gold points: intensely competitive and intensifying markets, competitors ranging from large resourced firms to smaller specialized ones, and competitors developing or acqui
  - Q: How does Adobe's 10-K describe the competitive risks it faces?
  - A: Adobe's latest 10-K (filed 2026-01-15) has a dedicated risk factor: it participates in "rapidly evolving and intensely competitive markets," and if it does not compete effectively its "business and financial results could materially suffer." [^1] Key points: - **Who competes:** Competitors include large global and smaller specialized companies, public and private, plus new entrants and "AI or clou
  - steps: resolve_company, search_filings, submit_answer
- **qual-18-NOW** (qualitative): judge correct 5, complete 4, grounded 4: The answer matches the gold points: the $336M rise, headcount and regulated-markets drivers, the $85M data center cost, and subscription margin of 82% in both years. It never states the 23% growth in
  - Q: Why did ServiceNow's cost of subscription revenues rise in 2024, and what happened to its gross margin?
  - A: **Why the cost rose:** Cost of subscription revenues rose by $336 million in 2024 [^1]. The filing puts the increase at 21% [^1]. Management attributed it mainly to higher headcount and higher costs to support subscription growth, including costs to support customers in regulated markets [^1]. Personnel-related costs (including stock-based compensation and overhead) rose $230 million [^1]. Softwar
  - steps: resolve_company, search_filings, get_financials, compute, compute, submit_answer, submit_answer
- **qual-19-INTU** (qualitative): judge correct 3, complete 4, grounded 3: Sentences 2-4 match the gold key points: $7.2B at July 31, 2026, up $2.6B, driven by operations and partly offset by financing and investing. The answer omits the OBBBA assessment, which is a gold key
  - Q: What does Intuit's fiscal 2026 10-K say about its cash and investments?
  - A: Intuit's fiscal 2026 10-K (year ended July 31, 2026) says the following about cash and investments: - **Total:** Cash, cash equivalents, and investments were $7.2 billion at July 31, 2026 [^1]. That is an increase of $2.6 billion from July 31, 2025 [^1]. The filing attributes the increase to cash from operations, partly offset by cash used in financing and investing activities [^1]. - **Cash and c
  - steps: resolve_company, get_financials, search_filings, submit_answer, submit_answer
- **qual-21-ADSK** (qualitative): judge correct 5, complete 5, grounded 4: All figures match the gold key points: RPO $6,938M vs $6,108M, current RPO $4,457M, the shift from multi-year upfront billing to annual installments, and Q4 EBA seasonality. Sentences 7 and 8 (the RPO
  - Q: What does Autodesk's fiscal 2025 10-K say about its remaining performance obligations and billing changes?
  - A: Autodesk's fiscal 2025 10-K reports the following. [^1] **RPO at January 31, 2025 was $6,938 million, up from $6,108 million a year earlier.** [^1] - Deferred revenue was $4,128 million, down from $4,264 million. [^1] - Unbilled deferred revenue was $2,810 million, up from $1,844 million. [^1] - Current RPO was $4,457 million, up from $3,976 million. [^1] - Non-current RPO was $2,481 million, up f
  - steps: resolve_company, search_filings, submit_answer, submit_answer
- **qual-23-WFC** (qualitative): judge correct 5, complete 5, grounded 4: The answer matches both gold key points: Item 1A incorporates the risk factors by reference, and they are found in Item 1 and in the Annual Report under 'Financial Review – Risk Factors'. Sentences 2-
  - Q: Where does Wells Fargo's 10-K Item 1A say its risk factors can be found?
  - A: Wells Fargo's Item 1A doesn't set out the risk factors itself. It says the information can be found in the 10-K under Item 1 and in the Annual Report to Shareholders under "Financial Review – Risk Factors". It incorporates that information by reference. The latest 10-K, filed 2026-02-24, points to the 2025 Annual Report [^1]. The same wording appears in the filings for the 2024 annual report [^2]
  - steps: resolve_company, search_filings, submit_answer
- **qual-24-C** (qualitative): judge correct 4, complete 4, grounded 4: The answer covers the gold points: the July 10, 2024 FRB and OCC Civil Money Penalty Consent Orders, the Amendment to the 2020 OCC order, the data quality deficiencies the FRB found, and the Resource
  - Q: What regulatory actions related to data quality does Citigroup's 10-K describe?
  - A: Citigroup's 10-K describes these data-quality-related regulatory actions: - **October 7, 2020 FRB and OCC Consent Orders.** They require Citigroup and Citibank to implement extensive action plans and submit quarterly progress reports. The improvements cover enterprise-wide risk management, compliance risk management, data quality management related to governance, and internal controls [^1][^2]. Th
  - steps: resolve_company, search_filings, submit_answer
- **qual-27-USB** (qualitative): judge correct 3, complete 4, grounded 2: The answer covers all three gold points: the scope of assets, liabilities and off-balance-sheet items, scenario variation, loan and deposit assumptions, and the deposit beta. The substance matches the
  - Q: How does U.S. Bancorp's 10-Q describe its net interest income sensitivity analysis?
  - A: **How USB's 10-Q describes it (most recent filing, Q3 2026):** - **Scope:** The analysis covers all assets, liabilities and off-balance-sheet instruments, including new business. It runs scenarios that differ in the direction, amount and speed of rate change and in yield-curve shape. Loan and deposit volume and pricing assumptions rest on quantitative analysis, historical trends and management out
  - steps: resolve_company, search_filings, submit_answer, submit_answer
- **qual-28-PNC** (qualitative): judge correct 4, complete 2, grounded 4: The facts stated match the passages. The answer covers acquisition and integration risks, entry into new businesses or markets, and regulatory risk only indirectly, in the risk-management bullet. It o
  - Q: What risks does PNC's 10-K describe about growing through acquisitions?
  - A: PNC's risk factors say it grows in part by acquiring financial services businesses, and sometimes businesses with valuable technologies or other assets. It says acquisitions carry risks in the transactions themselves and in integrating the acquired businesses after closing [^1]. It also says these risks are in addition to those of the acquired business, and they may materially and adversely affect
  - steps: resolve_company, search_filings, submit_answer
- **qual-30-MSFT** (qualitative): judge correct 5, complete 5, grounded 4: The answer matches all three gold key points: the September 2026 announcement, the two new segments, and the composition of Agents and Infra. Sentences 1-10 are supported by their passages. Passage 2
  - Q: How did Microsoft change its segment reporting in fiscal 2027?
  - A: Microsoft went from three reportable segments to two beginning in fiscal 2027 [^1][^2]. - **Before:** Productivity and Business Processes, Intelligent Cloud, and More Personal Computing [^2]. - **After:** Agents and Infra, and Devices and Consumer [^1]. - **Announcement:** Microsoft announced the change in September 2026 [^1]. - **Agents and Infra:** This segment brings together applications and a
  - steps: resolve_company, search_filings, submit_answer, submit_answer
