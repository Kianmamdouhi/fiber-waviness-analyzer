"""
Fiber & Nanofiller Waviness Analyzer
------------------------------------
Interactive freehand tracing tool for measuring contour length (l),
end-to-end effective length (l_eff), waviness factor (u = l / l_eff),
and processing-induced breakage from SEM, TEM, and optical micrographs.

Works in:
  1. Google Colab / Jupyter Notebook (inline interactive canvas)
  2. Local Python / Terminal (opens automatically in your default web browser)

Dependencies: Python 3 standard library only (zero external packages required).
"""

import argparse
import base64
import os
import tempfile
import webbrowser


HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>Fiber &amp; Nanofiller Waviness Analyzer</title>
  <style>
    body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; margin: 16px; background: #f8fafc; color: #0f172a; }
    .card { border: 1px solid #cbd5e1; padding: 14px; border-radius: 10px; background: #ffffff; max-width: 1200px; margin: 0 auto; box-shadow: 0 1px 3px rgba(0,0,0,0.06); }
    .row { margin-bottom: 10px; display: flex; flex-wrap: wrap; gap: 10px; align-items: center; }
    label { font-size: 13px; font-weight: 600; }
    input[type="number"] { width: 82px; padding: 4px 6px; margin-left: 4px; border: 1px solid #94a3b8; border-radius: 4px; }
    button { padding: 7px 12px; color: #fff; border: none; border-radius: 5px; cursor: pointer; font-size: 13px; font-weight: 600; }
    button:hover { opacity: 0.9; }
    #btnScale { background: #0284c7; }
    #btnUndo { background: #d97706; }
    #btnClear { background: #dc2626; }
    #btnCSV { background: #0f172a; }
    #btnPNG { background: #15803d; }
    #statusBox { margin-bottom: 8px; font-weight: 600; font-size: 14px; color: #0369a1; }
    #fiberCanvas { max-width: 100%; border: 1px solid #334155; cursor: crosshair; touch-action: none; display: block; }
    #summaryBox { margin-top: 10px; padding: 10px 12px; background: #f1f5f9; border-radius: 6px; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 13px; line-height: 1.65; }
  </style>
</head>
<body>
  <div class="card">
    <div class="row">
      <label>Scale Bar (__UNIT__):
        <input id="inScale" type="number" step="any" value="__SCALE_VAL__">
      </label>
      <label>Original Length l0 (__UNIT__):
        <input id="inL0" type="number" step="any" value="__L0_VAL__">
      </label>
      <label title="Ramer-Douglas-Peucker tolerance to remove hand-shake jitter without flattening true curves">
        Anti-Jitter (px):
        <input id="inSmooth" type="number" step="0.5" min="0" max="10" value="1.5">
      </label>
    </div>

    <div class="row">
      <button id="btnScale">1. Set Scale Bar</button>
      <button id="btnUndo">Undo Last Fiber</button>
      <button id="btnClear">Clear All</button>
      <button id="btnCSV">Download CSV</button>
      <button id="btnPNG">Save Annotated PNG</button>
    </div>

    <div id="statusBox">
      STEP 1: Click and drag across the __SCALE_VAL__ __UNIT__ scale bar.
    </div>

    <canvas id="fiberCanvas"></canvas>

    <div id="summaryBox">
      No fibers measured yet. Tip: Skip fibers cut off by the image borders to avoid underestimating length.
    </div>
  </div>

  <script>
  (function() {
    const unit = "__UNIT__";
    const fileStem = "__FILE_STEM__";
    const canvas = document.getElementById("fiberCanvas");
    const ctx = canvas.getContext("2d");
    const statusBox = document.getElementById("statusBox");
    const summaryBox = document.getElementById("summaryBox");
    const inScale = document.getElementById("inScale");
    const inL0 = document.getElementById("inL0");
    const inSmooth = document.getElementById("inSmooth");

    let mode = "scale";
    let isDrawing = false;
    let scalePts = [];
    let scalePxLen = null;
    let unitPerPx = null;
    let activeStroke = [];
    let fibers = [];

    const img = new Image();
    img.onload = () => {
      canvas.width = img.naturalWidth;
      canvas.height = img.naturalHeight;
      redraw();
    };
    img.src = "data:__MIME__;base64,__IMAGE_B64__";

    const dist = (a, b) => Math.hypot(a.x - b.x, a.y - b.y);
    const getScaleVal = () => parseFloat(inScale.value) || 0;
    const getL0 = () => parseFloat(inL0.value) || 0;
    const getEpsilon = () => parseFloat(inSmooth.value) || 0;

    function getCanvasPt(e) {
      const rect = canvas.getBoundingClientRect();
      return {
        x: (e.clientX - rect.left) * (canvas.width / rect.width),
        y: (e.clientY - rect.top) * (canvas.height / rect.height)
      };
    }

    function perpendicularDist(pt, start, end) {
      const dx = end.x - start.x;
      const dy = end.y - start.y;
      const mag = Math.hypot(dx, dy);
      if (mag === 0) return dist(pt, start);
      return Math.abs(dy * pt.x - dx * pt.y + end.x * start.y - end.y * start.x) / mag;
    }

    // Ramer-Douglas-Peucker curve simplification removes hand tremor without flattening bends
    function simplifyRDP(pts, epsilon) {
      if (pts.length < 3 || epsilon <= 0) return pts.slice();
      let maxDist = 0, idx = 0;
      for (let i = 1; i < pts.length - 1; i++) {
        const d = perpendicularDist(pts[i], pts[0], pts[pts.length - 1]);
        if (d > maxDist) { idx = i; maxDist = d; }
      }
      if (maxDist > epsilon) {
        const left = simplifyRDP(pts.slice(0, idx + 1), epsilon);
        const right = simplifyRDP(pts.slice(idx), epsilon);
        return left.slice(0, -1).concat(right);
      }
      return [pts[0], pts[pts.length - 1]];
    }

    function computeFiber(rawPts) {
      const cleanPts = simplifyRDP(rawPts, getEpsilon());
      let lPx = 0;
      for (let i = 1; i < cleanPts.length; i++) lPx += dist(cleanPts[i - 1], cleanPts[i]);
      const leffPx = dist(cleanPts[0], cleanPts[cleanPts.length - 1]);
      if (leffPx < 3) return null;
      return {
        rawPts: rawPts,
        pts: cleanPts,
        lPx: lPx,
        leffPx: leffPx,
        l: unitPerPx ? lPx * unitPerPx : 0,
        leff: unitPerPx ? leffPx * unitPerPx : 0,
        u: Math.max(1.0, lPx / leffPx)
      };
    }

    function recalibrate() {
      const sVal = getScaleVal();
      if (!scalePxLen || sVal <= 0) return;
      unitPerPx = sVal / scalePxLen;
      fibers.forEach(f => {
        f.l = f.lPx * unitPerPx;
        f.leff = f.leffPx * unitPerPx;
      });
      statusBox.style.color = "#15803d";
      statusBox.innerText =
        `Calibrated: ${scalePxLen.toFixed(1)} px = ${sVal} ${unit} (${unitPerPx.toFixed(4)} ${unit}/px). ` +
        `STEP 2: Hold left-click and trace smoothly along each fiber from tip to tip.`;
      updateSummary();
    }

    function redraw() {
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      ctx.drawImage(img, 0, 0);

      if (scalePts.length > 0) {
        ctx.strokeStyle = "#06b6d4";
        ctx.lineWidth = 3;
        ctx.beginPath();
        ctx.moveTo(scalePts[0].x, scalePts[0].y);
        if (scalePts.length === 2) ctx.lineTo(scalePts[1].x, scalePts[1].y);
        ctx.stroke();
        scalePts.forEach(p => {
          ctx.fillStyle = "#06b6d4";
          ctx.beginPath();
          ctx.arc(p.x, p.y, 5, 0, 2 * Math.PI);
          ctx.fill();
        });
      }

      fibers.forEach((f, i) => {
        ctx.strokeStyle = "#16a34a";
        ctx.lineWidth = 2.6;
        ctx.beginPath();
        f.pts.forEach((p, j) => (j === 0 ? ctx.moveTo(p.x, p.y) : ctx.lineTo(p.x, p.y)));
        ctx.stroke();

        ctx.strokeStyle = "#eab308";
        ctx.lineWidth = 1.6;
        ctx.setLineDash([5, 4]);
        ctx.beginPath();
        ctx.moveTo(f.pts[0].x, f.pts[0].y);
        ctx.lineTo(f.pts[f.pts.length - 1].x, f.pts[f.pts.length - 1].y);
        ctx.stroke();
        ctx.setLineDash([]);

        const label = `#${i + 1} (u=${f.u.toFixed(2)})`;
        ctx.font = "bold 13px sans-serif";
        ctx.lineWidth = 3;
        ctx.strokeStyle = "rgba(15, 23, 42, 0.85)";
        ctx.strokeText(label, f.pts[0].x + 5, f.pts[0].y - 5);
        ctx.fillStyle = "#fde047";
        ctx.fillText(label, f.pts[0].x + 5, f.pts[0].y - 5);
      });

      if (activeStroke.length > 0) {
        ctx.strokeStyle = "#f97316";
        ctx.lineWidth = 2.5;
        ctx.beginPath();
        activeStroke.forEach((p, j) => (j === 0 ? ctx.moveTo(p.x, p.y) : ctx.lineTo(p.x, p.y)));
        ctx.stroke();
      }
    }

    function updateSummary() {
      if (fibers.length === 0) {
        summaryBox.innerHTML = "No fibers measured yet. Tip: Skip fibers cut off by the image borders.";
        return;
      }
      const n = fibers.length;
      const l0 = getL0();
      const meanL = fibers.reduce((s, f) => s + f.l, 0) / n;
      const stdL = Math.sqrt(fibers.reduce((s, f) => s + Math.pow(f.l - meanL, 2), 0) / n);
      const weightL = fibers.reduce((s, f) => s + f.l * f.l, 0) / fibers.reduce((s, f) => s + f.l, 0);
      const meanLeff = fibers.reduce((s, f) => s + f.leff, 0) / n;
      const meanU = fibers.reduce((s, f) => s + f.u, 0) / n;
      const stdU = Math.sqrt(fibers.reduce((s, f) => s + Math.pow(f.u - meanU, 2), 0) / n);
      const ratioU = meanL / meanLeff;
      const breakageStr = l0 > 0 ? `${((1 - meanL / l0) * 100).toFixed(1)}%` : "N/A";

      summaryBox.innerHTML =
        `<b>N = ${n} fibers</b> | Original l0 = ${l0 > 0 ? l0 + " " + unit : "Not set"}<br>` +
        `Number-avg contour length (l_n) = <b>${meanL.toFixed(2)} &plusmn; ${stdL.toFixed(2)} ${unit}</b> | ` +
        `Weight-avg (l_w) = <b>${weightL.toFixed(2)} ${unit}</b> | Breakage = <b>${breakageStr}</b><br>` +
        `Mean straight length (l_eff) = ${meanLeff.toFixed(2)} ${unit} | ` +
        `Mean waviness (u) = <b>${meanU.toFixed(3)} &plusmn; ${stdU.toFixed(3)}</b> (l_n / l_eff = ${ratioU.toFixed(3)})`;
    }

    canvas.addEventListener("pointerdown", (e) => {
      if (e.button !== 0) return;
      const pt = getCanvasPt(e);
      if (mode === "scale") {
        if (scalePts.length >= 2) scalePts = [];
        scalePts.push(pt);
        isDrawing = true;
      } else {
        if (!unitPerPx) { alert("Please calibrate the scale bar first."); return; }
        isDrawing = true;
        activeStroke = [pt];
      }
      redraw();
    });

    canvas.addEventListener("pointermove", (e) => {
      if (!isDrawing) return;
      const pt = getCanvasPt(e);
      if (mode === "scale") {
        if (scalePts.length === 1) scalePts.push(pt);
        else scalePts[1] = pt;
        redraw();
      } else {
        const last = activeStroke[activeStroke.length - 1];
        if (dist(pt, last) >= 2.0) {
          activeStroke.push(pt);
          redraw();
        }
      }
    });

    function finishStroke() {
      if (!isDrawing) return;
      isDrawing = false;
      if (mode === "scale") {
        if (scalePts.length === 2 && dist(scalePts[0], scalePts[1]) > 5) {
          scalePxLen = dist(scalePts[0], scalePts[1]);
          mode = "trace";
          recalibrate();
        }
      } else {
        const fiber = computeFiber(activeStroke);
        activeStroke = [];
        if (fiber) fibers.push(fiber);
        updateSummary();
      }
      redraw();
    }

    canvas.addEventListener("pointerup", finishStroke);
    canvas.addEventListener("pointerleave", finishStroke);

    inScale.addEventListener("input", recalibrate);
    inL0.addEventListener("input", updateSummary);
    inSmooth.addEventListener("input", () => {
      fibers = fibers.map(f => computeFiber(f.rawPts)).filter(Boolean);
      redraw();
      updateSummary();
    });

    document.getElementById("btnScale").onclick = () => {
      mode = "scale";
      scalePts = [];
      isDrawing = false;
      statusBox.style.color = "#0369a1";
      statusBox.innerText = `STEP 1: Click and drag across the ${getScaleVal()} ${unit} scale bar.`;
      redraw();
    };
    document.getElementById("btnUndo").onclick = () => { fibers.pop(); redraw(); updateSummary(); };
    document.getElementById("btnClear").onclick = () => { fibers = []; redraw(); updateSummary(); };

    document.getElementById("btnCSV").onclick = () => {
      const l0 = getL0();
      let csv = `fiber_id,l0_${unit},l_contour_${unit},l_eff_${unit},waviness_u,breakage_pct\n`;
      fibers.forEach((f, i) => {
        const brk = l0 > 0 ? ((1 - f.l / l0) * 100).toFixed(2) : "";
        csv += `${i + 1},${l0},${f.l.toFixed(4)},${f.leff.toFixed(4)},${f.u.toFixed(4)},${brk}\n`;
      });
      const a = document.createElement("a");
      a.href = URL.createObjectURL(new Blob([csv], { type: "text/csv" }));
      a.download = `${fileStem}_waviness.csv`;
      a.click();
    };

    document.getElementById("btnPNG").onclick = () => {
      const a = document.createElement("a");
      a.href = canvas.toDataURL("image/png");
      a.download = `${fileStem}_traced.png`;
      a.click();
    };
  })();
  </script>
</body>
</html>
"""


def build_html(image_path: str, scale_bar_value: float, initial_length_l0: float = 0.0, unit: str = "um") -> str:
    """Embed the micrograph and parameters into a self-contained interactive HTML tool."""
    if not os.path.exists(image_path):
        raise FileNotFoundError(f"Image not found: {image_path}")

    with open(image_path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("utf-8")

    ext = os.path.splitext(image_path)[1].lower()
    mime = "image/jpeg" if ext in (".jpg", ".jpeg") else "image/png"
    file_stem = os.path.splitext(os.path.basename(image_path))[0]

    return (
        HTML_TEMPLATE
        .replace("__UNIT__", unit)
        .replace("__SCALE_VAL__", str(float(scale_bar_value)))
        .replace("__L0_VAL__", str(float(initial_length_l0)))
        .replace("__FILE_STEM__", file_stem)
        .replace("__MIME__", mime)
        .replace("__IMAGE_B64__", b64)
    )


def launch_waviness_tool(image_path: str, scale_bar_value: float = 500.0, initial_length_l0: float = 0.0, unit: str = "um"):
    """Display inline in Colab/Jupyter, or open in the system web browser when run locally."""
    html = build_html(image_path, scale_bar_value, initial_length_l0, unit)
    try:
        from IPython import get_ipython
        from IPython.display import HTML, display

        if get_ipython() is not None:
            display(HTML(html))
            return
    except ImportError:
        pass

    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".html", mode="w", encoding="utf-8")
    tmp.write(html)
    tmp.close()
    print(f"[Opened] Interactive waviness tool -> {tmp.name}")
    webbrowser.open(f"file://{os.path.abspath(tmp.name)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Interactive Fiber & Nanofiller Waviness Analyzer")
    parser.add_argument("image", help="Path to SEM, TEM, or optical micrograph (PNG/JPG)")
    parser.add_argument("--scale", type=float, default=500.0, help="Scale bar numeric value (default: 500)")
    parser.add_argument("--l0", type=float, default=0.0, help="Initial pre-processing fiber length l0 (optional)")
    parser.add_argument("--unit", type=str, default="um", help="Length unit, e.g. 'um' or 'nm' (default: um)")
    args = parser.parse_args()

    launch_waviness_tool(
        image_path=args.image,
        scale_bar_value=args.scale,
        initial_length_l0=args.l0,
        unit=args.unit,
    )
