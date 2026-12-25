"""Hydrogen adsorption modelling on computed (DFT) data."""
import itertools
import re
from pathlib import Path
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import KFold
from xgboost import DMatrix, XGBRegressor

# element: (group, period, Pauling electronegativity, metallic radius in pm)
PROPS = {e: v for e, *v in [l.split() for l in """Sc 3 4 1.36 162;Ti 4 4 1.54 147;V 5 4 1.63 134;Cr 6 4 1.66 128;Mn 7 4 1.55 127
Fe 8 4 1.83 126;Co 9 4 1.88 125;Ni 10 4 1.91 124;Cu 11 4 1.90 128;Zn 12 4 1.65 134;Y 3 5 1.22 180;Zr 4 5 1.33 160
Nb 5 5 1.60 146;Mo 6 5 2.16 139;Tc 7 5 1.90 136;Ru 8 5 2.20 134;Rh 9 5 2.28 134;Pd 10 5 2.20 137;Ag 11 5 1.93 144
Cd 12 5 1.69 151;La 3 6 1.10 187;Hf 4 6 1.30 159;Ta 5 6 1.50 146;W 6 6 2.36 139;Re 7 6 1.90 137;Os 8 6 2.20 135
Ir 9 6 2.20 136;Pt 10 6 2.28 139;Au 11 6 2.54 144;Hg 12 6 2.00 151;Al 13 3 1.61 143;Ga 13 4 1.81 135;In 13 5 1.78 167
Tl 13 6 1.62 170;Sn 14 5 1.96 162;Pb 14 6 2.33 175;Bi 15 6 2.02 170""".replace("\n", ";").split(";")]}
PROPS = {e: [float(x) for x in v] for e, v in PROPS.items()}
NAMES = ["group", "period", "electronegativity", "radius"]
PRECIOUS = {"Ru", "Rh", "Pd", "Ag", "Os", "Ir", "Pt", "Au"}
ABUNDANT = ["Al", "Ti", "V", "Cr", "Mn", "Fe", "Co", "Ni", "Cu", "Zn", "Mo", "W"]
CORRECTION = 0.24  # eV, usual approximate shift from adsorption energy to free energy

def parse(formula):
    parts = {e: float(n or 1) for e, n in re.findall(r"([A-Z][a-z]?)(\d*)", formula)}
    total = sum(parts.values())
    return {e: n / total for e, n in parts.items()}

def features(comps):
    rows = []
    for c in comps:
        w = np.array(list(c.values()))
        p = np.array([PROPS[e] for e in c])
        mean = w @ p
        row = {f"mean {n}": mean[j] for j, n in enumerate(NAMES)}
        row.update({f"range {n}": np.ptp(p[:, j]) for j, n in enumerate(NAMES)})
        row.update({f"fraction {e}": c.get(e, 0) for e in PROPS})
        rows.append(row)
    return pd.DataFrame(rows)

def forest():
    return RandomForestRegressor(n_estimators=150, max_features=0.5, random_state=0, n_jobs=-1)

def boost():
    return XGBRegressor(n_estimators=400, learning_rate=0.04, max_depth=5, subsample=0.8, random_state=0)

@st.cache_resource(show_spinner="Training and testing models (about a minute, first time only)")
def train():
    data = pd.read_csv(Path(__file__).parent / "data" / "h_adsorption_mamun2019.csv")
    comps = [parse(f) for f in data["composition"]]
    keep = [all(e in PROPS for e in c) for c in comps]
    data = data[keep].reset_index(drop=True)
    comps = [c for c, k in zip(comps, keep) if k]
    X, y = features(comps), data["dE_H_eV"] + CORRECTION
    scores = []
    baseline = []
    for tr, te in KFold(5, shuffle=True, random_state=0).split(X):
        baseline.extend(np.abs(y.iloc[te] - y.iloc[tr].mean()))
    for name, make in [("Random Forest", forest), ("XGBoost", boost)]:
        errors, unseen = [], []
        for tr, te in KFold(5, shuffle=True, random_state=0).split(X):
            errors.extend(np.abs(y.iloc[te] - make().fit(X.iloc[tr], y.iloc[tr]).predict(X.iloc[te])))
        for e in ["Ni", "Co", "Fe", "Mo", "Cu"]:
            te = X[f"fraction {e}"] > 0
            unseen.extend(np.abs(y[te] - make().fit(X[~te], y[~te]).predict(X[te])))
        scores.append((name, np.mean(errors), np.mean(unseen)))
    scores.append(("Guess the average", np.mean(baseline), np.nan))
    table = pd.DataFrame(scores, columns=["Model", "Error on held-out alloys (eV)", "Error on held-out elements (eV)"])
    return data, comps, X, forest().fit(X, y), boost().fit(X, y), table

def render():
    st.subheader("Hydrogen adsorption lab")
    st.write("Computed data for close-packed (111) surfaces, separate from the literature measurements in the other tabs. "
             "A ΔG_H* near 0 eV is favourable under the Sabatier principle.")
    if not st.toggle("Load the machine-learning models"):
        return
    data, comps, X, rf, xgb, table = train()
    st.markdown("#### How accurate are the models?")
    st.dataframe(table.round(3), hide_index=True)
    st.caption("Held-out elements: Ni, Co, Fe, Mo and Cu are each removed from training in turn. This is the harder test.")

    st.markdown("#### Predict and explain")
    picks = st.multiselect("Elements", sorted(PROPS), default=["Ni", "Mo"], max_selections=3)
    if picks:
        parts = [st.slider(f"Parts of {e}", 1, 6, 1, key=f"part_{e}") for e in picks]
        comp = {e: n / sum(parts) for e, n in zip(picks, parts)}
        x = features([comp])
        trees = np.array([t.predict(x.values)[0] for t in rf.estimators_])
        a, b, c = st.columns(3)
        a.metric("Random Forest ΔG_H*", f"{trees.mean():+.2f} eV")
        b.metric("XGBoost ΔG_H*", f"{xgb.predict(x)[0]:+.2f} eV")
        c.metric("Spread between trees", f"± {trees.std():.2f} eV")
        known = [d for d, k in zip(data["dE_H_eV"], comps) if k.keys() == comp.keys()
                 and all(abs(k[e] - comp[e]) < 1e-6 for e in comp)]
        st.info(f"DFT value in the dataset: {known[0] + CORRECTION:+.2f} eV" if known
                else "No DFT value for this composition here. Treat the prediction as a hypothesis.")
        contrib = xgb.get_booster().predict(DMatrix(x), pred_contribs=True)[0][:-1]
        top = pd.DataFrame({"Feature": X.columns, "SHAP value (eV)": contrib})
        top = top.reindex(top["SHAP value (eV)"].abs().sort_values().index).tail(8)
        st.plotly_chart(px.bar(top, x="SHAP value (eV)", y="Feature", orientation="h",
                               title="What moved the XGBoost prediction"))

    st.markdown("#### Screen untested low-precious-metal candidates")
    no_co = st.checkbox("Leave out cobalt (supply concerns)")
    pool = [e for e in ABUNDANT if not (no_co and e == "Co")]
    cand = [{a: .5, b: .25, c: .25} for a in pool for b, c in itertools.combinations(pool, 2) if a not in (b, c)]
    Xc = features(cand)
    preds = np.array([t.predict(Xc.values) for t in rf.estimators_])
    res = pd.DataFrame({"Candidate": ["".join(f"{e}{int(v*4)}" for e, v in c.items()) for c in cand],
                        "Predicted ΔG_H* (eV)": preds.mean(0), "Spread (eV)": preds.std(0),
                        "XGBoost (eV)": xgb.predict(Xc), "Precious metal %": 0})
    order = (res["Predicted ΔG_H* (eV)"].abs() + res["Spread (eV)"]).sort_values().index
    st.dataframe(res.loc[order].head(15).round(2), hide_index=True)
    st.caption("Ranked by distance from zero plus spread. These ternaries are extrapolations from a mostly binary dataset. "
               "Stability, other surfaces, coverage and kinetics are not checked, so none is shown to beat platinum.")

    st.markdown("#### Computed alloys closest to zero, without precious metals")
    free = data[[not (PRECIOUS & c.keys()) for c in comps]].copy()
    free["ΔG_H* (eV)"] = free["dE_H_eV"] + CORRECTION
    st.dataframe(free.loc[free["ΔG_H* (eV)"].abs().sort_values().index, ["composition", "ΔG_H* (eV)"]].head(15).round(2),
                 hide_index=True)
    st.caption("Data: Mamun et al., Sci. Data 6, 76 (2019), via Catalysis-Hub. Copy from github.com/Vipinkurian/HER_gen (MIT). "
               "ΔG_H* is estimated as the DFT adsorption energy plus 0.24 eV, using the most stable site per composition.")
