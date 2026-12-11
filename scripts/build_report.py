"""Generate the public case report from the fixed FPT analysis outputs."""

import csv
import json
from datetime import date
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

from reportlab.graphics.shapes import Drawing, Line, Rect, String
from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "reports" / "FPT_project_report.pdf"
REPO = "https://github.com/quanhhg/fpt_rev"
MARGIN = 49
WIDTH = A4[0] - 2 * MARGIN - 12  # Account for the frame's default padding.

INK = colors.HexColor("#14293A")
MUTED = colors.HexColor("#465A66")
TEAL = colors.HexColor("#0B6C67")
RUST = colors.HexColor("#A23B2A")
RULE = colors.HexColor("#D2DEE4")
TINT = colors.HexColor("#EFF5F6")
WHITE = colors.white

STYLES = {
    "kicker": ParagraphStyle("Kicker", fontName="Helvetica-Bold", fontSize=9, leading=12,
                             textColor=TEAL, spaceAfter=9),
    "title": ParagraphStyle("Title", fontName="Helvetica-Bold", fontSize=32, leading=35,
                            textColor=INK, spaceAfter=13),
    "head": ParagraphStyle("Heading", fontName="Helvetica-Bold", fontSize=25, leading=28,
                           textColor=INK, spaceAfter=11),
    "dek": ParagraphStyle("Deck", fontName="Helvetica", fontSize=12, leading=17,
                          textColor=MUTED, spaceAfter=16),
    "sub": ParagraphStyle("Subhead", fontName="Helvetica-Bold", fontSize=13, leading=16,
                          textColor=INK, spaceBefore=12, spaceAfter=6),
    "body": ParagraphStyle("Body", fontName="Helvetica", fontSize=10.5, leading=15,
                           textColor=INK, spaceAfter=9),
    "small": ParagraphStyle("Small", fontName="Helvetica", fontSize=9.2, leading=12.5,
                            textColor=MUTED, spaceAfter=8),
    "cell": ParagraphStyle("Cell", fontName="Helvetica", fontSize=9.4, leading=13,
                           textColor=INK),
    "number": ParagraphStyle("Number", fontName="Helvetica", fontSize=9.4, leading=13,
                             textColor=INK, alignment=TA_RIGHT),
    "colhead": ParagraphStyle("Column heading", fontName="Helvetica-Bold", fontSize=9,
                              leading=12, textColor=WHITE),
    "colnum": ParagraphStyle("Numeric column", fontName="Helvetica-Bold", fontSize=9,
                             leading=12, textColor=WHITE, alignment=TA_RIGHT),
    "stat": ParagraphStyle("Indicator value", fontName="Helvetica-Bold", fontSize=21,
                           leading=23, textColor=TEAL, spaceAfter=4),
}


def link(label, url):
    return f'<a href={quoteattr(url)} color="#0B6C67"><u>{escape(label)}</u></a>'


def matrix(headers, rows, widths, numeric_columns=()):
    def cells(values, text_style, number_style):
        return [Paragraph(text, STYLES[number_style if i in numeric_columns else text_style])
                for i, text in enumerate(values)]

    grid = Table(
        [cells(headers, "colhead", "colnum")]
        + [cells(row, "cell", "number") for row in rows],
        colWidths=[WIDTH * fraction for fraction in widths],
        repeatRows=1,
    )
    grid.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), INK),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [TINT, WHITE]),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 9),
        ("RIGHTPADDING", (0, 0), (-1, -1), 9),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ("LINEBELOW", (0, 0), (-1, -1), 0.45, RULE),
    ]))
    return grid


def indicators(items):
    table = Table(
        [[(Paragraph(value, STYLES["stat"]), Paragraph(label, STYLES["cell"]))
          for value, label in items]],
        colWidths=[WIDTH / len(items)] * len(items),
    )
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), TINT),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 11),
        ("RIGHTPADDING", (0, 0), (-1, -1), 11),
        ("TOPPADDING", (0, 0), (-1, -1), 11),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 11),
        ("LINEAFTER", (0, 0), (-2, -1), 1, WHITE),
    ]))
    return table


def quarterly_change_chart(changes):
    """Vector bars showing how each quarter contributed to the annual change."""
    chart = Drawing(WIDTH, 150)
    plot_left, plot_right = 56, WIDTH - 50
    lower = min(0, min(changes)) * 1.12
    upper = max(0, max(changes)) * 1.05

    def x(value):
        return plot_left + (plot_right - plot_left) * (value - lower) / (upper - lower)

    zero = x(0)
    chart.add(Line(zero, 25, zero, 133, strokeColor=RULE, strokeWidth=1))
    for quarter, value in enumerate(changes, start=1):
        y = 116 - (quarter - 1) * 29
        end = x(value)
        fill = RUST if value < 0 else TEAL
        chart.add(String(1, y - 4, f"Q{quarter}", fontName="Helvetica-Bold",
                         fontSize=10, fillColor=INK))
        chart.add(Rect(min(zero, end), y - 7, abs(end - zero), 14,
                       fillColor=fill, strokeColor=None))
        if value < 0:
            chart.add(String(end + 5, y - 3.5, f"{value:+,.0f}", fontSize=9.6,
                             fontName="Helvetica-Bold", fillColor=WHITE))
        else:
            chart.add(String(end + 6, y - 3.5, f"{value:+,.0f}", fontSize=9.6,
                             fontName="Helvetica-Bold", fillColor=fill))
    chart.add(String(zero, 12, "0", fontSize=9, textAnchor="middle", fillColor=MUTED))
    return chart


def page_frame(canvas, doc):
    page_width, page_height = A4
    canvas.setStrokeColor(TEAL)
    canvas.setLineWidth(2.5)
    canvas.line(doc.leftMargin, page_height - 33, page_width - doc.rightMargin, page_height - 33)
    canvas.setStrokeColor(RULE)
    canvas.setLineWidth(0.55)
    canvas.line(doc.leftMargin, 42, page_width - doc.rightMargin, 42)
    canvas.setFillColor(MUTED)
    canvas.setFont("Helvetica", 9)
    canvas.drawString(doc.leftMargin, 27, "FPT Domestic IT Services  /  2025 case study")
    canvas.drawRightString(page_width - doc.rightMargin, 27, str(doc.page))


def build():
    results = json.loads((ROOT / "reports" / "analysis.json").read_text())
    headline, metrics, qa = results["headline"], results["metrics"], results["qa"]
    with (ROOT / "data" / "processed" / "quarterly.csv").open(newline="") as file:
        quarters = {(int(row["year"]), int(row["quarter"])): row for row in csv.DictReader(file)}
    with (ROOT / "data" / "raw" / "sources.csv").open(newline="") as file:
        source_count = sum(1 for _ in csv.DictReader(file))

    story = []

    def p(text, style="body"):
        story.append(Paragraph(text, STYLES[style]))

    def section(kicker, title, intro):
        p(kicker, "kicker")
        p(title, "head")
        p(intro, "dek")

    def table(headers, rows, widths, numeric_columns=()):
        story.append(matrix(headers, rows, widths, numeric_columns))
        story.append(Spacer(1, 10))

    def qvalue(year, quarter, metric):
        return float(quarters[year, quarter][metric])

    def period_total(year, quarter_ids, metric="domestic_revenue"):
        return sum(qvalue(year, quarter, metric) for quarter in quarter_ids)

    baseline_mae = metrics["baseline"]["mae_vnd_bn"]
    chosen_mae = metrics["selected"]["mae_vnd_bn"]
    forecast_gain_pct = 100 * (baseline_mae - chosen_mae) / baseline_mae
    group_growth_pct = 100 * (period_total(2025, (1, 2), "group_revenue")
                              / period_total(2024, (1, 2), "group_revenue") - 1)
    h1_old = headline["h1_2024_revenue"]
    h1_new = headline["h1_2025_revenue"]
    q2_new = qvalue(2025, 2, "domestic_revenue")
    fy_2025_revenue = period_total(2025, (1, 2, 3, 4))
    changes = [headline[f"q{quarter}_change_vnd_bn"] for quarter in range(1, 5)]

    p("FPT CORPORATION  /  DOMESTIC IT SERVICES", "kicker")
    p("FPT Domestic IT's 2025 revenue dip and recovery", "title")
    p("A public-data case study of the first-half decline, the year-end rebound, "
      "and the evidence management would need to decide where to intervene.", "dek")
    story.append(indicators([
        (f'{headline["h1_yoy_pct"]:+.2f}%', "H1 Domestic IT revenue year over year"),
        (f'{headline["q4_share_h2_increase_pct"]:.1f}%', "Share of the H2 revenue increase from Q4"),
        (f'{headline["fy_2025_margin_pct"]:.2f}%', "FY2025 profit-before-tax margin on the original release basis"),
    ]))
    story.append(Spacer(1, 7))
    p("Executive summary", "sub")
    p(f"Domestic IT revenue fell <b>VND {h1_old - h1_new:,.0f}bn</b>, from "
      f"VND {h1_old:,.0f}bn to {h1_new:,.0f}bn, in H1 2025. "
      f"Q2 fell <b>VND {abs(changes[1]):,.0f}bn</b> from a year earlier, "
      f"more than offsetting Q1's VND {changes[0]:,.0f}bn gain. Consolidated FPT "
      f"revenue grew <b>{group_growth_pct:.1f}%</b> in the same half [1].")
    p(f"Domestic IT revenue grew <b>{headline['fy_yoy_pct']:.1f}%</b> for the full "
      f"year, with most of the H2 increase arriving in Q4. Full-year profit "
      f"before tax (PBT) fell on both disclosed reporting bases [2, 3]. "
      f"The July forecast test missed the size of the rebound, especially in Q4.")
    p("Recommended decision", "sub")
    p("Have Domestic IT Finance and Delivery reconcile Q2 project acceptance and "
      "revenue recognition, then check whether bookings and renewals weakened "
      "over the same period. Review project margins and platform costs separately "
      "to explain why profit lagged revenue. Keep a seasonal forecast as the "
      "monitoring benchmark while collecting more evidence.")
    p("Scope and data", "sub")
    p(f"The frozen 2023-2025 dataset contains {qa['raw_rows']} cumulative facts "
      f"from {source_count} registered sources across {qa['quarterly_rows']} quarters. "
      "Figures use rounded original releases unless a later reporting basis is "
      "stated. Monetary figures are in billions of Vietnamese dong (VND bn). [5]", "small")

    story.append(PageBreak())
    section("REVENUE AND PROFITABILITY", "Q2 drove the dip. Q4 drove the recovery.",
            "Quarterly comparisons use the same calendar quarter a year earlier.")
    p("Figure 1. Domestic IT revenue change by quarter, 2025 vs 2024 (VND bn)", "sub")
    story.append(quarterly_change_chart(changes))
    p("Amounts in the chart and table are VND bn. Calculations use the original disclosures [5].", "small")
    periods = [
        ("Q1", (1,)), ("Q2", (2,)), ("H1", (1, 2)),
        ("Q3", (3,)), ("Q4", (4,)), ("H2", (3, 4)),
        ("Full year", (1, 2, 3, 4)),
    ]
    revenue_rows = []
    for label, quarter_ids in periods:
        old = period_total(2024, quarter_ids)
        new = period_total(2025, quarter_ids)
        revenue_rows.append([label, f"{old:,.0f}", f"{new:,.0f}",
                             f"{new - old:+,.0f}", f"{100 * (new / old - 1):+.2f}%"])
    table(["Period", "2024", "2025", "Change", "YoY"], revenue_rows,
          [0.21, 0.18, 0.18, 0.20, 0.23], (1, 2, 3, 4))
    q2_context = 100 * (q2_new / qvalue(2023, 2, "domestic_revenue") - 1)
    p(f"Q2 2025 revenue was {q2_context:.1f}% above Q2 2023. "
      f"The higher Q2 2024 base provides context for the decline. Domestic IT "
      f"reduced H1 group revenue growth by about "
      f"{abs(headline['group_growth_contribution_pp']):.2f} percentage points, "
      f"calculated against prior-year group revenue [1, 5].")
    fy_pbt_2024 = period_total(2024, (1, 2, 3, 4), "domestic_pbt")
    fy_pbt_2025 = period_total(2025, (1, 2, 3, 4), "domestic_pbt")
    p("The sales rebound did not restore full-year margin", "sub")
    p(f"On the original release figures, annual PBT fell from VND "
      f"{fy_pbt_2024:,.0f}bn to {fy_pbt_2025:,.0f}bn and margin fell from "
      f"<b>{headline['fy_2024_margin_pct']:.2f}% to {headline['fy_2025_margin_pct']:.2f}%</b>. "
      f"The later annual report shows VND {headline['annual_report_2025_pbt']:,.0f}bn "
      f"PBT, implying a {headline['annual_report_2025_margin_pct']:.2f}% margin "
      f"on VND {fy_2025_revenue:,.0f}bn of revenue. Both bases show weaker profitability. "
      "The reporting difference still needs reconciliation [2, 3, 5].")
    p(f"The quarterly margins moved differently. Q2 rose from "
      f"{qvalue(2024, 2, 'domestic_margin_pct'):.2f}% to "
      f"{qvalue(2025, 2, 'domestic_margin_pct'):.2f}% year over year, while Q4 fell "
      f"from {qvalue(2024, 4, 'domestic_margin_pct'):.2f}% to "
      f"{qvalue(2025, 4, 'domestic_margin_pct'):.2f}% [5].", "small")

    story.append(PageBreak())
    section("DRIVERS AND STAKEHOLDER IMPACT", "What explains the dip?",
            "The quarterly figures locate the decline. Contract records would "
            "show which projects, products and customers drove it.")
    table(["Question", "What the public evidence supports", "What to check internally"], [
        ["<b>Was Q2 2024 an unusually strong comparison?</b>",
         "VNDIRECT linked the Q2 drop to large ERP and digitization projects in "
         "the prior-year quarter [4]. The disclosure data gives no contract-level attribution.",
         "Compare project size, actual acceptance and recognized revenue across Q2 2024 and Q2 2025."],
        ["<b>Did domestic demand weaken?</b>",
         f"Made-by-FPT H1 revenue rose about {headline['made_h1_yoy_pct']:.1f}% "
         "in the project data [1, 5]. Its coverage has yet to be reconciled to segment revenue. "
         "The available disclosures cannot locate declines by product or customer.",
         "Reconcile service categories, then compare bookings, conversion, "
         "renewals and cancellations for public-sector and enterprise accounts."],
        ["<b>Why was FY profit weaker?</b>",
         "FPT's annual report attributes lower Domestic IT PBT mainly to heavier "
         "investment in core technology and infrastructure, including its Vietnam AI Factory [3].",
         "Reconcile reported PBT, then separate project gross margin, overhead "
         "and platform investment. Test mix and pricing by contract."],
    ], [0.23, 0.43, 0.34])
    p("What it means for investors, customers and output", "sub")
    p("<b>Investors.</b> The FY margin decline is relevant to how much profit "
      "the segment generated per dong of sales. This project measures operating "
      "performance. Estimating a stock-price effect attributable to Domestic IT "
      "would require an event study that accounts for the wider earnings release.")
    p("<b>Customers and output.</b> FPT's annual report identifies public-sector "
      "and enterprise clients, including banks, as contributors to full-year "
      "growth [3]. The inputs do not identify H1 customer churn, service quality "
      "or how many projects were completed. Signed orders measure commercial "
      "activity. Acceptance records measure delivery.")
    p("How to read the two dashboards", "sub")
    p("Use the quarterly revenue and growth panels to locate Q2 and Q4. Compare "
      "the profit-margin and forecast panels to see the financial and planning "
      "implications. The Tableau workbook lets you filter the revenue chart by "
      "year. The PDF exports show the full case.")
    p(f'{link("Tableau Desktop dashboard", REPO + "/blob/main/reports/FPT_dashboard.pdf")} '
      f'&nbsp; | &nbsp; {link("Python dashboard", REPO + "/blob/main/reports/FPT_dashboard_portable.pdf")} '
      f'&nbsp; | &nbsp; {link("Interactive workbook", REPO + "/blob/main/tableau/FPT_revenue.twbx")}', "small")

    story.append(PageBreak())
    section("HISTORICAL FORECAST", "The July forecast missed the Q4 surge",
            "Two holdout quarters show how the forecast behaved in this case.")
    cutoff = date.fromisoformat(metrics["cutoff"])
    p(f"Information was frozen on {cutoff.day} {cutoff:%B %Y}, when FPT released "
      f"H1 revenue [1]. The baseline uses the same quarter's revenue a year "
      f"earlier. The adjusted forecast scales that value using the median of up "
      f"to four recent year-over-year growth rates. Weights on that growth rate "
      f"were compared at {metrics['cv_origins']} earlier rolling forecast dates. "
      f"The selected weight of <b>{metrics['selected_alpha']:.2f}</b> applies half "
      f"the growth adjustment. The July fit used {metrics['training_quarters']} quarters.")
    forecast_rows = [[f"2025 Q{row['quarter']}", f"{row['actual']:,.1f}",
                      f"{row['baseline_forecast']:,.1f}", f"{row['selected_forecast']:,.1f}",
                      f"{row['selected_forecast'] - row['actual']:+,.1f}"]
                     for row in results["forecasts"]]
    table(["Quarter", "Actual", "Seasonal baseline", "Adjusted forecast", "Adjusted error"],
          forecast_rows, [0.17, 0.15, 0.225, 0.225, 0.23], (1, 2, 3, 4))
    p("Table values are VND bn. Error is adjusted forecast minus actual. [5]", "small")
    p(f"The adjusted forecast lowered mean absolute error from <b>VND "
      f"{baseline_mae:,.1f}bn to {chosen_mae:,.1f}bn</b> ({forecast_gain_pct:.2f}%). "
      f"Weighted absolute percentage error moved from {metrics['baseline']['wape_pct']:.2f}% "
      f"to {metrics['selected']['wape_pct']:.2f}%. Both methods projected H2 "
      "revenue close to the prior year's H2, while actual H2 grew "
      f"{headline['h2_yoy_pct']:.1f}% [5].")
    p("Management's first 30 days", "sub")
    table(["Owner and timing", "Action", "Decision rule"], [
        ["<b>Finance and Delivery</b><br/>Weeks 1-2",
         "Reconcile planned and actual acceptance dates, recognized revenue and project value.",
         "If the revenue gap clusters in delayed milestones or a few large prior-year projects, "
         "use a project schedule to monitor revenue timing."],
        ["<b>Commercial</b><br/>Weeks 2-3",
         "Compare bookings, renewals and cancellations by service line and customer segment.",
         "If weakness persists across comparable customers, review conversion and retention in the affected groups."],
        ["<b>Finance</b><br/>By day 30",
         "Split margin changes into project economics, overhead and strategic investment.",
         "Assign owners to the largest cost and mix changes before changing spending or pricing."],
    ], [0.25, 0.36, 0.39])
    p("Use the seasonal benchmark in monthly reporting and track upcoming project "
      "acceptance dates. Test future forecasts before adopting a more complex model. "
      "This retrospective exercise used two holdout quarters and offers limited "
      "evidence of future accuracy.", "small")

    story.append(PageBreak())
    section("METHOD AND SOURCES", "How the analysis was built",
            "Every computed figure in the report can be traced to the frozen source data.")
    table(["Step", "Method and check"], [
        ["<b>1. Validate disclosures</b>",
         f"Check source IDs, dates, units and unique fact keys across {qa['raw_rows']} "
         "observations. Keep missing values blank and record original publication availability."],
        ["<b>2. Rebuild standalone quarters</b>",
         f"Use Q1 as reported. Compute later quarters by subtracting the previous cumulative "
         f"period. Q2 2025 equals H1 revenue of VND {h1_new:,.0f}bn minus Q1 "
         f"revenue of VND {h1_new - q2_new:,.0f}bn, yielding VND {q2_new:,.0f}bn."],
        ["<b>3. Diagnose the change</b>",
         "Compare matching quarters and reconcile quarterly totals to H1 and FY. "
         "Compute PBT margin as PBT divided by revenue and label later revisions separately."],
        ["<b>4. Test and publish</b>",
         "Train on facts available by the July cutoff. Use earlier time-ordered validation, "
         "score the held-out H2 quarters, and rebuild the report and charts from the same outputs."],
    ], [0.32, 0.68])
    p("Source notes", "sub")
    sources = [
        ("[1]", "FPT H1 2025 earnings release", "17 July 2025. Group and Domestic IT "
         "revenue, plus the Made-by-FPT indicator.",
         "https://fpt.com/en/news/fpt-recorded-profit-before-tax-of-vnd-6-166-billion-representing-year-on-year-growth-of-18-5"),
        ("[2]", "FPT FY2025 preliminary earnings release", "26 January 2026. Original "
         "FY2025 Domestic IT revenue and PBT.",
         "https://fpt.com/en/news/fpts-profit-before-tax-of-vnd-13039-billion-representing-yoy-growth-of-178"),
        ("[3]", "FPT 2025 annual report, Domestic IT Services", "Later FY2025 PBT and "
         "management's commentary on customer groups and investment.",
         "https://bctn2025.fpt.com/en/business-performance-analysis/technology-sector/it-services-for-domestic-market/"),
        ("[4]", "VNDIRECT Q2 2025 earnings note", "23 July 2025, page 1. Published "
         "after the forecast cutoff. Provides the analyst's explanation for the Q2 comparison.",
         "https://www.vndirect.com.vn/FPT_Earnings_20250723.pdf"),
        ("[5]", "Project data and reproducible calculations", "Includes the source register, "
         "quarterly derivations and forecast scores.",
         REPO + "#reproduce"),
    ]
    for marker, label, description, url in sources:
        p(f"<b>{marker}</b> {link(label, url)}. {description}", "small")
    p(f'{link("Source register", REPO + "/blob/main/docs/sources.md")} &nbsp; | &nbsp; '
      f'{link("Quarterly data", REPO + "/blob/main/data/processed/quarterly.csv")} &nbsp; | &nbsp; '
      f'{link("Analysis results", REPO + "/blob/main/reports/analysis.json")}', "small")
    p("This is independent analysis of FPT's 2023-2025 disclosures. Rounded "
      "cumulative inputs can introduce small differences when deriving standalone quarters.", "small")

    doc = SimpleDocTemplate(
        str(OUTPUT),
        pagesize=A4,
        leftMargin=MARGIN,
        rightMargin=MARGIN,
        topMargin=49,
        bottomMargin=55,
        title="FPT Domestic IT's 2025 revenue dip and recovery",
        author="fpt_rev",
        subject="FPT Domestic IT Services revenue diagnosis and historical forecast",
        invariant=True,
        allowSplitting=False,
    )
    doc.build(story, onFirstPage=page_frame, onLaterPages=page_frame)
    print(f"Project report saved to {OUTPUT.relative_to(ROOT)}")


if __name__ == "__main__":
    build()
