from __future__ import annotations

import csv
import base64
import json
from collections import Counter, defaultdict
from pathlib import Path


BASE = Path(r"C:\Users\hanyang.khoo\Desktop\risk automation")
DEFAULT_INPUT = BASE / "outputs" / "python_risk_automation" / "FactRiskRegister.csv"
DEFAULT_ISSUES = BASE / "outputs" / "python_risk_automation" / "DataQualityIssues.csv"
DEFAULT_OUTPUT = BASE / "outputs" / "python_risk_automation" / "ERM_Risk_Dashboard.html"
DEFAULT_LOGO = Path(r"C:\Users\hanyang.khoo\Downloads\frasersproperty logo.webp")


def read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def to_number(value: str | None) -> float | None:
    if value in (None, "", "#N/A"):
        return None
    try:
        return float(value)
    except ValueError:
        return None


def build_seed_data(records: list[dict[str, str]], issues: list[dict[str, str]]) -> dict:
    def avg(values):
        nums = [v for v in values if v is not None]
        return round(sum(nums) / len(nums), 2) if nums else None

    by_theme = defaultdict(list)
    by_bu = defaultdict(list)
    by_bu_theme = defaultdict(list)
    for record in records:
        theme = record.get("FPLTop10Theme") or "Unmapped / Not Top 10"
        bu = record.get("Department") or "Unknown"
        by_theme[theme].append(record)
        by_bu[bu].append(record)
        by_bu_theme[(bu, theme)].append(record)

    theme_summary = []
    for theme, rows in sorted(by_theme.items()):
        net_scores = [to_number(row.get("BUNetScore")) for row in rows]
        gross_scores = [to_number(row.get("BUGrossScore")) for row in rows]
        issue_count = sum(1 for row in rows if row.get("DataQualityFlags") != "OK")
        theme_summary.append({
            "theme": theme,
            "records": len(rows),
            "buCount": len({row.get("Department") or "Unknown" for row in rows}),
            "avgGross": avg(gross_scores),
            "avgNet": avg(net_scores),
            "highRisk": sum(1 for row in rows if row.get("BUNetLevel") in ("QA", "QB")),
            "issues": issue_count,
        })

    bu_summary = []
    for bu, rows in sorted(by_bu.items()):
        bu_summary.append({
            "bu": bu,
            "records": len(rows),
            "highRisk": sum(1 for row in rows if row.get("BUNetLevel") in ("QA", "QB")),
            "issues": sum(1 for row in rows if row.get("DataQualityFlags") != "OK"),
            "avgNet": avg([to_number(row.get("BUNetScore")) for row in rows]),
        })

    heatmap = []
    for (bu, theme), rows in sorted(by_bu_theme.items()):
        heatmap.append({
            "bu": bu,
            "theme": theme,
            "records": len(rows),
            "avgNet": avg([to_number(row.get("BUNetScore")) for row in rows]),
        })

    level_counts = Counter(record.get("BUNetLevel") or "Blank" for record in records)
    type_counts = Counter(record.get("Type") or "Blank" for record in records)

    return {
        "records": records,
        "issues": issues,
        "themeSummary": theme_summary,
        "buSummary": bu_summary,
        "heatmap": heatmap,
        "levelCounts": dict(level_counts),
        "typeCounts": dict(type_counts),
        "departments": sorted({record.get("Department") or "Unknown" for record in records}),
        "themes": sorted({record.get("FPLTop10Theme") or "Unmapped / Not Top 10" for record in records}),
        "types": sorted({record.get("Type") or "Blank" for record in records}),
    }


def write_dashboard(data: dict, output: Path) -> None:
    payload = json.dumps(data, ensure_ascii=False)
    logo_data = ""
    if DEFAULT_LOGO.exists():
        logo_data = "data:image/webp;base64," + base64.b64encode(DEFAULT_LOGO.read_bytes()).decode("ascii")
    html = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>ERM Risk Dashboard</title>
  <style>
    :root {{
      --ink:#f8fafc; --muted:#a3a3a3; --line:#2a2a2a; --soft:#161616;
      --black:#050505; --panel:#111111; --panel-2:#171717; --red:#d71920;
      --red-dark:#9f1117; --red-soft:#3a0b0d; --green:#16a34a; --card:#111111;
    }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; font-family:Segoe UI, Arial, sans-serif; color:var(--ink); background:#050505; }}
    header {{ padding:20px 28px; background:linear-gradient(90deg,#050505 0%,#111 58%,#33070a 100%); color:white; border-bottom:3px solid var(--red); }}
    .brand {{ display:flex; align-items:center; gap:18px; }}
    .logo-wrap {{ width:210px; height:82px; background:#fff; border-radius:8px; display:flex; align-items:center; justify-content:center; padding:10px 14px; flex:0 0 auto; }}
    .logo-wrap img {{ max-width:100%; max-height:100%; display:block; }}
    header h1 {{ margin:0; font-size:25px; font-weight:800; letter-spacing:0; }}
    header p {{ margin:6px 0 0; color:#d4d4d4; max-width:920px; }}
    main {{ padding:22px 28px 40px; }}
    .filters {{ display:grid; grid-template-columns:repeat(4, minmax(180px, 1fr)); gap:12px; margin-bottom:18px; }}
    label {{ display:block; font-size:12px; font-weight:800; color:#d4d4d4; margin-bottom:5px; }}
    select {{ width:100%; padding:9px 10px; border:1px solid #3a3a3a; border-radius:6px; background:#111; color:#fff; outline-color:var(--red); }}
    .kpis {{ display:grid; grid-template-columns:repeat(6, 1fr); gap:12px; margin-bottom:18px; }}
    .card, section {{ background:var(--card); border:1px solid var(--line); border-radius:8px; box-shadow:0 10px 24px rgba(0,0,0,.25); }}
    .card {{ padding:14px; }}
    .card .label {{ font-size:12px; color:#b7b7b7; font-weight:800; text-transform:uppercase; }}
    .card .value {{ font-size:26px; margin-top:5px; font-weight:800; color:#fff; }}
    .card:nth-child(1), .card:nth-child(3), .card:nth-child(6) {{ border-top:3px solid var(--red); }}
    .grid {{ display:grid; grid-template-columns:1fr 1fr; gap:16px; }}
    section {{ padding:16px; margin-bottom:16px; overflow:hidden; }}
    h2 {{ font-size:16px; margin:0 0 12px; color:#fff; }}
    .explain {{ margin:0; color:#d4d4d4; line-height:1.45; }}
    .explain strong {{ color:#fff; }}
    .metric-grid {{ display:grid; grid-template-columns:repeat(3, 1fr); gap:10px; }}
    .metric-grid div {{ background:#171717; border:1px solid #2a2a2a; border-left:3px solid var(--red); border-radius:6px; padding:10px; }}
    .metric-grid strong {{ display:block; color:#fff; font-size:13px; margin-bottom:4px; }}
    .metric-grid span {{ color:#b7b7b7; font-size:12px; line-height:1.35; }}
    .bar-row {{ display:grid; grid-template-columns:240px 1fr 56px; gap:10px; align-items:center; margin:8px 0; }}
    .bar-label {{ white-space:nowrap; overflow:hidden; text-overflow:ellipsis; font-size:13px; color:#e5e5e5; }}
    .bar-track {{ height:18px; background:#262626; border-radius:999px; overflow:hidden; }}
    .bar {{ height:100%; background:linear-gradient(90deg,var(--red-dark),var(--red)); border-radius:999px; }}
    .bar.net {{ background:linear-gradient(90deg,#7f1014,var(--red)); }}
    .bar.issue {{ background:var(--red); }}
    table {{ width:100%; border-collapse:collapse; font-size:12px; color:#e8e8e8; }}
    th, td {{ border-bottom:1px solid var(--line); padding:8px; vertical-align:top; }}
    th {{ background:#1f1f1f; color:#fff; text-align:left; position:sticky; top:0; z-index:1; border-bottom:2px solid var(--red); }}
    tr:nth-child(even) td {{ background:#141414; }}
    .table-wrap {{ max-height:420px; overflow:auto; border:1px solid var(--line); border-radius:6px; }}
    .pill {{ display:inline-block; padding:2px 7px; border-radius:999px; font-weight:700; font-size:11px; }}
    .qa {{ background:#d71920; color:#fff; }} .qb {{ background:#7f1d1d; color:#fff; }}
    .qc {{ background:#3f3f46; color:#fff; }} .qd {{ background:#14532d; color:#dcfce7; }}
    .heatmap td.score {{ text-align:center; font-weight:800; color:#fff; }}
    .footer {{ color:var(--muted); font-size:12px; margin-top:18px; }}
    @media (max-width:1100px) {{ .kpis {{ grid-template-columns:repeat(3,1fr); }} .grid {{ grid-template-columns:1fr; }} .filters {{ grid-template-columns:1fr 1fr; }} .metric-grid {{ grid-template-columns:1fr 1fr; }} }}
    @media (max-width:720px) {{ main {{ padding:16px; }} .kpis, .filters, .metric-grid {{ grid-template-columns:1fr; }} .bar-row {{ grid-template-columns:1fr; }} }}
  </style>
</head>
<body>
  <header>
    <div class="brand">
      <div class="logo-wrap"><img src="{logo_data}" alt="Frasers Property logo" /></div>
      <div>
        <h1>ERM Risk Dashboard</h1>
        <p>Python-generated dashboard from the automated risk register outputs. Use filters to review BU, risk type and FPL Top 10 themes.</p>
      </div>
    </div>
  </header>
  <main>
    <div class="filters">
      <div><label>Department</label><select id="department"></select></div>
      <div><label>Type</label><select id="type"></select></div>
      <div><label>Theme</label><select id="theme"></select></div>
      <div><label>Risk Level</label><select id="level"></select></div>
    </div>
    <section>
      <h2>Consolidation Feature</h2>
      <p class="explain">This dashboard is built from the Python-consolidated risk register. The automation reads the source <strong>Combined</strong> tab, standardises BU / REIT / GHO risk records, maps records to FPL Top 10 themes, flags data-quality issues, and compiles all BU inputs into one unified reporting view.</p>
    </section>
    <div class="kpis" id="kpis"></div>
    <section>
      <h2>Metric Explanations</h2>
      <div class="metric-grid">
        <div><strong>Risk Records</strong><span>Total number of consolidated risk records after reading the source risk register.</span></div>
        <div><strong>FPL Top 10</strong><span>Number of records mapped to an FPL Top 10 risk theme or risk ID.</span></div>
        <div><strong>High Residual</strong><span>Number of risks with net risk level QA or QB after controls.</span></div>
        <div><strong>QA Risks</strong><span>Number of very high residual risks.</span></div>
        <div><strong>Avg Net Score</strong><span>Average BU net risk score for the current filter selection.</span></div>
        <div><strong>Data Issues</strong><span>Number of records with missing fields, duplicate indicators, or scoring quality flags.</span></div>
      </div>
    </section>
    <div class="grid">
      <section><h2>Top Themes By Average Net Score</h2><div id="themeBars"></div></section>
      <section><h2>Risk Level Distribution</h2><div id="levelBars"></div></section>
    </div>
    <section><h2>Cross-BU Theme Heatmap</h2><div class="table-wrap"><table class="heatmap" id="heatmap"></table></div></section>
    <div class="grid">
      <section><h2>BU Summary</h2><div class="table-wrap"><table id="buTable"></table></div></section>
      <section><h2>Data Quality / Duplicate Issues</h2><div class="table-wrap"><table id="issuesTable"></table></div></section>
    </div>
    <section><h2>Risk Detail</h2><div class="table-wrap"><table id="detailTable"></table></div></section>
    <p class="footer">This dashboard is self-contained HTML generated by Python. Regenerate it after refreshing the CSV outputs.</p>
  </main>
  <script>
    const DATA = {payload};
    const state = {{ department:'All', type:'All', theme:'All', level:'All' }};
    const $ = id => document.getElementById(id);
    const num = v => v === null || v === undefined || v === '' ? null : Number(v);
    const avg = arr => {{
      const vals = arr.map(num).filter(v => Number.isFinite(v));
      return vals.length ? vals.reduce((a,b)=>a+b,0)/vals.length : null;
    }};
    const fmt = v => v === null || Number.isNaN(v) ? '-' : Number(v).toFixed(1);
    function optionList(id, values) {{
      const el = $(id);
      el.innerHTML = ['All', ...values].map(v => `<option value="${{String(v).replaceAll('"','&quot;')}}">${{v}}</option>`).join('');
      el.onchange = () => {{ state[id] = el.value; render(); }};
    }}
    optionList('department', DATA.departments);
    optionList('type', DATA.types);
    optionList('theme', DATA.themes);
    optionList('level', ['QA','QB','QC','QD','Blank']);
    function filteredRecords() {{
      return DATA.records.filter(r =>
        (state.department === 'All' || (r.Department || 'Unknown') === state.department) &&
        (state.type === 'All' || (r.Type || 'Blank') === state.type) &&
        (state.theme === 'All' || (r.FPLTop10Theme || 'Unmapped / Not Top 10') === state.theme) &&
        (state.level === 'All' || (r.BUNetLevel || 'Blank') === state.level)
      );
    }}
    function kpi(label, value) {{ return `<div class="card"><div class="label">${{label}}</div><div class="value">${{value}}</div></div>`; }}
    function barRows(rows, valueKey, labelKey, cls='') {{
      const max = Math.max(1, ...rows.map(r => Number(r[valueKey]) || 0));
      return rows.map(r => {{
        const value = Number(r[valueKey]) || 0;
        const width = Math.max(2, value / max * 100);
        return `<div class="bar-row"><div class="bar-label" title="${{r[labelKey]}}">${{r[labelKey]}}</div><div class="bar-track"><div class="bar ${{cls}}" style="width:${{width}}%"></div></div><div>${{fmt(value)}}</div></div>`;
      }}).join('');
    }}
    function render() {{
      const rows = filteredRecords();
      const high = rows.filter(r => ['QA','QB'].includes(r.BUNetLevel)).length;
      const qa = rows.filter(r => r.BUNetLevel === 'QA').length;
      const top10 = rows.filter(r => r.IsFPLTop10 === 'Yes').length;
      const issues = rows.filter(r => r.DataQualityFlags && r.DataQualityFlags !== 'OK').length;
      $('kpis').innerHTML = [
        kpi('Risk Records', rows.length),
        kpi('FPL Top 10', top10),
        kpi('High Residual', high),
        kpi('QA Risks', qa),
        kpi('Avg Net Score', fmt(avg(rows.map(r => r.BUNetScore)))),
        kpi('Data Issues', issues)
      ].join('');
      const byTheme = Object.values(rows.reduce((acc,r) => {{
        const key = r.FPLTop10Theme || 'Unmapped / Not Top 10';
        acc[key] ||= {{ theme:key, records:0, scores:[], issues:0 }};
        acc[key].records++; acc[key].scores.push(r.BUNetScore);
        if (r.DataQualityFlags && r.DataQualityFlags !== 'OK') acc[key].issues++;
        return acc;
      }}, {{}})).map(r => ({{...r, avgNet: avg(r.scores)}})).sort((a,b)=>(b.avgNet||0)-(a.avgNet||0)).slice(0,12);
      $('themeBars').innerHTML = barRows(byTheme, 'avgNet', 'theme', 'net');
      const levels = ['QA','QB','QC','QD','Blank'].map(l => ({{ level:l, count: rows.filter(r => (r.BUNetLevel || 'Blank') === l).length }}));
      $('levelBars').innerHTML = barRows(levels, 'count', 'level');
      renderHeatmap(rows);
      renderBUTable(rows);
      renderIssues(rows);
      renderDetails(rows);
    }}
    function renderHeatmap(rows) {{
      const themes = [...new Set(rows.map(r => r.FPLTop10Theme || 'Unmapped / Not Top 10'))].sort();
      const bus = [...new Set(rows.map(r => r.Department || 'Unknown'))].sort().slice(0,16);
      const grouped = {{}};
      rows.forEach(r => {{
        const key = `${{r.Department || 'Unknown'}}|${{r.FPLTop10Theme || 'Unmapped / Not Top 10'}}`;
        grouped[key] ||= [];
        grouped[key].push(num(r.BUNetScore));
      }});
      let html = `<tr><th>Theme</th>${{bus.map(b=>`<th>${{b}}</th>`).join('')}}</tr>`;
      themes.forEach(t => {{
        html += `<tr><td>${{t}}</td>`;
        bus.forEach(b => {{
          const v = avg(grouped[`${{b}}|${{t}}`] || []);
          const color = v === null ? '#111111' : v >= 9 ? '#d71920' : v >= 7 ? '#7f1d1d' : v >= 5 ? '#3f3f46' : '#14532d';
          html += `<td class="score" style="background:${{color}}">${{fmt(v)}}</td>`;
        }});
        html += `</tr>`;
      }});
      $('heatmap').innerHTML = html;
    }}
    function renderBUTable(rows) {{
      const data = Object.values(rows.reduce((acc,r) => {{
        const bu = r.Department || 'Unknown';
        acc[bu] ||= {{ bu, records:0, high:0, issues:0, scores:[] }};
        acc[bu].records++; acc[bu].scores.push(r.BUNetScore);
        if (['QA','QB'].includes(r.BUNetLevel)) acc[bu].high++;
        if (r.DataQualityFlags && r.DataQualityFlags !== 'OK') acc[bu].issues++;
        return acc;
      }}, {{}})).map(r=>({{...r, avgNet:avg(r.scores)}})).sort((a,b)=>b.records-a.records);
      $('buTable').innerHTML = '<tr><th>BU</th><th>Records</th><th>High</th><th>Avg Net</th><th>Issues</th></tr>' +
        data.map(r=>`<tr><td>${{r.bu}}</td><td>${{r.records}}</td><td>${{r.high}}</td><td>${{fmt(r.avgNet)}}</td><td>${{r.issues}}</td></tr>`).join('');
    }}
    function renderIssues(rows) {{
      const data = rows.filter(r => r.DataQualityFlags && r.DataQualityFlags !== 'OK').slice(0,100);
      $('issuesTable').innerHTML = '<tr><th>ID</th><th>BU</th><th>Risk Factor</th><th>Issue</th></tr>' +
        data.map(r=>`<tr><td>${{r.RiskRecordID}}</td><td>${{r.Department}}</td><td>${{r.RiskFactorL2}}</td><td>${{r.DataQualityFlags}}</td></tr>`).join('');
    }}
    function levelPill(level) {{
      const cls = (level || '').toLowerCase();
      return `<span class="pill ${{cls}}">${{level || '-'}}</span>`;
    }}
    function renderDetails(rows) {{
      const data = rows.slice(0,300);
      $('detailTable').innerHTML = '<tr><th>ID</th><th>BU</th><th>Theme</th><th>Risk Factor</th><th>Net</th><th>Level</th><th>Description</th></tr>' +
        data.map(r=>`<tr><td>${{r.RiskRecordID}}</td><td>${{r.Department}}</td><td>${{r.FPLTop10Theme}}</td><td>${{r.RiskFactorL2}}</td><td>${{fmt(r.BUNetScore)}}</td><td>${{levelPill(r.BUNetLevel)}}</td><td>${{r.RiskDescription || ''}}</td></tr>`).join('');
    }}
    render();
  </script>
</body>
</html>"""
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(html, encoding="utf-8")


def main() -> None:
    records = read_csv(DEFAULT_INPUT)
    issues = read_csv(DEFAULT_ISSUES)
    if not records:
        raise SystemExit(f"No records found. Run risk_register_automation.py first or check {DEFAULT_INPUT}")
    data = build_seed_data(records, issues)
    write_dashboard(data, DEFAULT_OUTPUT)
    print(json.dumps({
        "dashboard": str(DEFAULT_OUTPUT),
        "records": len(records),
        "issues": len(issues),
        "departments": len(data["departments"]),
        "themes": len(data["themes"]),
    }, indent=2))


if __name__ == "__main__":
    main()
