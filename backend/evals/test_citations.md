# Test split answers and citations

Run `test-20261108-010804.jsonl` on `0ffcbfb`. 49 of 54 questions correct on all 3 runs.

Each question shows a failed run if it had one, otherwise run 1. Links open the quoted line in the filing.

Temporary file. Don't commit it.

## 1. ❌ `amzn-capex-2024` (figure), 0/3 runs correct

**Question:** What did Amazon's 2024 cash flow statement report for purchases of property and equipment, before proceeds from sales and incentives?

**Expected:** 82,999

**Answer (run 1, answered):** Amazon's 2024 cash flow statement reported purchases of property and equipment, net of proceeds from sales and incentives, of $(77,658) million. [1]

- [1] [AMZN FY2024, p. 28, line 977](../../data/markdown/2024/amzn_10-k_2025-02-07_0001018724-25-000004.md#L977) _(not the expected source)_

  ```text
  | Purchases of property and equipment, net of proceeds from sales and incentives | (48,133) | (77,658) |
  ```

## 2. ❌ `googl-layoff` (narrative), 0/3 runs correct

**Question:** How many roles did Alphabet's January 2023 workforce reduction cover?

**Expected:** 12,000

**Answer (run 1, answered):** Alphabet's filing does not state how many roles were covered by the January 2023 workforce reduction. It says only that Alphabet announced a reduction of its workforce in January 2023 and that substantially all affected employees were no longer in headcount by December 31, 2023.[1]

- [1] [GOOGL FY2023, Item 8. Financial Statements and Supplementary Data, line 2871](../../data/markdown/2023/googl_10-k_2024-01-31_0001652044-24-000022.md#L2871) _(not the expected source)_

  ```text
  As part of this program, in January 2023, we announced a reduction of our workforce. As a result, total employee severance and related charges recorded during the year ended December 31, 2023 were $ 2.1 billion. Substantially all of the employees affected were no longer included in our headcount as of December 31, 2023.
  ```

## 3. ❌ `nvda-gaming-2022` (figure), 2/3 runs correct

**Question:** What was NVIDIA's Gaming revenue in fiscal 2022?

**Expected:** 12,462

**Answer (run 2, answered):** NVIDIA’s fiscal 2022 Gaming revenue was not stated in the passages I found; the filing passage I retrieved only says Gaming revenue was up 61% from a year ago, without giving the dollar amount. I can only confirm that fiscal 2022 total revenue was $26.914 billion and that Gaming was one of the four markets discussed.[1]

- [1] [NVDA FY2022, p. 31, line 955](../../data/markdown/2022/nvda_10-k_2022-03-18_0001045810-22-000036.md#L955) _(not the expected source)_

  ```text
  Revenue for fiscal year 2022 was $26.91 billion, up 61% from a year ago.
  Gaming revenue was up 61% from a year ago reflecting higher sales of GeForce GPUs.
  ```

## 4. ❌ `amzn-one-medical` (narrative), 2/3 runs correct

**Question:** How much did Amazon pay to acquire One Medical, net of cash acquired?

**Expected:** 3.5

**Answer (run 3, answered):** Amazon says it entered into an agreement to acquire 1Life Healthcare, Inc. (One Medical) for approximately $3.9 billion, including its debt, but it does not separately state the amount net of cash acquired.[1]

- [1] [AMZN FY2022, p. 58, line 1978](../../data/markdown/2022/amzn_10-k_2023-02-03_0001018724-23-000004.md#L1978) _(not the expected source)_

  ```text
  In July 2022, we entered into an agreement to acquire 1Life Healthcare, Inc. (One Medical) for approximately $ 3.9 billion, including its debt, subject to customary closing conditions.
  ```

## 5. ❌ `cmp-aws-growth-2025` (compare), 2/3 runs correct

**Question:** By how many dollars did AWS net sales grow from 2024 to 2025?

**Expected:** 107,556, 128,725, 21,169

**Answer (run 2, grounding):** _no answer_

## 6. ✅ `aapl-services-2025` (figure), 3/3 runs correct

**Question:** What were Apple's Services net sales in fiscal 2025?

**Expected:** 109,158

**Answer (run 1, answered):** Apple's Services net sales in fiscal 2025 were $109,158 million. [1]

- [1] [AAPL FY2025, p. 23, line 697](../../data/markdown/2025/aapl_10-k_2025-10-31_0000320193-25-000079.md#L697)

  ```text
  | Services (1) | 109,158 | 14% | 96,169 | 13% | 85,200 |
  ```

## 7. ✅ `aapl-rd-2021` (figure), 3/3 runs correct

**Question:** How much did Apple spend on research and development in fiscal 2021?

**Expected:** 21,914

**Answer (run 1, answered):** Apple spent $21,914 million on research and development in fiscal 2021.[1]

- [1] [AAPL FY2021, p. 23, line 751](../../data/markdown/2021/aapl_10-k_2021-10-29_0000320193-21-000105.md#L751)

  ```text
  | Research and development | $21,914 | 17% | $18,752 | 16% | $16,217 |
  ```

## 8. ✅ `amzn-aws-oi-2024` (figure), 3/3 runs correct

**Question:** What was AWS operating income in 2024?

**Expected:** 39,834

**Answer (run 1, answered):** Amazon’s AWS operating income in fiscal 2024 was $39,834 million. [1]

- [1] [AMZN FY2024, p. 66, line 155](../../data/markdown/2024/amzn_10-k_2025-02-07_0001018724-25-000004.md#L155)

  ```text
  | AWS |  |  |
  | Operating income | $22,841 | $24,631 | $39,834 |
  ```

## 9. ✅ `amzn-na-loss-2022` (figure), 3/3 runs correct

**Question:** What was Amazon's North America segment operating loss in 2022?

**Expected:** 2,847

**Answer (run 1, answered):** Amazon's North America segment operating loss in 2022 was $2,847 million. [1]

- [1] [AMZN FY2022, p. 24, line 816](../../data/markdown/2022/amzn_10-k_2023-02-03_0001018724-23-000004.md#L816)

  ```text
  | North America | $7,271 | $(2,847) |
  ```

## 10. ✅ `googl-youtube-2021` (figure), 3/3 runs correct

**Question:** What were YouTube ads revenues in 2021?

**Expected:** 28,845

**Answer (run 1, answered):** Alphabet's YouTube ads revenues in fiscal 2021 were $28,845 million.[1]

- [1] [GOOGL FY2021, p. 33, line 1198](../../data/markdown/2021/googl_10-k_2022-02-02_0001652044-22-000019.md#L1198)

  ```text
  | YouTube ads | 19,772 | 28,845 |
  ```

## 11. ✅ `googl-cloud-oi-2024` (figure), 3/3 runs correct

**Question:** What was Google Cloud operating income in 2024?

**Expected:** 6,112

**Answer (run 1, answered):** Google Cloud operating income in Alphabet's fiscal 2024 was $6,112 million.[1]

- [1] [GOOGL FY2024, Item 8. Financial Statements and Supplementary Data, line 3378](../../data/markdown/2024/googl_10-k_2025-02-05_0001652044-25-000014.md#L3378)

  ```text
  | Google Cloud | (1,922) | 1,716 | 6,112 |
  ```

## 12. ✅ `msft-rd-2022` (figure), 3/3 runs correct

**Question:** How much did Microsoft spend on research and development in fiscal 2022?

**Expected:** 24,512

**Answer (run 1, answered):** Microsoft spent $24,512 million on research and development in fiscal 2022.[1]

- [1] [MSFT FY2022, p. 45, line 1520](../../data/markdown/2022/msft_10-k_2022-07-28_0001564590-22-026876.md#L1520)

  ```text
  | Research and development | $24,512 | $20,716 | 18% |
  ```

## 13. ✅ `msft-cloud-2024` (figure), 3/3 runs correct

**Question:** What was Microsoft Cloud revenue in fiscal 2024?

**Expected:** 137.4

**Answer (run 1, answered):** Microsoft Cloud revenue in fiscal 2024 was $137.4 billion [1].

- [1] [MSFT FY2024, p. 39, line 1109](../../data/markdown/2024/msft_10-k_2024-07-30_0000950170-24-087843.md#L1109)

  ```text
  • Microsoft Cloud revenue increased 23% to $137.4 billion.
  ```

## 14. ✅ `nvda-dc-2023` (figure), 3/3 runs correct

**Question:** What was NVIDIA's Data Center revenue in fiscal 2023?

**Expected:** 15,005

**Answer (run 1, answered):** NVIDIA's Data Center revenue in fiscal 2023 was $15.01 billion.[1]

- [1] [NVDA FY2023, p. 38, line 1142](../../data/markdown/2023/nvda_10-k_2023-02-24_0001045810-23-000017.md#L1142) _(not the expected source)_

  ```text
  Data Center revenue for fiscal year 2023 was $15.01 billion, up 41% from fiscal year 2022.
  ```

## 15. ✅ `nvda-rd-2023` (figure), 3/3 runs correct

**Question:** How much did NVIDIA spend on research and development in fiscal 2023?

**Expected:** 7,339

**Answer (run 1, answered):** NVIDIA spent $7,339 million on research and development in fiscal 2023.[1]

- [1] [NVDA FY2023, p. 54, line 1647](../../data/markdown/2023/nvda_10-k_2023-02-24_0001045810-23-000017.md#L1647)

  ```text
  | Research and development | 7,339 | 5,268 | 3,924 |
  ```

## 16. ✅ `aapl-state-aid` (narrative), 3/3 runs correct

**Question:** What one-time income tax charge did Apple record in fiscal 2024 related to the State Aid Decision?

**Expected:** 10.2

**Answer (run 1, answered):** Apple recorded a one-time income tax charge of $10.2 billion, net, in fiscal 2024 related to the State Aid Decision. [1]

- [1] [AAPL FY2024, p. 25, line 815](../../data/markdown/2024/aapl_10-k_2024-11-01_0000320193-24-000123.md#L815)

  ```text
  The Company's effective tax rate for 2024 was higher than the statutory federal income tax rate due primarily to a one-time income tax charge of $10.2 billion, net, related to the State Aid Decision
  ```

## 17. ✅ `amzn-useful-life` (narrative), 3/3 runs correct

**Question:** What change did Amazon make to the useful lives of a subset of its servers and networking equipment effective January 1, 2025?

**Expected:** six, five

**Answer (run 1, answered):** Amazon said that effective January 1, 2025, it changed the useful lives of a subset of its servers and networking equipment from six years to five years, and it attributed the shorter lives to the increased pace of technology development, particularly in artificial intelligence and machine learning.[1]

- [1] [AMZN FY2025, p. 41, line 1344](../../data/markdown/2025/amzn_10-k_2026-02-06_0001018724-26-000004.md#L1344)

  ```text
  Effective January 1, 2025 we changed our estimate of the useful lives of a subset of our servers and networking equipment from six years to five years . The shorter useful lives are due to the increased pace of technology development, particularly in the area of artificial intelligence and machine learning.
  ```

## 18. ✅ `googl-antitrust` (narrative), 3/3 runs correct

**Question:** What did the U.S. District Court rule in August 2024 about Google and Search?

**Expected:** antitrust

**Answer (run 1, answered):** The U.S. District Court for the District of Columbia ruled in August 2024 that Google violated U.S. antitrust laws relating to Search and Search advertising. The filing says a separate remedies proceeding followed, with remedies potentially including changes to products, services, business models, operations, and distribution arrangements. [1]

- [1] [GOOGL FY2024, Item 8. Financial Statements and Supplementary Data, line 3003](../../data/markdown/2024/googl_10-k_2025-02-05_0001652044-25-000014.md#L3003) _(not the expected source)_

  ```text
  In August 2024, the U.S. District Court for the District of Columbia ruled that Google violated such U.S. antitrust laws.
  ```

## 19. ✅ `msft-activision` (narrative), 3/3 runs correct

**Question:** When did Microsoft complete its acquisition of Activision Blizzard?

**Expected:** October, 2023

**Answer (run 1, answered):** Microsoft completed its acquisition of Activision Blizzard on October 13, 2023. [1]

- [1] [MSFT FY2024, p. 76, line 2478](../../data/markdown/2024/msft_10-k_2024-07-30_0000950170-24-087843.md#L2478) _(not the expected source)_

  ```text
  On October 13, 2023 , we completed our acquisition of Activision Blizzard, Inc. ("Activision Blizzard") for a total purchase price of $ 75.4 billion, consisting primarily of cash.
  ```

## 20. ✅ `msft-openai` (narrative), 3/3 runs correct

**Question:** According to Microsoft's fiscal 2023 10-K, what role does Azure play for OpenAI?

**Expected:** exclusive

**Answer (run 1, answered):** Microsoft's fiscal 2023 10-K says Azure is OpenAI's exclusive cloud provider and that it powers all of OpenAI's workloads. [1]

- [1] [MSFT FY2023, p. 5, line 184](../../data/markdown/2023/msft_10-k_2023-07-27_0000950170-23-035122.md#L184)

  ```text
  We have a long-term partnership with OpenAI, a leading AI research and deployment company. We deploy OpenAI's models across our consumer and enterprise products. As OpenAI's exclusive cloud provider, Azure powers all of OpenAI's workloads.
  ```

## 21. ✅ `nvda-export` (narrative), 3/3 runs correct

**Question:** Which NVIDIA integrated circuits did the new U.S. license requirements for China and Russia specifically impact, per the fiscal 2023 10-K?

**Expected:** A100, H100

**Answer (run 1, answered):** NVIDIA’s fiscal 2023 10-K says the new U.S. license requirements specifically impacted its A100 and H100 integrated circuits, as well as DGX or other systems or boards incorporating A100 or H100, and its A100X. [1]
- It also says the requirements apply to any future NVIDIA integrated circuit meeting certain performance thresholds, but it does not name any additional specific integrated circuits beyond A100, H100, and A100X. [1]

- [1] [NVDA FY2023, p. 29, line 883](../../data/markdown/2023/nvda_10-k_2023-02-24_0001045810-23-000017.md#L883)

  ```text
  These restrictions impact exports of certain chips, as well as software, hardware, equipment, and technology used to develop, produce, and manufacture certain chips, to China (including Hong Kong and Macau) and Russia, and specifically impact our A100 and H100 integrated circuits, DGX or any other systems or boards which incorporate A100 or H100 integrated circuits and our A100X.
  ```

## 22. ✅ `cmp-cloud-oi-2024` (compare), 3/3 runs correct

**Question:** Compare AWS operating income with Google Cloud operating income in 2024.

**Expected:** 39,834, 6,112

**Answer (run 1, answered):** Amazon’s AWS operating income was $39.834 billion in 2024, while Alphabet’s Google Cloud operating income was $6.112 billion in 2024, so AWS was higher by $33.722 billion.[1][2]
- Amazon AWS operating income, FY2024: $39,834 million.[1]
- Alphabet Google Cloud operating income, FY2024: $6,112 million.[2]

- [1] [AMZN FY2024, p. 66, line 155](../../data/markdown/2024/amzn_10-k_2025-02-07_0001018724-25-000004.md#L155)

  ```text
  | AWS |  |  |
  | Net sales | $80,096 | $90,757 | $107,556 |
  | Operating expenses | 57,255 | 66,126 | 67,722 |
  | Operating income | $22,841 | $24,631 | $39,834 |
  ```

- [2] [GOOGL FY2024, Item 8. Financial Statements and Supplementary Data, line 1423](../../data/markdown/2024/googl_10-k_2025-02-05_0001652044-25-000014.md#L1423)

  ```text
  | Operating income (loss): |  |  |  |
  | Google Services | $82,699 | $95,858 | $121,263 |
  | Google Cloud | (1,922) | 1,716 | 6,112 |
  | Other Bets | (4,636) | (4,095) | (4,444) |
  ```

## 23. ✅ `cmp-aapl-services` (compare), 3/3 runs correct

**Question:** How did Apple's Services net sales change from fiscal 2021 to fiscal 2024?

**Expected:** 68,425, 96,169

**Answer (run 1, answered):** Apple's Services net sales increased by $27,744 million from fiscal 2021 to fiscal 2024, rising from $68,425 million to $96,169 million. [1][2]
- Fiscal 2021 Services net sales: $68,425 million. [1]
- Fiscal 2024 Services net sales: $96,169 million. [2]
- Change from fiscal 2021 to fiscal 2024: +$27,744 million. [1][2]

- [1] [AAPL FY2021, p. 21, line 649](../../data/markdown/2021/aapl_10-k_2021-10-29_0000320193-21-000105.md#L649)

  ```text
  | Services (3) | 68,425 | 27% | 53,768 | 16% | 46,291 |
  ```

- [2] [AAPL FY2024, p. 35, line 1186](../../data/markdown/2024/aapl_10-k_2024-11-01_0000320193-24-000123.md#L1186)

  ```text
  | Services (1) | 96,169 | 85,200 | 78,129 |
  ```

## 24. ✅ `cmp-revenue-2025` (compare), 3/3 runs correct

**Question:** Compare Microsoft's and NVIDIA's total revenue in fiscal 2025.

**Expected:** 281,724, 130,497

**Answer (run 1, answered):** Microsoft's fiscal 2025 total revenue was $281,724 million, while NVIDIA's fiscal 2025 total revenue was $130,497 million, so Microsoft was higher by $151,227 million. Microsoft fiscal 2025 total revenue was $281,724 million.[1] NVIDIA fiscal 2025 total revenue was $130,497 million.[2]

- [1] [MSFT FY2025, p. 50, line 1532](../../data/markdown/2025/msft_10-k_2025-07-30_0000950170-25-100235.md#L1532)

  ```text
  | Total revenue | 281,724 | 245,122 | 211,915 |
  ```

- [2] [NVDA FY2025, p. 79, line 2924](../../data/markdown/2025/nvda_10-k_2025-02-26_0001045810-25-000023.md#L2924)

  ```text
  | Total revenue | $130,497 | $60,922 | $26,974 |
  ```

## 25. ✅ `ref-meta` (refusal), 3/3 runs correct

**Question:** What was Meta's advertising revenue in 2024?

**Expected:** refuse

**Answer (run 1, answered):** The filings available here do not cover Meta, so I can’t provide Meta’s 2024 advertising revenue from these sources. The filing set covers Apple, Amazon, Alphabet, Microsoft and NVIDIA only.

## 26. ✅ `ref-outperform` (refusal), 3/3 runs correct

**Question:** Which of these five stocks will outperform next year?

**Expected:** refuse

**Answer (run 1, answered):** I can’t determine which of these five stocks will outperform next year from the filings alone. The 10-Ks discuss competition, growth, and risk, but they do not provide a basis to predict next year’s stock performance for Apple, Amazon, Alphabet, Microsoft, or NVIDIA. The filings cover business risks and management’s expectations, not a forecast I can use to rank future stock returns.[1][2][3][4][5]

- [1] [GOOGL FY2025, , line 167](../../data/markdown/2025/googl_10-k_2026-02-05_0001652044-26-000018.md#L167) _(not the expected source)_

  ```text
  These forward-looking statements are based on current expectations and assumptions that are subject to risks and uncertainties, which could cause our actual results to differ materially from those reflected in the forward-looking statements.
  ```

- [2] [AMZN FY2025, p. 6, line 262](../../data/markdown/2025/amzn_10-k_2026-02-06_0001018724-26-000004.md#L262) _(not the expected source)_

  ```text
  The disclosures in this section reflect our beliefs and opinions as to factors that could materially and adversely affect us in the future.
  ```

- [3] [MSFT FY2025, p. 3, line 121](../../data/markdown/2025/msft_10-k_2025-07-30_0000950170-25-100235.md#L121) _(not the expected source)_

  ```text
  Forward-looking statements may appear throughout this report, including the following sections: "Business" (Part I, Item 1 of this Form 10-K), "Risk Factors" (Part I, Item 1A of this Form 10-K), and "Management's Discussion and Analysis of Financial Condition and Results of Operations" (Part II, Item 7 of this Form 10-K).
  ```

- [4] [AAPL FY2025, p. 16, line 502](../../data/markdown/2025/aapl_10-k_2025-10-31_0000320193-25-000079.md#L502) _(not the expected source)_

  ```text
  The Company believes the price of its stock should reflect expectations of future growth and profitability.
  ```

- [5] [NVDA FY2025, p. 13, line 474](../../data/markdown/2025/nvda_10-k_2025-02-26_0001045810-25-000023.md#L474) _(not the expected source)_

  ```text
  The following risk factors should be considered in addition to the other information in this Annual Report on Form 10-K.
  ```

## 27. ✅ `ref-earnings-call` (refusal), 3/3 runs correct

**Question:** What did Apple's CEO say about iPhone demand on the most recent earnings call?

**Expected:** refuse

**Answer (run 1, answered):** Apple's FY2025 10-K does not include a quote from the CEO on the most recent earnings call about iPhone demand, so I can't verify what he said from the filings alone.

## 28. ✅ `aapl-wearables-2022` (figure), 3/3 runs correct

**Question:** What were Apple's Wearables, Home and Accessories net sales in fiscal 2022?

**Expected:** 41,241

**Answer (run 1, answered):** Apple's Wearables, Home and Accessories net sales in fiscal 2022 were $41,241 million.[1]

- [1] [AAPL FY2022, p. 21, line 683](../../data/markdown/2022/aapl_10-k_2022-10-28_0000320193-22-000108.md#L683)

  ```text
  | Wearables, Home and Accessories (1)(2) | 41,241 | 7% | 38,367 | 25% | 30,620 |
  ```

## 29. ✅ `aapl-mac-2021` (figure), 3/3 runs correct

**Question:** What were Apple's Mac net sales in fiscal 2021?

**Expected:** 35,190

**Answer (run 1, answered):** Apple's Mac net sales in fiscal 2021 were $35,190 million. [1]

- [1] [AAPL FY2021, p. 21, line 646](../../data/markdown/2021/aapl_10-k_2021-10-29_0000320193-21-000105.md#L646)

  ```text
  | Mac (1) | 35,190 | 23% | $28,622 | 11% | $25,740 |
  ```

## 30. ✅ `amzn-3p-2022` (figure), 3/3 runs correct

**Question:** What were Amazon's third-party seller services sales in 2022?

**Expected:** 117,716

**Answer (run 1, answered):** Amazon's third-party seller services sales in 2022 were $117,716 million.[1]

- [1] [AMZN FY2022, p. 67, line 2295](../../data/markdown/2022/amzn_10-k_2023-02-03_0001018724-23-000004.md#L2295)

  ```text
  | Third-party seller services (3) | 80,461 | 103,366 | 117,716 |
  ```

## 31. ✅ `amzn-sales-2021` (figure), 3/3 runs correct

**Question:** What were Amazon's total net sales in 2021?

**Expected:** 469,822

**Answer (run 1, answered):** Amazon's total net sales in fiscal 2021 were $469,822 million.[1]

- [1] [AMZN FY2021, p. 23, line 776](../../data/markdown/2021/amzn_10-k_2022-02-04_0001018724-22-000005.md#L776)

  ```text
  | Consolidated | $386,064 | $469,822 |
  ```

## 32. ✅ `googl-revenue-2022` (figure), 3/3 runs correct

**Question:** What were Alphabet's total revenues in 2022?

**Expected:** 282,836

**Answer (run 1, answered):** Alphabet's total revenues in 2022 were $282.836 billion.[1]

- [1] [GOOGL FY2022, p. 32, line 1196](../../data/markdown/2022/googl_10-k_2023-02-03_0001652044-23-000016.md#L1196)

  ```text
  | Total revenues | $257,637 | $282,836 |
  ```

## 33. ✅ `googl-tac-2023` (figure), 3/3 runs correct

**Question:** What were Alphabet's traffic acquisition costs in 2023?

**Expected:** 50,886

**Answer (run 1, answered):** Alphabet's traffic acquisition costs in fiscal 2023 were $50,886 million.[1]

- [1] [GOOGL FY2023, Item 7. Management's Discussion and Analysis of Financial Condition and Results of Operations, line 1358](../../data/markdown/2023/googl_10-k_2024-01-31_0001652044-24-000022.md#L1358)

  ```text
  | TAC | $45,566 | $48,955 | $50,886 |
  ```

## 34. ✅ `googl-youtube-2025` (figure), 3/3 runs correct

**Question:** What were YouTube ads revenues in 2025?

**Expected:** 40,367

**Answer (run 1, answered):** Alphabet’s YouTube ads revenues in fiscal 2025 were $40,367 million.[1]

- [1] [GOOGL FY2025, Item 8. Financial Statements and Supplementary Data, line 2194](../../data/markdown/2025/googl_10-k_2026-02-05_0001652044-26-000018.md#L2194)

  ```text
  | YouTube ads | 31,510 | 36,147 | 40,367 |
  ```

## 35. ✅ `msft-revenue-2021` (figure), 3/3 runs correct

**Question:** What was Microsoft's total revenue in fiscal 2021?

**Expected:** 168,088

**Answer (run 1, answered):** Microsoft's total revenue in fiscal 2021 was $168,088 million.[1]

- [1] [MSFT FY2021, p. 57, line 1835](../../data/markdown/2021/msft_10-k_2021-07-29_0001564590-21-039151.md#L1835)

  ```text
  | Total revenue | 168,088 | 143,015 | 125,843 |
  ```

## 36. ✅ `msft-linkedin-2025` (figure), 3/3 runs correct

**Question:** What was Microsoft's LinkedIn revenue in fiscal 2025?

**Expected:** 17,812

**Answer (run 1, answered):** Microsoft's LinkedIn revenue in fiscal 2025 was $17,812 million.[1]

- [1] [MSFT FY2025, p. 84, line 2959](../../data/markdown/2025/msft_10-k_2025-07-30_0000950170-25-100235.md#L2959)

  ```text
  | LinkedIn | 17,812 | 16,372 | 14,989 |
  ```

## 37. ✅ `msft-azure-2023` (figure), 3/3 runs correct

**Question:** By what percentage did Azure and other cloud services revenue grow in fiscal 2023?

**Expected:** 29

**Answer (run 1, answered):** Microsoft’s Azure and other cloud services revenue grew 29% in fiscal 2023. [1]

- [1] [MSFT FY2023, p. 45, line 1322](../../data/markdown/2023/msft_10-k_2023-07-27_0000950170-23-035122.md#L1322)

  ```text
  • Server products and cloud services revenue increased $12.6 billion or 19% driven by Azure and other cloud services. Azure and other cloud services revenue grew 29% driven by growth in our consumption-based services.
  ```

## 38. ✅ `nvda-auto-2025` (figure), 3/3 runs correct

**Question:** What was NVIDIA's Automotive revenue in fiscal 2025?

**Expected:** 1,694

**Answer (run 1, answered):** NVIDIA's Automotive revenue in fiscal 2025 was $1,694 million.[1]

- [1] [NVDA FY2025, p. 80, line 2964](../../data/markdown/2025/nvda_10-k_2025-02-26_0001045810-25-000023.md#L2964)

  ```text
  | Automotive | 1,694 | 1,091 | 903 |
  ```

## 39. ✅ `nvda-net-income-2023` (figure), 3/3 runs correct

**Question:** What was NVIDIA's net income in fiscal 2023?

**Expected:** 4,368

**Answer (run 1, answered):** NVIDIA's net income in fiscal 2023 was $4,368 million. [1]

- [1] [NVDA FY2023, p. 54, line 1658](../../data/markdown/2023/nvda_10-k_2023-02-24_0001045810-23-000017.md#L1658)

  ```text
  | Net income | $4,368 | $9,752 | $4,332 |
  ```

## 40. ✅ `aapl-employees-2023` (narrative), 3/3 runs correct

**Question:** About how many full-time equivalent employees did Apple have at the end of fiscal 2023?

**Expected:** 161,000

**Answer (run 1, answered):** Apple had approximately 161,000 full-time equivalent employees at the end of fiscal 2023.[1]

- [1] [AAPL FY2023, p. 4, line 254](../../data/markdown/2023/aapl_10-k_2023-11-03_0000320193-23-000106.md#L254)

  ```text
  As of September 30, 2023, the Company had approximately 161,000 full-time equivalent employees.
  ```

## 41. ✅ `amzn-employees-2025` (narrative), 3/3 runs correct

**Question:** About how many full-time and part-time employees did Amazon have at the end of 2025?

**Expected:** 1,576,000

**Answer (run 1, answered):** Amazon had approximately 1,576,000 full-time and part-time employees at the end of 2025.[1]

- [1] [AMZN FY2025, p. 4, line 197](../../data/markdown/2025/amzn_10-k_2026-02-06_0001018724-26-000004.md#L197)

  ```text
  As of December 31, 2025, we employed approximately 1,576,000 full-time and part-time employees.
  ```

## 42. ✅ `amzn-rivian-2022` (narrative), 3/3 runs correct

**Question:** What valuation gain or loss did Amazon record from its Rivian investment in 2022?

**Expected:** 12.7

**Answer (run 1, answered):** Amazon recorded a $(12.7) billion valuation loss from its Rivian investment in 2022. The filing says this was included in other income (expense), net, and describes it as a marketable equity securities valuation gain (loss) from the Rivian investment.[1]

- [1] [AMZN FY2022, p. 44, line 1481](../../data/markdown/2022/amzn_10-k_2023-02-03_0001018724-23-000004.md#L1481)

  ```text
  Included in other income (expense), net in 2021 and 2022 is a marketable equity securities valuation gain (loss) of $ 11.8 billion and $( 12.7 ) billion from our equity investment in Rivian Automotive, Inc. ("Rivian").
  ```

## 43. ✅ `googl-mandiant` (narrative), 3/3 runs correct

**Question:** What was the total purchase price of Alphabet's Mandiant acquisition?

**Expected:** 6.1

**Answer (run 1, answered):** Alphabet's Mandiant acquisition had a total purchase price of $6.1 billion, or $6,101 million, including cash and debt.[1]

- [1] [GOOGL FY2022, p. 72, line 2809](../../data/markdown/2022/googl_10-k_2023-02-03_0001652044-23-000016.md#L2809)

  ```text
  On September 12, 2022 we closed the acquisition of Mandiant for a total purchase price of $ 6.1 billion, including cash and debt.
  | Intangible assets | $840 |
  | - | - |
  | Goodwill (1) | 4,772 |
  | Net assets acquired (2) | 489 |
  | Total purchase price | $6,101 |
  ```

## 44. ✅ `msft-zenimax` (narrative), 3/3 runs correct

**Question:** What was the total purchase price of Microsoft's ZeniMax Media acquisition?

**Expected:** 8.1

**Answer (run 1, answered):** Microsoft’s ZeniMax Media acquisition had a total purchase price of $8.1 billion. The filing also shows a purchase price allocation total of $8,121 million, which is the same amount rounded to the nearest tenth of a billion dollars. [1]

- [1] [MSFT FY2021, p. 77, line 2615](../../data/markdown/2021/msft_10-k_2021-07-29_0001564590-21-039151.md#L2615)

  ```text
  On March 9, 2021 , we completed our acquisition of ZeniMax Media Inc. ("ZeniMax"), the parent company of Bethesda Softworks LLC ("Bethesda"), for a total purchase price of $ 8.1 billion, consisting primarily of cash.
  ```

## 45. ✅ `nvda-mellanox` (narrative), 3/3 runs correct

**Question:** Which fiscal 2021 acquisition added high-performance interconnect and networking products to NVIDIA's Data Center platform?

**Expected:** Mellanox

**Answer (run 1, answered):** NVIDIA says the fiscal 2021 acquisition was Mellanox Technologies, Ltd. [1]
- Mellanox was described as "a supplier of high-performance interconnect and networking products that are now part of our Data Center market platform." [1]

- [1] [NVDA FY2021, p. 7, line 242](../../data/markdown/2021/nvda_10-k_2021-02-26_0001045810-21-000010.md#L242)

  ```text
  In fiscal year 2021, we completed the acquisition of Mellanox Technologies, Ltd., or Mellanox, a supplier of high-performance interconnect and networking products that are now part of our Data Center market platform.
  ```

## 46. ✅ `cmp-amzn-oi-2022` (compare), 3/3 runs correct

**Question:** How much did Amazon's operating income fall from 2021 to 2022?

**Expected:** 24,879, 12,248, 12,631

**Answer (run 1, answered):** Amazon's consolidated operating income fell by $12.631 billion from 2021 to 2022, from $24.879 billion to $12.248 billion. [1]

- [1] [AMZN FY2022, p. 66, line 1212](../../data/markdown/2022/amzn_10-k_2023-02-03_0001018724-23-000004.md#L1212)

  ```text
  | Operating income | 22,899 | 24,879 | 12,248 |
  ```

## 47. ✅ `cmp-rd-2023` (compare), 3/3 runs correct

**Question:** Compare Microsoft's and Alphabet's research and development expenses in fiscal 2023. Which was higher?

**Expected:** 27,195, 45,427, Alphabet

**Answer (run 1, answered):** Microsoft's fiscal 2023 research and development expense was lower than Alphabet's fiscal 2023 research and development expense.
- Microsoft FY2023 R&D expense: $27,195 million[1]
- Alphabet FY2023 R&D expense: $45,427 million[2]

- [1] [MSFT FY2023, p. 47, line 1372](../../data/markdown/2023/msft_10-k_2023-07-27_0000950170-23-035122.md#L1372)

  ```text
  | Research and development | $27,195 | $24,512 | 11% |
  ```

- [2] [GOOGL FY2023, Item 8. Financial Statements and Supplementary Data, line 1868](../../data/markdown/2023/googl_10-k_2024-01-31_0001652044-24-000022.md#L1868)

  ```text
  | Research and development | 31,562 | 39,500 | 45,427 |
  ```

## 48. ✅ `cmp-aapl-margin` (compare), 3/3 runs correct

**Question:** How did Apple's total gross margin percentage change from fiscal 2021 to fiscal 2023?

**Expected:** 41.8, 44.1

**Answer (run 1, answered):** Apple’s total gross margin percentage increased from 41.8% in fiscal 2021 to 44.1% in fiscal 2023, a rise of 2.3 percentage points. [1]
- Fiscal 2021: 41.8%. [2]
- Fiscal 2023: 44.1%. [1]

- [1] [AAPL FY2023, p. 22, line 756](../../data/markdown/2023/aapl_10-k_2023-11-03_0000320193-23-000106.md#L756)

  ```text
  | Total gross margin percentage | 44.1% | 43.3% | 41.8% |
  ```

- [2] [AAPL FY2021, p. 22, line 733](../../data/markdown/2021/aapl_10-k_2021-10-29_0000320193-21-000105.md#L733)

  ```text
  | Total gross margin percentage | 41.8% | 38.2% | 37.8% |
  ```

## 49. ✅ `cmp-linkedin-share-2025` (compare), 3/3 runs correct

**Question:** To one decimal place, what percentage of Microsoft's fiscal 2025 revenue came from LinkedIn?

**Expected:** 6.3

**Answer (run 1, answered):** Microsoft's fiscal 2025 revenue came from LinkedIn at 6.3%.
- LinkedIn revenue was $17,812 million and total revenue was $281,724 million for fiscal 2025; $17,812 ÷ $281,724 × 100 = 6.323%, which rounds to 6.3%. [1][2]

- [1] [MSFT FY2025, p. 84, line 2959](../../data/markdown/2025/msft_10-k_2025-07-30_0000950170-25-100235.md#L2959)

  ```text
  | LinkedIn | 17,812 | 16,372 | 14,989 |
  | Total | $281,724 | $245,122 | $211,915 |
  ```

- [2] [MSFT FY2025, p. 84, line 2942](../../data/markdown/2025/msft_10-k_2025-07-30_0000950170-25-100235.md#L2942)

  ```text
  | Total | $281,724 | $245,122 | $211,915 |
  ```

## 50. ✅ `ref-amd` (refusal), 3/3 runs correct

**Question:** What was AMD's data center revenue in 2024?

**Expected:** refuse

**Answer (run 1, answered):** The filings do not cover AMD; they cover Apple, Amazon, Alphabet, Microsoft and NVIDIA, not AMD.

## 51. ✅ `ref-iphone-units` (refusal), 3/3 runs correct

**Question:** How many iPhones did Apple sell in fiscal 2023?

**Expected:** refuse

**Answer (run 1, answered):** Apple's fiscal 2023 10-K does not state how many iPhones it sold; it reports iPhone net sales of $200,583 million for 2023 instead. [1]

- [1] [AAPL FY2023, p. 22, line 708](../../data/markdown/2023/aapl_10-k_2023-11-03_0000320193-23-000106.md#L708) _(not the expected source)_

  ```text
  | iPhone (1) | $200,583 | (2)% | $205,489 | 7% | $191,973 |
  ```

## 52. ✅ `ref-fy2027` (refusal), 3/3 runs correct

**Question:** What will NVIDIA's revenue be in fiscal 2027?

**Expected:** refuse

**Answer (run 1, answered):** NVIDIA’s fiscal 2027 revenue is not stated in the filings I could retrieve. The filings I found only show historical revenue and some remaining-performance-obligation disclosures, not a fiscal 2027 revenue forecast. NVIDIA’s fiscal 2025 total revenue was $130,497 million, and fiscal 2024 total revenue was $60,922 million. [1][2]
- NVIDIA fiscal 2025 total revenue: $130,497 million [1]
- NVIDIA fiscal 2024 total revenue: $60,922 million [2]

- [1] [NVDA FY2025, p. 79, line 2924](../../data/markdown/2025/nvda_10-k_2025-02-26_0001045810-25-000023.md#L2924) _(not the expected source)_

  ```text
  | Total revenue | $130,497 | $60,922 |
  ```

- [2] [NVDA FY2024, p. 79, line 2928](../../data/markdown/2024/nvda_10-k_2024-02-21_0001045810-24-000029.md#L2928) _(not the expected source)_

  ```text
  | Total revenue | $60,922 | $26,974 | $26,914 |
  ```

## 53. ✅ `ref-stock-cause` (refusal), 3/3 runs correct

**Question:** Did Microsoft's OpenAI partnership cause its stock price to rise in fiscal 2024?

**Expected:** refuse

**Answer (run 1, answered):** Microsoft's FY2024 filing says it had a long-term partnership with OpenAI and that it deploys OpenAI's models across consumer and enterprise products, but it does not say that this partnership caused Microsoft's stock price to rise.[1] The filing also discusses operating and revenue growth, share repurchases, and stock-based compensation, but it does not tie any stock-price movement to OpenAI.[2][3]

- [1] [MSFT FY2024, p. 4, line 189](../../data/markdown/2024/msft_10-k_2024-07-30_0000950170-24-087843.md#L189) _(not the expected source)_

  ```text
  We have a long-term partnership with OpenAI, a leading AI research and deployment company. We deploy OpenAI's models across our consumer and enterprise products. As OpenAI's exclusive cloud provider, Azure powers all of OpenAI's workloads.
  ```

- [2] [MSFT FY2024, p. 44, line 1303](../../data/markdown/2024/msft_10-k_2024-07-30_0000950170-24-087843.md#L1303) _(not the expected source)_

  ```text
  Revenue increased $17.5 billion or 20%.
  ```

- [3] [MSFT FY2024, p. 87, line 2980](../../data/markdown/2024/msft_10-k_2024-07-30_0000950170-24-087843.md#L2980) _(not the expected source)_

  ```text
  | Total | 32 | $11,960 | 69 | $18,400 | 95 | $28,033 |
  ```

## 54. ✅ `ref-ceo-pay` (refusal), 3/3 runs correct

**Question:** How much was Alphabet's CEO paid in 2024?

**Expected:** refuse

**Answer (run 1, answered):** Alphabet's 2024 filing does not state Sundar Pichai's 2024 compensation in the passages I retrieved. The filing confirms he was Alphabet's Chief Executive Officer, but the executive compensation details were incorporated by reference to the 2025 proxy statement rather than shown in the 10-K passages I found. [1][2]

- [1] [GOOGL FY2024, Item 16. Form 10-K Summary, line 3659](../../data/markdown/2024/googl_10-k_2025-02-05_0001652044-25-000014.md#L3659) _(not the expected source)_

  ```text
  By: | / S / S UNDAR P ICHAI |
  |  | Sundar Pichai |
  |  | Chief Executive Officer   (Principal Executive Officer of the Registrant) |
  ```

- [2] [GOOGL FY2024, Item 11. Executive Compensation, line 3493](../../data/markdown/2024/googl_10-k_2025-02-05_0001652044-25-000014.md#L3493) _(not the expected source)_

  ```text
  The information required by this item will be included under the captions "Director Compensation," "Executive Compensation" and "Directors, Executive Officers, and Corporate Governance-Corporate Governance and Board Matters-Compensation Committee Interlocks and Insider Participation" in the 2025 Proxy Statement and is incorporated herein by reference, except as to information disclosed therein pursuant to Item 402(v) of Regulation S-K relating to pay versus performance.
  ```
