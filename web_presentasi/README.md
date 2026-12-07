# Aplikasi Presentasi Interaktif (100% Lokal & Offline)

Aplikasi web berbasis **Flask + Python (pandas, NumPy, SciPy, scikit-learn) + HTML/CSS/SVG JavaScript murni** untuk presentasi kelompok (3 orang) mengenai **Pengaruh Metode Linkage pada Agglomerative Hierarchical Clustering** menggunakan dataset asli **World Happiness Report 2021**.

- **100% Lokal & Offline**: Tanpa CDN, tanpa font eksternal, tanpa koneksi internet saat dijalankan.
- **Komputasi Python Nyata**: Seluruh dendrogram, metrik evaluasi (`cophenet`, `is_monotonic`, `silhouette_score`, `davies_bouldin_score`), dan proyeksi `PCA(n_components=2, random_state=42)` dihitung langsung dari dataset asli `../output-stage/01_data_mentah/world_happiness_report_2021_raw.csv`.
- **Transparansi Kode**: Potongan kode Python yang ditampilkan pada Slide 2 dan Slide 4 diekstrak langsung menggunakan `inspect.getsource()` dari fungsi yang dieksekusi oleh backend (`analysis_engine.py`).

---

## Struktur Folder

```text
web_presentasi/
├── app.py                  # Server Flask lokal (http://localhost:5000)
├── analysis_engine.py      # Mesin komputasi nyata Python + sumber kode via inspect
├── requirements.txt        # Dependensi Python (kompatibel dengan ../.venv)
├── README.md               # Panduan ini
├── templates/
│   └── index.html          # Aplikasi 7 slide (Orang 1, Orang 2, Orang 3)
└── static/
    ├── css/style.css       # Clean light slide theme (kontras tinggi untuk proyektor)
    └── js/
        ├── highlighter.js  # Syntax highlighter Python lokal (offline)
        ├── charts.js       # Renderer SVG murni (Dendrogram non-monotonic safe, Bar Chart, PCA 2D)
        └── app.js          # Kontroler 7 slide, animasi, keyboard shortcut, API runner
```

---

## Cara Menjalankan (Offline)

### Opsi 1 — Dari root repository (direkomendasikan)

```bash
# 1. Buat & aktifkan virtual environment
python -m venv .venv

# Windows (PowerShell)
.\.venv\Scripts\Activate.ps1
# macOS / Linux
source .venv/bin/activate

# 2. Instal dependensi
pip install -r web_presentasi/requirements.txt

# 3. Jalankan server lokal
python web_presentasi/app.py
```

Lalu buka browser dan akses: **`http://localhost:5000`** (atau tambahkan `--open` agar terbuka otomatis, dan `--port 8080` jika port `5000` sedang dipakai).

### Opsi 2 — Langsung dari folder `web_presentasi/`

```bash
cd web_presentasi
pip install -r requirements.txt
python app.py
```

---

## Navigasi Saat Presentasi

| Kontrol | Fungsi |
|---|---|
| `→` / Tombol **Next** | Slide berikutnya |
| `←` / Tombol **Prev** | Slide sebelumnya |
| `Spasi` / Tombol **Play / Pause** | Jalankan / jeda animasi pada slide aktif (mis. merge dendrogram di Slide 4, rotasi linkage PCA di Slide 6) |
| Tombol **Reset** | Kembalikan state animasi slide aktif |
| Tombol **1–7** di pojok kanan atas | Lompat cepat ke slide tertentu |

### Pemetaan Pembicara (7 Slide)
- **Orang 1** (Slide 1–2): Sumber & data mentah WHR 2021, seleksi 7 fitur, `StandardScaler`, deteksi 15 outlier (`|z| > 2.5`), serta tombol **Run Preprocessing (Python)**.
- **Orang 2** (Slide 3–4): Konsep *Agglomerative Clustering*, 5 metode *linkage*, dendrogram interaktif (*Mode Fokus 15 merge terakhir*, *Mode Penuh 1→148*, *Tampilan 2×3*, non-monotonic 19 inversi `centroid`), *cut-off* `k = 3`/`k = 4`/slider `2–6`, dan tombol **Run Linkage (Python)**.
- **Orang 3** (Slide 5–7): Evaluasi kuantitatif (`k=3` vs `k=4`, jebakan *singleton*), peta PCA 2D + kompas *loadings* + posisi Indonesia & profil `Ward`, serta 5 kesimpulan berbasis angka.
