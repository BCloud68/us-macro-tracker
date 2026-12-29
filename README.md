# US Macro & Market Trend Tracker (미국 거시경제 및 시장 동향 도구)

An independent, zero-cost Python tool that pulls live US macroeconomic, bond, credit, equity, housing, and commodity data from free public sources (**FRED**, **Yahoo Finance**, and **RSS news feeds**), runs short-term & long-term trend analysis, and outputs:

1. **`output/macro_dashboard.html`** — Interactive, mobile-responsive bilingual dashboard (EN / KR / Both toggle)
   - Overall Macro Score & 6-Pillar Scorecard (Green / Yellow / Red)
   - Automated bilingual Trend Brief & Asset-Class Implications
   - Searchable, sortable Indicator Matrix with 1M/3M/1Y changes & 10Y historical percentile
   - Interactive Charts (Single indicator & Dual-Axis Overlays, 1Y–MAX toggles)
   - Searchable Bilingual Glossary (`용어사전`) + clickable row pop-ups
   - Recent Macro News & Recurring Key Release Calendar
2. **`output/us_macro_data.xlsx`** — Paired 7-tab Excel workbook
   - `Summary_Snapshot`, `Glossary_EN_KR`, `Growth_Inflation`, `Labor_Housing`, `Rates_Liquidity_Credit`, `Equities_Commodities`, `News_Calendar`

## How to Run

```bash
cd /Users/Peter/Documents/My_Projects/US_Macro_Tracker
python3 run_macro_tool.py --open
```

- Force a fresh live download (ignoring the 12-hour cache):
  ```bash
  python3 run_macro_tool.py --no-cache --open
  ```

## File Structure

- `indicators.py` — Master indicator roster, source codes, Green/Yellow/Red thresholds, chart overlays, and full EN/KR glossary. Edit this file to add or remove indicators.
- `data_fetcher.py` — Zero-key fetcher for FRED CSVs, Yahoo Finance charts, S&P 500 P/E, and RSS news (caches in `data/cache/`).
- `analyzer.py` — Transforms, ratios (`RSP/SPY`, `Copper/Gold`, `Buffett Indicator`, `ERP`), percentiles, signals, and bilingual regime synthesis.
- `excel_builder.py` — Builds formatted `output/us_macro_data.xlsx`.
- `dashboard_builder.py` — Builds standalone `output/macro_dashboard.html`.
- `run_macro_tool.py` — One-command entry point.
