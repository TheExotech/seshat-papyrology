# Study 6: Astronomical Verification of `P.Narm. 2006 22` (`DDB 128764`)

## 1. Background

An ephemeris sweep using `pyephem` (`epoch=dt`, 2-day sampling, `+-3 deg` sign-cusp tolerance) across 456 `DCLP` astronomical/horoscopic entries, 179 astronomical tables, and all 69 genuine `DDB` horoscopes confirmed that every valid horoscope with sufficient planetary data is already dated in HGV, Neugebauer & Van Hoesen (*Greek Horoscopes*), or Alexander Jones (*Astronomical Papyri from Oxyrhynchus*).

However, the sweep provided an explicit quantitative test of **`P.Narm. 2006 22`** (`DDB 128764`, Narmouthis ostracon, paleographically dated `"II - III"` / `101-300 CE`, edited by Georges Nachtergael 2010 with HGV note `Schultext (?)`):

```greek
1 Σελ[ήνη ...]
2 Κρό(νος) Τα[ύρῳ, ...]
3 [...] Ἰχθύ(σιν)Ἰκθύ(σιν), Ἄρ(ης) Λέ[οντι,]
4 Ἑρμῆς Τοξότῃ,
5 Ὡρ(οσκόπος) Ἰχθύσι.
```

---

## 2. Ephemeris Results (`200 BCE` to `600 CE`)

- **No Solutions in `100 BCE - 500 CE`:** Zero dates satisfy `Saturn in Taurus (30-60 deg)`, `Mars in Leo (120-150 deg)`, `Mercury in Sagittarius (240-270 deg)`, and `[Jupiter, Venus, or Sun] in Pisces (330-360 deg)`.
- **Closest Approach in `"II - III"` (`101-300 CE`):** On **`148-01-01 CE`**, minimax error remains **`15.36 deg`** (Jupiter at `14.6 deg` Aries, Saturn outside Taurus).
- **Years Where Saturn, Mars, and Mercury Align (`57`, `87`, `117`, `292`, `322 CE`):** Jupiter sits at `121 deg`, `14 deg`, `210 deg`, `44 deg`, and `233 deg` respectively, far from Pisces. Sun and Venus cannot occupy Pisces while Mercury is in Sagittarius (`>= 60 deg` separation exceeds Mercury's ~28 deg maximum solar elongation).
- **Moon Alternative Rejected:** Even restoring `Σελ(ήνη)` in line 3 contradicts line 1 (`Σελ[ήνη]`) and likewise yields zero solutions in `101-300 CE`.
- **Late Boundary Caveat (`527-12-15..16 CE`):** Outside the paleographic range (`227+` years after `"II - III"`), `527-12-15..16 CE` places Saturn in Taurus, Mars in Leo, Mercury in Sagittarius, and Jupiter at `328.38 deg` tropical (`1.62 deg` short of Pisces `330 deg`). Because Egyptian sidereal tables around 527 CE apply negative tropical-to-sidereal corrections (`-2 deg` to `-5 deg`, shifting Jupiter backward into Aquarius) and the script is `"II - III"`, `527 CE` does not rescue the ostracon as a real nativity.

This computation quantitatively substantiates Nachtergael's HGV remark `Schultext (?)` as a fabricated pedagogical planetary exercise.

- Verification plot: [`plates/plate_128764_ephemeris_refutation.png`](../plates/plate_128764_ephemeris_refutation.png)
