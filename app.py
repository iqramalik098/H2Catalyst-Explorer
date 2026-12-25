import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
from pathlib import Path

st.set_page_config(page_title="H2Catalyst Explorer", page_icon="⚗️", layout="wide")

DATA_URL = "https://raw.githubusercontent.com/sgorsse/HER-alloy-catalysts-dataset-GPR/main/data/"
CATALYST_FILE = "her_catalysts_dataset_v1.csv"
METADATA_FILE = "her_source_metadata_v1.csv"

@st.cache_data(show_spinner=False)
def read_remote_csv(url):
    return pd.read_csv(url)

def load_data():
    local = Path("data")
    catalyst_path = local / CATALYST_FILE
    metadata_path = local / METADATA_FILE
    try:
        if catalyst_path.exists():
            catalysts = pd.read_csv(catalyst_path)
        else:
            catalysts = read_remote_csv(DATA_URL + CATALYST_FILE)
        if metadata_path.exists():
            metadata = pd.read_csv(metadata_path)
        else:
            metadata = read_remote_csv(DATA_URL + METADATA_FILE)
        return catalysts, metadata, "Published literature-derived dataset"
    except Exception as exc:
        st.error("Could not retrieve the published CSV files automatically.")
        st.caption(f"Technical detail: {exc}")
        st.info("Download the two CSV files from the project README and place them in the data/ folder, or upload them below.")
        c1, c2 = st.columns(2)
        with c1:
            cat_file = st.file_uploader("Upload catalyst-level CSV", type="csv", key="cat")
        with c2:
            meta_file = st.file_uploader("Upload source-metadata CSV", type="csv", key="meta")
        if cat_file is not None and meta_file is not None:
            return pd.read_csv(cat_file), pd.read_csv(meta_file), "User-uploaded literature dataset"
        return None, None, None

st.title("⚗️ H2Catalyst Explorer")
st.subheader("Evidence-aware exploration of literature-reported HER alloy catalysts")
st.markdown(
    "A transparent research prototype for exploring composition, reported hydrogen-evolution "
    "performance, and the experimental context behind published measurements."
)
st.warning(
    "Research-use prototype. Literature measurements come from different laboratories and protocols. "
    "The app does not establish causality, predict validated catalyst performance, or replace source-paper review."
)

catalysts, metadata, data_label = load_data()
if catalysts is None:
    st.stop()

# Standardize column access without changing source values.
df = catalysts.copy()
df.columns = [str(c).strip() for c in df.columns]
meta = metadata.copy()
meta.columns = [str(c).strip() for c in meta.columns]

def find_col(frame, candidates):
    lower = {str(c).lower(): c for c in frame.columns}
    for candidate in candidates:
        if candidate.lower() in lower:
            return lower[candidate.lower()]
    return None

formula_col = find_col(df, ["Formula", "formula", "Composition", "composition"])
doi_col = find_col(df, ["DOI", "doi", "source_doi"])
tafel_col = find_col(df, ["tafel_slope", "Tafel_slope", "Tafel slope"])
onset_col = find_col(df, ["onset_potential", "Onset_potential", "onset potential"])
if formula_col is None:
    st.error("The catalyst dataset does not contain a recognizable formula/composition column.")
    st.write("Available columns:", list(df.columns))
    st.stop()

for col in [tafel_col, onset_col]:
    if col:
        df[col] = pd.to_numeric(df[col], errors="coerce")

# Merge source-level context on DOI when available.
meta_doi = find_col(meta, ["DOI", "doi", "source_doi"])
if doi_col and meta_doi:
    meta = meta.drop_duplicates(subset=[meta_doi])
    df = df.merge(meta, left_on=doi_col, right_on=meta_doi, how="left", suffixes=("", "_source"))

# Sidebar filters
st.sidebar.header("Explore the dataset")
search = st.sidebar.text_input("Search composition / formula", "")
filtered = df.copy()
if search:
    filtered = filtered[filtered[formula_col].astype(str).str.contains(search, case=False, na=False)]

for candidate in ["dimension", "Dimension", "form", "Form", "phase", "Phase", "pH", "pH_class", "electrolyte"]:
    col = find_col(filtered, [candidate])
    if col and filtered[col].nunique(dropna=True) > 1 and filtered[col].nunique(dropna=True) < 30:
        vals = sorted(filtered[col].dropna().astype(str).unique().tolist())
        selected = st.sidebar.multiselect(f"Filter: {col}", vals, default=vals)
        filtered = filtered[filtered[col].astype(str).isin(selected)]

# Header metrics
m1, m2, m3, m4 = st.columns(4)
m1.metric("Catalyst records", f"{len(filtered):,}")
m2.metric("Unique source DOIs", f"{filtered[doi_col].nunique():,}" if doi_col else "Not supplied")
m3.metric("Tafel values", f"{filtered[tafel_col].notna().sum():,}" if tafel_col else "Not supplied")
m4.metric("Source metadata records", f"{len(meta):,}")

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "Dataset overview", "Compare catalysts", "Composition explorer", "Evidence quality", "Download & methods"
])

with tab1:
    st.markdown("### Dataset overview")
    st.write(f"**Data status:** {data_label}")
    st.write("The dataset is a literature-curated collection of multinary alloy HER catalysts. The associated publication describes 180 catalyst records and source-level experimental metadata.")
    left, right = st.columns(2)
    with left:
        if tafel_col and filtered[tafel_col].notna().any():
            fig = px.histogram(filtered, x=tafel_col, nbins=25, title="Reported Tafel-slope distribution",
                               labels={tafel_col: "Tafel slope (mV dec⁻¹)"})
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No numeric Tafel-slope column was detected.")
    with right:
        if onset_col and filtered[onset_col].notna().any():
            fig = px.histogram(filtered, x=onset_col, nbins=25, title="Reported onset-potential distribution",
                               labels={onset_col: "Onset potential (source-reported units)"})
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No numeric onset-potential column was detected.")
    st.caption("Distributions describe the collected literature records; they are not standardized head-to-head measurements.")

with tab2:
    st.markdown("### Compare reported catalyst records")
    if tafel_col is None:
        st.info("A Tafel-slope column was not found.")
    else:
        candidates = filtered[filtered[tafel_col].notna()].copy()
        candidates = candidates.sort_values(tafel_col, ascending=True)
        show_cols = [c for c in [formula_col, doi_col, tafel_col, onset_col] if c and c in candidates.columns]
        extra = [c for c in candidates.columns if any(k in c.lower() for k in
                 ["electrolyte", "ph", "dimension", "phase", "ir_compensation", "reference_electrode"])]
        show_cols += [c for c in extra if c not in show_cols][:8]
        st.dataframe(candidates[show_cols].head(100), use_container_width=True, hide_index=True)
        st.caption("Sorted by lower reported Tafel slope for exploration only. Tafel slopes depend on fitting range, iR correction, loading, and measurement protocol.")
        if doi_col:
            st.markdown("Select a record in the table and consult its DOI/source metadata before drawing conclusions.")

with tab3:
    st.markdown("### Composition explorer")
    # Detect elemental atomic-fraction columns from common element symbols.
    elements = ["Ag","Al","Au","Co","Cr","Cu","Fe","Ir","Mg","Mn","Mo","Ni","Pd","Pt","Rh","Ru","W","Zn"]
    element_cols = [c for c in filtered.columns if c in elements]
    if element_cols:
        comp = filtered[element_cols].apply(pd.to_numeric, errors="coerce").fillna(0)
        abundance = comp.sum().sort_values(ascending=False).reset_index()
        abundance.columns = ["Element", "Summed composition fraction"]
        fig = px.bar(abundance, x="Element", y="Summed composition fraction",
                     title="Elemental representation in the filtered records")
        st.plotly_chart(fig, use_container_width=True)
        chosen = st.selectbox("Inspect an element", element_cols)
        if tafel_col:
            tmp = filtered.copy()
            tmp[chosen] = pd.to_numeric(tmp[chosen], errors="coerce")
            tmp[tafel_col] = pd.to_numeric(tmp[tafel_col], errors="coerce")
            tmp = tmp.dropna(subset=[chosen, tafel_col])
            if len(tmp):
                fig = px.scatter(tmp, x=chosen, y=tafel_col, hover_data=[formula_col],
                                 title=f"{chosen} composition vs reported Tafel slope",
                                 labels={chosen:"Composition fraction (dataset units)", tafel_col:"Tafel slope (mV dec⁻¹)"})
                st.plotly_chart(fig, use_container_width=True)
                st.caption("This is an observational association across heterogeneous studies, not evidence that the element causes the performance change.")
    else:
        st.info("Elemental fraction columns were not detected. Formula-level exploration remains available in the table.")

with tab4:
    st.markdown("### Evidence quality and measurement context")
    st.write("The key scientific safeguard is to inspect whether apparently comparable values were measured under comparable conditions.")
    context_keywords = ["electrolyte", "concentration", "temperature", "reference_electrode",
                        "converted_to_rhe", "ir_compensation", "tafel_extraction", "tafel_fit_range",
                        "onset_definition", "substrate"]
    context_cols = [c for c in filtered.columns if any(k in c.lower() for k in context_keywords)]
    if context_cols:
        coverage = pd.DataFrame({
            "Field": context_cols,
            "Known records": [filtered[c].notna().astype(bool).sum() - (filtered[c].astype(str).str.lower().eq("unknown")).sum() for c in context_cols],
            "Unknown / missing": [filtered[c].isna().sum() + filtered[c].astype(str).str.lower().eq("unknown").sum() for c in context_cols]
        })
        st.dataframe(coverage, use_container_width=True, hide_index=True)
        fig = px.bar(coverage, x="Field", y=["Known records", "Unknown / missing"],
                     title="Metadata coverage", barmode="stack")
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No source-context fields were detected after merging. Check the source metadata CSV and DOI columns.")
    st.markdown("**Interpretation rules**")
    st.markdown(
        "- Do not rank catalysts across different electrolytes or potential scales without checking metadata.\n"
        "- Unknown values are not silently imputed.\n"
        "- A low Tafel slope is not a universal, context-free intrinsic constant.\n"
        "- Literature datasets can over-represent successful catalysts (publication bias)."
    )

with tab5:
    st.markdown("### Download filtered records")
    st.download_button("Download filtered catalyst CSV",
                       filtered.to_csv(index=False).encode("utf-8"),
                       file_name="h2catalyst_filtered_records.csv", mime="text/csv")
    st.markdown("### Data and methods")
    st.markdown(
        "**Primary dataset:** Gorsse et al., *Curated dataset of multinary alloy HER catalysts for composition-only modelling with Magpie descriptors and GP baselines* (2026). "
        "The associated paper describes 180 catalyst-level records and 61 source-level DOI metadata entries.\n\n"
        "**Important:** this prototype performs descriptive exploration. It does not claim new DFT calculations, causal effects, or experimentally validated predictions."
    )
    st.markdown("[Open the dataset repository](https://github.com/sgorsse/HER-alloy-catalysts-dataset-GPR) · "
                "[Read the open-access research article](https://pmc.ncbi.nlm.nih.gov/articles/PMC13752300/)")
    st.markdown("### Data dictionary")
    st.write("Catalyst-level data: composition/formula, DOI, HER targets, and composition descriptors. Source-level metadata: electrolyte, concentration, reference electrode, RHE conversion, iR compensation, and Tafel/onset extraction details.")
    st.caption("Please cite the dataset article and repository in any public reuse. Check the repository's current licence and citation instructions before redistribution.")
