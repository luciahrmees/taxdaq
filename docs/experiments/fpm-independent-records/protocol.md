# Protocol: are the extra residents near FPM thresholds in other records?

Written on 30 December 2026, before comparing any record with any threshold. The code for every
test below is in the same commit.

## Question

The [first study](../../../research/fpm-thresholds.md) found too many Brazilian towns just above
the population sizes that raise their federal FPM transfer. It also found that towns just below a
size in the December 2022 preview were revised up unusually often in the final census. It could not
say why. This study asks whether records kept outside the census show those added residents.

## What was seen before this protocol

- The populations from the first study.
- National totals, missing counts and a few raw rows of each new file, to check formats.
- The noise in the records for towns more than 6% (log distance) from every threshold.

The files were downloaded before this protocol. No record was split by nearness to a threshold.

## Records

None of these is counted by the census. All are by town of residence, except school enrolment (town
of the school) and vehicles (town of registration).

| Record                | Recent years | Earlier years | Source                 |
| --------------------- | ------------ | ------------- | ---------------------- |
| Registered voters     | 2022         | 2010          | TSE                    |
| Primary school pupils | 2022         | 2010          | INEP, through IBGE     |
| Births, by mother     | 2019 to 2022 | 2008 to 2010  | IBGE civil registry    |
| Deaths                | 2018 to 2022 | 2008 to 2010  | IBGE civil registry    |
| Vehicles              | 2022         | 2010          | Senatran, through IBGE |

The rule that turns records into an expected population is an ordinary regression of log population
on the ten log records and state effects. It is fitted only on towns more than 6% from every
threshold whose preview and final counts agree within 0.5%. Each town's prediction comes from a fit
that left out its region (ten folds of IBGE intermediate regions). The 2010 census count is left out
of the rule because it bunches at the same thresholds.

**Gap** = log final count minus log population expected from the records. A positive gap means more
residents than the records suggest.

## Main test

Towns revised up by 0.5% to 6% between the preview and the final count. Compare those within 3%
below one of the eight main thresholds in the preview with those not within 3% of any main
threshold. Theta is the difference in gap, holding the size of the revision and the log of the
preview count constant.

| Explanation                                                       | Expected theta |
| ----------------------------------------------------------------- | -------------- |
| Extra revisions found real people, as revisions elsewhere did     | About 0        |
| Extra revisions added residents whom the records do not show      | About +1.3%    |
| Every resident added near a threshold is missing from the records | About +2.2%    |

The 1.3% uses populations only. Of towns just below a threshold, 54% were revised up by 0.5% to 6%,
against 22% just below placebo points. So about 59% of those revisions are extra, and the mean
revision is 2.2%.

**Decision rule**, with a 95% interval from 2,000 resamples of whole regions:

- lower end above 0: records fall short of the final counts;
- upper end below 1.3%: records keep up with the final counts;
- otherwise: inconclusive.

## Power

160 towns near, 558 elsewhere, noise of 7.3% per town, taken from towns away from thresholds. The
standard error should be about 0.7%. The smallest effect found with 80% power is **1.9%**. If none
of the extra residents were in the records (1.3%), the test would notice **51%** of the time. So
this test can easily miss a real effect. An interval that covers both 0 and 1.3% will be reported as
inconclusive, not as "no effect".

## Secondary tests

1. **Just above, final counts.** All towns, 2022 and 2010 apart, then averaged. The gap just above a
   threshold against a smooth curve in log size. About 200 of the 606 towns just above are extra, so
   the expected gap is about +0.7% if their added residents are in no record. Standard errors
   should be about 0.33% (2022) and 0.39% (2010). Detectable at 80%: 0.9% and 1.1%.
2. **Towns that crossed** a threshold between the preview and the final count, in place of the near
   group of the main test.
3. **Homes, inside the census.** Residents per occupied home, and the shares of homes that are
   occupied, vacant or without an interview, just above thresholds. This is not independent evidence.
   It shows only what form the extra residents take.

## Checks

- **Mechanical bias.** The final count defines the group and is also part of the gap. Any chosen
  point could then show a false gap. Every test is repeated at placebo points 42%, 50% and 58% of
  the way between thresholds. These should show about 0.
- **Does the ruler work?** For revisions away from thresholds, the share of the revision missing
  from the records should be near 0 and clearly below 1. If not, the main test is not informative.
- Each record alone, and the rule without each record in turn.

## What would change our mind

- A main interval above 0, with placebo intervals covering 0, would count against better counting as
  the whole explanation.
- A main interval below 1.3% would count against residents who are in no record.
- If placebo points show gaps as large as the thresholds do, no conclusion is drawn.

Neither result would show intent. Voters, vehicles and pupils can also be registered in a town where
they do not live, and residents may be correctly counted but registered elsewhere. No town is named.
