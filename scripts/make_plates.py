import os
import matplotlib.pyplot as plt
import matplotlib.patches as patches

plt.rcParams["font.sans-serif"] = ["DejaVu Sans", "Arial"]

# Plate 1: SB 1 4905 (TM 33947) vs Stud.Pal. 8 1110 (TM 38052)
fig, ax = plt.subplots(figsize=(13, 6.5), dpi=150)
ax.set_xlim(0, 100)
ax.set_ylim(0, 100)
ax.axis("off")

ax.text(50, 95, "Comparison 1: SB I 4905 and Stud.Pal. VIII 1110",
        ha="center", va="center", fontsize=13, fontweight="bold", color="#1a237e")
ax.text(50, 90, "SB 1 4905 (= SB 1 5296, Louvre AF 6580, TM 33947)  <-->  Stud.Pal. 8 1110 (TM 38052)",
        ha="center", va="center", fontsize=10.5, color="#37474f")

# Two columns
rect_l = patches.FancyBboxPatch((3, 15), 44, 68, boxstyle="round,pad=1", facecolor="#f5f7fa", edgecolor="#90a4ae", lw=1.2)
rect_r = patches.FancyBboxPatch((53, 15), 44, 68, boxstyle="round,pad=1", facecolor="#f5f7fa", edgecolor="#90a4ae", lw=1.2)
ax.add_patch(rect_l)
ax.add_patch(rect_r)

ax.text(25, 79, "SB 1 4905 (TM 33947)\nHGV: IV-VII | Arsinoites", ha="center", va="center", fontsize=10, fontweight="bold", color="#0d47a1")
ax.text(75, 79, "Stud.Pal. 8 1110 (TM 38052)\nHGV: VI-VII | Arsinoites", ha="center", va="center", fontsize=10, fontweight="bold", color="#0d47a1")

lines_l = [
    "[1] τῷ ἀδελφ(ῷ) Θετουοῖ [οἰνοπράτῃ]",
    "[2] Κοσμᾶς. παράσχο(υ) Γε[ροντίῳ][ περιχύτῃ]",
    "[3] τοῦ βαλαν(είου) ἀ(πὸ) συνηθ(είας) θ [ἰν(δικτίονος)]",
    "[4] οἴν(ου) κούρ(ια) ϛ μ(όνα), οἴνου",
    "[5] κούρι(α) ἓξ μόν(α). Φαμενὼ[θ ...]"
]
lines_r = [
    "[1] τῷ ἀδελφ(ῷ) Θ[ετουοῖ] οἰν[οπράτῃ ...]",
    "[2] Κοσμᾶς· παράσχο(υ) Γ[εροντίῳ][ περιχύτῃ]",
    "[3] τοῦ βαλαν(είου) ἀ(πὸ) συνηθ(είας) θ [ἰνδ(ικτίονος) ...]",
    "[4] οἴν(ου) κούρ(ια) ϛ μ(όνα) οἴνου [...]",
    "[5] κούρι(α) ἓξ μόν(α) Φαμενὼ[θ ..][ θ ἰνδ.]"
]

y = 66
for ll, lr in zip(lines_l, lines_r):
    ax.text(5, y, ll, ha="left", va="center", fontsize=10.5, family="DejaVu Sans", color="#212121")
    ax.text(55, y, lr, ha="left", va="center", fontsize=10.5, family="DejaVu Sans", color="#212121")
    y -= 10

ax.text(50, 8, "Corpus DF across 67,965 texts: Θετουοῖ (df=1), περιχύτῃ (df=13), κούρια (df=45), Γεροντίῳ (df=80).\nMutual Restorations: SB 1 4905 l.1 <- οἰν[οπράτῃ]; Stud.Pal. 8 1110 l.1 <- Θ[ετουοῖ], l.2 <- Γ[εροντίῳ].",
        ha="center", va="center", fontsize=9.5, color="#1b5e20", fontweight="bold")

plt.tight_layout()
plt.savefig(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "plates", "plate1_sb4905_spp1110.png"), dpi=150)
plt.close()

# Plate 2: Psemenophis son of Pikos 6-Ostracon Dossier & Onomastic Rarity
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5.5), dpi=150)

# Left: Timeline of the 6 ostraca
ostraca = [
    ("O.Bodl. 2 1978 (TM 72654)\nThebes | Private wheat loan", 25.5, "#1565c0"),
    ("O.Camb. 52 (TM 73531)\nUNBEKANNT -> Thebes | Tax receipt", 29.5, "#c62828"),
    ("O.Bodl. 2 1049 (TM 71736)\nThebes | Tax receipt", 31.2, "#1565c0"),
    ("O.Bodl. 2 1050 (TM 71737)\nThebes | Tax receipt", 31.2, "#1565c0"),
    ("O.Minor A 2 (TM 74985)\nUNBEKANNT -> Thebes | Tax receipt", 32.3, "#c62828"),
    ("O.Ont.Mus. 2 78 (TM 75095)\nThebes | 14-37 CE -> ca. 29-32 CE", 30.5, "#ef6c00"),
]
ys = list(range(len(ostraca), 0, -1))
for (lbl, yr, col), yy in zip(ostraca, ys):
    if "14-37" in lbl:
        ax1.plot([14, 37], [yy, yy], color="#ffcc80", lw=6, alpha=0.7, label="Old HGV span (14-37 CE)")
        ax1.plot([29, 32.5], [yy, yy], color=col, lw=6, label="Proposed ca. 29-32 CE")
    ax1.scatter([yr], [yy], color=col, s=90, zorder=5)
    ax1.text(13.5, yy, lbl, ha="right", va="center", fontsize=8.5, color="#212121")

ax1.set_xlim(-5, 40)
ax1.set_ylim(0.3, 6.8)
ax1.set_yticks([])
ax1.set_xlabel("Year (CE) - Reign of Tiberius (14–37 CE)", fontsize=9.5)
ax1.set_title("A. Tiberian Ostraca of Psemenophis son of Pikos", fontsize=11, fontweight="bold")
ax1.axvline(29, color="#78909c", ls="--", lw=1)
ax1.axvline(32.5, color="#78909c", ls="--", lw=1)

# Right: Corpus DF rarity bar chart for Discovery 1, 2, 3 key terms
terms = ["Θετουοῖ\n(Study 1)", "Πιῶλις\n(Study 3)", "Ἀβίλλας\n(Study 3)", "περιχύτῃ\n(Study 1)", "Ψεμενῶφις\n(Study 2)", "Ἰσχυραίνη\n(Study 3)"]
dfs = [1, 7, 7, 13, 14, 25]
colors = ["#2e7d32", "#1565c0", "#1565c0", "#2e7d32", "#c62828", "#1565c0"]
bars = ax2.barh(terms[::-1], dfs[::-1], color=colors[::-1], height=0.55)
for b, df in zip(bars, dfs[::-1]):
    ax2.text(df + 0.6, b.get_y() + b.get_height()/2, f"df = {df} / 67,965 ({100*df/67965:.3f}%)", va="center", fontsize=8.5)
ax2.set_xlim(0, 38)
ax2.set_xlabel("Document Frequency across 67,965 DDbDP Texts", fontsize=9.5)
ax2.set_title("B. Document Frequency across 67,965 DDbDP Texts", fontsize=11, fontweight="bold")

plt.tight_layout()
plt.savefig(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "plates", "plate2_dossier_and_rarity.png"), dpi=150)
plt.close()
print("Saved both plates!")
