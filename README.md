# H2Catalyst Explorer

An evidence-aware, literature-driven interactive explorer for hydrogen evolution reaction (HER) alloy catalysts.

## What it does
- Loads a published literature-derived catalyst dataset and its source-level experimental metadata.
- Explores reported Tafel slopes and onset potentials.
- Filters records by available catalyst descriptors.
- Compares catalyst entries with DOI/source context.
- Examines elemental representation and composition/performance associations.
- Audits missing/unknown experimental metadata.
- Exports filtered records.

## Scientific scope and limits
This is a **descriptive research prototype**, not a validated catalyst predictor. Literature measurements vary with electrolyte, concentration, reference electrode, potential conversion, iR correction, catalyst loading, morphology, fitting range, and synthesis. A low Tafel slope is not a context-free intrinsic constant. The app intentionally does not silently fill missing metadata or claim causal effects.

The underlying public dataset describes 180 curated multinary-alloy catalyst records and source-level electrochemical metadata. The associated article discusses the limitations of cross-study comparisons and uncertainty-aware modelling.

## Data source
Gorsse, S. et al. (2026), *Curated dataset of multinary alloy HER catalysts for composition-only modelling with Magpie descriptors and GP baselines*.
- Article: https://pmc.ncbi.nlm.nih.gov/articles/PMC13752300/
- Repository: https://github.com/sgorsse/HER-alloy-catalysts-dataset-GPR
- Expected files:
  - `data/her_catalysts_dataset_v1.csv`
  - `data/her_source_metadata_v1.csv`

The app attempts to load the two CSV files from the repository if local copies are absent. For a stable offline run, download them from the repository's `data/` directory and put them in this project's `data/` folder.

## Run on Windows 10
1. Install Python 3.10 or newer.
2. Open Command Prompt in this folder.
3. Create a virtual environment:
   `py -m venv .venv`
4. Activate it:
   `.venv\Scripts\activate`
5. Install packages:
   `pip install -r requirements.txt`
6. Launch:
   `streamlit run app.py`

## Run in Google Colab
Use `notebooks/H2Catalyst_Explorer_Guided.ipynb`. It installs the dependencies, retrieves the public data, inspects the tables, and runs a small exploratory analysis. To open the Streamlit app publicly, push the project to GitHub and deploy it through Streamlit Community Cloud.

## Suggested competition contribution
The credible contribution is the evidence-aware workflow: joining catalyst-level measurements to source-level electrochemical metadata, surfacing comparability limitations, and making the provenance inspectable. Do not describe the existing dataset, its published analysis, or its model-generated candidates as your own discoveries. A genuine extension could be a reproducible sensitivity analysis that compares conclusions before and after restricting to comparable measurement contexts.

## Suggested next research question
How much do composition–HER trends change when the literature dataset is stratified by electrolyte family, reference-electrode conversion, and iR-compensation status?

## Citation
Cite the underlying dataset/article and repository in your submission. Verify the repository's current licence and exact citation text before redistributing the raw CSV files.
