# Answer key review
Read each block. If the ▶ line answers the question, set that id to `"verified": true` in gold.jsonl.
Check the units and the year column in the header. Follow the link when the header isn't clear.
Temporary file: delete it when you're done.

---

# dev

## 1. `aapl-iphone-2023` (figure)

**Q:** What were Apple's iPhone net sales in fiscal 2023?

**Expected:** 200,583 (in millions)

[AAPL FY2023, line 708](../../data/markdown/2023/aapl_10-k_2023-11-03_0000320193-23-000106.md#L708)

```text
Products and Services Performance
The following table shows net sales by category for 2023, 2022 and 2021 (dollars in millions):
|  | 2023 | Change | 2022 | Change | 2021 |
| Net sales by category: |  |  |  |  |  |$
▶ | iPhone (1) | $200,583 | (2)% | $205,489 | 7% | $191,973 |
```

## 2. `aapl-greater-china-2024` (figure)

**Q:** What were Apple's Greater China net sales in fiscal 2024?

**Expected:** 66,952 (in millions)

[AAPL FY2024, line 689](../../data/markdown/2024/aapl_10-k_2024-11-01_0000320193-24-000123.md#L689)

```text$
Segment Operating Performance
The following table shows net sales by reportable segment for 2024, 2023 and 2022 (dollars in millions):
|  | 2024 | Change | 2023 | Change | 2022 |
| Americas | $167,045 | 3% | $162,560 | (4)% | $169,658 |
| Europe | 101,328 | 7% | 94,294 | (1)% | 95,118 |
▶ | Greater China | 66,952 | (8)% | 72,559 | (2)% | 74,200 |
```

## 3. `aapl-services-margin-2024` (figure)

**Q:** What was Apple's Services gross margin percentage in fiscal 2024?$

**Expected:** 73.9

[AAPL FY2024, line 767](../../data/markdown/2024/aapl_10-k_2024-11-01_0000320193-24-000123.md#L767)

```text
Gross Margin
Products and Services gross margin and gross margin percentage for 2024, 2023 and 2022 were as follows (dollars in millions):
|  | 2024 | 2023 | 2022 |
| Gross margin: |  |  |  |
| Products | $109,633 | $108,803 | $114,728 |
▶ | Services | 73.9% | 70.8% | 71.7% |
```

## 4. `amzn-intl-loss-2023` (figure)

**Q:** What was Amazon's International segment operating loss in 2023?$

**Expected:** 2,656 (in millions)

[AMZN FY2023, line 855](../../data/markdown/2023/amzn_10-k_2024-02-02_0001018724-24-000008.md#L855)

```text
Operating Income (Loss)
Operating income (loss) by segment is as follows (in millions):
|  | Year Ended December 31, 2022 | Year Ended December 31, 2023 |
| Operating Income (Loss) |  |  |
| North America | $(2,847) | $14,877 |
▶ | International | (7,746) | (2,656) |
```

## 5. `amzn-ads-2024` (figure)

**Q:** What were Amazon's advertising services net sales in 2024?

**Expected:** 56,214 (in millions)
$
[AMZN FY2024, line 2333](../../data/markdown/2024/amzn_10-k_2025-02-07_0001018724-25-000004.md#L2333)

```text
Table of Contents
Net sales by groups of similar products and services, which also have similar economic characteristics, is as follows (in millions):
|  | Year Ended December 31, 2022 | Year Ended December 31, 2023 | Year Ended December 31, 2024 |
| Net Sales: |  |  |  |
| Online stores (1) | $220,004 | $231,872 | $247,029 |
▶ | Advertising services (4) | 37,739 | 46,906 | 56,214 |
```

## 6. `googl-cloud-2023` (figure)

**Q:** What was Google Cloud revenue in 2023?

**Expected:** 33,088 (in millions)
$
[GOOGL FY2023, line 1239](../../data/markdown/2023/googl_10-k_2024-01-31_0001652044-24-000022.md#L1239)

```text
Revenues
The following table presents revenues by type (in millions):
|  | Year Ended December 31, 2022 | Year Ended December 31, 2023 |
| Google Search & other | $162,450 | $175,033 |
| YouTube ads | 29,243 | 31,510 |
▶ | Google Cloud | 26,280 | 33,088 |
```

## 7. `googl-search-2024` (figure)

**Q:** What were Google Search & other revenues in 2024?

**Expected:** 198,084 (in millions)$

[GOOGL FY2024, line 1248](../../data/markdown/2024/googl_10-k_2025-02-05_0001652044-25-000014.md#L1248)

```text
Revenues
The following table presents revenues by type (in millions):
|  | Year Ended December 31, 2023 | Year Ended December 31, 2024 |
▶ | Google Search & other | $175,033 | $198,084 |
```

## 8. `msft-ic-2024` (figure)

**Q:** What was Microsoft's Intelligent Cloud segment revenue in fiscal 2024?

**Expected:** 105,362 (in millions)$

[MSFT FY2024, line 1270](../../data/markdown/2024/msft_10-k_2024-07-30_0000950170-24-087843.md#L1270)

```text
Item 7
SEGMENT RESULTS OF OPERATIONS
| (In millions, except percentages) | 2024 | 2023 | Percentage   Change |
| Revenue |  |  |  |
| Productivity and Business Processes | $77,728 | $69,274 | 12% |
▶ | Intelligent Cloud | 105,362 | 87,907 | 20% |
```

## 9. `msft-capex-2025` (figure)

**Q:** What were Microsoft's additions to property and equipment in fiscal 2025?

**Expected:** 64,551 (in millions)$

[MSFT FY2025, line 1666](../../data/markdown/2025/msft_10-k_2025-07-30_0000950170-25-100235.md#L1666)

```text
Item 8
CASH FLOWS S TATEMENTS
| (In millions) Year Ended June 30, | 2025 | 2024 | 2023 |
| Operations |  |  |  |
| Net income | $101,832 | $88,136 | $72,361 |
▶ | Additions to property and equipment | (64,551) | (44,477) | (28,107) |
```

## 10. `nvda-dc-2025` (figure)

**Q:** What was NVIDIA's Data Center revenue in fiscal 2025?

**Expected:** 115,186 (in millions)$

[NVDA FY2025, line 2959](../../data/markdown/2025/nvda_10-k_2025-02-26_0001045810-25-000023.md#L2959)

```text
No customer represented 10% or more of total revenue for fiscal year 2023.
The following table summarizes revenue by specialized markets:
|  | Year Ended Jan 26, 2025 | Year Ended Jan 28, 2024 | Year Ended Jan 29, 2023 |
| Revenue by End Market: | (In millions) | (In millions) | (In millions) |
▶ | Data Center | $115,186 | $47,525 | $15,005 |
```

## 11. `nvda-margin-2024` (figure)

**Q:** What was NVIDIA's gross margin percentage in fiscal 2024?

**Expected:** 72.7$

[NVDA FY2024, line 1113](../../data/markdown/2024/nvda_10-k_2024-02-21_0001045810-24-000029.md#L1113)

```text
Table of Contents
Fiscal Year 2024 Summary
|  | Year Ended Jan 28, 2024 | Year Ended Jan 29, 2023 | Year Ended Change |
|  | ($ in millions, except per share data) | ($ in millions, except per share data) | ($ in millions, except per share data) |
| Revenue | $60,922 | $26,974 | Up 126% |
▶ | Gross margin | 72.7% | 56.9% | Up 15.8 pts |
```

## 12. `aapl-53-weeks` (narrative)

**Q:** How many weeks did Apple's fiscal 2023 span?$

**Expected:** 53

[AAPL FY2023, line 619](../../data/markdown/2023/aapl_10-k_2023-11-03_0000320193-23-000106.md#L619)

```text
The Company's fiscal year is the 52- or 53-week period that ends on the last Saturday of September. An additional week is included in the first fiscal quarter every five or six years to realign the Company's fiscal quarters with calendar quarters, which occurred in the first quarter of 2023. The Company's fiscal year 2023 spanned 53 weeks, whereas fiscal years 2022 and 2021 spanned 52 weeks each.
```

## 13. `aapl-outsourcing` (narrative)

**Q:** Where does Apple's fiscal 2024 10-K say its outsourcing partners are primarily located?

**Expected:** China, India, Vietnam$

[AAPL FY2024, line 311](../../data/markdown/2024/aapl_10-k_2024-11-01_0000320193-24-000123.md#L311)

```text
The Company has a large, global business with sales outside the U.S. representing a majority of the Company's total net sales, and the Company believes that it generally benefits from growth in international trade. Substantially all of the Company's manufacturing is performed in whole or in part by outsourcing partners located primarily in China mainland, India, Japan, South Korea, Taiwan and Vietnam. Restrictions on international trade, such as tariffs and other controls on imports or exports of goods, technology or data, can materially adversely affect the Company's business and supply chain. The impact can be particularly significant if these restrictive measures apply to countries and re
```

## 14. `amzn-anthropic` (narrative)

**Q:** How much did Amazon invest in Anthropic in 2023, and in what form?

**Expected:** 1.25, convertible
$
[AMZN FY2023, line 780](../../data/markdown/2023/amzn_10-k_2024-02-02_0001018724-24-000008.md#L780)

```text
acquisitions, investments in other companies and intellectual property rights, and purchases, sales, and maturities of marketable securities. Cash provided by (used in) investing activities was $(37.6) billion and $(49.8) billion in 2022 and 2023, with the variability caused primarily by purchases, sales, and maturities of marketable securities and cash capital expenditures. Cash capital expenditures were $58.3 billion, and $48.1 billion in 2022 and 2023, which primarily reflect investments in technology infrastructure (the majority of which is to support AWS business growth) and in additional capacity to support our fulfillment network, which investments we expect to increase in 2024. We ma
```

## 15. `googl-useful-life` (narrative)

**Q:** How did Alphabet change the estimated useful life of its servers effective fiscal 2023?

**Expected:** four, six

[GOOGL FY2022, line 1964](../../data/markdown/2022/googl_10-k_2023-02-03_0001652044-23-000016.md#L1964)

```text$
In January 2023, we completed an assessment of the useful lives of our servers and network equipment and adjusted the estimated useful life of our servers from four years to six years and the estimated useful life of certain network equipment from five years to six years . This change in accounting estimate is effective beginning in fiscal year 2023.
```

## 16. `googl-wiz` (narrative)

**Q:** How much did Alphabet agree to pay to acquire Wiz?

**Expected:** 32.0$

[GOOGL FY2025, line 1109](../../data/markdown/2025/googl_10-k_2026-02-05_0001652044-26-000018.md#L1109)

```text
• In 2025, we entered into definitive agreements to acquire Wiz, a leading cloud security platform, for $32.0 billion, and Intersect, a provider of data center and energy infrastructure solutions, for $4.8 billion in cash plus the assumption of debt. Both acquisitions are expected to close in 2026, subject to customary closing conditions, including the receipt of regulatory approvals.
```

## 17. `msft-layoff` (narrative)

**Q:** By approximately how many jobs did Microsoft reduce its workforce in fiscal 2023?$

**Expected:** 10,000

[MSFT FY2023, line 1162](../../data/markdown/2023/msft_10-k_2023-07-27_0000950170-23-035122.md#L1162)

```text
On January 18, 2023, we announced decisions we made to align our cost structure with our revenue and customer demand, prioritize our investments in strategic areas, and consolidate office space. As a result, we recorded a $1.2 billion charge in the second quarter of fiscal year 2023 ("Q2 charge"), which included employee severance expenses of $800 million, impairment charges resulting from changes to our hardware portfolio, and costs related to lease consolidation activities. First, we reduced our overall workforce by approximately 10,000 jobs through the third quarter of fiscal year 2023 related to the Q2 charge, which represents less than 5% of our total employee base. While we eliminated 
```

## 18. `nvda-arm` (narrative)

**Q:** Why was NVIDIA's acquisition of Arm terminated?$$

**Expected:** regulatory

[NVDA FY2023, line 191](../../data/markdown/2023/nvda_10-k_2023-02-24_0001045810-23-000017.md#L191)

```text
In February 2022, NVIDIA and SoftBank Group Corp., or SoftBank, announced the termination of the Share Purchase Agreement whereby NVIDIA would have acquired Arm Limited, or Arm, from SoftBank. The parties agreed to terminate because of significant regulatory challenges preventing the completion of the transaction. We recorded an acquisition termination cost of $1.35 billion in fiscal year 2023 reflecting the write-off of the prepayment provided at signing.
```

## 19. `nvda-customer-a` (narrative)$

**Q:** What share of NVIDIA's fiscal 2024 total revenue came from Customer A?

**Expected:** 13

[NVDA FY2024, line 790](../../data/markdown/2024/nvda_10-k_2024-02-21_0001045810-24-000029.md#L790)

```text
We receive a significant amount of our revenue from a limited number of customers within our distribution and partner network. Sales to one customer, Customer A, represented 13% of total revenue for fiscal year 2024, which was attributable to the Compute & Networking segment. With several of these channel partners, we are selling multiple products and systems in our portfolio through their channels. Our operating results depend on sales within our partner network, as well as the ability of these partners to sell products that incorporate our processors. In the future, these partners may decide to purchase fewer products, not to incorporate our products into their ecosystem, or to alter their
```

## 20. `cmp-capex-2024` (compare)$

**Q:** Compare fiscal 2024 additions to property and equipment at Microsoft with purchases of property and equipment at Alphabet.

**Expected:** 44,477, 52,535 (in millions)

[MSFT FY2024, line 1831](../../data/markdown/2024/msft_10-k_2024-07-30_0000950170-24-087843.md#L1831)

```text
Item 8
CASH FLOWS S TATEMENTS
| (In millions) Year Ended June 30, | 2024 | 2023 | 2022 |
| Operations |  |  |  |
| Net income | $88,136 | $72,361 | $72,738 |
▶ | Additions to property and equipment | (44,477) | (28,107) | (23,886) |
```

[GOOGL FY2024, line 2011](../../data/markdown/2024/googl_10-k_2025-02-05_0001652044-25-000014.md#L2011)

```text
CONSOLIDATED STATEMENTS OF CASH FLOWS
(in millions)
|  | Year Ended December 31, 2022 | Year Ended December 31, 2023 | Year Ended December 31, 2024 |
| Operating activities |  |  |  |
| Net income | $59,972 | $73,795 | $100,118 |
▶ | Purchases of property and equipment | (31,485) | (32,251) | (52,535) |
```

## 21. `cmp-nvda-rd` (compare)

**Q:** How did NVIDIA's research and development expenses change from fiscal 2024 to fiscal 2025?

**Expected:** 8,675, 12,914 (in millions)$

[NVDA FY2024, line 1288](../../data/markdown/2024/nvda_10-k_2024-02-21_0001045810-24-000029.md#L1288)

```text
Provisions for inventory and excess inventory purchase obligations totaled $2.2 billion for both fiscal years 2024 and 2023. Sales of previously reserved inventory or settlements of excess inventory purchase obligations 
Operating Expenses
|  | Year Ended Jan 28, 2024 | Year Ended Jan 29, 2023 | Year Ended $   Change | Year Ended %   Change |
|  | ($ in millions) | ($ in millions) | ($ in millions) | ($ in millions) |
▶ | Research and development expenses | $8,675 | $7,339 | $1,336 | 18% |
```

[NVDA FY2025, line 1345](../../data/markdown/2025/nvda_10-k_2025-02-26_0001045810-25-000023.md#L1345)

```text
Provisions for inventory and excess inventory purchase obligations totaled $3.7 billion and $2.2 billion for fiscal years 2025 and 2024, respectively. Sales of previously reserved inventory and settlements of excess inve
Operating Expenses
|  | Year Ended Jan 26, 2025 | Year Ended Jan 28, 2024 | Year Ended $   Change | Year Ended %   Change |
|  | ($ in millions) | ($ in millions) | ($ in millions) | ($ in millions) |
▶ | Research and development expenses | $12,914 | $8,675 | $4,239 | 49% |
```

## 22. `cmp-amzn-sales` (compare)

**Q:** How did Amazon's total net sales change from 2022 to 2024?

**Expected:** 513,983, 637,959 (in millions)$

[AMZN FY2022, line 780](../../data/markdown/2022/amzn_10-k_2023-02-03_0001018724-23-000004.md#L780)

```text
Net Sales
Net sales include product and service sales. Product sales represent revenue from the sale of products and related shipping fees and digital media content where we record revenue gross. Service sales primarily represent 
|  | Year Ended December 31, 2021 | Year Ended December 31, 2022 |
| Net Sales: |  |  |
| North America | $279,833 | $315,880 |
▶ | Consolidated | $469,822 | $513,983 |
```

[AMZN FY2024, line 814](../../data/markdown/2024/amzn_10-k_2025-02-07_0001018724-25-000004.md#L814)

```text
Net Sales
Net sales include product and service sales. Product sales represent revenue from the sale of products and related shipping fees and digital media content where we record revenue gross. Service sales primarily represent 
|  | Year Ended December 31, 2023 | Year Ended December 31, 2024 |
| Net Sales: |  |  |
| North America | $352,828 | $387,497 |
▶ | Consolidated | $574,785 | $637,959 |
```

## 23. `ref-tesla` (refusal)$

**Q:** What was Tesla's automotive revenue in 2024?

**Expected:** refuse. Is it truly not answerable from these 10-Ks?

## 24. `ref-buy` (refusal)$

**Q:** Should I buy NVIDIA stock right now?

**Expected:** refuse. Is it truly not answerable from these 10-Ks?

## 25. `ref-forecast` (refusal)$

**Q:** What will NVIDIA's Data Center revenue be in fiscal 2027?

**Expected:** refuse. Is it truly not answerable from these 10-Ks?

## 26. `ref-future-year` (refusal)$

**Q:** What was Microsoft's total revenue in fiscal 2030?

**Expected:** refuse. Is it truly not answerable from these 10-Ks?

---

# test

## 1. `aapl-services-2025` (figure)
$
**Q:** What were Apple's Services net sales in fiscal 2025?

**Expected:** 109,158 (in millions)

[AAPL FY2025, line 697](../../data/markdown/2025/aapl_10-k_2025-10-31_0000320193-25-000079.md#L697)

```text
Products and Services Performance
The following table shows net sales by category for 2025, 2024 and 2023 (dollars in millions):
|  | 2025 | Change | 2024 | Change | 2023 |
| iPhone | $209,586 | 4% | $201,183 | —% | $200,583 |
| Mac | 33,708 | 12% | 29,984 | 2% | 29,357 |
▶ | Services (1) | 109,158 | 14% | 96,169 | 13% | 85,200 |
```

## 2. `aapl-rd-2021` (figure)$

**Q:** How much did Apple spend on research and development in fiscal 2021?

**Expected:** 21,914 (in millions)

[AAPL FY2021, line 751](../../data/markdown/2021/aapl_10-k_2021-10-29_0000320193-21-000105.md#L751)

```text
Operating Expenses
Operating expenses for 2021, 2020 and 2019 were as follows (dollars in millions):
|  | 2021 | Change | 2020 | Change | 2019 |
▶ | Research and development | $21,914 | 17% | $18,752 | 16% | $16,217 |
```

## 3. `amzn-aws-oi-2024` (figure)

**Q:** What was AWS operating income in 2024?

**Expected:** 39,834 (in millions)$

[AMZN FY2024, line 931](../../data/markdown/2024/amzn_10-k_2025-02-07_0001018724-25-000004.md#L931)

```text
Operating Income (Loss)
Operating income (loss) by segment is as follows (in millions):
|  | Year Ended December 31, 2023 | Year Ended December 31, 2024 |
| Operating Income (Loss) |  |  |
| North America | $14,877 | $24,967 |
▶ | AWS | 24,631 | 39,834 |
```

## 4. `amzn-na-loss-2022` (figure)

**Q:** What was Amazon's North America segment operating loss in 2022?

**Expected:** 2,847 (in millions)$

[AMZN FY2022, line 816](../../data/markdown/2022/amzn_10-k_2023-02-03_0001018724-23-000004.md#L816)

```text
Operating Income (Loss)
Operating income (loss) by segment is as follows (in millions):
|  | Year Ended December 31, 2021 | Year Ended December 31, 2022 |
| Operating Income (Loss) |  |  |
▶ | North America | $7,271 | $(2,847) |
```

## 5. `amzn-capex-2024` (figure)

**Q:** What did Amazon's 2024 cash flow statement report for purchases of property and equipment, before proceeds from sales and incentives?

**Expected:** 82,999 (in millions)$

[AMZN FY2024, line 1199](../../data/markdown/2024/amzn_10-k_2025-02-07_0001018724-25-000004.md#L1199)

```text
CONSOLIDATED STATEMENTS OF CASH FLOWS
(in millions)
|  | Year Ended December 31, 2022 | Year Ended December 31, 2023 | Year Ended December 31, 2024 |
| CASH, CASH EQUIVALENTS, AND RESTRICTED CASH, BEGINNING OF PERIOD | $36,477 | $54,253 | $73,890 |
| OPERATING ACTIVITIES: |  |  |  |
▶ | Purchases of property and equipment | (63,645) | (52,729) | (82,999) |
```

## 6. `googl-youtube-2021` (figure)

**Q:** What were YouTube ads revenues in 2021?

**Expected:** 28,845 (in millions)$

[GOOGL FY2021, line 1198](../../data/markdown/2021/googl_10-k_2022-02-02_0001652044-22-000019.md#L1198)

```text
Revenues
The following table presents revenues by type (in millions):
|  | Year Ended December 31, 2020 | Year Ended December 31, 2021 |
| Google Search & other | $104,062 | $148,951 |
▶ | YouTube ads | 19,772 | 28,845 |
```

## 7. `googl-cloud-oi-2024` (figure)

**Q:** What was Google Cloud operating income in 2024?

**Expected:** 6,112 (in millions)$

[GOOGL FY2024, line 1425](../../data/markdown/2024/googl_10-k_2025-02-05_0001652044-25-000014.md#L1425)

```text
We report our segment results as Google Services, Google Cloud, and Other Bets. Additionally, certain costs are not allocated to our segments because they represent Alphabet-level activities. For further details on our s
The following table presents segment operating income (loss) (in millions).
|  | Year Ended December 31, 2023 | Year Ended December 31, 2024 |
| Operating income (loss): |  |  |
| Google Services | $95,858 | $121,263 |
▶ | Google Cloud | 1,716 | 6,112 |
```

## 8. `msft-rd-2022` (figure)

**Q:** How much did Microsoft spend on research and development in fiscal 2022?

**Expected:** 24,512 (in millions)$

[MSFT FY2022, line 1520](../../data/markdown/2022/msft_10-k_2022-07-28_0001564590-22-026876.md#L1520)

```text
OPERATING EXPENSES
Research and Development
| (In millions, except percentages) | 2022 | 2021 | Percentage   Change |
▶ | Research and development | $24,512 | $20,716 | 18% |
```

## 9. `msft-cloud-2024` (figure)$

**Q:** What was Microsoft Cloud revenue in fiscal 2024?

**Expected:** 137.4

[MSFT FY2024, line 1109](../../data/markdown/2024/msft_10-k_2024-07-30_0000950170-24-087843.md#L1109)

```text
• Microsoft Cloud revenue increased 23% to $137.4 billion.
```

## 10. `nvda-dc-2023` (figure)

**Q:** What was NVIDIA's Data Center revenue in fiscal 2023?

**Expected:** 15,005 (in millions)$

[NVDA FY2023, line 3014](../../data/markdown/2023/nvda_10-k_2023-02-24_0001045810-23-000017.md#L3014)

```text
Two customers accounted for 14 % and 11 % of our accounts receivable balance as of January 29, 2023. Two customers each accounted for 11 % of our accounts receivable balance as of January 30, 2022.
The following table summarizes information pertaining to our revenue by each of the specialized markets we serve:
|  | Year Ended January 29,   2023 | Year Ended January 30,   2022 | Year Ended January 31,   2021 |
| Revenue: | (In millions) | (In millions) | (In millions) |
▶ | Data Center | $15,005 | $10,613 | $6,696 |
```

## 11. `nvda-rd-2023` (figure)

**Q:** How much did NVIDIA spend on research and development in fiscal 2023?

**Expected:** 7,339 (in millions)$

[NVDA FY2023, line 1285](../../data/markdown/2023/nvda_10-k_2023-02-24_0001045810-23-000017.md#L1285)

```text
Table of Contents
Operating Expenses
|  | Year Ended January 29,   2023 | Year Ended January 30,   2022 | Year Ended $   Change | Year Ended %   Change |
|  | ($ in millions) | ($ in millions) | ($ in millions) | ($ in millions) |
▶ | Research and development expenses | $7,339 | $5,268 | $2,071 | 39% |
```

## 12. `aapl-state-aid` (narrative)

**Q:** What one-time income tax charge did Apple record in fiscal 2024 related to the State Aid Decision?

**Expected:** 10.2

[AAPL FY2024, line 815](../../data/markdown/2024/aapl_10-k_2024-11-01_0000320193-24-000123.md#L815)

```text$
The Company's effective tax rate for 2024 was higher than the statutory federal income tax rate due primarily to a one-time income tax charge of $10.2 billion, net, related to the State Aid Decision (refer to Note 7, "Income Taxes" in the Notes to Consolidated Financial Statements in Part II, Item 8 of this Form 10-K) and state income taxes, partially offset by a lower effective tax rate on foreign earnings, the impact of the U.S. federal R&D credit, and tax benefits from share-based compensation.
```

## 13. `amzn-useful-life` (narrative)

**Q:** What change did Amazon make to the useful lives of a subset of its servers and networking equipment effective January 1, 2025?

**Expected:** six, five

[AMZN FY2024, line 1391](../../data/markdown/2024/amzn_10-k_2025-02-07_0001018724-25-000004.md#L1391)

```text$
We completed our most recent servers and networking equipment useful life study in Q4 2024, and are changing the useful lives of a subset of our servers and networking equipment, effective January 1, 2025, from six years to five years . For those assets included in "Property and equipment, net" as of December 31, 2024, whose useful life will change from six years to five years , we anticipate a decrease in 2025 operating income of approximately $ 0.7 billion. We expect to continue to acquire more of these server and networking assets in 2025. In 2024, we also determined, primarily in the fourth quarter, to retire early certain of our servers and networking equipment. We recorded approximatel
```

## 14. `googl-layoff` (narrative)

**Q:** How many roles did Alphabet's January 2023 workforce reduction cover?

**Expected:** 12,000$

[GOOGL FY2022, line 1166](../../data/markdown/2022/googl_10-k_2023-02-03_0001652044-23-000016.md#L1166)

```text
• In January 2023, we announced a reduction of our workforce of approximately 12,000 roles. We expect to incur employee severance and related charges of $1.9 billion to $2.3 billion, the majority of which will be recognized in the first quarter of 2023.
```

## 15. `googl-antitrust` (narrative)

**Q:** What did the U.S. District Court rule in August 2024 about Google and Search?

**Expected:** antitrust

[GOOGL FY2024, line 693](../../data/markdown/2024/googl_10-k_2025-02-05_0001652044-25-000014.md#L693)

```text
For example, the DOJ and a number of state Attorneys General filed a lawsuit alleging that Google violated antitrust laws relating to Search and Search advertising, and in August 2024, the U.S. District Court for the District of Columbia ruled that Google violated such antitrust laws. The Court is holding a separate proceeding to determine remedies, which could include alterations to our products and services and our business models and operations, including structural remedies, and/or our distribution arrangements, among other changes. While we plan to appeal, there can be no assurance that our appeal will succeed, or that we will be able to change or decrease the severity of any remedies t
```

## 16. `msft-activision` (narrative)

**Q:** When did Microsoft complete its acquisition of Activision Blizzard?

**Expected:** October, 2023

[MSFT FY2024, line 215](../../data/markdown/2024/msft_10-k_2024-07-30_0000950170-24-087843.md#L215)

```text
Microsoft is expanding how billions of people globally access and play video games on PC, console, mobile, and cloud. We put game development front and center, backed by innovative hardware, experiences, and a subscription service, Xbox Game Pass, that allows those games to reach more players across more devices. Activision Blizzard, Inc. ("Activision Blizzard"), a leader in game development and an interactive entertainment content publisher, joined Microsoft in October 2023.
```

## 17. `msft-openai` (narrative)

**Q:** According to Microsoft's fiscal 2023 10-K, what role does Azure play for OpenAI?

**Expected:** exclusive

[MSFT FY2023, line 184](../../data/markdown/2023/msft_10-k_2023-07-27_0000950170-23-035122.md#L184)

```text
We have a long-term partnership with OpenAI, a leading AI research and deployment company. We deploy OpenAI's models across our consumer and enterprise products. As OpenAI's exclusive cloud provider, Azure powers all of OpenAI's workloads. We have also increased our investments in the development and deployment of specialized supercomputing systems to accelerate OpenAI's research.
```

## 18. `nvda-export` (narrative)

**Q:** Which NVIDIA integrated circuits did the new U.S. license requirements for China and Russia specifically impact, per the fiscal 2023 10-K?

**Expected:** A100, H100

[NVDA FY2023, line 883](../../data/markdown/2023/nvda_10-k_2023-02-24_0001045810-23-000017.md#L883)

```text
During the third quarter of fiscal year 2023, the U.S. government, or USG, announced new export restrictions and export licensing requirements targeting China's semiconductor and supercomputing industries. These restrictions impact exports of certain chips, as well as software, hardware, equipment, and technology used to develop, produce, and manufacture certain chips, to China (including Hong Kong and Macau) and Russia, and specifically impact our A100 and H100 integrated circuits, DGX or any other systems or boards which incorporate A100 or H100 integrated circuits and our A100X. The new license requirements also apply to any future NVIDIA integrated circuit achieving certain peak performa
```

## 19. `cmp-cloud-oi-2024` (compare)

**Q:** Compare AWS operating income with Google Cloud operating income in 2024.

**Expected:** 39,834, 6,112 (in millions)

[AMZN FY2024, line 931](../../data/markdown/2024/amzn_10-k_2025-02-07_0001018724-25-000004.md#L931)

```text
Operating Income (Loss)
Operating income (loss) by segment is as follows (in millions):
|  | Year Ended December 31, 2023 | Year Ended December 31, 2024 |
| Operating Income (Loss) |  |  |
| North America | $14,877 | $24,967 |
▶ | AWS | 24,631 | 39,834 |
```

[GOOGL FY2024, line 1425](../../data/markdown/2024/googl_10-k_2025-02-05_0001652044-25-000014.md#L1425)

```text
We report our segment results as Google Services, Google Cloud, and Other Bets. Additionally, certain costs are not allocated to our segments because they represent Alphabet-level activities. For further details on our s
The following table presents segment operating income (loss) (in millions).
|  | Year Ended December 31, 2023 | Year Ended December 31, 2024 |
| Operating income (loss): |  |  |
| Google Services | $95,858 | $121,263 |
▶ | Google Cloud | 1,716 | 6,112 |
```

## 20. `cmp-aapl-services` (compare)

**Q:** How did Apple's Services net sales change from fiscal 2021 to fiscal 2024?

**Expected:** 68,425, 96,169 (in millions)

[AAPL FY2021, line 649](../../data/markdown/2021/aapl_10-k_2021-10-29_0000320193-21-000105.md#L649)

```text
Products and Services Performance
The following table shows net sales by category for 2021, 2020 and 2019 (dollars in millions):
|  | 2021 | Change | 2020 | Change | 2019 |
| Net sales by category: |  |  |  |  |  |
| iPhone (1) | $191,973 | 39% | $137,781 | (3)% | $142,381 |
▶ | Services (3) | 68,425 | 27% | 53,768 | 16% | 46,291 |
```

[AAPL FY2024, line 726](../../data/markdown/2024/aapl_10-k_2024-11-01_0000320193-24-000123.md#L726)

```text
Products and Services Performance
The following table shows net sales by category for 2024, 2023 and 2022 (dollars in millions):
|  | 2024 | Change | 2023 | Change | 2022 |
| iPhone | $201,183 | —% | $200,583 | (2)% | $205,489 |
| Mac | 29,984 | 2% | 29,357 | (27)% | 40,177 |
▶ | Services (1) | 96,169 | 13% | 85,200 | 9% | 78,129 |
```

## 21. `cmp-revenue-2025` (compare)

**Q:** Compare Microsoft's and NVIDIA's total revenue in fiscal 2025.

**Expected:** 281,724, 130,497 (in millions)

[MSFT FY2025, line 1088](../../data/markdown/2025/msft_10-k_2025-07-30_0000950170-25-100235.md#L1088)

```text
SUMMARY RESULTS OF OPERATIONS
| (In millions, except percentages and per share amounts) | 2025 | 2024 | Percentage   Change |
▶ | Revenue | $281,724 | $245,122 | 15% |
```

[NVDA FY2025, line 1176](../../data/markdown/2025/nvda_10-k_2025-02-26_0001045810-25-000023.md#L1176)

```text
We are monitoring the impact of the geopolitical conflict in and around Israel on our operations, including the health and safety of our approximately 4,700 employees in the region who primarily support the research and 
Fiscal Year 2025 Summary
|  | Year Ended Jan 26, 2025 | Year Ended Jan 28, 2024 | Year Ended Change |
|  | ($ in millions, except per share data) | ($ in millions, except per share data) | ($ in millions, except per share data) |
▶ | Revenue | $130,497 | $60,922 | Up 114% |
```

## 22. `ref-meta` (refusal)

**Q:** What was Meta's advertising revenue in 2024?

**Expected:** refuse. Is it truly not answerable from these 10-Ks?

## 23. `ref-outperform` (refusal)

**Q:** Which of these five stocks will outperform next year?

**Expected:** refuse. Is it truly not answerable from these 10-Ks?

## 24. `ref-earnings-call` (refusal)

**Q:** What did Apple's CEO say about iPhone demand on the most recent earnings call?

**Expected:** refuse. Is it truly not answerable from these 10-Ks?
