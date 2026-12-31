"""
Quantitative trend analyzer and bilingual (EN/KR) macro regime synthesizer.
"""

from datetime import datetime
import numpy as np
import pandas as pd


def _detect_periods_per_year(s: pd.Series, freq: str) -> int:
    f = (freq or "").lower()
    if "quarter" in f:
        return 4
    if "month" in f:
        return 12
    if "week" in f:
        return 52
    return 252


def transform_series(raw: pd.Series, cfg: dict) -> pd.Series:
    """Apply indicator-specific transformation (YoY %, MoM diff, scaling)."""
    if raw is None or raw.empty:
        return pd.Series(dtype=float)
    s = raw.dropna().sort_index().astype(float)
    tf = cfg.get("transform", "level")
    freq = cfg.get("freq", "Daily")

    if tf == "yoy_pct":
        p = _detect_periods_per_year(s, freq)
        out = s.pct_change(periods=p) * 100.0
        return out.dropna()
    if tf == "mom_diff":
        out = s.diff(1)
        return out.dropna()
    if tf == "scale_div_1e6":
        return s / 1_000_000.0
    if tf == "scale_div_1e3":
        return s / 1_000.0
    return s


def _value_at_offset(s: pd.Series, target_dt: pd.Timestamp) -> float | None:
    """Get the latest observation on or before target_dt."""
    if s is None or s.empty:
        return None
    sub = s.loc[s.index <= target_dt]
    if sub.empty:
        return None
    return float(sub.iloc[-1])


def evaluate_signal(value: float | None, cfg: dict) -> str:
    """Return 'green', 'yellow', 'red', or 'neutral' based on indicator rules."""
    if value is None or np.isnan(value):
        return "neutral"
    mode = cfg.get("signal_mode", "pct_neutral")
    th = cfg.get("thresholds", {})

    if mode == "lower_better":
        if value <= th.get("green_max", float("-inf")):
            return "green"
        if value <= th.get("yellow_max", float("inf")):
            return "yellow"
        return "red"

    if mode == "higher_better":
        if value >= th.get("green_min", float("inf")):
            return "green"
        if value >= th.get("yellow_min", float("-inf")):
            return "yellow"
        return "red"

    if mode == "band":
        if th.get("good_low", float("-inf")) <= value <= th.get("good_high", float("inf")):
            return "green"
        if th.get("warn_low", float("-inf")) <= value <= th.get("warn_high", float("inf")):
            return "yellow"
        return "red"

    return "neutral"


def _compute_metrics_for_series(s: pd.Series, cfg: dict) -> dict:
    if s is None or s.empty:
        return {
            "latest": None,
            "date": None,
            "chg_1m": None,
            "chg_3m": None,
            "chg_1y": None,
            "percentile": None,
            "zscore": None,
            "trend_dir": "flat",
            "signal": "neutral",
            "history_pts": [],
        }

    s = s.dropna().sort_index()
    latest = float(s.iloc[-1])
    last_dt = pd.Timestamp(s.index[-1])

    v_1m = _value_at_offset(s, last_dt - pd.DateOffset(months=1))
    v_3m = _value_at_offset(s, last_dt - pd.DateOffset(months=3))
    v_1y = _value_at_offset(s, last_dt - pd.DateOffset(years=1))

    # Avoid comparing identical point when monthly/quarterly series has lag
    if v_1m == latest and len(s) >= 2:
        v_1m = float(s.iloc[-2])

    unit = cfg.get("unit", "")
    # For price indices/commodities/FX, show % change; for rates/YoY %/spreads, show diff
    is_price_like = unit in ("pts", "$", "¥", "ratio", "$T", "$B") and cfg.get("transform", "level") == "level"

    def calc_chg(old_val):
        if old_val is None or np.isnan(old_val):
            return None
        if is_price_like and old_val != 0:
            return ((latest - old_val) / abs(old_val)) * 100.0
        return latest - old_val

    chg_1m = calc_chg(v_1m)
    chg_3m = calc_chg(v_3m)
    chg_1y = calc_chg(v_1y)

    # Historical percentile & z-score over last 10 years (or max available)
    cutoff_10y = last_dt - pd.DateOffset(years=10)
    win = s.loc[s.index >= cutoff_10y]
    if len(win) < 12:
        win = s

    pct = float((win <= latest).mean() * 100.0) if len(win) > 0 else 50.0
    std = float(win.std(ddof=0)) if len(win) > 1 else 0.0
    zscore = float((latest - win.mean()) / std) if std > 1e-9 else 0.0

    # Short-term trend arrow based on 3M (or 1M fallback)
    ref = chg_3m if chg_3m is not None else chg_1m
    if ref is None or abs(ref) < 1e-6:
        trend_dir = "flat"
    elif is_price_like:
        trend_dir = "up" if ref > 1.0 else ("down" if ref < -1.0 else "flat")
    else:
        eps = 0.05 if unit in ("%", "%p") else (0.5 if unit in ("pts", "mos") else 5.0)
        trend_dir = "up" if ref > eps else ("down" if ref < -eps else "flat")

    # Hybrid multi-resolution history for crisp short/medium charts + fast file size:
    #   - Last 5 years: full daily resolution (crisp 3M, 6M, 1Y, 3Y, 5Y)
    #   - 5Y to 10Y:    weekly resolution (crisp 10Y)
    #   - Older than 10Y: monthly resolution up to 40Y (or back to 1913 for SP500)
    hist = s.copy()
    if cfg.get("id") != "SP500":
        cutoff_max = last_dt - pd.DateOffset(years=40)
        hist = hist.loc[hist.index >= cutoff_max]

    if len(hist) > 800:
        cut_5y = last_dt - pd.DateOffset(years=5)
        cut_10y = last_dt - pd.DateOffset(years=10)
        recent_daily = hist.loc[hist.index >= cut_5y]
        mid_weekly = hist.loc[(hist.index >= cut_10y) & (hist.index < cut_5y)].resample("W-FRI").last().dropna()
        old_monthly = hist.loc[hist.index < cut_10y].resample("ME").last().dropna()
        hist = pd.concat([old_monthly, mid_weekly, recent_daily]).sort_index()
        hist = hist[~hist.index.duplicated(keep="last")]

    history_pts = [
        {"d": pd.Timestamp(idx).strftime("%Y-%m-%d"), "v": round(float(val), 4)}
        for idx, val in hist.items()
    ]

    freq_l = (cfg.get("freq") or "").lower()
    if "quarter" in freq_l:
        q = (last_dt.month - 1) // 3 + 1
        date_label = f"{last_dt.year} Q{q}"
    else:
        date_label = last_dt.strftime("%Y-%m-%d")

    return {
        "latest": round(latest, 5),
        "date": date_label,
        "chg_1m": round(chg_1m, 4) if chg_1m is not None else None,
        "chg_3m": round(chg_3m, 4) if chg_3m is not None else None,
        "chg_1y": round(chg_1y, 4) if chg_1y is not None else None,
        "chg_is_pct": is_price_like,
        "percentile": round(pct, 1),
        "zscore": round(zscore, 2),
        "trend_dir": trend_dir,
        "signal": evaluate_signal(latest, cfg),
        "history_pts": history_pts,
    }


def analyze_all(
    indicators: list[dict],
    pillars: list[dict],
    raw_series: dict[str, pd.Series],
    pe_info: dict | tuple[float | None, str],
    intraday_map: dict[str, list[dict]] | None = None,
) -> tuple[dict, dict, dict, dict]:
    """
    Returns:
      results_by_id: dict[id, rich indicator snapshot + history_pts]
      series_by_id:  dict[id, transformed pandas Series for Excel]
      pillar_scores: dict[pillar_id, summary dict]
      brief:         bilingual overall regime summary
    """
    series_by_id: dict[str, pd.Series] = {}
    results_by_id: dict[str, dict] = {}

    # 1. Transform direct FRED/Yahoo series
    for cfg in indicators:
        iid = cfg["id"]
        src = cfg["source"]
        if src in ("fred", "yahoo"):
            raw = raw_series.get(iid)
            series_by_id[iid] = transform_series(raw, cfg) if raw is not None else pd.Series(dtype=float)

    # 2. Compute derived series
    # 2a. Market Breadth: RSP / SPY
    rsp = raw_series.get("AUX_RSP")
    spy = raw_series.get("AUX_SPY")
    if rsp is not None and spy is not None and not rsp.empty and not spy.empty:
        df_rs = pd.concat([rsp.rename("rsp"), spy.rename("spy")], axis=1).dropna()
        if not df_rs.empty:
            series_by_id["RSP_SPY_RATIO"] = df_rs["rsp"] / df_rs["spy"]

    # 2b. Copper / Gold Ratio
    copper = raw_series.get("AUX_COPPER")
    gold = raw_series.get("GOLD")
    if copper is not None and gold is not None and not copper.empty and not gold.empty:
        df_cg = pd.concat([copper.rename("cu"), gold.rename("au")], axis=1).dropna()
        if not df_cg.empty:
            series_by_id["COPPER_GOLD"] = (df_cg["cu"] / df_cg["au"]) * 1.0

    # 2c. Buffett Indicator proxy: Wilshire 5000 / Nominal GDP (%)
    # Scale note: Wilshire 5000 index points roughly match $B market cap (1 pt ~ $1.0B–$1.05B)
    w_s = raw_series.get("AUX_WILSHIRE_FRED")
    if w_s is None or w_s.empty:
        w_s = raw_series.get("AUX_WILSHIRE")
    gdp_s = raw_series.get("AUX_NOM_GDP")
    if w_s is not None and gdp_s is not None and not w_s.empty and not gdp_s.empty:
        w_q = w_s.resample("QE").last().dropna()
        g_q = gdp_s.resample("QE").last().dropna()
        df_b = pd.concat([w_q.rename("w"), g_q.rename("g")], axis=1).ffill().dropna()
        if not df_b.empty:
            # Wilshire index points are ~1x US market cap in $B (approx), FRED GDP is in $B
            series_by_id["BUFFETT_PROXY"] = (df_b["w"] / df_b["g"]) * 100.0

    # 2d. FINRA Margin Debt YoY (%), Margin Debt / GDP (%), and Brokerage Cash / Margin Ratio (%)
    f_debit = raw_series.get("AUX_FINRA_DEBIT")
    f_cash = raw_series.get("AUX_FINRA_FREE_CASH")
    f_mcred = raw_series.get("AUX_FINRA_FREE_MARGIN")
    if f_debit is not None and not f_debit.empty:
        f_debit_s = f_debit.dropna().sort_index().astype(float)
        yoy_margin = (f_debit_s.pct_change(periods=12) * 100.0).dropna()
        if not yoy_margin.empty:
            series_by_id["FINRA_MARGIN_YOY"] = yoy_margin

        if gdp_s is not None and not gdp_s.empty:
            g_m = gdp_s.resample("ME").ffill()
            df_mg = pd.concat([(f_debit_s / 1000.0).rename("m"), g_m.rename("g")], axis=1).ffill().dropna()
            df_mg = df_mg.loc[df_mg.index.isin(f_debit_s.index)]
            if not df_mg.empty:
                series_by_id["MARGIN_TO_GDP"] = (df_mg["m"] / df_mg["g"]) * 100.0

        if f_cash is not None and f_mcred is not None and not f_cash.empty and not f_mcred.empty:
            df_cm = pd.concat(
                [f_debit_s.rename("d"), f_cash.astype(float).rename("c"), f_mcred.astype(float).rename("mc")],
                axis=1,
            ).dropna()
            df_cm = df_cm[df_cm["d"] > 0]
            if not df_cm.empty:
                series_by_id["FINRA_CASH_MARGIN_RATIO"] = ((df_cm["c"] + df_cm["mc"]) / df_cm["d"]) * 100.0

    # 2e. Total Money Market Funds / US Equity Market Cap (%)
    mmf_tot = raw_series.get("AUX_MMF_TOTAL")
    if mmf_tot is not None and w_s is not None and not mmf_tot.empty and not w_s.empty:
        mmf_q = (mmf_tot.dropna().sort_index().astype(float) / 1000.0).resample("QE").last().dropna()
        w_q2 = w_s.resample("QE").last().dropna()
        df_mmf = pd.concat([mmf_q.rename("mmf"), w_q2.rename("w")], axis=1).ffill().dropna()
        df_mmf = df_mmf[df_mmf["w"] > 0]
        if not df_mmf.empty:
            series_by_id["MMF_TO_MKTCAP"] = (df_mmf["mmf"] / df_mmf["w"]) * 100.0

    # 2e2. Fed Net Liquidity ($T) = Fed Total Assets ($T) - TGA ($T) - ON RRP ($T)
    fed_a = series_by_id.get("FED_ASSETS_T")
    tga_s = series_by_id.get("TGA_T")
    rrp_s = series_by_id.get("RRP_B")
    if fed_a is not None and tga_s is not None and not fed_a.empty and not tga_s.empty:
        rrp_t = (rrp_s / 1000.0) if (rrp_s is not None and not rrp_s.empty) else pd.Series(0.0, index=fed_a.index)
        df_nl = pd.concat([fed_a.rename("walcl"), tga_s.rename("tga"), rrp_t.rename("rrp")], axis=1).sort_index()
        df_nl["rrp"] = df_nl["rrp"].ffill().fillna(0.0)
        df_nl = df_nl.dropna(subset=["walcl", "tga"])
        if not df_nl.empty:
            series_by_id["NET_LIQUIDITY_T"] = df_nl["walcl"] - df_nl["tga"] - df_nl["rrp"]

    # 2e3. Big Tech 4 (GOOGL, AMZN, MSFT, META) SEC EDGAR XBRL TTM CapEx, FCF & CapEx/OCF%
    bigtech_map_keys = [
        ("BIGTECH_CAPEX_B", "AUX_BIGTECH_CAPEX_B"),
        ("BIGTECH_FCF_B", "AUX_BIGTECH_FCF_B"),
        ("BIGTECH_CAPEX_OCF", "AUX_BIGTECH_CAPEX_OCF"),
        ("GOOGL_CAPEX_B", "AUX_SEC_GOOGL_CAPEX_B"),
        ("GOOGL_FCF_B", "AUX_SEC_GOOGL_FCF_B"),
        ("AMZN_CAPEX_B", "AUX_SEC_AMZN_CAPEX_B"),
        ("AMZN_FCF_B", "AUX_SEC_AMZN_FCF_B"),
        ("MSFT_CAPEX_B", "AUX_SEC_MSFT_CAPEX_B"),
        ("MSFT_FCF_B", "AUX_SEC_MSFT_FCF_B"),
        ("META_CAPEX_B", "AUX_SEC_META_CAPEX_B"),
        ("META_FCF_B", "AUX_SEC_META_FCF_B"),
    ]
    for target_id, aux_id in bigtech_map_keys:
        bs = raw_series.get(aux_id)
        if bs is not None and not bs.empty:
            series_by_id[target_id] = bs.dropna().sort_index().astype(float)

    # 2f. S&P 500 Trailing & Forward P/E (current snapshots) & Implied ERP
    if isinstance(pe_info, dict):
        tr_pe_val, tr_pe_note = pe_info.get("trailing", (None, "Unavailable"))
        fw_pe_val, fw_pe_note = pe_info.get("forward", (None, "Unavailable"))
    else:
        tr_pe_val, tr_pe_note = pe_info
        fw_pe_val, fw_pe_note = None, "Unavailable"
    dgs10_s = series_by_id.get("DGS10", pd.Series(dtype=float))
    dgs10_latest = float(dgs10_s.iloc[-1]) if not dgs10_s.empty else None
    today_str = datetime.now().strftime("%Y-%m-%d")

    # 3. Build rich result dict for every indicator
    for cfg in indicators:
        iid = cfg["id"]
        if iid == "SP500_TRAILING_PE":
            metrics = {
                "latest": round(tr_pe_val, 2) if tr_pe_val is not None else None,
                "date": today_str if tr_pe_val is not None else None,
                "chg_1m": None,
                "chg_3m": None,
                "chg_1y": None,
                "chg_is_pct": False,
                "percentile": None,
                "zscore": None,
                "trend_dir": "flat",
                "signal": evaluate_signal(tr_pe_val, cfg),
                "history_pts": [],
                "source_note": tr_pe_note,
            }
        elif iid == "SP500_FWD_PE":
            metrics = {
                "latest": round(fw_pe_val, 2) if fw_pe_val is not None else None,
                "date": today_str if fw_pe_val is not None else None,
                "chg_1m": None,
                "chg_3m": None,
                "chg_1y": None,
                "chg_is_pct": False,
                "percentile": None,
                "zscore": None,
                "trend_dir": "flat",
                "signal": evaluate_signal(fw_pe_val, cfg),
                "history_pts": [],
                "source_note": fw_pe_note,
            }
        elif iid == "ERP":
            erp_val = None
            base_pe = fw_pe_val if (fw_pe_val and fw_pe_val > 0) else tr_pe_val
            erp_basis = "Forward Earnings Yield (1/Fwd PE)" if (fw_pe_val and fw_pe_val > 0) else "Trailing Earnings Yield (1/TTM PE)"
            if base_pe and base_pe > 0 and dgs10_latest is not None:
                earnings_yield = (1.0 / base_pe) * 100.0
                erp_val = earnings_yield - dgs10_latest
            metrics = {
                "latest": round(erp_val, 2) if erp_val is not None else None,
                "date": today_str if erp_val is not None else None,
                "chg_1m": None,
                "chg_3m": None,
                "chg_1y": None,
                "chg_is_pct": False,
                "percentile": None,
                "zscore": None,
                "trend_dir": "flat",
                "signal": evaluate_signal(erp_val, cfg),
                "history_pts": [],
                "source_note": f"{erp_basis} − 10Y Treasury Yield",
            }
        else:
            metrics = _compute_metrics_for_series(series_by_id.get(iid, pd.Series(dtype=float)), cfg)

        metrics["intraday_pts"] = (intraday_map or {}).get(iid, [])
        results_by_id[iid] = {**cfg, **metrics}

    # 4. Score each pillar
    pillar_scores = {}
    score_map = {"green": 2, "yellow": 1, "red": 0}
    for p in pillars:
        pid = p["id"]
        items = [r for r in results_by_id.values() if r["pillar"] == pid and r["signal"] in score_map]
        if items:
            avg = sum(score_map[x["signal"]] for x in items) / (2.0 * len(items)) * 100.0
            status = "green" if avg >= 68 else ("yellow" if avg >= 42 else "red")
            counts = {
                "green": sum(1 for x in items if x["signal"] == "green"),
                "yellow": sum(1 for x in items if x["signal"] == "yellow"),
                "red": sum(1 for x in items if x["signal"] == "red"),
            }
        else:
            avg = 50.0
            status = "neutral"
            counts = {"green": 0, "yellow": 0, "red": 0}
        pillar_scores[pid] = {
            **p,
            "score": round(avg, 0),
            "status": status,
            "counts": counts,
            "total_indicators": sum(1 for r in results_by_id.values() if r["pillar"] == pid),
        }

    # 5. Synthesize bilingual Macro Regime Brief
    brief = _build_bilingual_brief(results_by_id, pillar_scores)
    return results_by_id, series_by_id, pillar_scores, brief


def _fmt(r: dict, default="N/A") -> str:
    v = r.get("latest")
    if v is None:
        return default
    dec = r.get("decimals", 2)
    unit = r.get("unit", "")
    num = f"{v:,.{dec}f}"
    if unit == "$":
        return f"${num}"
    if unit == "¥":
        return f"¥{num}"
    if unit in ("$T", "$B"):
        return f"${num}{unit[1:]}"
    if unit in ("%", "%p", "x"):
        return f"{num}{unit}"
    return f"{num} {unit}".strip()


def _build_bilingual_brief(results: dict, pillar_scores: dict) -> dict:
    scored = [p["score"] for p in pillar_scores.values() if p["status"] != "neutral"]
    overall_score = round(sum(scored) / len(scored), 0) if scored else 50.0

    cpi = results.get("CPI_YOY", {})
    core_pce = results.get("CORE_PCE_YOY", {})
    gdp = results.get("REAL_GDP_YOY", {})
    unrate = results.get("UNRATE", {})
    icsa = results.get("ICSA", {})
    dgs10 = results.get("DGS10", {})
    spread = results.get("T10Y2Y", {})
    real10 = results.get("DFII10", {})
    hy = results.get("HY_SPREAD", {})
    vix = results.get("VIX", {})
    erp = results.get("ERP", {})
    tr_pe = results.get("SP500_TRAILING_PE", {})
    pe = results.get("SP500_FWD_PE", {})
    buffett = results.get("BUFFETT_PROXY", {})
    gold = results.get("GOLD", {})
    margin_yoy = results.get("FINRA_MARGIN_YOY", {})
    margin_gdp = results.get("MARGIN_TO_GDP", {})
    cash_margin = results.get("FINRA_CASH_MARGIN_RATIO", {})
    mmf_ratio = results.get("MMF_TO_MKTCAP", {})
    retail_mmf = results.get("RETAIL_MMF_T", {})

    # Regime classification
    gdp_v = gdp.get("latest")
    pce_v = core_pce.get("latest")
    hy_v = hy.get("latest")

    if hy_v is not None and hy_v >= 5.0:
        regime_en = "Credit Stress / Defensive Watch"
        regime_kr = "신용 경색 경계 / 방어 국면"
        regime_color = "red"
    elif gdp_v is not None and pce_v is not None:
        if gdp_v >= 2.0 and pce_v <= 2.6:
            regime_en = "Soft Landing / Balanced Expansion"
            regime_kr = "연착륙 / 균형 확장 국면"
            regime_color = "green"
        elif gdp_v >= 1.5 and pce_v > 2.6:
            regime_en = "Expansion with Sticky Inflation"
            regime_kr = "경기 확장 + 물가 고착(끈적한 인플레)"
            regime_color = "yellow"
        elif gdp_v < 1.5 and pce_v > 2.6:
            regime_en = "Stagflation Risk Watch"
            regime_kr = "스태그플레이션 경계"
            regime_color = "red"
        else:
            regime_en = "Disinflationary Slowdown"
            regime_kr = "물가 둔화 속 경기 감속"
            regime_color = "yellow"
    else:
        regime_en = "Mixed / Transition Regime"
        regime_kr = "혼조 / 전환 국면"
        regime_color = "yellow"

    # Build concise bullets (EN & KR)
    bullets_en = [
        f"Growth & Inflation: Real GDP YoY is {_fmt(gdp)}, while Headline CPI is {_fmt(cpi)} and the Fed's preferred Core PCE is {_fmt(core_pce)}.",
        f"Labor Market: Unemployment stands at {_fmt(unrate)} with weekly initial jobless claims at {_fmt(icsa)} (watch >250k–300k for cooling).",
        f"Rates & Curve: 10Y Treasury yields {_fmt(dgs10)}, 10Y–2Y spread is {_fmt(spread)}, and 10Y Real Yield (TIPS) is {_fmt(real10)}.",
        f"Credit & Stress: High-Yield credit spreads are {_fmt(hy)} and VIX is {_fmt(vix)} — {'credit markets are calm.' if (hy_v or 0) < 4.0 else 'elevated credit caution.'}",
        f"Valuation & Gold: S&P 500 Forward P/E is {_fmt(pe)} vs. Trailing P/E {_fmt(tr_pe)} (implied ERP {_fmt(erp)}), Buffett Indicator is {_fmt(buffett)}, and Gold trades near {_fmt(gold)}.",
        f"Leverage & Cash: FINRA Margin Debt YoY is {_fmt(margin_yoy)} ({_fmt(margin_gdp)} of GDP), Brokerage Cash/Margin ratio is {_fmt(cash_margin)}, Retail MMF cash is {_fmt(retail_mmf)}, and Total MMF / Market Cap is {_fmt(mmf_ratio)}.",
    ]

    bullets_kr = [
        f"성장 및 물가: 실질 GDP(전년비)는 {_fmt(gdp)}, 헤드라인 CPI는 {_fmt(cpi)}, 연준 핵심 지표인 근원 PCE는 {_fmt(core_pce)}입니다.",
        f"고용 시장: 실업률은 {_fmt(unrate)}, 주간 신규 실업수당 청구는 {_fmt(icsa)} 수준입니다 (25만~30만 건 상향 돌파 여부 주시).",
        f"금리 및 곡선: 미국 국채 10년물 금리는 {_fmt(dgs10)}, 장단기 금리차(10Y-2Y)는 {_fmt(spread)}, 10년 실질금리(TIPS)는 {_fmt(real10)}입니다.",
        f"신용 및 변동성: 하이일드 스프레드는 {_fmt(hy)}, VIX 지수는 {_fmt(vix)}로 {'신용시장은 비교적 안정적입니다.' if (hy_v or 0) < 4.0 else '신용 위험에 대한 경계가 필요합니다.'}",
        f"밸류에이션 및 금: S&P 500 선행 PER은 {_fmt(pe)}, 후행 PER은 {_fmt(tr_pe)} (주식위험프리미엄 ERP {_fmt(erp)}), 버핏 지수는 {_fmt(buffett)}, 금 가격은 {_fmt(gold)} 부근입니다.",
        f"신용거래 및 대기현금: FINRA 신용융자 전년비는 {_fmt(margin_yoy)} (GDP 대비 {_fmt(margin_gdp)}), 증권계좌 예탁금/신용 비율은 {_fmt(cash_margin)}, 개인 MMF는 {_fmt(retail_mmf)}, 전체 MMF/시총 비율은 {_fmt(mmf_ratio)}입니다.",
    ]

    # Simple tactical takeaways for Stocks / Bonds / Gold
    erp_v = erp.get("latest")
    eq_note_en = (
        "Rich valuations (low ERP) favor disciplined diversification & quality cash-flow stocks over chasing momentum."
        if (erp_v is not None and erp_v < 1.0)
        else "Reasonable risk/reward supports core equity exposure; monitor breadth (RSP/SPY) and HY spreads."
    )
    eq_note_kr = (
        "높은 밸류에이션(낮은 ERP) 구간이므로 추격 매수보다 현금흐름이 탄탄한 우량주 및 분산 투자가 유리합니다."
        if (erp_v is not None and erp_v < 1.0)
        else "적정 수준의 위험보상 구간으로 핵심 주식 비중 유지가 유효하며, 시장 폭(RSP/SPY)과 하이일드 스프레드를 함께 점검하세요."
    )

    bond_note_en = (
        f"With 10Y yields at {_fmt(dgs10)} and real yields at {_fmt(real10)}, intermediate/individual Treasuries offer attractive income and recession ballast."
        if (dgs10.get("latest") or 0) >= 3.8
        else "Lower Treasury yields offer less income cushion; balance duration carefully against inflation risks."
    )
    bond_note_kr = (
        f"국채 10년물({_fmt(dgs10)})과 실질금리({_fmt(real10)}) 수준을 고려할 때 중기채 또는 만기보유 개별 국채는 매력적인 이자와 침체 방어 수단이 됩니다."
        if (dgs10.get("latest") or 0) >= 3.8
        else "국채 금리 쿠션이 낮으므로 인플레이션 재반등 위험을 고려해 듀레이션을 신중히 조절하세요."
    )

    gold_note_en = "High federal debt/GDP trends support holding a strategic Gold allocation as a long-term fiscal & inflation hedge."
    gold_note_kr = "높은 GDP 대비 연방 부채 비율을 감안할 때 금은 장기 재정·인플레이션 리스크 헤지 자산으로 유효합니다."

    return {
        "overall_score": overall_score,
        "regime_en": regime_en,
        "regime_kr": regime_kr,
        "regime_color": regime_color,
        "bullets_en": bullets_en,
        "bullets_kr": bullets_kr,
        "asset_views": [
            {"asset_en": "US Equities", "asset_kr": "미국 주식", "note_en": eq_note_en, "note_kr": eq_note_kr},
            {"asset_en": "Treasuries & Bonds", "asset_kr": "국채 및 채권", "note_en": bond_note_en, "note_kr": bond_note_kr},
            {"asset_en": "Gold & Real Assets", "asset_kr": "금 및 실물자산", "note_en": gold_note_en, "note_kr": gold_note_kr},
        ],
        "generated_at": _now_central_str(),
    }


def _now_central_str() -> str:
    try:
        from zoneinfo import ZoneInfo
        return datetime.now(ZoneInfo("America/Chicago")).strftime("%Y-%m-%d %H:%M %Z")
    except Exception:
        return datetime.now().strftime("%Y-%m-%d %H:%M")


def build_two_month_calendar(official_releases: list[dict]) -> list[dict]:
    """
    Build structured Current Month and Next Month release schedules automatically
    anchored to today's date, combining official Fed/BLS/BEA dates with recurring
    weekly Initial Jobless Claims (Thursdays) and ISM PMI (1st & 3rd business days).
    """
    import calendar as _cal
    from datetime import date

    today = date.today()
    months_to_build = [
        (today.year, today.month),
        (today.year + (1 if today.month == 12 else 0), 1 if today.month == 12 else today.month + 1),
    ]

    official_by_ym = {}
    for ev in official_releases:
        ym = ev["date"][:7]
        official_by_ym.setdefault(ym, []).append(ev)

    out = []
    for y, m in months_to_build:
        ym_key = f"{y:04d}-{m:02d}"
        month_label_en = date(y, m, 1).strftime("%B %Y")
        month_label_kr = f"{y}년 {m}월"
        events = []

        # 1. Official Fed / BLS / BEA dates
        for ev in official_by_ym.get(ym_key, []):
            events.append(dict(ev))

        # 2. Recurring business-day & Thursday dates
        num_days = _cal.monthrange(y, m)[1]
        biz_days = []
        thursdays = []
        for d in range(1, num_days + 1):
            dt = date(y, m, d)
            wd = dt.weekday()
            # Skip Jan 1 New Year's Day & Dec 25 Christmas
            if (m == 1 and d == 1) or (m == 12 and d == 25):
                continue
            if wd < 5:
                biz_days.append(dt)
            if wd == 3:
                thursdays.append(dt)

        if len(biz_days) >= 1:
            events.append({
                "date": biz_days[0].strftime("%Y-%m-%d"),
                "time": "10:00 ET",
                "event_en": "ISM Manufacturing PMI (Est. 1st Biz Day)",
                "event_kr": "ISM 제조업 PMI (매월 첫 영업일)",
                "impact": "Medium-High",
                "source": "ISM",
            })
        if len(biz_days) >= 3:
            events.append({
                "date": biz_days[2].strftime("%Y-%m-%d"),
                "time": "10:00 ET",
                "event_en": "ISM Services PMI (Est. 3rd Biz Day)",
                "event_kr": "ISM 서비스업 PMI (매월 3번째 영업일)",
                "impact": "Medium-High",
                "source": "ISM",
            })
        for th in thursdays:
            events.append({
                "date": th.strftime("%Y-%m-%d"),
                "time": "08:30 ET",
                "event_en": "Initial Jobless Claims (Weekly)",
                "event_kr": "주간 신규 실업수당 청구 건수",
                "impact": "Medium",
                "source": "DOL",
            })

        # Sort chronologically and tag Past / Today / Upcoming
        events.sort(key=lambda x: (x["date"], x["time"]))
        today_str = today.strftime("%Y-%m-%d")
        for ev in events:
            if ev["date"] < today_str:
                ev["status"] = "past"
            elif ev["date"] == today_str:
                ev["status"] = "today"
            else:
                ev["status"] = "upcoming"

        out.append({
            "ym": ym_key,
            "label_en": month_label_en,
            "label_kr": month_label_kr,
            "events": events,
        })
    return out
