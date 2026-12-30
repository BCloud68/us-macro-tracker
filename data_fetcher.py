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


def fetch_yahoo_series(symbol: str, range_str: str = "20y", use_cache: bool = True) -> pd.Series | None:
    """Fetch daily closing prices from Yahoo Finance v8 chart endpoint (rate-limit safe)."""
    global _LAST_YAHOO_TS
    _ensure_cache_dir()
    safe_sym = re.sub(r"[^A-Za-z0-9_.-]", "_", symbol)
    cache_path = os.path.join(CACHE_DIR, f"yahoo_{safe_sym}.json")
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


def fetch_sp500_pe_best_effort(use_cache: bool = True) -> tuple[float | None, str]:
    """Retrieve live S&P 500 (SPY ETF) P/E ratio from Yahoo Finance quote page, with multpl.com fallback."""
    _ensure_cache_dir()
    cache_path = os.path.join(CACHE_DIR, "sp500_pe.json")
    if use_cache and _is_cache_fresh(cache_path, max_age_hours=24.0):
        try:
            with open(cache_path, "r", encoding="utf-8") as f:
                cached = json.load(f)
            if cached.get("value"):
                return cached.get("value"), cached.get("note", "Cached")
        except Exception:
            pass

    # Primary: Yahoo Finance SPY ETF page (reliable, zero-key)
    html = _curl_get("https://finance.yahoo.com/quote/SPY/", timeout=10, send_ua=True)
    if html:
        m = re.search(r'(?:PE Ratio|P/E Ratio|trailingPE|peRatio)[^0-9]{0,60}([0-9]{2}\.[0-9]{1,2})', html, re.I)
        if m:
            val = float(m.group(1))
            if 5.0 < val < 80.0:
                note = "SPY ETF P/E (Yahoo Finance)"
                with open(cache_path, "w", encoding="utf-8") as f:
                    json.dump({"value": val, "note": note}, f)
                return val, note

    # Fallback: multpl.com
    html = _curl_get("https://www.multpl.com/s-p-500-pe-ratio", timeout=8, send_ua=False)
    if html:
        match = re.search(r"Current S&amp;P 500 PE Ratio is <strong>([0-9.]+)</strong>", html)
        if not match:
            match = re.search(r'id="current"[\s\S]{0,200}?([0-9]+\.[0-9]+)', html)
        if match:
            val = float(match.group(1))
            if 5.0 < val < 80.0:
                note = "S&P 500 Trailing P/E (multpl.com)"
                with open(cache_path, "w", encoding="utf-8") as f:
                    json.dump({"value": val, "note": note}, f)
                return val, note

    if os.path.exists(cache_path):
        try:
            with open(cache_path, "r", encoding="utf-8") as f:
                cached = json.load(f)
            return cached.get("value"), cached.get("note", "Stale cache")
        except Exception:
            pass

    return None, "Unavailable (check source)"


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
