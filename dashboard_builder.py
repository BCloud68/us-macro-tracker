"""
Interactive, mobile-responsive, bilingual (EN/KR) HTML dashboard generator.
Outputs a standalone single-file output/macro_dashboard.html.
"""

import json
import os


def build_dashboard(
    output_path: str,
    pillars: list[dict],
    results_by_id: dict,
    pillar_scores: dict,
    brief: dict,
    overlays: list[dict],
    news: list[dict],
    calendar_events: list[dict],
    monthly_calendar: list[dict] | None = None,
    market_events: list[dict] | None = None,
    chart_guides: list[dict] | None = None,
):
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    payload = {
        "pillars": pillars,
        "pillar_scores": pillar_scores,
        "indicators": list(results_by_id.values()),
        "brief": brief,
        "overlays": overlays,
        "news": news,
        "calendar": calendar_events,
        "monthly_calendar": monthly_calendar or [],
        "market_events": market_events or [],
        "chart_guides": chart_guides or [],
    }
    data_json = json.dumps(payload, ensure_ascii=False)

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>US Macro &amp; Market Trend Dashboard</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.3/dist/chart.umd.min.js"></script>
<style>
  :root {{
    --bg: #0f172a;
    --surface: #1e293b;
    --surface-2: #263449;
    --border: #334155;
    --text: #f1f5f9;
    --muted: #94a3b8;
    --accent: #38bdf8;
    --green: #22c55e;
    --green-bg: rgba(34, 197, 94, 0.14);
    --yellow: #eab308;
    --yellow-bg: rgba(234, 179, 8, 0.14);
    --red: #ef4444;
    --red-bg: rgba(239, 68, 68, 0.14);
    --neutral: #64748b;
    --neutral-bg: rgba(100, 116, 139, 0.16);
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Apple SD Gothic Neo", "Noto Sans KR", sans-serif;
    background: var(--bg);
    color: var(--text);
    line-height: 1.5;
  }}
  .wrap {{ max-width: 1320px; margin: 0 auto; padding: 16px; }}
  header {{
    display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center;
    gap: 12px; padding: 14px 18px; background: var(--surface); border: 1px solid var(--border);
    border-radius: 14px; margin-bottom: 16px;
  }}
  header h1 {{ margin: 0; font-size: 1.25rem; letter-spacing: -0.01em; }}
  header .sub {{ font-size: 0.82rem; color: var(--muted); margin-top: 2px; }}
  .lang-toggle {{ display: flex; background: var(--bg); padding: 3px; border-radius: 10px; border: 1px solid var(--border); }}
  .lang-toggle button {{
    background: transparent; color: var(--muted); border: 0; padding: 6px 12px; border-radius: 7px;
    font-size: 0.8rem; font-weight: 600; cursor: pointer;
  }}
  .lang-toggle button.active {{ background: var(--accent); color: #082f49; }}

  .tabs {{ display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 16px; }}
  .tab-btn {{
    background: var(--surface); color: var(--muted); border: 1px solid var(--border);
    padding: 9px 15px; border-radius: 10px; font-weight: 600; font-size: 0.88rem; cursor: pointer;
    transition: all 0.15s ease;
  }}
  .tab-btn:hover {{ color: var(--text); border-color: var(--accent); }}
  .tab-btn.active {{ background: var(--accent); color: #082f49; border-color: var(--accent); }}
  .tab-panel {{ display: none; }}
  .tab-panel.active {{ display: block; }}

  .hero {{
    display: grid; grid-template-columns: 280px 1fr; gap: 16px; margin-bottom: 16px;
  }}
  .card {{
    background: var(--surface); border: 1px solid var(--border); border-radius: 14px; padding: 16px;
  }}
  .score-box {{ text-align: center; display: flex; flex-direction: column; justify-content: center; }}
  .score-num {{ font-size: 3rem; font-weight: 800; line-height: 1.05; }}
  .badge {{
    display: inline-flex; align-items: center; gap: 5px; padding: 4px 10px;
    border-radius: 999px; font-size: 0.76rem; font-weight: 700; white-space: nowrap;
  }}
  .badge.green {{ background: var(--green-bg); color: #4ade80; }}
  .badge.yellow {{ background: var(--yellow-bg); color: #facc15; }}
  .badge.red {{ background: var(--red-bg); color: #f87171; }}
  .badge.neutral {{ background: var(--neutral-bg); color: #cbd5e1; }}

  details.method-box {{
    background: var(--surface); border: 1px solid var(--border); border-radius: 12px;
    padding: 12px 16px; margin-bottom: 16px;
  }}
  details.method-box summary {{
    cursor: pointer; font-weight: 700; font-size: 0.9rem; color: var(--accent);
    list-style: none; display: flex; align-items: center; gap: 8px;
  }}
  details.method-box summary::-webkit-details-marker {{ display: none; }}
  .method-grid {{
    display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 12px;
    margin-top: 12px; font-size: 0.84rem;
  }}
  .method-item {{
    background: var(--surface-2); border: 1px solid var(--border); border-radius: 10px; padding: 11px;
  }}

  .pillar-grid {{
    display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 12px; margin-bottom: 16px;
  }}
  .pillar-card {{
    background: var(--surface); border: 1px solid var(--border); border-radius: 12px; padding: 14px;
    cursor: pointer; transition: transform 0.12s ease, border-color 0.12s ease;
  }}
  .pillar-card:hover {{ transform: translateY(-2px); border-color: var(--accent); }}
  .pillar-top {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; }}
  .pillar-title {{ font-weight: 700; font-size: 0.94rem; }}
  .pillar-sub {{ color: var(--muted); font-size: 0.78rem; }}
  .pillar-bar {{ height: 6px; background: var(--bg); border-radius: 99px; overflow: hidden; margin-top: 10px; }}
  .pillar-bar-fill {{ height: 100%; border-radius: 99px; }}

  .brief-list {{ margin: 8px 0 0; padding-left: 18px; }}
  .brief-list li {{ margin-bottom: 8px; font-size: 0.92rem; }}
  .kr-line {{ color: #cbd5e1; font-size: 0.86rem; display: block; margin-top: 2px; }}

  .asset-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 12px; }}
  .asset-card {{ background: var(--surface-2); border: 1px solid var(--border); border-radius: 12px; padding: 14px; }}
  .asset-card h4 {{ margin: 0 0 6px; font-size: 0.95rem; color: var(--accent); }}

  .controls {{ display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 12px; align-items: center; }}
  .controls input, .controls select {{
    background: var(--bg); color: var(--text); border: 1px solid var(--border);
    border-radius: 8px; padding: 8px 11px; font-size: 0.86rem;
  }}
  .controls input {{ flex: 1; min-width: 190px; }}
  .pill-btn {{
    background: var(--surface-2); color: var(--muted); border: 1px solid var(--border);
    padding: 6px 11px; border-radius: 999px; font-size: 0.78rem; cursor: pointer;
  }}
  .pill-btn.active {{ background: var(--accent); color: #082f49; border-color: var(--accent); font-weight: 700; }}

  .th-pills {{ display: flex; flex-wrap: wrap; gap: 8px; margin: 8px 0 4px; align-items: center; }}
  .th-pill {{
    font-size: 0.76rem; padding: 3px 9px; border-radius: 999px; font-weight: 600;
    border: 1px dashed;
  }}
  .th-pill.green {{ color: #4ade80; border-color: rgba(34,197,94,0.65); background: rgba(34,197,94,0.1); }}
  .th-pill.yellow {{ color: #facc15; border-color: rgba(234,179,8,0.65); background: rgba(234,179,8,0.1); }}
  .th-pill.red {{ color: #f87171; border-color: rgba(239,68,68,0.65); background: rgba(239,68,68,0.1); }}
  .th-pill.neutral {{ color: #cbd5e1; border-color: rgba(148,163,184,0.45); background: rgba(100,116,139,0.12); }}

  .table-wrap {{ overflow-x: auto; border-radius: 12px; border: 1px solid var(--border); }}
  table {{ width: 100%; border-collapse: collapse; min-width: 820px; font-size: 0.86rem; }}
  th, td {{ padding: 10px 12px; border-bottom: 1px solid var(--border); text-align: left; }}
  th {{ background: var(--surface-2); color: #cbd5e1; font-weight: 700; font-size: 0.78rem; text-transform: uppercase; letter-spacing: 0.03em; cursor: pointer; white-space: nowrap; }}
  tr:hover td {{ background: rgba(56, 189, 248, 0.06); }}
  td.num {{ text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }}
  .row-click {{ cursor: pointer; }}
  .pct-bar {{ width: 72px; height: 7px; background: var(--bg); border-radius: 99px; overflow: hidden; display: inline-block; vertical-align: middle; margin-right: 6px; }}
  .pct-fill {{ height: 100%; background: var(--accent); }}
  .trend-up {{ color: #4ade80; font-weight: 700; }}
  .trend-down {{ color: #f87171; font-weight: 700; }}
  .trend-flat {{ color: var(--muted); }}

  .chart-box {{ position: relative; height: 440px; width: 100%; margin-top: 12px; }}
  .compare-row {{ display: none; flex-wrap: wrap; gap: 8px; margin-bottom: 10px; align-items: center; }}
  .compare-row.open {{ display: flex; }}
  .compare-row select, .compare-row input {{ background: var(--bg); color: var(--text); border: 1px solid var(--border); border-radius: 8px; padding: 7px 10px; font-size: 0.84rem; }}
  .controls input.chart-search, .compare-row input.chart-search {{ flex: 0 1 215px; min-width: 165px; max-width: 245px; }}
  .event-strip {{ display: flex; flex-wrap: wrap; gap: 6px; margin-top: 12px; padding-top: 10px; border-top: 1px solid var(--border); }}
  .event-chip {{ font-size: 0.74rem; padding: 3px 8px; border-radius: 999px; background: var(--surface-2); border: 1px solid var(--border); color: #e2e8f0; display: inline-flex; align-items: center; gap: 5px; }}
  .event-dot {{ width: 7px; height: 7px; border-radius: 50%; display: inline-block; }}
  .delta-bar {{ display: none; flex-wrap: wrap; gap: 10px; align-items: center; justify-content: space-between; margin: 12px 0 0; padding: 10px 12px; border-radius: 10px; background: rgba(56, 189, 248, 0.08); border: 1px solid rgba(56, 189, 248, 0.35); font-size: 0.82rem; }}
  .delta-bar.open {{ display: flex; }}
  .delta-rows {{ display: flex; flex-direction: column; gap: 4px; flex: 1; }}
  .delta-row {{ display: flex; flex-wrap: wrap; gap: 10px; align-items: center; }}
  .delta-tag {{ font-weight: 700; padding: 1px 6px; border-radius: 4px; font-size: 0.74rem; }}
  .delta-tag.a {{ background: rgba(56,189,248,0.22); color: #38bdf8; }}
  .delta-tag.b {{ background: rgba(245,158,11,0.22); color: #f59e0b; }}
  .glossary-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(330px, 1fr)); gap: 12px; }}
  .gl-card {{ background: var(--surface); border: 1px solid var(--border); border-radius: 12px; padding: 14px; }}
  .gl-card h4 {{ margin: 0 0 2px; font-size: 0.96rem; }}
  .gl-card .full-name {{ color: #e2e8f0; font-size: 0.81rem; font-style: italic; margin-bottom: 3px; display: block; }}
  .gl-card .kr-title {{ color: var(--accent); font-size: 0.85rem; margin-bottom: 8px; display: block; }}
  .gl-meta {{ font-size: 0.74rem; color: var(--muted); margin-bottom: 8px; }}
  .gl-sec {{ margin-top: 8px; font-size: 0.84rem; }}
  .gl-sec strong {{ color: #e2e8f0; }}

  .cal-months-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(360px, 1fr)); gap: 16px; margin-bottom: 16px; }}
  .cal-past {{ opacity: 0.58; }}
  .cal-today td {{ background: rgba(56, 189, 248, 0.14); }}

  .news-item {{ padding: 11px 0; border-bottom: 1px solid var(--border); }}
  .news-item:last-child {{ border-bottom: 0; }}
  .news-item a {{ color: var(--text); text-decoration: none; font-weight: 600; font-size: 0.92rem; }}
  .news-item a:hover {{ color: var(--accent); text-decoration: underline; }}
  .news-meta {{ color: var(--muted); font-size: 0.76rem; margin-top: 3px; }}

  /* Modal */
  .modal-bg {{
    display: none; position: fixed; inset: 0; background: rgba(2, 6, 23, 0.78);
    z-index: 100; align-items: center; justify-content: center; padding: 16px;
  }}
  .modal-bg.open {{ display: flex; }}
  .modal {{
    background: var(--surface); border: 1px solid var(--border); border-radius: 16px;
    max-width: 640px; width: 100%; max-height: 90vh; overflow-y: auto; padding: 20px;
  }}
  .modal-head {{ display: flex; justify-content: space-between; align-items: flex-start; gap: 12px; }}
  .close-btn {{ background: var(--surface-2); border: 1px solid var(--border); color: var(--text); border-radius: 8px; padding: 5px 10px; cursor: pointer; }}

  @media (max-width: 820px) {{
    .hero {{ grid-template-columns: 1fr; }}
    .cal-months-grid {{ grid-template-columns: 1fr; }}
    .chart-box {{ height: 310px; }}
  }}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div>
      <h1>🇺🇸 US Macro &amp; Market Trend Dashboard</h1>
      <div class="sub" id="updatedLine"></div>
    </div>
    <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
      <a href="us_macro_data.xlsx" download style="text-decoration:none;background:var(--surface-2);color:var(--text);border:1px solid var(--border);padding:6px 12px;border-radius:9px;font-size:0.8rem;font-weight:600;">⬇ Excel (.xlsx)</a>
      <div class="lang-toggle">
        <button data-lang="both" class="active">EN + KR</button>
        <button data-lang="en">English</button>
        <button data-lang="kr">한국어</button>
      </div>
    </div>
  </header>

  <nav class="tabs">
    <button class="tab-btn active" data-tab="overview">Overview &amp; Brief</button>
    <button class="tab-btn" data-tab="matrix">Indicator Matrix</button>
    <button class="tab-btn" data-tab="charts">Interactive Charts</button>
    <button class="tab-btn" data-tab="glossary">Glossary (용어사전)</button>
    <button class="tab-btn" data-tab="news">News &amp; Calendar</button>
  </nav>

  <!-- TAB 1: OVERVIEW -->
  <section id="tab-overview" class="tab-panel active">
    <div class="hero">
      <div class="card score-box">
        <div class="pillar-sub">OVERALL MACRO SCORE</div>
        <div class="score-num" id="overallScore">--</div>
        <div style="margin-top:8px;" id="regimeBadge"></div>
        <div class="pillar-sub" style="margin-top:10px;" id="regimeSub"></div>
      </div>
      <div class="card">
        <h3 style="margin:0 0 8px;font-size:1.02rem;">Automated Trend Brief / 자동 동향 요약</h3>
        <ul class="brief-list" id="briefList"></ul>
      </div>
    </div>

    <details class="method-box">
      <summary>ℹ️ How Scores &amp; Green / Yellow / Red Are Calculated / 점수 및 신호 산정 기준 (click to expand)</summary>
      <div class="method-grid">
        <div class="method-item">
          <strong>1. Indicator Signals (지표별 신호)</strong><br/>
          Each scored indicator is checked against fixed thresholds (in <code>indicators.py</code>):<br/>
          🟢 <strong>Green = 2 pts</strong> (healthy / benign zone)<br/>
          🟡 <strong>Yellow = 1 pt</strong> (caution / elevated zone)<br/>
          🔴 <strong>Red = 0 pts</strong> (stress / overheated / recession warning)<br/>
          ⚪ <strong>Neutral</strong> (market prices like S&amp;P 500, Gold, DXY) are excluded from the score so price levels don't skew economic health.
        </div>
        <div class="method-item">
          <strong>2. Pillar &amp; Overall Score (부문 및 종합 점수)</strong><br/>
          Each pillar score is <code>(Total Points ÷ Max Possible Points) × 100</code>.<br/>
          • <strong>≥ 68</strong> → 🟢 Green (양호)<br/>
          • <strong>42 – 67</strong> → 🟡 Yellow (주의)<br/>
          • <strong>&lt; 42</strong> → 🔴 Red (경고)<br/>
          The <strong>Overall Macro Score</strong> is the equal-weighted average of the 6 pillar scores.
        </div>
        <div class="method-item">
          <strong>3. Regime Label (거시 국면 판정)</strong><br/>
          Driven by 3 core axes: <strong>Real GDP YoY</strong>, <strong>Core PCE YoY</strong>, and <strong>High-Yield Credit Spreads</strong>:<br/>
          • HY Spread ≥ 5.0% → Credit Stress<br/>
          • GDP ≥ 2.0% &amp; Core PCE ≤ 2.6% → Soft Landing / Balanced<br/>
          • GDP ≥ 1.5% &amp; Core PCE &gt; 2.6% → Expansion w/ Sticky Inflation<br/>
          • GDP &lt; 1.5% &amp; Core PCE &gt; 2.6% → Stagflation Risk
        </div>
      </div>
    </details>

    <div class="pillar-grid" id="pillarGrid"></div>

    <div class="card">
      <h3 style="margin:0 0 10px;font-size:1rem;">Asset-Class Implications / 자산군별 시사점</h3>
      <div class="asset-grid" id="assetGrid"></div>
    </div>
  </section>

  <!-- TAB 2: MATRIX -->
  <section id="tab-matrix" class="tab-panel">
    <div class="card">
      <div class="controls">
        <input type="text" id="matrixSearch" placeholder="Search indicator, full name, or Korean (e.g. CPI, TIPS, 금, Yield)..." />
        <select id="matrixPillar">
          <option value="all">All Pillars (전체 부문)</option>
        </select>
        <select id="matrixSignal">
          <option value="all">All Statuses</option>
          <option value="green">Green / 양호</option>
          <option value="yellow">Yellow / 주의</option>
          <option value="red">Red / 경고</option>
          <option value="neutral">Neutral / 참고</option>
        </select>
      </div>
      <div style="font-size:0.78rem;color:var(--muted);margin-bottom:8px;">
        Tip: Click any row to open its full name &amp; English/Korean glossary explanation. Click column headers to sort.
      </div>
      <div class="table-wrap">
        <table id="matrixTable">
          <thead>
            <tr>
              <th data-sort="name_en">Indicator</th>
              <th data-sort="latest">Latest</th>
              <th data-sort="date">As Of</th>
              <th data-sort="chg_1m">1M</th>
              <th data-sort="chg_3m">3M</th>
              <th data-sort="chg_1y">1Y</th>
              <th data-sort="percentile">10Y %tile</th>
              <th data-sort="signal">Status</th>
            </tr>
          </thead>
          <tbody id="matrixBody"></tbody>
        </table>
      </div>
    </div>
  </section>

  <!-- TAB 3: CHARTS -->
  <section id="tab-charts" class="tab-panel">
    <div class="card">
      <div class="controls">
        <select id="chartMode">
          <option value="overlay">Preset Compare (핵심 비교 차트)</option>
          <option value="single">Single / Compare 2 (개별 · 2개 비교)</option>
        </select>
        <select id="overlaySelect"></select>
        <input type="text" id="singleSearch" class="chart-search" style="display:none;" placeholder="🔍 Search indicator (EN / KR / ticker)..." />
        <select id="singleSelect" style="display:none;"></select>
        <div style="display:flex;gap:4px;flex-wrap:wrap;margin-left:auto;align-items:center;">
          <button class="pill-btn" id="btnDelta" title="Click any 2 points on the chart to measure change (Delta)">📏 Delta</button>
          <button class="pill-btn active" id="btnEvents" title="Toggle major historical US market events">📌 Events: ON</button>
          <button class="pill-btn" id="btnLog" title="Toggle logarithmic Y-axis (best for long-term MAX charts)">Log Scale</button>
          <button class="pill-btn" id="btnAxisMode" style="display:none;" title="Switch between Same Scale (shared Y-axis) and Dual Axis (Left / Right)">⚖️ Same Scale</button>
          <button class="pill-btn" id="btnNormalize" style="display:none;" title="Normalize both series to 100 at start">Index=100</button>
          <span style="width:6px;"></span>
          <button class="pill-btn" data-range="1d">1D</button>
          <button class="pill-btn" data-range="3m">3M</button>
          <button class="pill-btn" data-range="6m">6M</button>
          <button class="pill-btn" data-range="1y">1Y</button>
          <button class="pill-btn" data-range="3y">3Y</button>
          <button class="pill-btn active" data-range="5y">5Y</button>
          <button class="pill-btn" data-range="10y">10Y</button>
          <button class="pill-btn" data-range="max">MAX</button>
        </div>
      </div>
      <div id="compareRow" class="compare-row">
        <span style="font-size:0.78rem;color:var(--muted);font-weight:600;">Compare with (Optional):</span>
        <input type="text" id="compareSearch2" class="chart-search" placeholder="🔍 Search 2nd indicator..." />
        <select id="compareSelect2"></select>
      </div>
      <div id="chartNote" style="font-size:0.84rem;color:#cbd5e1;margin-top:4px;"></div>
      <div id="thresholdPills" class="th-pills"></div>
      <div class="chart-box">
        <canvas id="mainChart"></canvas>
      </div>
      <div id="deltaBar" class="delta-bar"></div>
      <div id="eventStrip" class="event-strip" style="display:none;"></div>
    </div>
  </section>

  <!-- TAB 4: GLOSSARY -->
  <section id="tab-glossary" class="tab-panel">
    <div class="controls">
      <input type="text" id="glossarySearch" placeholder="Search glossary or full name (e.g. TIPS, Treasury Inflation, M2, 버핏, ERP)..." />
      <select id="glossaryPillar">
        <option value="all">All Pillars (전체 부문)</option>
      </select>
    </div>
    <div class="glossary-grid" id="glossaryGrid"></div>
  </section>

  <!-- TAB 5: NEWS & CALENDAR -->
  <section id="tab-news" class="tab-panel">
    <div class="cal-months-grid" id="monthlyCalGrid"></div>

    <div class="hero" style="grid-template-columns: 1.2fr 1fr;">
      <div class="card">
        <h3 style="margin:0 0 10px;font-size:1.02rem;">Recent US Macro &amp; Market Headlines</h3>
        <div id="newsList"></div>
      </div>
      <div class="card">
        <h3 style="margin:0 0 10px;font-size:1.02rem;">Recurring Release Cadence / 주요 지표 발표 주기</h3>
        <div class="table-wrap" style="border:0;">
          <table style="min-width:100%;">
            <thead>
              <tr><th>Event</th><th>Cadence</th><th>Impact</th></tr>
            </thead>
            <tbody id="calBody"></tbody>
          </table>
        </div>
      </div>
    </div>
  </section>
</div>

<!-- MODAL -->
<div class="modal-bg" id="glModalBg">
  <div class="modal" id="glModalContent"></div>
</div>

<script>
const DATA = {data_json};
let LANG = "both";
let sortKey = "pillar";
let sortAsc = true;
let activeRange = "5y";
let showEvents = true;
let useLogScale = false;
let useNormalized = false;
let axisOverride = "auto";
let lastSharedScale = false;
let deltaMode = false;
let deltaA = null;
let deltaB = null;
let chartInstance = null;

// Inline Chart.js plugin to draw Point A & Point B delta pins + shaded span
const deltaPinsPlugin = {{
  id: "deltaPins",
  afterDatasetsDraw(chart) {{
    if (!deltaMode || (deltaA === null && deltaB === null)) return;
    const {{ ctx, chartArea, scales }} = chart;
    const xScale = scales.x;
    if (!chartArea || !xScale) return;
    const labels = chart.data.labels || [];
    if (!labels.length) return;

    const clampIdx = (i) => Math.max(0, Math.min(labels.length - 1, i));
    ctx.save();
    if (deltaA !== null && deltaB !== null) {{
      const x1 = xScale.getPixelForValue(clampIdx(Math.min(deltaA, deltaB)));
      const x2 = xScale.getPixelForValue(clampIdx(Math.max(deltaA, deltaB)));
      ctx.fillStyle = "rgba(56, 189, 248, 0.12)";
      ctx.fillRect(x1, chartArea.top, Math.max(1, x2 - x1), chartArea.bottom - chartArea.top);
    }}
    const drawPin = (idx, tag, color) => {{
      if (idx === null || idx < 0 || idx >= labels.length) return;
      const xPos = xScale.getPixelForValue(idx);
      if (xPos < chartArea.left || xPos > chartArea.right) return;
      ctx.beginPath();
      ctx.setLineDash([]);
      ctx.lineWidth = 2;
      ctx.strokeStyle = color;
      ctx.moveTo(xPos, chartArea.top);
      ctx.lineTo(xPos, chartArea.bottom);
      ctx.stroke();
      ctx.fillStyle = color;
      ctx.beginPath();
      ctx.roundRect(xPos - 10, chartArea.bottom - 20, 20, 17, 4);
      ctx.fill();
      ctx.fillStyle = "#0f172a";
      ctx.font = "700 11px -apple-system, BlinkMacSystemFont, sans-serif";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(tag, xPos, chartArea.bottom - 11);
    }};
    if (deltaA !== null && deltaB !== null) {{
      const lo = Math.min(deltaA, deltaB), hi = Math.max(deltaA, deltaB);
      drawPin(lo, "A", "#38bdf8");
      drawPin(hi, "B", "#f59e0b");
    }} else if (deltaA !== null) {{
      drawPin(deltaA, "A", "#38bdf8");
    }}
    ctx.restore();
  }}
}};

// Inline Chart.js plugin to draw major historical US market events (auto-filtered to visible duration)
const marketEventsPlugin = {{
  id: "marketEvents",
  afterDatasetsDraw(chart, args, pluginOptions) {{
    if (!pluginOptions || !pluginOptions.show) return;
    const events = pluginOptions.events || [];
    if (!events.length) return;
    const {{ ctx, chartArea, scales }} = chart;
    const xScale = scales.x;
    if (!chartArea || !xScale) return;
    const labels = chart.data.labels || [];
    if (!labels.length) return;

    ctx.save();
    let drawnIdx = 0;
    events.forEach(ev => {{
      // Find first label >= ev.date (YYYY-MM)
      let idx = -1;
      for (let i = 0; i < labels.length; i++) {{
        if (String(labels[i]).slice(0, 7) >= ev.date) {{ idx = i; break; }}
      }}
      if (idx < 0) return;
      const xPos = xScale.getPixelForValue(idx);
      if (xPos < chartArea.left || xPos > chartArea.right) return;

      // Vertical dashed marker line
      ctx.beginPath();
      ctx.setLineDash([4, 4]);
      ctx.lineWidth = 1.2;
      ctx.strokeStyle = ev.color || "#f87171";
      ctx.globalAlpha = 0.55;
      ctx.moveTo(xPos, chartArea.top);
      ctx.lineTo(xPos, chartArea.bottom);
      ctx.stroke();
      ctx.globalAlpha = 1.0;
      ctx.setLineDash([]);

      // Staggered top label pill (3 lanes to prevent overlap on MAX)
      const yr = ev.date.slice(0, 4);
      const lbl = LANG === "kr" ? `${{yr}} ${{ev.label_kr}}` : `${{yr}} ${{ev.label_en}}`;
      ctx.font = "600 10px -apple-system, BlinkMacSystemFont, sans-serif";
      const tw = ctx.measureText(lbl).width;
      const padX = 5, boxH = 16;
      const lane = drawnIdx % 3;
      const by = chartArea.top + 5 + lane * 19;
      let bx = xPos - (tw + padX * 2) / 2;
      if (bx < chartArea.left + 2) bx = chartArea.left + 2;
      if (bx + tw + padX * 2 > chartArea.right - 2) bx = chartArea.right - tw - padX * 2 - 2;

      ctx.fillStyle = "rgba(15, 23, 42, 0.90)";
      ctx.strokeStyle = ev.color || "#f87171";
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.roundRect(bx, by, tw + padX * 2, boxH, 4);
      ctx.fill();
      ctx.stroke();

      ctx.fillStyle = "#f1f5f9";
      ctx.textBaseline = "middle";
      ctx.fillText(lbl, bx + padX, by + boxH / 2);
      drawnIdx++;
    }});
    ctx.restore();
  }}
}};

// Inline Chart.js plugin to draw horizontal dashed threshold lines + labels
const thresholdLinesPlugin = {{
  id: "thresholdLines",
  afterDatasetsDraw(chart, args, pluginOptions) {{
    const lines = (pluginOptions && pluginOptions.lines) || [];
    if (!lines.length) return;
    const {{ ctx, chartArea, scales }} = chart;
    if (!chartArea) return;

    ctx.save();
    lines.forEach((ln, idx) => {{
      const scale = scales[ln.axisId || "y"];
      if (!scale) return;
      const yPos = scale.getPixelForValue(ln.value);
      if (yPos < chartArea.top - 2 || yPos > chartArea.bottom + 2) return;

      ctx.beginPath();
      ctx.setLineDash([6, 4]);
      ctx.lineWidth = 1.5;
      ctx.strokeStyle = ln.color;
      ctx.moveTo(chartArea.left, yPos);
      ctx.lineTo(chartArea.right, yPos);
      ctx.stroke();

      // Label pill
      ctx.setLineDash([]);
      ctx.font = "600 11px -apple-system, BlinkMacSystemFont, sans-serif";
      const txt = ln.label;
      const tw = ctx.measureText(txt).width;
      const padX = 6, boxH = 18;
      const alignRight = (ln.axisId === "y1");
      const bx = alignRight ? (chartArea.right - tw - padX * 2 - 6) : (chartArea.left + 6);
      let by = yPos - boxH - 3;
      if (by < chartArea.top + 2) by = yPos + 4;

      ctx.fillStyle = "rgba(15, 23, 42, 0.88)";
      ctx.strokeStyle = ln.color;
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.roundRect(bx, by, tw + padX * 2, boxH, 4);
      ctx.fill();
      ctx.stroke();

      ctx.fillStyle = ln.color;
      ctx.textBaseline = "middle";
      ctx.fillText(txt, bx + padX, by + boxH / 2);
    }});
    ctx.restore();
  }}
}};

function fmtNum(v, unit, dec=2) {{
  if (v === null || v === undefined || Number.isNaN(v)) return "N/A";
  const s = Number(v).toLocaleString("en-US", {{ minimumFractionDigits: dec, maximumFractionDigits: dec }});
  if (unit === "$") return "$" + s;
  if (unit === "¥") return "¥" + s;
  if (unit === "$T") return "$" + s + "T";
  if (unit === "$B") return "$" + s + "B";
  if (unit === "%" || unit === "%p" || unit === "x") return s + unit;
  return s + " " + unit;
}}

function fmtChg(v, isPct, unit) {{
  if (v === null || v === undefined || Number.isNaN(v)) return '<span class="trend-flat">—</span>';
  const sign = v > 0 ? "+" : "";
  const cls = v > 0 ? "trend-up" : (v < 0 ? "trend-down" : "trend-flat");
  const arrow = v > 0 ? "▲ " : (v < 0 ? "▼ " : "");
  const suffix = isPct ? "%" : (unit === "%" || unit === "%p" ? "pp" : "");
  return `<span class="${{cls}}">${{arrow}}${{sign}}${{Number(v).toFixed(2)}}${{suffix}}</span>`;
}}

function badgeHtml(sig) {{
  const map = {{
    green: LANG === "kr" ? "양호" : (LANG === "en" ? "GREEN" : "GREEN / 양호"),
    yellow: LANG === "kr" ? "주의" : (LANG === "en" ? "YELLOW" : "YELLOW / 주의"),
    red: LANG === "kr" ? "경고" : (LANG === "en" ? "RED" : "RED / 경고"),
    neutral: LANG === "kr" ? "참고" : (LANG === "en" ? "NEUTRAL" : "NEUTRAL / 참고"),
  }};
  return `<span class="badge ${{sig || "neutral"}}">${{map[sig] || sig}}</span>`;
}}

function bi(en, kr) {{
  if (LANG === "en") return en;
  if (LANG === "kr") return kr;
  return `${{en}} <span class="kr-line">${{kr}}</span>`;
}}

function biInline(en, kr) {{
  if (LANG === "en") return en;
  if (LANG === "kr") return kr;
  return `${{en}} (${{kr}})`;
}}

function getThresholdLines(ind, axisId="y", prefix="") {{
  const mode = ind.signal_mode;
  const th = ind.thresholds || {{}};
  const u = ind.unit || "";
  const fmtT = (val) => (u === "$" ? `$${{val}}` : `${{val}}${{u === "%" || u === "%p" || u === "x" ? u : " " + u}}`).trim();
  const lines = [];
  const pills = [];
  const pfx = prefix ? prefix + " " : "";

  if (mode === "lower_better") {{
    if (th.green_max !== undefined) {{
      lines.push({{ value: th.green_max, color: "#4ade80", axisId, label: `${{pfx}}Green ≤ ${{fmtT(th.green_max)}}` }});
      pills.push({{ cls: "green", text: `${{pfx}}Green ≤ ${{fmtT(th.green_max)}}` }});
    }}
    if (th.yellow_max !== undefined) {{
      lines.push({{ value: th.yellow_max, color: "#f87171", axisId, label: `${{pfx}}Red > ${{fmtT(th.yellow_max)}}` }});
      pills.push({{ cls: "red", text: `${{pfx}}Red > ${{fmtT(th.yellow_max)}}` }});
    }}
  }} else if (mode === "higher_better") {{
    if (th.green_min !== undefined) {{
      lines.push({{ value: th.green_min, color: "#4ade80", axisId, label: `${{pfx}}Green ≥ ${{fmtT(th.green_min)}}` }});
      pills.push({{ cls: "green", text: `${{pfx}}Green ≥ ${{fmtT(th.green_min)}}` }});
    }}
    if (th.yellow_min !== undefined) {{
      lines.push({{ value: th.yellow_min, color: "#f87171", axisId, label: `${{pfx}}Red < ${{fmtT(th.yellow_min)}}` }});
      pills.push({{ cls: "red", text: `${{pfx}}Red < ${{fmtT(th.yellow_min)}}` }});
    }}
  }} else if (mode === "band") {{
    if (th.good_low !== undefined) {{
      lines.push({{ value: th.good_low, color: "#4ade80", axisId, label: `${{pfx}}Green Low ${{fmtT(th.good_low)}}` }});
    }}
    if (th.good_high !== undefined) {{
      lines.push({{ value: th.good_high, color: "#4ade80", axisId, label: `${{pfx}}Green High ${{fmtT(th.good_high)}}` }});
    }}
    if (th.good_low !== undefined && th.good_high !== undefined) {{
      pills.push({{ cls: "green", text: `${{pfx}}Green Band: ${{fmtT(th.good_low)}} – ${{fmtT(th.good_high)}}` }});
    }}
    if (th.warn_high !== undefined) {{
      lines.push({{ value: th.warn_high, color: "#f87171", axisId, label: `${{pfx}}Red > ${{fmtT(th.warn_high)}}` }});
      pills.push({{ cls: "red", text: `${{pfx}}Red Outside: < ${{fmtT(th.warn_low)}} or > ${{fmtT(th.warn_high)}}` }});
    }}
  }}
  return {{ lines, pills }};
}}

function renderOverview() {{
  document.getElementById("updatedLine").textContent =
    `Last Updated: ${{DATA.brief.generated_at}}  •  Zero-cost independent snapshot (FRED + Yahoo Finance + RSS)`;
  document.getElementById("overallScore").textContent = `${{DATA.brief.overall_score}}/100`;
  document.getElementById("regimeBadge").innerHTML =
    `<span class="badge ${{DATA.brief.regime_color}}">${{biInline(DATA.brief.regime_en, DATA.brief.regime_kr)}}</span>`;
  document.getElementById("regimeSub").textContent =
    LANG === "kr" ? "6개 핵심 부문 종합 점수 (단기·장기 신호 반영)" : "Composite health across 6 macro & market pillars";

  const bl = document.getElementById("briefList");
  bl.innerHTML = DATA.brief.bullets_en.map((en, i) => {{
    const kr = DATA.brief.bullets_kr[i] || "";
    return `<li>${{bi(en, kr)}}</li>`;
  }}).join("");

  const pg = document.getElementById("pillarGrid");
  pg.innerHTML = DATA.pillars.map(p => {{
    const ps = DATA.pillar_scores[p.id];
    const colorVar = ps.status === "green" ? "#22c55e" : (ps.status === "yellow" ? "#eab308" : (ps.status === "red" ? "#ef4444" : "#64748b"));
    return `
      <div class="pillar-card" onclick="jumpToPillar('${{p.id}}')">
        <div class="pillar-top">
          <div class="pillar-title">${{p.icon}} ${{LANG === "kr" ? p.name_kr : p.name_en}}</div>
          ${{badgeHtml(ps.status)}}
        </div>
        <div class="pillar-sub">${{LANG === "both" ? p.name_kr + " • " : ""}}Score: <strong>${{ps.score}}</strong> / 100</div>
        <div class="pillar-sub" style="margin-top:4px;">🟢 ${{ps.counts.green}}  🟡 ${{ps.counts.yellow}}  🔴 ${{ps.counts.red}}</div>
        <div class="pillar-bar"><div class="pillar-bar-fill" style="width:${{ps.score}}%;background:${{colorVar}};"></div></div>
      </div>
    `;
  }}).join("");

  const ag = document.getElementById("assetGrid");
  ag.innerHTML = DATA.brief.asset_views.map(a => `
    <div class="asset-card">
      <h4>${{biInline(a.asset_en, a.asset_kr)}}</h4>
      <div style="font-size:0.86rem;">${{bi(a.note_en, a.note_kr)}}</div>
    </div>
  `).join("");
}}

function jumpToPillar(pid) {{
  document.querySelector('[data-tab="matrix"]').click();
  document.getElementById("matrixPillar").value = pid;
  renderMatrix();
}}

function jumpToPreset(oid) {{
  document.querySelector('[data-tab="charts"]').click();
  document.getElementById("chartMode").value = "overlay";
  document.getElementById("overlaySelect").value = oid;
  axisOverride = "auto";
  setTimeout(renderChart, 50);
}}

let chartIndicators = [];

function filterIndicatorSelect(selectId, query, allowBlank) {{
  const sel = document.getElementById(selectId);
  const prevVal = sel.value;
  const q = (query || "").trim().toLowerCase();
  const matched = q
    ? chartIndicators.filter(x => {{
        const hay = `${{x.name_en}} ${{x.name_kr}} ${{x.full_name_en || ""}} ${{x.full_name_kr || ""}} ${{x.symbol || ""}} ${{x.id}} ${{x.pillar || ""}}`.toLowerCase();
        return hay.includes(q);
      }})
    : chartIndicators;

  const indOpts = matched.map(x => `<option value="${{x.id}}">${{x.name_en}} (${{x.name_kr}})</option>`).join("");
  if (allowBlank) {{
    const blankLbl = q
      ? `+ Compare with 2nd Indicator (${{matched.length}} match${{matched.length === 1 ? "" : "es"}})`
      : `+ Compare with 2nd Indicator (Optional / 비교 지표 선택)`;
    sel.innerHTML = `<option value="">${{blankLbl}}</option>` + indOpts;
    if (prevVal && matched.some(x => x.id === prevVal)) {{
      sel.value = prevVal;
    }} else {{
      sel.value = "";
    }}
  }} else {{
    if (!matched.length) {{
      sel.innerHTML = `<option value="" disabled selected>No matching indicators / 일치하는 지표 없음</option>`;
    }} else {{
      sel.innerHTML = indOpts;
      if (prevVal && matched.some(x => x.id === prevVal)) {{
        sel.value = prevVal;
      }} else {{
        sel.value = matched[0].id;
      }}
    }}
  }}
  return sel.value !== prevVal;
}}

function populateFilters() {{
  const opts = `<option value="all">All Pillars (전체 부문)</option>` +
    DATA.pillars.map(p => `<option value="${{p.id}}">${{p.name_en}} (${{p.name_kr}})</option>`).join("");
  document.getElementById("matrixPillar").innerHTML = opts;
  const glOpts = `<option value="all">All Pillars + Chart Guides (전체 + 차트 해석)</option>` +
    `<option value="chart_guides">📊 Chart Reading Guides (차트 해석 가이드)</option>` +
    DATA.pillars.map(p => `<option value="${{p.id}}">${{p.name_en}} (${{p.name_kr}})</option>`).join("");
  document.getElementById("glossaryPillar").innerHTML = glOpts;

  document.getElementById("overlaySelect").innerHTML =
    DATA.overlays.map(o => `<option value="${{o.id}}">${{o.title_en}} — ${{o.title_kr}}</option>`).join("");

  chartIndicators = DATA.indicators.filter(x => x.history_pts && x.history_pts.length > 5);
  filterIndicatorSelect("singleSelect", "", false);
  const s1 = document.getElementById("singleSelect");
  if (chartIndicators.some(x => x.id === "SP500")) s1.value = "SP500";
  filterIndicatorSelect("compareSelect2", "", true);
}}

function renderMatrix() {{
  const q = document.getElementById("matrixSearch").value.trim().toLowerCase();
  const pf = document.getElementById("matrixPillar").value;
  const sf = document.getElementById("matrixSignal").value;

  let rows = DATA.indicators.filter(r => {{
    if (pf !== "all" && r.pillar !== pf) return false;
    if (sf !== "all" && r.signal !== sf) return false;
    if (q) {{
      const hay = `${{r.name_en}} ${{r.name_kr}} ${{r.full_name_en || ""}} ${{r.full_name_kr || ""}} ${{r.symbol}} ${{r.pillar}}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }}
    return true;
  }});

  rows.sort((a, b) => {{
    let va = a[sortKey], vb = b[sortKey];
    if (va === null || va === undefined) return 1;
    if (vb === null || vb === undefined) return -1;
    if (typeof va === "string") return sortAsc ? va.localeCompare(vb) : vb.localeCompare(va);
    return sortAsc ? va - vb : vb - va;
  }});

  document.getElementById("matrixBody").innerHTML = rows.map(r => {{
    const pct = r.percentile !== null && r.percentile !== undefined
      ? `<span class="pct-bar"><span class="pct-fill" style="width:${{r.percentile}}%;"></span></span>${{r.percentile.toFixed(0)}}%`
      : "—";
    const nameBlock = LANG === "en"
      ? `<strong>${{r.name_en}}</strong>`
      : (LANG === "kr" ? `<strong>${{r.name_kr}}</strong>` : `<strong>${{r.name_en}}</strong><div class="pillar-sub">${{r.name_kr}}</div>`);
    return `
      <tr class="row-click" onclick="openModal('${{r.id}}')">
        <td>${{nameBlock}}</td>
        <td class="num"><strong>${{fmtNum(r.latest, r.unit, r.decimals)}}</strong></td>
        <td class="num" style="color:var(--muted);">${{r.date || "—"}}</td>
        <td class="num">${{fmtChg(r.chg_1m, r.chg_is_pct, r.unit)}}</td>
        <td class="num">${{fmtChg(r.chg_3m, r.chg_is_pct, r.unit)}}</td>
        <td class="num">${{fmtChg(r.chg_1y, r.chg_is_pct, r.unit)}}</td>
        <td class="num">${{pct}}</td>
        <td>${{badgeHtml(r.signal)}}</td>
      </tr>
    `;
  }}).join("");
}}

function renderGlossary() {{
  const q = document.getElementById("glossarySearch").value.trim().toLowerCase();
  const pf = document.getElementById("glossaryPillar").value;

  const guides = (pf === "all" || pf === "chart_guides")
    ? (DATA.chart_guides || []).filter(g => {{
        if (!q) return true;
        const hay = `${{g.title_en}} ${{g.title_kr}} ${{g.what_en}} ${{g.what_kr}} ${{g.how_en}} ${{g.how_kr}} ${{g.watch_en}} ${{g.watch_kr}}`.toLowerCase();
        return hay.includes(q);
      }})
    : [];

  const guideHtml = guides.map(g => `
    <div class="gl-card" style="border-top:3px solid var(--accent);">
      <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:8px;">
        <div>
          <h4>📊 ${{g.title_en}}</h4>
          <span class="kr-title">${{g.title_kr}}</span>
        </div>
        <button class="pill-btn active" style="white-space:nowrap;" onclick="jumpToPreset('${{g.overlay_id}}')">📈 Open Chart</button>
      </div>
      <div class="gl-sec"><strong>Core Concept / 핵심 원리:</strong> ${{bi(g.what_en, g.what_kr)}}</div>
      <div class="gl-sec"><strong>How to Read / 해석 방법:</strong> ${{bi(g.how_en, g.how_kr)}}</div>
      <div class="gl-sec"><strong>Watchpoints / 주의 포인트:</strong> ${{bi(g.watch_en, g.watch_kr)}}</div>
    </div>
  `).join("");

  const rows = (pf === "chart_guides") ? [] : DATA.indicators.filter(r => {{
    if (pf !== "all" && r.pillar !== pf) return false;
    if (q) {{
      const g = r.glossary;
      const hay = `${{r.name_en}} ${{r.name_kr}} ${{r.full_name_en || ""}} ${{r.full_name_kr || ""}} ${{r.symbol}} ${{g.what_en}} ${{g.what_kr}} ${{g.impact_en}} ${{g.impact_kr}}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }}
    return true;
  }});

  const indHtml = rows.map(r => {{
    const g = r.glossary;
    return `
      <div class="gl-card">
        <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:8px;">
          <div>
            <h4>${{r.name_en}}</h4>
            <span class="full-name">${{r.full_name_en || r.name_en}}</span>
            <span class="kr-title">${{r.full_name_kr || r.name_kr}}</span>
          </div>
          ${{badgeHtml(r.signal)}}
        </div>
        <div class="gl-meta">${{r.source.toUpperCase()}}: ${{r.symbol}}  •  ${{r.freq}}  •  Latest: <strong>${{fmtNum(r.latest, r.unit, r.decimals)}}</strong></div>
        <div class="gl-sec"><strong>What it measures:</strong> ${{bi(g.what_en, g.what_kr)}}</div>
        <div class="gl-sec"><strong>Thresholds:</strong> ${{bi(g.normal_en, g.normal_kr)}}</div>
        <div class="gl-sec"><strong>Market impact:</strong> ${{bi(g.impact_en, g.impact_kr)}}</div>
      </div>
    `;
  }}).join("");

  document.getElementById("glossaryGrid").innerHTML = guideHtml + indHtml;
}}

function openModal(id) {{
  const r = DATA.indicators.find(x => x.id === id);
  if (!r) return;
  const g = r.glossary;
  document.getElementById("glModalContent").innerHTML = `
    <div class="modal-head">
      <div>
        <h3 style="margin:0;">${{r.name_en}}</h3>
        <div style="color:#cbd5e1;font-size:0.84rem;font-style:italic;margin-top:2px;">${{r.full_name_en || r.name_en}}</div>
        <div style="color:var(--accent);font-size:0.88rem;margin-top:2px;">${{r.full_name_kr || r.name_kr}}</div>
      </div>
      <button class="close-btn" onclick="closeModal()">✕ Close</button>
    </div>
    <div style="margin:12px 0;display:flex;flex-wrap:wrap;gap:10px;align-items:center;">
      ${{badgeHtml(r.signal)}}
      <span style="font-size:0.9rem;">Latest: <strong>${{fmtNum(r.latest, r.unit, r.decimals)}}</strong> (${{r.date || "—"}})</span>
      <span style="font-size:0.82rem;color:var(--muted);">Source: ${{r.source.toUpperCase()}} (${{r.symbol}})</span>
    </div>
    <div class="gl-sec"><strong>What it measures / 지표 설명</strong><div style="margin-top:3px;">${{bi(g.what_en, g.what_kr)}}</div></div>
    <div class="gl-sec" style="margin-top:12px;"><strong>Normal vs. Warning / 정상 및 경고 기준</strong><div style="margin-top:3px;">${{bi(g.normal_en, g.normal_kr)}}</div></div>
    <div class="gl-sec" style="margin-top:12px;"><strong>Investment Impact / 자산시장 영향</strong><div style="margin-top:3px;">${{bi(g.impact_en, g.impact_kr)}}</div></div>
  `;
  document.getElementById("glModalBg").classList.add("open");
}}
function closeModal() {{ document.getElementById("glModalBg").classList.remove("open"); }}
document.getElementById("glModalBg").addEventListener("click", e => {{ if (e.target.id === "glModalBg") closeModal(); }});

function getSeriesPoints(ind, rangeKey) {{
  if (rangeKey === "1d") {{
    if (ind.intraday_pts && ind.intraday_pts.length > 2) return {{ pts: ind.intraday_pts, isIntraday: true }};
    const tail = (ind.history_pts || []).slice(-5);
    return {{ pts: tail, isIntraday: false }};
  }}
  const pts = ind.history_pts || [];
  if (!pts.length || rangeKey === "max") return {{ pts, isIntraday: false }};
  const last = new Date(pts[pts.length - 1].d);
  const cutoff = new Date(last);
  if (rangeKey === "3m") cutoff.setMonth(cutoff.getMonth() - 3);
  else if (rangeKey === "6m") cutoff.setMonth(cutoff.getMonth() - 6);
  else if (rangeKey === "1y") cutoff.setFullYear(cutoff.getFullYear() - 1);
  else if (rangeKey === "3y") cutoff.setFullYear(cutoff.getFullYear() - 3);
  else if (rangeKey === "5y") cutoff.setFullYear(cutoff.getFullYear() - 5);
  else if (rangeKey === "10y") cutoff.setFullYear(cutoff.getFullYear() - 10);
  const filtered = pts.filter(p => new Date(p.d) >= cutoff);
  return {{ pts: filtered.length >= 2 ? filtered : pts.slice(-2), isIntraday: false }};
}}

function getAlignedSeries(items, rangeKey) {{
  const allIntraday = (rangeKey === "1d") && items.every(x => x.ind.intraday_pts && x.ind.intraday_pts.length > 2);
  if (allIntraday) {{
    const maps = items.map(({{ ind, scale_factor }}) => {{
      const sf = scale_factor || 1;
      return new Map(ind.intraday_pts.map(p => [p.d, sf === 1 ? p.v : Number((p.v * sf).toFixed(4))]));
    }});
    const xKeys = Array.from(new Set(maps.flatMap(m => Array.from(m.keys())))).sort();
    const seriesData = maps.map(m => xKeys.map(k => m.has(k) ? m.get(k) : null));
    return {{ xKeys, seriesData, pointRadii: seriesData.map(() => 0), rangeNote: "5-min intraday ET" }};
  }}

  const rawLists = items.map(x => x.ind.history_pts || []);
  const useMonthlyKey = (rangeKey === "max");
  const keyOf = (d) => (useMonthlyKey ? d.slice(0, 7) : d);
  let rangeNote = "";
  let filteredLists = rawLists;

  if (rangeKey === "max") {{
    const firstKeys = rawLists.filter(pts => pts.length).map(pts => pts[0].d.slice(0, 7)).sort();
    const commonStart = firstKeys.length ? firstKeys[firstKeys.length - 1] : null;
    if (commonStart) {{
      const trimmed = rawLists.map(pts => pts.filter(p => p.d.slice(0, 7) >= commonStart));
      if (trimmed.every((pts, idx) => pts.length >= Math.min(2, rawLists[idx].length))) {{
        filteredLists = trimmed;
        if (firstKeys[0] !== commonStart) {{
          rangeNote = `Aligned to common history from ${{commonStart}}`;
        }}
      }}
    }}
  }} else {{
    const lastDates = rawLists.filter(pts => pts.length).map(pts => new Date(pts[pts.length - 1].d).getTime());
    const maxLast = lastDates.length ? new Date(Math.max(...lastDates)) : new Date();
    let cutoff = new Date(maxLast);
    if (rangeKey === "1d") cutoff.setDate(cutoff.getDate() - 7);
    else if (rangeKey === "3m") cutoff.setMonth(cutoff.getMonth() - 3);
    else if (rangeKey === "6m") cutoff.setMonth(cutoff.getMonth() - 6);
    else if (rangeKey === "1y") cutoff.setFullYear(cutoff.getFullYear() - 1);
    else if (rangeKey === "3y") cutoff.setFullYear(cutoff.getFullYear() - 3);
    else if (rangeKey === "5y") cutoff.setFullYear(cutoff.getFullYear() - 5);
    else if (rangeKey === "10y") cutoff.setFullYear(cutoff.getFullYear() - 10);

    let autoExtended = false;
    rawLists.forEach(pts => {{
      if (!pts.length) return;
      const need = (rangeKey === "1d" && pts.length >= 3) ? 3 : Math.min(2, pts.length);
      const inWin = pts.filter(p => new Date(p.d) >= cutoff);
      if (inWin.length < need) {{
        const req = new Date(pts[pts.length - need].d);
        if (req < cutoff) {{
          cutoff = req;
          autoExtended = true;
        }}
      }}
    }});
    filteredLists = rawLists.map(pts => pts.filter(p => new Date(p.d) >= cutoff));
    if (rangeKey === "1d") {{
      rangeNote = "1D intraday unavailable for macro series — showing latest aligned observations";
    }} else if (autoExtended) {{
      rangeNote = "Window auto-extended to include latest monthly/quarterly prints";
    }}
  }}

  const maps = items.map(({{ scale_factor }}, idx) => {{
    const sf = scale_factor || 1;
    return new Map(filteredLists[idx].map(p => [keyOf(p.d), sf === 1 ? p.v : Number((p.v * sf).toFixed(4))]));
  }});
  const xKeys = Array.from(new Set(maps.flatMap(m => Array.from(m.keys())))).sort();
  const seriesData = maps.map(m => xKeys.map(k => m.has(k) ? m.get(k) : null));
  const pointRadii = seriesData.map(arr => arr.filter(v => v !== null).length <= 15 ? 3 : 0);
  return {{ xKeys, seriesData, pointRadii, rangeNote }};
}}

function getVisibleEvents(labels) {{
  if (!showEvents || activeRange === "1d" || !labels || !labels.length) return [];
  const startYM = String(labels[0]).slice(0, 7);
  const endYM = String(labels[labels.length - 1]).slice(0, 7);
  return (DATA.market_events || []).filter(ev => ev.date >= startYM && ev.date <= endYM);
}}

function renderEventStrip(visibleEvents) {{
  const el = document.getElementById("eventStrip");
  if (!showEvents || !visibleEvents.length) {{
    el.style.display = "none";
    el.innerHTML = "";
    return;
  }}
  el.style.display = "flex";
  el.innerHTML = visibleEvents.map(ev => {{
    const txt = LANG === "kr" ? `${{ev.date.slice(0,4)}} ${{ev.label_kr}}` : (LANG === "en" ? `${{ev.date.slice(0,4)}} ${{ev.label_en}}` : `${{ev.date.slice(0,4)}} ${{ev.label_en}} (${{ev.label_kr}})`);
    return `<span class="event-chip"><span class="event-dot" style="background:${{ev.color || '#f87171'}};"></span>${{txt}}</span>`;
  }}).join("");
}}

function canUseLog(vals) {{
  const valid = vals.filter(v => v !== null && v !== undefined && !Number.isNaN(v));
  return valid.length > 0 && Math.min(...valid) > 0;
}}

function clearDelta() {{
  deltaA = null;
  deltaB = null;
  renderDeltaBar();
  if (chartInstance) chartInstance.update("none");
}}

function nearestValidVal(arr, idx) {{
  if (arr[idx] !== null && arr[idx] !== undefined && !Number.isNaN(arr[idx])) return arr[idx];
  for (let d = 1; d <= 5; d++) {{
    if (idx - d >= 0 && arr[idx - d] !== null && arr[idx - d] !== undefined) return arr[idx - d];
    if (idx + d < arr.length && arr[idx + d] !== null && arr[idx + d] !== undefined) return arr[idx + d];
  }}
  return null;
}}

function renderDeltaBar() {{
  const bar = document.getElementById("deltaBar");
  if (!deltaMode) {{
    bar.classList.remove("open");
    bar.innerHTML = "";
    return;
  }}
  bar.classList.add("open");
  if (!chartInstance) return;
  const labels = chartInstance.data.labels || [];
  if (deltaA === null) {{
    bar.innerHTML = `<div>📏 <strong>2-Point Delta Mode:</strong> Click or tap <strong>Point A</strong> anywhere on the chart, then <strong>Point B</strong> to measure exact change (Δ, %, CAGR).</div>`;
    return;
  }}
  if (deltaB === null) {{
    const dA = labels[deltaA] || "";
    bar.innerHTML = `<div><span class="delta-tag a">A</span> <strong>${{dA}}</strong> selected — now click or tap <strong>Point B</strong> on the chart.</div><button class="pill-btn" onclick="clearDelta()">✕ Clear</button>`;
    return;
  }}
  const lo = Math.min(deltaA, deltaB), hi = Math.max(deltaA, deltaB);
  const lblA = String(labels[lo] || ""), lblB = String(labels[hi] || "");
  const dtA = new Date(lblA.length === 7 ? lblA + "-01" : lblA.replace(" ", "T"));
  const dtB = new Date(lblB.length === 7 ? lblB + "-01" : lblB.replace(" ", "T"));
  const diffMs = Math.max(0, dtB - dtA);
  const diffDays = diffMs / 86400000;
  let spanTxt = "";
  if (activeRange === "1d" && diffDays < 2) {{
    const mins = Math.round(diffMs / 60000);
    spanTxt = mins >= 60 ? `${{Math.floor(mins/60)}}h ${{mins%60}}m` : `${{mins}}m`;
  }} else if (diffDays >= 365) {{
    spanTxt = `${{Math.round(diffDays)}} days (${{(diffDays/365.25).toFixed(2)}} yrs)`;
  }} else {{
    spanTxt = `${{Math.round(diffDays)}} days`;
  }}

  const rowsHtml = chartInstance.data.datasets.map(ds => {{
    const vA = nearestValidVal(ds.data, lo);
    const vB = nearestValidVal(ds.data, hi);
    if (vA === null || vB === null) return "";
    const absD = vB - vA;
    const pctD = vA !== 0 ? ((vB - vA) / Math.abs(vA)) * 100.0 : null;
    const cls = absD > 0 ? "trend-up" : (absD < 0 ? "trend-down" : "trend-flat");
    const sign = absD > 0 ? "+" : "";
    let cagrHtml = "";
    if (diffDays >= 30 && vA > 0 && vB > 0) {{
      const cagr = (Math.pow(vB / vA, 365.25 / diffDays) - 1) * 100.0;
      cagrHtml = ` <span style="color:var(--muted);">(Ann. ${{cagr >= 0 ? "+" : ""}}${{cagr.toFixed(1)}}%/yr)</span>`;
    }}
    const pctHtml = pctD !== null ? ` (${{pctD >= 0 ? "+" : ""}}${{pctD.toFixed(2)}}%)` : "";
    return `<div class="delta-row">
      <span style="color:${{ds.borderColor}};font-weight:700;">${{ds.label}}</span>
      <span>${{Number(vA).toLocaleString("en-US", {{maximumFractionDigits:2}})}} → ${{Number(vB).toLocaleString("en-US", {{maximumFractionDigits:2}})}}</span>
      <span class="${{cls}}">Δ ${{sign}}${{absD.toLocaleString("en-US", {{maximumFractionDigits:2}})}}${{pctHtml}}</span>${{cagrHtml}}
    </div>`;
  }}).join("");

  bar.innerHTML = `<div class="delta-rows">
    <div class="delta-row">
      <span class="delta-tag a">A</span> <strong>${{lblA}}</strong> → <span class="delta-tag b">B</span> <strong>${{lblB}}</strong>
      <span style="color:var(--muted);">• Span: ${{spanTxt}}</span>
    </div>
    ${{rowsHtml}}
  </div><button class="pill-btn" onclick="clearDelta()">✕ Clear</button>`;
}}

function handleChartClick(evt, elements, chart) {{
  if (!deltaMode || !chart) return;
  const xScale = chart.scales.x;
  const labels = chart.data.labels || [];
  if (!xScale || !labels.length) return;
  let idx = null;
  if (elements && elements.length) {{
    idx = elements[0].index;
  }} else if (evt && evt.x !== undefined) {{
    idx = Math.round(xScale.getValueForPixel(evt.x));
  }}
  if (idx === null || Number.isNaN(idx)) return;
  idx = Math.max(0, Math.min(labels.length - 1, idx));
  if (deltaA === null || (deltaA !== null && deltaB !== null)) {{
    deltaA = idx;
    deltaB = null;
  }} else {{
    deltaB = idx;
  }}
  renderDeltaBar();
  chart.update("none");
}}

function shouldShareScale(indA, indB, valsA, valsB) {{
  if (!indA || !indB) return false;
  const normUnit = (u) => (u === "%" || u === "%p") ? "%" : (u || "");
  const uA = normUnit(indA.unit), uB = normUnit(indB.unit);
  if (!uA || uA !== uB) return false;
  if (uA === "%") return true;
  const absMax = (arr) => {{
    const valid = (arr || []).filter(v => v !== null && v !== undefined && !Number.isNaN(v)).map(Math.abs);
    return valid.length ? Math.max(...valid) : 0;
  }};
  const mA = absMax(valsA), mB = absMax(valsB);
  if (mA <= 0 || mB <= 0) return true;
  return (Math.max(mA, mB) / Math.min(mA, mB)) <= 4.0;
}}

function updateAxisModeButton(btn, visible, shared) {{
  btn.style.display = visible ? "inline-block" : "none";
  if (!visible) return;
  btn.classList.toggle("active", shared);
  btn.textContent = shared ? "⚖️ Same Scale" : "⇄ Dual Axis";
}}

function renderChart() {{
  deltaA = null;
  deltaB = null;
  const mode = document.getElementById("chartMode").value;
  document.getElementById("overlaySelect").style.display = mode === "overlay" ? "inline-block" : "none";
  document.getElementById("singleSearch").style.display = mode === "single" ? "inline-block" : "none";
  document.getElementById("singleSelect").style.display = mode === "single" ? "inline-block" : "none";
  document.getElementById("compareRow").classList.toggle("open", mode === "single");

  const btnNorm = document.getElementById("btnNormalize");
  const btnAxis = document.getElementById("btnAxisMode");
  const ctx = document.getElementById("mainChart").getContext("2d");
  if (chartInstance) chartInstance.destroy();

  const pillsEl = document.getElementById("thresholdPills");
  const useMonthlyKey = (activeRange === "max");
  const keyOf = (d) => (activeRange === "1d" ? d : (useMonthlyKey ? d.slice(0, 7) : d));

  if (mode === "single") {{
    const id1 = document.getElementById("singleSelect").value;
    const id2 = document.getElementById("compareSelect2").value;
    const selectedIds = [id1, id2].filter((v, i, a) => v && a.indexOf(v) === i);
    const inds = selectedIds.map(id => DATA.indicators.find(x => x.id === id)).filter(Boolean);
    if (!inds.length) return;

    // Single indicator mode
    if (inds.length === 1) {{
      btnNorm.style.display = "none";
      updateAxisModeButton(btnAxis, false, false);
      const ind = inds[0];
      const {{ pts, isIntraday }} = getSeriesPoints(ind, activeRange);
      const labels = pts.map(p => p.d);
      const vals = pts.map(p => p.v);
      const visEvents = getVisibleEvents(labels);
      renderEventStrip(visEvents);

      const intradayNote = activeRange === "1d"
        ? (isIntraday ? " <em>(5-min intraday ET)</em>" : " <em>(No intraday feed for macro series — showing latest 5 observations)</em>")
        : "";
      document.getElementById("chartNote").innerHTML =
        `<strong>${{ind.full_name_en || ind.name_en}}</strong>${{intradayNote}} — ` + bi(ind.glossary.impact_en, ind.glossary.impact_kr);

      const thInfo = getThresholdLines(ind, "y", "");
      pillsEl.innerHTML = thInfo.pills.length
        ? thInfo.pills.map(p => `<span class="th-pill ${{p.cls}}">${{p.text}}</span>`).join("")
        : `<span class="th-pill neutral">Reference / Trend series (no fixed Green/Red threshold)</span>`;

      const thVals = thInfo.lines.map(l => l.value);
      const allY = vals.concat(thVals);
      const minY = Math.min(...allY), maxY = Math.max(...allY);
      const pad = (maxY - minY) * 0.08 || 1;
      const logOk = useLogScale && canUseLog(vals);

      chartInstance = new Chart(ctx, {{
        type: "line",
        data: {{
          labels,
          datasets: [{{
            label: `${{ind.name_en}} (${{ind.unit}})`,
            data: vals,
            borderColor: "#38bdf8",
            backgroundColor: "rgba(56, 189, 248, 0.12)",
            fill: true,
            pointRadius: activeRange === "1d" && !isIntraday ? 3 : 0,
            borderWidth: 2,
            tension: 0.12,
          }}],
        }},
        plugins: [thresholdLinesPlugin, marketEventsPlugin, deltaPinsPlugin],
        options: {{
          responsive: true, maintainAspectRatio: false,
          onClick: handleChartClick,
          interaction: {{ mode: "index", intersect: false }},
          plugins: {{
            legend: {{ labels: {{ color: "#e2e8f0" }} }},
            thresholdLines: {{ lines: thInfo.lines }},
            marketEvents: {{ show: showEvents, events: visEvents }},
          }},
          scales: {{
            x: {{ ticks: {{ color: "#94a3b8", maxTicksLimit: 10 }}, grid: {{ color: "rgba(148,163,184,0.1)" }} }},
            y: logOk
              ? {{ type: "logarithmic", ticks: {{ color: "#94a3b8" }}, grid: {{ color: "rgba(148,163,184,0.1)" }} }}
              : {{ suggestedMin: minY - pad, suggestedMax: maxY + pad, ticks: {{ color: "#94a3b8" }}, grid: {{ color: "rgba(148,163,184,0.1)" }} }},
          }},
        }},
      }});
    }} else {{
      // 2-Indicator Custom Comparison (Smart Same-Scale vs Dual-Axis + optional Index=100)
      btnNorm.style.display = "inline-block";
      const normActive = useNormalized;
      btnNorm.classList.toggle("active", normActive);
      btnNorm.textContent = normActive ? "Index=100: ON" : "Index=100";

      const colors = ["#38bdf8", "#f59e0b"];
      const aligned = getAlignedSeries(inds.map(ind => ({{ ind, scale_factor: 1 }})), activeRange);
      const xKeys = aligned.xKeys;
      const d0 = aligned.seriesData[0];
      const d1 = aligned.seriesData[1];
      const pRad = aligned.pointRadii;

      const visEvents = getVisibleEvents(xKeys);
      renderEventStrip(visEvents);

      const autoShared = shouldShareScale(inds[0], inds[1], d0, d1);
      const sharedScale = !normActive && (axisOverride === "auto" ? autoShared : axisOverride === "shared");
      lastSharedScale = sharedScale;
      updateAxisModeButton(btnAxis, !normActive, sharedScale);

      const modeNote = normActive
        ? `<em>Normalized to 100 at ${{xKeys[0] || "start"}} (상대 비교 지수=100)</em>`
        : (sharedScale
          ? `<em>Same Scale / Shared Y-Axis (${{inds[0].unit}}, 동일 축 비교)</em>`
          : `<em>Dual-Axis mode (좌/우 이중 축 비교)</em>`);
      const rangeNoteHtml = aligned.rangeNote ? ` <span style="color:var(--muted);font-size:0.78rem;">• ${{aligned.rangeNote}}</span>` : "";
      document.getElementById("chartNote").innerHTML =
        `<strong>Compare 2 Indicators:</strong> ` +
        inds.map((x, idx) => `<span style="color:${{colors[idx]}};font-weight:700;">${{x.name_en}}</span>`).join(" vs. ") +
        ` — ` + modeNote + rangeNoteHtml;

      let datasets = [];
      let combinedLines = [];
      let scalesCfg = {{
        x: {{ ticks: {{ color: "#94a3b8", maxTicksLimit: 10 }}, grid: {{ color: "rgba(148,163,184,0.08)" }} }},
      }};

      if (normActive) {{
        pillsEl.innerHTML = `<span class="th-pill neutral">Index = 100 at ${{xKeys[0] || "start"}} — compares relative % performance</span>`;
        datasets = inds.map((ind, idx) => {{
          const raw = idx === 0 ? d0 : d1;
          const base = raw.find(v => v !== null && v !== 0);
          const normVals = raw.map(v => (v !== null && base) ? Number(((v / base) * 100).toFixed(2)) : null);
          return {{
            label: `${{ind.name_en}} (Idx=100)`,
            data: normVals,
            yAxisID: "y",
            borderColor: colors[idx],
            pointRadius: pRad[idx],
            borderWidth: 2,
            spanGaps: true,
          }};
        }});
        const allNormVals = datasets.flatMap(d => d.data);
        const logOk = useLogScale && canUseLog(allNormVals);
        scalesCfg.y = {{
          type: logOk ? "logarithmic" : "linear",
          position: "left",
          ticks: {{ color: "#e2e8f0" }},
          grid: {{ color: "rgba(148,163,184,0.1)" }},
        }};
      }} else if (sharedScale) {{
        const lTh = getThresholdLines(inds[0], "y", inds[0].name_en.split(" ")[0]);
        const rTh = getThresholdLines(inds[1], "y", inds[1].name_en.split(" ")[0]);
        combinedLines = [...lTh.lines, ...rTh.lines];
        const combinedPills = [...lTh.pills, ...rTh.pills];
        pillsEl.innerHTML = combinedPills.length
          ? combinedPills.map(p => `<span class="th-pill ${{p.cls}}">${{p.text}}</span>`).join("")
          : `<span class="th-pill neutral">Shared Y-Axis (${{inds[0].unit}}) — direct level &amp; spread comparison</span>`;

        datasets = [
          {{ label: `${{inds[0].name_en}} (${{inds[0].unit}})`, data: d0, yAxisID: "y", borderColor: colors[0], pointRadius: pRad[0], borderWidth: 2, spanGaps: true }},
          {{ label: `${{inds[1].name_en}} (${{inds[1].unit}})`, data: d1, yAxisID: "y", borderColor: colors[1], pointRadius: pRad[1], borderWidth: 2, spanGaps: true }},
        ];
        const bothVals = d0.concat(d1);
        scalesCfg.y = {{ type: (useLogScale && canUseLog(bothVals)) ? "logarithmic" : "linear", position: "left", ticks: {{ color: "#e2e8f0" }}, grid: {{ color: "rgba(148,163,184,0.1)" }} }};
      }} else {{
        const lTh = getThresholdLines(inds[0], "y", "(L)");
        const rTh = getThresholdLines(inds[1], "y1", "(R)");
        combinedLines = [...lTh.lines, ...rTh.lines];
        const combinedPills = [...lTh.pills, ...rTh.pills];
        pillsEl.innerHTML = combinedPills.length
          ? combinedPills.map(p => `<span class="th-pill ${{p.cls}}">${{p.text}}</span>`).join("")
          : `<span class="th-pill neutral">Dual-Axis Compare — click Index=100 for relative % growth comparison</span>`;

        datasets = [
          {{ label: `${{inds[0].name_en}} (L)`, data: d0, yAxisID: "y", borderColor: colors[0], pointRadius: pRad[0], borderWidth: 2, spanGaps: true }},
          {{ label: `${{inds[1].name_en}} (R)`, data: d1, yAxisID: "y1", borderColor: colors[1], pointRadius: pRad[1], borderWidth: 2, spanGaps: true }},
        ];
        scalesCfg.y = {{ type: (useLogScale && canUseLog(d0)) ? "logarithmic" : "linear", position: "left", ticks: {{ color: colors[0] }}, grid: {{ color: "rgba(148,163,184,0.1)" }} }};
        scalesCfg.y1 = {{ type: (useLogScale && canUseLog(d1)) ? "logarithmic" : "linear", position: "right", ticks: {{ color: colors[1] }}, grid: {{ drawOnChartArea: false }} }};
      }}

      chartInstance = new Chart(ctx, {{
        type: "line",
        data: {{ labels: xKeys, datasets }},
        plugins: [thresholdLinesPlugin, marketEventsPlugin, deltaPinsPlugin],
        options: {{
          responsive: true, maintainAspectRatio: false,
          onClick: handleChartClick,
          interaction: {{ mode: "index", intersect: false }},
          plugins: {{
            legend: {{ labels: {{ color: "#e2e8f0" }} }},
            thresholdLines: {{ lines: combinedLines }},
            marketEvents: {{ show: showEvents, events: visEvents }},
          }},
          scales: scalesCfg,
        }},
      }});
    }}
  }} else {{
    // Preset Compare mode (supports 2-4 series with smart shared-axis grouping)
    btnNorm.style.display = "none";
    const oid = document.getElementById("overlaySelect").value;
    const ov = DATA.overlays.find(x => x.id === oid);
    if (!ov) return;

    const palette = ["#38bdf8", "#f59e0b", "#a78bfa", "#34d399"];
    const specList = (ov.series && ov.series.length)
      ? ov.series
      : [{{ id: ov.left_id, axis: "y" }}, {{ id: ov.right_id, axis: "y1" }}];
    const items = specList.map(sp => ({{
      spec: sp,
      ind: DATA.indicators.find(x => x.id === sp.id),
    }})).filter(x => x.ind);
    if (!items.length) return;

    const aligned = getAlignedSeries(items.map(x => ({{ ind: x.ind, scale_factor: x.spec.scale_factor || 1 }})), activeRange);
    const xKeys = aligned.xKeys;
    const seriesData = aligned.seriesData;
    const pRad = aligned.pointRadii;
    const visEvents = getVisibleEvents(xKeys);
    renderEventStrip(visEvents);

    const isTwoSeries = (items.length === 2);

    let sharedScale = false;
    let hasRightAxis = false;
    let combinedLines = [];
    let combinedPills = [];

    if (isTwoSeries) {{
      const autoShared = shouldShareScale(items[0].ind, items[1].ind, seriesData[0], seriesData[1]);
      sharedScale = axisOverride === "auto" ? autoShared : axisOverride === "shared";
      lastSharedScale = sharedScale;
      hasRightAxis = !sharedScale;
      updateAxisModeButton(btnAxis, true, sharedScale);

      const lTh = sharedScale ? getThresholdLines(items[0].ind, "y", items[0].ind.name_en.split(" ")[0]) : getThresholdLines(items[0].ind, "y", "(L)");
      const rTh = sharedScale ? getThresholdLines(items[1].ind, "y", items[1].ind.name_en.split(" ")[0]) : getThresholdLines(items[1].ind, "y1", "(R)");
      combinedLines = [...lTh.lines, ...rTh.lines];
      combinedPills = [...lTh.pills, ...rTh.pills];
    }} else {{
      hasRightAxis = items.some(x => x.spec.axis === "y1");
      sharedScale = !hasRightAxis;
      lastSharedScale = sharedScale;
      updateAxisModeButton(btnAxis, false, sharedScale);
    }}

    const scaleTag = sharedScale
      ? ` <span style="color:var(--accent);font-size:0.78rem;">[Same Scale / 동일 축]</span>`
      : ` <span style="color:var(--muted);font-size:0.78rem;">[Dual Axis / 좌·우 축]</span>`;
    const rangeNoteHtml = aligned.rangeNote ? ` <span style="color:var(--muted);font-size:0.78rem;">• ${{aligned.rangeNote}}</span>` : "";
    document.getElementById("chartNote").innerHTML = bi(ov.note_en, ov.note_kr) + scaleTag + rangeNoteHtml;

    if (combinedPills.length) {{
      pillsEl.innerHTML = combinedPills.map(p => `<span class="th-pill ${{p.cls}}">${{p.text}}</span>`).join("");
    }} else if (!isTwoSeries) {{
      const leftNames = items.filter(x => (sharedScale || x.spec.axis !== "y1")).map(x => x.spec.label_override || `${{x.ind.name_en}} (${{x.ind.unit}})`).join(" • ");
      const rightNames = items.filter(x => (!sharedScale && x.spec.axis === "y1")).map(x => x.spec.label_override || `${{x.ind.name_en}} (${{x.ind.unit}})`).join(" • ");
      pillsEl.innerHTML = sharedScale
        ? `<span class="th-pill neutral">Shared Y-Axis: ${{leftNames}}</span>`
        : `<span class="th-pill neutral">Left Axis (L): ${{leftNames}}</span><span class="th-pill neutral">Right Axis (R): ${{rightNames}}</span>`;
    }} else {{
      pillsEl.innerHTML = `<span class="th-pill neutral">${{sharedScale ? "Shared Y-Axis comparison" : "Dual-Axis comparison"}} — switch to Single / Compare 2 for custom pairs</span>`;
    }}

    const datasets = items.map(({{ spec, ind }}, idx) => {{
      const yId = sharedScale ? "y" : (spec.axis === "y1" ? "y1" : "y");
      const baseLbl = spec.label_override || ind.name_en;
      const lbl = sharedScale
        ? (spec.label_override ? baseLbl : `${{baseLbl}} (${{ind.unit}})`)
        : `${{baseLbl}} (${{yId === "y1" ? "R" : "L"}})`;
      return {{
        label: lbl,
        data: seriesData[idx],
        yAxisID: yId,
        borderColor: palette[idx % palette.length],
        pointRadius: pRad[idx],
        borderWidth: 2,
        spanGaps: true,
      }};
    }});

    const scalesCfg = {{
      x: {{ ticks: {{ color: "#94a3b8", maxTicksLimit: 10 }}, grid: {{ color: "rgba(148,163,184,0.08)" }} }},
    }};
    const leftVals = datasets.filter(d => d.yAxisID === "y").flatMap(d => d.data);
    const rightVals = datasets.filter(d => d.yAxisID === "y1").flatMap(d => d.data);
    const leftColor = datasets.filter(d => d.yAxisID === "y").length === 1 ? palette[0] : "#e2e8f0";
    const rightColor = datasets.filter(d => d.yAxisID === "y1").length === 1 ? datasets.find(d => d.yAxisID === "y1").borderColor : "#f59e0b";

    scalesCfg.y = {{
      type: (useLogScale && canUseLog(leftVals)) ? "logarithmic" : "linear",
      position: "left",
      ticks: {{ color: leftColor }},
      grid: {{ color: "rgba(148,163,184,0.1)" }},
    }};
    if (hasRightAxis) {{
      scalesCfg.y1 = {{
        type: (useLogScale && canUseLog(rightVals)) ? "logarithmic" : "linear",
        position: "right",
        ticks: {{ color: rightColor }},
        grid: {{ drawOnChartArea: false }},
      }};
    }}

    chartInstance = new Chart(ctx, {{
      type: "line",
      data: {{ labels: xKeys, datasets }},
      plugins: [thresholdLinesPlugin, marketEventsPlugin, deltaPinsPlugin],
      options: {{
        responsive: true, maintainAspectRatio: false,
        onClick: handleChartClick,
        interaction: {{ mode: "index", intersect: false }},
        plugins: {{
          legend: {{ labels: {{ color: "#e2e8f0" }} }},
          thresholdLines: {{ lines: combinedLines }},
          marketEvents: {{ show: showEvents, events: visEvents }},
        }},
        scales: scalesCfg,
      }},
    }});
  }}
  renderDeltaBar();
}}

function renderNewsAndCal() {{
  // 1. Current & Next Month Release Calendars
  const mc = document.getElementById("monthlyCalGrid");
  mc.innerHTML = (DATA.monthly_calendar || []).map(mo => `
    <div class="card">
      <h3 style="margin:0 0 10px;font-size:1.02rem;">📅 ${{biInline(mo.label_en, mo.label_kr)}} Release Calendar</h3>
      <div class="table-wrap" style="border:0;">
        <table style="min-width:100%;">
          <thead>
            <tr><th>Date</th><th>Event</th><th>Impact</th><th>Status</th></tr>
          </thead>
          <tbody>
            ${{mo.events.map(ev => {{
              const rowCls = ev.status === "past" ? "cal-past" : (ev.status === "today" ? "cal-today" : "");
              const stBadge = ev.status === "upcoming"
                ? `<span class="badge green">${{LANG === "kr" ? "예정" : "Upcoming"}}</span>`
                : (ev.status === "today"
                  ? `<span class="badge yellow">${{LANG === "kr" ? "오늘" : "Today"}}</span>`
                  : `<span class="badge neutral">${{LANG === "kr" ? "완료" : "Past"}}</span>`);
              const impCls = ev.impact === "High" ? "red" : (ev.impact === "Medium-High" ? "yellow" : "neutral");
              return `
                <tr class="${{rowCls}}">
                  <td style="white-space:nowrap;"><strong>${{ev.date}}</strong><div class="pillar-sub">${{ev.time}}</div></td>
                  <td><strong>${{LANG === "kr" ? ev.event_kr : ev.event_en}}</strong>${{LANG === "both" ? `<div class="pillar-sub">${{ev.event_kr}} • ${{ev.source}}</div>` : `<div class="pillar-sub">${{ev.source}}</div>`}}</td>
                  <td><span class="badge ${{impCls}}">${{ev.impact}}</span></td>
                  <td>${{stBadge}}</td>
                </tr>
              `;
            }}).join("")}}
          </tbody>
        </table>
      </div>
    </div>
  `).join("");

  // 2. RSS News
  const nl = document.getElementById("newsList");
  if (!DATA.news.length) {{
    nl.innerHTML = `<div class="pillar-sub">No headlines fetched this run. Re-run with internet access to refresh RSS feeds.</div>`;
  }} else {{
    nl.innerHTML = DATA.news.map(n => `
      <div class="news-item">
        <a href="${{n.link}}" target="_blank" rel="noopener noreferrer">${{n.title}}</a>
        <div class="news-meta">${{n.source}} • ${{n.published || ""}}</div>
      </div>
    `).join("");
  }}

  // 3. Recurring Cadence Reference
  document.getElementById("calBody").innerHTML = DATA.calendar.map(ev => `
    <tr>
      <td><strong>${{ev.event}}</strong><div class="pillar-sub">${{ev.event_kr}}</div></td>
      <td style="font-size:0.8rem;">${{LANG === "kr" ? ev.cadence_kr : ev.cadence_en}}</td>
      <td><span class="badge ${{ev.impact === "High" ? "red" : "yellow"}}">${{ev.impact}}</span></td>
    </tr>
  `).join("");
}}

function rerenderAll() {{
  renderOverview();
  renderMatrix();
  renderGlossary();
  renderNewsAndCal();
  renderChart();
}}

// Events
document.querySelectorAll(".tab-btn").forEach(btn => {{
  btn.addEventListener("click", () => {{
    document.querySelectorAll(".tab-btn").forEach(b => b.classList.remove("active"));
    document.querySelectorAll(".tab-panel").forEach(p => p.classList.remove("active"));
    btn.classList.add("active");
    document.getElementById("tab-" + btn.dataset.tab).classList.add("active");
    if (btn.dataset.tab === "charts") setTimeout(renderChart, 40);
  }});
}});

document.querySelectorAll(".lang-toggle button").forEach(btn => {{
  btn.addEventListener("click", () => {{
    document.querySelectorAll(".lang-toggle button").forEach(b => b.classList.remove("active"));
    btn.classList.add("active");
    LANG = btn.dataset.lang;
    rerenderAll();
  }});
}});

document.querySelectorAll("th[data-sort]").forEach(th => {{
  th.addEventListener("click", () => {{
    const k = th.dataset.sort;
    if (sortKey === k) sortAsc = !sortAsc; else {{ sortKey = k; sortAsc = true; }}
    renderMatrix();
  }});
}});

document.getElementById("matrixSearch").addEventListener("input", renderMatrix);
document.getElementById("matrixPillar").addEventListener("change", renderMatrix);
document.getElementById("matrixSignal").addEventListener("change", renderMatrix);
document.getElementById("glossarySearch").addEventListener("input", renderGlossary);
document.getElementById("glossaryPillar").addEventListener("change", renderGlossary);
const resetAxisAndRender = () => {{ axisOverride = "auto"; renderChart(); }};
document.getElementById("chartMode").addEventListener("change", resetAxisAndRender);
document.getElementById("overlaySelect").addEventListener("change", resetAxisAndRender);
document.getElementById("singleSelect").addEventListener("change", resetAxisAndRender);
document.getElementById("compareSelect2").addEventListener("change", resetAxisAndRender);
document.getElementById("singleSearch").addEventListener("input", (e) => {{
  const changed = filterIndicatorSelect("singleSelect", e.target.value, false);
  if (changed && document.getElementById("singleSelect").value) resetAxisAndRender();
}});
document.getElementById("singleSearch").addEventListener("keydown", (e) => {{
  if (e.key === "Escape") {{
    e.target.value = "";
    const changed = filterIndicatorSelect("singleSelect", "", false);
    if (changed && document.getElementById("singleSelect").value) resetAxisAndRender();
  }}
}});
document.getElementById("compareSearch2").addEventListener("input", (e) => {{
  const changed = filterIndicatorSelect("compareSelect2", e.target.value, true);
  if (changed) resetAxisAndRender();
}});
document.getElementById("compareSearch2").addEventListener("keydown", (e) => {{
  if (e.key === "Escape") {{
    e.target.value = "";
    const changed = filterIndicatorSelect("compareSelect2", "", true);
    if (changed) resetAxisAndRender();
  }}
}});
document.getElementById("btnAxisMode").addEventListener("click", () => {{
  axisOverride = lastSharedScale ? "dual" : "shared";
  renderChart();
}});
document.getElementById("btnDelta").addEventListener("click", () => {{
  deltaMode = !deltaMode;
  deltaA = null;
  deltaB = null;
  const btn = document.getElementById("btnDelta");
  btn.classList.toggle("active", deltaMode);
  btn.textContent = deltaMode ? "📏 Delta: ON" : "📏 Delta";
  renderDeltaBar();
  if (chartInstance) chartInstance.update("none");
}});
document.getElementById("btnEvents").addEventListener("click", () => {{
  showEvents = !showEvents;
  const btn = document.getElementById("btnEvents");
  btn.classList.toggle("active", showEvents);
  btn.textContent = showEvents ? "📌 Events: ON" : "📌 Events: OFF";
  renderChart();
}});
document.getElementById("btnLog").addEventListener("click", () => {{
  useLogScale = !useLogScale;
  document.getElementById("btnLog").classList.toggle("active", useLogScale);
  renderChart();
}});
document.getElementById("btnNormalize").addEventListener("click", () => {{
  useNormalized = !useNormalized;
  renderChart();
}});
document.querySelectorAll("[data-range]").forEach(btn => {{
  btn.addEventListener("click", () => {{
    document.querySelectorAll("[data-range]").forEach(b => b.classList.remove("active"));
    btn.classList.add("active");
    activeRange = btn.dataset.range;
    renderChart();
  }});
}});

populateFilters();
rerenderAll();
</script>
</body>
</html>
"""
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)
    return output_path
