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

  .chart-box {{ position: relative; height: 410px; width: 100%; margin-top: 12px; }}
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
          <option value="overlay">Dual-Axis Overlay (핵심 비교 차트)</option>
          <option value="single">Single Indicator (개별 지표 + 기준선)</option>
        </select>
        <select id="overlaySelect"></select>
        <select id="singleSelect" style="display:none;"></select>
        <div style="display:flex;gap:4px;margin-left:auto;">
          <button class="pill-btn" data-range="1">1Y</button>
          <button class="pill-btn" data-range="3">3Y</button>
          <button class="pill-btn active" data-range="5">5Y</button>
          <button class="pill-btn" data-range="10">10Y</button>
          <button class="pill-btn" data-range="99">MAX</button>
        </div>
      </div>
      <div id="chartNote" style="font-size:0.84rem;color:#cbd5e1;margin-top:4px;"></div>
      <div id="thresholdPills" class="th-pills"></div>
      <div class="chart-box">
        <canvas id="mainChart"></canvas>
      </div>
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
let activeRangeYears = 5;
let chartInstance = null;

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

function populateFilters() {{
  const opts = `<option value="all">All Pillars (전체 부문)</option>` +
    DATA.pillars.map(p => `<option value="${{p.id}}">${{p.name_en}} (${{p.name_kr}})</option>`).join("");
  document.getElementById("matrixPillar").innerHTML = opts;
  document.getElementById("glossaryPillar").innerHTML = opts;

  document.getElementById("overlaySelect").innerHTML =
    DATA.overlays.map(o => `<option value="${{o.id}}">${{o.title_en}} — ${{o.title_kr}}</option>`).join("");

  const withHist = DATA.indicators.filter(x => x.history_pts && x.history_pts.length > 5);
  document.getElementById("singleSelect").innerHTML =
    withHist.map(x => `<option value="${{x.id}}">${{x.name_en}} (${{x.name_kr}})</option>`).join("");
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
  const rows = DATA.indicators.filter(r => {{
    if (pf !== "all" && r.pillar !== pf) return false;
    if (q) {{
      const g = r.glossary;
      const hay = `${{r.name_en}} ${{r.name_kr}} ${{r.full_name_en || ""}} ${{r.full_name_kr || ""}} ${{r.symbol}} ${{g.what_en}} ${{g.what_kr}} ${{g.impact_en}} ${{g.impact_kr}}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }}
    return true;
  }});

  document.getElementById("glossaryGrid").innerHTML = rows.map(r => {{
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

function filterByYears(pts, years) {{
  if (!pts || !pts.length) return [];
  if (years >= 99) return pts;
  const last = new Date(pts[pts.length - 1].d);
  const cutoff = new Date(last);
  cutoff.setFullYear(cutoff.getFullYear() - years);
  return pts.filter(p => new Date(p.d) >= cutoff);
}}

function renderChart() {{
  const mode = document.getElementById("chartMode").value;
  document.getElementById("overlaySelect").style.display = mode === "overlay" ? "inline-block" : "none";
  document.getElementById("singleSelect").style.display = mode === "single" ? "inline-block" : "none";

  const ctx = document.getElementById("mainChart").getContext("2d");
  if (chartInstance) chartInstance.destroy();

  const pillsEl = document.getElementById("thresholdPills");

  if (mode === "single") {{
    const id = document.getElementById("singleSelect").value;
    const ind = DATA.indicators.find(x => x.id === id);
    if (!ind) return;
    const pts = filterByYears(ind.history_pts, activeRangeYears);
    document.getElementById("chartNote").innerHTML =
      `<strong>${{ind.full_name_en || ind.name_en}}</strong> — ` + bi(ind.glossary.impact_en, ind.glossary.impact_kr);

    const thInfo = getThresholdLines(ind, "y", "");
    pillsEl.innerHTML = thInfo.pills.length
      ? thInfo.pills.map(p => `<span class="th-pill ${{p.cls}}">${{p.text}}</span>`).join("")
      : `<span class="th-pill neutral">Reference / Trend series (no fixed Green/Red threshold)</span>`;

    const vals = pts.map(p => p.v);
    const thVals = thInfo.lines.map(l => l.value);
    const allY = vals.concat(thVals);
    const minY = Math.min(...allY), maxY = Math.max(...allY);
    const pad = (maxY - minY) * 0.08 || 1;

    chartInstance = new Chart(ctx, {{
      type: "line",
      data: {{
        labels: pts.map(p => p.d),
        datasets: [{{
          label: `${{ind.name_en}} (${{ind.unit}})`,
          data: vals,
          borderColor: "#38bdf8",
          backgroundColor: "rgba(56, 189, 248, 0.12)",
          fill: true,
          pointRadius: 0,
          borderWidth: 2,
          tension: 0.15,
        }}],
      }},
      plugins: [thresholdLinesPlugin],
      options: {{
        responsive: true, maintainAspectRatio: false,
        interaction: {{ mode: "index", intersect: false }},
        plugins: {{
          legend: {{ labels: {{ color: "#e2e8f0" }} }},
          thresholdLines: {{ lines: thInfo.lines }},
        }},
        scales: {{
          x: {{ ticks: {{ color: "#94a3b8", maxTicksLimit: 10 }}, grid: {{ color: "rgba(148,163,184,0.1)" }} }},
          y: {{ suggestedMin: minY - pad, suggestedMax: maxY + pad, ticks: {{ color: "#94a3b8" }}, grid: {{ color: "rgba(148,163,184,0.1)" }} }},
        }},
      }},
    }});
  }} else {{
    const oid = document.getElementById("overlaySelect").value;
    const ov = DATA.overlays.find(x => x.id === oid);
    if (!ov) return;
    const left = DATA.indicators.find(x => x.id === ov.left_id);
    const right = DATA.indicators.find(x => x.id === ov.right_id);
    if (!left || !right) return;
    document.getElementById("chartNote").innerHTML = bi(ov.note_en, ov.note_kr);

    const lTh = getThresholdLines(left, "y", "(L)");
    const rTh = getThresholdLines(right, "y1", "(R)");
    const combinedLines = [...lTh.lines, ...rTh.lines];
    const combinedPills = [...lTh.pills, ...rTh.pills];
    pillsEl.innerHTML = combinedPills.length
      ? combinedPills.map(p => `<span class="th-pill ${{p.cls}}">${{p.text}}</span>`).join("")
      : `<span class="th-pill neutral">Overlay comparison — switch to Single Indicator view for individual thresholds</span>`;

    const lPts = filterByYears(left.history_pts, activeRangeYears);
    const rPts = filterByYears(right.history_pts, activeRangeYears);
    const lMap = new Map(lPts.map(p => [p.d.slice(0, 7), p.v]));
    const rMap = new Map(rPts.map(p => [p.d.slice(0, 7), p.v]));
    const months = Array.from(new Set([...lMap.keys(), ...rMap.keys()])).sort();

    chartInstance = new Chart(ctx, {{
      type: "line",
      data: {{
        labels: months,
        datasets: [
          {{
            label: `${{left.name_en}} (L)`,
            data: months.map(m => lMap.has(m) ? lMap.get(m) : null),
            yAxisID: "y",
            borderColor: "#38bdf8",
            pointRadius: 0,
            borderWidth: 2,
            spanGaps: true,
          }},
          {{
            label: `${{right.name_en}} (R)`,
            data: months.map(m => rMap.has(m) ? rMap.get(m) : null),
            yAxisID: "y1",
            borderColor: "#f59e0b",
            pointRadius: 0,
            borderWidth: 2,
            spanGaps: true,
          }},
        ],
      }},
      plugins: [thresholdLinesPlugin],
      options: {{
        responsive: true, maintainAspectRatio: false,
        interaction: {{ mode: "index", intersect: false }},
        plugins: {{
          legend: {{ labels: {{ color: "#e2e8f0" }} }},
          thresholdLines: {{ lines: combinedLines }},
        }},
        scales: {{
          x: {{ ticks: {{ color: "#94a3b8", maxTicksLimit: 10 }}, grid: {{ color: "rgba(148,163,184,0.08)" }} }},
          y: {{ type: "linear", position: "left", ticks: {{ color: "#38bdf8" }}, grid: {{ color: "rgba(148,163,184,0.1)" }} }},
          y1: {{ type: "linear", position: "right", ticks: {{ color: "#f59e0b" }}, grid: {{ drawOnChartArea: false }} }},
        }},
      }},
    }});
  }}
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
document.getElementById("chartMode").addEventListener("change", renderChart);
document.getElementById("overlaySelect").addEventListener("change", renderChart);
document.getElementById("singleSelect").addEventListener("change", renderChart);
document.querySelectorAll("[data-range]").forEach(btn => {{
  btn.addEventListener("click", () => {{
    document.querySelectorAll("[data-range]").forEach(b => b.classList.remove("active"));
    btn.classList.add("active");
    activeRangeYears = Number(btn.dataset.range);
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
