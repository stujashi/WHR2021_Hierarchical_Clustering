"""
Aplikasi Presentasi Interaktif Lokal & Offline (Flask).
Menjalankan komputasi nyata Python (pandas, NumPy, SciPy, scikit-learn) pada
dataset asli World Happiness Report 2021.

Jalankan dari root repository:
    python web_presentasi/app.py
atau dari folder web_presentasi/:
    python app.py
Lalu buka:
    http://localhost:5000
"""

from __future__ import annotations

import argparse
import html
import os
import re
import sys
import threading
import webbrowser
from pathlib import Path
from urllib.parse import quote

import pandas as pd
from flask import Flask, abort, jsonify, render_template, request, send_file

APP_DIR = Path(__file__).resolve().parent
REPO_ROOT = APP_DIR.parent.resolve()
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from analysis_engine import K_RANGE, LINKAGE_METHODS, WHRAnalysisEngine

BLOCKED_TOP_DIRS = {".git", ".venv", "venv", "__pycache__"}
ALLOWED_EXTERNAL_FILES = {
    "Clustering Semester Ganjil 2024 2025.pdf": (
        REPO_ROOT.parent / "Clustering Semester Ganjil 2024 2025.pdf"
    ).resolve(),
}

FILE_DESCRIPTIONS: dict[str, dict[str, str]] = {
    "WHR21_Data_Figure_2.1.xls": {
        "stage": "Tahap 01 · Data Mentah (Arya)",
        "title": "Dataset Asli Resmi World Happiness Report 2021 (Format Excel)",
        "summary": (
            "Berkas Excel mentah yang diunduh langsung dari portal resmi World Happiness Report 2021 "
            "(worldhappiness.report/ed/2021/). Berisi 149 negara dan 20 kolom indikator kebahagiaan, "
            "sosial-ekonomi, interval kepercayaan (whisker), serta dekomposisi skor tanpa modifikasi."
        ),
        "hint": "Gunakan kotak pencarian untuk mencari negara tertentu (mis. Indonesia, Finland, Afghanistan) atau klik judul kolom untuk mengurutkan.",
    },
    "output-stage/01_data_mentah/world_happiness_report_2021_raw.csv": {
        "stage": "Tahap 01 · Data Mentah (Arya)",
        "title": "Salinan Data Mentah WHR 2021 dalam Format CSV",
        "summary": (
            "Hasil konversi langsung dari WHR21_Data_Figure_2.1.xls ke format CSV (149 baris × 20 kolom, "
            "0 missing value, 0 duplikat). File inilah yang dibaca secara langsung oleh pipeline analisis "
            "dan aplikasi web presentasi."
        ),
        "hint": "Baris berwarna kuning menyorot Indonesia (#82, Ladder = 5.3445, Generosity = +0.5416 #1 dunia).",
    },
    "output-stage/01_data_mentah/raw_head10.csv": {
        "stage": "Tahap 01 · Data Mentah (Arya)",
        "title": "Cuplikan 10 Baris Pertama Data Mentah (df.head(10))",
        "summary": (
            "Menampilkan 10 negara peringkat teratas kebahagiaan dunia 2021 (Finland hingga Austria) "
            "beserta seluruh 20 kolom aslinya untuk menunjukkan struktur tabel sebelum preprocessing."
        ),
        "hint": "Perhatikan negara-negara Nordik memiliki Ladder score > 7.3 dan Perceptions of corruption sangat rendah (~0.18–0.38).",
    },
    "output-stage/01_data_mentah/raw_info.txt": {
        "stage": "Tahap 01 · Data Mentah (Arya)",
        "title": "Ringkasan Struktur & Tipe Data (pandas df.info())",
        "summary": (
            "Output resmi df.info() yang membuktikan seluruh 20 kolom memiliki 149 nilai non-null "
            "(0 missing value), terdiri dari 18 kolom numerik (float64) dan 2 kolom teks identitas "
            "(Country name & Regional indicator)."
        ),
        "hint": "Menjadi bukti integritas data bahwa tidak diperlukan imputasi atau penghapusan baris negara.",
    },
    "output-stage/01_data_mentah/raw_describe.csv": {
        "stage": "Tahap 01 · Data Mentah (Arya)",
        "title": "Statistik Deskriptif Seluruh Kolom Numerik (df.describe())",
        "summary": (
            "Menampilkan count, mean, std, min, kuartil (25%, 50%, 75%), dan max untuk seluruh 18 kolom numerik. "
            "Memperlihatkan ketimpangan skala antar fitur (Healthy life expectancy std = 6.7621 vs Freedom std = 0.1133) "
            "serta kolom Ladder score in Dystopia yang bernilai konstan 2.4303 (std = 0)."
        ),
        "hint": "Kolom std pada tabel ini menjadi dasar matematis mengapa StandardScaler wajib diterapkan sebelum menghitung jarak Euclidean.",
    },
    "output-stage/02_preprocessing_data/whr2021_scaled.csv": {
        "stage": "Tahap 02 · Preprocessing Data (Arya)",
        "title": "Dataset 7 Fitur Terpilih Hasil Standarisasi (StandardScaler)",
        "summary": (
            "Matriks akhir 149 negara × 7 fitur numerik inti yang telah ditransformasi menjadi z-score "
            "(rata-rata μ = 0, standar deviasi σ = 1) setelah membuang 11 kolom redundan/konstan/error. "
            "Nilai positif berarti di atas rata-rata dunia, sedangkan negatif di bawah rata-rata dunia."
        ),
        "hint": "Data inilah yang menjadi input langsung untuk perhitungan jarak Euclidean dan 5 metode linkage.",
    },
    "output-stage/02_preprocessing_data/outliers_zscore.csv": {
        "stage": "Tahap 02 · Preprocessing Data (Arya)",
        "title": "Daftar 15 Negara Outlier (|z| > 2.5) Diurutkan Berdasarkan Norma L2",
        "summary": (
            "Menampilkan 15 negara yang memiliki minimal satu fitur dengan |z| > 2.5, diurutkan dari jarak Euclidean "
            "terjauh terhadap pusat rata-rata dunia (l2_norm): mulai dari Afghanistan (6.15), Haiti (5.03), Rwanda (4.77), "
            "Singapore (4.71), hingga Indonesia (#13, l2_norm = 3.88 akibat Generosity z = +3.71)."
        ),
        "hint": "Ke-15 outlier ini sengaja dipertahankan agar sensitivitas 5 metode linkage terhadap data ekstrem dapat dibandingkan langsung.",
    },
    "notes/fiturYangDigunakan.md": {
        "stage": "Tahap 02 · Preprocessing Data (Arya)",
        "title": "Catatan Lengkap Seleksi Fitur & 4 Tahap Preprocessing",
        "summary": (
            "Dokumentasi rinci alasan pemilihan 7 fitur numerik inti, 2 kolom identitas, dan pembuangan 11 kolom lainnya "
            "(3 kolom whisker/SE, 1 kolom konstan Dystopia, 7 kolom dekomposisi linear Ladder score untuk mencegah double counting)."
        ),
        "hint": "Berguna sebagai rujukan cepat saat sesi Q&A mengenai alasan seleksi fitur dan StandardScaler.",
    },
    "web_presentasi/analysis_engine.py": {
        "stage": "Backend Komputasi · Aplikasi Web (Arya & Faisal)",
        "title": "Mesin Komputasi Python Aplikasi Presentasi Interaktif",
        "summary": (
            "Modul Python yang menjalankan preprocessing (StandardScaler, deteksi outlier), 5 metode Agglomerative "
            "Hierarchical Clustering (SciPy pdist, linkage, cophenet, is_monotonic, fcluster), evaluasi (Silhouette, DBI), "
            "serta proyeksi PCA 2D secara nyata dari dataset WHR 2021 (RANDOM_STATE = 42)."
        ),
        "hint": "Potongan kode pada Slide 2 dan Slide 4 diekstrak langsung dari fungsi-fungsi di file ini melalui inspect.getsource().",
    },
    "analisis_linkage_whr2021.py": {
        "stage": "Pipeline Utama · Reprodusibilitas (Faisal & Fakhri)",
        "title": "Skrip Analisis Lengkap & Pembangkit Grafik Statis WHR 2021",
        "summary": (
            "Skrip Python deterministik (RANDOM_STATE = 42) yang mengunduh dataset resmi, menjalankan seluruh "
            "preprocessing, membandingkan 5 metode linkage pada k = 3 dan k = 4, menghitung matriks ARI & inversi Centroid, "
            "serta menghasilkan semua tabel CSV dan figur PNG di folder output/."
        ),
        "hint": "Dapat dijalankan ulang kapan saja dari root repository dengan perintah: python analisis_linkage_whr2021.py",
    },
    "output-stage/03_dendrogram_fig1/fig1_dendrogram_2x3.png": {
        "stage": "Tahap 03 · Dendrogram 5 Linkage (Faisal)",
        "title": "Figur 1 — Perbandingan Dendrogram 5 Metode Linkage (Grid 2×3)",
        "summary": (
            "Visualisasi statis beresolusi tinggi yang menyejajarkan 5 dendrogram (Single, Complete, Average, Centroid, Ward) "
            "dengan garis potong k = 3 (merah) dan k = 4 (biru), ditambah Panel ke-6 perbandingan Cophenetic Correlation "
            "terhadap skor Silhouette."
        ),
        "hint": "Klik gambar untuk memperbesar 100% guna melihat pola tangga chaining (Single) dan cabang turun 19 inversi (Centroid).",
    },
    "output-stage/04_evaluasi_linkage_fig2/evaluasi_linkage.csv": {
        "stage": "Tahap 04 · Evaluasi Kuantitatif (Fakhri)",
        "title": "Tabel Ringkasan Metrik Evaluasi 5 Linkage (k = 3 & k = 4)",
        "summary": (
            "Memuat seluruh metrik evaluasi kuantitatif: Cophenetic Correlation, status Monotonic & jumlah inversi, "
            "Silhouette Coefficient, Davies-Bouldin Index (DBI), jumlah singleton, ukuran cluster terbesar/terkecil, "
            "serta distribusi lengkap ukuran tiap cluster."
        ),
        "hint": "Bandingkan kolom davies_bouldin (0.4652 di k=3) dengan kolom n_singletons dan cluster_sizes untuk melihat 'Jebakan Singleton'.",
    },
    "output-stage/04_evaluasi_linkage_fig2/fig2_evaluasi_linkage.png": {
        "stage": "Tahap 04 · Evaluasi Kuantitatif (Fakhri)",
        "title": "Figur 2 — Grafik Batang Silhouette, DBI, & Ukuran Cluster Terbesar",
        "summary": (
            "Tiga panel grafik perbandingan k = 3 vs k = 4 yang menyorot kejatuhan Silhouette Single ke 0.086 di k = 4, "
            "efek semu DBI 0.465 akibat singleton, serta ketimpangan ukuran cluster (146–147 negara di Single vs 76 negara di Ward)."
        ),
        "hint": "Garis putus-putus horizontal pada Panel 3 menandai total 149 negara — makin mendekati garis berarti chaining makin parah.",
    },
    "output-stage/05_pca_dan_indonesia_fig4/fig4_pca_clusters_k4.png": {
        "stage": "Tahap 05 · PCA 2D & Posisi Indonesia (Fakhri)",
        "title": "Figur 4 — Proyeksi PCA 2D (k = 4) & Kompas Feature Loadings",
        "summary": (
            "Memetakan hasil clustering 7 fitur dari 5 metode linkage ke bidang 2D (menjelaskan 74.3% variansi: "
            "PC1 = 55.9%, PC2 = 18.4%) dengan penanda khusus bintang ★ untuk Indonesia dan belah ketupat ◆ untuk "
            "Afghanistan, Rwanda, Singapore, dan Finland, dilengkapi Panel ke-6 Kompas PCA Feature Loadings."
        ),
        "hint": "Mulai membaca dari Panel ke-6 (kanan bawah): kanan = ekonomi-sosial tinggi, atas = Generosity & Freedom tinggi, kiri-bawah = korupsi tinggi.",
    },
    "output-stage/05_pca_dan_indonesia_fig4/indonesia_clusters.csv": {
        "stage": "Tahap 05 · PCA 2D & Posisi Indonesia (Fakhri)",
        "title": "Perbandingan Posisi Cluster Indonesia & Negara ASEAN di 5 Metode Linkage",
        "summary": (
            "Merangkum nomor cluster Indonesia, jumlah anggota cluster, rata-rata Ladder score clusternya, serta daftar "
            "negara Asia Tenggara (SEA) yang satu cluster dengan Indonesia pada setiap metode linkage untuk k = 3 dan k = 4."
        ),
        "hint": "Perhatikan pergeseran rata-rata Ladder cluster Indonesia: Ward k=4 (5.9567, menengah-atas) vs Complete (4.6348) & Average (4.5577).",
    },
    "output-stage/05_pca_dan_indonesia_fig4/profile_ward_k4.csv": {
        "stage": "Tahap 05 · PCA 2D & Posisi Indonesia (Fakhri)",
        "title": "Profil Rata-Rata 4 Cluster Ward's Linkage (k = 4)",
        "summary": (
            "Menampilkan rata-rata ketujuh indikator asli dan jumlah negara pada keempat cluster hasil Ward (k = 4, 0 singleton): "
            "C1 Rendah (n=40), C2 Elite (n=15), C3 Freedom Rendah & Korupsi Tinggi (n=18), dan C4 Menengah-Atas (n=76, mencakup Indonesia)."
        ),
        "hint": "Tabel ini menjadi dasar interpretasi substantif dan rekomendasi kebijakan berbasis profil cluster.",
    },
    "output-stage/README_PRESENTASI.md": {
        "stage": "Ringkasan Lengkap · Panduan Presentasi (Semua Pembicara)",
        "title": "Panduan Lengkap Bahan Presentasi Terurut (Tahap 01–05)",
        "summary": (
            "Dokumen panduan komprehensif yang merangkum sumber data, tahapan preprocessing, cara membaca setiap grafik "
            "(fig1, fig2, fig4), profil cluster Ward, posisi Indonesia, serta 5 kesimpulan utama berbasis angka."
        ),
        "hint": "Gunakan tombol 'Tampilan Rapih' atau 'Raw Markdown' di toolbar untuk membaca atau menyalin teks panduan.",
    },
    "Clustering Semester Ganjil 2024 2025.pdf": {
        "stage": "Referensi Kuliah · Pengantar Sains Data",
        "title": "Slide Materi Kuliah Clustering (Universitas Pertamina)",
        "summary": (
            "Dokumen PDF materi kuliah Pengantar Sains Data yang menjadi acuan teori utama penelitian ini: "
            "evaluasi clustering & Silhouette/DBI (hal. 42), konsep Agglomerative & 5 kriteria linkage (hal. 43–51), "
            "serta interpretasi dendrogram (hal. 52–57)."
        ),
        "hint": "PDF terbuka langsung pada nomor halaman yang dirujuk oleh slide presentasi.",
    },
    "laporan_analisis_linkage_whr2021.md": {
        "stage": "Laporan Lengkap · Analisis WHR 2021",
        "title": "Laporan Tertulis Lengkap Analisis Pengaruh Metode Linkage (WHR 2021)",
        "summary": (
            "Laporan lengkap hasil eksperimen meliputi latar belakang, metodologi, seluruh tabel evaluasi, matriks "
            "Adjusted Rand Index (ARI), daftar 19 inversi Centroid, profil cluster, dan kesimpulan."
        ),
        "hint": "Gunakan dokumen ini sebagai referensi mendalam untuk verifikasi angka di seluruh slide.",
    },
}

PDF_PAGE_HINTS: dict[int, str] = {
    42: "Halaman 42 membahas evaluasi kualitas clustering (Silhouette Coefficient & Davies-Bouldin Index) yang menjadi acuan Slide 5.",
    43: "Halaman 43–51 membahas konsep Agglomerative Hierarchical Clustering serta definisi 5 kriteria linkage (Single, Complete, Average, Centroid, Ward) yang menjadi acuan Slide 3.",
    52: "Halaman 52–57 membahas pembentukan & cara membaca dendrogram, merge height, serta pemotongan cluster (cut-off k) yang menjadi acuan Slide 4.",
}


def _get_file_description(clean_rel: str, page_num: int | None = None) -> dict[str, str]:
    info = FILE_DESCRIPTIONS.get(clean_rel)
    if info:
        result = dict(info)
        if clean_rel == "Clustering Semester Ganjil 2024 2025.pdf" and page_num in PDF_PAGE_HINTS:
            result["hint"] = PDF_PAGE_HINTS[page_num]
        return result
    # Fallback deskriptif untuk file proyek lainnya (mis. output/* atau notes/*)
    name = Path(clean_rel).name
    return {
        "stage": "Arsip Proyek · WHR 2021 Hierarchical Clustering",
        "title": f"Pratinjau File Proyek: {name}",
        "summary": f"Berkas lokal proyek di lokasi '{clean_rel}' yang ditampilkan secara langsung dari repository WHR2021_Hierarchical_Clustering.",
        "hint": "Gunakan tombol 'Buka Raw' atau 'Unduh' di kanan atas untuk mengakses berkas aslinya.",
    }

app = Flask(
    __name__,
    template_folder=str(APP_DIR / "templates"),
    static_folder=str(APP_DIR / "static"),
)
engine = WHRAnalysisEngine()
BOOTSTRAP_CACHE = engine.build_bootstrap_payload()


@app.route("/")
def index():
    """Sajikan aplikasi presentasi interaktif 7-slide (100% offline)."""
    return render_template("index.html")


@app.route("/api/health")
def api_health():
    """Cek status server lokal."""
    return jsonify(
        {
            "status": "ok",
            "rows": engine.quality["n_rows"],
            "cols": engine.quality["n_cols"],
            "methods": LINKAGE_METHODS,
        }
    )


@app.route("/api/bootstrap")
def api_bootstrap():
    """Kirim seluruh data, dendrogram, evaluasi, PCA, kesimpulan, dan kode nyata."""
    return jsonify(BOOTSTRAP_CACHE)


@app.route("/api/linkage/<method>")
def api_linkage_method(method: str):
    """Ambil data dendrogram & hasil pemotongan k untuk satu metode linkage."""
    if method not in LINKAGE_METHODS:
        return jsonify({"error": f"Metode tidak dikenal: {method}"}), 400
    k = request.args.get("k", default=4, type=int)
    if k not in K_RANGE:
        return jsonify({"error": "Parameter k harus antara 2 dan 6"}), 400
    payload = engine.linkage_payloads[method]
    return jsonify(
        {
            "method": method,
            "k": k,
            "cophenetic_corr": payload["cophenetic_corr"],
            "is_monotonic": payload["is_monotonic"],
            "n_inversions": payload["n_inversions"],
            "max_height": payload["max_height"],
            "cut": payload["cuts"][str(k)],
        }
    )


@app.route("/api/run/preprocessing", methods=["POST"])
def api_run_preprocessing():
    """Jalankan ulang 4 tahap preprocessing Python secara nyata."""
    body = request.get_json(silent=True) or {}
    scaler_mode = str(body.get("scaler_mode", "scaled")).lower()
    try:
        outlier_threshold = float(body.get("outlier_threshold", 2.5))
    except (TypeError, ValueError):
        outlier_threshold = 2.5
    result = engine.run_preprocessing_live(
        scaler_mode=scaler_mode, outlier_threshold=outlier_threshold
    )
    return jsonify(result)


@app.route("/api/run/linkage", methods=["POST"])
def api_run_linkage():
    """Jalankan ulang komputasi SciPy linkage & fcluster secara nyata."""
    body = request.get_json(silent=True) or {}
    method = str(body.get("method", "ward")).lower()
    k = int(body.get("k", 4))
    try:
        result = engine.run_linkage_live(method=method, k=k)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    return jsonify(result)


def _format_file_size(size_bytes: int) -> str:
    if size_bytes < 1024:
        return f"{size_bytes} B"
    if size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    return f"{size_bytes / (1024 * 1024):.2f} MB"


def _resolve_viewable_file(raw_path: str) -> tuple[Path | None, str, str | None]:
    """Validasi dan petakan path relatif file proyek secara aman (tanpa path traversal)."""
    clean = (raw_path or "").strip().replace("\\", "/").lstrip("./")
    if clean.startswith("WHR2021_Hierarchical_Clustering/"):
        clean = clean[len("WHR2021_Hierarchical_Clustering/") :]

    if not clean:
        return None, "", "Path file tidak diberikan."

    if clean in ALLOWED_EXTERNAL_FILES:
        ext_path = ALLOWED_EXTERNAL_FILES[clean]
        if ext_path.is_file():
            return ext_path, clean, None
        return (
            None,
            clean,
            "File referensi kuliah PDF berada di folder induk di luar repository GitHub sehingga tidak tersedia di komputer ini.",
        )

    parts = Path(clean).parts
    if not parts or any(p in {"..", ""} for p in parts) or Path(clean).is_absolute():
        return None, clean, "Path file tidak valid."
    if parts[0] in BLOCKED_TOP_DIRS:
        return None, clean, "Akses ke folder sistem/internal tidak diizinkan."

    candidate = (REPO_ROOT / clean).resolve()
    try:
        candidate.relative_to(REPO_ROOT)
    except ValueError:
        return None, clean, "Path berada di luar direktori proyek."

    if not candidate.is_file():
        return None, clean, f"File tidak ditemukan: {clean}"
    return candidate, clean, None


def _inline_md(text: str) -> str:
    escaped = html.escape(text)
    escaped = re.sub(r"`([^`]+)`", r"<code>\1</code>", escaped)
    escaped = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", escaped)
    escaped = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", escaped)

    def _link_repl(m: re.Match[str]) -> str:
        label, href = m.group(1), m.group(2)
        if href.startswith(("http://", "https://")):
            return f'<a href="{href}" target="_blank" rel="noopener noreferrer">{label}</a>'
        if not href.startswith("#"):
            clean_href = href.split("#", 1)[0].lstrip("./")
            if clean_href.startswith("../"):
                clean_href = clean_href[3:]
            return f'<a href="/view?path={quote(clean_href)}" target="_blank" rel="noopener noreferrer">{label}</a>'
        return label

    escaped = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", _link_repl, escaped)
    return escaped


def _render_markdown_to_html(md_text: str) -> str:
    """Konverter Markdown ringan 100% offline untuk menampilkan dokumentasi & catatan rapi."""
    lines = md_text.splitlines()
    out: list[str] = []
    i = 0
    in_ul = False
    in_ol = False

    def close_lists() -> None:
        nonlocal in_ul, in_ol
        if in_ul:
            out.append("</ul>")
            in_ul = False
        if in_ol:
            out.append("</ol>")
            in_ol = False

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if stripped.startswith("```"):
            close_lists()
            lang = html.escape(stripped[3:].strip())
            code_lines: list[str] = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            out.append(
                f'<pre class="md-code" data-lang="{lang}"><code>{html.escape(chr(10).join(code_lines))}</code></pre>'
            )
            i += 1
            continue

        if not stripped:
            close_lists()
            i += 1
            continue

        if re.match(r"^-{3,}$|^\*{3,}$", stripped):
            close_lists()
            out.append("<hr>")
            i += 1
            continue

        heading_m = re.match(r"^(#{1,4})\s+(.*)$", stripped)
        if heading_m:
            close_lists()
            lvl = len(heading_m.group(1))
            out.append(f"<h{lvl}>{_inline_md(heading_m.group(2))}</h{lvl}>")
            i += 1
            continue

        if stripped.startswith(">"):
            close_lists()
            quote_lines = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                quote_lines.append(lines[i].strip().lstrip(">").strip())
                i += 1
            out.append(f"<blockquote>{'<br>'.join(_inline_md(q) for q in quote_lines)}</blockquote>")
            continue

        # Markdown table
        if (
            "|" in stripped
            and i + 1 < len(lines)
            and re.match(r"^\|?[\s:\-|]+\|?$", lines[i + 1].strip())
        ):
            close_lists()
            headers = [c.strip() for c in stripped.strip("|").split("|")]
            i += 2
            body_rows = []
            while i < len(lines) and "|" in lines[i] and lines[i].strip():
                body_rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            ths = "".join(f"<th>{_inline_md(h)}</th>" for h in headers)
            trs = "".join(
                "<tr>" + "".join(f"<td>{_inline_md(c)}</td>" for c in row) + "</tr>"
                for row in body_rows
            )
            out.append(
                f'<div class="md-table-wrap"><table class="viewer-table"><thead><tr>{ths}</tr></thead><tbody>{trs}</tbody></table></div>'
            )
            continue

        ul_m = re.match(r"^[-*]\s+(.*)$", stripped)
        if ul_m:
            if in_ol:
                out.append("</ol>")
                in_ol = False
            if not in_ul:
                out.append("<ul>")
                in_ul = True
            out.append(f"<li>{_inline_md(ul_m.group(1))}</li>")
            i += 1
            continue

        ol_m = re.match(r"^\d+\.\s+(.*)$", stripped)
        if ol_m:
            if in_ul:
                out.append("</ul>")
                in_ul = False
            if not in_ol:
                out.append("<ol>")
                in_ol = True
            out.append(f"<li>{_inline_md(ol_m.group(1))}</li>")
            i += 1
            continue

        close_lists()
        out.append(f"<p>{_inline_md(stripped)}</p>")
        i += 1

    close_lists()
    return "\n".join(out)


@app.route("/raw")
def serve_raw_file():
    """Sajikan file asli (gambar, PDF, atau unduhan CSV/XLS/Python/Markdown)."""
    rel_path = request.args.get("path", "")
    resolved, _, err = _resolve_viewable_file(rel_path)
    if err or resolved is None:
        abort(404, description=err or "File tidak ditemukan.")
    as_download = request.args.get("download", "").lower() in {"1", "true", "yes"}
    return send_file(resolved, as_attachment=as_download)


@app.route("/view")
def view_file():
    """Halaman tab baru yang rapi & terformat untuk melihat data, grafik, kode, atau PDF."""
    rel_path = request.args.get("path", "")
    page_num = request.args.get("page", type=int)
    resolved, clean_rel, err = _resolve_viewable_file(rel_path)

    if err or resolved is None:
        return (
            render_template(
                "viewer.html",
                error=err or "File tidak ditemukan.",
                rel_path=clean_rel or rel_path,
                file_name=Path(clean_rel or rel_path).name or "File",
                kind="error",
                kind_label="TIDAK TERSEDIA",
                file_size="-",
                raw_url="",
                download_url="",
                meta_items=[],
            ),
            404,
        )

    ext = resolved.suffix.lower()
    stat_size = _format_file_size(resolved.stat().st_size)
    encoded_rel = quote(clean_rel)
    raw_url = f"/raw?path={encoded_rel}"
    download_url = f"/raw?path={encoded_rel}&download=1"

    ctx: dict = {
        "error": None,
        "rel_path": clean_rel,
        "file_name": resolved.name,
        "file_size": stat_size,
        "raw_url": raw_url,
        "download_url": download_url,
        "meta_items": [("Ukuran", stat_size)],
        "page_num": page_num,
        "file_desc": _get_file_description(clean_rel, page_num),
    }

    if ext in {".csv", ".xls", ".xlsx"}:
        try:
            df = pd.read_csv(resolved) if ext == ".csv" else pd.read_excel(resolved)
        except Exception as exc:
            ctx.update(
                {
                    "kind": "error",
                    "kind_label": "ERROR",
                    "error": f"Gagal membaca file tabel ({resolved.name}): {exc}",
                }
            )
            return render_template("viewer.html", **ctx), 500

        numeric_cols = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
        columns = [str(c) for c in df.columns]
        table_rows = []
        for idx, row in df.iterrows():
            cells = []
            is_indo = False
            for col in df.columns:
                val = row[col]
                if str(col).lower() in {"country name", "country"} and str(val).strip() == "Indonesia":
                    is_indo = True
                if pd.isna(val):
                    cells.append({"display": "-", "raw": "", "is_num": col in numeric_cols})
                elif isinstance(val, float):
                    cells.append(
                        {
                            "display": f"{val:.4f}" if abs(val) < 10000 else f"{val:,.2f}",
                            "raw": val,
                            "is_num": True,
                        }
                    )
                else:
                    cells.append(
                        {
                            "display": str(val),
                            "raw": val if isinstance(val, (int, float)) else str(val),
                            "is_num": col in numeric_cols,
                        }
                    )
            table_rows.append({"idx": int(idx) + 1, "is_indo": is_indo, "cells": cells})

        ctx.update(
            {
                "kind": "table",
                "kind_label": "CSV" if ext == ".csv" else "EXCEL",
                "columns": columns,
                "numeric_cols": set(numeric_cols),
                "table_rows": table_rows,
                "raw_text": resolved.read_text(encoding="utf-8", errors="replace") if ext == ".csv" else None,
                "meta_items": [
                    ("Baris", f"{len(df):,}"),
                    ("Kolom", str(len(df.columns))),
                    ("Ukuran", stat_size),
                ],
            }
        )
    elif ext == ".py":
        text = resolved.read_text(encoding="utf-8", errors="replace")
        ctx.update(
            {
                "kind": "python",
                "kind_label": "PYTHON",
                "code_text": text,
                "meta_items": [
                    ("Baris Kode", f"{len(text.splitlines()):,}"),
                    ("Ukuran", stat_size),
                ],
            }
        )
    elif ext == ".md":
        text = resolved.read_text(encoding="utf-8", errors="replace")
        ctx.update(
            {
                "kind": "markdown",
                "kind_label": "MARKDOWN",
                "md_html": _render_markdown_to_html(text),
                "raw_text": text,
                "meta_items": [
                    ("Baris", f"{len(text.splitlines()):,}"),
                    ("Ukuran", stat_size),
                ],
            }
        )
    elif ext in {".png", ".jpg", ".jpeg", ".gif", ".svg"}:
        ctx.update(
            {
                "kind": "image",
                "kind_label": ext.lstrip(".").upper(),
                "meta_items": [("Format", ext.lstrip(".").upper()), ("Ukuran", stat_size)],
            }
        )
    elif ext == ".pdf":
        pdf_src = f"{raw_url}#page={page_num}" if page_num else raw_url
        meta = [("Format", "PDF"), ("Ukuran", stat_size)]
        if page_num:
            meta.insert(0, ("Halaman Acuan", f"hal. {page_num}"))
        ctx.update(
            {
                "kind": "pdf",
                "kind_label": "PDF",
                "pdf_src": pdf_src,
                "meta_items": meta,
            }
        )
    else:
        text = resolved.read_text(encoding="utf-8", errors="replace")
        ctx.update(
            {
                "kind": "text",
                "kind_label": ext.lstrip(".").upper() or "TEXT",
                "raw_text": text,
                "meta_items": [
                    ("Baris", f"{len(text.splitlines()):,}"),
                    ("Ukuran", stat_size),
                ],
            }
        )

    return render_template("viewer.html", **ctx)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Server presentasi interaktif WHR 2021 (Agglomerative Hierarchical Clustering)."
    )
    parser.add_argument(
        "--host",
        default=os.environ.get("HOST", "127.0.0.1"),
        help="Host bind address (default: 127.0.0.1 atau env HOST).",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=int(os.environ.get("PORT", "5000")),
        help="Port server lokal (default: 5000 atau env PORT).",
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        default=os.environ.get("FLASK_DEBUG", "").lower() in {"1", "true", "yes"},
        help="Aktifkan mode debug Flask.",
    )
    parser.add_argument(
        "--open",
        dest="open_browser",
        action="store_true",
        help="Buka browser otomatis setelah server siap.",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    display_host = "localhost" if args.host in {"127.0.0.1", "0.0.0.0"} else args.host
    url = f"http://{display_host}:{args.port}"
    print("=" * 68)
    print("Presentasi Interaktif WHR 2021 — Agglomerative Hierarchical Clustering")
    print(f"Buka di browser: {url}  (100% Lokal & Offline)")
    print("=" * 68)
    if args.open_browser:
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    app.run(host=args.host, port=args.port, debug=args.debug)
