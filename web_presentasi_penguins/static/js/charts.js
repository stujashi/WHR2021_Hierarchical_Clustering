/**
 * Pure Offline SVG Chart Renderers for Palmer Penguins Presentation
 * - MinMaxScaler vs StandardScaler vs Raw Comparison Chart (Slide 2)
 * - Interactive Agglomerative Dendrogram (Non-Monotonic Centroid Safe!)
 * - 2x3 Mini Dendrogram Grid + Cophenetic/Silhouette Panel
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

  /* ========================================================================
     1. MinMaxScaler vs StandardScaler Comparison Chart (Slide 2)
     ======================================================================== */
  function renderScalerChart(container, scalerCompare, mode) {
    container.innerHTML = "";
    const W = 560;
    const H = 196;
    const padL = 136;
    const padR = mode === "minmax" ? 122 : 76;
    const padT = 16;
    const padB = 28;
    const plotW = W - padL - padR;
    const plotH = H - padT - padB;

    const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, width: "100%", height: "100%" }, container);
    const maxVal = mode === "raw" ? 860 : mode === "minmax" ? 0.32 : 1.4;
    const rowH = plotH / scalerCompare.length;

    const ticks = mode === "raw"
      ? [0, 200, 400, 600, 800]
      : mode === "minmax"
        ? [0, 0.1, 0.2, 0.3]
        : [0, 0.5, 1.0];

    ticks.forEach((t) => {
      const x = padL + (t / maxVal) * plotW;
      el("line", { x1: x, y1: padT, x2: x, y2: padT + plotH, stroke: "#E2E8F0", "stroke-dasharray": "3,3" }, svg);
      const lbl = el("text", { x, y: H - 14, "text-anchor": "middle", fill: "#64748B", "font-size": 10 }, svg);
      lbl.textContent = mode === "raw" ? String(t) : t.toFixed(1);
    });

    scalerCompare.forEach((d, idx) => {
      const y = padT + idx * rowH + 5;
      const barH = Math.max(18, rowH - 10);
      const val = mode === "raw" ? d.raw_std : mode === "minmax" ? d.minmax_std : d.scaled_std;
      const barW = Math.max(4, (val / maxVal) * plotW);

      const isKeyRaw = d.feature === "body_mass_g" || d.feature === "bill_depth_mm";

      const label = el("text", {
        x: padL - 8,
        y: y + barH / 2 + 4,
        "text-anchor": "end",
        fill: "#1E293B",
        "font-size": 11.5,
        "font-weight": mode === "raw" && isKeyRaw ? "750" : "600",
      }, svg);
      label.textContent = d.label || d.feature;

      const fill = mode === "minmax"
        ? "#0F766E"
        : mode === "scaled"
          ? "#4F46E5"
          : d.feature === "body_mass_g"
            ? "#DC2626"
            : "#2563EB";

      const rect = el("rect", {
        x: padL,
        y,
        width: barW,
        height: barH,
        rx: 5,
        fill,
        opacity: 0.92,
      }, svg);
      rect.style.transition = "width 0.35s ease";

      const valTxt = el("text", {
        x: padL + barW + 7,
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
      y: H - 2,
      "text-anchor": "middle",
      fill: "#475569",
      "font-size": 10,
      "font-weight": "600",
    }, svg);
    axisNote.textContent = mode === "raw"
      ? "Standar Deviasi Asli (Body Mass mendominasi ~409×)"
      : mode === "minmax"
        ? "Standar Deviasi MinMaxScaler [0, 1] (Proporsional & Bebas Tekanan Outlier)"
        : "Standar Deviasi StandardScaler (Semua Fitur Tepat σ = 1.00)";
  }

  /* ========================================================================
     2. Interactive Dendrogram Renderer (Slide 4) — Non-Monotonic Safe!
     ======================================================================== */
  function renderDendrogram(container, linkageData, opts) {
    container.innerHTML = "";
    const {
      k = 3,
      visibleStep = 332,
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
    const maxY = Math.max(linkageData.max_height * 1.08, 0.35);

    const xScale = (pos) => padL + (pos / Math.max(1, nLeaves - 1)) * plotW;
    const yScale = (val) => padT + plotH - (val / maxY) * plotH;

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
      t.textContent = maxY >= 5 ? v.toFixed(1) : v.toFixed(2);
    }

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
      xLbl.textContent = `${nLeaves} Penguin Palmer (urut dendrogram)`;

      const yLbl = el("text", {
        x: 14,
        y: padT + plotH / 2,
        "text-anchor": "middle",
        fill: "#475569",
        "font-size": 11,
        "font-weight": "600",
        transform: `rotate(-90 14 ${padT + plotH / 2})`,
      }, svg);
      yLbl.textContent = "Jarak Euclidean (MinMaxScaler)";
    }

    const gLines = el("g", {}, svg);
    const gNodes = el("g", {}, svg);
    const kKey = String(k);
    const merges = linkageData.merges;
    const focusStartStep = Math.max(1, merges.length - 15);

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
      let strokeW = compact ? 1.0 : 1.45;
      let opacity = 0.9;

      if (!compact && animMode === "focus" && m.step <= focusStartStep) {
        opacity = 0.42;
        strokeW = 1.0;
      }

      const isActiveStep = !compact && m.step === visibleStep && visibleStep < merges.length;
      if (isActiveStep) {
        strokeW = 2.8;
        opacity = 1;
      }

      const dPath = `M ${xl.toFixed(2)} ${yl.toFixed(2)} L ${xl.toFixed(2)} ${yp.toFixed(2)} L ${xr.toFixed(2)} ${yp.toFixed(2)} L ${xr.toFixed(2)} ${yr.toFixed(2)}`;
      el("path", {
        d: dPath,
        fill: "none",
        stroke: m.branch_inversion && !compact ? "#B45309" : stroke,
        "stroke-width": m.branch_inversion && !compact ? Math.max(strokeW, 2.0) : strokeW,
        "stroke-linejoin": "round",
        opacity,
      }, gLines);

      if (!compact && m.branch_inversion) {
        el("circle", {
          cx: xm,
          cy: yp,
          r: 3.4,
          fill: "#F59E0B",
          stroke: "#78350F",
          "stroke-width": 1.1,
        }, gNodes);
      }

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

      if (!compact && (m.step >= merges.length - 45 || m.branch_inversion)) {
        const hit = el("circle", {
          cx: xm,
          cy: yp,
          r: m.step >= merges.length - 18 ? 6.5 : 4.5,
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

        const badgeW = 120;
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
  function renderDendrogramGrid2x3(container, linkages, onSelectMethod) {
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
      renderDendrogram(svgHost, data, { k: 3, visibleStep: data.merges.length, compact: true });
      card.addEventListener("click", () => {
        if (onSelectMethod) onSelectMethod(m);
      });
      container.appendChild(card);
    });

    const summaryCard = document.createElement("div");
    summaryCard.className = "mini-dendro-card";
    summaryCard.style.cursor = "default";
    summaryCard.innerHTML = `
      <div class="mini-dendro-title">Ringkasan Cophenetic, Sil &amp; ARI (k = 3)</div>
      <div class="mini-dendro-sub"><span style="color:#0F766E;font-weight:700">■</span> Cophenetic · <span style="color:#DC2626;font-weight:700">■</span> Sil (k=3) · <span style="color:#2563EB;font-weight:700">■</span> ARI Spesies (k=3)</div>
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

    const maxY = 1.0;
    [0, 0.25, 0.5, 0.75, 1.0].forEach((v) => {
      const y = padT + plotH - (v / maxY) * plotH;
      el("line", { x1: padL, y1: y, x2: W - padR, y2: y, stroke: "#E2E8F0", "stroke-width": 0.8 }, svg);
      const t = el("text", { x: padL - 5, y: y + 3, "text-anchor": "end", fill: "#64748B", "font-size": 9 }, svg);
      t.textContent = v.toFixed(2);
    });

    const grpW = plotW / METHODS.length;
    const bw = 14;

    METHODS.forEach((m, idx) => {
      const cx = padL + idx * grpW + grpW / 2;
      const p = linkages[m];
      const vals = [
        { v: p.cophenetic_corr, c: "#0F766E" },
        { v: p.cuts["3"].silhouette, c: "#DC2626" },
        { v: p.cuts["3"].ari_species, c: "#2563EB" },
      ];
      vals.forEach((item, j) => {
        const h = Math.max(1, (item.v / maxY) * plotH);
        const x = cx + (j - 1.5) * (bw + 1.5);
        const y = padT + plotH - h;
        el("rect", { x, y, width: bw, height: h, rx: 2, fill: item.c }, svg);
      });
      const lbl = el("text", { x: cx, y: H - 7, "text-anchor": "middle", fill: "#334155", "font-size": 9.5, "font-weight": "700" }, svg);
      lbl.textContent = m.charAt(0).toUpperCase() + m.slice(1);
    });
  }

  global.PenguinsCharts = {
    PALETTE,
    METHODS,
    clusterColor,
    renderScalerChart,
    renderDendrogram,
    renderDendrogramGrid2x3,
  };
})(window);
