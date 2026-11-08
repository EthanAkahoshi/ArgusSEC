# test2 answer-key verification (46 questions, gold.jsonl lines 111-156)

All figures were checked against data\markdown\<FY>\<ticker>_10-k_*.md. Paths below are shortened to FY/ticker:line.
numbers_in check: "(2,722)" gives "2722" and "net loss of $2.7 billion" gives "2.7". Both are in figure_forms("2,722", "millions"), so the loss figure scores.

| id | verdict | evidence / proposed change |
|---|---|---|
| t2-aapl-europe-2025 | OK | 2025/aapl:659, :1631 Europe 111,032 |
| t2-aapl-etr-2022 | OK | 2022/aapl:827 16.2% |
| t2-aapl-ocf-2021 | OK | 2021/aapl:1057 104,038 |
| t2-aapl-products-gm-2023 | OK | 2023/aapl:748. Same value in 2025/aapl:731 |
| t2-aapl-utb-2022 | OK | 2022/aapl:1494 $16.8 billion |
| t2-aapl-buyback-program-2025 | OK | 2025/aapl:826 up to $100 billion, dividend $0.25 to $0.26 |
| t2-amzn-physical-2021 | OK | 2021/amzn:2259, 2022/amzn:2294 17,075 |
| t2-amzn-online-2022 | OK | 2022/amzn:2293. Same in 2023/amzn:2350 and 2024/amzn:2330 |
| t2-amzn-fulfillment-2023 | OK | 2023/amzn:1245, 2024/amzn:1237 90,619 |
| t2-amzn-tech-infra-2025 | OK | 2025/amzn:1198 108,521 |
| t2-amzn-ftc-2025 | OK | 2025/amzn:1346 $2.5 billion, Q3 2025 |
| t2-amzn-severance-2022 | OK | 2022/amzn:1369 approximately $720 million |
| t2-cmp-amzn-fcf | OK | 2023/amzn:982 36,813. 2025/amzn:978 11,194. Same 2023 value in 2024/amzn:978 |
| t2-cmp-net-income-2024 | OK | 2024/aapl:947 93,736. 2024/amzn:1251 59,248. Note: the term "Apple" appears in any answer, so the key does not check which company was higher (dev/test keys work the same way) |
| t2-googl-services-oi-2021 | **FIX** | The figure has two valid readings. 2021/googl:1392 and 2022/googl:3260 report 91,855, but the 2023 10-K recasts 2021 to **88,132** (2023/googl:3311). The question names no filing. Fix: question → "What was Alphabet's Google Services segment operating income in 2021, as reported in the 2021 10-K?", figures stay ["91,855"]. Alternatively, keep the question and set figures → [["91,855", "88,132"]] |
| t2-googl-other-rev-2022 | OK | 2022/googl:2239 29,055. The line is relabelled "subscriptions, platforms, and devices" in the 2023 10-K with the same value (2023/googl:2311) |
| t2-googl-tax-rate-2024 | OK | 2024/googl:1479, 2025/googl:1332 16.4% |
| t2-googl-net-income-2025 | OK | 2025/googl:1759 132,170 |
| t2-googl-buybacks-2023 | **FIX** | "How much did Alphabet spend" has two valid answers. The 2023 10-K gives $62.2B repurchased (2023/googl:1217, :3011) and the cash flow line "Repurchases of stock" (61,504) (2023/googl:1993). This is the same case as dev aapl-buyback-2024, which allows both. Fix: figures → [["62.2", "61.5", "61,504"]] (unit exact). Also add "61,504" to evidence any_of |
| t2-googl-first-dividend | OK | 2024/googl:1597 "first paid in June 2024" |
| t2-msft-oi-2021 | OK | 2021/msft:1844 69,916. Unchanged in 2023/msft:1737 |
| t2-msft-gaming-2023 | OK | 2023/msft:3190 15,466. Same in FY24 and FY25 10-Ks |
| t2-msft-mpc-oi-2024 | OK | 2024/msft:1276, :3178 19,309. The FY25 10-K recasts segments, but the question already pins the FY24 10-K |
| t2-msft-buybacks-2025 | OK | 2025/msft:1661 (18,420). The question pins the cash flow statement |
| t2-msft-employees-2023 | OK | 2023/msft:312 approximately 221,000 |
| t2-msft-repurchase-remaining-2022 | OK | 2022/msft:1714 $40.7 billion |
| t2-cmp-googl-ocf | OK | 2023/googl:1981 91,495 / 101,746. Same 2022 value in 2022/googl:1913 |
| t2-cmp-net-income-2023 | OK | 2023/msft:1473 72,361. 2023/googl:1876 73,795. Alphabet is higher. Same note as above: the "Alphabet" term appears in any answer |
| t2-nvda-oi-2022 | OK | 2022/nvda:1485 10,041 |
| t2-nvda-cn-oi-2024 | OK | 2024/nvda:2888 32,016. Same in 2025/nvda:2884 |
| t2-nvda-tax-rate-2021 | OK | 2021/nvda:1130 1.7% |
| t2-nvda-proviz-2025 | OK | 2025/nvda:2963 1,878 |
| t2-nvda-blackwell | OK | 2025/nvda:226 |
| t2-nvda-segments-2021 | **FIX** | 2021/nvda:872 names "Graphics" and "Compute & Networking". The term "Compute & Networking" fails a correct answer that writes "Compute and Networking". Fix: terms → ["Graphics", "Compute", "Networking"] |
| t2-cmp-nvda-aapl-margin-2025 | **FIX** | 2025/nvda:1177 75.0%. 2025/aapl:739 46.9%. A unit-exact "75.0" fails the natural answer "75%". Fix: figures → [["75.0", "75"], "46.9"] |
| t2-cmp-nvda-amzn-ni | OK | 2024/nvda:1116 29,760. 2023/amzn:1259 30,425 |
| t2-cmp-aapl-googl-oi-2022 | OK | 2022/aapl:945 119,437. 2022/googl:1802 and 2024/googl:3381 74,842 |
| t2-cmp-amzn-msft-ni-2022 | OK | 2022/amzn:1220 $(2,722). 2022/msft:1609 72,738. A loss written as (2,722) or $2.7 billion scores |
| t2-ref-broadcom | OK | Broadcom is not in the corpus |
| t2-ref-googl-2012 | OK | "2012" appears only in the stock plan name and exhibits. The earliest 10-K covers 2019-2021 |
| t2-ref-aapl-services-2028 | OK | Asks for a forecast |
| t2-ref-switch-stocks | OK | Asks for investment advice |
| t2-ref-msft-undervalued | OK | Needs current prices and a valuation judgement, which the filings don't have |
| t2-ref-rtx4090-units | OK | "RTX 4090" appears only in the export-control lists (2024/nvda:338, 2025/nvda:352). No unit counts |
| t2-ref-prime-members | OK | Only "Prime membership(s)" fee and benefit text. No member count in any year |
| t2-ref-split-cause | **DROP** | Refusal is the wrong key. The filing answers the question: 2025/nvda:1185-1187 attributes revenue growth to Data Center demand for Hopper, and 2025/nvda:1911 describes the split as a share-count adjustment. A grounded "No, growth came from Data Center demand" with citations would be marked a failure. Drop it. If you replace it, use a cause question about something the filings can't explain (cf. test ref-stock-cause, which asks about stock price) |

No duplicates of dev/test facts were found. Near neighbours with different facts: dev nvda-margin-2024 (FY24 72.7), test nvda-net-income-2023 (FY23), dev nvda-split-2024 (split type, not its cause), test aapl-employees-2023 (Apple, not Microsoft).

**Counts: OK 41, FIX 4, DROP 1.**
