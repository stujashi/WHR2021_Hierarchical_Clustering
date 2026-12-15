/**
 * Pure Offline SVG Chart Renderers (Zero External Libraries / Zero CDN)
 * - StandardScaler Before/After Comparison Chart
 * - Interactive Agglomerative Dendrogram (Non-Monotonic Centroid Safe!)
 * - 2x3 Mini Dendrogram Grid + Cophenetic/Silhouette Panel
 * - Evaluation Grouped Bar Charts (Cophenetic, Silhouette, DBI, Max Cluster Size)
 * - Interactive PCA 2D Scatter (Smooth Color Transitions + Cluster-Colored Outlined Highlights)
 * - PCA Feature Loadings ("Kompas") Biplot
 */
(function (global) {
  "use strict";

  const SVG_NS = "http://www.w3.org/2000/svg";
  const PALETTE = ["#2563EB", "#16A34A", "#F59E0B", "#DC2626", "#9333EA", "#0891B2"];
  const METHODS = ["single", "complete", "average", "centroid", "ward"];

  function el(tag, attrs, parent) {
    const node = document.createElementNS(SVG_NS, tag);
    if (attrs) {
      for (const [k, v] of Object.entries(attrs)) {
        node.setAttribute(k, String(v));
      }
    }
    if (parent) parent.appendChild(node);
    return node;
  }

  function clusterColor(cid) {
    if (!cid || cid <= 0) return "#64748B";
    return PALETTE[(cid - 1) % PALETTE.length];
  }

  function starPoints(cx, cy, outerR, innerR) {
    const pts = [];
    for (let i = 0; i < 10; i++) {
      const angle = (Math.PI / 5) * i - Math.PI / 2;
      const r = i % 2 === 0 ? outerR : innerR;
      pts.push(`${(cx + r * Math.cos(angle)).toFixed(2)},${(cy + r * Math.sin(angle)).toFixed(2)}`);
    }
    return pts.join(" ");
  }

  function diamondPoints(cx, cy, r) {
    return `${cx},${cy - r} ${cx + r},${cy} ${cx},${cy + r} ${cx - r},${cy}`;
  }

  /* ========================================================================
     1. StandardScaler vs MinMaxScaler Comparison Chart (Slide 2)
     ======================================================================== */
  function renderScalerChart(container, scalerCompare, mode) {
    container.innerHTML = "";
    const W = 560;
    const H = 212;
    const padL = 148;
    const padR = mode === "minmax" ? 116 : 54;
    const padT = 14;
    const padB = 24;
    const plotW = W - padL - padR;
    const plotH = H - padT - padB;

    const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, width: "100%", height: "100%" }, container);
    const maxVal = mode === "raw" ? 7.2 : mode === "minmax" ? 0.32 : 1.4;
    const rowH = plotH / scalerCompare.length;

    const shortMap = {
      "Ladder score": "Ladder score",
      "Logged GDP per capita": "Log GDP per capita",
      "Social support": "Social support",
      "Healthy life expectancy": "Healthy life expectancy",
      "Freedom to make life choices": "Freedom",
      "Generosity": "Generosity",
      "Perceptions of corruption": "Corruption",
    };

    // Gridlines
    const ticks = mode === "raw" ? [0, 2, 4, 6] : mode === "minmax" ? [0, 0.1, 0.2, 0.3] : [0, 0.5, 1.0];
    ticks.forEach((t) => {
      const x = padL + (t / maxVal) * plotW;
      el("line", { x1: x, y1: padT, x2: x, y2: padT + plotH, stroke: "#E2E8F0", "stroke-dasharray": "3,3" }, svg);
      const lbl = el("text", { x, y: H - 6, "text-anchor": "middle", fill: "#64748B", "font-size": 10 }, svg);
      lbl.textContent = t.toFixed(mode === "raw" ? 0 : 1);
    });

    scalerCompare.forEach((d, idx) => {
      const y = padT + idx * rowH + 4;
      const barH = Math.max(12, rowH - 8);
      const val = mode === "raw" ? d.raw_std : mode === "minmax" ? d.minmax_std : d.scaled_std;
      const barW = Math.max(3, (val / maxVal) * plotW);

      const isKeyRaw = d.feature === "Healthy life expectancy" || d.feature === "Freedom to make life choices";
      const isKeyMinMax = d.feature === "Generosity" || d.feature === "Perceptions of corruption";

      const label = el("text", {
        x: padL - 8,
        y: y + barH / 2 + 4,
        "text-anchor": "end",
        fill: "#1E293B",
        "font-size": 11,
        "font-weight": (mode === "raw" && isKeyRaw) || (mode === "minmax" && isKeyMinMax) ? "700" : "500",
      }, svg);
      label.textContent = shortMap[d.feature] || d.feature;

      const fill = mode === "scaled"
        ? "#0F766E"
        : mode === "minmax"
          ? isKeyMinMax
            ? "#D97706"
            : "#4F46E5"
          : d.feature === "Healthy life expectancy"
            ? "#DC2626"
            : "#2563EB";

      const rect = el("rect", {
        x: padL,
        y,
        width: barW,
        height: barH,
        rx: 4,
        fill,
        opacity: 0.9,
      }, svg);
      rect.style.transition = "width 0.35s ease";

      const valTxt = el("text", {
        x: padL + barW + 6,
        y: y + barH / 2 + 4,
        fill: "#0F172A",
        "font-size": 11,
        "font-weight": "700",
      }, svg);
      valTxt.textContent = mode === "raw"
        ? `σ=${val.toFixed(2)}`
        : mode === "minmax"
          ? `σ=${val.toFixed(2)} (IQR ${d.minmax_iqr.toFixed(2)})`
          : `σ=1.00`;
    });

    const axisNote = el("text", {
      x: padL + plotW / 2,
      y: H - 6,
      "text-anchor": "middle",
      fill: "#475569",
      "font-size": 10,
      "font-weight": "600",
    }, svg);
    axisNote.textContent = mode === "raw"
      ? "Standar Deviasi Asli (Skala Timpang)"
      : mode === "minmax"
        ? "Standar Deviasi MinMaxScaler [0, 1] (Tidak Seragam & Tertekan Outlier)"
        : "Standar Deviasi Setelah StandardScaler (Setara)";
  }

  /* ========================================================================
     2. Interactive Dendrogram Renderer (Slide 4) — Non-Monotonic Safe!
     ======================================================================== */
  function renderDendrogram(container, linkageData, opts) {
    container.innerHTML = "";
    const {
      k = 4,
      visibleStep = 148,
      animMode = "focus",
      onNodeHover = null,
      onNodeLeave = null,
      onNodeClick = null,
      compact = false,
    } = opts || {};

    const W = compact ? 360 : 840;
    const H = compact ? 175 : 360;
    const padL = compact ? 34 : 52;
    const padR = compact ? 12 : 24;
    const padT = compact ? 10 : 18;
    const padB = compact ? 20 : 30;
    const plotW = W - padL - padR;
    const plotH = H - padT - padB;

    const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, width: "100%", height: "100%" }, container);

    const nLeaves = linkageData.leaves.length;
    const maxY = Math.max(linkageData.max_height * 1.08, 1);

    const xScale = (pos) => padL + (pos / Math.max(1, nLeaves - 1)) * plotW;
    const yScale = (val) => padT + plotH - (val / maxY) * plotH;

    // Horizontal grid & Y axis ticks
    const tickCount = compact ? 4 : 5;
    for (let i = 0; i <= tickCount; i++) {
      const v = (maxY / tickCount) * i;
      const y = yScale(v);
      el("line", { x1: padL, y1: y, x2: W - padR, y2: y, stroke: "#E2E8F0", "stroke-width": 0.8 }, svg);
      const t = el("text", {
        x: padL - 6,
        y: y + 3.5,
        "text-anchor": "end",
        fill: "#64748B",
        "font-size": compact ? 9 : 10.5,
      }, svg);
      t.textContent = v.toFixed(maxY > 10 ? 0 : 1);
    }

    // Axes lines
    el("line", { x1: padL, y1: padT, x2: padL, y2: padT + plotH, stroke: "#94A3B8", "stroke-width": 1 }, svg);
    el("line", { x1: padL, y1: padT + plotH, x2: W - padR, y2: padT + plotH, stroke: "#94A3B8", "stroke-width": 1 }, svg);

    if (!compact) {
      const xLbl = el("text", {
        x: padL + plotW / 2,
        y: H - 6,
        "text-anchor": "middle",
        fill: "#475569",
        "font-size": 11,
        "font-weight": "600",
      }, svg);
      xLbl.textContent = "149 Negara (urut dendrogram)";

      const yLbl = el("text", {
        x: 14,
        y: padT + plotH / 2,
        "text-anchor": "middle",
        fill: "#475569",
        "font-size": 11,
        "font-weight": "600",
        transform: `rotate(-90 14 ${padT + plotH / 2})`,
      }, svg);
      yLbl.textContent = "Jarak Euclidean (Merge Height)";
    }

    // Draw merges up to visibleStep (NON-MONOTONIC SAFE: exact yl -> yp -> yr)
    const gLines = el("g", {}, svg);
    const gNodes = el("g", {}, svg);
    const kKey = String(k);
    const focusStartStep = nLeaves - 1 - 15; // 133

    const merges = linkageData.merges;
    for (let i = 0; i < merges.length; i++) {
      const m = merges[i];
      if (m.step > visibleStep) break;

      const xl = xScale(m.x_left);
      const xr = xScale(m.x_right);
      const xm = xScale(m.x);
      const yl = yScale(m.y_left);
      const yr = yScale(m.y_right);
      const yp = yScale(m.y);

      const cid = m.cluster_by_k[kKey] || 0;
      let stroke = cid > 0 ? clusterColor(cid) : "#475569";
      let strokeW = compact ? 1.15 : 1.55;
      let opacity = 0.92;

      if (!compact && animMode === "focus" && m.step <= focusStartStep) {
        opacity = 0.45;
        strokeW = 1.15;
      }

      const isActiveStep = !compact && m.step === visibleStep && visibleStep < merges.length;
      if (isActiveStep) {
        strokeW = 2.8;
        opacity = 1;
      }

      // Exact U-shape (handles yp > yl / yp > yr downward inversions without distortion!)
      const dPath = `M ${xl.toFixed(2)} ${yl.toFixed(2)} L ${xl.toFixed(2)} ${yp.toFixed(2)} L ${xr.toFixed(2)} ${yp.toFixed(2)} L ${xr.toFixed(2)} ${yr.toFixed(2)}`;
      el("path", {
        d: dPath,
        fill: "none",
        stroke: m.branch_inversion && !compact ? "#B45309" : stroke,
        "stroke-width": m.branch_inversion && !compact ? Math.max(strokeW, 2.0) : strokeW,
        "stroke-linejoin": "round",
        opacity,
      }, gLines);

      // Highlight non-monotonic inversion nodes explicitly
      if (!compact && m.branch_inversion) {
        el("circle", {
          cx: xm,
          cy: yp,
          r: 3.6,
          fill: "#F59E0B",
          stroke: "#78350F",
          "stroke-width": 1.1,
        }, gNodes);
      }

      // Active animated step pulse ring
      if (isActiveStep) {
        el("circle", {
          cx: xm,
          cy: yp,
          r: 6,
          fill: "#0F766E",
          stroke: "#FFFFFF",
          "stroke-width": 2,
        }, gNodes);
      }

      // Interactive hover hit targets on merge nodes (especially top 45 merges & inversions)
      if (!compact && (m.step >= merges.length - 50 || m.branch_inversion || m.size >= 3)) {
        const hit = el("circle", {
          cx: xm,
          cy: yp,
          r: m.step >= merges.length - 20 ? 6.5 : 4.5,
          fill: "transparent",
          style: "cursor: pointer;",
        }, gNodes);

        hit.addEventListener("mouseenter", (evt) => {
          hit.setAttribute("fill", "rgba(15, 118, 110, 0.25)");
          hit.setAttribute("stroke", "#0F766E");
          hit.setAttribute("stroke-width", "1.5");
          if (onNodeHover) onNodeHover(m, evt);
        });
        hit.addEventListener("mouseleave", () => {
          hit.setAttribute("fill", "transparent");
          hit.removeAttribute("stroke");
          if (onNodeLeave) onNodeLeave();
        });
        hit.addEventListener("click", () => {
          if (onNodeClick) onNodeClick(m);
        });
      }
    }

    // Cut-off horizontal line(s)
    if (compact) {
      // In 2x3 mode, show both k=3 (red dashed) and k=4 (blue dotted)
      const cut3 = linkageData.cuts["3"];
      const cut4 = linkageData.cuts["4"];
      if (cut3) {
        const y3 = yScale(cut3.cut_height);
        el("line", { x1: padL, y1: y3, x2: W - padR, y2: y3, stroke: "#DC2626", "stroke-width": 1.2, "stroke-dasharray": "5,3" }, svg);
      }
      if (cut4) {
        const y4 = yScale(cut4.cut_height);
        el("line", { x1: padL, y1: y4, x2: W - padR, y2: y4, stroke: "#2563EB", "stroke-width": 1.3, "stroke-dasharray": "2,2" }, svg);
      }
    } else {
      const cutObj = linkageData.cuts[kKey];
      if (cutObj) {
        const cy = yScale(cutObj.cut_height);
        const lineColor = k === 3 ? "#DC2626" : k === 4 ? "#2563EB" : "#0F766E";
        const dash = k === 4 ? "3,3" : "7,4";
        el("line", {
          x1: padL,
          y1: cy,
          x2: W - padR,
          y2: cy,
          stroke: lineColor,
          "stroke-width": 2,
          "stroke-dasharray": dash,
        }, svg);

        // Cut label badge
        const badgeW = 114;
        const bx = W - padR - badgeW - 4;
        const by = Math.max(padT + 2, cy - 22);
        el("rect", { x: bx, y: by, width: badgeW, height: 19, rx: 5, fill: lineColor, opacity: 0.95 }, svg);
        const bt = el("text", {
          x: bx + badgeW / 2,
          y: by + 13,
          "text-anchor": "middle",
          fill: "#FFFFFF",
          "font-size": 10.5,
          "font-weight": "700",
        }, svg);
        bt.textContent = `Cut k=${k} (h=${cutObj.cut_height.toFixed(2)})`;
      }
    }
  }

  /* ========================================================================
     3. 2x3 Grid View (5 Dendrograms + Panel 6 Summary)
     ======================================================================== */
  function renderDendrogramGrid2x3(container, linkages, evaluation, onSelectMethod) {
    container.innerHTML = "";
    const titles = {
      single: "Single Linkage (Minimum)",
      complete: "Complete Linkage (Maximum)",
      average: "Average Linkage (UPGMA)",
      centroid: "Centroid Linkage (Non-monotonic)",
      ward: "Ward's Linkage (Min. Variance)",
    };

    METHODS.forEach((m) => {
      const data = linkages[m];
      const card = document.createElement("div");
      card.className = "mini-dendro-card";
      const monoTxt = data.is_monotonic
        ? "Monotonic"
        : `Non-monotonic (${data.n_inversions} inv.)`;
      card.innerHTML = `
        <div class="mini-dendro-title">${titles[m]}</div>
        <div class="mini-dendro-sub">Cophenetic r = <strong>${data.cophenetic_corr.toFixed(4)}</strong> · ${monoTxt}</div>
        <div class="mini-dendro-svg"></div>
      `;
      const svgHost = card.querySelector(".mini-dendro-svg");
      renderDendrogram(svgHost, data, { k: 4, visibleStep: 148, compact: true });
      card.addEventListener("click", () => {
        if (onSelectMethod) onSelectMethod(m);
      });
      container.appendChild(card);
    });

    // Panel 6: Cophenetic & Silhouette Summary
    const summaryCard = document.createElement("div");
    summaryCard.className = "mini-dendro-card";
    summaryCard.style.cursor = "default";
    summaryCard.innerHTML = `
      <div class="mini-dendro-title">Ringkasan Cophenetic &amp; Silhouette</div>
      <div class="mini-dendro-sub"><span style="color:#0F766E;font-weight:700">■</span> Cophenetic · <span style="color:#DC2626;font-weight:700">■</span> Sil (k=3) · <span style="color:#2563EB;font-weight:700">■</span> Sil (k=4)</div>
      <div class="mini-dendro-svg"></div>
    `;
    const host = summaryCard.querySelector(".mini-dendro-svg");
    renderMiniPanel6(host, linkages);
    container.appendChild(summaryCard);
  }

  function renderMiniPanel6(container, linkages) {
    const W = 360;
    const H = 175;
    const padL = 32;
    const padR = 10;
    const padT = 14;
    const padB = 26;
    const plotW = W - padL - padR;
    const plotH = H - padT - padB;
    const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, width: "100%", height: "100%" }, container);

    const maxY = 0.85;
    [0, 0.2, 0.4, 0.6, 0.8].forEach((v) => {
      const y = padT + plotH - (v / maxY) * plotH;
      el("line", { x1: padL, y1: y, x2: W - padR, y2: y, stroke: "#E2E8F0", "stroke-width": 0.8 }, svg);
      const t = el("text", { x: padL - 5, y: y + 3, "text-anchor": "end", fill: "#64748B", "font-size": 9 }, svg);
      t.textContent = v.toFixed(1);
    });

    const grpW = plotW / METHODS.length;
    const bw = 14;

    METHODS.forEach((m, idx) => {
      const cx = padL + idx * grpW + grpW / 2;
      const p = linkages[m];
      const vals = [
        { v: p.cophenetic_corr, c: "#0F766E" },
        { v: p.cuts["3"].silhouette, c: "#DC2626" },
        { v: p.cuts["4"].silhouette, c: "#2563EB" },
      ];
      vals.forEach((item, j) => {
        const h = (item.v / maxY) * plotH;
        const x = cx + (j - 1.5) * (bw + 1.5);
        const y = padT + plotH - h;
        el("rect", { x, y, width: bw, height: h, rx: 2, fill: item.c }, svg);
      });
      const lbl = el("text", { x: cx, y: H - 7, "text-anchor": "middle", fill: "#334155", "font-size": 9.5, "font-weight": "700" }, svg);
      lbl.textContent = m.charAt(0).toUpperCase() + m.slice(1);
    });
  }

  /* ========================================================================
     4. Evaluation Grouped Bar Charts (Slide 5)
     ======================================================================== */
  function renderMetricBarChart(container, linkages, metricKey, opts) {
    container.innerHTML = "";
    const { mode = "both", singleBar = false, maxY = 1.0, decimals = 3, refLine = null, onHover = null, onLeave = null } = opts;

    const W = 310;
    const H = 190;
    const padL = 36;
    const padR = 10;
    const padT = 18;
    const padB = 26;
    const plotW = W - padL - padR;
    const plotH = H - padT - padB;

    const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, width: "100%", height: "100%" }, container);

    for (let i = 0; i <= 4; i++) {
      const v = (maxY / 4) * i;
      const y = padT + plotH - (v / maxY) * plotH;
      el("line", { x1: padL, y1: y, x2: W - padR, y2: y, stroke: "#E2E8F0", "stroke-width": 0.8 }, svg);
      const t = el("text", { x: padL - 5, y: y + 3, "text-anchor": "end", fill: "#64748B", "font-size": 9.5 }, svg);
      t.textContent = decimals === 0 ? Math.round(v) : v.toFixed(1);
    }

    if (refLine !== null) {
      const ry = padT + plotH - (refLine / maxY) * plotH;
      el("line", { x1: padL, y1: ry, x2: W - padR, y2: ry, stroke: "#94A3B8", "stroke-dasharray": "4,3", "stroke-width": 1 }, svg);
    }

    const grpW = plotW / METHODS.length;

    METHODS.forEach((m, idx) => {
      const cx = padL + idx * grpW + grpW / 2;
      const p = linkages[m];
      let bars = [];

      if (singleBar) {
        bars = [{ k: null, val: p[metricKey], color: "#0F766E" }];
      } else if (mode === "both") {
        bars = [
          { k: 3, val: p.cuts["3"][metricKey], color: "#DC2626" },
          { k: 4, val: p.cuts["4"][metricKey], color: "#2563EB" },
        ];
      } else {
        const kNum = Number(mode);
        bars = [{ k: kNum, val: p.cuts[String(kNum)][metricKey], color: kNum === 3 ? "#DC2626" : "#2563EB" }];
      }

      const bw = bars.length === 2 ? 18 : 26;
      bars.forEach((b, j) => {
        const bh = Math.max(2, (b.val / maxY) * plotH);
        const x = bars.length === 2 ? cx + (j === 0 ? -bw - 1.5 : 1.5) : cx - bw / 2;
        const y = padT + plotH - bh;

        const rect = el("rect", {
          x,
          y,
          width: bw,
          height: bh,
          rx: 3,
          fill: b.color,
          style: "cursor: pointer;",
        }, svg);

        rect.addEventListener("mouseenter", (evt) => {
          rect.setAttribute("opacity", "0.8");
          if (onHover) onHover(m, b.k, b.val, p, evt);
        });
        rect.addEventListener("mouseleave", () => {
          rect.setAttribute("opacity", "1");
          if (onLeave) onLeave();
        });

        const txt = el("text", {
          x: x + bw / 2,
          y: y - 4,
          "text-anchor": "middle",
          fill: "#0F172A",
          "font-size": 8.8,
          "font-weight": "700",
        }, svg);
        txt.textContent = decimals === 0 ? String(b.val) : b.val.toFixed(decimals === 3 ? 2 : decimals);
      });

      const lbl = el("text", { x: cx, y: H - 7, "text-anchor": "middle", fill: "#334155", "font-size": 10, "font-weight": "700" }, svg);
      lbl.textContent = m.charAt(0).toUpperCase() + m.slice(1);
    });
  }

  /* ========================================================================
     5. PCA 2D Scatter (Slide 6) — Persistent SVG for Smooth Color Transition
     ======================================================================== */
  function createPCAScatter(container, pcaData, initialMethod, onPointHover, onPointLeave) {
    container.innerHTML = "";
    const W = 720;
    const H = 330;
    const padL = 48;
    const padR = 24;
    const padT = 18;
    const padB = 34;
    const plotW = W - padL - padR;
    const plotH = H - padT - padB;

    const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, width: "100%", height: "100%" }, container);

    const xMin = -6.2, xMax = 4.6;
    const yMin = -3.0, yMax = 3.7;
    const xScale = (v) => padL + ((v - xMin) / (xMax - xMin)) * plotW;
    const yScale = (v) => padT + plotH - ((v - yMin) / (yMax - yMin)) * plotH;

    // Grid
    [-6, -4, -2, 0, 2, 4].forEach((xv) => {
      const x = xScale(xv);
      el("line", { x1: x, y1: padT, x2: x, y2: padT + plotH, stroke: xv === 0 ? "#CBD5E1" : "#E2E8F0", "stroke-dasharray": xv === 0 ? "4,3" : "" }, svg);
      const t = el("text", { x, y: padT + plotH + 14, "text-anchor": "middle", fill: "#64748B", "font-size": 10 }, svg);
      t.textContent = String(xv);
    });
    [-2, -1, 0, 1, 2, 3].forEach((yv) => {
      const y = yScale(yv);
      el("line", { x1: padL, y1: y, x2: W - padR, y2: y, stroke: yv === 0 ? "#CBD5E1" : "#E2E8F0", "stroke-dasharray": yv === 0 ? "4,3" : "" }, svg);
      const t = el("text", { x: padL - 7, y: y + 3.5, "text-anchor": "end", fill: "#64748B", "font-size": 10 }, svg);
      t.textContent = String(yv);
    });

    el("rect", { x: padL, y: padT, width: plotW, height: plotH, fill: "none", stroke: "#94A3B8", "stroke-width": 1 }, svg);

    const xAxisLbl = el("text", { x: padL + plotW / 2, y: H - 5, "text-anchor": "middle", fill: "#334155", "font-size": 11, "font-weight": "700" }, svg);
    xAxisLbl.textContent = `PC1 (${pcaData.pc1_var.toFixed(1)}% variansi — Kesejahteraan Ekonomi & Sosial)`;

    const yAxisLbl = el("text", { x: 14, y: padT + plotH / 2, "text-anchor": "middle", fill: "#334155", "font-size": 11, "font-weight": "700", transform: `rotate(-90 14 ${padT + plotH / 2})` }, svg);
    yAxisLbl.textContent = `PC2 (${pcaData.pc2_var.toFixed(1)}% variansi)`;

    const gRegular = el("g", {}, svg);
    const gHighlight = el("g", {}, svg);
    const gLabels = el("g", {}, svg);

    const pointNodes = new Map();
    let activeMethod = initialMethod;

    const labelOffsets = {
      Indonesia: [13, -6],
      Afghanistan: [11, -7],
      Rwanda: [11, -6],
      Singapore: [-76, -8],
      Finland: [-62, 16],
    };

    // Regular points first
    pcaData.points.forEach((pt) => {
      if (pt.is_highlight) return;
      const cx = xScale(pt.pc1);
      const cy = yScale(pt.pc2);
      const cid = pt.clusters_k4[activeMethod];
      const dot = el("circle", {
        cx,
        cy,
        r: 4.5,
        fill: clusterColor(cid),
        stroke: "#FFFFFF",
        "stroke-width": 0.7,
        opacity: 0.86,
        style: "cursor: pointer; transition: fill 0.4s ease;",
      }, gRegular);

      dot.addEventListener("mouseenter", (evt) => {
        dot.setAttribute("r", "6.8");
        dot.setAttribute("stroke", "#0F172A");
        dot.setAttribute("stroke-width", "1.4");
        if (onPointHover) onPointHover(pt, pt.clusters_k4[activeMethod], evt);
      });
      dot.addEventListener("mouseleave", () => {
        dot.setAttribute("r", "4.5");
        dot.setAttribute("stroke", "#FFFFFF");
        dot.setAttribute("stroke-width", "0.7");
        if (onPointLeave) onPointLeave();
      });
      pointNodes.set(pt.idx, dot);
    });

    // Highlighted 5 countries on top: cluster fill color + crisp black outline
    pcaData.points.forEach((pt) => {
      if (!pt.is_highlight) return;
      const cx = xScale(pt.pc1);
      const cy = yScale(pt.pc2);
      const cid = pt.clusters_k4[activeMethod];
      const shape = el("polygon", {
        points: pt.is_indonesia ? starPoints(cx, cy, 11.5, 5.0) : diamondPoints(cx, cy, 7.2),
        fill: clusterColor(cid),
        stroke: "#0F172A",
        "stroke-width": pt.is_indonesia ? 2.0 : 1.7,
        "stroke-linejoin": "round",
        style: "cursor: pointer; transition: fill 0.4s ease;",
      }, gHighlight);

      shape.addEventListener("mouseenter", (evt) => {
        if (onPointHover) onPointHover(pt, pt.clusters_k4[activeMethod], evt);
      });
      shape.addEventListener("mouseleave", () => {
        if (onPointLeave) onPointLeave();
      });
      pointNodes.set(pt.idx, shape);

      // Pill label
      const [dx, dy] = labelOffsets[pt.country] || [10, -6];
      const lx = cx + dx;
      const ly = cy + dy;
      const txtLen = pt.country.length * 6.4 + 12;
      el("rect", {
        x: lx - 4,
        y: ly - 11,
        width: txtLen,
        height: 16,
        rx: 4,
        fill: "rgba(255,255,255,0.9)",
        stroke: pt.is_indonesia ? "#0F172A" : "#94A3B8",
        "stroke-width": pt.is_indonesia ? 1.1 : 0.7,
      }, gLabels);

      const t = el("text", {
        x: lx + 1,
        y: ly + 1,
        fill: "#0F172A",
        "font-size": 10.5,
        "font-weight": pt.is_indonesia ? "800" : "650",
      }, gLabels);
      t.textContent = pt.country;
    });

    return {
      updateMethod(newMethod) {
        activeMethod = newMethod;
        pcaData.points.forEach((pt) => {
          const node = pointNodes.get(pt.idx);
          if (node) {
            node.setAttribute("fill", clusterColor(pt.clusters_k4[newMethod]));
          }
        });
      },
    };
  }

  /* ========================================================================
     6. PCA Feature Loadings ("Kompas") Biplot (Slide 6)
     ======================================================================== */
  function renderPCALoadings(container, pcaData) {
    container.innerHTML = "";
    const W = 420;
    const H = 195;
    const padL = 36;
    const padR = 24;
    const padT = 14;
    const padB = 22;
    const plotW = W - padL - padR;
    const plotH = H - padT - padB;

    const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, width: "100%", height: "100%" }, container);

    // Arrowhead marker
    const defs = el("defs", {}, svg);
    const marker = el("marker", {
      id: "arrow-teal",
      viewBox: "0 0 10 10",
      refX: "8",
      refY: "5",
      markerWidth: "6",
      markerHeight: "6",
      orient: "auto-start-reverse",
    }, defs);
    el("path", { d: "M 0 1 L 10 5 L 0 9 z", fill: "#0F766E" }, marker);

    const limX = 0.92;
    const limY = 0.92;
    const xScale = (v) => padL + ((v + limX) / (2 * limX)) * plotW;
    const yScale = (v) => padT + plotH - ((v + limY) / (2 * limY)) * plotH;
    const ox = xScale(0);
    const oy = yScale(0);

    el("rect", { x: padL, y: padT, width: plotW, height: plotH, fill: "#FCFDFF", stroke: "#CBD5E1" }, svg);
    el("line", { x1: padL, y1: oy, x2: W - padR, y2: oy, stroke: "#94A3B8", "stroke-dasharray": "4,3" }, svg);
    el("line", { x1: ox, y1: padT, x2: ox, y2: padT + plotH, stroke: "#94A3B8", "stroke-dasharray": "4,3" }, svg);

    const offsets = {
      "Ladder score": [44, -2],
      "Social support": [46, -1],
      "Life Expectancy": [48, 9],
      "Log GDP": [34, 18],
      "Freedom": [16, -9],
      "Generosity": [38, 4],
      "Corruption": [-38, 12],
    };

    pcaData.loadings.forEach((ld) => {
      const tx = xScale(ld.pc1);
      const ty = yScale(ld.pc2);
      el("line", {
        x1: ox,
        y1: oy,
        x2: tx,
        y2: ty,
        stroke: "#0F766E",
        "stroke-width": 2,
        "marker-end": "url(#arrow-teal)",
      }, svg);

      const [dx, dy] = offsets[ld.short] || [14, 0];
      const lbl = el("text", {
        x: tx + dx,
        y: ty + dy,
        "text-anchor": "middle",
        fill: "#0F172A",
        "font-size": 10,
        "font-weight": "750",
      }, svg);
      lbl.textContent = ld.short;
    });
  }

  global.WHRCharts = {
    PALETTE,
    METHODS,
    clusterColor,
    renderScalerChart,
    renderDendrogram,
    renderDendrogramGrid2x3,
    renderMetricBarChart,
    createPCAScatter,
    renderPCALoadings,
  };
})(window);
