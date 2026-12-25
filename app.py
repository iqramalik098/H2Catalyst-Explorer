from pathlib import Path
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="H2Catalyst Explorer", page_icon="⚗️", layout="wide")
URL = "https://raw.githubusercontent.com/sgorsse/HER-alloy-catalysts-dataset-GPR/main/data/"
ELEMENTS = "Ag Al Au Co Cr Cu Fe Ir Mg Mn Mo Ni Pd Pt Rh Ru W Zn".split()
PRECIOUS = "Ag Au Ir Pd Pt Rh Ru".split()
CONTEXT = ["electrolyte", "reference_electrode", "converted_to_RHE", "iR_compensation", "tafel_ir_corrected"]
TAFEL = "tafel_slope"
COLORS = {"Acidic": "#F2A65A", "Alkaline": "#5FD3E6", "Neutral": "#B8E986"}

st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;700&display=swap');
h1,h2,h3,[data-testid="stMetricValue"]{font-family:'Space Grotesk',sans-serif}
.hero{position:relative;overflow:hidden;padding:2.6rem 2rem;border-radius:22px;margin-bottom:1.2rem;
 background:linear-gradient(160deg,#17506b,#0f2f45 65%,#3a2a2a)}
.hero h1{font-size:clamp(2rem,5vw,3.6rem);margin:0;color:#fff}
.hero p{max-width:36rem;font-size:1.1rem;color:#cfe8ee}
.hero i{position:absolute;bottom:-40px;border-radius:50%;border:2px solid #5FD3E6;opacity:.5;animation:rise 7s linear infinite}
@keyframes rise{to{transform:translateY(-320px);opacity:0}}
@media (prefers-reduced-motion:reduce){.hero i{animation:none;bottom:30px}}
[data-testid="stMetric"]{background:#123449;border-top:3px solid #E08A4B;border-radius:8px;padding:.8rem 1rem}
.tiles{display:grid;grid-template-columns:repeat(auto-fill,minmax(88px,1fr));gap:8px}
.tile{border:1px solid #5FD3E655;border-radius:8px;padding:.5rem;text-align:center}
.tile b{font:700 1.6rem 'Space Grotesk',sans-serif;display:block}
</style>""", unsafe_allow_html=True)

bubbles = "".join(f'<i style="left:{x}%;width:{s}px;height:{s}px;animation-delay:{d}s"></i>'
                  for x, s, d in [(58,18,0),(66,34,2),(73,12,4),(80,48,1),(88,22,3),(94,30,5)])
st.markdown(f'<div class="hero">{bubbles}<h1>H₂Catalyst Explorer</h1>'
            '<p>Find hydrogen-evolution alloy catalysts, then check whether their numbers can fairly be compared.</p></div>',
            unsafe_allow_html=True)

@st.cache_data(show_spinner="Loading published data")
def load():
    def read(name):
        local = Path(__file__).parent / "data" / name
        return pd.read_csv(local if local.exists() else URL + name)
    cat = read("her_catalysts_dataset_v1.csv")
    meta = read("her_source_metadata_v1.csv").drop_duplicates("DOI")
    df = cat.merge(meta, left_on="Reference", right_on="DOI", how="left")
    df[CONTEXT] = df[CONTEXT].fillna("unknown")
    for c in ["pH", "Dimension", "Phase"]:
        df[c] = df[c].fillna("Not reported").astype(str).str.strip()
    df["Evidence score"] = (df[CONTEXT] != "unknown").sum(axis=1)
    df["Precious metal %"] = (df[PRECIOUS].sum(axis=1) * 100).round(1)
    return df

try:
    data = load()
except Exception as exc:
    st.error(f"Could not load the data. Put both dataset CSV files in a data/ folder. Detail: {exc}")
    st.stop()

st.sidebar.header("Filter records")
df = data[data["Formula"].str.contains(st.sidebar.text_input("Formula contains"), case=False, regex=False)]
for col in ["pH", "Dimension", "Phase"]:
    opts = sorted(data[col].unique())
    df = df[df[col].isin(st.sidebar.multiselect(col, opts, default=opts))]
df = df[df["Evidence score"] >= st.sidebar.slider("Minimum evidence score", 0, 5, 0,
        help="How many of five measurement conditions the source reports. It does not rate study quality.")]
if df.empty:
    st.info("No records match. Loosen a filter in the sidebar.")
    st.stop()

m = st.columns(4)
m[0].metric("Catalyst records", len(df))
m[1].metric("Source papers", df["Reference"].nunique())
m[2].metric("Median Tafel slope", f"{df[TAFEL].median():.0f} mV/dec" if df[TAFEL].notna().any() else "n/a")
m[3].metric("Mean evidence score", f"{df['Evidence score'].mean():.1f} / 5")

def show(fig):
    fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
    st.plotly_chart(fig)

cols = ["Formula", "pH", TAFEL, "onset_potential", "Precious metal %", "Evidence score", "Reference"]
t1, t2, t3, t6, t4, t5 = st.tabs(["Dataset overview", "Compare catalysts", "Composition explorer",
                                 "Evidence audit", "Less precious metal", "Download and methods"])

with t1:
    st.subheader("Which elements have been studied?")
    tiles = ""
    for e in ELEMENTS:
        n = int((df[e] > 0).sum())
        tiles += (f'<div class="tile" style="background:rgba(95,211,230,{0.5*n/len(df):.2f})">'
                  f'<b>{e}</b>{n} records</div>')
    st.markdown(f'<div class="tiles">{tiles}</div>', unsafe_allow_html=True)
    show(px.histogram(df, x=TAFEL, color="pH", color_discrete_map=COLORS, nbins=25,
                      labels={TAFEL: "Tafel slope (mV/dec)"}, title="Reported Tafel slopes"))

    for column, field in zip(st.columns(2), ["Dimension", "Phase"]):
        counts = df[field].value_counts().rename_axis(field).reset_index(name="Records")
        with column:
            show(px.bar(counts, x=field, y="Records", title=f"Records by {field.lower()}"))

with t2:
    st.subheader("Compare selected catalysts")
    picked = st.multiselect("Choose up to six records", df.index, default=list(df.index[:2]), max_selections=6,
                            format_func=lambda k: f"{df.at[k,'Formula']} ({df.at[k,'pH']}, row {k+1})")
    if picked:
        sel = df.loc[picked].copy()
        sel["Record"] = [f"{f} (row {k+1})" for k, f in zip(sel.index, sel["Formula"])]
        if any(sel[c].nunique() > 1 or (sel[c] == "unknown").any() for c in ["pH"] + CONTEXT):
            st.warning("These records differ or lack information in their measurement conditions. Do not rank them directly.")
        for column, metric, label in zip(st.columns(2), [TAFEL, "onset_potential"],
                                         ["Tafel slope (mV/dec)", "Reported onset value"]):
            with column:
                show(px.bar(sel, x="Record", y=metric, color="pH", color_discrete_map=COLORS, labels={metric: label}))
        st.dataframe(sel[["Record", "pH"] + CONTEXT + ["Reference"]], hide_index=True)
    st.subheader("Find fair matches")
    i = st.selectbox("Reference catalyst", df.index,
                     format_func=lambda k: f"{df.at[k,'Formula']} ({df.at[k,'pH']}, row {k+1})")
    a = df.loc[i]
    need = ["electrolyte", "converted_to_RHE", "iR_compensation"]
    if any(a[c] == "unknown" for c in need) or a["converted_to_RHE"] != "yes":
        st.warning("This source lacks the conditions needed for a fair match. Choose another record.")
    else:
        same = df["pH"] == a["pH"]
        for c in need:
            same &= df[c] == a[c]
        peers = df[same].sort_values(TAFEL)
        st.success(f"{len(peers)} records, including this one, share pH class, electrolyte, RHE conversion "
                   f"and iR compensation ({a['iR_compensation']}). They come from {peers['Reference'].nunique()} paper(s).")
        st.dataframe(peers[cols], hide_index=True)
        st.caption("Loading, temperature and fitting range can still differ. Check each source paper.")
    st.markdown(f"[Open the source paper](https://doi.org/{a['Reference']})")

def trend(frame, element, reps=300):
    d = frame[[element, TAFEL, "Reference"]].dropna()
    rho = lambda x: x[element].rank().corr(x[TAFEL].rank())
    groups = [g for _, g in d.groupby("Reference")]
    if len(groups) < 5 or d[element].nunique() < 2:
        return len(d), len(groups), np.nan, np.nan, np.nan
    rng = np.random.default_rng(0)
    boot = [rho(pd.concat([groups[j] for j in rng.integers(0, len(groups), len(groups))])) for _ in range(reps)]
    return len(d), len(groups), rho(d), np.nanpercentile(boot, 2.5), np.nanpercentile(boot, 97.5)

with t3:
    st.subheader("Composition and reported performance")
    element = st.selectbox("Element", ELEMENTS, index=ELEMENTS.index("Ni"))
    fig = px.scatter(df.assign(fraction=df[element] * 100), x="fraction", y=TAFEL, color="pH",
                     color_discrete_map=COLORS, hover_name="Formula", hover_data=["Reference"],
                     labels={"fraction": f"{element} (atomic %)", TAFEL: "Tafel slope (mV/dec)"})
    show(fig)
    st.subheader("Does a trend survive stricter conditions?")
    ph = st.radio("pH class", sorted(df["pH"].unique()), horizontal=True)
    s1 = df[df["pH"] == ph]
    s2 = s1[s1["converted_to_RHE"] == "yes"]
    s3 = s2[s2["iR_compensation"] == "full"]
    stages = {"All filtered records": df, f"{ph} only": s1, "Plus RHE conversion": s2, "Plus full iR compensation": s3}
    res = pd.DataFrame([(k, *trend(v, element)) for k, v in stages.items()],
                       columns=["Subset", "Records", "Papers", "Spearman ρ", "95% low", "95% high"])
    st.dataframe(res.round(2), hide_index=True)
    plot = res.dropna()
    if len(plot):
        fig = px.scatter(plot, x="Spearman ρ", y="Subset", error_x=plot["95% high"] - plot["Spearman ρ"],
                         error_x_minus=plot["Spearman ρ"] - plot["95% low"], range_x=[-1.05, 1.05])
        fig.add_vline(x=0, line_dash="dash")
        fig.update_yaxes(autorange="reversed")
        show(fig)
    st.caption("Negative ρ means more of the element goes with a lower Tafel slope. The interval resamples whole papers. "
               "If it crosses zero, the direction is uncertain. This is association, not cause. Blank means under five papers.")

with t6:
    st.subheader("Which experimental details are missing?")
    missing = pd.DataFrame({"Field": CONTEXT, "Missing records": [int((df[c] == "unknown").sum()) for c in CONTEXT]})
    missing["Reported records"] = len(df) - missing["Missing records"]
    show(px.bar(missing, x="Field", y=["Reported records", "Missing records"], labels={"value": "Records"}))
    st.markdown("Records with at least one missing detail")
    st.dataframe(df[df["Evidence score"] < 5][["Formula", "pH", "Evidence score"] + CONTEXT + ["Reference"]],
                 hide_index=True)

with t4:
    st.subheader("Low Tafel slope with less precious metal")
    limit = st.slider("Maximum precious metal (atomic %)", 0, 100, 25)
    d = df.dropna(subset=[TAFEL])
    fig = px.scatter(d, x="Precious metal %", y=TAFEL, color="pH", color_discrete_map=COLORS,
                     hover_name="Formula", hover_data=["Reference", "Evidence score"],
                     labels={TAFEL: "Tafel slope (mV/dec)"})
    fig.add_vrect(x0=0, x1=limit, fillcolor="#B8E986", opacity=.12, line_width=0)
    show(fig)
    st.dataframe(d[d["Precious metal %"] <= limit].sort_values(["pH", TAFEL])[cols], hide_index=True)
    st.caption("Precious metals here: Ag, Au, Ir, Pd, Pt, Rh, Ru. Atomic fraction is a screening proxy. "
               "It does not measure cost, mass loading, durability or life-cycle impact.")

with t5:
    st.download_button("Download filtered records", df.to_csv(index=False), "h2catalyst_records.csv", "text/csv")
    st.markdown("Data: Gorsse et al. (2026), [article](https://pmc.ncbi.nlm.nih.gov/articles/PMC13752300/) and "
                "[repository](https://github.com/sgorsse/HER-alloy-catalysts-dataset-GPR). "
                "Sources differ in protocol, and published results can favour successful catalysts.")
    st.markdown("""**Scientific limitations**

- Electrolyte, catalyst loading, temperature and fitting range differ between studies.
- Unknown values are kept as unknown and are not estimated.
- A low Tafel slope alone does not show that a catalyst is better.
- Element trends are associations and do not show cause.
- The app has no new experiments, DFT calculations or validated predictions.""")
