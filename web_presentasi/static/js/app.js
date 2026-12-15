/**
 * Main Interactive Presentation Controller (7 Slides, 3 Speakers, 100% Offline)
 * Connects to local Flask backend (/api/bootstrap, /api/run/preprocessing, /api/run/linkage).
 */
(function () {
  "use strict";

  // Fokus pada Slide 1–5 (Slide 1–4 + Slide 5 Kesimpulan; slide lanjutan di-skip/disembunyikan)
  const TOTAL_SLIDES = 5;

  let DATA = null;
  let currentSlide = 0;

  // Slide 1 state
  let rawRevealTimer = null;
  let rawShowAll = false;
  let rawSearchQuery = "";

  // Slide 2 state
  let featFiltered = false;
  let scalerMode = "raw";
  let outlierMode = "2.5";

  // Slide 3 state
  let flowTimer = null;
  let flowStep = 0;

  // Slide 4 state (Dendrogram)
  let dendroMethod = "ward";
  let dendroK = 4;
  let dendroAnimMode = "focus"; // "focus" (last 15 merges) | "full" (1..148)
  let dendroVisibleStep = 148;
  let dendroPlaying = false;
  let dendroRaf = null;
  let dendroSpeed = 5;
  let dendroGridMode = false;

  // Slide 5 state
  let evalMode = "both";

  // Slide 6 state
  let pcaMethod = "ward";
  let pcaController = null;

  // Slide 7 state
  let concTimers = [];

  // Play state (context-aware per slide)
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

    buildSlideDots();
    initSlide1();
    initSlide2();
    initSlide3();
    initSlide4();
    initSlide5Summary();
    if (TOTAL_SLIDES >= 6) {
      initSlide5();
      initSlide6();
      initSlide7();
    }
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

    // Trigger subtle slide-entry animations automatically
    if (currentSlide === 0 && !rawShowAll && !rawSearchQuery) {
      playRaw10Reveal();
    } else if (currentSlide === 1) {
      renderScalerView();
      renderOutlierView();
    } else if (currentSlide === 3) {
      renderCurrentDendrogram();
    } else if (currentSlide === 4) {
      revealSlide5Summary();
    } else if (currentSlide === 5) {
      renderSlide5Evaluation();
    } else if (currentSlide === 7) {
      revealConclusions();
    }
  }

  /* ========================================================================
     SLIDE 1 — Sumber & Data Mentah
     ======================================================================== */
  function initSlide1() {
    const m = DATA.meta;
    const q = DATA.raw.quality;
    $("#s1-meta-cards").innerHTML = `
      <div class="meta-tile">
        <span class="mt-label">Sumber Resmi</span>
        <a class="mt-val mt-link" href="${m.source_url}" target="_blank" rel="noopener noreferrer">WHR 2021 ↗</a>
        <a class="mt-sub mt-sub-link" href="/view?path=${encodeURIComponent(m.source_file)}" target="_blank" rel="noopener noreferrer">${m.source_file}</a>
      </div>
      <div class="meta-tile">
        <span class="mt-label">Tanggal Akses</span>
        <span class="mt-val">${m.access_date}</span>
        <span class="mt-sub">Ref: Kaggle ${m.kaggle_ref.split("/")[0]}</span>
      </div>
      <div class="meta-tile">
        <span class="mt-label">Dimensi Data</span>
        <span class="mt-val">${q.n_rows} × ${q.n_cols}</span>
        <span class="mt-sub">149 Negara · 20 Kolom</span>
      </div>
      <div class="meta-tile">
        <span class="mt-label">Kualitas Data</span>
        <span class="mt-val">${q.missing_total} Missing</span>
        <span class="mt-sub">${q.dup_rows} Duplikat · Siap Olah</span>
      </div>
    `;

    // df.describe()
    $("#describe-tbody").innerHTML = DATA.raw.describe
      .map(
        (r) => `
      <tr>
        <td><strong>${r.feature}</strong></td>
        <td class="num">${r.mean.toFixed(2)}</td>
        <td class="num">${r.std.toFixed(2)}</td>
        <td class="num">${r.min.toFixed(2)}</td>
        <td class="num">${r.max.toFixed(2)}</td>
      </tr>`
      )
      .join("");

    // df.info()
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
      renderRawTable(rawSearchQuery ? 149 : rawShowAll ? 149 : 10);
    });

    $("#btn-find-indo").addEventListener("click", () => {
      rawShowAll = true;
      rawSearchQuery = "";
      $("#raw-search").value = "";
      renderRawTable(149);
      const indoTr = $("#raw-tbody .row-indonesia");
      if (indoTr) indoTr.scrollIntoView({ behavior: "smooth", block: "center" });
    });

    $("#btn-show-all-raw").addEventListener("click", () => {
      rawShowAll = !rawShowAll;
      $("#btn-show-all-raw").textContent = rawShowAll ? "Ringkas 10 Baris" : "Tampilkan 149";
      if (rawRevealTimer) { clearInterval(rawRevealTimer); rawRevealTimer = null; }
      renderRawTable(rawShowAll ? 149 : 10);
    });
  }

  function makeRawRowHtml(r, animate) {
    const cls = [r.is_indonesia ? "row-indonesia" : "", animate ? "row-reveal" : ""].filter(Boolean).join(" ");
    return `
      <tr class="${cls}">
        <td class="num">${r.rank}</td>
        <td>${r.is_indonesia ? "★ " : ""}${r.country}</td>
        <td>${r.region}</td>
        <td class="num">${r.ladder.toFixed(3)}</td>
        <td class="num">${r.gdp.toFixed(3)}</td>
        <td class="num">${r.social.toFixed(3)}</td>
        <td class="num">${r.life.toFixed(1)}</td>
        <td class="num">${r.freedom.toFixed(3)}</td>
        <td class="num">${r.generosity.toFixed(3)}</td>
        <td class="num">${r.corruption.toFixed(3)}</td>
      </tr>`;
  }

  function renderRawTable(limit) {
    const rows = DATA.raw.rows.filter((r) => {
      if (!rawSearchQuery) return true;
      return r.country.toLowerCase().includes(rawSearchQuery) || r.region.toLowerCase().includes(rawSearchQuery);
    });
    const sliced = rows.slice(0, limit);
    $("#raw-tbody").innerHTML = sliced.map((r) => makeRawRowHtml(r, false)).join("");
    $("#raw-table-footer").innerHTML = `
      <span>Menampilkan <strong>${sliced.length}</strong> dari <strong>${rows.length}</strong> negara (total 149)</span>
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
        <span>Menampilkan <strong>${count}</strong> baris pertama (dari 149 negara)</span>
        <span>Gunakan pencarian / "Tampilkan 149" untuk semua baris</span>
      `;
    }, 110);
  }

  /* ========================================================================
     SLIDE 2 — Seleksi Fitur, StandardScaler, Outlier & Run Preprocessing
     ======================================================================== */
  function initSlide2() {
    const featLinks = DATA.raw.feature_links || {};
    const makeChipLink = (name, cls, labelHtml, extraAttrs = "") => {
      const linkInfo = featLinks[name];
      const href = linkInfo ? linkInfo.url : DATA.meta.source_url;
      const tip = linkInfo
        ? `${linkInfo.source} — Klik untuk membuka paragraf penjelasan di tab baru`
        : "Buka sumber resmi World Happiness Report (tab baru)";
      return `<a class="feat-chip ${cls}" href="${href}" target="_blank" rel="noopener noreferrer" title="${tip}" ${extraAttrs}>${labelHtml}<span class="chip-ext" aria-hidden="true">↗</span></a>`;
    };

    const keptHost = $("#kept-features-grid");
    keptHost.innerHTML =
      DATA.raw.features
        .map((f) => makeChipLink(f, "kept", `✓ ${f}`))
        .join("") +
      DATA.raw.id_columns
        .map((f) => makeChipLink(f, "id-col", `Label: ${f}`))
        .join("");

    const excHost = $("#excluded-features-grid");
    excHost.innerHTML = DATA.raw.excluded_columns
      .map((c, idx) =>
        makeChipLink(c.name, "excluded", `✕ ${c.name}`, `data-exc-idx="${idx}"`)
      )
      .join("");

    excHost.querySelectorAll(".feat-chip.excluded").forEach((chip) => {
      const info = DATA.raw.excluded_columns[Number(chip.dataset.excIdx)];
      const linkInfo = featLinks[info.name];
      const srcNote = linkInfo
        ? `<div class="tt-muted" style="margin-top:4px;"><strong>Klik ↗:</strong> ${linkInfo.source}</div>`
        : "";
      chip.addEventListener("mouseenter", (evt) => {
        showTooltip(
          `<div class="tt-title">${info.name}</div><div class="tt-warn">${info.category}</div><div class="tt-muted">${info.reason}</div>${srcNote}`,
          evt
        );
      });
      chip.addEventListener("mouseleave", hideTooltip);
    });

    $("#btn-toggle-feat-anim").addEventListener("click", () => {
      featFiltered = !featFiltered;
      applyFeatureFilterVisual();
    });

    // StandardScaler vs MinMaxScaler tabs
    $$("[data-scaler-mode]").forEach((btn) => {
      btn.addEventListener("click", () => {
        scalerMode = btn.dataset.scalerMode;
        $$("[data-scaler-mode]").forEach((b) =>
          b.classList.toggle("active", b.dataset.scalerMode === scalerMode)
        );
        renderScalerView();
      });
    });

    // Outlier threshold tabs (|z| > 2.5 vs |z| > 3)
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

    // Render real Python preprocessing source code blocks
    renderPrepCodeBlocks(null);

    $("#btn-run-prep").addEventListener("click", runPreprocessingLive);
  }

  function renderScalerView() {
    WHRCharts.renderScalerChart($("#scaler-chart"), DATA.preprocessing.scaler_compare, scalerMode);
    const box = $("#scaler-desc-box");
    const descriptions = {
      raw: {
        tone: "",
        html: "<strong>Data Asli (Tanpa Standarisasi):</strong> Rentang &amp; sebaran tiap fitur sangat timpang — <code>Healthy life expectancy</code> (<code>σ = 6.76</code>) ~<strong>60× lebih besar</strong> dari <code>Freedom</code> (<code>σ = 0.11</code>), sehingga fitur berskala besar akan mendominasi jarak Euclidean.",
      },
      scaled: {
        tone: "tone-teal",
        html: "<strong>StandardScaler (z-score, &mu; = 0, &sigma; = 1) — Dipakai di Proyek:</strong> Menyamakan variansi semua fitur tepat <code>σ = 1.00</code> agar bobot jarak Euclidean &amp; metode <strong>Ward</strong> adil, sekaligus menjaga posisi relatif outlier.",
      },
      minmax: {
        tone: "tone-indigo",
        html: "<strong>MinMaxScaler (Rentang [0, 1]) — Opsi Pembanding:</strong> Mengubah nilai ke <code>0–1</code>, tetapi <strong>sensitif outlier</strong>: nilai ekstrem Singapura &amp; Indonesia menekan 50% negara lain ke rentang sempit (<code>IQR 0.21–0.25</code>) dan sebarannya tetap tidak seragam (<code>σ = 0.18–0.24</code>).",
      },
    };
    const info = descriptions[scalerMode] || descriptions.raw;
    box.className = `option-explain-box ${info.tone}`.trim();
    box.innerHTML = info.html;
  }

  function renderOutlierView() {
    const isThree = outlierMode === "3";
    const list = isThree ? DATA.preprocessing.outliers_3 : DATA.preprocessing.outliers;
    const thrLabel = isThree ? "|z| &gt; 3" : "|z| &gt; 2.5";

    $("#outlier-count-badge").textContent = `${list.length} Negara`;
    $("#outlier-col-header").innerHTML = `Fitur Ekstrem (${thrLabel})`;

    $("#outliers-tbody").innerHTML = list
      .map((o) => {
        const extStr = o.extremes
          .map(
            (e) =>
              `<code>${e.feature.replace("Perceptions of corruption", "Corruption").replace("Freedom to make life choices", "Freedom")}: ${e.z > 0 ? "+" : ""}${e.z}</code>`
          )
          .join(" ");
        return `
          <tr class="${o.is_indonesia ? "row-indonesia" : ""}">
            <td>${o.is_indonesia ? "★ " : ""}${o.country}</td>
            <td>${o.region}</td>
            <td class="num"><strong>${o.l2_norm.toFixed(2)}</strong></td>
            <td>${extStr}</td>
          </tr>`;
      })
      .join("");

    const box = $("#outlier-desc-box");
    if (isThree) {
      box.className = "option-explain-box tone-amber";
      box.innerHTML =
        "<strong>Ambang <code>|z| &gt; 3</code> (7 Negara) — Opsi Pembanding:</strong> Aturan klasik <code>3σ</code> terlalu ketat untuk sampel kecil (149 negara): hanya menangkap 7 negara dan <strong>melewatkan 8 kasus ekstrem</strong> seperti <strong>Haiti</strong> (<code>L2 = 5.03</code>, #2) &amp; <strong>Burundi</strong> (<code>L2 = 4.71</code>, #5).";
    } else {
      box.className = "option-explain-box tone-teal";
      box.innerHTML =
        "<strong>Ambang <code>|z| &gt; 2.5</code> (15 Negara) — Dipakai di Proyek:</strong> Lebih peka untuk sampel kecil 149 negara dan jarak 7 dimensi sekaligus, sehingga kasus ekstrem seperti <strong>Haiti</strong> (#2), <strong>Burundi</strong> (#5), hingga <strong>Indonesia</strong> ikut terpetakan (hanya ditandai, tidak dihapus).";
    }
  }

  function applyFeatureFilterVisual() {
    $$("#excluded-features-grid .feat-chip").forEach((c) => c.classList.toggle("dimmed", featFiltered));
    $("#btn-toggle-feat-anim").textContent = featFiltered ? "Tampilkan 20 Kolom" : "Filter 11 Kolom";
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
    const reqScaler = scalerMode === "minmax" ? "minmax" : "scaled";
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
        if (st.id === "select_features") {
          featFiltered = true;
          applyFeatureFilterVisual();
        } else if (st.id === "standardize_features") {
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
      $("#prep-run-status").textContent = `✓ Selesai dijalankan oleh Python dalam ${res.total_ms} ms (149 × 7 siap clustering).`;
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
      btn.addEventListener("click", () => {
        setDendroK(Number(btn.dataset.cutK));
      });
    });

    $("#dendro-k-slider").addEventListener("input", (e) => {
      setDendroK(Number(e.target.value));
    });

    $("#dendro-speed").addEventListener("input", (e) => {
      dendroSpeed = Number(e.target.value);
    });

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
      WHRCharts.renderDendrogramGrid2x3(
        $("#dendro-2x3-container"),
        DATA.linkages,
        DATA.evaluation,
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
    const monoBadge = $("#dendro-mono-badge");
    if (ld.is_monotonic) {
      monoBadge.className = "badge-ok";
      monoBadge.textContent = "Monotonic (0 inversi)";
    } else {
      monoBadge.className = "badge-danger";
      monoBadge.textContent = `⚠ Non-monotonic: ${ld.n_inversions} inversi terdeteksi`;
    }

    $("#dendro-step-badge").textContent = `Merge ${dendroVisibleStep} / ${ld.merges.length}`;

    // Cluster size pills
    const pillsHtml = Object.entries(cut.cluster_sizes)
      .map(([cidStr, cnt]) => {
        const cidNum = Number(cidStr.replace("C", ""));
        const col = WHRCharts.clusterColor(cidNum);
        const isIndo = cut.indonesia.cluster === cidStr;
        return `<span class="c-pill"><span class="c-dot" style="background:${col}"></span>${cidStr}: ${cnt}${isIndo ? " ★" : ""}</span>`;
      })
      .join("");
    $("#dendro-sizes-bar").innerHTML = pillsHtml;

    WHRCharts.renderDendrogram($("#dendro-svg-wrap"), ld, {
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
           <div>Ukuran cluster: <strong>${m.size} negara</strong></div>
           ${invHtml}
           <div class="tt-muted">Anggota: ${m.sample_members.join(", ")}${m.size > m.sample_members.length ? ", ..." : ""}</div>`,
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
    const indoTag = m.includes_indonesia
      ? `<span class="badge-warn" style="margin-left:6px">★ Memuat Indonesia</span>`
      : "";
    $("#dendro-merge-detail").innerHTML = `
      <div><strong>Step Merge #${m.step} / 148</strong> ${invTag}${indoTag}</div>
      <div class="mt-6">Jarak Euclidean (height): <strong>${m.y.toFixed(4)}</strong> · Total anggota: <strong>${m.size} negara</strong></div>
      <div class="mt-6" style="color:#475569">Sampel anggota: <em>${m.sample_members.join(", ")}${m.size > m.sample_members.length ? ", ..." : ""}</em></div>
    `;
  }

  function resetDendroAnimation(showComplete) {
    if (dendroRaf) { cancelAnimationFrame(dendroRaf); dendroRaf = null; }
    dendroPlaying = false;
    isPlaying = false;
    updatePlayButton();
    if (showComplete) {
      dendroVisibleStep = 148;
    } else {
      dendroVisibleStep = dendroAnimMode === "focus" ? 133 : 1;
    }
    renderCurrentDendrogram();
  }

  function playDendroAnimation() {
    if (dendroGridMode) return;
    if (dendroVisibleStep >= 148) {
      dendroVisibleStep = dendroAnimMode === "focus" ? 133 : 1;
    }
    dendroPlaying = true;
    isPlaying = true;
    updatePlayButton();

    let lastTime = performance.now();
    function tick(now) {
      if (!dendroPlaying) return;
      const interval = dendroAnimMode === "focus"
        ? Math.max(90, 520 - dendroSpeed * 42)
        : Math.max(16, 120 - dendroSpeed * 10);

      if (now - lastTime >= interval) {
        lastTime = now;
        const stepInc = dendroAnimMode === "full" && dendroSpeed >= 7 ? 3 : 1;
        dendroVisibleStep = Math.min(148, dendroVisibleStep + stepInc);
        renderCurrentDendrogram();
        if (dendroVisibleStep >= 148) {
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
      { id: "metrics", label: "Silhouette & DBI" },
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
        { id: "pdist", lines: [3], msg: "1/5 Menghitung matriks jarak Euclidean (pdist)..." },
        { id: "linkage", lines: [4], msg: `2/5 Membangun linkage matrix Z (${dendroMethod})...` },
        { id: "cophenet", lines: [5, 6, 7], msg: `3/5 Cophenetic=${res.cophenetic_corr.toFixed(4)} | Monotonic=${res.is_monotonic}` },
        { id: "fcluster", lines: [8], msg: `4/5 Memotong dendrogram pada k=${res.k}: ${res.cluster_sizes_str}` },
        { id: "metrics", lines: [9, 10], msg: `5/5 Silhouette=${res.silhouette.toFixed(4)} | DBI=${res.davies_bouldin.toFixed(4)}` },
      ];
      for (const st of stageSeq) {
        renderLinkageCodeBlock(st.lines, st.id);
        $("#linkage-run-status").textContent = st.msg;
        await new Promise((r) => setTimeout(r, 420));
      }
      renderLinkageCodeBlock([], "done");
      $("#linkage-run-status").textContent =
        `✓ Python selesai (${res.duration_ms} ms) | Sil=${res.silhouette.toFixed(4)} | DBI=${res.davies_bouldin.toFixed(4)}`;
      resetDendroAnimation(false);
      playDendroAnimation();
    } catch (err) {
      $("#linkage-run-status").textContent = `Galat: ${err.message}`;
    } finally {
      btn.disabled = false;
    }
  }

  /* ========================================================================
     SLIDE 5 — Evaluasi Kuantitatif (k = 3 vs k = 4)
     ======================================================================== */
  function initSlide5() {
    $$("#eval-k-tabs .seg-tab").forEach((btn) => {
      btn.addEventListener("click", () => {
        $$("#eval-k-tabs .seg-tab").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        evalMode = btn.dataset.evalMode;
        renderSlide5Evaluation();
      });
    });
  }

  function renderSlide5Evaluation() {
    const hoverBar = (m, k, val, p, evt) => {
      const title = k ? `${m.toUpperCase()} (k = ${k})` : `${m.toUpperCase()} (Dendrogram)`;
      const extra = k
        ? `<div>Ukuran: <code>${p.cuts[String(k)].cluster_sizes_str}</code></div>
           <div>Singleton: <strong>${p.cuts[String(k)].n_singletons}</strong></div>`
        : `<div>Monotonic: <strong>${p.is_monotonic ? "Ya" : `Tidak (${p.n_inversions} inv.)`}</strong></div>`;
      showTooltip(`<div class="tt-title">${title}</div><div>Nilai: <strong>${val}</strong></div>${extra}`, evt);
    };

    WHRCharts.renderMetricBarChart($("#chart-coph"), DATA.linkages, "cophenetic_corr", {
      singleBar: true, maxY: 0.85, decimals: 2, onHover: hoverBar, onLeave: hideTooltip,
    });
    WHRCharts.renderMetricBarChart($("#chart-sil"), DATA.linkages, "silhouette", {
      mode: evalMode, maxY: 0.42, decimals: 2, onHover: hoverBar, onLeave: hideTooltip,
    });
    WHRCharts.renderMetricBarChart($("#chart-dbi"), DATA.linkages, "davies_bouldin", {
      mode: evalMode, maxY: 1.45, decimals: 2, onHover: hoverBar, onLeave: hideTooltip,
    });
    WHRCharts.renderMetricBarChart($("#chart-maxsize"), DATA.linkages, "max_cluster_size", {
      mode: evalMode, maxY: 165, decimals: 0, refLine: 149, onHover: hoverBar, onLeave: hideTooltip,
    });

    const filteredRows = DATA.evaluation.filter((r) => evalMode === "both" || String(r.k) === evalMode);
    $("#eval-tbody").innerHTML = filteredRows
      .map((r) => {
        const monoCell = r.is_monotonic
          ? `<span class="badge-ok">Ya (0)</span>`
          : `<span class="badge-danger">Tidak (${r.n_inversions})</span>`;
        const singCell = r.n_singletons === 0
          ? `<span class="badge-ok">0</span>`
          : `<span class="badge-warn">${r.n_singletons}</span>`;
        return `
          <tr class="${r.method === "ward" ? "row-ward" : ""}">
            <td><strong>${r.method}</strong></td>
            <td class="num">${r.k}</td>
            <td class="num">${r.cophenetic_corr.toFixed(4)}</td>
            <td>${monoCell}</td>
            <td class="num">${r.silhouette.toFixed(4)}</td>
            <td class="num">${r.davies_bouldin.toFixed(4)}</td>
            <td class="num">${singCell}</td>
            <td><code>${r.cluster_sizes_str}</code></td>
          </tr>`;
      })
      .join("");
  }

  /* ========================================================================
     SLIDE 6 — Visualisasi PCA 2D & Posisi Indonesia (k = 4)
     ======================================================================== */
  function initSlide6() {
    $("#pca-var-sub").textContent =
      `Clustering tetap di 7 fitur; PCA 2D menjelaskan ${DATA.pca.total_var.toFixed(1)}% variansi (PC1=${DATA.pca.pc1_var.toFixed(1)}%, PC2=${DATA.pca.pc2_var.toFixed(1)}%).`;
    $("#pca-loadings-title").textContent = `"Kompas" PCA Feature Loadings (${DATA.pca.total_var.toFixed(1)}% Var.)`;

    pcaController = WHRCharts.createPCAScatter(
      $("#pca-scatter-wrap"),
      DATA.pca,
      pcaMethod,
      (pt, cid, evt) => {
        showTooltip(
          `<div class="tt-title">${pt.is_indonesia ? "★ " : ""}${pt.country} (${pt.region})</div>
           <div>Cluster (${pcaMethod}, k=4): <strong style="color:${WHRCharts.clusterColor(cid)}">C${cid}</strong></div>
           <div class="tt-muted">Ladder: ${pt.ladder.toFixed(3)} · Log GDP: ${pt.gdp.toFixed(3)}</div>
           <div class="tt-muted">Generosity: ${pt.generosity.toFixed(3)} · Corruption: ${pt.corruption.toFixed(3)}</div>`,
          evt
        );
      },
      hideTooltip
    );

    WHRCharts.renderPCALoadings($("#pca-loadings-wrap"), DATA.pca);

    // Ward k=4 profiles table
    $("#ward-profile-tbody").innerHTML = DATA.pca.ward_profiles
      .map((wp) => {
        const col = WHRCharts.clusterColor(wp.cluster_id);
        const isIndo = wp.sea_countries.includes("Indonesia");
        return `
          <tr class="${isIndo ? "row-indonesia" : ""}">
            <td><span class="c-pill"><span class="c-dot" style="background:${col}"></span>${wp.cluster}</span></td>
            <td class="num"><strong>${wp.count}</strong></td>
            <td class="num">${wp.ladder.toFixed(4)}</td>
            <td class="num">${wp.gdp.toFixed(4)}</td>
            <td class="num">${wp.social.toFixed(4)}</td>
            <td class="num">${wp.life.toFixed(2)}</td>
            <td class="num">${wp.freedom.toFixed(4)}</td>
            <td class="num">${wp.generosity.toFixed(4)}</td>
            <td class="num">${wp.corruption.toFixed(4)}</td>
            <td>${wp.description}</td>
          </tr>`;
      })
      .join("");

    $$("#pca-method-tabs .seg-tab").forEach((btn) => {
      btn.addEventListener("click", () => {
        pcaMethod = btn.dataset.pcaMethod;
        $$("#pca-method-tabs .seg-tab").forEach((b) =>
          b.classList.toggle("active", b.dataset.pcaMethod === pcaMethod)
        );
        updatePCAMethodView();
      });
    });

    updatePCAMethodView();
  }

  function updatePCAMethodView() {
    if (pcaController) pcaController.updateMethod(pcaMethod);
    const titleMethod = pcaMethod.charAt(0).toUpperCase() + pcaMethod.slice(1);
    $("#pca-plot-title").textContent = `${titleMethod} Linkage (k = 4) — Proyeksi PCA 2D`;

    const cut = DATA.linkages[pcaMethod].cuts["4"];
    $("#pca-cluster-legend").innerHTML = Object.entries(cut.cluster_sizes)
      .map(([cidStr, cnt]) => {
        const cidNum = Number(cidStr.replace("C", ""));
        return `<span class="c-pill"><span class="c-dot" style="background:${WHRCharts.clusterColor(cidNum)}"></span>${cidStr} (${cnt})</span>`;
      })
      .join("");

    const indo = cut.indonesia;
    const indoCol = WHRCharts.clusterColor(indo.cluster_id);
    const interpret = {
      ward: "Kelompok menengah-atas paling seimbang — terpisah jelas dari Singapura (C2) dan Laos/Kamboja (C1).",
      complete: "Tertarik ke kelompok menengah-bawah (n=46) bersama Thailand, Laos, Kamboja, dan Myanmar.",
      average: "Tertarik ke kelompok menengah-bawah (n=56) bersama Laos, Kamboja, dan Myanmar.",
      centroid: "Tergabung di cluster besar (n=126) bersama 8 negara SEA; hanya Singapura terpisah ke C1.",
      single: "Semua 9 negara SEA menumpuk di C1 (n=146) akibat chaining effect.",
    };

    $("#indo-dynamic-body").innerHTML = `
      <div class="indo-stat-grid">
        <div class="indo-stat"><span>Cluster (${titleMethod})</span><strong style="color:${indoCol}">${indo.cluster}</strong></div>
        <div class="indo-stat"><span>Ukuran Cluster</span><strong>${indo.cluster_size} negara</strong></div>
        <div class="indo-stat"><span>Rata-Rata Ladder</span><strong>${indo.cluster_mean_ladder.toFixed(4)}</strong></div>
      </div>
      <div class="callout-text"><strong>SEA se-cluster (${indo.n_sea}/9):</strong> ${indo.sea_countries.join(", ")}</div>
      <div class="callout-text mt-6" style="color:#475569">${interpret[pcaMethod]}</div>
    `;
  }

  /* ========================================================================
     SLIDE 5 — Ringkasan & Kesimpulan Slide 1–4
     ======================================================================== */
  function initSlide5Summary() {
    const q = DATA.raw.quality;
    const scaler = DATA.preprocessing.scaler_compare;
    const life = scaler.find((s) => s.feature === "Healthy life expectancy");
    const freedom = scaler.find((s) => s.feature === "Freedom to make life choices");
    const indoRaw = DATA.raw.rows.find((r) => r.is_indonesia);
    const topOutlier = DATA.preprocessing.outliers[0];
    const indoOutlier = DATA.preprocessing.outliers.find((o) => o.is_indonesia);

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
        const sizesK4 = Object.values(p.cuts["4"].cluster_sizes).sort((a, b) => b - a);
        const monoLabel = p.is_monotonic
          ? `<span class="s5-pill ok">Monoton (0 inv.)</span>`
          : `<span class="s5-pill warn">Non-Monoton (${p.n_inversions} inv.)</span>`;
        const rowCls = m === "ward" ? ' class="s5-row-highlight"' : "";
        return `
          <tr${rowCls}>
            <td><strong>${methodNames[m]}</strong></td>
            <td class="num">${p.cophenetic_corr.toFixed(4)}</td>
            <td>${monoLabel}</td>
            <td class="num">${sizesK4.join(" / ")}</td>
          </tr>`;
      })
      .join("");

    const wardK4 = Object.values(DATA.linkages.ward.cuts["4"].cluster_sizes)
      .sort((a, b) => b - a)
      .join(", ");
    const singleK4 = Object.values(DATA.linkages.single.cuts["4"].cluster_sizes)
      .sort((a, b) => b - a)
      .join(", ");
    const centroidCoph = DATA.linkages.centroid.cophenetic_corr.toFixed(4);
    const centroidInv = DATA.linkages.centroid.n_inversions;

    const cards = [
      {
        slideIdx: 0,
        badge: "Slide 1 · Data Mentah & Inspeksi",
        metric: `${q.n_rows} negara × ${q.n_cols} kolom`,
        title: "Dataset Bersih (0 Missing), Namun Skala Antar Fitur Timpang",
        points: [
          `Integritas data terjaga: <strong>${q.n_rows} negara</strong>, <strong>${q.missing_total} missing value</strong>, dan <strong>${q.dup_rows} duplikat</strong> (18 numerik + 2 teks).`,
          `Ketimpangan skala mencolok: <code>Healthy life expectancy</code> (<code>std = ${life.raw_std.toFixed(2)}</code>) jauh lebih lebar daripada <code>Freedom</code> (<code>std = ${freedom.raw_std.toFixed(2)}</code>) — rasio ~${Math.round(life.raw_std / freedom.raw_std)}×.`,
          `Indonesia berada di peringkat <strong>#${indoRaw.rank}</strong> (<code>Ladder = ${indoRaw.ladder.toFixed(4)}</code>) dengan <code>Generosity = +${indoRaw.generosity.toFixed(4)}</code> (#1 dunia).`,
        ],
      },
      {
        slideIdx: 1,
        badge: "Slide 2 · Preprocessing & Outlier",
        metric: `7 Fitur · ${DATA.preprocessing.n_outliers} Outlier`,
        title: "Seleksi 7 Fitur + StandardScaler Menyamakan Bobot Jarak",
        points: [
          `<strong>20 → 7 fitur numerik inti</strong>: membuang 3 kolom ketidakpastian (<em>whisker/SE</em>), 1 konstan (<code>Dystopia</code>), dan 7 dekomposisi linear agar bebas multikolinearitas.`,
          `<code>StandardScaler</code> mengubah seluruh 7 fitur menjadi z-score (<strong>&mu; = 0, &sigma; = 1</strong>) supaya perhitungan jarak Euclidean tidak didominasi fitur berskala besar.`,
          `<strong>${DATA.preprocessing.n_outliers} negara outlier</strong> (<code>|z| &gt; 2.5</code>) sengaja dipertahankan: tertinggi <strong>${topOutlier.country}</strong> (<code>L2 = ${topOutlier.l2_norm.toFixed(2)}</code>) dan <strong>Indonesia</strong> (<code>L2 = ${indoOutlier.l2_norm.toFixed(2)}</code>, Generosity <code>z = +${indoOutlier.extremes[0].z.toFixed(2)}</code>).`,
        ],
      },
      {
        slideIdx: 2,
        badge: "Slide 3 · Algoritma & 5 Linkage",
        metric: "149 → 148 Merge → k = 3, 4",
        title: "Satu Kerangka Bottom-Up, 5 Cara Mengukur Jarak Cluster",
        points: [
          `Setiap negara berawal sebagai <strong>149 cluster tunggal</strong>, lalu digabung berpasangan selama <strong>148 langkah</strong> memakai matriks jarak <strong>Euclidean</strong>.`,
          `<strong>Single</strong> (min) peka <em>chaining</em>; <strong>Complete</strong> (max) kompak tapi sensitif titik ekstrem; <strong>Average</strong> (UPGMA) kompromi rata-rata pasangan.`,
          `<strong>Centroid</strong> (jarak rata-rata geometris) berisiko <em>non-monotonic</em>; <strong>Ward</strong> meminimalkan kenaikan variansi (<code>&Delta;SSE</code>) dengan syarat wajib jarak Euclidean.`,
        ],
      },
      {
        slideIdx: 3,
        badge: "Slide 4 · Hasil Dendrogram",
        metric: `Ward 0 Singleton (${wardK4})`,
        title: "Perbandingan Nyata 5 Dendrogram (148 Langkah Merge)",
        tableHtml: `
          <div class="table-scroll s5-table-wrap">
            <table class="data-table compact s5-mini-table">
              <thead>
                <tr>
                  <th>Metode</th>
                  <th class="num">Cophenetic r</th>
                  <th>Monotonisitas</th>
                  <th class="num">Ukuran Cluster (k = 4)</th>
                </tr>
              </thead>
              <tbody>${linkageRowsHtml}</tbody>
            </table>
          </div>
          <p class="s5-note"><code>Centroid</code> mencatat <em>cophenetic</em> tertinggi (${centroidCoph}) tetapi mengalami <strong>${centroidInv} inversi</strong>; <code>Single</code> jatuh ke <em>chaining</em> (${singleK4}); hanya <strong><code>Ward</code></strong> yang bebas singleton (${wardK4}).</p>`,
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
     SLIDE 7 — Kesimpulan Berbasis Angka
     ======================================================================== */
  function initSlide7() {
    $("#conclusions-grid").innerHTML = DATA.conclusions
      .map(
        (c) => `
      <article class="conclusion-card">
        <div class="conc-top">
          <span class="conc-num">Kesimpulan ${c.num} · ${c.tag}</span>
          <span class="conc-metric">${c.metric}</span>
        </div>
        <h3 class="conc-title">${c.title}</h3>
        <p class="conc-body">${c.body}</p>
      </article>`
      )
      .join("");

    $("#btn-jump-dendro").addEventListener("click", () => goToSlide(3));
    $("#btn-jump-pca").addEventListener("click", () => goToSlide(5));
  }

  function revealConclusions() {
    const cards = $$("#conclusions-grid .conclusion-card");
    cards.forEach((c) => c.classList.remove("visible"));
    concTimers.forEach((t) => clearTimeout(t));
    concTimers = cards.map((c, idx) =>
      setTimeout(() => c.classList.add("visible"), idx * 140)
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
    } else if (currentSlide === 5) {
      const order = ["both", "3", "4"];
      evalMode = order[(order.indexOf(evalMode) + 1) % order.length];
      $$("#eval-k-tabs .seg-tab").forEach((b) => b.classList.toggle("active", b.dataset.evalMode === evalMode));
      renderSlide5Evaluation();
    } else if (currentSlide === 6) {
      // Cycle through all 5 methods smoothly on PCA
      let idx = WHRCharts.METHODS.indexOf(pcaMethod);
      isPlaying = true;
      updatePlayButton();
      flowTimer = setInterval(() => {
        idx = (idx + 1) % WHRCharts.METHODS.length;
        pcaMethod = WHRCharts.METHODS[idx];
        $$("#pca-method-tabs .seg-tab").forEach((b) =>
          b.classList.toggle("active", b.dataset.pcaMethod === pcaMethod)
        );
        updatePCAMethodView();
      }, 1500);
    } else if (currentSlide === 7) {
      revealConclusions();
    }
  }

  function handleReset() {
    stopAllAnimations();
    if (currentSlide === 0) {
      rawShowAll = false;
      rawSearchQuery = "";
      $("#raw-search").value = "";
      $("#btn-show-all-raw").textContent = "Tampilkan 149";
      renderRawTable(10);
    } else if (currentSlide === 1) {
      featFiltered = false;
      applyFeatureFilterVisual();
      scalerMode = "raw";
      $$("[data-scaler-mode]").forEach((b) => b.classList.toggle("active", b.dataset.scalerMode === "raw"));
      renderScalerView();
      outlierMode = "2.5";
      $$("[data-outlier-mode]").forEach((b) => b.classList.toggle("active", b.dataset.outlierMode === "2.5"));
      renderOutlierView();
      renderPrepCodeBlocks(null, []);
    } else if (currentSlide === 2) {
      flowStep = 0;
      updateFlowHighlight();
    } else if (currentSlide === 3) {
      dendroGridMode = false;
      setDendroK(4);
      resetDendroAnimation(false);
    } else if (currentSlide === 4) {
      revealSlide5Summary();
    } else if (currentSlide === 5) {
      evalMode = "both";
      $$("#eval-k-tabs .seg-tab").forEach((b) => b.classList.toggle("active", b.dataset.evalMode === "both"));
      renderSlide5Evaluation();
    } else if (currentSlide === 6) {
      pcaMethod = "ward";
      $$("#pca-method-tabs .seg-tab").forEach((b) => b.classList.toggle("active", b.dataset.pcaMethod === "ward"));
      updatePCAMethodView();
    } else if (currentSlide === 7) {
      revealConclusions();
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
