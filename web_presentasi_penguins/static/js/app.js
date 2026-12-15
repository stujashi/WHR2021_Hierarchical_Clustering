/**
 * Interactive Presentation Controller — Palmer Penguins (5 Slides, 100% Offline)
 * Default Preprocessing: MinMaxScaler [0, 1] & Outlier Threshold |z| > 3
 */
(function () {
  "use strict";

  const TOTAL_SLIDES = 5;

  let DATA = null;
  let currentSlide = 0;

  // Slide 1 state
  let rawRevealTimer = null;
  let rawShowAll = false;
  let rawSearchQuery = "";

  // Slide 2 state (Defaults: MinMaxScaler + |z| > 3)
  let scalerMode = "minmax";
  let outlierMode = "3";

  // Slide 3 state
  let flowTimer = null;
  let flowStep = 0;

  // Slide 4 state (Dendrogram — default Ward, k = 3)
  let dendroMethod = "ward";
  let dendroK = 3;
  let dendroAnimMode = "focus";
  let dendroVisibleStep = 332;
  let dendroTotalSteps = 332;
  let dendroPlaying = false;
  let dendroRaf = null;
  let dendroSpeed = 5;
  let dendroGridMode = false;

  // Slide 5 state
  let concTimers = [];
  let isPlaying = false;

  const $ = (sel) => document.querySelector(sel);
  const $$ = (sel) => Array.from(document.querySelectorAll(sel));

  /* ========================================================================
     Tooltip Utilities
     ======================================================================== */
  const tooltipEl = $("#floating-tooltip");

  function showTooltip(html, evt) {
    tooltipEl.innerHTML = html;
    tooltipEl.classList.remove("hidden");
    const pad = 14;
    let left = evt.clientX + pad;
    let top = evt.clientY + pad;
    const rect = tooltipEl.getBoundingClientRect();
    if (left + rect.width > window.innerWidth - 10) {
      left = evt.clientX - rect.width - pad;
    }
    if (top + rect.height > window.innerHeight - 10) {
      top = evt.clientY - rect.height - pad;
    }
    tooltipEl.style.left = `${Math.max(8, left)}px`;
    tooltipEl.style.top = `${Math.max(8, top)}px`;
  }

  function hideTooltip() {
    tooltipEl.classList.add("hidden");
  }

  /* ========================================================================
     Initialization
     ======================================================================== */
  async function init() {
    try {
      const resp = await fetch("/api/bootstrap");
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      DATA = await resp.json();
    } catch (err) {
      $("#slide-heading").textContent = "Gagal terhubung ke backend Flask lokal";
      console.error(err);
      return;
    }

    dendroTotalSteps = DATA.linkages.ward.merges.length;
    dendroVisibleStep = dendroTotalSteps;

    buildSlideDots();
    initSlide1();
    initSlide2();
    initSlide3();
    initSlide4();
    initSlide5Summary();
    bindGlobalNavigation();

    goToSlide(0);
  }

  function buildSlideDots() {
    const host = $("#slide-dots");
    host.innerHTML = "";
    for (let i = 0; i < TOTAL_SLIDES; i++) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "slide-dot";
      btn.textContent = String(i + 1);
      btn.title = `Slide ${i + 1}`;
      btn.addEventListener("click", () => goToSlide(i));
      host.appendChild(btn);
    }
  }

  function stopAllAnimations() {
    isPlaying = false;
    updatePlayButton();
    if (rawRevealTimer) { clearInterval(rawRevealTimer); rawRevealTimer = null; }
    if (flowTimer) { clearInterval(flowTimer); flowTimer = null; }
    if (dendroRaf) { cancelAnimationFrame(dendroRaf); dendroRaf = null; }
    dendroPlaying = false;
    concTimers.forEach((t) => clearTimeout(t));
    concTimers = [];
  }

  function updatePlayButton() {
    const btn = $("#btn-play");
    btn.textContent = isPlaying ? "⏸ Pause" : "▶ Play";
  }

  function goToSlide(index) {
    stopAllAnimations();
    hideTooltip();

    currentSlide = Math.max(0, Math.min(TOTAL_SLIDES - 1, index));
    const slides = $$(".slide");
    slides.forEach((s, i) => s.classList.toggle("active", i === currentSlide));

    const activeEl = slides[currentSlide];
    $("#slide-kicker").textContent = activeEl.dataset.kicker || "";
    $("#slide-heading").textContent = activeEl.dataset.title || "";
    $("#slide-counter").textContent = `${currentSlide + 1} / ${TOTAL_SLIDES}`;
    $("#progress-fill").style.width = `${((currentSlide + 1) / TOTAL_SLIDES) * 100}%`;

    $$(".slide-dot").forEach((d, i) => d.classList.toggle("active", i === currentSlide));
    $("#btn-prev").disabled = currentSlide === 0;
    $("#btn-next").disabled = currentSlide === TOTAL_SLIDES - 1;
    $("#stage").scrollTop = 0;

    if (currentSlide === 0 && !rawShowAll && !rawSearchQuery) {
      playRaw10Reveal();
    } else if (currentSlide === 1) {
      renderScalerView();
      renderOutlierView();
    } else if (currentSlide === 3) {
      renderCurrentDendrogram();
    } else if (currentSlide === 4) {
      revealSlide5Summary();
    }
  }

  /* ========================================================================
     SLIDE 1 — Sumber & Data Mentah Palmer Penguins
     ======================================================================== */
  function speciesPillHtml(sp) {
    const cls = sp === "Adelie" ? "sp-adelie" : sp === "Gentoo" ? "sp-gentoo" : "sp-chinstrap";
    return `<span class="sp-pill ${cls}">${sp}</span>`;
  }

  function initSlide1() {
    const m = DATA.meta;
    const q = DATA.raw.quality;
    const sp = DATA.raw.species_counts;
    $("#s1-meta-cards").innerHTML = `
      <div class="meta-tile">
        <span class="mt-label">Sumber Resmi</span>
        <a class="mt-val mt-link" href="${m.source_url}" target="_blank" rel="noopener noreferrer">Palmer Penguins ↗</a>
        <a class="mt-sub mt-sub-link" href="/view?path=${encodeURIComponent(m.source_file)}" target="_blank" rel="noopener noreferrer">${m.csv_file}</a>
      </div>
      <div class="meta-tile">
        <span class="mt-label">Dimensi Data</span>
        <span class="mt-val">${q.n_rows_raw} → ${q.n_rows_clean} × ${q.n_cols}</span>
        <span class="mt-sub">${q.missing_rows} missing dihapus · ${q.dup_rows} duplikat</span>
      </div>
      <div class="meta-tile">
        <span class="mt-label">Fitur Numerik</span>
        <span class="mt-val">4 Fitur Inti</span>
        <span class="mt-sub">Semua langsung dipakai (0 dibuang)</span>
      </div>
      <div class="meta-tile">
        <span class="mt-label">3 Spesies Alami</span>
        <span class="mt-val">${sp.Adelie} / ${sp.Gentoo} / ${sp.Chinstrap}</span>
        <span class="mt-sub">Adelie · Gentoo · Chinstrap</span>
      </div>
    `;

    $("#describe-tbody").innerHTML = DATA.raw.describe
      .map(
        (r) => `
      <tr>
        <td><strong>${r.label}</strong></td>
        <td class="num">${r.mean.toFixed(2)}</td>
        <td class="num">${r.std.toFixed(2)}</td>
        <td class="num">${r.min.toFixed(1)}</td>
        <td class="num">${r.max.toFixed(1)}</td>
      </tr>`
      )
      .join("");

    $("#s1-tab-info").textContent = DATA.raw.info_text;

    $$("[data-s1-tab]").forEach((btn) => {
      btn.addEventListener("click", () => {
        $$("[data-s1-tab]").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        const tab = btn.dataset.s1Tab;
        $("#s1-tab-describe").classList.toggle("hidden", tab !== "describe");
        $("#s1-tab-info").classList.toggle("hidden", tab !== "info");
      });
    });

    $("#raw-search").addEventListener("input", (e) => {
      rawSearchQuery = e.target.value.trim().toLowerCase();
      if (rawRevealTimer) { clearInterval(rawRevealTimer); rawRevealTimer = null; }
      renderRawTable(rawSearchQuery ? DATA.raw.rows.length : rawShowAll ? DATA.raw.rows.length : 10);
    });

    $$("[data-sp-filter]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const spName = btn.dataset.spFilter;
        rawSearchQuery = rawSearchQuery === spName.toLowerCase() ? "" : spName.toLowerCase();
        $("#raw-search").value = rawSearchQuery ? spName : "";
        if (rawRevealTimer) { clearInterval(rawRevealTimer); rawRevealTimer = null; }
        renderRawTable(rawSearchQuery ? DATA.raw.rows.length : rawShowAll ? DATA.raw.rows.length : 10);
      });
    });

    $("#btn-show-all-raw").addEventListener("click", () => {
      rawShowAll = !rawShowAll;
      $("#btn-show-all-raw").textContent = rawShowAll ? "Ringkas 10 Baris" : `Tampilkan ${DATA.raw.rows.length}`;
      if (rawRevealTimer) { clearInterval(rawRevealTimer); rawRevealTimer = null; }
      renderRawTable(rawShowAll ? DATA.raw.rows.length : 10);
    });
  }

  function makeRawRowHtml(r, animate) {
    return `
      <tr class="${animate ? "row-reveal" : ""}">
        <td class="num">${r.id}</td>
        <td>${speciesPillHtml(r.species)}</td>
        <td>${r.island}</td>
        <td>${r.sex}</td>
        <td class="num">${r.bill_length.toFixed(1)}</td>
        <td class="num">${r.bill_depth.toFixed(1)}</td>
        <td class="num">${r.flipper_length.toFixed(1)}</td>
        <td class="num">${r.body_mass}</td>
      </tr>`;
  }

  function renderRawTable(limit) {
    const rows = DATA.raw.rows.filter((r) => {
      if (!rawSearchQuery) return true;
      return (
        r.species.toLowerCase().includes(rawSearchQuery) ||
        r.island.toLowerCase().includes(rawSearchQuery) ||
        r.sex.toLowerCase().includes(rawSearchQuery)
      );
    });
    const sliced = rows.slice(0, limit);
    $("#raw-tbody").innerHTML = sliced.map((r) => makeRawRowHtml(r, false)).join("");
    $("#raw-table-footer").innerHTML = `
      <span>Menampilkan <strong>${sliced.length}</strong> dari <strong>${rows.length}</strong> penguin (total ${DATA.raw.rows.length} lengkap)</span>
      <span>Sumber: <code>${DATA.meta.csv_file}</code></span>
    `;
  }

  function playRaw10Reveal() {
    if (rawRevealTimer) clearInterval(rawRevealTimer);
    const tbody = $("#raw-tbody");
    tbody.innerHTML = "";
    let count = 0;
    const top10 = DATA.raw.rows.slice(0, 10);
    isPlaying = true;
    updatePlayButton();
    rawRevealTimer = setInterval(() => {
      if (count >= top10.length) {
        clearInterval(rawRevealTimer);
        rawRevealTimer = null;
        isPlaying = false;
        updatePlayButton();
        return;
      }
      tbody.insertAdjacentHTML("beforeend", makeRawRowHtml(top10[count], true));
      count++;
      $("#raw-table-footer").innerHTML = `
        <span>Menampilkan <strong>${count}</strong> baris pertama (dari ${DATA.raw.rows.length} penguin lengkap)</span>
        <span>Gunakan pencarian / tombol spesies untuk memfilter</span>
      `;
    }, 100);
  }

  /* ========================================================================
     SLIDE 2 — 4 Fitur Langsung, MinMaxScaler (Default), & Outlier |z| > 3
     ======================================================================== */
  function initSlide2() {
    const featLinks = DATA.raw.feature_links || {};
    const makeChipLink = (name, cls, labelHtml) => {
      const linkInfo = featLinks[name];
      const href = linkInfo ? linkInfo.url : DATA.meta.source_url;
      const tip = linkInfo ? `${linkInfo.source} — Klik untuk membuka dokumentasi` : "Buka dokumentasi";
      return `<a class="feat-chip ${cls}" href="${href}" target="_blank" rel="noopener noreferrer" title="${tip}">${labelHtml}<span class="chip-ext" aria-hidden="true">↗</span></a>`;
    };

    $("#kept-features-grid").innerHTML = DATA.raw.features
      .map((f) => makeChipLink(f, "kept", `✓ ${f}`))
      .join("");

    $("#id-features-grid").innerHTML = DATA.raw.id_columns
      .map((f) => makeChipLink(f, "id-col", `Label: ${f}`))
      .join("");

    $$("[data-scaler-mode]").forEach((btn) => {
      btn.addEventListener("click", () => {
        scalerMode = btn.dataset.scalerMode;
        $$("[data-scaler-mode]").forEach((b) =>
          b.classList.toggle("active", b.dataset.scalerMode === scalerMode)
        );
        renderScalerView();
      });
    });

    $$("[data-outlier-mode]").forEach((btn) => {
      btn.addEventListener("click", () => {
        outlierMode = btn.dataset.outlierMode;
        $$("[data-outlier-mode]").forEach((b) =>
          b.classList.toggle("active", b.dataset.outlierMode === outlierMode)
        );
        renderOutlierView();
      });
    });

    renderScalerView();
    renderOutlierView();
    renderPrepCodeBlocks(null);

    $("#btn-run-prep").addEventListener("click", runPreprocessingLive);
  }

  function renderScalerView() {
    PenguinsCharts.renderScalerChart($("#scaler-chart"), DATA.preprocessing.scaler_compare, scalerMode);
    const box = $("#scaler-desc-box");
    const descriptions = {
      raw: {
        tone: "",
        html: "<strong>Data Asli (Tanpa Normalisasi):</strong> Skala antar fitur sangat timpang — <code>body_mass_g</code> (<code>σ = 805.22</code>) sekitar <strong>409× lebih besar</strong> dari <code>bill_depth_mm</code> (<code>σ = 1.97</code>), sehingga jarak Euclidean akan didominasi berat badan saja.",
      },
      minmax: {
        tone: "tone-teal",
        html: "<strong>MinMaxScaler (Rentang [0, 1]) — Dipakai di Proyek:</strong> Memetakan nilai terkecil ke <code>0</code> dan terbesar ke <code>1</code>. Karena <strong>0 outlier ekstrem</strong> di <code>|z| &gt; 3</code>, sebaran keempat fitur tetap merata (<code>σ = 0.20–0.24</code>, <code>IQR = 0.33–0.39</code>) dan tidak terperas.",
      },
      scaled: {
        tone: "tone-indigo",
        html: "<strong>StandardScaler (z-score, &mu; = 0, &sigma; = 1) — Opsi Pembanding:</strong> Menyamakan variansi semua fitur tepat <code>σ = 1.00</code> terhadap rata-rata populasi; hasil clustering-nya serupa dengan MinMaxScaler pada dataset bebas outlier ekstrem seperti Penguins.",
      },
    };
    const info = descriptions[scalerMode] || descriptions.minmax;
    box.className = `option-explain-box ${info.tone}`.trim();
    box.innerHTML = info.html;
  }

  function renderOutlierView() {
    const isThree = outlierMode === "3";
    const list = isThree ? DATA.preprocessing.outliers_3 : DATA.preprocessing.outliers_25;
    const thrLabel = isThree ? "|z| &gt; 3" : "|z| &gt; 2.5";

    const badge = $("#outlier-count-badge");
    badge.textContent = `${list.length} Penguin`;
    badge.className = list.length === 0 ? "badge-ok" : "badge-warn";
    $("#outlier-col-header").innerHTML = `Fitur Ekstrem (${thrLabel})`;

    if (list.length === 0) {
      $("#outliers-tbody").innerHTML = `
        <tr>
          <td colspan="4" class="empty-outlier-cell">
            ✓ Tidak ada penguin dengan <code>|z| &gt; 3</code> (0 dari ${DATA.raw.quality.n_rows_clean} penguin). Dataset bebas outlier ekstrem sehingga <strong>MinMaxScaler [0, 1]</strong> aman tanpa distorsi rentang.
          </td>
        </tr>`;
    } else {
      $("#outliers-tbody").innerHTML = list
        .map((o) => {
          const extStr = o.extremes
            .map((e) => `<code>${e.feature}: ${e.z > 0 ? "+" : ""}${e.z}</code>`)
            .join(" ");
          return `
            <tr>
              <td><strong>#${o.penguin_id}</strong> ${speciesPillHtml(o.species)}</td>
              <td>${o.island} · ${o.sex}</td>
              <td class="num"><strong>${o.l2_norm.toFixed(2)}</strong></td>
              <td>${extStr}</td>
            </tr>`;
        })
        .join("");
    }

    const box = $("#outlier-desc-box");
    if (isThree) {
      box.className = "option-explain-box tone-teal";
      box.innerHTML =
        "<strong>Ambang <code>|z| &gt; 3</code> (0 Penguin) — Dipakai di Proyek:</strong> Untuk sampel cukup besar (<code>N = 333</code>), aturan klasik <code>3σ</code> memverifikasi tidak ada anomali ekstrem yang merusak rentang <code>MinMaxScaler [0, 1]</code>.";
    } else {
      box.className = "option-explain-box tone-amber";
      box.innerHTML =
        "<strong>Ambang <code>|z| &gt; 2.5</code> (3 Penguin / 0.9%) — Opsi Pembanding:</strong> Ambang lebih longgar hanya menandai 3 penguin bertubuh besar (tertinggi <strong>#247 Gentoo</strong>, <code>Bill Length z = +2.86</code>) yang tetap dipertahankan untuk menguji sensitivitas 5 metode linkage.";
    }
  }

  function renderPrepCodeBlocks(activeStageId, doneIds, customBlocks) {
    const doneSet = new Set(doneIds || []);
    const blocks = customBlocks || DATA.code.preprocessing;
    $("#prep-stage-pills").innerHTML = blocks
      .map((b) => {
        const cls =
          b.id === activeStageId
            ? "stage-pill running"
            : doneSet.has(b.id)
              ? "stage-pill done"
              : "stage-pill";
        return `<span class="${cls}">${b.title}</span>`;
      })
      .join("");

    $("#prep-code-viewer").innerHTML = blocks
      .map(
        (b) => `
      <div class="code-block-section ${b.id === activeStageId ? "active-block" : ""}" data-block-id="${b.id}">
        ${PyHighlighter.highlightPython(b.code)}
      </div>`
      )
      .join("");

    if (activeStageId) {
      const target = $(`#prep-code-viewer [data-block-id="${activeStageId}"]`);
      if (target) target.scrollIntoView({ behavior: "smooth", block: "nearest" });
    }
  }

  async function runPreprocessingLive() {
    const btn = $("#btn-run-prep");
    btn.disabled = true;
    const reqScaler = scalerMode === "scaled" ? "scaled" : "minmax";
    const reqOutlier = Number(outlierMode);
    $("#prep-run-status").textContent = "Menjalankan 4 fungsi preprocessing di Python...";
    try {
      const resp = await fetch("/api/run/preprocessing", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          scaler_mode: reqScaler,
          outlier_threshold: reqOutlier,
        }),
      });
      const res = await resp.json();
      const done = [];
      for (const st of res.stages) {
        renderPrepCodeBlocks(st.id, done, res.code_blocks);
        $("#prep-run-status").textContent = `[${st.duration_ms} ms] ${st.summary}`;
        if (st.id === "normalize_features") {
          scalerMode = res.scaler_mode || reqScaler;
          $$("[data-scaler-mode]").forEach((b) =>
            b.classList.toggle("active", b.dataset.scalerMode === scalerMode)
          );
          renderScalerView();
        } else if (st.id === "detect_outliers") {
          renderOutlierView();
        }
        await new Promise((r) => setTimeout(r, 650));
        done.push(st.id);
      }
      renderPrepCodeBlocks(null, done, res.code_blocks);
      $("#prep-run-status").textContent = `✓ Selesai dijalankan oleh Python dalam ${res.total_ms} ms (333 × 4 siap clustering).`;
    } catch (err) {
      $("#prep-run-status").textContent = `Gagal menjalankan API: ${err.message}`;
    } finally {
      btn.disabled = false;
    }
  }

  /* ========================================================================
     SLIDE 3 — Konsep Agglomerative & 5 Metode Linkage
     ======================================================================== */
  function initSlide3() {
    $$("#s3-flow-steps .flow-step").forEach((el) => {
      el.addEventListener("click", () => {
        flowStep = Number(el.dataset.step);
        updateFlowHighlight();
      });
    });

    $$(".linkage-card").forEach((card) => {
      card.addEventListener("click", () => {
        dendroMethod = card.dataset.method;
        syncDendroMethodUI();
        goToSlide(3);
      });
    });
  }

  function updateFlowHighlight() {
    $$("#s3-flow-steps .flow-step").forEach((el, i) => {
      el.classList.toggle("active", i === flowStep);
    });
  }

  function playSlide3Flow() {
    if (flowTimer) clearInterval(flowTimer);
    isPlaying = true;
    updatePlayButton();
    flowTimer = setInterval(() => {
      flowStep = (flowStep + 1) % 4;
      updateFlowHighlight();
    }, 1100);
  }

  /* ========================================================================
     SLIDE 4 — Dendrogram Interaktif & Non-Monotonic Centroid
     ======================================================================== */
  function initSlide4() {
    $$("#dendro-method-tabs .seg-tab").forEach((btn) => {
      btn.addEventListener("click", () => {
        dendroMethod = btn.dataset.method;
        dendroGridMode = false;
        syncDendroMethodUI();
        resetDendroAnimation(true);
      });
    });

    $("#btn-toggle-2x3").addEventListener("click", () => {
      dendroGridMode = !dendroGridMode;
      syncDendroGridVisibility();
    });
    $("#btn-back-single").addEventListener("click", () => {
      dendroGridMode = false;
      syncDendroGridVisibility();
    });

    $$("[data-anim-mode]").forEach((btn) => {
      btn.addEventListener("click", () => {
        $$("[data-anim-mode]").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        dendroAnimMode = btn.dataset.animMode;
        resetDendroAnimation(false);
        playDendroAnimation();
      });
    });

    $$("[data-cut-k]").forEach((btn) => {
      btn.addEventListener("click", () => setDendroK(Number(btn.dataset.cutK)));
    });

    $("#dendro-k-slider").addEventListener("input", (e) => setDendroK(Number(e.target.value)));
    $("#dendro-speed").addEventListener("input", (e) => { dendroSpeed = Number(e.target.value); });
    $("#btn-run-linkage").addEventListener("click", runLinkageLive);

    renderLinkageCodeBlock([]);
  }

  function syncDendroMethodUI() {
    $$("#dendro-method-tabs .seg-tab").forEach((b) =>
      b.classList.toggle("active", b.dataset.method === dendroMethod)
    );
    syncDendroGridVisibility();
  }

  function syncDendroGridVisibility() {
    $("#dendro-single-view").classList.toggle("hidden", dendroGridMode);
    $("#dendro-single-controls").classList.toggle("hidden", dendroGridMode);
    $("#dendro-grid-view").classList.toggle("hidden", !dendroGridMode);
    $("#btn-toggle-2x3").classList.toggle("active", dendroGridMode);

    if (dendroGridMode) {
      stopAllAnimations();
      PenguinsCharts.renderDendrogramGrid2x3(
        $("#dendro-2x3-container"),
        DATA.linkages,
        (selectedMethod) => {
          dendroMethod = selectedMethod;
          dendroGridMode = false;
          syncDendroMethodUI();
          resetDendroAnimation(true);
        }
      );
    } else {
      renderCurrentDendrogram();
    }
  }

  function setDendroK(newK) {
    dendroK = newK;
    $("#dendro-k-slider").value = String(newK);
    $("#dendro-k-val").textContent = `k=${newK}`;
    $$("[data-cut-k]").forEach((b) => b.classList.toggle("active", Number(b.dataset.cutK) === newK));
    renderCurrentDendrogram();
  }

  function renderCurrentDendrogram() {
    const ld = DATA.linkages[dendroMethod];
    const cut = ld.cuts[String(dendroK)];

    $("#dendro-coph-badge").textContent = `Cophenetic r = ${ld.cophenetic_corr.toFixed(4)}`;
    $("#dendro-ari-badge").textContent = `ARI Spesies = ${cut.ari_species.toFixed(4)}`;
    const monoBadge = $("#dendro-mono-badge");
    if (ld.is_monotonic) {
      monoBadge.className = "badge-ok";
      monoBadge.textContent = "Monotonic (0 inversi)";
    } else {
      monoBadge.className = "badge-danger";
      monoBadge.textContent = `⚠ Non-monotonic: ${ld.n_inversions} inversi`;
    }
    $("#dendro-step-badge").textContent = `Merge ${dendroVisibleStep} / ${dendroTotalSteps}`;

    const pillsHtml = Object.entries(cut.cluster_sizes)
      .map(([cidStr, cnt]) => {
        const cidNum = Number(cidStr.replace("C", ""));
        const col = PenguinsCharts.clusterColor(cidNum);
        const dom = cut.cluster_species ? cut.cluster_species[cidStr] : "";
        return `<span class="c-pill" title="Dominasi: ${dom}"><span class="c-dot" style="background:${col}"></span>${cidStr}: ${cnt} (${dom})</span>`;
      })
      .join("");
    $("#dendro-sizes-bar").innerHTML = pillsHtml;

    PenguinsCharts.renderDendrogram($("#dendro-svg-wrap"), ld, {
      k: dendroK,
      visibleStep: dendroVisibleStep,
      animMode: dendroAnimMode,
      onNodeHover: (m, evt) => {
        updateMergeDetailBox(m);
        const invHtml = m.branch_inversion
          ? `<div class="tt-warn">⚠ Inversi Non-Monotonic (Δ = ${m.delta.toFixed(4)})</div>`
          : "";
        showTooltip(
          `<div class="tt-title">Merge #${m.step} (${dendroMethod})</div>
           <div>Height (Euclidean): <strong>${m.y.toFixed(4)}</strong></div>
           <div>Ukuran cluster: <strong>${m.size} penguin</strong></div>
           <div>Spesies: <strong>${m.species_summary}</strong></div>
           ${invHtml}
           <div class="tt-muted">Sampel: ${m.sample_members.join(", ")}${m.size > m.sample_members.length ? ", ..." : ""}</div>`,
          evt
        );
      },
      onNodeLeave: hideTooltip,
      onNodeClick: (m) => updateMergeDetailBox(m),
    });

    const latest = ld.merges[Math.max(0, dendroVisibleStep - 1)];
    if (latest) updateMergeDetailBox(latest);
  }

  function updateMergeDetailBox(m) {
    const invTag = m.branch_inversion
      ? `<span class="badge-danger" style="margin-left:6px">Inversi Δ=${m.delta.toFixed(4)}</span>`
      : "";
    $("#dendro-merge-detail").innerHTML = `
      <div><strong>Step Merge #${m.step} / ${dendroTotalSteps}</strong> ${invTag}</div>
      <div class="mt-6">Jarak Euclidean: <strong>${m.y.toFixed(4)}</strong> · Ukuran: <strong>${m.size} penguin</strong></div>
      <div class="mt-6">Komposisi spesies: <strong>${m.species_summary}</strong></div>
      <div class="mt-6" style="color:#475569">Sampel: <em>${m.sample_members.join(", ")}${m.size > m.sample_members.length ? ", ..." : ""}</em></div>
    `;
  }

  function resetDendroAnimation(showComplete) {
    if (dendroRaf) { cancelAnimationFrame(dendroRaf); dendroRaf = null; }
    dendroPlaying = false;
    isPlaying = false;
    updatePlayButton();
    if (showComplete) {
      dendroVisibleStep = dendroTotalSteps;
    } else {
      dendroVisibleStep = dendroAnimMode === "focus" ? Math.max(1, dendroTotalSteps - 15) : 1;
    }
    renderCurrentDendrogram();
  }

  function playDendroAnimation() {
    if (dendroGridMode) return;
    if (dendroVisibleStep >= dendroTotalSteps) {
      dendroVisibleStep = dendroAnimMode === "focus" ? Math.max(1, dendroTotalSteps - 15) : 1;
    }
    dendroPlaying = true;
    isPlaying = true;
    updatePlayButton();

    let lastTime = performance.now();
    function tick(now) {
      if (!dendroPlaying) return;
      const interval = dendroAnimMode === "focus"
        ? Math.max(90, 520 - dendroSpeed * 42)
        : Math.max(14, 95 - dendroSpeed * 8);

      if (now - lastTime >= interval) {
        lastTime = now;
        const stepInc = dendroAnimMode === "full" ? Math.max(2, dendroSpeed) : 1;
        dendroVisibleStep = Math.min(dendroTotalSteps, dendroVisibleStep + stepInc);
        renderCurrentDendrogram();
        if (dendroVisibleStep >= dendroTotalSteps) {
          dendroPlaying = false;
          isPlaying = false;
          updatePlayButton();
          return;
        }
      }
      dendroRaf = requestAnimationFrame(tick);
    }
    dendroRaf = requestAnimationFrame(tick);
  }

  function renderLinkageCodeBlock(highlightLines, activeStageLabel) {
    const stages = [
      { id: "pdist", label: "pdist(Euclidean)" },
      { id: "linkage", label: `linkage('${dendroMethod}')` },
      { id: "cophenet", label: "cophenet & is_monotonic" },
      { id: "fcluster", label: `fcluster(k=${dendroK})` },
      { id: "metrics", label: "Sil, DBI & ARI" },
    ];
    $("#linkage-stage-pills").innerHTML = stages
      .map((s) => {
        const cls = s.id === activeStageLabel ? "stage-pill running" : activeStageLabel === "done" ? "stage-pill done" : "stage-pill";
        return `<span class="${cls}">${s.label}</span>`;
      })
      .join("");

    $("#linkage-code-viewer").innerHTML = PyHighlighter.highlightPython(
      DATA.code.linkage,
      highlightLines
    );
  }

  async function runLinkageLive() {
    const btn = $("#btn-run-linkage");
    btn.disabled = true;
    $("#linkage-run-status").textContent = `Menjalankan SciPy linkage('${dendroMethod}', k=${dendroK})...`;
    try {
      const resp = await fetch("/api/run/linkage", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ method: dendroMethod, k: dendroK }),
      });
      const res = await resp.json();
      const stageSeq = [
        { id: "pdist", lines: [8], msg: "1/5 Menghitung matriks jarak Euclidean (pdist)..." },
        { id: "linkage", lines: [9], msg: `2/5 Membangun linkage matrix Z (${dendroMethod})...` },
        { id: "cophenet", lines: [10, 11, 12], msg: `3/5 Cophenetic=${res.cophenetic_corr.toFixed(4)} | Monotonic=${res.is_monotonic}` },
        { id: "fcluster", lines: [13], msg: `4/5 Memotong dendrogram pada k=${res.k}: ${res.cluster_sizes_str}` },
        { id: "metrics", lines: [14, 15, 16, 17, 18, 19, 20], msg: `5/5 Sil=${res.silhouette.toFixed(4)} | DBI=${res.davies_bouldin.toFixed(4)} | ARI=${res.ari_species.toFixed(4)}` },
      ];
      for (const st of stageSeq) {
        renderLinkageCodeBlock(st.lines, st.id);
        $("#linkage-run-status").textContent = st.msg;
        await new Promise((r) => setTimeout(r, 400));
      }
      renderLinkageCodeBlock([], "done");
      $("#linkage-run-status").textContent =
        `✓ Python selesai (${res.duration_ms} ms) | Sil=${res.silhouette.toFixed(4)} | ARI=${res.ari_species.toFixed(4)}`;
      resetDendroAnimation(false);
      playDendroAnimation();
    } catch (err) {
      $("#linkage-run-status").textContent = `Galat: ${err.message}`;
    } finally {
      btn.disabled = false;
    }
  }

  /* ========================================================================
     SLIDE 5 — Ringkasan & Kesimpulan Slide 1–4
     ======================================================================== */
  function initSlide5Summary() {
    const q = DATA.raw.quality;
    const scaler = DATA.preprocessing.scaler_compare;
    const mass = scaler.find((s) => s.feature === "body_mass_g");
    const depth = scaler.find((s) => s.feature === "bill_depth_mm");

    const methodOrder = ["single", "complete", "average", "centroid", "ward"];
    const methodNames = {
      single: "Single",
      complete: "Complete",
      average: "Average",
      centroid: "Centroid",
      ward: "Ward",
    };

    const linkageRowsHtml = methodOrder
      .map((m) => {
        const p = DATA.linkages[m];
        const cut3 = p.cuts["3"];
        const sizesK3 = Object.values(cut3.cluster_sizes).sort((a, b) => b - a);
        const monoLabel = p.is_monotonic
          ? `<span class="s5-pill ok">Monoton (0)</span>`
          : `<span class="s5-pill warn">Non-Monoton (${p.n_inversions})</span>`;
        const rowCls = m === "ward" ? ' class="s5-row-highlight"' : "";
        return `
          <tr${rowCls}>
            <td><strong>${methodNames[m]}</strong></td>
            <td class="num">${p.cophenetic_corr.toFixed(4)}</td>
            <td>${monoLabel}</td>
            <td class="num">${sizesK3.join(" / ")}</td>
            <td class="num"><strong>${cut3.ari_species.toFixed(4)}</strong></td>
          </tr>`;
      })
      .join("");

    const wardK3 = Object.values(DATA.linkages.ward.cuts["3"].cluster_sizes)
      .sort((a, b) => b - a)
      .join(", ");
    const wardAri = DATA.linkages.ward.cuts["3"].ari_species.toFixed(4);
    const avgCoph = DATA.linkages.average.cophenetic_corr.toFixed(4);
    const centroidInv = DATA.linkages.centroid.n_inversions;

    const cards = [
      {
        slideIdx: 0,
        badge: "Slide 1 · Data Mentah & Inspeksi",
        metric: `${q.n_rows_raw} → ${q.n_rows_clean} penguin × 4 fitur`,
        title: "Dataset Ringkas (4 Fitur Numerik), Skala Sangat Timpang",
        points: [
          `Dari <strong>${q.n_rows_raw} baris mentah</strong>, hanya <strong>${q.missing_rows} baris</strong> tak lengkap yang dihapus (0 duplikat) sehingga tersisa <strong>${q.n_rows_clean} penguin</strong> (146 Adelie, 119 Gentoo, 68 Chinstrap).`,
          `Ketimpangan skala mencolok: <code>body_mass_g</code> (<code>std = ${mass.raw_std.toFixed(2)}</code>) sekitar <strong>~${Math.round(mass.raw_std / depth.raw_std)}× lebih besar</strong> dari <code>bill_depth_mm</code> (<code>std = ${depth.raw_std.toFixed(2)}</code>).`,
          `Struktur tabel sederhana: hanya 4 fitur fisik numerik + 3 kolom kategori label (<code>species</code>, <code>island</code>, <code>sex</code>).`,
        ],
      },
      {
        slideIdx: 1,
        badge: "Slide 2 · Preprocessing & Outlier",
        metric: `MinMaxScaler · ${DATA.preprocessing.n_outliers_3} Outlier (|z| > 3)`,
        title: "Langsung Siap Olah Tanpa Seleksi Fitur + Bebas Outlier Ekstrem",
        points: [
          `<strong>0 fitur numerik dibuang:</strong> keempat pengukuran tubuh langsung dipakai tanpa masalah multikolinearitas atau dekomposisi linear.`,
          `<strong>0 outlier</strong> pada ambang <code>|z| &gt; 3</code> (hanya ${DATA.preprocessing.n_outliers_25} penguin di <code>|z| &gt; 2.5</code>), membuktikan dataset bersih dari anomali ekstrem.`,
          `<code>MinMaxScaler [0, 1]</code> menyamakan seluruh rentang fitur secara proporsional (<code>σ = 0.20–0.24</code>, <code>IQR = 0.33–0.39</code>) tanpa penyempitan akibat outlier.`,
        ],
      },
      {
        slideIdx: 2,
        badge: "Slide 3 · Algoritma & 5 Linkage",
        metric: `333 → 332 Merge → k = 3, 4`,
        title: "Satu Kerangka Bottom-Up, 5 Cara Mengukur Jarak Cluster",
        points: [
          `Setiap penguin berawal sebagai <strong>333 cluster tunggal</strong>, lalu digabung <strong>332 langkah</strong> memakai matriks jarak <strong>Euclidean</strong> pada ruang <code>[0, 1]</code>.`,
          `<strong>Single</strong> (min) peka <em>chaining</em>; <strong>Complete</strong> (max) kompak 0 singleton; <strong>Average</strong> (UPGMA) kompromi rata-rata berpasangan.`,
          `<strong>Centroid</strong> berisiko <em>non-monotonic</em>; <strong>Ward</strong> meminimalkan kenaikan variansi internal (<code>&Delta;SSE</code>) untuk cluster paling seimbang.`,
        ],
      },
      {
        slideIdx: 3,
        badge: "Slide 4 · Hasil Dendrogram (k = 3)",
        metric: `Ward ARI = ${wardAri} (0 Singleton)`,
        title: "Perbandingan Nyata 5 Dendrogram (332 Langkah Merge)",
        tableHtml: `
          <div class="table-scroll s5-table-wrap">
            <table class="data-table compact s5-mini-table">
              <thead>
                <tr>
                  <th>Metode</th>
                  <th class="num">Cophenetic r</th>
                  <th>Monotonisitas</th>
                  <th class="num">Ukuran (k = 3)</th>
                  <th class="num">ARI Spesies</th>
                </tr>
              </thead>
              <tbody>${linkageRowsHtml}</tbody>
            </table>
          </div>
          <p class="s5-note"><code>Average</code> mencatat <em>cophenetic</em> tertinggi (${avgCoph}), <code>Centroid</code> mengalami <strong>${centroidInv} inversi</strong>, sedangkan <strong><code>Ward</code></strong> paling seimbang (${wardK3}) dengan kecocokan spesies tertinggi (<strong>ARI = ${wardAri}</strong>).</p>`,
      },
    ];

    const host = $("#s5-summary-grid");
    host.innerHTML = cards
      .map(
        (c) => `
      <article class="summary-14-card" data-target-slide="${c.slideIdx}">
        <div class="conc-top">
          <button type="button" class="s5-jump-badge" data-jump-slide="${c.slideIdx}">${c.badge} ↗</button>
          <span class="conc-metric">${c.metric}</span>
        </div>
        <h3 class="conc-title">${c.title}</h3>
        ${
          c.points
            ? `<ul class="s5-points">${c.points.map((pt) => `<li>${pt}</li>`).join("")}</ul>`
            : c.tableHtml
        }
      </article>`
      )
      .join("");

    host.querySelectorAll("[data-jump-slide]").forEach((btn) => {
      btn.addEventListener("click", () => goToSlide(Number(btn.dataset.jumpSlide)));
    });

    $("#btn-s5-back-1").addEventListener("click", () => goToSlide(0));
    $("#btn-s5-back-4").addEventListener("click", () => goToSlide(3));
  }

  function revealSlide5Summary() {
    const cards = $$("#s5-summary-grid .summary-14-card");
    cards.forEach((c) => c.classList.remove("visible"));
    concTimers.forEach((t) => clearTimeout(t));
    concTimers = cards.map((c, idx) =>
      setTimeout(() => c.classList.add("visible"), idx * 120)
    );
  }

  /* ========================================================================
     Global Controls (Prev / Next / Play / Pause / Reset + Keyboard)
     ======================================================================== */
  function handlePlayPause() {
    if (isPlaying) {
      stopAllAnimations();
      return;
    }
    if (currentSlide === 0) {
      rawShowAll = false;
      rawSearchQuery = "";
      $("#raw-search").value = "";
      playRaw10Reveal();
    } else if (currentSlide === 1) {
      runPreprocessingLive();
    } else if (currentSlide === 2) {
      playSlide3Flow();
    } else if (currentSlide === 3) {
      dendroGridMode = false;
      syncDendroGridVisibility();
      playDendroAnimation();
    } else if (currentSlide === 4) {
      revealSlide5Summary();
    }
  }

  function handleReset() {
    stopAllAnimations();
    if (currentSlide === 0) {
      rawShowAll = false;
      rawSearchQuery = "";
      $("#raw-search").value = "";
      $("#btn-show-all-raw").textContent = `Tampilkan ${DATA.raw.rows.length}`;
      renderRawTable(10);
    } else if (currentSlide === 1) {
      scalerMode = "minmax";
      $$("[data-scaler-mode]").forEach((b) => b.classList.toggle("active", b.dataset.scalerMode === "minmax"));
      renderScalerView();
      outlierMode = "3";
      $$("[data-outlier-mode]").forEach((b) => b.classList.toggle("active", b.dataset.outlierMode === "3"));
      renderOutlierView();
      renderPrepCodeBlocks(null, []);
    } else if (currentSlide === 2) {
      flowStep = 0;
      updateFlowHighlight();
    } else if (currentSlide === 3) {
      dendroGridMode = false;
      setDendroK(3);
      resetDendroAnimation(false);
    } else if (currentSlide === 4) {
      revealSlide5Summary();
    }
  }

  function bindGlobalNavigation() {
    $("#btn-prev").addEventListener("click", () => goToSlide(currentSlide - 1));
    $("#btn-next").addEventListener("click", () => goToSlide(currentSlide + 1));
    $("#btn-play").addEventListener("click", handlePlayPause);
    $("#btn-reset").addEventListener("click", handleReset);

    document.addEventListener("keydown", (e) => {
      if (e.target && (e.target.tagName === "INPUT" || e.target.tagName === "TEXTAREA")) {
        return;
      }
      if (e.key === "ArrowRight") {
        e.preventDefault();
        goToSlide(currentSlide + 1);
      } else if (e.key === "ArrowLeft") {
        e.preventDefault();
        goToSlide(currentSlide - 1);
      } else if (e.code === "Space") {
        e.preventDefault();
        handlePlayPause();
      }
    });
  }

  document.addEventListener("DOMContentLoaded", init);
})();
