
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
from pathlib import Path

# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="H2Catalyst Explorer",
    page_icon="⚗️",
    layout="wide"
)

DATA_URL = (
    "https://raw.githubusercontent.com/"
    "sgorsse/HER-alloy-catalysts-dataset-GPR/main/data/"
)

CATALYST_FILE = "her_catalysts_dataset_v1.csv"
METADATA_FILE = "her_source_metadata_v1.csv"

# --------------------------------------------------
# DATA LOADING
# --------------------------------------------------

@st.cache_data(show_spinner=False)
def read_csv_source(url):
    return pd.read_csv(url)


def load_data():

    data_dir = Path("data")

    try:
        catalyst_path = data_dir / CATALYST_FILE
        metadata_path = data_dir / METADATA_FILE

        if catalyst_path.exists():
            catalysts = pd.read_csv(catalyst_path)
        else:
            catalysts = read_csv_source(DATA_URL + CATALYST_FILE)

        if metadata_path.exists():
            metadata = pd.read_csv(metadata_path)
        else:
            metadata = read_csv_source(DATA_URL + METADATA_FILE)

        return catalysts, metadata, "Published literature dataset"

    except Exception as error:

        st.error("Unable to load the published dataset.")

        st.caption(f"Technical information: {error}")

        st.info(
            "You can upload both CSV files manually below."
        )

        col1, col2 = st.columns(2)

        with col1:
            catalyst_file = st.file_uploader(
                "Upload catalyst dataset",
                type=["csv"],
                key="catalyst_upload"
            )

        with col2:
            metadata_file = st.file_uploader(
                "Upload source metadata",
                type=["csv"],
                key="metadata_upload"
            )

        if catalyst_file and metadata_file:

            catalysts = pd.read_csv(catalyst_file)
            metadata = pd.read_csv(metadata_file)

            return catalysts, metadata, "User-uploaded dataset"

        return None, None, None


# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def find_col(frame, candidates):

    lookup = {
        str(column).strip().lower(): column
        for column in frame.columns
    }

    for candidate in candidates:

        if candidate.lower() in lookup:
            return lookup[candidate.lower()]

    return None


def numeric_column(frame, candidates):

    column = find_col(frame, candidates)

    if column is None:
        return None

    frame[column] = pd.to_numeric(
        frame[column],
        errors="coerce"
    )

    return column


def missing_count(series):

    missing = series.isna()

    unknown = (
        series.astype(str)
        .str.strip()
        .str.lower()
        .isin(["unknown", "not reported", "n/a", "na", ""])
    )

    return int((missing | unknown).sum())


# --------------------------------------------------
# APPLICATION HEADER
# --------------------------------------------------

st.title("⚗️ H2Catalyst Explorer")

st.subheader(
    "Evidence-aware exploration of HER alloy catalysts"
)

st.markdown(
    """
    Explore published hydrogen evolution reaction (HER)
    catalyst records through composition, reported
    electrochemical measurements, and experimental context.
    """
)

st.warning(
    """
    **Research-use prototype:** Measurements originate from
    different laboratories and experimental protocols.
    This application provides descriptive analysis, not
    validated performance predictions or causal conclusions.
    """
)

# --------------------------------------------------
# LOAD DATA
# --------------------------------------------------

with st.spinner("Loading published catalyst data..."):

    catalysts, metadata, data_label = load_data()

if catalysts is None:
    st.stop()

if catalysts.empty:
    st.error("The catalyst dataset is empty.")
    st.stop()

df = catalysts.copy()
meta = metadata.copy()

df.columns = [str(c).strip() for c in df.columns]
meta.columns = [str(c).strip() for c in meta.columns]

# --------------------------------------------------
# DETECT IMPORTANT COLUMNS
# --------------------------------------------------

formula_col = find_col(
    df,
    ["formula", "Formula", "composition", "Composition"]
)

doi_col = find_col(
    df,
    ["DOI", "doi", "source_doi"]
)

tafel_col = numeric_column(
    df,
    ["tafel_slope", "Tafel_slope", "Tafel slope"]
)

onset_col = numeric_column(
    df,
    ["onset_potential", "Onset_potential", "onset potential"]
)

overpotential_col = numeric_column(
    df,
    ["overpotential", "overpotential_mV", "eta"]
)

if formula_col is None:

    st.error(
        "No recognizable catalyst formula or composition column was found."
    )

    st.write("Available columns:", list(df.columns))

    st.stop()

# --------------------------------------------------
# MERGE SOURCE METADATA
# --------------------------------------------------

meta_doi = find_col(
    meta,
    ["DOI", "doi", "source_doi"]
)

if doi_col and meta_doi:

    meta = meta.drop_duplicates(subset=[meta_doi])

    df = df.merge(
        meta,
        left_on=doi_col,
        right_on=meta_doi,
        how="left",
        suffixes=("", "_source")
    )

# --------------------------------------------------
# SIDEBAR FILTERS
# --------------------------------------------------

st.sidebar.title("Explore the dataset")

search = st.sidebar.text_input(
    "Search catalyst formula",
    placeholder="Example: NiFe..."
)

filtered = df.copy()

if search:

    filtered = filtered[
        filtered[formula_col]
        .astype(str)
        .str.contains(search, case=False, na=False)
    ]

st.sidebar.markdown("---")
st.sidebar.subheader("Experimental filters")

# Discover possible categorical filters.
filter_candidates = [
    "dimension",
    "form",
    "phase",
    "electrolyte",
    "pH",
    "pH_class",
    "substrate",
    "crystal_structure"
]

filter_columns = []

for candidate in filter_candidates:

    column = find_col(filtered, [candidate])

    if column and column not in filter_columns:
        filter_columns.append(column)

# Unique widget keys prevent duplicate-element-ID errors.
for index, column in enumerate(filter_columns):

    values = sorted(
        filtered[column]
        .dropna()
        .astype(str)
        .unique()
        .tolist()
    )

    if 1 < len(values) <= 30:

        selected = st.sidebar.multiselect(
            f"Filter: {column}",
            options=values,
            default=values,
            key=f"filter_{index}_{column}"
        )

        filtered = filtered[
            filtered[column].astype(str).isin(selected)
        ]

if st.sidebar.button("Reset filters"):
    st.rerun()

st.sidebar.caption(
    "Filters apply to all analysis sections."
)

# --------------------------------------------------
# TOP METRICS
# --------------------------------------------------

st.markdown("## Research dataset at a glance")

m1, m2, m3, m4 = st.columns(4)

m1.metric(
    "Catalyst records",
    f"{len(filtered):,}"
)

m2.metric(
    "Unique source DOIs",
    (
        f"{filtered[doi_col].nunique():,}"
        if doi_col else "Unavailable"
    )
)

m3.metric(
    "Records with Tafel data",
    (
        f"{filtered[tafel_col].notna().sum():,}"
        if tafel_col else "Unavailable"
    )
)

m4.metric(
    "Source metadata records",
    f"{len(meta):,}"
)

st.markdown("---")

# --------------------------------------------------
# APPLICATION TABS
# --------------------------------------------------

tab1, tab2, tab3, tab4, tab5 = st.tabs(
    [
        "📊 Dataset Overview",
        "⚖️ Catalyst Comparison",
        "🧪 Composition Explorer",
        "🔍 Evidence Quality",
        "📥 Download & Methods"
    ]
)

# ==================================================
# TAB 1: DATASET OVERVIEW
# ==================================================

with tab1:

    st.header("Dataset Overview")

    st.write(
        "Explore the distribution and coverage of "
        "literature-reported catalyst measurements."
    )

    st.caption(f"Data source: {data_label}")

    left, right = st.columns(2)

    with left:

        if tafel_col and filtered[tafel_col].notna().any():

            fig = px.histogram(
                filtered,
                x=tafel_col,
                nbins=25,
                title="Reported Tafel slope distribution",
                labels={
                    tafel_col: "Tafel slope (source-reported units)"
                }
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

        else:

            st.info("No usable Tafel-slope data detected.")

    with right:

        if onset_col and filtered[onset_col].notna().any():

            fig = px.histogram(
                filtered,
                x=onset_col,
                nbins=25,
                title="Reported onset-potential distribution"
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

        else:

            st.info("No usable onset-potential data detected.")

    if doi_col:

        source_counts = (
            filtered[doi_col]
            .dropna()
            .value_counts()
            .head(15)
            .reset_index()
        )

        source_counts.columns = ["DOI", "Records"]

        st.subheader("Most represented source studies")

        st.dataframe(
            source_counts,
            use_container_width=True,
            hide_index=True
        )

    st.subheader("Catalyst records")

    st.dataframe(
        filtered.head(100),
        use_container_width=True,
        hide_index=True
    )

    st.caption(
        "The charts describe collected literature records. "
        "They are not standardized head-to-head experiments."
    )

# ==================================================
# TAB 2: CATALYST COMPARISON
# ==================================================

with tab2:

    st.header("Compare reported catalysts")

    st.write(
        "Select catalyst records to inspect their reported "
        "measurements and experimental context."
    )

    if filtered.empty:

        st.info("No records match the current filters.")

    else:

        comparison_data = filtered.copy()

        comparison_data["_record_id"] = comparison_data.index.astype(str)

        comparison_data["_display"] = (
            comparison_data[formula_col].astype(str)
            + " | Record "
            + comparison_data["_record_id"]
        )

        choices = comparison_data["_display"].tolist()

        selected_records = st.multiselect(
            "Choose catalyst records",
            options=choices,
            default=choices[:min(3, len(choices))],
            key="comparison_records"
        )

        if selected_records:

            selected_data = comparison_data[
                comparison_data["_display"].isin(selected_records)
            ].copy()

            preferred_columns = [
                formula_col,
                doi_col,
                tafel_col,
                onset_col,
                overpotential_col
            ]

            preferred_columns = [
                c for c in preferred_columns
                if c and c in selected_data.columns
            ]

            context_columns = [
                c for c in selected_data.columns
                if any(
                    word in c.lower()
                    for word in [
                        "electrolyte",
                        "ph",
                        "reference_electrode",
                        "ir_compensation",
                        "substrate"
                    ]
                )
            ]

            display_columns = list(dict.fromkeys(
                preferred_columns + context_columns
            ))

            st.dataframe(
                selected_data[display_columns],
                use_container_width=True,
                hide_index=True
            )

            if tafel_col and selected_data[tafel_col].notna().any():

                fig = px.bar(
                    selected_data,
                    x="_display",
                    y=tafel_col,
                    color=formula_col,
                    title="Reported Tafel slope comparison"
                )

                st.plotly_chart(
                    fig,
                    use_container_width=True
                )

                st.caption(
                    "Lower reported Tafel slopes may be interesting "
                    "for screening, but values are not directly "
                    "comparable without checking experimental conditions."
                )

        else:

            st.info("Select at least one catalyst record.")

# ==================================================
# TAB 3: COMPOSITION EXPLORER
# ==================================================

with tab3:

    st.header("Composition Explorer")

    st.write(
        "Explore elemental representation and its "
        "observational association with reported HER metrics."
    )

    elements = [
        "Ag", "Al", "Au", "Co", "Cr", "Cu",
        "Fe", "Ir", "Mg", "Mn", "Mo", "Ni",
        "Pd", "Pt", "Rh", "Ru", "W", "Zn"
    ]

    element_columns = [
        c for c in filtered.columns
        if c in elements
    ]

    if element_columns:

        composition = filtered[element_columns].apply(
            pd.to_numeric,
            errors="coerce"
        )

        abundance = (
            composition.sum()
            .sort_values(ascending=False)
            .reset_index()
        )

        abundance.columns = [
            "Element",
            "Summed composition value"
        ]

        fig = px.bar(
            abundance,
            x="Element",
            y="Summed composition value",
            title="Elemental representation in filtered records"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        st.subheader("Inspect an individual element")

        selected_element = st.selectbox(
            "Select element",
            element_columns,
            key="composition_element"
        )

        if tafel_col:

            plot_data = filtered.copy()

            plot_data[selected_element] = pd.to_numeric(
                plot_data[selected_element],
                errors="coerce"
            )

            plot_data[tafel_col] = pd.to_numeric(
                plot_data[tafel_col],
                errors="coerce"
            )

            plot_data = plot_data.dropna(
                subset=[selected_element, tafel_col]
            )

            if not plot_data.empty:

                fig = px.scatter(
                    plot_data,
                    x=selected_element,
                    y=tafel_col,
                    hover_data=[formula_col],
                    title=(
                        f"{selected_element} composition "
                        "versus reported Tafel slope"
                    ),
                    labels={
                        selected_element: "Composition value",
                        tafel_col: "Reported Tafel slope"
                    }
                )

                st.plotly_chart(
                    fig,
                    use_container_width=True
                )

            else:

                st.info(
                    "Insufficient paired composition and Tafel data."
                )

    else:

        st.info(
            "Separate elemental fraction columns were not detected. "
            "You can still inspect catalyst formulas in the dataset table."
        )

    st.warning(
        "An observed composition-performance association does not "
        "demonstrate that an element causes a performance change."
    )

# ==================================================
# TAB 4: EVIDENCE QUALITY
# ==================================================

with tab4:

    st.header("Evidence Quality Audit")

    st.write(
        "Inspect whether the experimental information needed "
        "to interpret reported measurements is available."
    )

    context_keywords = [
        "electrolyte",
        "concentration",
        "temperature",
        "reference_electrode",
        "converted_to_rhe",
        "ir_compensation",
        "tafel_extraction",
        "tafel_fit_range",
        "onset_definition",
        "substrate",
        "loading"
    ]

    context_columns = [
        c for c in filtered.columns
        if any(k in c.lower() for k in context_keywords)
    ]

    if context_columns:

        coverage_rows = []

        for column in context_columns:

            unknown = missing_count(filtered[column])

            known = len(filtered) - unknown

            coverage_rows.append({
                "Experimental field": column,
                "Known records": known,
                "Missing or unknown": unknown,
                "Coverage (%)": (
                    round(100 * known / len(filtered), 1)
                    if len(filtered) else 0
                )
            })

        coverage = pd.DataFrame(coverage_rows)

        st.subheader("Metadata completeness")

        st.dataframe(
            coverage,
            use_container_width=True,
            hide_index=True
        )

        fig = px.bar(
            coverage,
            x="Experimental field",
            y="Coverage (%)",
            range_y=[0, 100],
            title="Experimental metadata coverage"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    else:

        st.info(
            "No recognized experimental context columns were found. "
            "Check the source metadata and column names."
        )

    st.subheader("Scientific interpretation safeguards")

    st.markdown(
        """
        - Measurements from different electrolytes should not be
          treated as automatically comparable.
        - Reference-electrode scales and RHE conversion matter.
        - iR compensation can influence reported measurements.
        - Tafel fitting ranges and onset definitions matter.
        - Unknown information should remain unknown.
        - Literature datasets may contain publication bias.
        """
    )

# ==================================================
# TAB 5: DOWNLOAD AND METHODS
# ==================================================

with tab5:

    st.header("Download and Methods")

    st.subheader("Download filtered records")

    csv_data = filtered.to_csv(
        index=False
    ).encode("utf-8")

    st.download_button(
        label="📥 Download filtered catalyst dataset",
        data=csv_data,
        file_name="H2Catalyst_filtered_records.csv",
        mime="text/csv",
        key="download_filtered"
    )

    st.subheader("Dataset information")

    st.markdown(
        """
        **Primary dataset:**

        Gorsse et al. (2026),
        *Curated dataset of multinary alloy HER catalysts
        for composition-only modelling with Magpie descriptors
        and GP baselines.*

        This application explores published literature data.
        It does not generate new DFT calculations or claim
        experimentally validated catalyst predictions.
        """
    )

    st.markdown(
        """
        **Research links:**

        - [Dataset repository](https://github.com/sgorsse/HER-alloy-catalysts-dataset-GPR)
        - [Open-access research article](https://pmc.ncbi.nlm.nih.gov/articles/PMC13752300/)
        - [Your H2Catalyst Explorer repository](https://github.com/iqramalik098/H2Catalyst-Explorer)
        """
    )

    st.subheader("Methodological limitations")

    st.markdown(
        """
        1. Literature measurements may use different protocols.
        2. Missing metadata limits direct comparison.
        3. Observational trends do not establish causation.
        4. The application is a descriptive research prototype.
        5. Any future ranking method must state its assumptions
           and account for experimental context.
        """
    )

    st.subheader("Available dataset columns")

    with st.expander("Inspect all original columns"):

        st.write(list(catalysts.columns))

    with st.expander("Inspect source metadata columns"):

        st.write(list(metadata.columns))

# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.markdown("---")

st.caption(
    "H2Catalyst Explorer | Literature-driven HER catalyst "
    "research prototype | Cite the original dataset and "
    "research article when reusing the data."
)
