# Replay: Microsoft capex search, old vs neighbor-year retrieval

The agent's search in `cmp-capex-2024`: `additions to property and equipment`, ticker MSFT, fiscal_years [2024]. Top 6 passages from each version. The expected figure is **44,477** (Additions to property and equipment, cash flow statement).

Temporary file. Don't commit it.

## Old: exact year (locked version)

1. [MSFT FY2024, p. 67, line 2078](../../data/markdown/2024/msft_10-k_2024-07-30_0000950170-24-087843.md#L2078) 

   > level 3 inputs are generally unobservable and typically reflect management's estimates of assumptions that market participants would use in pricing the asset or liability. the fair values are therefore determined using m…

2. [MSFT FY2024, p. 75, line 2472](../../data/markdown/2024/msft_10-k_2024-07-30_0000950170-24-087843.md#L2472) 

   > (in millions) year ended june 30, 2024 2023 2022 designated as cash flow hedging instruments foreign exchange contracts included in effectiveness assessment (14) 34 (57) note 6 inventories the components of inventories w…

3. [MSFT FY2024, p. 67, line 2096](../../data/markdown/2024/msft_10-k_2024-07-30_0000950170-24-087843.md#L2096) 

   > rou assets represent our right to use an underlying asset for the lease term and lease liabilities represent our obligation to make lease payments arising from the lease. operating lease rou assets and liabilities are re…

4. [MSFT FY2024, p. 85, line 2913](../../data/markdown/2024/msft_10-k_2024-07-30_0000950170-24-087843.md#L2913) 

   > supplemental balance sheet information related to leases was as follows: (in millions, except lease term and discount rate) june 30, 2024 2023 operating leases operating lease rightofuse assets 18,961 14,346 other curren…

5. [MSFT FY2024, p. 59, line 1832](../../data/markdown/2024/msft_10-k_2024-07-30_0000950170-24-087843.md#L1832) **has 44,477, the answer** · dropped by new version

   > (in millions) year ended june 30, 2024 2023 2022 common stock repurchased (17,254) (22,245) (32,696) common stock cash dividends paid (21,771) (19,800) (18,135) other, net (1,309) (1,006) (863) net cash used in financing…

6. [MSFT FY2024, p. 58, line 1759](../../data/markdown/2024/msft_10-k_2024-07-30_0000950170-24-087843.md#L1759) dropped by new version

   > (in millions) june 30, 2024 2023 assets current assets: cash and cash equivalents 18,315 34,704 shortterm investments 57,228 76,558 total cash, cash equivalents, and shortterm investments 75,543 111,262 accounts receivab…

## New: neighbor years, 1 slot

1. [MSFT FY2025, p. 60, line 1908](../../data/markdown/2025/msft_10-k_2025-07-30_0000950170-25-100235.md#L1908) **neighbor year** · new in this version

   > property and equipment is stated at cost less accumulated depreciation and depreciated using the straightline method over the shorter of the estimated useful life of the asset or the lease term. the estimated useful live…

2. [MSFT FY2024, p. 67, line 2078](../../data/markdown/2024/msft_10-k_2024-07-30_0000950170-24-087843.md#L2078) 

   > level 3 inputs are generally unobservable and typically reflect management's estimates of assumptions that market participants would use in pricing the asset or liability. the fair values are therefore determined using m…

3. [MSFT FY2024, p. 75, line 2472](../../data/markdown/2024/msft_10-k_2024-07-30_0000950170-24-087843.md#L2472) 

   > (in millions) year ended june 30, 2024 2023 2022 designated as cash flow hedging instruments foreign exchange contracts included in effectiveness assessment (14) 34 (57) note 6 inventories the components of inventories w…

4. [MSFT FY2024, p. 85, line 2913](../../data/markdown/2024/msft_10-k_2024-07-30_0000950170-24-087843.md#L2913) 

   > supplemental balance sheet information related to leases was as follows: (in millions, except lease term and discount rate) june 30, 2024 2023 operating leases operating lease rightofuse assets 18,961 14,346 other curren…

5. [MSFT FY2024, p. 67, line 2096](../../data/markdown/2024/msft_10-k_2024-07-30_0000950170-24-087843.md#L2096) 

   > rou assets represent our right to use an underlying asset for the lease term and lease liabilities represent our obligation to make lease payments arising from the lease. operating lease rou assets and liabilities are re…

6. [MSFT FY2024, p. 51, line 1578](../../data/markdown/2024/msft_10-k_2024-07-30_0000950170-24-087843.md#L1578) new in this version

   > our products are generally sold with a right of return, we may provide other credits or incentives, and in certain instances we estimate customer usage of our products and services, which are accounted for as variable co…

## What the agent used instead

Without the cash flow row, the agent subtracted 2023's gross property-and-equipment balance from 2024's (212,012 − 163,892 = 48,120) and called it additions:

- [MSFT FY2024, property and equipment note, line 2466](../../data/markdown/2024/msft_10-k_2024-07-30_0000950170-24-087843.md#L2466)

The correct row, in the cash flow statement:

- [MSFT FY2024, cash flow statement, line 1831](../../data/markdown/2024/msft_10-k_2024-07-30_0000950170-24-087843.md#L1831)
