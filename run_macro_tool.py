#!/usr/bin/env python3
"""
One-command runner for the independent US Macro & Market Trend Tracker.
Generates both:
  - output/macro_dashboard.html  (interactive bilingual dashboard)
  - output/us_macro_data.xlsx    (paired 7-tab Excel workbook with glossary)

Usage:
  python3 run_macro_tool.py              # uses 12h cache when fresh
  python3 run_macro_tool.py --no-cache   # forces fresh live download
  python3 run_macro_tool.py --open       # opens dashboard in browser when done
"""

import argparse
import os
import webbrowser
from concurrent.futures import ThreadPoolExecutor, as_completed

from indicators import (
    AUX_SERIES,
    CALENDAR_EVENTS,
    CHART_GUIDES,
    CHART_OVERLAYS,
    INDICATORS,
    MARKET_EVENTS,
    NEWS_FEEDS,
    OFFICIAL_RELEASES,
    PILLARS,
)
from data_fetcher import (
    fetch_bigtech_sec_data,
    fetch_finra_margin_data,
    fetch_fred_series,
    fetch_ndx_long_history,
    fetch_rss_news,
    fetch_sp500_long_history,
    fetch_sp500_pe_best_effort,
    fetch_yahoo_intraday,
    fetch_yahoo_series,
)
from analyzer import analyze_all, build_two_month_calendar
from excel_builder import build_excel
from dashboard_builder import build_dashboard


def main():
    parser = argparse.ArgumentParser(description="US Macro & Market Trend Tracker")
    parser.add_argument("--no-cache", action="store_true", help="Force fresh download from FRED/Yahoo/RSS")
    parser.add_argument("--open", action="store_true", help="Open the dashboard HTML in your default browser")
    args = parser.parse_args()

    use_cache = not args.no_cache
    base_dir = os.path.dirname(os.path.abspath(__file__))
    out_dir = os.path.join(base_dir, "output")
    os.makedirs(out_dir, exist_ok=True)

    print("=== US Macro & Market Trend Tracker ===")
    print(f"Fetching indicators ({'cached if fresh' if use_cache else 'forced live refresh'})...\n")

    raw_series = {}
    ok_count = 0
    fail_list = []

    def _fetch_one(cfg):
        iid = cfg["id"]
        src = cfg["source"]
        sym = cfg["symbol"]
        if iid == "SP500":
            s = fetch_sp500_long_history(use_cache=use_cache)
        elif iid == "NDX":
            s = fetch_ndx_long_history(use_cache=use_cache)
        else:
            s = fetch_fred_series(sym, use_cache=use_cache) if src == "fred" else fetch_yahoo_series(sym, use_cache=use_cache)
        if (s is None or s.empty) and cfg.get("fallback_source"):
            fb_src = cfg["fallback_source"]
            fb_sym = cfg["fallback_symbol"]
            s = fetch_fred_series(fb_sym, use_cache=use_cache) if fb_src == "fred" else fetch_yahoo_series(fb_sym, use_cache=use_cache)
        return iid, s

    direct_cfgs = [c for c in INDICATORS if c["source"] in ("fred", "yahoo")]
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = {pool.submit(_fetch_one, cfg): cfg["id"] for cfg in direct_cfgs}
        aux_futures = {
            pool.submit(
                lambda a: (
                    a["id"],
                    fetch_fred_series(a["symbol"], use_cache=use_cache)
                    if a["source"] == "fred"
                    else fetch_yahoo_series(a["symbol"], use_cache=use_cache),
                ),
                aux,
            ): aux["id"]
            for aux in AUX_SERIES
        }
        finra_future = pool.submit(fetch_finra_margin_data, use_cache)
        bigtech_future = pool.submit(fetch_bigtech_sec_data, use_cache)
        pe_future = pool.submit(fetch_sp500_pe_best_effort, use_cache)
        news_future = pool.submit(fetch_rss_news, NEWS_FEEDS, 5, use_cache)
        intraday_override = {"DGS10": "^TNX"}
        intraday_syms = [
            (
                c["id"],
                intraday_override[c["id"]]
                if c["id"] in intraday_override
                else (c["symbol"] if c["source"] == "yahoo" else c.get("fallback_symbol")),
            )
            for c in INDICATORS
            if c["id"] in ("SP500", "NDX", "RUT", "GOLD", "WTI_OIL", "DXY", "USD_JPY", "VIX", "MOVE", "DGS10")
        ]
        intraday_futures = {
            pool.submit(lambda pair: (pair[0], fetch_yahoo_intraday(pair[1], use_cache=use_cache)), pair): pair[0]
            for pair in intraday_syms
        }

        fetched_map = {}
        for fut in as_completed(futures):
            iid, s = fut.result()
            fetched_map[iid] = s

        for fut in as_completed(aux_futures):
            aid, s = fut.result()
            if s is not None and not s.empty:
                raw_series[aid] = s

        finra_map = finra_future.result() or {}
        for fk, fs in finra_map.items():
            if fs is not None and not fs.empty:
                raw_series[fk] = fs

        bigtech_map = bigtech_future.result() or {}
        for bk, bs in bigtech_map.items():
            if bs is not None and not bs.empty:
                raw_series[bk] = bs

        intraday_map = {}
        for fut in as_completed(intraday_futures):
            iid_i, ipts = fut.result()
            if ipts:
                intraday_map[iid_i] = ipts

        pe_info = pe_future.result()
        news = news_future.result()

    for cfg in direct_cfgs:
        iid = cfg["id"]
        s = fetched_map.get(iid)
        if s is not None and not s.empty:
            raw_series[iid] = s
            ok_count += 1
            print(f"  [OK] {iid:<22} ({len(s):>5} pts, latest {str(s.index[-1])[:10]})")
        else:
            fail_list.append(iid)
            print(f"  [--] {iid:<22} (unavailable)")

    if "AUX_FINRA_DEBIT" in raw_series:
        fd = raw_series["AUX_FINRA_DEBIT"]
        print(f"  [OK] {'FINRA_MARGIN_STATS':<22} ({len(fd):>5} mos, latest {str(fd.index[-1])[:10]})")
    else:
        print(f"  [--] {'FINRA_MARGIN_STATS':<22} (unavailable)")

    if "AUX_BIGTECH_CAPEX_B" in raw_series:
        bt = raw_series["AUX_BIGTECH_CAPEX_B"]
        print(f"  [OK] {'BIGTECH4_SEC_EDGAR':<22} ({len(bt):>5} qtrs, latest {str(bt.index[-1])[:10]})")
    else:
        print(f"  [--] {'BIGTECH4_SEC_EDGAR':<22} (unavailable)")

    tr_v, tr_n = pe_info.get("trailing", (None, "Unavailable"))
    fw_v, fw_n = pe_info.get("forward", (None, "Unavailable"))
    print(f"\n  S&P 500 Trailing P/E: {tr_v} ({tr_n})")
    print(f"  S&P 500 Forward P/E : {fw_v} ({fw_n})")
    print(f"  News headlines fetched: {len(news)}")

    print("\nAnalyzing trends, 2-month calendar, and bilingual regime brief...")
    results_by_id, series_by_id, pillar_scores, brief = analyze_all(
        INDICATORS, PILLARS, raw_series, pe_info, intraday_map=intraday_map
    )
    monthly_calendar = build_two_month_calendar(OFFICIAL_RELEASES)

    excel_path = os.path.join(out_dir, "us_macro_data.xlsx")
    dash_path = os.path.join(out_dir, "macro_dashboard.html")

    print("Building Excel workbook...")
    build_excel(
        excel_path,
        PILLARS,
        INDICATORS,
        results_by_id,
        series_by_id,
        pillar_scores,
        brief,
        news,
        CALENDAR_EVENTS,
        monthly_calendar=monthly_calendar,
    )

    print("Building interactive HTML dashboard...")
    build_dashboard(
        dash_path,
        PILLARS,
        results_by_id,
        pillar_scores,
        brief,
        CHART_OVERLAYS,
        news,
        CALENDAR_EVENTS,
        monthly_calendar=monthly_calendar,
        market_events=MARKET_EVENTS,
        chart_guides=CHART_GUIDES,
    )

    print("Syncing docs/ folder for GitHub Pages...")
    import shutil
    docs_dir = os.path.join(base_dir, "docs")
    os.makedirs(docs_dir, exist_ok=True)
    shutil.copy2(dash_path, os.path.join(docs_dir, "index.html"))
    shutil.copy2(excel_path, os.path.join(docs_dir, "us_macro_data.xlsx"))
    with open(os.path.join(docs_dir, ".nojekyll"), "w", encoding="utf-8") as f:
        f.write("")

    print("\n=== DONE ===")
    print(f"Direct series loaded : {ok_count}")
    if fail_list:
        print(f"Unavailable series   : {', '.join(fail_list)}")
    print(f"Regime               : {brief['regime_en']} ({brief['regime_kr']}) | Score: {int(brief['overall_score'])}/100")
    print(f"Dashboard HTML       : {dash_path}")
    print(f"Paired Excel Workbook: {excel_path}")
    print(f"GitHub Pages Bundle  : {os.path.join(docs_dir, 'index.html')}")

    if args.open:
        webbrowser.open(f"file://{dash_path}")


if __name__ == "__main__":
    main()
