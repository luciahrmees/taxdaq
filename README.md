# TAXDAQ

[Follow the money.](https://taxdaq.org) An independent Tokens4Humanity project researching how governments collect taxes, how they spend them, and what citizens receive in return.

[![TAXDAQ dashboard showing the live US tax estimate, collection rates and tax categories](docs/taxdaq-desktop.png)](https://taxdaq.org)

[Português (Brasil)](https://taxdaq.org/pt-br) · [Brasil](https://taxdaq.org/pt-br/countries/brazil)

The browser’s language preferences select English or Brazilian Portuguese on the first visit. The language switch remembers a choice for one year. Cloudflare’s country code selects the initial clock independently, with the US as the fallback. Visitors can change either setting.

See [Contributing](CONTRIBUTING.md) for pull requests, data verification and sitemap checks.

## Data

The [Clock](https://taxdaq.org/countries/brazil#spending) shows tax collections and spending for today, 24 hours, 30 days or the year to date in the selected country’s time zone. A minus sign marks spending. Yellow charts and percentages show how spending changed. A rising spending percentage means more money spent than at the same point last year. The 2026 snapshot covers all 189 clocks, with a breakdown by function or expense type for 102. The remaining clocks show available funding figures. The two loss scenarios in Tax collections are separate estimates and never affect either total.

The four detailed national reports scale total 2025 spending by nominal GDP. For Brazil and the US, [federal reports](src/spending-signals.js) also inform the share of each category. We compare January–August in Brazil and January–November in the US with the same months of 2025. We apply federal growth to the matched portion of each category, use nominal GDP growth for the remainder and rescale the categories to the projected total. The resulting YTD changes are estimates. They can stay constant between updates even as the totals increase.

The other clocks use the [IMF World Economic Outlook](https://data.imf.org/en/Datasets/WEO) and general government accounts by [function](https://data.imf.org/en/Datasets/GFS_COFOG) or [expense type](https://data.imf.org/en/Datasets/GFS_SOO) where available. Cuba, Niue and the Cook Islands use [budget documents](src/spending.js). Each [Sources](https://taxdaq.org/sources?country=BR#spending) page describes the selected method. History is a separate tab within Sources.

The ticker compares estimated taxes since January 1 with the same local date and time a year earlier. We prorate each annual total by its own calendar length. For 2026, 76 prior totals come directly from OECD annual data. Brazil uses its Treasury estimate and Albania uses a published ratio with GDP. The remaining 111 use the last compatible tax share and each year’s GDP. The baseline audit covers all 189 clocks. The clock estimates a uniform daily pace. Actual receipts vary by filing date. OECD series include compulsory social contributions. The fallback uses same-year nominal GDP and the UNU-WIDER or World Bank tax ratio in current USD. Coverage and vintages vary. The US Treasury panel compares gross cash deposits in reported periods and includes separately labeled department accounts. It cannot be added to the clock.

[Brazil’s dashboard](https://taxdaq.org/countries/brazil) uses the Treasury’s 2025 estimate as the base for its 2026 projection. For Brazil, Canada, Mexico and the US, [federal reports](src/projection.js) inform the federal component. The other clocks use nominal GDP growth. The [Brazil Sources page](https://taxdaq.org/sources?country=BR#clock) shows the São Paulo Commercial Association’s Impostômetro as a live cross-check. International tax comparisons for Brazil use OECD observations. The header compares year-to-date estimates of nominal GDP and taxes over the same local period.

For the 2026 release, 182 clocks have IMF nominal GDP forecasts. Seven additional clocks use [reviewed supplements](src/supplements.js). The indirect estimates for Cuba and Niue carry substantial uncertainty. Cuba uses the deficit and approximate GDP share from one CEEC projection. Niue uses the Asian Development Bank’s 2025 current-price estimate with projected real growth and consumer inflation as a proxy for the GDP deflator. Completed quarters take precedence, with the remaining annual forecast spread across unreported days. The country’s Sources page shows the calculation and any exceptions. GDP series and currencies have different revision schedules.

[Compare countries](https://taxdaq.org/countries?indicator=workerDays&year=2025) using the net personal tax rate at the OECD average wage or the economy-wide tax share. Each rate is expressed in calendar days out of 365. The tax-to-HDI ratio pairs observations by year and source. The [two loss scenarios](https://taxdaq.org/sources?country=BR#leak) model a broad revenue gap and possible kickbacks in public contracts. Neither measures observed crime. Each permits a custom percentage.

[My Taxes](https://taxdaq.org/my-taxes/brazil) shows the selected 2026 tax bands and a personal calendar. Monthly spending scales with gross income using each example’s starting ratio. Brazil starts at R$96,000 a year and R$5,000 a month (62.5%). Editing spending updates that ratio. Turn off scaling for a fixed monthly budget. If spending exceeds take-home pay, the calendar pauses until the figures fit. The IBPT benchmark covers an additional set of Brazilian consumption and property taxes. The [annual spending report](https://taxdaq.org/spending/brazil) includes the tax-to-HDI trend. The full calculators and spending studies cover the US, Brazil, Canada and Mexico. Other countries retain available benchmarks and ratios.

[Public Outcomes](https://taxdaq.org/public-outcomes?country=BR) asks what the spending changed. It compares spending per person on health, education and public safety with life expectancy, PISA mathematics scores and homicides in countries with a similar income. For Brazil and the US, it also shows how much of 2025 spending became new public assets, counts official program reviews and writes a freedom of information request. The text stays in the browser and the visitor sends it on the government’s site. The [method note](research/public-outcomes.md) lists sources and limits.

The initial extract covers 189 clocks. 141 have OECD category detail. Missing values are separate from reported zeroes. International indicators cover 1990 through 2025 where available. Comparative rankings use same-year pairs, unweighted Pearson correlation and adjustable peer percentiles. The profiles cover selected historical changes and local tax scenarios. They are educational and cannot determine individual liabilities.

- [US](research/US.md) · [Canada](research/CA.md) · [Mexico](research/MX.md) · [Brazil](research/BR.md) · [Public Outcomes](research/public-outcomes.md) · [Votes on taxes](research/votes.md)
- [Data sources and assumptions](https://taxdaq.org/sources) · [Series URLs](data/sources.json)
- [Corruption cases, first check](research/cases.md) · [Neighboring-city schools, first check](research/education-peers.md) · [Medicine price benchmark, first check](research/procurement-prices.md) · [Town populations and the FPM transfer, first check](research/fpm-thresholds.md) · [FPM thresholds against other records](research/fpm-independent-records.md)
- [Search the site](https://taxdaq.org/sitemap) · [Crawler sitemap](https://taxdaq.org/sitemap.xml)

## Run locally

Use Node 22.12 or newer and Chrome. Install with `npm ci`. Initialize local D1 with `npx wrangler d1 execute taxdaq --local --file=schema.sql`. Run `npm test` and `npm run build`, then `npx wrangler dev --port 19348 --test-scheduled`. In another shell run `npm run review` and `node tests/portuguese.js`, then `node tests/indicators.js` and `node tests/routes.js` for the desktop and mobile walkthrough. Screenshots go to the ignored work directory. Rebuild after client edits.

## Refreshes

The Worker server-renders each page, selects the country from the Cloudflare location hint or explicit route and serves data from D1 with a bundled fallback. Income and spending inputs remain local to the page. Clients check for new observations every 15 minutes. The scheduled Worker checks US Treasury Table II hourly at minute 17 and OECD general-government revenue weekly on Monday at 04:41 UTC. It checks Impostômetro hourly on the hour and IMF and IBGE estimates daily at 05:12 UTC. The Worker refreshes the IMF spending series on Tuesdays at 06:27 UTC. Run `node scripts/spending.js` to rebuild the bundled snapshot. All schedules validate feeds before replacing a D1 row. The first homepage request can bootstrap empty rows. The `/api/feeds?country=US` response includes successful update times. Upstream reporting can lag. No GitHub Actions or redeployment is involved in those refreshes.

The federal spending comparisons, historical panel, governance indicators, country tax rules, product scenarios, budget documents, PISA scores and program reviews are reviewed snapshots. They require source review before a release. To regenerate the research snapshot, start with a clean work directory, then run `node scripts/catalog.cjs`, `python3 scripts/download.py`, `python3 scripts/world.py`, `python3 scripts/governance.py` and `node scripts/seed.js`. The downloader reuses files already present in work. Review changes in units, coverage and publication dates. Coordinate the OECD snapshot with D1 before releasing schema changes.

## Revenue gap scenario

We rank [World Bank control of corruption](https://www.worldbank.org/en/publication/worldwide-governance-indicators) and [Transparency International CPI](https://www.transparency.org/en/cpi/2025) within the same World Bank income group each year. Ranks count lower scores plus half the ties, divided by observations. We require eight observations per indicator and average the two ranks equally. They can draw on overlapping sources. With no CPI, we use only the World Bank. With no comparable World Bank group or GDP forecast we leave the row unavailable. For 2025, 171 clocks have both ranks and 16 use only the World Bank. Cook Islands and Niue lack a matched group.

The [2019 IMF comparison](https://www.imf.org/-/media/files/publications/fiscal-monitor/2019/april/english/ch2.pdf#page=5) found different revenue gaps across groups. TAXDAQ uses the [rounded four-point comparison](https://www.imf.org/en/blogs/articles/2019/04/04/blog-fm-ch2-tackling-corruption-in-government) as a scenario anchor. The income groups, equal weights and linear interpolation are TAXDAQ assumptions. We model the GDP fraction as 0.04 × clamp((0.875 − rank) / 0.75, 0, 1). The endpoints represent the middle ranks of the highest and lowest quartiles. A zero gap means the benchmark is met. It says nothing about whether corruption exists. Differences in tax policy, institutions and economic structure can also explain revenue differences.

The annual scenario multiplies this fraction by current-year forecast GDP. The displayed share divides that amount by the annual tax clock. Daily and shorter periods follow the same clock. The sparkline and year-to-date change hold this fraction fixed across both years, so they follow nominal GDP. They are shown without a rising or falling color because they are not a measured change in losses. The model cannot identify causation or individual losses and is separate from tax category totals.

## Deployment

Every push to `main` starts [Deploy TAXDAQ](https://github.com/Tokens4Humanity/taxdaq/actions/workflows/deploy.yml). GitHub Actions runs the tests, builds the site, checks the sitemap and bundles the Worker. Only the current head of `main` can publish. After deployment, the workflow checks the live commit and client assets in English and Brazilian Portuguese. Use **Run workflow** on `main` to retry the latest release.

Configure `CLOUDFLARE_ACCOUNT_ID` as an Actions secret and `CLOUDFLARE_API_TOKEN` as a secret in the `production` environment restricted to `main`. Give the token [Editor access to the existing taxdaq Worker](https://developers.cloudflare.com/workers/authorization/workers/). The custom domain stays attached in Cloudflare. Only when setting it up or changing it, run `npx wrangler deploy --domain taxdaq.org` with credentials authorized for that zone after building the site. Cloudflare schedules continue to refresh D1 independently.

The production Worker and D1 binding are in wrangler.jsonc. Apply schema.sql to the target database before first release. Use `npm run build`, `npx wrangler deploy --dry-run` and `npx wrangler deploy` with an account authorized for the domain. Forks must supply their own database and domain. Only the compiled client and public assets are served as static files. See NOTICE for attribution.

### Reproducing the audit

Run `python3 scripts/download.py` and `python3 scripts/audit-baselines.py` from the repository root. The audit checks source units and matching observations and writes per-country CSVs and a JSON summary in `work/`. Upstream revisions can change the results. Run `npm test` to check the bundled calendar, projections and breakdowns offline. Rebuild procurement shares with `python3 scripts/procurement.py` and PISA scores with `python3 scripts/pisa.py`.
