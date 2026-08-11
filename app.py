"""
FINS 24 — Module 4 Project Investment Analysis Dashboard
McCombs School of Business | Introduction to Financial Analytics

Streamlit reconstruction of the Excel / Jupyter DCF model.
Reconciles to Excel: NPV = $58.13M | IRR ~ 18% | Payback = 3.99 yrs
"""

import base64
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

# ----------------------------------------------------------------------------
# Static assets (all expected in ./static). Everything loads defensively:
# a missing file is skipped rather than raising.
# ----------------------------------------------------------------------------
STATIC = Path(__file__).parent / "static"


def data_uri(filename):
    """Return a base64 data URI for a static image, or None if absent."""
    path = STATIC / filename
    if not path.exists():
        return None
    mime = "image/png" if path.suffix.lower() == ".png" else "image/jpeg"
    encoded = base64.b64encode(path.read_bytes()).decode()
    return f"data:{mime};base64,{encoded}"


# Browser tab icon: static/greenproject.png (fallback to emoji if missing).
try:
    from PIL import Image
    _icon = STATIC / "greenproject.png"
    PAGE_ICON = Image.open(_icon) if _icon.exists() else "📈"
except Exception:
    PAGE_ICON = "📈"

st.set_page_config(page_title="Project Investment Analysis", page_icon=PAGE_ICON, layout="wide")

TITLE_ICON = data_uri("project-eval.png")   # old clipboard icon, beside the title
HERO_IMG = data_uri("greenpapers.jpg")      # slim banner under the header
SIDE_IMG = data_uri("plantpapers.png")      # sidebar masthead

# ----------------------------------------------------------------------------
# Theme — white / black / muted green. Inter for text, Fraunces for the title.
# Green & red are retained only where they signal a go / no-go decision.
# ----------------------------------------------------------------------------
st.markdown(
    """
    <style>
      @import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,500;9..144,600&family=Inter:wght@400;500;600&display=swap');
      :root {
        --ink:    #1c1e1b;   /* near-black text */
        --muted:  #6b7168;   /* muted grey-green for secondary text */
        --green:  #5a7a63;   /* muted sage green accent */
        --green-d:#3f5a48;   /* deeper green */
        --line:   #e6e8e3;   /* hairline borders */
        --paper:  #ffffff;
      }
      /* Typography */
      [data-testid="stAppViewContainer"], [data-testid="stSidebar"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
        color: var(--ink);
      }
      h1, h2, h3 { color: var(--ink); font-weight: 600; }
      h1 { font-family: 'Fraunces', Georgia, serif; letter-spacing: -0.5px; font-weight: 600; }
      /* Narrow, centered page on a clean white ground */
      .stApp { background: var(--paper); }
      .block-container {
        max-width: 960px;
        padding-top: 1.6rem;
        margin-left: auto;
        margin-right: auto;
      }
      [data-testid="stHeader"] { background: transparent; }
      /* Section headers: understated muted-green underline */
      h2, h3 { border-bottom: 1px solid var(--line); padding-bottom: .3rem; }
      h2::after, h3::after {
        content: ""; display: block; width: 44px; height: 2px;
        background: var(--green); margin-top: -1px;
      }
      /* Header block */
      .app-header { display: flex; align-items: center; gap: 16px; margin-bottom: .2rem; }
      .app-header img { width: 60px; height: 60px; border-radius: 10px; }
      .app-header .title { font-family: 'Fraunces', Georgia, serif; font-size: 2.35rem;
        font-weight: 600; line-height: 1.05; letter-spacing: -0.5px; color: var(--ink); }
      .app-sub { color: var(--muted); font-size: .95rem; margin: .1rem 0 1rem; }
      /* Slim hero banner */
      .hero { width: 100%; height: 132px; border-radius: 12px; margin: .2rem 0 1.4rem;
        background-size: cover; background-position: center; border: 1px solid var(--line);
        filter: saturate(0.9); }
      /* Verdict callout (no yellow) */
      .callout {
        background: #f7f9f6; border: 1px solid var(--line);
        border-left: 3px solid var(--green); border-radius: 8px;
        padding: 0.9rem 1.15rem; margin: 0.25rem 0 0.5rem;
        color: var(--ink); font-size: 0.95rem; line-height: 1.55;
      }
      .callout strong { color: var(--green-d); }
      /* Captions & metrics */
      .stCaption, [data-testid="stCaptionContainer"] { color: var(--muted) !important; }
      [data-testid="stMetricValue"] { color: var(--ink); font-weight: 600; }
      [data-testid="stMetricLabel"] { color: var(--green-d); font-weight: 600;
        text-transform: uppercase; letter-spacing: .04em; font-size: .78rem; }
      /* Sidebar masthead image */
      .side-img { width: 100%; border-radius: 10px; margin-bottom: .9rem;
        border: 1px solid var(--line); }
      section[data-testid="stSidebar"] { background: #fbfcfa; border-right: 1px solid var(--line); }
    </style>
    """,
    unsafe_allow_html=True,
)

# ----------------------------------------------------------------------------
# Core financial model (unchanged logic from the notebook)
# ----------------------------------------------------------------------------

def build_pro_forma(term, revenue1, growth, capex, gross_margin,
                    revenue_threshold, extra_opex_pct, opex, nwc_rate, tax_rate):
    years = list(range(term + 1))

    revenue = [0.0] * (term + 1)
    revenue[1] = revenue1
    for year in range(2, term + 1):
        revenue[year] = revenue[year - 1] * (1 + growth)

    cogs = [-r * (1 - gross_margin) for r in revenue]
    gross_profit = [revenue[i] + cogs[i] for i in years]

    operating_expense = [0.0] * (term + 1)
    for year in range(1, term + 1):
        operating_expense[year] = -opex
        if revenue[year] > revenue_threshold:
            operating_expense[year] -= opex * extra_opex_pct

    annual_depreciation = capex / term
    depreciation = [0.0] + [-annual_depreciation] * term
    ebit = [gross_profit[i] + operating_expense[i] + depreciation[i] for i in years]
    taxes = [-ebit[i] * tax_rate for i in years]
    nopat = [ebit[i] + taxes[i] for i in years]

    capex_cf = [-capex] + [0.0] * term
    depreciation_addback = [0.0] + [annual_depreciation] * term

    # Fund NWC one period ahead; release it in the final year (matches Excel).
    revenue_with_exit = revenue + [0.0]
    change_nwc = [
        -nwc_rate * (revenue_with_exit[i + 1] - revenue_with_exit[i]) for i in years
    ]

    fcf = [
        nopat[i] + capex_cf[i] + depreciation_addback[i] + change_nwc[i] for i in years
    ]

    return {
        "years": years, "revenue": revenue, "cogs": cogs, "gross_profit": gross_profit,
        "opex": operating_expense, "depreciation": depreciation, "ebit": ebit,
        "taxes": taxes, "nopat": nopat, "capex": capex_cf,
        "depreciation_addback": depreciation_addback, "change_nwc": change_nwc, "fcf": fcf,
    }


def calc_npv(rate, cashflows):
    return sum(cf / (1 + rate) ** year for year, cf in enumerate(cashflows))


def calc_irr(cashflows, guess=0.10):
    rate = guess
    for _ in range(100):
        npv = calc_npv(rate, cashflows)
        derivative = sum(-year * cf / (1 + rate) ** (year + 1)
                         for year, cf in enumerate(cashflows))
        if derivative == 0:
            break
        new_rate = rate - npv / derivative
        if abs(new_rate - rate) < 1e-10:
            return new_rate
        rate = new_rate
    return rate


def calc_payback(cashflows):
    cumulative = np.cumsum(cashflows)
    for year in range(1, len(cumulative)):
        if cumulative[year] >= 0:
            amount_left_at_start = abs(cumulative[year - 1])
            return (year - 1) + amount_left_at_start / cashflows[year]
    return None


# ----------------------------------------------------------------------------
# Sidebar — assumptions (defaults match the assignment narrative)
# ----------------------------------------------------------------------------

if SIDE_IMG:
    st.sidebar.markdown(f'<img class="side-img" src="{SIDE_IMG}" alt="">', unsafe_allow_html=True)
st.sidebar.header("Project Assumptions")
st.sidebar.caption("All dollar figures in $ millions. Defaults match the case narrative.")

term = st.sidebar.number_input("Project term (years)", 1, 20, 6, step=1)
revenue1 = st.sidebar.number_input("Year 1 revenue", value=1000.0, step=50.0)
growth = st.sidebar.number_input("Annual sales growth", value=0.075, step=0.005, format="%.3f")
capex = st.sidebar.number_input("Initial CapEx", value=750.0, step=50.0)
gross_margin = st.sidebar.number_input("Gross margin", value=0.40, step=0.01, format="%.2f")

st.sidebar.markdown("---")
revenue_threshold = st.sidebar.number_input("Revenue threshold for extra OPEX", value=1250.0, step=50.0)
extra_opex_pct = st.sidebar.number_input("Extra OPEX (% of base OPEX)", value=0.10, step=0.01, format="%.2f")
opex = st.sidebar.number_input("Base annual OPEX", value=200.0, step=25.0)

st.sidebar.markdown("---")
nwc_rate = st.sidebar.number_input("NWC as % of sales", value=0.10, step=0.01, format="%.2f")
tax_rate = st.sidebar.number_input("Corporate tax rate", value=0.21, step=0.01, format="%.2f")
wacc = st.sidebar.number_input("WACC (discount rate)", value=0.155, step=0.005, format="%.3f")
payback_target = st.sidebar.number_input("Max acceptable payback (years)", value=3.0, step=0.5)

# ----------------------------------------------------------------------------
# Compute
# ----------------------------------------------------------------------------

pf = build_pro_forma(term, revenue1, growth, capex, gross_margin,
                     revenue_threshold, extra_opex_pct, opex, nwc_rate, tax_rate)

npv = calc_npv(wacc, pf["fcf"])
irr = calc_irr(pf["fcf"])
payback = calc_payback(pf["fcf"])

npv_go = npv > 0
irr_go = irr >= wacc
pb_go = payback is not None and payback < payback_target

# ----------------------------------------------------------------------------
# Header + headline metrics
# ----------------------------------------------------------------------------

_icon_html = f'<img src="{TITLE_ICON}" alt="">' if TITLE_ICON else ""
st.markdown(
    f'<div class="app-header">{_icon_html}'
    f'<div class="title">Project Investment Analysis</div></div>'
    '<div class="app-sub">FINS&nbsp;24 — Module&nbsp;4 · DCF evaluation of a 6-year project · '
    'figures in $ millions</div>',
    unsafe_allow_html=True,
)
if HERO_IMG:
    st.markdown(f'<div class="hero" style="background-image:url({HERO_IMG})"></div>',
                unsafe_allow_html=True)

c1, c2, c3 = st.columns(3)

with c1:
    st.metric("Net Present Value", f"${npv:,.2f}M")
    if npv_go:
        st.success("GO — creates value")
    else:
        st.error("NO-GO — destroys value")

with c2:
    st.metric("Internal Rate of Return", f"{irr:.2%}")
    if irr_go:
        st.success(f"GO — clears {wacc:.1%} WACC")
    else:
        st.error(f"NO-GO — below {wacc:.1%} WACC")

with c3:
    pb_txt = f"{payback:.2f} yrs" if payback is not None else "None"
    st.metric("Payback Period", pb_txt)
    if pb_go:
        st.success(f"GO — under {payback_target:.0f} yrs")
    else:
        st.error(f"NO-GO — over {payback_target:.0f} yrs")

# Overall verdict — themed callout (no yellow)
votes = sum([npv_go, irr_go, pb_go])
if votes == 3:
    verdict = "<strong>Overall:</strong> all three metrics say GO."
elif votes == 0:
    verdict = "<strong>Overall:</strong> all three metrics say NO-GO."
else:
    verdict = (
        f"<strong>Overall — metrics conflict ({votes}/3 GO).</strong> NPV and IRR "
        "(value-based measures) favor the project, but payback exceeds the target. "
        "Because NPV and IRR account for the full 6-year cash flow stream and the time "
        "value of money — while payback ignores everything after recovery and, undiscounted, "
        "the time value — a <strong>GO</strong> decision is the more defensible one."
    )
st.markdown(f'<div class="callout">{verdict}</div>', unsafe_allow_html=True)

# ----------------------------------------------------------------------------
# Pro forma table
# ----------------------------------------------------------------------------

st.subheader("Pro Forma Cash Flows")

rows = [
    ("Revenue", "revenue"), ("COGS", "cogs"), ("Gross Profit", "gross_profit"),
    ("OPEX", "opex"), ("Depreciation", "depreciation"), ("EBIT", "ebit"),
    ("Taxes", "taxes"), ("NOPAT", "nopat"), ("CapEx", "capex"),
    ("Depreciation Addback", "depreciation_addback"), ("Change in NWC", "change_nwc"),
    ("Free Cash Flow", "fcf"),
]
proforma_df = pd.DataFrame(
    {label: pf[key] for label, key in rows},
    index=[f"Year {y}" for y in pf["years"]],
).T
st.dataframe(
    proforma_df.style.format("{:,.2f}").apply(
        lambda r: ["font-weight: bold" if r.name in ("EBIT", "NOPAT", "Free Cash Flow") else "" for _ in r],
        axis=1,
    ),
    use_container_width=True,
)

# ----------------------------------------------------------------------------
# Charts
# ----------------------------------------------------------------------------

col_a, col_b = st.columns(2)

with col_a:
    st.markdown("**Free Cash Flow by Year**")
    st.bar_chart(pd.DataFrame({"FCF": pf["fcf"]}, index=[f"Yr {y}" for y in pf["years"]]))

with col_b:
    st.markdown("**Cumulative (undiscounted) Cash Flow**")
    cum = np.cumsum(pf["fcf"])
    st.line_chart(pd.DataFrame({"Cumulative CF": cum}, index=[f"Yr {y}" for y in pf["years"]]))

# Discounted cash flow detail
st.markdown("**Discounted Cash Flow detail**")
dcf = [cf / (1 + wacc) ** y for y, cf in enumerate(pf["fcf"])]
dcf_df = pd.DataFrame(
    {"Free Cash Flow": pf["fcf"], "Discounted CF": dcf},
    index=[f"Year {y}" for y in pf["years"]],
).T
st.dataframe(dcf_df.style.format("{:,.2f}"), use_container_width=True)
st.caption(f"Sum of discounted cash flows = NPV = ${sum(dcf):,.2f}M")

# ----------------------------------------------------------------------------
# Question 2 — Two-way sensitivity table (NPV vs. sales & growth)
# ----------------------------------------------------------------------------

st.subheader("Two-Way Sensitivity: NPV vs. Initial Sales & Growth Rate")
st.caption("How NPV ($M) responds to a combination of Year-1 revenue (rows) and sales growth (columns).")

sc1, sc2 = st.columns(2)
with sc1:
    rev_lo, rev_hi = st.slider("Year-1 revenue range", 500, 1600, (800, 1200), step=50)
    rev_steps = st.select_slider("Revenue rows", options=[5, 7, 9, 11], value=9)
with sc2:
    g_lo, g_hi = st.slider("Growth range (%)", 0.0, 20.0, (2.5, 12.5), step=0.5)
    g_steps = st.select_slider("Growth columns", options=[5, 7, 9, 11], value=9)

rev_values = np.linspace(rev_lo, rev_hi, rev_steps)
growth_values = np.linspace(g_lo / 100, g_hi / 100, g_steps)

matrix = []
for r in rev_values:
    row = []
    for g in growth_values:
        pf_s = build_pro_forma(term, r, g, capex, gross_margin, revenue_threshold,
                               extra_opex_pct, opex, nwc_rate, tax_rate)
        row.append(calc_npv(wacc, pf_s["fcf"]))
    matrix.append(row)

sens_df = pd.DataFrame(
    matrix,
    index=[f"${r:,.0f}" for r in rev_values],
    columns=[f"{g:.1%}" for g in growth_values],
)
sens_df.index.name = "Yr-1 Rev \\ Growth"

st.dataframe(
    sens_df.style.format("{:,.1f}")
    .background_gradient(cmap="RdYlGn", axis=None)
    .apply(lambda _: ["color: black"] * len(sens_df.columns), axis=1),
    use_container_width=True,
)
st.caption("Green = positive NPV (GO), red = negative NPV (NO-GO). Base case: $1,000 revenue @ 7.5% growth.")

# ----------------------------------------------------------------------------
# Reconciliation footnote
# ----------------------------------------------------------------------------

with st.expander("Excel reconciliation & model notes"):
    st.markdown(
        """
- **Base-case results** reconcile to the Excel model: **NPV = $58.13M**, **IRR ≈ 18%**, **Payback = 3.99 yrs**.
- **NWC treatment:** working capital is funded one period ahead (Year 0 NWC = 10% × Year-1 revenue) and
  the full balance is released in the final year — matching the Excel `Change in NWC` and `NWC Recovery` rows.
- **Depreciation:** straight-line, $750M ÷ 6 = $125M/yr; the after-tax expense is added back to reach cash flow.
- **Additional OPEX:** triggered only in years where revenue exceeds the $1,250M threshold (Years 5–6 in the base case).
- **IRR** is solved with Newton-Raphson; **payback** interpolates within the recovery year.
        """
    )