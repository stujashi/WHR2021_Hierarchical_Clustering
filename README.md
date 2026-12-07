# WHR 2021 — Agglomerative Hierarchical Clustering (Perbandingan 5 Metode Linkage)

Analisis pengaruh lima metode *linkage* (**Single**, **Complete**, **Average**, **Centroid**, dan **Ward**) pada *Agglomerative Hierarchical Clustering* menggunakan dataset resmi **World Happiness Report 2021** (`149` negara × `7` fitur numerik terstandarisasi, jarak Euclidean, `RANDOM_STATE = 42`), lengkap dengan **aplikasi web presentasi interaktif (Flask, 100% lokal & offline)**.

---

## Quick Start

### 1. Clone Repository

```bash
git clone https://github.com/stujashi/WHR2021_Hierarchical_Clustering.git
cd WHR2021_Hierarchical_Clustering
```

### 2. Siapkan Environment Python

**Menggunakan `venv` + `pip`:**

```bash
python -m venv .venv
```

- **Windows (PowerShell):**
  ```powershell
  .\.venv\Scripts\Activate.ps1
  pip install -r requirements.txt
  ```
- **macOS / Linux:**
  ```bash
  source .venv/bin/activate
  pip install -r requirements.txt
  ```

> **Alternatif (`uv`):** `uv venv && uv pip install -r requirements.txt`

---

### 3. Jalankan Aplikasi Presentasi Interaktif (Web)

```bash
python web_presentasi/app.py
```

Lalu buka browser di **`http://localhost:5000`**.

Opsi tambahan CLI:
- `python web_presentasi/app.py --open` — otomatis membuka browser
- `python web_presentasi/app.py --port 8080` — jalankan di port lain (juga mendukung env `HOST` dan `PORT`)
- Atau langsung dari folder aplikasi: `cd web_presentasi && python app.py`

> Lihat panduan lengkap navigasi 7 slide & pembagian pembicara di [`web_presentasi/README.md`](web_presentasi/README.md).

---

### 4. Jalankan Ulang Pipeline Analisis Lengkap (Opsional)

Untuk meregenerasi seluruh file CSV dan visualisasi statis di folder `output/` secara deterministik (`RANDOM_STATE = 42`):

```bash
python analisis_linkage_whr2021.py
```

---

## Ringkasan Hasil Evaluasi ($k = 4$)

| Metode Linkage | Cophenetic ($r_c$) | Monotonik | Inversi | Silhouette | Davies-Bouldin | Singleton | Distribusi Cluster |
|---|---:|:---:|---:|---:|---:|---:|---|
| `single` | `0.5465` | Ya | `0` | `0.0857` | `0.6023` | `3` | `C1:146, C2:1, C3:1, C4:1` |
| `complete` | `0.6411` | Ya | `0` | `0.2869` | `0.9496` | `1` | `C1:21, C2:81, C3:46, C4:1` |
| `average` | `0.6986` | Ya | `0` | `0.3022` | `0.8196` | `2` | `C1:91, C2:56, C3:1, C4:1` |
| `centroid` | `0.7189` | **Tidak** | **`19`** | `0.2314` | `0.6720` | `2` | `C1:21, C2:126, C3:1, C4:1` |
| **`ward`** | `0.6302` | Ya | `0` | `0.2414` | `1.2237` | **`0`** | `C1:40, C2:15, C3:18, C4:76` |

- **`Ward`** adalah satu-satunya metode tanpa *singleton* (`0 singleton`) pada $k = 3$ maupun $k = 4$, menempatkan **Indonesia** di cluster menengah-atas (`C4`, $n = 76$, rata-rata `Ladder score = 5.9567`) bersama mayoritas negara ASEAN.
- **`Single`** mengalami *chaining* ekstrem (`146/149` negara dalam satu cluster pada $k = 4$).
- **`Centroid`** bersifat *non-monotonic* (`19` inversi) meskipun mencatat *cophenetic correlation* tertinggi (`0.7189`).

![Dendrogram 5 Metode Linkage](output/fig1_dendrogram_2x3.png)

---

## Struktur Repository

```text
WHR2021_Hierarchical_Clustering/
├── README.md                              # Panduan utama repository ini
├── requirements.txt                       # Seluruh dependensi Python (analisis + web)
├── analisis_linkage_whr2021.py            # Skrip analisis & pembangkit grafik deterministik
├── laporan_analisis_linkage_whr2021.md    # Laporan lengkap hasil analisis
├── WHR21_Data_Figure_2.1.xls              # Dataset mentah resmi World Happiness Report 2021
├── web_presentasi/                        # Aplikasi web presentasi interaktif (Flask, offline)
│   ├── app.py                             # Server Flask & REST API komputasi nyata
│   ├── analysis_engine.py                 # Mesin Python (pandas, SciPy, scikit-learn)
│   ├── requirements.txt                   # Dependensi khusus web app
│   ├── README.md                          # Panduan detail penggunaan presentasi
│   ├── templates/index.html               # Antarmuka 7 slide interaktif
│   └── static/                            # CSS & SVG/JS renderer murni (tanpa CDN)
├── output/                                # Hasil lengkap CSV & figur PNG dari skrip analisis
├── output-stage/                          # Bahan presentasi terurut (01–05) + PDF slide
└── notes/                                 # Catatan penjelasan fitur & preprocessing
```

---

## Sumber Data

- **World Happiness Report 2021**: [worldhappiness.report/ed/2021](https://worldhappiness.report/ed/2021/) (`WHR21_Data_Figure_2.1.xls`)
- Laporan lengkap: [`laporan_analisis_linkage_whr2021.md`](laporan_analisis_linkage_whr2021.md)
- Panduan bahan presentasi: [`output-stage/README_PRESENTASI.md`](output-stage/README_PRESENTASI.md)
