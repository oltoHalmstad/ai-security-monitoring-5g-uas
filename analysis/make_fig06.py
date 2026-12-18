from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
FIGDIR = ROOT / "figures" / "manuscript" if (ROOT / "figures" / "manuscript").is_dir() else ROOT / "figures"; FIGDIR.mkdir(parents=True, exist_ok=True)
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, numpy as np
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":11})
BLUE, ORANGE, GREY, GREEN, SKY = "#2a78d6", "#d55e00", "#808080", "#009e73", "#56b4e9"
labels = ["combined\nRF","combined\nHGB","all\nRF","all\nHGB"]*2
f1  = [0.925,0.932,0.998,0.998, 0.578,0.597,0.599,0.598]
sd  = [0.005,0.003,0.001,0.001, 0.043,0.061,0.029,0.057]
acc = [0.939,0.944,0.998,0.998, 0.860,0.870,0.868,0.869]
sus = [0.982,0.983,0.996,0.996, 0.276,0.352,0.355,0.353]
mal = [0.838,0.857,0.999,0.999, 0.536,0.571,0.547,0.567]
fig = plt.figure(figsize=(13.7, 9.4))
gs = fig.add_gridspec(2, 2, height_ratios=[1.15, 1], width_ratios=[1.25, 1], hspace=0.55, wspace=0.25)
ax = fig.add_subplot(gs[0, :])
for i in range(8):
    col = BLUE if i < 4 else ORANGE; marker = "o" if i % 2 == 0 else "s"; filled = i % 4 >= 2
    ax.errorbar(i, f1[i], yerr=sd[i], fmt="none", ecolor=col, capsize=4, lw=1.5)
    ax.plot(i, f1[i], marker=marker, ms=12, mfc=(col if filled else "white"), mec=col, mew=1.6)
    ax.plot([i-0.18, i+0.18], [acc[i]]*2, color=GREY, lw=3)
    ax.text(i+0.22, f1[i], f"{f1[i]:.3f}\n± {sd[i]:.3f}", va="center", fontsize=10)
ax.axvline(3.5, color="#bbbbbb", ls="--", lw=1)
ax.annotate("", xy=(7, 0.615), xytext=(3.2, 0.985), arrowprops=dict(arrowstyle="->", color=ORANGE, ls="--", lw=1.6))
ax.text(4.55, 0.74, "−0.400\n(all / HGB)", color=ORANGE, ha="center", fontsize=10)
ax.text(1.5, 0.33, "Synthetic reference — 5 mission-group folds", color=BLUE, ha="center")
ax.text(5.5, 0.33, "Co-simulation — 5 complete-run-group folds", color=ORANGE, ha="center")
ax.set_xticks(range(8), labels); ax.set_ylim(0.28, 1.08); ax.set_xlim(-0.6, 7.9)
ax.set_ylabel("Macro-F1 (mean ± sample SD)"); ax.spines[["top","right"]].set_visible(False)
ax.set_title("a", loc="left", fontweight="bold", fontsize=14)
handles = [Line2D([],[],marker="o",color="k",ls="",ms=9,label="RF"), Line2D([],[],marker="s",color="k",ls="",ms=9,label="HGB"),
           Line2D([],[],marker="s",mfc="white",mec="k",ls="",ms=9,label="combined bundle (17)"), Line2D([],[],marker="s",color="k",ls="",ms=9,label="all set (30)"),
           Line2D([],[],color=GREY,lw=3,label="accuracy (mean)")]
ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=5, frameon=False)
# b heatmap
ax2 = fig.add_subplot(gs[1, 0])
M = np.array([sus, mal])
ax2.imshow(M, cmap="Greys", vmin=0, vmax=1, aspect="auto")
for r in range(2):
    for c in range(8):
        ax2.text(c, r, f"{M[r,c]:.3f}", ha="center", va="center", color="white" if M[r,c] > 0.5 else "black")
ax2.axvline(3.5, color=ORANGE, lw=2.5)
ax2.set_xticks(range(8), ["comb\nRF","comb\nHGB","all\nRF","all\nHGB"]*2); ax2.set_yticks([0,1], ["Suspicious F1\n(pooled)","Malicious F1\n(pooled)"])
ax2.text(1.5, -0.62, "synthetic", color=BLUE, ha="center"); ax2.text(5.5, -0.62, "co-simulation", color=ORANGE, ha="center")
ax2.set_title("b", loc="left", fontweight="bold", fontsize=14); ax2.tick_params(length=0)
for s in ax2.spines.values(): s.set_visible(False)
# c suspicious assignment
ax3 = fig.add_subplot(gs[1, 1])
parts = [(290, GREEN, "..", "predicted suspicious (correct)"), (479, SKY, "", "predicted normal"), (143, ORANGE, "//", "predicted malicious")]
left = 0
for n, col, hatch, lab in parts:
    ax3.barh(0, n, left=left, color=col, hatch=hatch, edgecolor="white" if hatch else col, height=0.5)
    ax3.text(left + n/2, 0, f"{n}\n{n/912*100:.1f}%", ha="center", va="center", fontsize=10, bbox=dict(fc="white", ec="none", alpha=0.85, pad=1.5))
    left += n
ax3.set_xlim(0, 912); ax3.set_ylim(-1.2, 1.0); ax3.set_yticks([])
ax3.set_xlabel("912 suspicious rows (co-sim, all set / HGB)"); ax3.set_title("c", loc="left", fontweight="bold", fontsize=14)
ax3.text(456, 0.6, "recall 0.318 · precision 0.397 · F1 0.353", ha="center")
ax3.spines[["top","right","left"]].set_visible(False)
ax3.legend(handles=[Patch(facecolor=c, hatch=h, edgecolor="white" if h else c, label=l) for _, c, h, l in parts], loc="upper center", bbox_to_anchor=(0.5, -0.32), frameon=False)
fig.savefig(str(FIGDIR / "Fig06.png"), dpi=300, bbox_inches="tight")
print("ok")
