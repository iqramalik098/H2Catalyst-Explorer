import base64
from pathlib import Path
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st
import ai_lab

st.set_page_config(page_title="H2Catalyst Explorer", page_icon="⚗️", layout="wide")
URL = "https://raw.githubusercontent.com/sgorsse/HER-alloy-catalysts-dataset-GPR/main/data/"
ELEMENTS = "Ag Al Au Co Cr Cu Fe Ir Mg Mn Mo Ni Pd Pt Rh Ru W Zn".split()
PRECIOUS = "Ag Au Ir Pd Pt Rh Ru".split()
CONTEXT = ["electrolyte", "reference_electrode", "converted_to_RHE", "iR_compensation", "tafel_ir_corrected"]
TAFEL = "tafel_slope"
COLORS = {"Acidic": "#B54708", "Alkaline": "#1D4ED8", "Neutral": "#2E7D32"}

st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;700&display=swap');
h1,h2,h3,[data-testid="stMetricValue"]{font-family:'Space Grotesk',sans-serif}
.hero{position:relative;overflow:hidden;padding:2.6rem 2rem;border-radius:22px;margin-bottom:1.2rem;
 background:linear-gradient(160deg,#dff3f8,#eef6f8 65%,#fdf0e3)}
.hero h1{font-size:clamp(2rem,5vw,3.6rem);margin:0;color:#0B3A4F}
.hero p{max-width:36rem;font-size:1.1rem;color:#14232B}
.hero i{position:absolute;bottom:-40px;border-radius:50%;border:2px solid #0B6E8A;opacity:.5;animation:rise 7s linear infinite}
@keyframes rise{to{transform:translateY(-320px);opacity:0}}
@media (prefers-reduced-motion:reduce){.hero i{animation:none;bottom:30px}}
[data-testid="stMetric"]{background:#F3F8FA;border-top:3px solid #E08A4B;border-radius:8px;padding:.8rem 1rem}
.tiles{display:grid;grid-template-columns:repeat(auto-fill,minmax(88px,1fr));gap:8px}
.tile{border:1px solid #0B6E8A55;border-radius:8px;padding:.5rem;text-align:center}
.tile b{font:700 1.6rem 'Space Grotesk',sans-serif;display:block}
.stApp{background:#FFFFFF}
[data-testid="stSidebar"]{background:#EEF6F8}
[data-testid="stCaptionContainer"],[data-testid="stCaptionContainer"] p{color:#3d4f59;opacity:1}
</style>""", unsafe_allow_html=True)

def animate(svg, alt):
    css = ("<style>.b{animation:up 4s linear infinite}@keyframes up{from{transform:translateY(0);opacity:1}"
           "to{transform:translateY(-110px);opacity:0}}.g{animation:glow 2s ease-in-out infinite alternate}"
           "@keyframes glow{to{opacity:.6}}@media (prefers-reduced-motion:reduce){.b,.g{animation:none}}"
           "text{font:600 13px sans-serif;fill:#14232B}</style>")
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 700 190">{css}<rect width="700" height="190" rx="16" fill="#EEF6F8"/>{svg}</svg>'
    st.markdown(f'<img alt="{alt}" style="width:100%" src="data:image/svg+xml;base64,{base64.b64encode(svg.encode()).decode()}">',
                unsafe_allow_html=True)

def surface(atoms):
    out = "".join(f'<circle class="g" style="animation-delay:{i%5*.3}s" cx="{42+i*36}" cy="140" r="17" fill="{c}"/>'
                  f'<text x="{42+i*36}" y="145" text-anchor="middle" style="fill:#08202e">{e}</text>'
                  for i, (e, c) in enumerate(atoms))
    for i in range(9):
        x = 60 + i * 70
        out += (f'<g class="b" style="animation-delay:{i*.45}s"><circle cx="{x}" cy="112" r="8" fill="#0B6E8A"/>'
                f'<circle cx="{x+13}" cy="112" r="8" fill="#0B6E8A"/><text x="{x-4}" y="98">H₂</text></g>')
    return out + '<text x="20" y="180">2H⁺ + 2e⁻ → H₂ (acidic)   |   2H₂O + 2e⁻ → H₂ + 2OH⁻ (alkaline)</text>'

PALETTE = ["#5FD3E6", "#F2A65A", "#B8E986", "#E7A6F0", "#FFE066", "#C9D3DA", "#FF9C9C", "#9DB7FF"]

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

PAGES = {
    "🏠 Home": "Start here",
    "🔍 Search catalyst": "See one record with animation and 3D model",
    "🎮 Guessing game": "Pick the lower Tafel slope",
    "📊 Dataset overview": "What has been studied",
    "⚖️ Compare catalysts": "Check records side by side",
    "🧪 Composition explorer": "Test element trends",
    "📋 Evidence audit": "Find missing details",
    "🌱 Less precious metal": "Screen for sustainability",
    "🤖 AI discovery lab": "Predict hydrogen adsorption",
    "📘 Learn the basics": "Key terms and calculator",
    "⬇️ Download and methods": "Export data, read limits",
}
st.sidebar.header("Menu")
page = st.sidebar.radio("Choose a feature", list(PAGES), captions=list(PAGES.values()), label_visibility="collapsed")
st.sidebar.divider()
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

def model_3d(r, seed):
    phase = str(r["Phase"]).strip()
    if phase.upper() not in ("FCC", "BCC"):
        st.info(f"3D model is shown only for single FCC or BCC records. This record's phase is: {phase}.")
        return
    basis = [(0, 0, 0), (.5, .5, .5)] if phase.upper() == "BCC" else [(0, 0, 0), (.5, .5, 0), (.5, 0, .5), (0, .5, .5)]
    pts = sorted({(x+a, y+b, z+c) for x in range(3) for y in range(3) for z in range(3) for a, b, c in basis
                  if max(x+a, y+b, z+c) <= 2})
    els = [e for e in ELEMENTS if r[e] > 0]
    share = np.array([r[e] for e in els], dtype=float)
    share /= share.sum()
    # Whole-atom counts closest to the composition, placed at random sites
    counts = np.floor(share * len(pts)).astype(int)
    for j in np.argsort(share * len(pts) - counts)[::-1][:len(pts) - counts.sum()]:
        counts[j] += 1
    labels = np.random.default_rng(seed).permutation(np.repeat(els, counts))
    frame = pd.DataFrame(pts, columns=["x", "y", "z"]).assign(Element=labels)
    fig = px.scatter_3d(frame, x="x", y="y", z="z", color="Element", color_discrete_sequence=px.colors.qualitative.Bold)
    fig.update_traces(marker=dict(size=11, line=dict(width=1, color="#14232B")))
    turns = [dict(layout=dict(scene=dict(camera=dict(eye=dict(x=1.8*np.cos(t), y=1.8*np.sin(t), z=.9)))))
             for t in np.linspace(.8, .8 + 2*np.pi, 60)]
    fig.frames = turns
    fig.update_layout(height=480, scene=dict(xaxis_visible=False, yaxis_visible=False, zaxis_visible=False),
        updatemenus=[dict(type="buttons", buttons=[dict(label="Rotate", method="animate",
            args=[None, dict(frame=dict(duration=80, redraw=True), transition=dict(duration=0))])])])
    st.plotly_chart(fig, key="model3d")
    st.caption(f"Idealised {phase.upper()} model with randomly placed atoms. It is not a measured or calculated structure "
               "of this catalyst. Drag to turn it.")

def show_search():
    st.subheader("Search a catalyst")
    k = st.selectbox("Type a formula or element, for example Ni or Pt", data.index, index=None,
                     format_func=lambda k: f"{data.at[k,'Formula']} ({data.at[k,'pH']}, row {k+1})")
    if k is None:
        st.info("Pick a record to see its atoms and reported values.")
        return
    r = data.loc[k]
    parts = [(e, r[e], PALETTE[n % len(PALETTE)]) for n, e in enumerate([e for e in ELEMENTS if r[e] > 0])]
    # Share out 18 drawn atoms by composition
    counts = {e: 0 for e, _, _ in parts}
    atoms = []
    for _ in range(18):
        e, f, c = max(parts, key=lambda p: p[1] / (counts[p[0]] + 1))
        counts[e] += 1
        atoms.append((e, c))
    order = np.random.default_rng(int(k)).permutation(18)
    animate(surface([atoms[j] for j in order]), f"Illustration of {r['Formula']} producing hydrogen")
    st.caption("Illustration only. Atom colours follow the composition approximately. It is not the real structure or a measured rate.")
    for column, (label, value) in zip(st.columns(3), [("Tafel slope (mV/dec)", r[TAFEL]),
            ("Reported onset value", r["onset_potential"]), ("Evidence score (of 5)", r["Evidence score"])]):
        column.metric(label, "n/a" if pd.isna(value) else f"{value:g}")
    model_3d(r, int(k))
    st.markdown(f"[Open the source paper](https://doi.org/{r['Reference']})")

@st.fragment
def game():
    st.subheader("Guess the lower Tafel slope")
    d = data[(data["converted_to_RHE"] == "yes") & (data["iR_compensation"] != "unknown")
             & (data["electrolyte"] != "unknown")].dropna(subset=[TAFEL])
    pairs = [(i, j) for _, g in d.groupby(["pH", "electrolyte", "iR_compensation"])
             for i in g.index for j in g.index if i < j and g.at[i, TAFEL] != g.at[j, TAFEL]]
    state = st.session_state
    state.setdefault("round", 0); state.setdefault("score", 0); state.setdefault("answer", None)
    pair = pairs[np.random.default_rng(state["round"]).integers(len(pairs))]
    best = min(pair, key=lambda k: d.at[k, TAFEL])
    def choose(k):
        state["answer"] = k
        state["score"] += int(k == best)
    def advance():
        state["round"] += 1
        state["answer"] = None
    st.write(f"Both are {d.at[pair[0], 'pH'].lower()} records with the same reported electrolyte and iR correction.")
    for column, k in zip(st.columns(2), pair):
        column.button(d.at[k, "Formula"], key=f"pick{k}", on_click=choose, args=(k,),
                      disabled=state["answer"] is not None)
    if state["answer"] is not None:
        result = "Correct." if state["answer"] == best else "Not this time."
        values = " and ".join(f"{d.at[k, 'Formula']}: {d.at[k, TAFEL]:g} mV/dec" for k in pair)
        st.info(f"{result} {values}. Other test conditions can still differ.")
        st.button("Next pair", on_click=advance)
        if state["answer"] == best:
            st.balloons()
    st.caption(f"Score: {state['score']} of {state['round'] + (state['answer'] is not None)}")

if page == "🏠 Home":
    animate(surface([("Ni", PALETTE[0]), ("Mo", PALETTE[1]), ("Pt", PALETTE[5]), ("Co", PALETTE[2])] * 4 + [("Ni", PALETTE[0])] * 2),
            "Animation of hydrogen gas forming on an alloy surface")

    with st.expander("Start here: what to do in two minutes", expanded=True):
        for column, (title, text) in zip(st.columns(4), [
                ("1. Search", "Open Search catalyst in the menu and pick a record."),
                ("2. Compare", "Open Compare catalysts and check whether conditions match."),
                ("3. Test a trend", "In Composition explorer, choose Ni and read the stress test."),
                ("4. Play", "Open Guessing game in the menu.")]):
            column.markdown(f"#### {title}")
            column.write(text)
elif page == "🔍 Search catalyst":
    show_search()
elif page == "🎮 Guessing game":
    game()

def show(fig):
    fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
    st.plotly_chart(fig)

cols = ["Formula", "pH", TAFEL, "onset_potential", "Precious metal %", "Evidence score", "Reference"]
if page == "📊 Dataset overview":
    st.subheader("Which elements have been studied?")
    tiles = ""
    for e in ELEMENTS:
        n = int((df[e] > 0).sum())
        tiles += (f'<div class="tile" style="background:rgba(11,110,138,{0.3*n/len(df):.2f})">'
                  f'<b>{e}</b>{n} records</div>')
    st.markdown(f'<div class="tiles">{tiles}</div>', unsafe_allow_html=True)
    show(px.histogram(df, x=TAFEL, color="pH", color_discrete_map=COLORS, nbins=25,
                      labels={TAFEL: "Tafel slope (mV/dec)"}, title="Reported Tafel slopes"))

    for column, field in zip(st.columns(2), ["Dimension", "Phase"]):
        counts = df[field].value_counts().rename_axis(field).reset_index(name="Records")
        with column:
            show(px.bar(counts, x=field, y="Records", title=f"Records by {field.lower()}"))

if page == "⚖️ Compare catalysts":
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

if page == "🧪 Composition explorer":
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

if page == "📋 Evidence audit":
    st.subheader("Which experimental details are missing?")
    missing = pd.DataFrame({"Field": CONTEXT, "Missing records": [int((df[c] == "unknown").sum()) for c in CONTEXT]})
    missing["Reported records"] = len(df) - missing["Missing records"]
    show(px.bar(missing, x="Field", y=["Reported records", "Missing records"], labels={"value": "Records"}))
    st.markdown("Records with at least one missing detail")
    st.dataframe(df[df["Evidence score"] < 5][["Formula", "pH", "Evidence score"] + CONTEXT + ["Reference"]],
                 hide_index=True)

if page == "🌱 Less precious metal":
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

if page == "⬇️ Download and methods":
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

TERMS = {
    "HER (hydrogen evolution reaction)": "The half of water splitting that produces hydrogen gas.",
    "Catalyst": "A material that speeds up a reaction without being used up overall.",
    "Alloy": "A metal made by combining two or more elements.",
    "Overpotential": "Extra voltage needed beyond the ideal value to drive a reaction at a given rate.",
    "Onset potential": "The point where the reaction is first considered to start. Papers define it differently.",
    "Tafel slope": "Extra overpotential needed to make the current ten times larger. Lower means the current rises faster.",
    "Current density": "Current divided by electrode area, often in mA/cm².",
    "Electrolyte": "The conducting solution, for example 1 M KOH.",
    "RHE": "Reversible hydrogen electrode, a common voltage scale that allows for pH.",
    "iR compensation": "A correction for voltage lost to the resistance of the solution.",
    "Spearman ρ": "A number from -1 to 1 showing whether two rankings move together.",
}

if page == "📘 Learn the basics":
    st.subheader("Key terms in plain words")
    query = st.text_input("Search a term", "")
    for term, meaning in TERMS.items():
        if query.lower() in (term + meaning).lower():
            with st.expander(term, expanded=bool(query)):
                st.write(meaning)
    st.subheader("Try it: what does a Tafel slope mean?")
    b = st.slider("Tafel slope (mV/dec)", 30, 200, 60)
    times = st.select_slider("Increase the current by", [1, 10, 100, 1000], 10, format_func=lambda v: f"{v} times")
    st.metric("Extra overpotential needed", f"{b * np.log10(times):.0f} mV")
    st.caption("Uses Δη = b × log₁₀(j₂/j₁). It holds only within the range where the Tafel relation is linear.")

if page == "🤖 AI discovery lab":
    ai_lab.render()
