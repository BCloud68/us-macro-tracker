"""
Zero-key live data fetcher for FRED, Yahoo Finance, S&P 500 P/E proxy, and RSS news.
Uses Python standard library + pandas only (no yfinance or fredapi required).
"""

import io
import json
import os
import re
import subprocess
import threading
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

import pandas as pd

CACHE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "cache")
DEFAULT_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)",
    "Accept": "text/html,application/json,text/csv,*/*",
}

_YAHOO_LOCK = threading.Lock()
_LAST_YAHOO_TS = 0.0


def _ensure_cache_dir():
    os.makedirs(CACHE_DIR, exist_ok=True)


def _is_cache_fresh(path: str, max_age_hours: float = 12.0) -> bool:
    if not os.path.exists(path):
        return False
    if os.path.getsize(path) < 40:
        return False
    age_sec = time.time() - os.path.getmtime(path)
    return age_sec < (max_age_hours * 3600.0)


def _curl_get(url: str, timeout: int = 16, send_ua: bool = False) -> str | None:
    """Use native curl (handles HTTP/2 & TLS cleanly on macOS/Linux)."""
    cmd = ["curl", "-sSL", "--max-time", str(timeout)]
    if send_ua:
        cmd += ["-A", DEFAULT_HEADERS["User-Agent"]]
    cmd.append(url)
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout + 3,
        )
        if proc.returncode == 0 and proc.stdout:
            return proc.stdout
    except Exception:
        pass
    return None


def _urllib_get(url: str, timeout: int = 12) -> str | None:
    try:
        req = urllib.request.Request(url, headers=DEFAULT_HEADERS)
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
        return raw.decode("utf-8", errors="replace")
    except Exception:
        return None


def fetch_fred_series(series_id: str, use_cache: bool = True) -> pd.Series | None:
    """Fetch a historical time series from FRED public CSV endpoint via native curl."""
    _ensure_cache_dir()
    cache_path = os.path.join(CACHE_DIR, f"fred_{series_id}.csv")
    text = None

    if use_cache and _is_cache_fresh(cache_path):
        with open(cache_path, "r", encoding="utf-8") as f:
            text = f.read()
    else:
        url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={urllib.parse.quote(series_id)}"
        text = _curl_get(url, timeout=16, send_ua=False)
        if text and ("DATE" in text[:80] or "observation_date" in text[:80]):
            with open(cache_path, "w", encoding="utf-8") as f:
                f.write(text)
        else:
            text = None
            if os.path.exists(cache_path) and os.path.getsize(cache_path) >= 40:
                with open(cache_path, "r", encoding="utf-8") as f:
                    text = f.read()

    if not text:
        return None

    try:
        df = pd.read_csv(io.StringIO(text))
        date_col = df.columns[0]
        val_col = df.columns[1]
        df[date_col] = pd.to_datetime(df[date_col], errors="coerce")
        df[val_col] = pd.to_numeric(df[val_col], errors="coerce")
        df = df.dropna(subset=[date_col, val_col]).sort_values(date_col)
        if df.empty:
            return None
        s = pd.Series(df[val_col].values, index=df[date_col].values, name=series_id)
        s = s[~s.index.duplicated(keep="last")]
        return s
    except Exception:
        return None


def fetch_yahoo_series(symbol: str, range_str: str = "20y", use_cache: bool = True, cache_suffix: str = "") -> pd.Series | None:
    """Fetch daily closing prices from Yahoo Finance v8 chart endpoint (rate-limit safe)."""
    global _LAST_YAHOO_TS
    _ensure_cache_dir()
    safe_sym = re.sub(r"[^A-Za-z0-9_.-]", "_", symbol)
    cache_path = os.path.join(CACHE_DIR, f"yahoo_{safe_sym}{cache_suffix}.json")
    raw_json = None

    if use_cache and _is_cache_fresh(cache_path):
        with open(cache_path, "r", encoding="utf-8") as f:
            raw_json = f.read()
    else:
        encoded = urllib.parse.quote(symbol)
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{encoded}?range={range_str}&interval=1d"
        with _YAHOO_LOCK:
            wait = 0.40 - (time.time() - _LAST_YAHOO_TS)
            if wait > 0:
                time.sleep(wait)
            raw_json = _urllib_get(url, timeout=12)
            _LAST_YAHOO_TS = time.time()

        valid = False
        if raw_json and raw_json.lstrip().startswith("{"):
            try:
                parsed = json.loads(raw_json)
                if parsed.get("chart", {}).get("result"):
                    valid = True
            except Exception:
                valid = False

        if valid:
            with open(cache_path, "w", encoding="utf-8") as f:
                f.write(raw_json)
        else:
            raw_json = None
            if os.path.exists(cache_path) and os.path.getsize(cache_path) >= 40:
                with open(cache_path, "r", encoding="utf-8") as f:
                    raw_json = f.read()

    if not raw_json:
        return None

    try:
        data = json.loads(raw_json)
        result = data.get("chart", {}).get("result", [])
        if not result:
            return None
        timestamps = result[0].get("timestamp", [])
        closes = result[0].get("indicators", {}).get("quote", [{}])[0].get("close", [])
        if not timestamps or not closes:
            return None
        dates = [datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d") for ts in timestamps]
        df = pd.DataFrame({"date": pd.to_datetime(dates), "val": pd.to_numeric(closes, errors="coerce")})
        df = df.dropna(subset=["date", "val"]).sort_values("date")
        if df.empty:
            return None
        s = pd.Series(df["val"].values, index=df["date"].values, name=symbol)
        s = s[~s.index.duplicated(keep="last")]
        return s
    except Exception:
        return None


def fetch_yahoo_intraday(symbol: str, use_cache: bool = True) -> list[dict]:
    """Fetch 5-minute intraday points for the latest trading day (for 1D chart view)."""
    global _LAST_YAHOO_TS
    _ensure_cache_dir()
    safe_sym = re.sub(r"[^A-Za-z0-9_.-]", "_", symbol)
    cache_path = os.path.join(CACHE_DIR, f"yahoo_1d_{safe_sym}.json")
    raw_json = None

    if use_cache and _is_cache_fresh(cache_path, max_age_hours=0.5):
        with open(cache_path, "r", encoding="utf-8") as f:
            raw_json = f.read()
    else:
        encoded = urllib.parse.quote(symbol)
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{encoded}?range=1d&interval=5m"
        with _YAHOO_LOCK:
            wait = 0.40 - (time.time() - _LAST_YAHOO_TS)
            if wait > 0:
                time.sleep(wait)
            raw_json = _urllib_get(url, timeout=10)
            _LAST_YAHOO_TS = time.time()
        if raw_json and raw_json.lstrip().startswith("{"):
            try:
                if json.loads(raw_json).get("chart", {}).get("result"):
                    with open(cache_path, "w", encoding="utf-8") as f:
                        f.write(raw_json)
            except Exception:
                pass
        elif os.path.exists(cache_path) and os.path.getsize(cache_path) >= 40:
            with open(cache_path, "r", encoding="utf-8") as f:
                raw_json = f.read()

    if not raw_json:
        return []
    try:
        res = json.loads(raw_json).get("chart", {}).get("result", [])
        if not res:
            return []
        ts = res[0].get("timestamp", [])
        closes = res[0].get("indicators", {}).get("quote", [{}])[0].get("close", [])
        try:
            from zoneinfo import ZoneInfo
            tz = ZoneInfo("America/New_York")
        except Exception:
            tz = timezone.utc
        pts = []
        for t, v in zip(ts, closes):
            if v is None:
                continue
            dt_str = datetime.fromtimestamp(t, tz=tz).strftime("%Y-%m-%d %H:%M")
            pts.append({"d": dt_str, "v": round(float(v), 4)})
        return pts
    except Exception:
        return []


def fetch_sp500_long_history(use_cache: bool = True) -> pd.Series | None:
    """
    Fetch continuous S&P 500 history back to 1913 by stitching:
      1) Robert Shiller's public S&P Composite CSV (1913–present monthly)
      2) Yahoo Finance ^GSPC max history + 20y daily history (crisp daily for recent 20Y)
    """
    _ensure_cache_dir()
    yahoo_max = fetch_yahoo_series("^GSPC", range_str="max", use_cache=use_cache, cache_suffix="_max")
    yahoo_20y = fetch_yahoo_series("^GSPC", range_str="20y", use_cache=use_cache, cache_suffix="_20y")
    if yahoo_20y is not None and not yahoo_20y.empty and yahoo_max is not None and not yahoo_max.empty:
        pre_y = yahoo_max[yahoo_max.index < yahoo_20y.index.min()]
        yahoo_s = pd.concat([pre_y, yahoo_20y]).sort_index()
        yahoo_s = yahoo_s[~yahoo_s.index.duplicated(keep="last")]
    else:
        yahoo_s = yahoo_20y if (yahoo_20y is not None and not yahoo_20y.empty) else yahoo_max
    shiller_cache = os.path.join(CACHE_DIR, "shiller_sp500.csv")
    shiller_text = None

    if use_cache and _is_cache_fresh(shiller_cache, max_age_hours=168.0):
        with open(shiller_cache, "r", encoding="utf-8") as f:
            shiller_text = f.read()
    else:
        url = "https://raw.githubusercontent.com/datasets/s-and-p-500/main/data/data.csv"
        shiller_text = _curl_get(url, timeout=16, send_ua=False)
        if shiller_text and "Date" in shiller_text[:60] and "SP500" in shiller_text[:60]:
            with open(shiller_cache, "w", encoding="utf-8") as f:
                f.write(shiller_text)
        elif os.path.exists(shiller_cache) and os.path.getsize(shiller_cache) > 1000:
            with open(shiller_cache, "r", encoding="utf-8") as f:
                shiller_text = f.read()
        else:
            shiller_text = None

    shiller_s = None
    if shiller_text:
        try:
            df = pd.read_csv(io.StringIO(shiller_text))
            df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
            df["SP500"] = pd.to_numeric(df["SP500"], errors="coerce")
            df = df.dropna(subset=["Date", "SP500"])
            df = df[df["Date"] >= pd.Timestamp("1913-01-01")].sort_values("Date")
            if not df.empty:
                shiller_s = pd.Series(df["SP500"].values, index=df["Date"].values, name="^GSPC")
        except Exception:
            shiller_s = None

    if yahoo_s is not None and not yahoo_s.empty and shiller_s is not None and not shiller_s.empty:
        first_y = yahoo_s.index.min()
        pre = shiller_s[shiller_s.index < first_y]
        combined = pd.concat([pre, yahoo_s]).sort_index()
        return combined[~combined.index.duplicated(keep="last")]
    return yahoo_s if (yahoo_s is not None and not yahoo_s.empty) else shiller_s


def fetch_ndx_long_history(use_cache: bool = True) -> pd.Series | None:
    """Stitch Yahoo ^NDX max history (1985-present) with 20y daily history for crisp 1Y-10Y detail."""
    long_s = fetch_yahoo_series("^NDX", range_str="max", use_cache=use_cache, cache_suffix="_max")
    daily_s = fetch_yahoo_series("^NDX", range_str="20y", use_cache=use_cache, cache_suffix="_20y")
    if daily_s is not None and not daily_s.empty and long_s is not None and not long_s.empty:
        pre = long_s[long_s.index < daily_s.index.min()]
        combined = pd.concat([pre, daily_s]).sort_index()
        return combined[~combined.index.duplicated(keep="last")]
    return daily_s if (daily_s is not None and not daily_s.empty) else long_s


def fetch_sp500_pe_best_effort(use_cache: bool = True) -> dict:
    """
    Retrieve both live S&P 500 Trailing P/E (TTM) and Forward 12M P/E (NTM).
    Returns:
      {
        "trailing": (float | None, str),
        "forward":  (float | None, str),
      }
    """
    _ensure_cache_dir()
    cache_path = os.path.join(CACHE_DIR, "sp500_pe_v2.json")
    if use_cache and _is_cache_fresh(cache_path, max_age_hours=12.0):
        try:
            with open(cache_path, "r", encoding="utf-8") as f:
                cached = json.load(f)
            if cached.get("trailing_val") or cached.get("forward_val"):
                return {
                    "trailing": (cached.get("trailing_val"), cached.get("trailing_note", "Cached")),
                    "forward": (cached.get("forward_val"), cached.get("forward_note", "Cached")),
                }
        except Exception:
            pass

    trailing_val, trailing_note = None, "Unavailable"
    forward_val, forward_note = None, "Unavailable"

    # 0. Primary: Official State Street SPDR SPY Trust page (daily Trailing P/E + Forward FY1 P/E)
    ssga_url = "https://www.ssga.com/us/en/intermediary/etfs/state-street-spdr-sp-500-etf-trust-spy"
    ssga_html = _curl_get(ssga_url, timeout=14, send_ua=True)
    if ssga_html:
        mf = re.search(r"Price/Earnings Ratio FY1.{0,220}?([1-4][0-9]\.[0-9]{2})", ssga_html, re.I | re.S)
        if mf:
            val = float(mf.group(1))
            if 8.0 < val < 45.0:
                forward_val = val
                forward_note = "SPY Forward P/E FY1 (State Street SPDR / FactSet)"
        mt = re.search(r"Price/Earnings(?!\s+Ratio\s+FY1).{0,220}?([1-4][0-9]\.[0-9]{2})", ssga_html, re.I | re.S)
        if mt:
            val = float(mt.group(1))
            if 8.0 < val < 60.0:
                trailing_val = val
                trailing_note = "SPY Trailing P/E TTM (State Street SPDR)"

    if trailing_val is not None and forward_val is not None:
        with open(cache_path, "w", encoding="utf-8") as f:
            json.dump({"trailing_val": trailing_val, "trailing_note": trailing_note, "forward_val": forward_val, "forward_note": forward_note}, f)
        return {"trailing": (trailing_val, trailing_note), "forward": (forward_val, forward_note)}

    # 1. Fallback Trailing P/E (TTM) from Yahoo Finance SPY quote page
    html = _curl_get("https://finance.yahoo.com/quote/SPY/", timeout=10, send_ua=True)
    if html:
        m = re.search(r'(?:PE Ratio|P/E Ratio|trailingPE|peRatio)[^0-9]{0,60}([0-9]{2}\.[0-9]{1,2})', html, re.I)
        if m:
            val = float(m.group(1))
            if 5.0 < val < 80.0:
                trailing_val = val
                trailing_note = "SPY ETF Trailing P/E (Yahoo Finance)"

    if trailing_val is None:
        html_m = _curl_get("https://www.multpl.com/s-p-500-pe-ratio", timeout=8, send_ua=False)
        if html_m:
            match = re.search(r"Current S&amp;P 500 PE Ratio is <strong>([0-9.]+)</strong>", html_m)
            if not match:
                match = re.search(r'id="current"[\s\S]{0,200}?([0-9]+\.[0-9]+)', html_m)
            if match:
                val = float(match.group(1))
                if 5.0 < val < 80.0:
                    trailing_val = val
                    trailing_note = "S&P 500 Trailing P/E (multpl.com)"

    # 2. Forward 12M P/E (NTM) from MacroMicro (primary) or S&P Global / Koyfin fallback
    mm_html = _curl_get("https://en.macromicro.me/series/20052/sp500-forward-pe-ratio", timeout=12, send_ua=True)
    if mm_html:
        for pat in (
            r'Forward PE Ratio[^0-9]{0,120}?20\d{2}-\d{2}-\d{2}[^0-9]{0,60}?([1-4][0-9]\.[0-9]{1,2})',
            r'"stat-val"[^>]*>\s*([1-4][0-9]\.[0-9]{1,2})',
            r'class="val"[^>]*>\s*([1-4][0-9]\.[0-9]{1,2})',
            r'US - S&amp;P 500 - Forward PE Ratio[\s\S]{0,400}?([1-4][0-9]\.[0-9]{1,2})',
        ):
            mf = re.search(pat, mm_html, re.I)
            if mf:
                val = float(mf.group(1))
                if 8.0 < val < 45.0:
                    forward_val = val
                    forward_note = "S&P 500 Forward 12M P/E (MacroMicro)"
                    break

    # Fallback: S&P Global official sp-500-eps-est.xlsx (direct public file)
    if forward_val is None:
        spg_tmp = os.path.join(CACHE_DIR, "sp500_eps_est.xlsx.tmp")
        spg_url = "https://www.spglobal.com/spdji/en/documents/additional-material/sp-500-eps-est.xlsx"
        try:
            proc = subprocess.run(
                ["curl", "-sSL", "--max-time", "15", "-A", DEFAULT_HEADERS["User-Agent"], "-o", spg_tmp, spg_url],
                capture_output=True,
                timeout=18,
            )
            if proc.returncode == 0 and os.path.exists(spg_tmp) and os.path.getsize(spg_tmp) > 10000:
                import openpyxl
                wb = openpyxl.load_workbook(spg_tmp, data_only=True, read_only=True)
                ws = wb[wb.sheetnames[0]]
                for row in ws.iter_rows(max_row=60, max_col=12, values_only=True):
                    row_txt = " ".join(str(c) for c in row if c is not None).lower()
                    if "forward" in row_txt and ("p/e" in row_txt or "pe" in row_txt):
                        for c in row:
                            if isinstance(c, (int, float)) and 8.0 < float(c) < 45.0:
                                forward_val = round(float(c), 2)
                                forward_note = "S&P 500 Forward P/E (S&P Global)"
                                break
                    if forward_val is not None:
                        break
                wb.close()
        except Exception:
            pass
        finally:
            if os.path.exists(spg_tmp):
                try:
                    os.remove(spg_tmp)
                except Exception:
                    pass

    # Merge with stale cache if either side missed
    if os.path.exists(cache_path):
        try:
            with open(cache_path, "r", encoding="utf-8") as f:
                old = json.load(f)
            if trailing_val is None and old.get("trailing_val"):
                trailing_val = old["trailing_val"]
                trailing_note = old.get("trailing_note", "Cached")
            if forward_val is None and old.get("forward_val"):
                forward_val = old["forward_val"]
                forward_note = old.get("forward_note", "Cached")
        except Exception:
            pass

    if trailing_val is not None or forward_val is not None:
        with open(cache_path, "w", encoding="utf-8") as f:
            json.dump(
                {
                    "trailing_val": trailing_val,
                    "trailing_note": trailing_note,
                    "forward_val": forward_val,
                    "forward_note": forward_note,
                },
                f,
            )

    return {
        "trailing": (trailing_val, trailing_note),
        "forward": (forward_val, forward_note),
    }


def fetch_rss_news(feeds: list[dict], max_per_feed: int = 5, use_cache: bool = True) -> list[dict]:
    """Fetch recent macro and market headlines from public RSS feeds."""
    _ensure_cache_dir()
    cache_path = os.path.join(CACHE_DIR, "rss_news.json")
    if use_cache and _is_cache_fresh(cache_path, max_age_hours=2.0):
        try:
            with open(cache_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass

    items = []
    seen_titles = set()
    for feed in feeds:
        name = feed["name"]
        url = feed["url"]
        try:
            xml_text = _curl_get(url, timeout=8, send_ua=True) or _curl_get(url, timeout=8, send_ua=False)
            if not xml_text:
                continue
            root = ET.fromstring(xml_text)
            count = 0
            for elem in root.iter():
                tag = elem.tag.split("}")[-1].lower()
                if tag in ("item", "entry"):
                    title = ""
                    link = ""
                    pub = ""
                    for child in elem:
                        ctag = child.tag.split("}")[-1].lower()
                        if ctag == "title" and child.text:
                            title = re.sub(r"\s+", " ", child.text).strip()
                        elif ctag == "link":
                            link = (child.attrib.get("href") or (child.text or "")).strip()
                        elif ctag in ("pubdate", "updated", "published") and child.text:
                            pub = child.text.strip()
                    if title and title.lower() not in seen_titles:
                        seen_titles.add(title.lower())
                        items.append({
                            "source": name,
                            "title": title,
                            "link": link,
                            "published": pub[:25],
                        })
                        count += 1
                        if count >= max_per_feed:
                            break
        except Exception:
            continue

    if items:
        with open(cache_path, "w", encoding="utf-8") as f:
            json.dump(items, f, ensure_ascii=False, indent=2)
    elif os.path.exists(cache_path):
        try:
            with open(cache_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass

    return items


def fetch_finra_margin_data(use_cache: bool = True) -> dict[str, pd.Series]:
    """
    Fetch official monthly FINRA Margin Statistics Excel workbook:
      - Debit Balances in Customers' Securities Margin Accounts ($M)
      - Free Credit Balances in Customers' Cash Accounts ($M)
      - Free Credit Balances in Customers' Securities Margin Accounts ($M)
    """
    _ensure_cache_dir()
    cache_path = os.path.join(CACHE_DIR, "finra_margin_statistics.xlsx")
    url = "https://www.finra.org/sites/default/files/2021-03/margin-statistics.xlsx"

    if not (use_cache and _is_cache_fresh(cache_path, max_age_hours=24.0)):
        tmp_path = cache_path + ".tmp"
        try:
            proc = subprocess.run(
                ["curl", "-sSL", "--max-time", "20", "-A", DEFAULT_HEADERS["User-Agent"], "-o", tmp_path, url],
                capture_output=True,
                timeout=25,
            )
            if proc.returncode == 0 and os.path.exists(tmp_path) and os.path.getsize(tmp_path) > 5000:
                os.replace(tmp_path, cache_path)
            elif os.path.exists(tmp_path):
                os.remove(tmp_path)
        except Exception:
            if os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except Exception:
                    pass

    if not os.path.exists(cache_path) or os.path.getsize(cache_path) < 5000:
        return {}

    try:
        df = pd.read_excel(cache_path, engine="openpyxl")
        if df.empty or len(df.columns) < 4:
            return {}

        cols = list(df.columns)
        date_col = cols[0]
        debit_col = None
        cash_col = None
        mcred_col = None
        for c in cols[1:]:
            cl = str(c).lower()
            if "debit" in cl and debit_col is None:
                debit_col = c
            elif "cash" in cl and "credit" in cl and cash_col is None:
                cash_col = c
            elif "margin" in cl and "credit" in cl and mcred_col is None:
                mcred_col = c

        debit_col = debit_col or cols[1]
        cash_col = cash_col or cols[2]
        mcred_col = mcred_col or cols[3]

        raw_dates = df[date_col].astype(str).str.strip()
        parsed_dt = pd.to_datetime(raw_dates, format="%Y-%m", errors="coerce")
        mask_nat = parsed_dt.isna()
        if mask_nat.any():
            parsed_dt.loc[mask_nat] = pd.to_datetime(df.loc[mask_nat, date_col], errors="coerce")
        parsed_dt = parsed_dt + pd.offsets.MonthEnd(0)

        out = {}
        for key, col in (
            ("AUX_FINRA_DEBIT", debit_col),
            ("AUX_FINRA_FREE_CASH", cash_col),
            ("AUX_FINRA_FREE_MARGIN", mcred_col),
        ):
            vals = pd.to_numeric(
                df[col].astype(str).str.replace(",", "", regex=False).str.strip(),
                errors="coerce",
            )
            sub = pd.DataFrame({"d": parsed_dt, "v": vals}).dropna().sort_values("d")
            if not sub.empty:
                s = pd.Series(sub["v"].values, index=sub["d"].values, name=key)
                s = s[~s.index.duplicated(keep="last")]
                out[key] = s
        return out
    except Exception:
        return {}


def _extract_sec_quarterly_series(
    facts_data: dict,
    tags: list[str],
    use_abs: bool = False,
) -> pd.Series:
    """
    Extract exact standalone quarterly USD cash-flow values from SEC EDGAR
    companyfacts JSON (us-gaap), avoiding double-counting across YTD/FY filings:
      1) Direct standalone quarters (70–105 day duration)
      2) Derived standalone quarters from cumulative YTD/FY (160–380 days) by
         subtracting the prior cumulative period sharing the same fiscal start date.
    Snaps quarter-end dates to calendar quarter-end for cross-company alignment.
    """
    us_gaap = facts_data.get("facts", {}).get("us-gaap", {})
    by_period: dict[tuple[str, str], tuple[str, float]] = {}

    for tag in tags:
        units = us_gaap.get(tag, {}).get("units", {}).get("USD", [])
        if not units:
            continue
        for item in units:
            form = str(item.get("form", ""))
            if form not in ("10-Q", "10-K", "10-Q/A", "10-K/A"):
                continue
            s_str = item.get("start")
            e_str = item.get("end")
            val = item.get("val")
            if not s_str or not e_str or val is None:
                continue
            filed = str(item.get("filed", ""))
            key = (s_str, e_str)
            prev = by_period.get(key)
            if prev is None or filed >= prev[0]:
                by_period[key] = (filed, float(val))

    if not by_period:
        return pd.Series(dtype=float)

    direct_q: dict[pd.Timestamp, tuple[pd.Timestamp, float]] = {}
    cumul_by_start: dict[pd.Timestamp, list[tuple[pd.Timestamp, float]]] = {}

    for (s_str, e_str), (_filed, val) in by_period.items():
        try:
            s_dt = pd.Timestamp(s_str)
            e_dt = pd.Timestamp(e_str)
        except Exception:
            continue
        days = (e_dt - s_dt).days
        if 70 <= days <= 105:
            direct_q[e_dt] = (s_dt, val)
        elif 160 <= days <= 380:
            cumul_by_start.setdefault(s_dt, []).append((e_dt, val))

    quarters: dict[pd.Timestamp, float] = {e_dt: v for e_dt, (_s, v) in direct_q.items()}

    # Derive missing quarters (typically Q4 from FY - 9M, or Q2/Q3 from YTD)
    for s_dt, entries in cumul_by_start.items():
        entries.sort(key=lambda x: x[0])
        # Include any Q1 standalone starting at the same fiscal start date
        known_cum: dict[pd.Timestamp, float] = {
            e_dt: v for e_dt, (qs_dt, v) in direct_q.items() if qs_dt == s_dt
        }
        for e_dt, cum_v in entries:
            if e_dt not in quarters:
                # Find closest prior cumulative end date ~1 quarter earlier (70-110 days)
                best_prev = None
                for pe_dt, pv in known_cum.items():
                    gap = (e_dt - pe_dt).days
                    if 70 <= gap <= 110:
                        if best_prev is None or pe_dt > best_prev[0]:
                            best_prev = (pe_dt, pv)
                if best_prev is not None:
                    quarters[e_dt] = cum_v - best_prev[1]
            known_cum[e_dt] = cum_v

    if not quarters:
        return pd.Series(dtype=float)

    rows = []
    for e_dt, v in quarters.items():
        q_end = e_dt + pd.offsets.QuarterEnd(0)
        rows.append((q_end, abs(v) if use_abs else v))

    df = pd.DataFrame(rows, columns=["d", "v"]).sort_values("d")
    s = pd.Series(df["v"].values, index=df["d"].values)
    s = s[~s.index.duplicated(keep="last")]
    return s


def fetch_bigtech_sec_data(use_cache: bool = True) -> dict[str, pd.Series]:
    """
    Fetch official quarterly OCF, CapEx, and FCF (TTM, $B) for Big Tech 4
    (Alphabet, Amazon, Microsoft, Meta) from SEC EDGAR XBRL companyfacts API.
    Zero API key, free public endpoint, 7-day local cache.
    """
    _ensure_cache_dir()
    sec_headers = [
        "-H", "User-Agent: USMacroTracker/1.0 (peter.macro.tracker@gmail.com)",
        "-H", "Accept: application/json",
    ]
    companies = [
        ("GOOGL", "0001652044"),
        ("AMZN", "0001018724"),
        ("MSFT", "0000789019"),
        ("META", "0001326801"),
    ]
    ocf_tags = [
        "NetCashProvidedByUsedInOperatingActivities",
        "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations",
    ]
    capex_tags = [
        "PaymentsToAcquirePropertyPlantAndEquipment",
        "PaymentsToAcquireProductiveAssets",
        "PaymentsForCapitalImprovements",
    ]

    out: dict[str, pd.Series] = {}
    per_co_ocf: dict[str, pd.Series] = {}
    per_co_capex: dict[str, pd.Series] = {}
    fetched_live = False

    for ticker, cik in companies:
        cache_path = os.path.join(CACHE_DIR, f"sec_{ticker}.json")
        data = None

        if use_cache and _is_cache_fresh(cache_path, max_age_hours=168.0):
            try:
                with open(cache_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
            except Exception:
                data = None

        if data is None:
            if fetched_live:
                time.sleep(0.35)
            url = f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json"
            tmp_path = cache_path + ".tmp"
            try:
                proc = subprocess.run(
                    ["curl", "-sSL", "--compressed", "--max-time", "25"]
                    + sec_headers
                    + ["-o", tmp_path, url],
                    capture_output=True,
                    timeout=30,
                )
                fetched_live = True
                if proc.returncode == 0 and os.path.exists(tmp_path) and os.path.getsize(tmp_path) > 50000:
                    with open(tmp_path, "r", encoding="utf-8") as f:
                        parsed = json.load(f)
                    if "facts" in parsed:
                        os.replace(tmp_path, cache_path)
                        data = parsed
                if os.path.exists(tmp_path):
                    os.remove(tmp_path)
            except Exception:
                if os.path.exists(tmp_path):
                    try:
                        os.remove(tmp_path)
                    except Exception:
                        pass

        # Fallback to stale cache if offline
        if data is None and os.path.exists(cache_path) and os.path.getsize(cache_path) > 50000:
            try:
                with open(cache_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
            except Exception:
                data = None

        if not data:
            continue

        q_ocf = _extract_sec_quarterly_series(data, ocf_tags, use_abs=False)
        q_capex = _extract_sec_quarterly_series(data, capex_tags, use_abs=True)
        if q_ocf.empty or q_capex.empty:
            continue

        ttm_ocf_b = (q_ocf.rolling(4, min_periods=4).sum() / 1e9).dropna()
        ttm_capex_b = (q_capex.rolling(4, min_periods=4).sum() / 1e9).dropna()
        df_co = pd.concat([ttm_ocf_b.rename("ocf"), ttm_capex_b.rename("capex")], axis=1).dropna()
        if df_co.empty:
            continue

        ttm_fcf_b = df_co["ocf"] - df_co["capex"]
        per_co_ocf[ticker] = df_co["ocf"]
        per_co_capex[ticker] = df_co["capex"]

        out[f"AUX_SEC_{ticker}_OCF_B"] = df_co["ocf"].rename(f"AUX_SEC_{ticker}_OCF_B")
        out[f"AUX_SEC_{ticker}_CAPEX_B"] = df_co["capex"].rename(f"AUX_SEC_{ticker}_CAPEX_B")
        out[f"AUX_SEC_{ticker}_FCF_B"] = ttm_fcf_b.rename(f"AUX_SEC_{ticker}_FCF_B")

    # Combined Big Tech 4 on common quarters where all 4 companies have reported
    if len(per_co_ocf) == 4 and len(per_co_capex) == 4:
        df_ocf_all = pd.concat(per_co_ocf.values(), axis=1).dropna()
        df_capex_all = pd.concat(per_co_capex.values(), axis=1).dropna()
        common_idx = df_ocf_all.index.intersection(df_capex_all.index)
        if len(common_idx) > 0:
            tot_ocf = df_ocf_all.loc[common_idx].sum(axis=1)
            tot_capex = df_capex_all.loc[common_idx].sum(axis=1)
            tot_fcf = tot_ocf - tot_capex
            capex_ocf_pct = (tot_capex / tot_ocf.replace(0, pd.NA)) * 100.0
            out["AUX_BIGTECH_OCF_B"] = tot_ocf.rename("AUX_BIGTECH_OCF_B")
            out["AUX_BIGTECH_CAPEX_B"] = tot_capex.rename("AUX_BIGTECH_CAPEX_B")
            out["AUX_BIGTECH_FCF_B"] = tot_fcf.rename("AUX_BIGTECH_FCF_B")
            out["AUX_BIGTECH_CAPEX_OCF"] = capex_ocf_pct.dropna().rename("AUX_BIGTECH_CAPEX_OCF")

    return out
