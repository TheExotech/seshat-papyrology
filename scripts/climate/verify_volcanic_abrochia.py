from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"

ag = pd.read_csv(DATA / "agr_leases_clean.csv")
ann = pd.read_csv(DATA / "annual_doc_counts_clean.csv")
ev = pd.read_csv(DATA / "evolv2k_v4_events.csv")
b21 = pd.read_csv(DATA / "buentgen2021_rmean.csv").rename(columns={"YearCE": "year"})

HIST_YEARS = [y for y in range(-300, 651) if y != 0]
yr_to_idx = {y: i for i, y in enumerate(HIST_YEARS)}

ev_nht = ev[(ev["year"] >= -305) & (ev["year"] <= 650) & (ev["hemi"].isin(["NH", "Tropical"]))]
ev_sh = ev[(ev["year"] >= -305) & (ev["year"] <= 650) & (ev["hemi"] == "SH")]

vssi_3yr = {}
vssi_sh_3yr = {}
for idx, y in enumerate(HIST_YEARS):
    w = [HIST_YEARS[idx - l] for l in (0, 1, 2) if idx - l >= 0]
    vssi_3yr[y] = ev_nht[ev_nht["year"].isin(w)]["vssi"].sum()
    vssi_sh_3yr[y] = ev_sh[ev_sh["year"].isin(w)]["vssi"].sum()

ag["vssi_3yr"] = ag["date_mid"].map(vssi_3yr).fillna(0.0)
ag["vssi_sh_3yr"] = ag["date_mid"].map(vssi_sh_3yr).fillna(0.0)
ag["big10"] = (ag["vssi_3yr"] >= 10.0).astype(int)
ag["sh_any"] = (ag["vssi_sh_3yr"] >= 1.5).astype(int)
ag["half_cent"] = ((ag["date_mid"] // 50) * 50).astype(int)
ag["decade"] = ((ag["date_mid"] // 10) * 10).astype(int)

print(f"Total deduplicated agricultural leases (-300..650 CE): N = {len(ag)}")

print("\n=== 1. DOSE-RESPONSE & SH PLACEBO (-300..650 CE) ===")
bins = [
    ("Non-volcanic (<2.5 Tg)", ag["vssi_3yr"] < 2.5),
    ("Moderate NH/Trop (2.5-10 Tg)", (ag["vssi_3yr"] >= 2.5) & (ag["vssi_3yr"] < 10.0)),
    ("Large NH/Trop (10-20 Tg)", (ag["vssi_3yr"] >= 10.0) & (ag["vssi_3yr"] < 20.0)),
    ("Extreme NH/Trop (>=20 Tg)", ag["vssi_3yr"] >= 20.0),
    ("SH Placebo (>=1.5 Tg)", ag["sh_any"] == 1),
]
for label, mask in bins:
    sub = ag[mask]
    k, n = int(sub["abroch_clause"].sum()), len(sub)
    print(f"  {label:30s}: {k:2d}/{n:3d} ({100.0 * k / n:.1f}%)")

print("\n=== 2. BYZANTINE (301-650 CE) FISHER EXACT TEST ===")
byz = ag[ag["date_mid"] >= 301]
k1 = int(byz[byz["big10"] == 1]["abroch_clause"].sum())
n1 = len(byz[byz["big10"] == 1])
k0 = int(byz[byz["big10"] == 0]["abroch_clause"].sum())
n0 = len(byz[byz["big10"] == 0])
_, p_byz = stats.fisher_exact([[k1, n1 - k1], [k0, n0 - k0]], alternative="greater")
print(f"  Post-VSSI>=10 Tg: {k1}/{n1} ({100*k1/n1:.1f}%) vs Baseline: {k0}/{n0} ({100*k0/n0:.1f}%) | Fisher p = {p_byz:.5f}")

print("\n=== 3. FIXED-EFFECTS LPM REGRESSIONS (1-650 CE) ===")
d_rb = ag[ag["date_mid"] >= 1].copy()
top_nomes = d_rb["nome"].value_counts()
d_rb["nome_fe"] = d_rb["nome"].where(d_rb["nome"].isin(top_nomes[top_nomes >= 10].index), "Other")


def run_lpm(df_sub, fe_col, label):
    x_fe = pd.get_dummies(df_sub[[fe_col, "nome_fe"]].astype(str), drop_first=True, dtype=float)
    x_df = pd.concat([pd.Series(1.0, index=df_sub.index, name="const"), df_sub[["big10", "sh_any"]], x_fe], axis=1)
    keep = [c for c in x_df.columns if c == "const" or x_df[c].std() > 0]
    xm = x_df[keep].values
    y = df_sub["abroch_clause"].values.astype(float)
    beta = np.linalg.lstsq(xm, y, rcond=None)[0]
    resid = y - xm @ beta
    bread = np.linalg.pinv(xm.T @ xm)

    def cl_se(cl_col):
        meat = np.zeros((xm.shape[1], xm.shape[1]))
        g = 0
        for _, idx in pd.Series(range(len(resid))).groupby(df_sub[cl_col].values):
            g += 1
            u = xm[idx.values].T @ resid[idx.values]
            meat += np.outer(u, u)
        n, k = xm.shape
        v = (g / max(1, g - 1)) * ((n - 1) / max(1, n - k)) * (bread @ meat @ bread)
        return np.sqrt(np.maximum(0, np.diag(v)))

    se_y = cl_se("date_mid")
    se_a = cl_se("archive_id")
    p_y = 2 * (1 - stats.norm.cdf(abs(beta[1] / se_y[1])))
    p_a = 2 * (1 - stats.norm.cdf(abs(beta[1] / se_a[1])))
    print(f"  {label:38s}: N={len(df_sub):3d} | b={beta[1]:+.4f} | p_yr={p_y:.5f} | p_arch={p_a:.5f}")


run_lpm(d_rb, "half_cent", "Full 1-650 (50-yr + Nome FE)")
run_lpm(d_rb, "decade", "Full 1-650 (Decade + Nome FE)")
run_lpm(d_rb[d_rb["date_mid"] > 300], "half_cent", "Byzantine 301-650 (50-yr + Nome FE)")
run_lpm(d_rb[d_rb["date_mid"] > 300], "decade", "Byzantine 301-650 (Decade + Nome FE)")
run_lpm(d_rb[d_rb["date_mid"] <= 300], "half_cent", "Roman 1-300 (50-yr + Nome FE)")
run_lpm(d_rb[~d_rb["date_mid"].between(536, 543)], "half_cent", "Excl 536-543 (50-yr + Nome FE)")
run_lpm(d_rb[d_rb["date_span"] == 0], "half_cent", "Exact span==0 (50-yr + Nome FE)")
run_lpm(d_rb[~d_rb["archive_id"].str.contains("dioskoros", na=False)], "half_cent", "Drop Dioskoros (50-yr + Nome FE)")
run_lpm(d_rb[d_rb["collection"] != "p.stras"], "half_cent", "Drop P.Stras (50-yr + Nome FE)")
run_lpm(d_rb[d_rb["nome"] != "Hermopolites"], "half_cent", "Drop Hermopolites (50-yr + Nome FE)")

print("\n=== 4. 10,000-ITERATION CIRCULAR SHIFT PLACEBO (50-YR + NOME FE) ===")
rng = np.random.default_rng(2026)
yrs_ce = np.arange(1, 651)
v_arr = np.array([vssi_3yr[int(y)] for y in yrs_ce])
b_arr = (v_arr >= 10.0).astype(float)
yr_to_pos = {int(y): i for i, y in enumerate(yrs_ce)}
doc_pos = d_rb["date_mid"].map(yr_to_pos).values
x_fe = pd.get_dummies(d_rb[["half_cent", "nome_fe"]].astype(str), drop_first=True, dtype=float)
x_base = pd.concat([pd.Series(1.0, index=d_rb.index), x_fe], axis=1).values
y_vec = d_rb["abroch_clause"].values.astype(float)
p_fe = x_base @ np.linalg.pinv(x_base.T @ x_base) @ x_base.T
y_res = y_vec - p_fe @ y_vec


def fwl_b(x_vec):
    xr = x_vec - p_fe @ x_vec
    d = np.dot(xr, xr)
    return np.dot(xr, y_res) / d if d > 1e-12 else 0.0


b_big = fwl_b(d_rb["big10"].values.astype(float))
b_vssi = fwl_b(d_rb["vssi_3yr"].values.astype(float))
c1, c2 = 0, 0
for _ in range(10000):
    sh = rng.integers(10, 640)
    if fwl_b(np.roll(b_arr, sh)[doc_pos]) >= b_big:
        c1 += 1
    if fwl_b(np.roll(v_arr, sh)[doc_pos]) >= b_vssi:
        c2 += 1
print(f"  big10 p = {c1/10000:.4f}, continuous vssi_3yr p = {c2/10000:.4f}")

print("\n=== 5. TREE-RING TEMPERATURE VALIDATION (BUNTGEN ET AL. 2021, 1-650 CE) ===")
d_t = d_rb.merge(b21, left_on="date_mid", right_on="year", how="left")
t1 = d_t[d_t["abroch_clause"] == 1]["Rmean"].dropna()
t0 = d_t[d_t["abroch_clause"] == 0]["Rmean"].dropna()
t_stat, p_t = stats.ttest_ind(t1, t0, equal_var=False)
print(f"  With abroch_clause (N={len(t1)}): {t1.mean():.3f} C vs Without (N={len(t0)}): {t0.mean():.3f} C | Welch t={t_stat:.2f}, p={p_t:.4f}")

print("\n=== 6. MACRO VOLUME & LEASE SHARE SHIFT (-300..650 CE) ===")
ann_grid = pd.DataFrame({"year": HIST_YEARS}).merge(ann, on="year", how="left").fillna(0)
ann_grid["vssi_3yr"] = ann_grid["year"].map(vssi_3yr).fillna(0.0)
ann_grid["big10"] = (ann_grid["vssi_3yr"] >= 10.0).astype(int)
# Ptolemaic (-300..-31) vs Roman+Byzantine (-30..650) flanking [-10..-1, +4..+10]
for era_name, lo, hi in [("Ptolemaic (-300..-31)", -300, -31), ("Roman+Byz (-30..650)", -30, 650)]:
    evs = sorted(ev_nht[(ev_nht["year"] >= lo) & (ev_nht["year"] <= hi) & (ev_nht["vssi"] >= 10.0)]["year"].tolist())
    # Post [0..2] vs flanking [-10..-1, +4..+10]
    diffs = []
    for ey in evs:
        ie = yr_to_idx[ey]
        post_yrs = [HIST_YEARS[ie + l] for l in (0, 1, 2) if 0 <= ie + l < len(HIST_YEARS)]
        flank_yrs = [HIST_YEARS[ie + l] for l in list(range(-10, 0)) + list(range(4, 11)) if 0 <= ie + l < len(HIST_YEARS)]
        m_post = ann_grid[ann_grid["year"].isin(post_yrs)]["n_docs"].mean()
        m_flank = ann_grid[ann_grid["year"].isin(flank_yrs)]["n_docs"].mean()
        if m_flank > 0:
            diffs.append(np.log((m_post + 0.5) / (m_flank + 0.5)))
    pct = (np.exp(np.mean(diffs)) - 1) * 100
    print(f"  {era_name:24s} (N={len(evs)} eruptions): mean log-change = {np.mean(diffs):+.3f} ({pct:+.1f}%)")

rb_ann = ann_grid[ann_grid["year"] >= -30]
sh_post = rb_ann[rb_ann["big10"] == 1]["n_agr_lease"].sum() / rb_ann[rb_ann["big10"] == 1]["n_docs"].sum() * 1000
sh_base = rb_ann[rb_ann["big10"] == 0]["n_agr_lease"].sum() / rb_ann[rb_ann["big10"] == 0]["n_docs"].sum() * 1000
print(f"  Roman+Byz agr_lease share: {sh_base:.1f}/1k (baseline) -> {sh_post:.1f}/1k (post-VSSI>=10 Tg)")
