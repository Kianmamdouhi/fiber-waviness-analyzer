# Fiber & Nanofiller Waviness Analyzer

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/Kianmamdouhi/fiber-waviness-analyzer/blob/main/demo.ipynb)
![Python](https://img.shields.io/badge/Python-3.8%2B-blue)
![Dependencies](https://img.shields.io/badge/Dependencies-None-brightgreen)
![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)

An interactive, zero-dependency Python & HTML5 tracing tool for rapidly quantifying **contour length (*l*)**, **straight end-to-end length (*l*<sub>eff</sub>)**, **waviness factor (*u*)**, and **processing-induced breakage** of 1D conductive fillers (CNTs, CNFs, stainless steel fibers, silver nanowires) directly from SEM, TEM, and optical micrographs.

![Fiber Waviness Analyzer Demo](docs/demo.png)

---

## What Is Waviness (*u*) in Polymer Nanocomposites?

In real polymer nanocomposites and short-fiber composites, high-aspect-ratio 1D fillers (CNTs, CNFs, metallic fibers) rarely stay straight after melt mixing, extrusion, or sonication. Instead, they bend and curl inside the polymer matrix.

In analytical micromechanics and electrical conductivity models (such as the Zare–Rhee interphase–tunneling frameworks), this curliness is quantified by the dimensionless **waviness factor (*u*)**:

> **Waviness Factor:** &nbsp;&nbsp; ***u* = *l* / *l*<sub>eff</sub>**

* **Contour Length (*l*):** The true curved arc length of the fiber from tip to tip.
* **Effective Length (*l*<sub>eff</sub>):** The shortest straight-line distance between the two endpoints.
* ***u* = 1.0:** Perfectly straight fiber (no waviness).
* ***u* > 1.0:** Curved or wavy fiber (higher *u* = greater curliness).

### Why Waviness Matters Physically

Waviness directly degrades conductive network formation and effective electrical conductivity in three ways:

1. **Raises the Percolation Threshold (*φ*<sub>p</sub>):** Curling shortens a fiber's spatial reach from *l* down to *l*<sub>eff</sub> = *l* / *u*, shrinking its excluded volume and forcing higher filler loadings to form a spanning network (*φ*<sub>p</sub> ∝ *u* / *l*).
2. **Lowers Effective Filler Conductivity (*σ*<sub>fw</sub>):** Curved conduction paths increase transport length and defect scattering, commonly modeled as *σ*<sub>fw</sub> = *σ*<sub>f</sub> / *u*.
3. **Reduces Inter-Fiber Contact Area (*S*):** Wavy fibers sit farther apart on average than straight fibers of identical contour length, reducing junction contact area and increasing effective network resistance (*R*<sub>eff</sub>).

---

## Why Use This Tool Instead of ImageJ?

Measuring waviness for a statistically valid sample (*N* ≥ 50 fibers) in **ImageJ / Fiji** is slow and error-prone because ImageJ does not compute *l*, *l*<sub>eff</sub>, and *u* in a single stroke.

| Workflow Step | Standard ImageJ / Fiji | Fiber Waviness Analyzer |
| :--- | :--- | :--- |
| **Setup & Installation** | Requires Java runtime + ImageJ installation | **Zero dependencies** (Google Colab or standard Python 3) |
| **Measuring *l* and *l*<sub>eff</sub>** | Requires **two separate traces per fiber** (Freehand/Segmented Line for *l*, then Straight Line for *l*<sub>eff</sub>) | **Single click-and-drag stroke** measures both *l* (green) and *l*<sub>eff</sub> (yellow dashed) simultaneously |
| **Calculating Waviness (*u*)** | Export columns to Excel/Python and pair rows manually | **Computed live** for every fiber (`#id (u=1.xx)`) and aggregated in real time |
| **Hand-Tremor Error** | Freehand tracing inflates contour length via pixel-level mouse jitter | Built-in **Ramer–Douglas–Peucker (RDP) anti-jitter filter** removes tremor without flattening real curves |
| **Batch Statistics** | Manual formulas for *l*<sub>n</sub>, *l*<sub>w</sub>, mean *u*, and breakage % | Instant live dashboard (*l*<sub>n</sub> ± SD, weight-average *l*<sub>w</sub>, mean *l*<sub>eff</sub>, mean *u*, breakage %) |
| **Paper Verification Figure** | Manual ROI overlay flattening | One-click **Save Annotated PNG** + **Download CSV** |

For a 50-fiber micrograph, this reduces measurement time from **~20–30 minutes** to **~2–3 minutes**.

---

## Quick Start

### Option 1: Run in Google Colab (One Click)

Click the **Open in Colab** badge at the top of this page and run the notebook cells—no local installation required.

### Option 2: Run Locally from Terminal

Requires only Python 3 (no `pip install` needed):

```bash
git clone [https://github.com/Kianmamdouhi/fiber-waviness-analyzer.git](https://github.com/Kianmamdouhi/fiber-waviness-analyzer.git)
cd fiber-waviness-analyzer
python fiber_waviness.py path/to/micrograph.png --scale 500 --l0 5000 --unit um
```

* `--scale`: Numeric value printed on the micrograph scale bar (e.g., `500` for `500 μm`, or `100` for `100 nm`).
* `--l0`: Optional initial fiber length before processing (used to compute breakage %; omit or set `0` if unknown).
* `--unit`: Measurement unit label (`um`, `nm`, `mm`).

---

## Step-by-Step Usage Guide

1. **Calibrate the Scale Bar:** Click and drag across your micrograph's scale bar (shown in cyan). You can edit the scale value or *l*<sub>0</sub> anytime in the top boxes.
2. **Trace Fibers:** Hold left-click at one tip of a fiber, smoothly drag along its curve to the opposite tip, and release.
   * **Green solid line** = contour length (*l*)
   * **Yellow dashed line** = straight end-to-end distance (*l*<sub>eff</sub>)
   * **Label** = live `#id (u=1.xx)` readout
3. **Export Results:**
   * Click **Download CSV** to save per-fiber data (`fiber_id`, `l0`, `l_contour`, `l_eff`, `waviness_u`, `breakage_pct`).
   * Click **Save Annotated PNG** to export the traced micrograph for paper figures or supplementary information.

### Tips for Accurate Measurements

* **Use flat/extracted micrographs** (e.g., burn-off optical images or dispersed TEM grids) rather than fractured cross-sections where fibers are partially buried.
* **Skip border-clipped fibers** touching the image edges so average length is not underestimated.
* **Sample size:** Trace *N* ≥ 50 fibers across multiple fields of view for reliable number-average (*l*<sub>n</sub>) and weight-average (*l*<sub>w</sub>) statistics.

---

## References

* Zare, Y., & Rhee, K. Y. (2017). A simple methodology to predict the tunneling conductivity of polymer/CNT nanocomposites by the roles of tunneling distance, interphase and CNT waviness. *RSC Advances*, 7(55), 34912–34921.
* Zare, Y., & Rhee, K. Y. (2018). A simple model for electrical conductivity of polymer carbon nanotubes nanocomposites assuming the filler properties, interphase dimension, network level, interfacial tension and tunneling distance. *Composites Science and Technology*, 155, 252–260.
* Zare, Y., Munir, M. T., Rhee, K. Y., & Park, S.-J. (2025). Decrypting of effective resistance for composites of polymer-carbon nanofiber: An applicable approach to regulate the electrical conductivity. *Journal of Materials Research and Technology*, 38, 2105–2112.
