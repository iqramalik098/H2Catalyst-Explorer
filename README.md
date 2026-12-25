# H₂Catalyst Explorer

## Problem
Green hydrogen needs efficient, affordable catalysts. Published values for hydrogen evolution (HER) alloys come from different electrolytes and protocols, so a simple ranking can mislead.

## Solution
An interactive app that joins each catalyst record to its source paper's measurement conditions.
- Element map of what has been studied
- Catalyst search with an illustrative animation, plus a glossary and Tafel calculator
- Fair comparison: matches pH class, electrolyte, RHE conversion and iR compensation
- Trend stress test: Spearman correlation under stricter subsets, with a paper-level bootstrap interval
- Screening for low precious-metal content
- Evidence score (conditions reported, out of five) and CSV export

## Scientific principles
The Tafel slope describes how much extra overpotential is needed to raise current tenfold. It depends on the fitting range and measurement conditions. Potentials are comparable only on a common scale such as RHE, and uncorrected solution resistance (iR) distorts them.

## Applications and impact
Students and researchers can shortlist catalysts for follow-up experiments and spot missing reporting. Using less precious metal could lower material demand. The app does not predict or validate performance.

## Technologies
Python, Streamlit, pandas, NumPy, Plotly. AI assistance (Claude) was used in development.

## Run
    pip install -r requirements.txt
    streamlit run app.py

## Data credit
Gorsse, S. et al. (2026), Curated dataset of multinary alloy HER catalysts for composition-only modelling with Magpie descriptors and GP baselines.
https://pmc.ncbi.nlm.nih.gov/articles/PMC13752300/
https://github.com/sgorsse/HER-alloy-catalysts-dataset-GPR
Check the repository's licence before redistributing the data.

## AI discovery lab
Random Forest and XGBoost models predict hydrogen adsorption free energy from composition, with held-out testing, SHAP explanations and a screen of low-precious-metal candidates. These are computational hypotheses, not validated catalysts.
Data: O. Mamun et al., Sci. Data 6, 76 (2019), via Catalysis-Hub.org; cleaned copy from https://github.com/Vipinkurian/HER_gen (MIT licence).
