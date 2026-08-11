"""
FINS 24 — Module 4 Project Investment Analysis Dashboard
McCombs School of Business | Introduction to Financial Analytics

Two-view "flip" dashboard (dark theme):
  • INPUT view   — plant banner + a neat, no-scroll grid of assumptions
  • RESULTS view — metrics, pro forma, green charts, and sensitivity table

Reconciles to Excel: NPV = $58.13M | IRR ~ 18% | Payback = 3.99 yrs
"""

import base64
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

# ----------------------------------------------------------------------------
# Static assets (all expected in ./static). Missing files are skipped.
# ----------------------------------------------------------------------------
STATIC = Path(__file__).parent / "static"
GREEN = "#5a7a63"   # single accent used for charts and highlights


def data_uri(filename):
    path = STATIC / filename
    if not path.exists():
        return None
    mime = "image/png" if path.suffix.lower() == ".png" else "image/jpeg"
    return f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode()


try:
    from PIL import Image
    _icon = STATIC / "greenproject.png"
    PAGE_ICON = Image.open(_icon) if _icon.exists() else "📈"
except Exception:
    PAGE_ICON = "📈"

st.set_page_config(page_title="Project Investment Analysis", page_icon=PAGE_ICON, layout="wide")

TITLE_ICON = data_uri("project-eval.png")   # clipboard icon, beside the title
HERO_IMG = data_uri("greenpapers.jpg")      # banner on the results view
PLANT_IMG = data_uri("plantpapers.png")     # banner on the input view

# ----------------------------------------------------------------------------
# Light theme styling (base light theme is set in .streamlit/config.toml)
# ----------------------------------------------------------------------------
st.markdown(
    """
    <style>
      @import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,500;9..144,600&family=Inter:wght@400;500;600&display=swap');
      :root {
        --ink:#1c1e1b; --muted:#6b7168; --green:#5a7a63; --green-lt:#3f5a48;
        --line:#e6e8e3; --panel:#f7f9f6;
      }
      [data-testid="stAppViewContainer"], [data-testid="stSidebar"] {
        font-family:'Inter',-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;
      }
      .stApp { background:#ffffff; }
      [data-testid="stHeader"] { background:transparent; }
      .block-container { max-width:960px; padding-top:1.4rem; margin:auto; }

      /* Header */
      .app-header { display:flex; align-items:center; gap:15px; margin:.1rem 0 .1rem; }
      .app-header img { width:56px; height:56px; border-radius:10px; }
      .app-header .title { font-family:'Fraunces',Georgia,serif; font-size:2.3rem;
        font-weight:600; line-height:1.05; letter-spacing:-.5px; color:var(--ink); }
      .app-sub { color:var(--muted); font-size:.95rem; margin:.1rem 0 1.1rem; }

      /* Banners */
      .banner { width:100%; border-radius:14px; background-size:cover;
        background-position:center; border:1px solid var(--line); }
      .banner.plant { height:150px; margin-bottom:1.1rem; }
      .banner.hero  { height:120px; margin:.2rem 0 1.3rem; filter:saturate(.9); }

      /* Section label */
      .section-label { font-family:'Fraunces',Georgia,serif; font-size:1.35rem;
        font-weight:600; color:var(--ink); border-bottom:1px solid var(--line);
        padding-bottom:.3rem; margin:.4rem 0 .2rem; }
      .section-label::after { content:""; display:block; width:44px; height:2px;
        background:var(--green); margin-top:-1px; }
      h2, h3 { color:var(--ink); font-weight:600; border-bottom:1px solid var(--line);
        padding-bottom:.3rem; }
      h2::after, h3::after { content:""; display:block; width:44px; height:2px;
        background:var(--green); margin-top:-1px; }

      /* Verdict callout */
      .callout { background:var(--panel); border:1px solid var(--line);
        border-left:3px solid var(--green); border-radius:8px;
        padding:.9rem 1.15rem; margin:.25rem 0 .5rem; color:var(--ink);
        font-size:.95rem; line-height:1.55; }
      .callout strong { color:var(--green-lt); }

      /* Metrics */
      [data-testid="stMetricValue"] { color:var(--ink); font-weight:600; }
      [data-testid="stMetricLabel"] { color:var(--green-lt); font-weight:600;
        text-transform:uppercase; letter-spacing:.04em; font-size:.78rem; }
      .stCaption, [data-testid="stCaptionContainer"] { color:var(--muted) !important; }

      /* Tabs — the "flip" control */
      [data-testid="stTabs"] [role="tablist"] { gap:.25rem; border-bottom:1px solid var(--line); }
      [data-testid="stTabs"] [role="tab"] {
        font-family:'Inter',sans-serif; font-weight:600; font-size:1rem;
        color:var(--muted); padding:.4rem .9rem; }
      [data-testid="stTabs"] [role="tab"][aria-selected="true"] { color:var(--green-lt); }
      [data-testid="stTabs"] [data-baseweb="tab-highlight"],
      [data-testid="stTabs"] [role="tab"][aria-selected="true"] [data-baseweb="tab-border"] {
        background:var(--green) !important; }
      /* Gentle fade so switching faces feels smooth, not glitchy */
      [data-testid="stTabs"] [role="tabpanel"] { animation:fadeIn .28s ease; }
      @keyframes fadeIn { from { opacity:0; transform:translateY(4px); } to { opacity:1; transform:none; } }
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
# State: default assumptions (persist across reruns so tab switches keep values)
# ----------------------------------------------------------------------------

DEFAULTS = {
    "term": 6, "revenue1": 1000.0, "growth": 0.075, "capex": 750.0,
    "gross_margin": 0.40, "opex": 200.0, "revenue_threshold": 1250.0,
    "extra_opex_pct": 0.10, "nwc_rate": 0.10, "tax_rate": 0.21,
    "wacc": 0.155, "payback_target": 3.0,
}
for _k, _v in DEFAULTS.items():
    st.session_state.setdefault(_k, _v)


def header(icon=True):
    ico = f'<img src="{TITLE_ICON}" alt="">' if (TITLE_ICON and icon) else ""
    st.markdown(
        f'<div class="app-header">{ico}'
        f'<div class="title">Project Investment Analysis</div></div>'
        '<div class="app-sub">FINS&nbsp;24 \u2014 Module&nbsp;4 \u00b7 DCF evaluation of a '
        '6-year project \u00b7 figures in $ millions</div>',
        unsafe_allow_html=True,
    )


# ----------------------------------------------------------------------------
# Title (always visible) + the two tabs act as the "flip" between screens
# ----------------------------------------------------------------------------

header(icon=True)
tab_inputs, tab_results = st.tabs(["\u2460\u2002 Inputs", "\u2461\u2002 Results"])

# ---- INPUTS TAB ------------------------------------------------------------
with tab_inputs:
    if PLANT_IMG:
        st.markdown(f'<div class="banner plant" style="background-image:url({PLANT_IMG})"></div>',
                    unsafe_allow_html=True)
    st.markdown('<div class="section-label">Project Assumptions</div>', unsafe_allow_html=True)
    st.caption("All dollar figures in $ millions. Edit here, then open the Results tab.")

    c1, c2, c3 = st.columns(3, gap="large")
    with c1:
        st.number_input("Project term (years)", min_value=1, max_value=30, step=1, key="term")
        st.number_input("Year 1 revenue", min_value=0.0, step=50.0, key="revenue1")
        st.number_input("Annual sales growth", min_value=-1.0, max_value=1.0,
                        step=0.005, format="%.3f", key="growth")
        st.number_input("Initial CapEx", min_value=0.0, step=50.0, key="capex")
    with c2:
        st.number_input("Gross margin", min_value=0.0, max_value=1.0,
                        step=0.01, format="%.2f", key="gross_margin")
        st.number_input("Base annual OPEX", min_value=0.0, step=25.0, key="opex")
        st.number_input("Revenue threshold (extra OPEX)", min_value=0.0, step=50.0,
                        key="revenue_threshold")
        st.number_input("Extra OPEX (% of base)", min_value=0.0, max_value=1.0,
                        step=0.01, format="%.2f", key="extra_opex_pct")
    with c3:
        st.number_input("NWC as % of sales", min_value=0.0, max_value=1.0,
                        step=0.01, format="%.2f", key="nwc_rate")
        st.number_input("Corporate tax rate", min_value=0.0, max_value=1.0,
                        step=0.01, format="%.2f", key="tax_rate")
        st.number_input("WACC (discount rate)", min_value=0.0, max_value=1.0,
                        step=0.005, format="%.3f", key="wacc")
        st.number_input("Max acceptable payback (yrs)", min_value=0.0, step=0.5,
                        key="payback_target")

# ---- RESULTS TAB -----------------------------------------------------------
with tab_results:
    if HERO_IMG:
        st.markdown(f'<div class="banner hero" style="background-image:url({HERO_IMG})"></div>',
                    unsafe_allow_html=True)

    term = int(st.session_state.term)
    revenue1 = st.session_state.revenue1
    growth = st.session_state.growth
    capex = st.session_state.capex
    gross_margin = st.session_state.gross_margin
    opex = st.session_state.opex
    revenue_threshold = st.session_state.revenue_threshold
    extra_opex_pct = st.session_state.extra_opex_pct
    nwc_rate = st.session_state.nwc_rate
    tax_rate = st.session_state.tax_rate
    wacc = st.session_state.wacc
    payback_target = st.session_state.payback_target

    pf = build_pro_forma(term, revenue1, growth, capex, gross_margin,
                         revenue_threshold, extra_opex_pct, opex, nwc_rate, tax_rate)
    npv = calc_npv(wacc, pf["fcf"])
    irr = calc_irr(pf["fcf"])
    payback = calc_payback(pf["fcf"])
    npv_go = npv > 0
    irr_go = irr >= wacc
    pb_go = payback is not None and payback < payback_target

    c1, c2, c3 = st.columns(3)
    with c1:
        st.metric("Net Present Value", f"${npv:,.2f}M")
        if npv_go:
            st.success("GO \u2014 creates value")
        else:
            st.error("NO-GO \u2014 destroys value")
    with c2:
        st.metric("Internal Rate of Return", f"{irr:.2%}")
        if irr_go:
            st.success(f"GO \u2014 clears {wacc:.1%} WACC")
        else:
            st.error(f"NO-GO \u2014 below {wacc:.1%} WACC")
    with c3:
        pb_txt = f"{payback:.2f} yrs" if payback is not None else "None"
        st.metric("Payback Period", pb_txt)
        if pb_go:
            st.success(f"GO \u2014 under {payback_target:.0f} yrs")
        else:
            st.error(f"NO-GO \u2014 over {payback_target:.0f} yrs")

    votes = sum([npv_go, irr_go, pb_go])
    if votes == 3:
        verdict = "<strong>Overall:</strong> all three metrics say GO."
    elif votes == 0:
        verdict = "<strong>Overall:</strong> all three metrics say NO-GO."
    else:
        verdict = (
            f"<strong>Overall \u2014 metrics conflict ({votes}/3 GO).</strong> NPV and IRR "
            "(value-based measures) favor the project, but payback exceeds the target. "
            "Because NPV and IRR account for the full 6-year cash flow stream and the time "
            "value of money \u2014 while payback ignores everything after recovery and, undiscounted, "
            "the time value \u2014 a <strong>GO</strong> decision is the more defensible one."
        )
    st.markdown(f'<div class="callout">{verdict}</div>', unsafe_allow_html=True)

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

    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown("**Free Cash Flow by Year**")
        st.bar_chart(
            pd.DataFrame({"FCF": pf["fcf"]}, index=[f"Yr {y}" for y in pf["years"]]),
            color=GREEN,
        )
    with col_b:
        st.markdown("**Cumulative (undiscounted) Cash Flow**")
        cum = np.cumsum(pf["fcf"])
        st.line_chart(
            pd.DataFrame({"Cumulative CF": cum}, index=[f"Yr {y}" for y in pf["years"]]),
            color=GREEN,
        )

    st.markdown("**Discounted Cash Flow detail**")
    dcf = [cf / (1 + wacc) ** y for y, cf in enumerate(pf["fcf"])]
    dcf_df = pd.DataFrame(
        {"Free Cash Flow": pf["fcf"], "Discounted CF": dcf},
        index=[f"Year {y}" for y in pf["years"]],
    ).T
    st.dataframe(dcf_df.style.format("{:,.2f}"), use_container_width=True)
    st.caption(f"Sum of discounted cash flows = NPV = ${sum(dcf):,.2f}M")

    st.subheader("Two-Way Sensitivity: NPV vs. Initial Sales & Growth Rate")
    st.caption("How NPV ($M) responds to Year-1 revenue (rows) and sales growth (columns).")
    sc1, sc2 = st.columns(2)
    with sc1:
        rev_lo, rev_hi = st.slider("Year-1 revenue range", 500, 1600, (800, 1200), step=50)
        rev_steps = st.select_slider("Revenue rows", options=[5, 7, 9, 11], value=9)
    with sc2:
        g_lo, g_hi = st.slider("Growth range (%)", 0.0, 20.0, (2.5, 12.5), step=0.5)
        g_steps = st.select_slider("Growth columns", options=[5, 7, 9, 11], value=9)

    rev_values = np.linspace(rev_lo, rev_hi, rev_steps)
    growth_values = np.linspace(g_lo / 100, g_hi / 100, g_steps)
    matrix = [
        [calc_npv(wacc, build_pro_forma(term, r, g, capex, gross_margin, revenue_threshold,
                                        extra_opex_pct, opex, nwc_rate, tax_rate)["fcf"])
         for g in growth_values]
        for r in rev_values
    ]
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
    st.caption("Green = positive NPV (GO), red = negative NPV (NO-GO). Base case: $1,000 @ 7.5%.")

    with st.expander("Excel reconciliation & model notes"):
        st.markdown(
            """
- **Base-case results** reconcile to Excel: **NPV = $58.13M**, **IRR \u2248 18%**, **Payback = 3.99 yrs**.
- **NWC treatment:** funded one period ahead (Year 0 NWC = 10% \u00d7 Year-1 revenue) and fully released in the final year.
- **Depreciation:** straight-line, $750M \u00f7 6 = $125M/yr; added back after tax to reach cash flow.
- **Additional OPEX:** triggered only when revenue exceeds the $1,250M threshold (Years 5\u20136 in the base case).
- **IRR** via Newton-Raphson; **payback** interpolates within the recovery year.
            """
        )