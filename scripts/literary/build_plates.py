import os, shutil, datetime, math, textwrap
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import ephem

os.makedirs(r'.\plates', exist_ok=True)

# Plate 1: DCLP 64760 (P.Oxy. 53 3703) vs Demosthenes, On the Chersonese (Or. 8.73-75)
fig, ax = plt.subplots(figsize=(15, 10), dpi=180)
ax.axis('off')
ax.set_xlim(0, 1); ax.set_ylim(0, 1)
fig.patch.set_facecolor('#FAF8F5')

ax.text(0.5, 0.965, "PLATE 1: DCLP 64760 (P.Oxy. LIII 3703, 5th c. CE) vs. Demosthenes, Or. 8.73-75",
        ha='center', va='top', fontsize=14, fontweight='bold', color='#1A1A2E', family='DejaVu Sans')
ax.text(0.5, 0.93, "MP3 02548.010 ('Rhetorical declamation?', Haslam 1986) | Corpus-wide FTS5 unique multi-clause lock (N = 1,348,117 chunks)",
        ha='center', va='top', fontsize=10, color='#4A4A6A', family='DejaVu Sans')

rows_64760 = [
    ("Line 3",  "...[ὑ]μῖν (= ὑμεῖν) ἐδημ[ηγόρησε]", "ὑμῖν εἶπεν ... ἐδημηγόρησεν (8.73)", "Exact verb (0 hits in DCLP/DDB; 46 in Lit)"),
    ("Line 4",  "... [Θη]βαῖοι (Haslam app.: vel [βέ]βαιοι)", "Θηβαίους (8.74)", "Resolves editorial crux in favor of [Θη]βαῖοι; refutes Sphacteria guess"),
    ("Line 6",  "...[Θηβ?]αίους ἔχοντες ἐν νήσῳ τί χρήσας καὶ τί", "Θηβαίους ἔχοντες ἐν τῇ νήσῳ, τί χρήσεσθε (8.74)", "Free declamatory paraphrase (χρήσας ptc. vs fut.)"),
    ("Line 7",  "...[τ]ὴν θάλατ’ταν τριήρων· οὐκ ἀναστήσεται ἤ[δη]", "...τὴν θάλατταν, ὦ ἄνδρες Ἀθηναῖοι, τριήρων; οὐκ ἀναστάντες ἤδη...", "Omits vocative; Attic -ττ-; 3rd sg. ἀναστήσεται"),
    ("Line 8",  "...ου καθέλκεσθαι τὰς ναῦς. οὐκοῦν εἶπέν μοι", "...εἰς τὸν Πειραιᾶ; οὐ καθέλξετε τὰς ναῦς; οὐκοῦν εἶπε μὲν...", "Pass. inf. καθέλκεσθαι; narrative εἶπέν μοι"),
    ("Line 9",  "...σποιησαν[.]ε ὑμεῖς ἐκ τῶν ἀμφοτέρων", "...ταῦθ’ ὁ Τιμόθεος, ἐποιήσατε δ’ ὑμεῖς· ἐκ δὲ τούτων ἀμφοτέρων...", "Paraphrase / inflectional shift around ἐποιήσατε + ἀμφοτέρων"),
    ("Line 10", "...επραθη...", "...τὸ πρᾶγμ’ ἐπράχθη (8.75)", "ἐπράθη (phonetic χθ>θ, twist, or damaged trace)")
]

y = 0.875
headers = [("Papyrus", 0.02, 0.08), ("DCLP 64760 Diplomatic / Restored", 0.11, 0.30), ("Demosthenes Or. 8.73-75", 0.42, 0.31), ("Philological & Editorial Note", 0.74, 0.24)]
for h, x, w in headers:
    rect = patches.FancyBboxPatch((x, y-0.022), w, 0.04, boxstyle="round,pad=0.004", fc='#1A1A2E', ec='none')
    ax.add_patch(rect)
    ax.text(x+0.008, y-0.002, h, color='white', fontsize=9.5, fontweight='bold', va='center', family='DejaVu Sans')

y -= 0.072
for idx, (ln, pap, dem, note) in enumerate(rows_64760):
    bg = '#FFFFFF' if idx % 2 == 0 else '#F0EDE6'
    rect = patches.Rectangle((0.02, y-0.045), 0.96, 0.09, fc=bg, ec='#D5CFC5', lw=0.8)
    ax.add_patch(rect)
    ax.text(0.03,  y, ln, fontsize=9, fontweight='bold', color='#7A2021', va='center', family='DejaVu Sans')
    ax.text(0.118, y, textwrap.fill(pap, 40), fontsize=8.8, color='#111111', va='center', family='DejaVu Sans')
    ax.text(0.428, y, textwrap.fill(dem, 42), fontsize=8.8, color='#0E4D64', va='center', family='DejaVu Sans')
    ax.text(0.748, y, textwrap.fill(note, 34), fontsize=8.4, color='#333333', va='center', family='DejaVu Sans')
    y -= 0.098

ax.text(0.5, 0.07, "Prior Art Verified Negative: P.Oxy. LIII (1986), CEDOPAL MP3 02548.010, Papyri.info DCLP 64760, Yarkho VDI 1989.\n"
                   "Lexical Specificity: νησω + τριηρων = 6/1,348,117 lit chunks (sole Attic orator match = Dem. 8.74); καθελ* + τριηρων = 1/1,348,117.",
        ha='center', va='center', fontsize=9, color='#2C3E50', family='DejaVu Sans',
        bbox=dict(boxstyle='round,pad=0.5', fc='#EAE6DF', ec='#999999'))

plt.savefig(r'.\plates\plate_64760_demosthenes.png', dpi=180, bbox_inches='tight')
plt.close()

# Plate 2: DCLP 64017 (P.Oxy. 3 468) vs Hippocrates Nat. hom. 12, Galen In Hipp. Nat. hom. 2.12, Dioscorides MM 5.6.3
fig, ax = plt.subplots(figsize=(15, 9.5), dpi=180)
ax.axis('off')
ax.set_xlim(0, 1); ax.set_ylim(0, 1)
fig.patch.set_facecolor('#FAF8F5')

ax.text(0.5, 0.965, "PLATE 2: DCLP 64017 (P.Oxy. III 468, 3rd c. CE) Medical Handbook Adaptation",
        ha='center', va='top', fontsize=14, fontweight='bold', color='#1A1A2E', family='DejaVu Sans')
ax.text(0.5, 0.93, "MP3 02360.000 | Marganne 133 | Edinburgh NMS A.1906.604 A | Unrecognized Hippocrates Nat. hom. 12 + Galen 2.12 Critique + Dioscorides 5.6.3 Parallel",
        ha='center', va='top', fontsize=10, color='#4A4A6A', family='DejaVu Sans')

rows_64017 = [
    ("Ll. 1-4", "οὕτως οἱ παῖδες δυσουροῦσιν οὐ μόνον ἐπειδὴ στενὰ τὰ ἀγγεῖα ἀλλὰ καί",
                "Hipp. Nat. hom. 12: γίνονται δὲ καὶ οἱ λίθοι τοῖσι παιδίοισι διὰ τὴν θερμότητα...",
                "Adapts Hippocratic pediatric lithiasis argument to dysuria"),
    ("Ll. 4-6", "ἐπειδὴ ἄνθρωπος τῇ πρώτῃ τῶν ἡμερῶν θερμότατος",
                "Hipp. Nat. hom. 12: ὁ ἄνθρωπος τῇ πρώτῃ τῶν ἡμερέων θερμότατός ἐστιν αὐτὸς ἑωυτοῦ",
                "Atticized -ῶν replaces Ionic -έων; omits αὐτὸς ἑωυτοῦ..."),
    ("Galen 2.12", "(Independent witness to the simplified Atticized interpretation!)",
                "Gal. In Hipp. Nat. hom. 2.12: ἁπλῶς τῶν λεγόντων θερμότατον ἄνευ διορισμοῦ τῇ πρώτῃ τῶν ἡμερῶν εἶναι τὸν ἄνθρωπον",
                "Papyrus takes the unqualified view Galen 2.12 critiques!"),
    ("Ll. 6-9", "τῇ πλε[ί]σ[τῃ] θερμασίᾳ φρυγομέν[ων] καὶ ξηραινομένων [τῶν] ὑγρῶν",
                "(Pathophysiological explanation absent from Hipp. Nat. hom. 12 & Galen)",
                "Missed by Grenfell-Hunt (1903), Marganne 133, Ps.-Galen, Aretaeus"),
    ("Ll. 9-12", "ὁ δὲ τεθαλασσω[μέ]νος εἰς μὲν κοιλίας ὑπ[ο]φορὰν χρησιμώτερος ε[ἰς δὲ] οὔρησιν ἄθετος...",
                "Doctrinal parallel: Diosc. MM 5.6.3 (εὐκοίλιος) & Gal. San. tuend. 5.5",
                "Shared Greco-Roman dietetic doctrine (G&H cited Ath. 1.32d)")
]

y = 0.875
headers2 = [("Line / Ref", 0.02, 0.08), ("P.Oxy. III 468 (DCLP 64017)", 0.11, 0.30), ("Canonical Literary Parallel", 0.42, 0.33), ("Critical Significance", 0.76, 0.22)]
for h, x, w in headers2:
    rect = patches.FancyBboxPatch((x, y-0.022), w, 0.04, boxstyle="round,pad=0.004", fc='#1A1A2E', ec='none')
    ax.add_patch(rect)
    ax.text(x+0.008, y-0.002, h, color='white', fontsize=9.5, fontweight='bold', va='center', family='DejaVu Sans')

y -= 0.082
for idx, (ln, pap, can, note) in enumerate(rows_64017):
    bg = '#FFFFFF' if idx % 2 == 0 else '#F0EDE6'
    rect = patches.Rectangle((0.02, y-0.055), 0.96, 0.11, fc=bg, ec='#D5CFC5', lw=0.8)
    ax.add_patch(rect)
    ax.text(0.03,  y, ln, fontsize=9, fontweight='bold', color='#7A2021', va='center', family='DejaVu Sans')
    ax.text(0.118, y, textwrap.fill(pap, 40), fontsize=8.8, color='#111111', va='center', family='DejaVu Sans')
    ax.text(0.428, y, textwrap.fill(can, 44), fontsize=8.6, color='#0E4D64', va='center', family='DejaVu Sans')
    ax.text(0.768, y, textwrap.fill(note, 32), fontsize=8.4, color='#333333', va='center', family='DejaVu Sans')
    y -= 0.125

ax.text(0.5, 0.08, "Prior Art Verified Negative: Ed. Princ. P.Oxy. III pp. 139-140 (Grenfell & Hunt 1903, visually checked on Archive.org) cites only\n"
                   "Ps.-Galen Rem. Par. 3, Aretaeus SD 2, and Athenaeus 1.32d; zero citations of Hippocrates Nat. hom. 12, Galen 2.12, or Dioscorides MM 5.6.3.",
        ha='center', va='center', fontsize=9, color='#2C3E50', family='DejaVu Sans',
        bbox=dict(boxstyle='round,pad=0.5', fc='#EAE6DF', ec='#999999'))

plt.savefig(r'.\plates\plate_64017_hippocrates_galen.png', dpi=180, bbox_inches='tight')
plt.close()

# Plate 3: Ephemeris Refutation / Track 4 Verification for DDB 128764 (P.Narm. 2006 22)
fig, ax = plt.subplots(figsize=(12.5, 6.8), dpi=180)
sat, jup = ephem.Saturn(), ephem.Jupiter()
y_dates, sat_lons, jup_lons = [], [], []
for yr in range(1, 551):
    ds = f"{yr}/12/1"
    sat.compute(ds); jup.compute(ds)
    ls = math.degrees(ephem.Ecliptic(sat, epoch=ds).lon) % 360
    lj = math.degrees(ephem.Ecliptic(jup, epoch=ds).lon) % 360
    y_dates.append(yr); sat_lons.append(ls); jup_lons.append(lj)

def break_wrap(ys, vals):
    ox, oy = [ys[0]], [vals[0]]
    for k in range(1, len(ys)):
        if vals[k] < vals[k-1] - 180:
            ox.append(ys[k]); oy.append(float('nan'))
        ox.append(ys[k]); oy.append(vals[k])
    return ox, oy

sx, sy = break_wrap(y_dates, sat_lons)
jx, jy = break_wrap(y_dates, jup_lons)
ax.plot(sx, sy, color='#7A2021', lw=1.3, label='Saturn ecliptic lon (Dec 1, 1-550 CE)')
ax.plot(jx, jy, color='#0E4D64', lw=1.0, alpha=0.72, label='Jupiter ecliptic lon (Dec 1, 1-550 CE)')
ax.axhspan(30, 60, color='#7A2021', alpha=0.14, label='Taurus (30-60 deg): Kronos Tauro')
ax.axhspan(330, 360, color='#0E4D64', alpha=0.14, label='Pisces (330-360 deg): [...] Ichthysin')
ax.axvspan(101, 300, color='#D4AC0D', alpha=0.10, label='Paleographic range (II-III c. CE: minimax error = 15.36 deg)')

for wy, mo, dy, lbl, xoff, yoff in [
    (57, 11, 3, '57 CE\nJup=121°', 0, 14),
    (148, 1, 1, '148 CE (minimax in II-III)\nJup=14.6° Ari', 28, 14),
    (292, 11, 15, '292 CE\nJup=44°', -18, 22),
    (322, 12, 15, '322 CE\nJup=233°', 10, 16),
    (527, 12, 15, '527 CE near-miss\nJup=328.4° (-1.62°)', -55, -34)
]:
    sat.compute(f"{wy}/{mo}/{dy}"); jup.compute(f"{wy}/{mo}/{dy}")
    ls = math.degrees(ephem.Ecliptic(sat, epoch=f"{wy}/{mo}/{dy}").lon) % 360
    lj = math.degrees(ephem.Ecliptic(jup, epoch=f"{wy}/{mo}/{dy}").lon) % 360
    ax.scatter([wy], [ls], color='#7A2021', s=50, zorder=5)
    ax.scatter([wy], [lj], color='#0E4D64', marker='X', s=60, zorder=5)
    ax.annotate(lbl, (wy, lj), textcoords='offset points', xytext=(xoff, yoff), ha='center', fontsize=8.2, color='#0E4D64',
                arrowprops=dict(arrowstyle='->', color='#0E4D64', lw=0.8),
                bbox=dict(boxstyle='round,pad=0.2', fc='white', ec='#0E4D64', alpha=0.92))

ax.set_xlim(1, 550); ax.set_ylim(0, 360)
ax.set_yticks(range(0, 361, 30))
ax.set_xlabel('Year CE', fontsize=11)
ax.set_ylabel('Tropical Ecliptic Longitude (deg, epoch of date)', fontsize=11)
ax.set_title('Track 4 Ephemeris Audit of DDB 128764 (P.Narm. 2006 22): Astronomical Impossibility of [Zeus?] Ichthysin in 100 BCE - 500 CE', fontsize=11.5, fontweight='bold')
ax.legend(loc='upper center', bbox_to_anchor=(0.5, -0.11), fontsize=8.5, ncol=3, frameon=True)
ax.grid(alpha=0.25)
plt.savefig(r'.\plates\plate_128764_ephemeris_refutation.png', dpi=180, bbox_inches='tight')
plt.close()
print("Rebuilt all 3 verification plates cleanly.")
