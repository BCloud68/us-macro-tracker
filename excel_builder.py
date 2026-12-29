"""
Paired Excel workbook generator (output/us_macro_data.xlsx) using openpyxl.
Tabs:
  - Summary_Snapshot
  - Glossary_EN_KR
  - Growth_Inflation
  - Labor_Housing
  - Rates_Liquidity_Credit
  - Equities_Commodities
  - News_Calendar
"""

import os
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

NAVY = "1B2A4A"
SLATE = "2E4057"
LIGHT_BG = "F4F6F9"
WHITE = "FFFFFF"
BORDER_COLOR = "D5DCE6"

SIGNAL_FILLS = {
    "green": PatternFill("solid", fgColor="DCFCE7"),
    "yellow": PatternFill("solid", fgColor="FEF9C3"),
    "red": PatternFill("solid", fgColor="FEE2E2"),
    "neutral": PatternFill("solid", fgColor="EEF2F6"),
}
SIGNAL_FONTS = {
    "green": Font(name="Calibri", size=10, bold=True, color="166534"),
    "yellow": Font(name="Calibri", size=10, bold=True, color="854D0E"),
    "red": Font(name="Calibri", size=10, bold=True, color="991B1B"),
    "neutral": Font(name="Calibri", size=10, bold=False, color="475569"),
}
SIGNAL_LABELS = {
    "green": "GREEN / 양호",
    "yellow": "YELLOW / 주의",
    "red": "RED / 경고",
    "neutral": "NEUTRAL / 참고",
}

THIN_BORDER = Border(
    left=Side(style="thin", color=BORDER_COLOR),
    right=Side(style="thin", color=BORDER_COLOR),
    top=Side(style="thin", color=BORDER_COLOR),
    bottom=Side(style="thin", color=BORDER_COLOR),
)
HEADER_FILL = PatternFill("solid", fgColor=NAVY)
ZEBRA_FILL = PatternFill("solid", fgColor=LIGHT_BG)
HEADER_FONT = Font(name="Calibri", size=10, bold=True, color=WHITE)
BODY_FONT = Font(name="Calibri", size=10, color="1E293B")
BOLD_FONT = Font(name="Calibri", size=10, bold=True, color="0F172A")
TITLE_FONT = Font(name="Calibri", size=15, bold=True, color=NAVY)
SUB_FONT = Font(name="Calibri", size=10, italic=True, color="475569")


def _style_header_row(ws, row_idx: int, num_cols: int):
    ws.row_dimensions[row_idx].height = 24
    for col in range(1, num_cols + 1):
        c = ws.cell(row=row_idx, column=col)
        c.fill = HEADER_FILL
        c.font = HEADER_FONT
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = THIN_BORDER


def _auto_fit(ws, max_width: int = 44, min_width: int = 11):
    for col in ws.columns:
        letter = get_column_letter(col[0].column)
        longest = min_width
        for cell in col[:120]:
            val = cell.value
            if val is None:
                continue
            s = str(val)
            if "\n" in s:
                s = max(s.split("\n"), key=len)
            if len(s) + 2 > longest:
                longest = len(s) + 2
        ws.column_dimensions[letter].width = min(max_width, max(min_width, longest))


def _format_val(val, unit: str, decimals: int):
    if val is None:
        return ""
    return round(float(val), decimals)


def build_excel(
    output_path: str,
    pillars: list[dict],
    indicators: list[dict],
    results_by_id: dict,
    series_by_id: dict,
    pillar_scores: dict,
    brief: dict,
    news: list[dict],
    calendar_events: list[dict],
    monthly_calendar: list[dict] | None = None,
):
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    wb = Workbook()

    # ==============================================================
    # 1. Summary_Snapshot
    # ==============================================================
    ws = wb.active
    ws.title = "Summary_Snapshot"
    ws.views.sheetView[0].showGridLines = True

    ws["A1"] = "US Macro & Market Trend Snapshot (미국 거시경제 및 시장 동향 요약)"
    ws["A1"].font = TITLE_FONT
    ws.merge_cells("A1:K1")

    ws["A2"] = (
        f"Updated: {brief['generated_at']}  |  "
        f"Regime: {brief['regime_en']} ({brief['regime_kr']})  |  "
        f"Overall Score: {int(brief['overall_score'])}/100"
    )
    ws["A2"].font = SUB_FONT
    ws.merge_cells("A2:K2")

    headers_p = ["Pillar (부문)", "Score (/100)", "Status", "Green", "Yellow", "Red"]
    for idx, h in enumerate(headers_p, start=1):
        ws.cell(row=4, column=idx, value=h)
    _style_header_row(ws, 4, len(headers_p))

    r_ptr = 5
    for p in pillars:
        ps = pillar_scores[p["id"]]
        ws.cell(row=r_ptr, column=1, value=f"{p['name_en']} ({p['name_kr']})").font = BOLD_FONT
        c_sc = ws.cell(row=r_ptr, column=2, value=ps["score"])
        c_sc.number_format = "0"
        c_sc.alignment = Alignment(horizontal="center")

        sig = ps["status"]
        c_st = ws.cell(row=r_ptr, column=3, value=SIGNAL_LABELS.get(sig, sig))
        c_st.fill = SIGNAL_FILLS.get(sig, SIGNAL_FILLS["neutral"])
        c_st.font = SIGNAL_FONTS.get(sig, SIGNAL_FONTS["neutral"])
        c_st.alignment = Alignment(horizontal="center")

        ws.cell(row=r_ptr, column=4, value=ps["counts"]["green"]).alignment = Alignment(horizontal="center")
        ws.cell(row=r_ptr, column=5, value=ps["counts"]["yellow"]).alignment = Alignment(horizontal="center")
        ws.cell(row=r_ptr, column=6, value=ps["counts"]["red"]).alignment = Alignment(horizontal="center")

        for col in range(1, 7):
            ws.cell(row=r_ptr, column=col).border = THIN_BORDER
        r_ptr += 1

    start_row = r_ptr + 2
    headers = [
        "Pillar",
        "Indicator (EN)",
        "지표명 (KR)",
        "Latest",
        "Unit",
        "As Of",
        "1M Chg",
        "3M Chg",
        "1Y Chg",
        "10Y %tile",
        "Signal / 상태",
    ]
    for idx, h in enumerate(headers, start=1):
        ws.cell(row=start_row, column=idx, value=h)
    _style_header_row(ws, start_row, len(headers))

    pillar_name_map = {p["id"]: p["name_en"] for p in pillars}
    row_i = start_row + 1
    for i, cfg in enumerate(indicators):
        r = results_by_id[cfg["id"]]
        is_zebra = (i % 2 == 1)

        ws.cell(row=row_i, column=1, value=pillar_name_map.get(r["pillar"], r["pillar"]))
        ws.cell(row=row_i, column=2, value=r["name_en"]).font = BOLD_FONT
        ws.cell(row=row_i, column=3, value=r["name_kr"])

        dec = r.get("decimals", 2)
        c_lat = ws.cell(row=row_i, column=4, value=_format_val(r.get("latest"), r["unit"], dec))
        c_lat.number_format = "#,##0" if dec == 0 else ("#,##0." + "0" * dec)
        c_lat.alignment = Alignment(horizontal="right")

        ws.cell(row=row_i, column=5, value=r["unit"]).alignment = Alignment(horizontal="center")
        ws.cell(row=row_i, column=6, value=r.get("date") or "").alignment = Alignment(horizontal="center")

        for offset, key in enumerate(("chg_1m", "chg_3m", "chg_1y"), start=7):
            cv = r.get(key)
            cell = ws.cell(row=row_i, column=offset, value=round(cv, 2) if cv is not None else "")
            cell.alignment = Alignment(horizontal="right")
            if cv is not None:
                cell.number_format = '+0.00"%";-0.00"%";0.00"%"' if r.get("chg_is_pct") else "+0.00;-0.00;0.00"

        pct = r.get("percentile")
        c_pct = ws.cell(row=row_i, column=10, value=round(pct / 100.0, 3) if pct is not None else "")
        c_pct.alignment = Alignment(horizontal="center")
        if pct is not None:
            c_pct.number_format = "0.0%"

        sig = r.get("signal", "neutral")
        c_sig = ws.cell(row=row_i, column=11, value=SIGNAL_LABELS.get(sig, sig))
        c_sig.fill = SIGNAL_FILLS.get(sig, SIGNAL_FILLS["neutral"])
        c_sig.font = SIGNAL_FONTS.get(sig, SIGNAL_FONTS["neutral"])
        c_sig.alignment = Alignment(horizontal="center")

        for col in range(1, 11):
            c = ws.cell(row=row_i, column=col)
            if is_zebra:
                c.fill = ZEBRA_FILL
            if col != 2:
                c.font = BODY_FONT
            c.border = THIN_BORDER
        ws.cell(row=row_i, column=11).border = THIN_BORDER
        row_i += 1

    brief_row = row_i + 2
    ws.cell(row=brief_row, column=1, value="Automated Trend Brief (EN / KR)").font = Font(
        name="Calibri", size=12, bold=True, color=NAVY
    )
    ws.merge_cells(start_row=brief_row, start_column=1, end_row=brief_row, end_column=11)
    b_ptr = brief_row + 1
    for b_en, b_kr in zip(brief["bullets_en"], brief["bullets_kr"]):
        ws.cell(row=b_ptr, column=1, value=f"• {b_en}").font = BODY_FONT
        ws.merge_cells(start_row=b_ptr, start_column=1, end_row=b_ptr, end_column=11)
        b_ptr += 1
        ws.cell(row=b_ptr, column=1, value=f"   → {b_kr}").font = Font(name="Calibri", size=9.5, color="334155")
        ws.merge_cells(start_row=b_ptr, start_column=1, end_row=b_ptr, end_column=11)
        b_ptr += 1

    ws.freeze_panes = f"A{start_row + 1}"
    _auto_fit(ws, max_width=36)

    # ==============================================================
    # 2. Glossary_EN_KR (with Full Unabbreviated Names)
    # ==============================================================
    wg = wb.create_sheet("Glossary_EN_KR")
    g_headers = [
        "Pillar",
        "Short Name (EN)",
        "Full Name (EN)",
        "전체명 (KR)",
        "Source",
        "Symbol / Code",
        "Freq",
        "What It Measures (EN)",
        "지표 설명 (KR)",
        "Normal vs. Warning (EN)",
        "정상 및 경고 기준 (KR)",
        "Investment Impact (EN)",
        "자산시장 영향 (KR)",
    ]
    for idx, h in enumerate(g_headers, start=1):
        wg.cell(row=1, column=idx, value=h)
    _style_header_row(wg, 1, len(g_headers))

    for r_idx, cfg in enumerate(indicators, start=2):
        gl = cfg["glossary"]
        vals = [
            pillar_name_map.get(cfg["pillar"], cfg["pillar"]),
            cfg["name_en"],
            cfg.get("full_name_en", cfg["name_en"]),
            cfg.get("full_name_kr", cfg["name_kr"]),
            cfg["source"].upper(),
            cfg["symbol"],
            cfg["freq"],
            gl["what_en"],
            gl["what_kr"],
            gl["normal_en"],
            gl["normal_kr"],
            gl["impact_en"],
            gl["impact_kr"],
        ]
        for c_idx, v in enumerate(vals, start=1):
            cell = wg.cell(row=r_idx, column=c_idx, value=v)
            cell.font = BOLD_FONT if c_idx in (2, 3) else BODY_FONT
            cell.alignment = Alignment(vertical="top", wrap_text=True)
            cell.border = THIN_BORDER
            if r_idx % 2 == 1:
                cell.fill = ZEBRA_FILL
        wg.row_dimensions[r_idx].height = 48

    wg.freeze_panes = "E2"
    col_widths = [18, 24, 34, 34, 10, 16, 11, 34, 34, 30, 30, 34, 34]
    for idx, w in enumerate(col_widths, start=1):
        wg.column_dimensions[get_column_letter(idx)].width = w

    # ==============================================================
    # 3–6. Historical Data Tabs
    # ==============================================================
    tabs = [
        "Growth_Inflation",
        "Labor_Housing",
        "Rates_Liquidity_Credit",
        "Equities_Commodities",
    ]
    for tab_name in tabs:
        wt = wb.create_sheet(tab_name)
        tab_cfgs = [c for c in indicators if c.get("excel_tab") == tab_name and c["id"] in series_by_id]
        frames = []
        col_labels = []
        for c in tab_cfgs:
            s = series_by_id[c["id"]]
            if s is not None and not s.empty:
                m = s.resample("ME").last()
                m.name = c["id"]
                frames.append(m)
                col_labels.append((c["id"], f"{c['name_en']}\n({c['unit']})", c.get("decimals", 2)))

        if not frames:
            wt["A1"] = "No historical series available for this tab."
            continue

        df_tab = pd.concat(frames, axis=1).sort_index(ascending=False).head(240)

        wt.cell(row=1, column=1, value="Month-End Date")
        for idx, (_, label, _) in enumerate(col_labels, start=2):
            wt.cell(row=1, column=idx, value=label)
        _style_header_row(wt, 1, len(col_labels) + 1)
        wt.row_dimensions[1].height = 34

        for r_idx, (dt, row_vals) in enumerate(df_tab.iterrows(), start=2):
            c_dt = wt.cell(row=r_idx, column=1, value=pd.Timestamp(dt).strftime("%Y-%m-%d"))
            c_dt.font = BODY_FONT
            c_dt.alignment = Alignment(horizontal="center")
            c_dt.border = THIN_BORDER
            if r_idx % 2 == 1:
                c_dt.fill = ZEBRA_FILL

            for c_idx, (cid, _, dec) in enumerate(col_labels, start=2):
                v = row_vals.get(cid)
                cell = wt.cell(row=r_idx, column=c_idx, value=round(float(v), dec) if pd.notna(v) else None)
                cell.font = BODY_FONT
                cell.alignment = Alignment(horizontal="right")
                cell.border = THIN_BORDER
                cell.number_format = "#,##0" if dec == 0 else ("#,##0." + "0" * dec)
                if r_idx % 2 == 1:
                    cell.fill = ZEBRA_FILL

        wt.freeze_panes = "B2"
        _auto_fit(wt, max_width=24, min_width=13)

    # ==============================================================
    # 7. News_Calendar (Current & Next Month Schedule + News + Cadence)
    # ==============================================================
    wn = wb.create_sheet("News_Calendar")
    r_ptr = 1

    # Section A: Current & Next Month Schedule
    for mo in (monthly_calendar or []):
        wn.cell(row=r_ptr, column=1, value=f"{mo['label_en']} ({mo['label_kr']}) Key Release Schedule").font = Font(
            name="Calibri", size=12, bold=True, color=NAVY
        )
        wn.merge_cells(start_row=r_ptr, start_column=1, end_row=r_ptr, end_column=6)
        r_ptr += 1

        m_headers = ["Date", "Time", "Event (EN)", "일정명 (KR)", "Impact", "Status"]
        for idx, h in enumerate(m_headers, start=1):
            wn.cell(row=r_ptr, column=idx, value=h)
        _style_header_row(wn, r_ptr, len(m_headers))
        r_ptr += 1

        for ev in mo["events"]:
            wn.cell(row=r_ptr, column=1, value=ev["date"]).alignment = Alignment(horizontal="center")
            wn.cell(row=r_ptr, column=2, value=ev["time"]).alignment = Alignment(horizontal="center")
            wn.cell(row=r_ptr, column=3, value=ev["event_en"]).font = BOLD_FONT
            wn.cell(row=r_ptr, column=4, value=ev["event_kr"]).font = BODY_FONT
            wn.cell(row=r_ptr, column=5, value=ev["impact"]).alignment = Alignment(horizontal="center")
            st_lbl = "Upcoming / 예정" if ev["status"] == "upcoming" else ("Today / 오늘" if ev["status"] == "today" else "Past / 완료")
            wn.cell(row=r_ptr, column=6, value=st_lbl).alignment = Alignment(horizontal="center")
            for col in range(1, 7):
                wn.cell(row=r_ptr, column=col).border = THIN_BORDER
                if r_ptr % 2 == 1:
                    wn.cell(row=r_ptr, column=col).fill = ZEBRA_FILL
            r_ptr += 1
        r_ptr += 1

    # Section B: Recent Headlines
    wn.cell(row=r_ptr, column=1, value="Recent US Macro & Market Headlines").font = Font(
        name="Calibri", size=12, bold=True, color=NAVY
    )
    wn.merge_cells(start_row=r_ptr, start_column=1, end_row=r_ptr, end_column=6)
    r_ptr += 1

    n_headers = ["Source", "Headline", "Published", "URL"]
    for idx, h in enumerate(n_headers, start=1):
        wn.cell(row=r_ptr, column=idx, value=h)
    _style_header_row(wn, r_ptr, 4)
    r_ptr += 1

    for item in news:
        wn.cell(row=r_ptr, column=1, value=item.get("source", "")).font = BOLD_FONT
        wn.cell(row=r_ptr, column=2, value=item.get("title", "")).font = BODY_FONT
        wn.cell(row=r_ptr, column=3, value=item.get("published", "")).font = BODY_FONT
        c_url = wn.cell(row=r_ptr, column=4, value=item.get("link", ""))
        c_url.font = Font(name="Calibri", size=9.5, color="2563EB", underline="single")
        if item.get("link"):
            c_url.hyperlink = item["link"]
        for col in range(1, 5):
            wn.cell(row=r_ptr, column=col).border = THIN_BORDER
            if r_ptr % 2 == 1:
                wn.cell(row=r_ptr, column=col).fill = ZEBRA_FILL
        r_ptr += 1

    # Section C: Recurring Cadence Reference
    cal_start = r_ptr + 2
    cal_headers = ["Event (EN)", "일정명 (KR)", "Typical Cadence (EN)", "발표 주기 (KR)", "Impact", "What to Watch (EN / KR)"]
    for idx, h in enumerate(cal_headers, start=1):
        wn.cell(row=cal_start, column=idx, value=h)
    _style_header_row(wn, cal_start, len(cal_headers))

    for offset, ev in enumerate(calendar_events, start=1):
        rr = cal_start + offset
        wn.cell(row=rr, column=1, value=ev["event"]).font = BOLD_FONT
        wn.cell(row=rr, column=2, value=ev["event_kr"]).font = BODY_FONT
        wn.cell(row=rr, column=3, value=ev["cadence_en"]).font = BODY_FONT
        wn.cell(row=rr, column=4, value=ev["cadence_kr"]).font = BODY_FONT
        wn.cell(row=rr, column=5, value=ev["impact"]).alignment = Alignment(horizontal="center")
        wn.cell(row=rr, column=6, value=f"{ev['watch_en']} / {ev['watch_kr']}").font = BODY_FONT
        for col in range(1, 7):
            wn.cell(row=rr, column=col).border = THIN_BORDER
            wn.cell(row=rr, column=col).alignment = Alignment(vertical="center", wrap_text=True)
            if rr % 2 == 1:
                wn.cell(row=rr, column=col).fill = ZEBRA_FILL
        wn.row_dimensions[rr].height = 30

    wn.freeze_panes = "A3"
    _auto_fit(wn, max_width=50, min_width=14)

    wb.save(output_path)
    return output_path
