# Turek–Hron FSI1, high-order (cubic) solid: final sequence

Data behind `tab:fsi1_ho`.

- **Case:** solids4foam tutorial `TurekHron2006`, FSI1 mesh study, cubic solid, levels 1x, 2x and 4x, to t = 30 s.
- **Build:** solids4foam commit 2134edf0d, OpenFOAM v2512, 8 ranks per run.
- **Interface pressure:** full condition (acceleration and viscous terms), with the viscous term evaluated one-sidedly at sharp edges.
- **Coupling:** IQN-ILS, all-measure test at 1e-5 with an absolute floor of 1e-10 m.

| File | Content |
|---|---|
| `raw/final_<level>.csv` | driver output per level |
| `histories/<level>/` | tip displacement history and driver summary |
| `results_levels.csv` | steady values (SI units) and differences in % |

In `results_levels.csv`, `final` is the sequence reported in the paper and `FF` is the Featflow finest level. `filter45_on` and `unfiltered` are earlier builds with and without the one-sided treatment at sharp edges, kept as a sensitivity check.

The driver's `pass` flag is false on 1x only because no reference tolerance is defined for that level on its own.
