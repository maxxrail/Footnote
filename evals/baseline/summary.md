# Eval summary: all on the full corpus (dataset 2026-12-01.1, ablation none, model claude-sonnet-5-5)

223 graded, 0 skipped, 1 errors, of 224 items.

| Metric | Value |
|---|---|
| **Overall accuracy** | **87.9%** |
| Numeric accuracy (headline within 0.5% or rounding, and cited) | 100.0% |
| Qualitative pass (judge correct and grounded >= 4, and citations valid) | 6.9% |
| Qualitative judge means (correct / complete / grounded, 1-5) | 4.59 / 4.72 / 3.48 |
| Expected section cited (qualitative) | 100.0% |
| Refusal accuracy (should-refuse items; any figures stated are cited) | 100.0% |
| Refusal precision / recall | 100.0% / 100.0% |
| Citation valid (answers whose citations resolve and support them) | 87.0% |
| Citations that resolve | 100.0% |
| Latency p50 / p95 | 3.63 s / 13.58 s |
| Cost per query / total | $0.0140 / $3.1220 |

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

## Failures (28)

- **qual-01-NVDA** (qualitative): judge correct 5, complete 5, grounded 4: The answer matches all four gold key points: the April 2025 license requirement for China and D:5 countries, the $4.5B Q1 FY2026 charge, the August 2025 licenses with about $60M of revenue, and the 15
  - Q: According to NVIDIA's 10-K for fiscal 2026, how did U.S. export license requirements affect its H20 products?
  - A: In April 2025 the U.S. government told NVIDIA it needs a license to export H20 integrated circuits to China (including Hong Kong and Macau) and D:5 countries [^1]. The requirement also covers any other circuits that match the H20's memory bandwidth, interconnect bandwidth, or a combination of the two [^1]. - **Charge:** Demand for H20 products diminished. NVIDIA took a $4.5 billion charge in Q1 fi
  - steps: resolve_company, search_filings, submit_answer, submit_answer
- **qual-02-NVDA** (qualitative): judge correct 5, complete 5, grounded 5: The answer matches both gold key points: the shift from Hopper HGX systems to Blackwell full-scale datacenter solutions, and the $4.5 billion H20 excess inventory and purchase obligations charge. Both
  - Q: What does NVIDIA's MD&A say caused its gross margin to decline in fiscal 2026?
  - A: NVIDIA's fiscal 2026 10-K MD&A gives two causes for the gross margin decline [^1]: 1. **Shift in business model.** The business moved from offering Hopper HGX systems to Blackwell full-scale datacenter solutions [^1]. 2. **H20 charge.** A $4.5 billion charge for H20 excess inventory and purchase obligations also weighed on gross margin [^1].
  - steps: resolve_company, search_filings, submit_answer
- **qual-03-MSFT** (qualitative): judge correct 5, complete 5, grounded 3: The answer matches all four gold key points: M365 Consumer cloud +28% on revenue per user and subscriber growth, LinkedIn +11%, Dynamics 365 +18%, cost of revenue up on AI infrastructure for Copilot,
  - Q: In its fiscal 2026 10-K MD&A, what product-level drivers does Microsoft give for its revenue and gross margin?
  - A: Microsoft's FY2026 10-K MD&A (year ended June 30, 2026) gives these drivers. **Company-wide** - Revenue rose $50.1B, or 18%, "driven by growth in Microsoft Cloud." [^1] - Intelligent Cloud revenue grew on Azure. [^1] Productivity and Business Processes grew on Microsoft 365 Commercial cloud. [^1] More Personal Computing revenue fell on XBOX (formerly Gaming), partly offset by Search advertising gr
  - steps: resolve_company, search_filings, search_filings, submit_answer, submit_answer
- **qual-04-MSFT** (qualitative): judge correct 4, complete 5, grounded 3: The answer covers all three gold key points: AI-driven speed and scale with automated reconnaissance and faster exploitation, attacks that use or misuse AI models and agents, and detection gaps that l
  - Q: What AI-related cybersecurity risks does Microsoft describe in its latest 10-Q risk factors?
  - A: In its latest 10-Q (filed 2026-10-28), Microsoft's cybersecurity risk factor describes these AI-related risks: - **Attackers using AI at scale.** Threat actors use AI to increase the speed and scale of attacks. They generate and refine malicious content and code, automate reconnaissance and targeting, speed up detection and exploitation of vulnerabilities, and rapidly iterate on attack techniques.
  - steps: resolve_company, search_filings, search_filings, submit_answer
- **qual-05-AAPL** (qualitative): judge correct 4, complete 5, grounded 3: The answer covers all three gold key points: substantially all manufacturing by outsourcing partners in China mainland, India, Japan, South Korea, Taiwan and Vietnam; concentration in a small number o
  - Q: What does Apple's 10-K say about its reliance on outsourcing partners for manufacturing?
  - A: Apple's 10-K risk factors say it depends heavily on outsourcing partners: - **Dependence:** Apple "depends on component and product manufacturing and logistical services provided by outsourcing partners, many of which are located outside of the U.S." [^1] - **Concentration:** In the FY2024 10-K, substantially all manufacturing is done in whole or in part by partners located primarily in China main
  - steps: resolve_company, search_filings, submit_answer
- **qual-06-AAPL** (qualitative): judge correct 5, complete 5, grounded 3: All figures and percentages match the gold key points: iPhone flat at $201.2B, Services +13% to $96.2B, Mac +2%, iPad -6%, Wearables -7%, total +2% to $391.0B. Nothing is wrong, and every key point is
  - Q: How did Apple's net sales by product category change in fiscal 2024 compared with fiscal 2023?
  - A: Apple's total net sales rose 2% in fiscal 2024, to $391.04B [^1] from $383.28B [^2]. Services drove the growth, while iPad and Wearables declined. | Category | FY2024 ($M) | FY2023 ($M) | Change | |---|---|---|---| | iPhone | 201,183 | 200,583 | —% (flat) [^3] | | Mac | 29,984 | 29,357 | +2% [^3] | | iPad | 26,694 | 28,300 | (6)% [^3] | | Wearables, Home and Accessories | 37,005 | 39,845 | (7)% [^
  - steps: resolve_company, search_filings, submit_answer, get_financials, submit_answer
- **qual-07-JPM** (qualitative): judge correct 4, complete 5, grounded 3: The answer covers all four gold points accurately: the CTC Risk Committee sets policy and limits with Board Risk Committee approval, Treasury and CIO calculate the profile and review it with senior ma
  - Q: How does JPMorgan Chase govern and measure its structural interest rate risk?
  - A: **Governance** - The CTC Risk Committee sets the interest rate risk management policy and limits, and the Board Risk Committee approves them [^1]. - Treasury and CIO, working with the lines of business, calculate the structural interest rate risk profile. They review it with senior management, including the CTC Risk Committee [^1]. - A dedicated risk function reports to the CTC CRO. It provides in
  - steps: resolve_company, search_filings, submit_answer, submit_answer
- **qual-08-INTC** (qualitative): judge correct 3, complete 5, grounded 3: The answer covers all three gold points: $18.4B total, down 17%; R&D down mainly on payroll after headcount cuts under the 2025 and 2024 Restructuring Plans; and a further decrease expected in 2026, w
  - Q: What does Intel's 2025 10-K say about its R&D and MG&A expenses and why they changed?
  - A: **Totals:** Intel's 2025 10-K (filed Jan 2026) reports combined R&D and MG&A expenses of $18.4 billion for 2025, down 17% from 2024 [^1]. That was 34.8% of revenue in 2025 against 41.5% in 2024 [^1]. **R&D:** Expenses fell $2.8 billion, or 17% [^1]. The filing attributes this mainly to: - lower payroll-related spending after headcount reductions under the 2025 and 2024 Restructuring Plans and othe
  - steps: resolve_company, search_filings, submit_answer, submit_answer
- **qual-09-AMD** (qualitative): judge correct 5, complete 5, grounded 3: The answer covers all three gold points: Data Center growth was a 2025 priority (2), strong MI350X demand from hyperscalers, OEMs and ODMs (3), and an annual cadence of Instinct launches (4). Nothing
  - Q: What does AMD's fiscal 2025 MD&A say about its Data Center and AI GPU business?
  - A: Based on the FY2025 10-K MD&A (filed 2026-02-04): - **Demand and products:** Accelerating Data Center growth was a 2025 priority. Demand for data center AI GPUs was strong, as large hyperscalers, OEMs and ODMs deployed Instinct MI350X Series GPUs. AMD describes an annual Instinct cadence that began with the MI350 Series in 2025. It also launched 5th Gen EPYC, Pensando "Pollara" 400 and "Vulcano" A
  - steps: resolve_company, search_filings, search_filings, submit_answer, submit_answer
- **qual-10-AVGO** (qualitative): judge correct 5, complete 5, grounded 4: Every figure agrees with the gold points: infrastructure software up 181% to $21,478M on VMware, semiconductor solutions up 7% on AI networking demand, and lower broadband and server storage demand as
  - Q: Why did Broadcom's segment revenues change in fiscal 2024?
  - A: In fiscal 2024 total net revenue rose 44% to $51,574 million from $35,819 million [^1]. The change by segment, in millions of dollars: | Segment | FY2024 | FY2023 | Change | |---|---|---|---| | Semiconductor solutions | 30,096 | 28,182 | +1,914 (+7%) [^1] | | Infrastructure software | 21,478 | 7,637 | +13,841 (+181%) [^1] | - **Semiconductor solutions:** Broadcom attributes the increase to strong
  - steps: resolve_company, search_filings, submit_answer, submit_answer
- **qual-11-QCOM** (qualitative): judge correct 4, complete 3, grounded 3: Facts stated are accurate and cover two of three gold points: loss or reduction of a key customer harms results, and vertical integration or competitor chips as causes. The answer misses the third poi
  - Q: What risks does Qualcomm's 10-K describe about depending on a small number of significant customers?
  - A: Qualcomm's most recent 10-K, in its "Risks Related to Revenue and Customer Concentration" section, says it derives a significant portion of its revenues from a small number of mobile handset customers and licensees. It adds that this is particularly true of their sales of premium-tier handsets. If those revenues fall or their timing fluctuates, the filing says the business and results of operation
  - steps: resolve_company, search_filings, submit_answer, submit_answer
- **qual-12-TXN** (qualitative): judge correct 5, complete 5, grounded 3: The answer matches all gold key points: free cash flow per share growth as the best metric, a three-element strategy starting with an analog and embedded processing business model, and four competitiv
  - Q: What does Texas Instruments describe as the best measure of its progress, and what is its strategy built on?
  - A: **Best measure of progress:** TI says its objective, and "the best metric for owners to measure our progress," is the growth of free cash flow per share over the long term [^1]. **What the strategy is built on:** TI's strategy to maximize long-term free cash flow per share growth has three elements [^1]. The first is a business model focused on analog and embedded processing products and built aro
  - steps: resolve_company, search_filings, submit_answer, submit_answer
- **qual-13-MU** (qualitative): judge correct 4, complete 4, grounded 3: The answer covers the first two gold points (AI demand outpacing supply; DRAM pricing, volumes and margins up vs 2024) accurately. The fiscal-year definition is in the cited passage but the answer nev
  - Q: How does Micron's fiscal 2025 MD&A describe industry conditions?
  - A: Micron's fiscal 2025 10-K (filed 2025-10-03) MD&A "Industry Conditions" says: - **Demand vs. supply:** AI-driven demand is accelerating and outpacing industry supply [^1]. - **DRAM:** In 2025 Micron benefited from substantial improvements in DRAM pricing, volumes and margins versus 2024, on strong demand growth driven in part by AI [^1]. - **Supply mix:** It shifted part of its DRAM supply to data
  - steps: resolve_company, search_filings, submit_answer
- **qual-15-ORCL** (qualitative): judge correct 4, complete 4, grounded 3: All the cloud and license figures agree with the gold key points: cloud services +25% to $19.8B, license support +1%, cloud and on-premise license -12%, and cloud and license total +8% to $44.5B. The
  - Q: How did Oracle's revenue by offering change in fiscal 2024?
  - A: Oracle's total revenue rose to $52.96B in fiscal 2024 from $49.95B in fiscal 2023 [^1][^2]. The growth came from cloud services. **Cloud and license business, by offering (fiscal 2024 vs. fiscal 2023, in $ millions):** | Offering | FY2024 | FY2023 | Change (as reported) | |---|---|---|---| | Cloud services | $19,774 | $15,881 | +25% [^3] | | License support | $19,609 | $19,426 | +1% [^3] | | Cloud
  - steps: resolve_company, search_filings, get_financials, search_filings, submit_answer, submit_answer
- **qual-16-CRM** (qualitative): judge correct 5, complete 5, grounded 3: All four gold points are covered accurately: single platform for workflows, apps and agents (5, 6), no-code/low-code tools (7), Trust Layer guardrails (8-9), and Hyperforce for local data governance a
  - Q: How does Salesforce's 10-K describe its Agentforce 360 Platform?
  - A: Salesforce's 10-K filed 2026-03-02 describes the Agentforce 360 Platform as follows [^1]: - **Unifying platform:** It is the AI-powered platform that unites Salesforce's offerings on "a single, intelligent platform for trusted enterprise execution." Those offerings span sales, service, marketing, commerce, collaboration, data management, integration, analytics, IT service and industry verticals. [
  - steps: resolve_company, search_filings, submit_answer, submit_answer
- **qual-17-ADBE** (qualitative): judge correct 4, complete 5, grounded 3: The answer covers all three gold key points: intense competition expected to intensify, competitors ranging from large global firms to small specialized ones, and competitors developing or acquiring s
  - Q: How does Adobe's 10-K describe the competitive risks it faces?
  - A: Adobe's most recent 10-K (filed 2026-01-15) treats competition as a standalone risk factor. It says Adobe participates in "rapidly evolving and intensely competitive markets" and that if it does not compete effectively, its "business and financial results could materially suffer." [^1] - **Who competes:** Adobe expects competition to keep intensifying. Competitors include large global companies, s
  - steps: resolve_company, search_filings, submit_answer
- **qual-18-NOW** (qualitative): judge correct 5, complete 5, grounded 4: The answer matches all gold key points: the $336M rise, the headcount and regulated-markets drivers, the $85M data center cost, the 82% subscription margin, and the 23% gross profit growth (shown in t
  - Q: Why did ServiceNow's cost of subscription revenues rise in 2024, and what happened to its gross margin?
  - A: **Why the cost rose:** Cost of subscription revenues increased by $336 million in 2024 (+21%) [^1]. Management attributed this mainly to higher headcount and higher costs to support subscription growth, including support for customers in regulated markets [^1]. Two items drove most of it: - Personnel-related costs (including stock-based compensation and overhead) rose $230 million [^1]. - Software
  - steps: resolve_company, search_filings, get_financials, compute, compute, submit_answer, submit_answer
- **qual-19-INTU** (qualitative): judge correct 4, complete 3, grounded 4: Sentences 1-2 match the first two gold points: $7.2B at July 31, 2026, up $2.6B, driven by operating cash and partly offset by financing and investing. The extra figures are accurate to their cited pa
  - Q: What does Intuit's fiscal 2026 10-K say about its cash and investments?
  - A: **Headline:** At July 31, 2026, Intuit's cash, cash equivalents, and investments totaled $7.2 billion, up $2.6 billion from July 31, 2025 [^1]. The 10-K attributes the rise to cash from operations, partly offset by cash used in financing and investing activities [^1]. **Cash and cash equivalents:** The balance was $4.70B at FY2026 year-end [^2]. That compares with $2.88B in FY2025 [^3] and $3.61B
  - steps: resolve_company, get_financials, search_filings, submit_answer, submit_answer
- **qual-20-WDAY** (qualitative): judge correct 5, complete 5, grounded 4: All three gold key points are covered accurately: uncertain data provenance including copyrighted or confidential data, copyright infringement and other claims, and data poisoning and other security v
  - Q: What risks does Workday's 10-K describe from using open source AI models?
  - A: Workday's latest 10-K (filed 2026-03-06) says its use of and investment in open source AI models and platforms create "distinct and significant risks" beyond licensing compliance [^1]: - **Data provenance and IP claims:** Open source AI models may be trained on data of unknown or uncertain provenance. That data could include copyrighted, proprietary, confidential or private information. If Workday
  - steps: resolve_company, search_filings, submit_answer
- **qual-21-ADSK** (qualitative): judge correct 5, complete 5, grounded 4: Facts match the gold points: RPO $6,938M vs $6,108M, current RPO $4,457M, the shift from upfront multi-year billing to annual installments, and EBA Q4 seasonality. All are correct and all are covered.
  - Q: What does Autodesk's fiscal 2025 10-K say about its remaining performance obligations and billing changes?
  - A: **RPO (Autodesk FY2025 10-K, as of Jan 31, 2025; $ in millions)** - Total RPO was $6,938, up from $6,108 a year earlier. It is made up of deferred revenue of $4,128 and unbilled deferred revenue of $2,810 [^1]. - Current RPO was $4,457 and non-current RPO was $2,481 [^1]. - Autodesk says RPO moves from quarter to quarter with the timing, duration and size of contracts, renewal timing and FX. Enter
  - steps: resolve_company, search_filings, search_filings, submit_answer, submit_answer
- **qual-23-WFC** (qualitative): judge correct 5, complete 5, grounded 3: The answer matches both gold key points: Item 1A incorporates the risk factors by reference, and they are in Item 1 and in the Annual Report to Shareholders under 'Financial Review – Risk Factors'. Se
  - Q: Where does Wells Fargo's 10-K Item 1A say its risk factors can be found?
  - A: Wells Fargo's Item 1A doesn't set out the risk factors itself. It points to two places. They are Item 1 of the 10-K and the Annual Report to Shareholders under "Financial Review – Risk Factors." Item 1A incorporates that information by reference. The latest 10-K, filed 2026-02-24, refers to the 2025 Annual Report [^1]. Earlier filings use identical wording and refer to the 2024 Annual Report [^2]
  - steps: resolve_company, search_filings, submit_answer, submit_answer
- **qual-24-C** (qualitative): judge correct 4, complete 5, grounded 4: The answer covers all gold points: the July 2024 FRB and OCC Civil Money Penalty Consent Orders, the amendment to the OCC's 2020 order, the data quality deficiencies the FRB found, and the Resource Re
  - Q: What regulatory actions related to data quality does Citigroup's 10-K describe?
  - A: Citigroup's annual reports describe these data-quality-related regulatory actions: - **October 7, 2020 FRB and OCC Consent Orders.** They require Citigroup and Citibank to carry out extensive action plans and file quarterly progress reports. The plans cover enterprise-wide risk management, compliance risk management, data quality management related to governance, and internal controls [^1][^2]. Th
  - steps: resolve_company, search_filings, submit_answer, submit_answer
- **qual-25-GS** (qualitative): judge correct 5, complete 5, grounded 2: The facts match the gold key points and the cited passage: $12.06B, down 18%, lower FICC intermediation (currencies and commodities), lower client activity, and offsets from mortgages and credit produ
  - Q: How did Goldman Sachs' FICC net revenues change in 2023 and why?
  - A: Goldman Sachs' FICC net revenues fell 18% in 2023 to $12.06 billion, from a strong 2022 [^1]. Why, according to the 2023 10-K MD&A [^1]: - **FICC intermediation:** Net revenues were significantly lower. Currencies and commodities were significantly lower, and interest rate products were slightly lower. - **Client activity:** Management said client activity was significantly lower, because 2022 had
  - steps: resolve_company, search_filings, submit_answer
- **qual-26-MS** (qualitative): judge correct 5, complete 5, grounded 4: Sentence 1 matches the gold key points exactly ($282.3B in 2023, $311.3B in 2022, $437.7B in 2021) and is supported by passage [^1]. Sentence 2 is a correct inference (282.3 < 311.3 and 437.7) but has
  - Q: What were Morgan Stanley Wealth Management's net new assets in 2023, compared with prior years?
  - A: Morgan Stanley Wealth Management's net new assets (in $ billions) were $282.3 in 2023, $311.3 in 2022 and $437.7 in 2021 [^1]. So 2023 was lower than both prior years. The 2024 10-K shows $251.7 for 2024, which continues the decline [^2].
  - steps: resolve_company, search_filings, submit_answer, submit_answer
- **qual-27-USB** (qualitative): judge correct 4, complete 3, grounded 3: The answer matches the gold on scenarios (direction, amount, speed), loan and deposit volume and pricing assumptions, and the deposit beta mention. Its flaw is that it names deposit beta in sentence 5
  - Q: How does U.S. Bancorp's 10-Q describe its net interest income sensitivity analysis?
  - A: **How USB's 10-Q describes it (latest, filed 2026-11-05):** - **Scope:** The analysis covers all assets, liabilities and off-balance sheet instruments, including new business activity. It runs under rate scenarios that differ in direction, amount and speed of change, and in yield-curve shape. Loan and deposit volume and pricing assumptions rest on quantitative analysis, historical trends and manag
  - steps: resolve_company, search_filings, submit_answer, submit_answer
- **qual-28-PNC** (qualitative): ValidationError: 1 validation error for JudgeResult
  - Q: What risks does PNC's 10-K describe about growing through acquisitions?
- **qual-29-NVDA** (qualitative): judge correct 5, complete 5, grounded 4: The answer matches all gold key points: revenue of $96.2B up 106%, Data Center of $89.0B up 117% on the Blackwell Ultra ramp, Hyperscale more than doubled, and ACIE up 138%. Extra details (18% sequent
  - Q: What drove NVIDIA's revenue in the second quarter of fiscal 2027, according to its 10-Q?
  - A: Per NVIDIA's Q2 FY2027 10-Q (quarter ended Jul 26, 2026), revenue growth was driven by data center products for accelerated computing and AI, with Blackwell the majority of system shipments [^1]. - **Total revenue:** $96.2B, up 106% year over year and 18% sequentially [^2]. - **Data Center:** $89.0B, up 117% year over year, driven by the ramp of Blackwell Ultra infrastructure [^2]. - Hyperscale mo
  - steps: resolve_company, search_filings, submit_answer, submit_answer
- **qual-30-MSFT** (qualitative): judge correct 5, complete 5, grounded 3: The answer matches all gold key points: the September 2026 announcement, the two segments (Agents and Infra, Devices and Consumer), and Agents and Infra combining applications and agents, the multi-mo
  - Q: How did Microsoft change its segment reporting in fiscal 2027?
  - A: Microsoft went from three reportable segments to two beginning in fiscal 2027. - **Before:** Productivity and Business Processes, Intelligent Cloud, and More Personal Computing. [^1] - **After:** Agents and Infra, and Devices and Consumer. [^2] - **Agents and Infra** brings together Microsoft's applications and agents, its multi-model system, and Azure infrastructure. **Devices and Consumer** comp
  - steps: resolve_company, search_filings, submit_answer, submit_answer
