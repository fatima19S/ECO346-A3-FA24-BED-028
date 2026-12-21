"""ECO346 Assignment 3 - remittances (% of GDP). Reg FA24-BED-028 -> k = 28.
Everything is read straight from the course repository (no local copies)."""
import io, requests, pandas as pd, geopandas as gpd, numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm

BASE = "https://raw.githubusercontent.com/rafi-amiruddin/DVTE/main/data/"
def get(path): return requests.get(BASE + path, timeout=60).content

REMIT = "external/wb_remittances_raw/API_BX.TRF.PWKR.DT.GD.ZS_DS2_en_csv_v2_11345.csv"
META  = "external/wb_remittances_raw/Metadata_Country_API_BX.TRF.PWKR.DT.GD.ZS_DS2_en_csv_v2_11345.csv"

world = gpd.read_file(io.BytesIO(get("geo/world_ne110.gpkg")))
raw   = pd.read_csv(io.BytesIO(get(REMIT)), skiprows=4, encoding="utf-8-sig")
meta  = pd.read_csv(io.BytesIO(get(META)), encoding="utf-8-sig")
cty   = pd.read_csv(io.BytesIO(get("countries.csv")))
pop   = pd.read_csv(io.BytesIO(get("wdi_multi.csv")))

# ---------- focus country ----------
N = 28
k = ((N - 1) % 217) + 1
focus = cty.iloc[k - 1]
FOCUS = focus["iso3"]
print(f"\nk = {k}; focus = {focus['country']} ({FOCUS})")

# ================= Q1.1 reshape + remove aggregates =================
raw = raw.loc[:, ~raw.columns.str.startswith("Unnamed")]
years = [c for c in raw.columns if c.isdigit()]
long = raw.melt(id_vars=["Country Name", "Country Code"], value_vars=years,
                var_name="year", value_name="remit")
long["year"] = long["year"].astype(int)

meta = meta.loc[:, ~meta.columns.str.startswith("Unnamed")]
chk = long[["Country Code"]].drop_duplicates().merge(
        meta[["Country Code", "Region"]], on="Country Code", how="left", indicator=True)
print("\n[Q1.1] codes in raw:", chk.shape[0],
      "| matched to metadata:", (chk["_merge"] == "both").sum(),
      "| unmatched:", (chk["_merge"] != "both").sum())

long = long.merge(meta[["Country Code", "Region", "IncomeGroup"]], on="Country Code", how="left")
long = long[long["Region"].notna()].copy()          # aggregates have no Region
n_econ = long["Country Code"].nunique()
v23 = long[(long.year == 2023) & long.remit.notna()]
print(f"[Q1.1] economies remaining: {n_econ} | with a 2023 value: {len(v23)}")

d23 = v23[["Country Code", "remit"]].rename(columns={"Country Code": "code"})

# ================= Q1.2 join on three keys =================
print("\n[Q1.2] map units receiving a value, by key (of", len(world), ")")
res = {}
for key in ["ISO_A3", "ISO_A3_EH", "ADM0_A3"]:
    m = world.merge(d23, left_on=key, right_on="code", how="left")
    res[key] = int(m.remit.notna().sum())
    print(f"   {key:10s}: {res[key]}")
best = max(res, key=res.get)
print("   best key:", best)

# ================= Q1.3 anti-joins =================
m = world.merge(d23, left_on=best, right_on="code", how="left")
map_no_data = m[m.remit.isna()][["ADMIN", "ISO_A3", "ISO_A3_EH", "ADM0_A3", "CONTINENT"]]
data_no_map = d23[~d23.code.isin(world[best])]
print(f"\n[Q1.3] anti-join 1: map units with NO value ({len(map_no_data)}):")
print(map_no_data.to_string(index=False))
names = long[["Country Code", "Country Name"]].drop_duplicates().set_index("Country Code")["Country Name"]
data_no_map = data_no_map.assign(name=data_no_map.code.map(names))
print(f"\n[Q1.3] anti-join 2: countries WITH a 2023 value but NO map unit ({len(data_no_map)}):")
print(data_no_map.to_string(index=False))
print("\n[Q1.3] where ISO_A3 differs from ADM0_A3:")
print(world[world.ISO_A3 != world.ADM0_A3][["ADMIN", "ISO_A3", "ISO_A3_EH", "ADM0_A3"]].to_string(index=False))

# ---- recode the one recoverable key: Kosovo is -99 on the map but XKX at the World Bank ----
world["KEY"] = world[best]
world.loc[world.ADMIN == "Kosovo", "KEY"] = "XKX"
m = world.merge(d23, left_on="KEY", right_on="code", how="left")
n_final = int(m.remit.notna().sum())
print(f"\n[Q1.3] after recoding Kosovo -> XKX: map units with a value = {n_final} of {len(world)}")
print("   unmatched in raw vs metadata:", chk.loc[chk['_merge'] != 'both', 'Country Code'].tolist())

# ================= Q1.4 focus country =================
fv = d23.loc[d23.code == FOCUS, "remit"]
print(f"\n[Q1.4] focus {focus['country']} ({FOCUS}) 2023 value:",
      "no value" if fv.empty else round(float(fv.iloc[0]), 4),
      "| has a map unit:", bool((world.KEY == FOCUS).any()))
fr = long[(long['Country Code'] == FOCUS) & long.year.isin([2013, 2023])][["year", "remit"]]
print(fr.to_string(index=False))

# ---------- plotting helpers ----------
EE, WM = "EPSG:8857", "EPSG:3857"
SRC = "World Bank WDI (BX.TRF.PWKR.DT.GD.ZS)"
def draw(ax, gdf, col, cmap, title, label, norm=None, vmin=None, vmax=None):
    kw = dict(column=col, cmap=cmap, linewidth=0.2, edgecolor="white", legend=True,
              legend_kwds={"label": label, "orientation": "horizontal", "shrink": 0.6, "pad": 0.04},
              missing_kwds={"color": "lightgray", "label": "No data"})
    if norm is not None: kw["norm"] = norm
    else: kw.update(vmin=vmin, vmax=vmax)
    gdf.plot(ax=ax, **kw)
    ax.set_axis_off(); ax.set_title(title, fontsize=10)
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(facecolor="lightgray", edgecolor="gray", label="Gray = no data")],
              loc="lower left", frameon=False, fontsize=8)

noA = m[m.CONTINENT != "Antarctica"].copy()

# ================= Q1.5 Equal Earth map =================
fig, ax = plt.subplots(figsize=(11, 6))
cap = noA.remit.quantile(0.95)       # clip colour scale so the few huge values do not wash out the map
draw(ax, noA.to_crs(EE), "remit", "YlOrRd",
     f"Personal remittances received (% of GDP), 2023\nSource: {SRC}. Projection: Equal Earth (EPSG:8857). Colour scale capped at 95th pct ({cap:.1f}%)",
     "Remittances received, % of GDP", vmin=0, vmax=cap)
fig.savefig("figures/q1_remittances_2023_equal_earth.svg", bbox_inches="tight"); plt.close(fig)

# ================= Q2 projections =================
def shares(crs):
    a = noA.to_crs(crs).geometry.area
    return (a.groupby(noA.CONTINENT).sum() / a.sum() * 100)
tab = pd.DataFrame({"Web Mercator (EPSG:3857) %": shares(WM), "Equal Earth (EPSG:8857) %": shares(EE)}).round(1)
tab["Difference (pp)"] = (tab.iloc[:, 0] - tab.iloc[:, 1]).round(1)
print("\n[Q2.1] continent share of total area (Antarctica excluded)")
print(tab.to_string())
tab.to_csv("figures/q2_area_shares.csv")

fig, axs = plt.subplots(2, 1, figsize=(11, 12))
for ax, crs, nm in [(axs[0], WM, "Web Mercator (EPSG:3857)"), (axs[1], EE, "Equal Earth (EPSG:8857)")]:
    draw(ax, noA.to_crs(crs), "remit", "YlOrRd",
         f"Personal remittances received (% of GDP), 2023. Source: {SRC}\nProjection: {nm}",
         "Remittances received, % of GDP", vmin=0, vmax=cap)
fig.tight_layout(); fig.savefig("figures/q2_mercator_vs_equal_earth.svg", bbox_inches="tight"); plt.close(fig)

# ================= Q3 change 2013 -> 2023 =================
w = long.pivot(index="Country Code", columns="year", values="remit")[[2013, 2023]].dropna()
w["change"] = w[2023] - w[2013]
w["name"] = w.index.map(names)
mc = world.merge(w[["change"]], left_on="KEY", right_index=True, how="left")
on_map = mc[mc.change.notna()]
print("\n[Q3.1] countries with both years (all data):", len(w), "| on the map:", len(on_map))
print("   falls on map:", int((on_map.change < 0).sum()), "| rises:", int((on_map.change > 0).sum()))
top = on_map.sort_values("change")
print("   largest rise :", top.iloc[-1].ADMIN, round(top.iloc[-1].change, 2))
print("   largest fall :", top.iloc[0].ADMIN, round(top.iloc[0].change, 2))
print("   top3 rises:", [(r.ADMIN, round(r.change, 2)) for r in top.iloc[::-1].head(3).itertuples()])
print("   top3 falls:", [(r.ADMIN, round(r.change, 2)) for r in top.head(3).itertuples()])
print("   (all data) falls:", int((w.change < 0).sum()),
      "| max:", w.change.idxmax(), round(w.change.max(), 2), "| min:", w.change.idxmin(), round(w.change.min(), 2))
fc = w.change.get(FOCUS)
print(f"   focus {FOCUS} change:", "no change can be computed" if fc is None or pd.isna(fc) else round(float(fc), 4),
      "| in 2013:", None if FOCUS not in w.index else round(w.loc[FOCUS, 2013], 3))

L = float(on_map.change.abs().max())
fig, ax = plt.subplots(figsize=(11, 6))
draw(ax, mc[mc.CONTINENT != "Antarctica"].to_crs(EE), "change", "RdBu",
     f"Change in personal remittances received, 2013 to 2023 (percentage points of GDP)\nSource: {SRC}. Projection: Equal Earth (EPSG:8857). Midpoint = 0, scale symmetric (+/-{L:.1f})",
     "Change in remittances, pp of GDP (blue = rise, red = fall)", norm=TwoSlopeNorm(vcenter=0, vmin=-L, vmax=L))
fig.savefig("figures/q3_change_2013_2023.svg", bbox_inches="tight"); plt.close(fig)

# ================= Bonus: Dorling cartogram =================
p = pop[pop.year == 2023][["iso3", "pop"]]
d = m[m.CONTINENT != "Antarctica"].merge(p, left_on="KEY", right_on="iso3", how="inner")
d = d[d.remit.notna() & d["pop"].notna()].to_crs(EE).reset_index(drop=True)
xy = np.c_[d.geometry.centroid.x, d.geometry.centroid.y]
r = np.sqrt(d["pop"].values); r = r / r.max() * 900_000
pos = xy.copy()
for _ in range(400):
    moved = False
    for i in range(len(pos)):
        dv = pos[i] - pos; dist = np.hypot(dv[:, 0], dv[:, 1]); need = r[i] + r
        bad = (dist < need) & (np.arange(len(pos)) != i)
        for j in np.where(bad)[0]:
            if dist[j] == 0: dv[j] = np.random.RandomState(i).randn(2); dist[j] = np.hypot(*dv[j])
            push = (need[j] - dist[j]) / 2 * dv[j] / dist[j]
            pos[i] += push; pos[j] -= push; moved = True
    pos += 0.02 * (xy - pos)
    if not moved: break
fig, ax = plt.subplots(figsize=(12, 6.5))
sc = ax.scatter(pos[:, 0], pos[:, 1], s=(r / 900_000 * 40) ** 2 * 3.14, c=d.remit.clip(upper=cap),
                cmap="YlOrRd", edgecolor="k", linewidth=0.3, vmin=0, vmax=cap)
ax.set_aspect("equal"); ax.set_axis_off()
plt.colorbar(sc, ax=ax, orientation="horizontal", shrink=0.5, pad=0.03, label="Remittances received, % of GDP (capped at 95th pct)")
ax.set_title(f"Dorling cartogram: remittances received (% of GDP), 2023; circle area = population 2023\nSource: {SRC}; WDI population. Positions from Equal Earth (EPSG:8857) centroids", fontsize=10)
fig.savefig("figures/bonus_dorling_cartogram.svg", bbox_inches="tight"); plt.close(fig)
print("\n[Bonus] circles:", len(d))
big = d.sort_values("pop", ascending=False).head(6)[["ADMIN", "pop", "remit"]]
print(big.to_string(index=False))
