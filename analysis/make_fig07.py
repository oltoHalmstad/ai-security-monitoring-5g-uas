"""Fig. 7 (R1): within-domain group means versus zero-shot transfer, all-feature RF. Values from
results/fair_groupwise_comparison.csv (0.998 / 0.599) and results/cross_domain_transfer_results.csv."""
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, numpy as np
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
ROOT = Path(__file__).resolve().parents[1]
FIGDIR = ROOT / "figures" / "manuscript" if (ROOT / "figures" / "manuscript").is_dir() else ROOT / "figures"; FIGDIR.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11})
BLUE, YEL, ORANGE = "#5db3e6", "#ede04c", "#d55e00"
fig, axes = plt.subplots(1, 3, figsize=(15, 5.2), gridspec_kw=dict(width_ratios=[1.2, 1, 1], wspace=0.45))
# a diagram
ax = axes[0]; ax.set_xlim(-0.5, 10); ax.set_ylim(0, 10.8); ax.axis("off"); ax.text(-0.3, 10.4, "a", fontweight="bold", fontsize=14)
for y, col, txt in [(7.0, BLUE, "Synthetic reference\n10,000 rows"), (2.2, YEL, "Co-simulation\n17,779 rows")]:
    ax.add_patch(FancyBboxPatch((2.2, y), 5.6, 2.0, boxstyle="round,pad=0.02", fc=col, ec="k", lw=1.2)); ax.text(5.0, y + 1.0, txt, ha="center", va="center", fontsize=11)
ax.add_patch(FancyArrowPatch((3.0, 9.0), (7.0, 9.0), connectionstyle="arc3,rad=-0.6", arrowstyle="-|>", mutation_scale=16, color="#2a78d6", lw=1.8))
ax.text(5.0, 9.25, "within-domain group CV (mission folds): 0.998", ha="center", color="#2a78d6", fontsize=9.5, bbox=dict(fc="white", ec="none", pad=1))
ax.add_patch(FancyArrowPatch((7.0, 2.2), (3.0, 2.2), connectionstyle="arc3,rad=-0.6", arrowstyle="-|>", mutation_scale=16, color=ORANGE, lw=1.8))
ax.text(5.0, 1.0, "within-domain group CV (run folds): 0.599", ha="center", color=ORANGE, fontsize=9.5)
ax.add_patch(FancyArrowPatch((7.6, 7.0), (7.6, 4.3), connectionstyle="arc3,rad=-0.3", arrowstyle="-|>", mutation_scale=18, color="k", lw=2, ls="--"))
ax.add_patch(FancyArrowPatch((2.4, 4.3), (2.4, 7.0), connectionstyle="arc3,rad=-0.3", arrowstyle="-|>", mutation_scale=18, color="k", lw=2, ls="--"))
ax.text(9.0, 5.6, "zero-shot\n0.413", ha="center", fontweight="bold", fontsize=10); ax.text(1.0, 5.6, "zero-shot\n0.234", ha="center", fontweight="bold", fontsize=10)
ax.text(5.0, 5.6, "all-feature RF, macro-F1\nno target adaptation", ha="center", color="#666", fontsize=9.5)
# b matrix
ax = axes[1]; ax.set_title("b", loc="left", fontweight="bold", fontsize=14)
M = np.array([[0.998, 0.413], [0.234, 0.599]]); ax.imshow(M, cmap="Blues", vmin=0, vmax=1.1)
for i in range(2):
    for j in range(2):
        ax.text(j, i, f"{M[i,j]:.3f}\n{'group CV' if i == j else 'zero-shot'}", ha="center", va="center", color="white" if M[i, j] > 0.55 else "black", fontsize=11)
ax.set_xticks([0, 1], ["synthetic", "co-sim"]); ax.set_yticks([0, 1], ["synthetic", "co-sim"]); ax.xaxis.set_ticks_position("top")
ax.set_xlabel("all-feature RF, macro-F1", color="#666", fontsize=9.5); ax.text(0.5, -0.9, "tested on", ha="center", fontsize=12, transform=ax.transData); ax.set_ylabel("trained on", fontsize=12)
for s in ax.spines.values(): s.set_visible(False)
ax.tick_params(length=0)
# c bars
ax = axes[2]; ax.set_title("c", loc="left", fontweight="bold", fontsize=14)
labels = ["RF\ncomb.", "HGB\ncomb.", "RF\nall", "HGB\nall"]; vals = [0.308, 0.308, 0.413, 0.381]; rec = ["0 / 0", "0 / 0", "0.004 / 0.173", "0.000 / 0.123"]
cols = ["white", "white", "#e39b00", "#e39b00"]
bars = ax.bar(range(4), vals, color=cols, edgecolor="k", hatch=["", "", "//", "//"], width=0.6)
for i, (v, r) in enumerate(zip(vals, rec)):
    ax.text(i, v + 0.012, f"{v:.3f}", ha="center", fontsize=10); ax.text(i, 0.02, r, ha="center", va="bottom", rotation=90, fontsize=8.5, color="white" if cols[i] != "white" else "black")
ax.axhline(0.308, color=ORANGE, ls=":", lw=1.5); ax.text(-0.45, 0.455, "dotted: floor 0.308 (all rows predicted normal)", ha="left", color=ORANGE, fontsize=8.5)
ax.text(-0.45, 0.485, "in-bar text: suspicious / malicious recall", ha="left", color="#666", fontsize=8.5)
ax.set_xticks(range(4), labels); ax.set_ylim(0, 0.5); ax.set_ylabel("Synthetic → co-sim macro-F1"); ax.spines[["top", "right"]].set_visible(False)
fig.savefig(str(FIGDIR / "Fig07.png"), dpi=300, bbox_inches="tight"); print("ok")
