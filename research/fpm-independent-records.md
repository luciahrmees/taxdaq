# Are the extra residents near FPM thresholds in other records?

Verified on 30 December 2026. Our [first note](fpm-thresholds.md) found too many Brazilian towns just above the population sizes that raise their federal _Fundo de Participação dos Municípios_ (FPM) transfer. This note asks whether those residents also show up in records that the census does not produce: voters, pupils, births, deaths and vehicles. No public page uses these files yet.

**A gap between the census and other records is not evidence of fraud.** Finding people whom the census usually misses would produce the same gap.

## What we found

1. **Census counts run ahead of the other records near thresholds.** Towns within 3% above a threshold have **1.9% more residents than their records suggest (95% interval 1.3% to 2.7%)** in 2022. In 2010 it was also 1.9% (1.1% to 2.7%). Real growth that also shows up in the records would give about zero.
2. **It is a hill, not a cliff.** The gap is already there 6% below a threshold in 2022, and farther below in 2010. It fades about 9% above. In 2022 it was 1.3 points higher just above than just below (0.3 to 2.5). In 2010 the difference was not clear (0.4, −1.0 to 1.8).
3. **The main test gives no conclusion.** It looked at towns revised up after the December 2022 preview. The gap was 1.3% (0.2% to 2.3%), but one placebo point showed 1.4%. Our protocol says to draw no conclusion in that case.

![Residents counted beyond what other records suggest, by distance from an FPM threshold](../docs/experiments/fpm-independent-records/gap-by-distance.svg)

The chart shows the raw gap. The figures in the text also remove a smooth curve for town size, so they are about one point lower.

## What this rules out, and what it does not

| Explanation                                                                 | After this check |
| --------------------------------------------------------------------------- | ---------------- |
| Towns just above a threshold grew, and the new residents are in the records | Not enough alone |
| Those towns were only brought up to normal census coverage                  | Not enough alone |
| Those towns were counted more completely than most                          | Still possible   |
| Residents live there but vote, study or register elsewhere                  | Still possible   |
| Residents were added with nobody behind them                                | Still possible   |

The third row matters most, and our protocol missed it. We had assumed that a town that found real people would show a normal ratio. That holds only if it stopped at normal coverage. IBGE's [Post-Enumeration Survey](https://biblioteca.ibge.gov.br/visualizacao/livros/liv102110.pdf) (table 12) found a net undercount of 3.9% in towns under 14,000 people and 4.2% from 14,001 to 25,000, before imputation. Weighted to the sizes of the towns just above, it is 4.6%. A town that missed almost nobody would therefore stand well above its records. IBGE also fills in homes that gave no interview, so the room left is smaller than 4.6%. The average gap of 1.9% may still fit inside it.

## Method

The [protocol](../docs/experiments/fpm-independent-records/protocol.md) and the code for its tests were committed before any record was compared with a threshold.

We predict each town's population from ten numbers: registered voters ([TSE](https://dadosabertos.tse.jus.br/)), primary pupils, births, deaths and vehicles ([IBGE municipal data](https://servicodados.ibge.gov.br/api/v1/pesquisas/20/indicadores/0), from INEP, the civil registry and Senatran), each for recent years and for about 2010. The 2010 test uses only the earlier five. The rule is learned only from towns more than 6% from every threshold, and each town is predicted by a fit that left out its region. The gap is the log of the census count minus the log of the prediction. Intervals come from 2,000 resamples of whole IBGE intermediate regions.

The final count is part of the gap and also decides which towns are "just above". That could create a false gap. Two checks address it:

- **Synthetic counts.** We replaced every count with one drawn from the records plus random error, with no threshold effect, and ran the same tests 40 times. The average gap just above was within 0.15% of zero in both years. The method does not create the result.
- **Placebo points**, where no money changes. They did not all sit at zero. In 2022 the gaps were −1.6%, −1.1% and +0.2%. In 2010 they were −0.9%, −0.5% and −0.1%. None is positive and as large as at the thresholds. The negative values may reflect the raised counts on both sides of each threshold, but we have not shown that.

## Main test: towns revised up after the preview

We compared 160 towns just below a threshold in the preview with 558 towns elsewhere. All were revised up by 0.5% to 6%.

| Test                                       | Gap at thresholds (95% interval) |
| ------------------------------------------ | -------------------------------: |
| Main                                       |              1.3% (0.2% to 2.3%) |
| Only the 124 that crossed                  |             1.0% (−0.1% to 2.2%) |
| Placebo at 42%, 50% and 58% of the bracket |                −1.6%, 0.6%, 1.4% |
| Without school pupils                      |             0.2% (−1.0% to 1.4%) |
| Without voters                             |              2.6% (1.1% to 3.9%) |
| Voters alone                               |            −0.5% (−2.1% to 1.1%) |

**Power was low.** Before the test we expected to detect gaps of 1.9% or more with 80% power. If none of the extra residents were in the records, the gap would be about 1.3%, and the test would notice it about half the time. The synthetic counts put the error higher, at 1.0%, so the real detectable size is nearer 2.7%. The answer also depends on which record is used. We read this test as inconclusive.

As a check on the ruler, 36% of the revision was missing from the records away from thresholds (−9% to 76%). The records do track real revisions, but loosely.

## Robustness of the gap just above

| Variant                                     | 2022                | 2010                |
| ------------------------------------------- | ------------------- | ------------------- |
| Main                                        | 1.9% (1.3% to 2.7%) | 1.9% (1.1% to 2.7%) |
| Cubic curve for town size                   | 1.8% (1.0% to 2.6%) | 1.7% (0.9% to 2.5%) |
| Compared only with towns near the same step | 1.7% (1.0% to 2.5%) | 1.7% (0.9% to 2.6%) |
| Lowest result when one record is dropped    | 1.6% (0.9% to 2.4%) | 1.8% (1.0% to 2.6%) |

The gap is larger than the 0.7% we expected if only the 200 or so extra towns were raised within the 3% window. Either more towns were raised, or some were raised by more than 3%.

## Homes inside the census

This part is not independent. It shows only what form the extra residents take. Towns just above a threshold in 2022 had:

- about 0.85% more residents per occupied home (0.1% to 1.6%);
- a share of occupied homes 1.0 point higher (0.4 to 1.7);
- a share of vacant homes 0.35 points lower (0.1 to 0.65).

So the extra residents appear both as fuller homes and as more homes counted as occupied. Careful return visits would do this. So would adding residents or homes on paper.

## Limits

- **The gap cannot tell careful counting from added residents.** This is the main weakness.
- **The gap is an average.** It says nothing about any one town. Typical error for one town is about 7%, so these files cannot be used to judge a town.
- **Records have their own errors.** People may vote, study or register a vehicle in another town. This matters only if it differs near thresholds.
- **Late additions.** The three curve and record checks in the robustness table, the comparison of above with below, the chart, the synthetic counts and the undercount comparison were added after we saw the first results. So was the code that applies the placebo rule, although the rule itself was in the protocol.
- **The rule is held fixed** in the bootstrap, so intervals are slightly too narrow.
- **Several tests were run** without correction for multiple comparisons. The 2010 and 2022 results share the earlier records, so they are not fully independent.

## What to check next

Ask IBGE for field-work records by census tract: visits, tracts reopened, and homes changed from vacant to occupied, before and after 25 December 2022. More visits near thresholds would support careful counting. A second test is to match counted people to other registers, as the Post-Enumeration Survey did, in towns near and away from thresholds. IBGE could do that without naming a town.

## Updating

- `npm test` runs a separate calculation in `tests/fpm-independent-records.test.js`.
- `python3 scripts/fpm-independent-records.py --check` recomputes the results and chart offline in one to three minutes. It needs no packages.
- `--synthetic` repeats the synthetic counts. `--power` prints the power calculation.
- `--fetch DIR` rebuilds `data/fpm-records.json` from TSE and IBGE, then updates the results.
