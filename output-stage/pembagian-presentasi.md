# Pembagian Tugas Presentasi Kelompok (3 Orang)

Panduan pembagian peran untuk mempresentasikan bahan di folder `output-staged/` (`01_data_mentah/` hingga `05_pca_dan_indonesia_fig4/`, merujuk pada [`README_PRESENTASI.md`](README_PRESENTASI.md)) dengan beban bicara seimbang (~2,5–3 menit per orang).

---

## Ringkasan Pembagian

| Pembicara | Folder / Bahan di `output-staged/` | Fokus Utama | Estimasi Durasi |
|---|---|---|---|
| **Orang 1** | `01_data_mentah/`, `02_preprocessing_data/` | Pembukaan, sumber & data mentah, serta *preprocessing* (7 fitur, `StandardScaler`, *outlier*) | ~2,5–3 menit |
| **Orang 2** | `03_dendrogram_fig1/` | Konsep *Agglomerative Hierarchical Clustering*, 5 metode *linkage*, & analisis `fig1_dendrogram_2x3.png` | ~2,5–3 menit |
| **Orang 3** | `04_evaluasi_linkage_fig2/`, `05_pca_dan_indonesia_fig4/` | Evaluasi metrik (`fig2`), visualisasi PCA 2D & posisi Indonesia (`fig4`), serta kesimpulan | ~3 menit |

---

## Orang 1 — Pendahuluan, Sumber Data Mentah, & Preprocessing

### File yang Digunakan
- [`01_data_mentah/raw_head10.csv`](01_data_mentah/raw_head10.csv) *(cuplik 5–10 baris pertama di slide)*
- [`01_data_mentah/raw_info.txt`](01_data_mentah/raw_info.txt)
- [`01_data_mentah/raw_describe.csv`](01_data_mentah/raw_describe.csv)
- [`01_data_mentah/world_happiness_report_2021_raw.csv`](01_data_mentah/world_happiness_report_2021_raw.csv) *(lampiran data mentah penuh)*
- [`02_preprocessing_data/whr2021_scaled.csv`](02_preprocessing_data/whr2021_scaled.csv)
- [`02_preprocessing_data/outliers_zscore.csv`](02_preprocessing_data/outliers_zscore.csv)

### Materi yang Disampaikan
1. **Pembukaan & Tujuan**:
   - Memperkenalkan kelompok dan topik: *Pengaruh Metode Linkage pada Agglomerative Hierarchical Clustering (Dataset World Happiness Report 2021)*.
   - Menjelaskan tujuan: menguji bagaimana pilihan metode *linkage* memengaruhi bentuk *cluster*, sensitivitas terhadap *outlier*, dan posisi **Indonesia**.
2. **Pengambilan Data Mentah (`01_data_mentah/`)**:
   - Data diunduh langsung dari sumber resmi **World Happiness Report 2021** (`https://worldhappiness.report/ed/2021/`, berkas `WHR21_Data_Figure_2.1.xls`, diakses **3 Desember 2026**) lalu diekspor ke CSV (`world_happiness_report_2021_raw.csv`).
   - Profil data mentah: **149 negara × 20 kolom** (`18 float64`, `2 str`), dengan **0 *missing value*** dan **0 duplikat**.
   - Jelaskan singkat arti 7 indikator utama (soroti `Perceptions of corruption`: makin tinggi = makin dipersepsikan korup; dan `Generosity`: Indonesia tertinggi di dunia = `+0.5416`).
3. **Preprocessing (`02_preprocessing_data/`)**:
   - **Seleksi fitur**: memilih **7 fitur numerik inti** (`Ladder score`, `Logged GDP per capita`, `Social support`, `Healthy life expectancy`, `Freedom to make life choices`, `Generosity`, `Perceptions of corruption`) dan 2 label (`Country name`, `Regional indicator`).
   - **11 kolom dikeluarkan**: 3 kolom ketidakpastian (`Standard error`, `upperwhisker`, `lowerwhisker`), 1 kolom konstan (`Ladder score in Dystopia = 2.4303`), dan 7 kolom dekomposisi linear `Ladder score` (6 kolom `Explained by: ...` + `Dystopia + residual`) agar tidak terjadi *double counting*.
   - **Standarisasi (`StandardScaler`, $\mu = 0, \sigma = 1$)**: wajib karena skala fitur sangat timpang (`Healthy life expectancy` `std = 6.7621` vs `Freedom` `std = 0.1133`).
   - **Deteksi *outlier* (`|z| > 2.5`)**: ditemukan **15 negara *outlier*** (mis. `Afghanistan` $L_2 = 6.15$, `Haiti` $L_2 = 5.03$, `Rwanda` $L_2 = 4.77$, `Singapore` $L_2 = 4.71$, dan `Indonesia` pada `Generosity` $z = +3.71$). *Outlier* **sengaja tidak dibuang** agar sensitivitas 5 metode *linkage* bisa diuji langsung.

### Kalimat Transisi ke Orang 2
> *"Setelah 7 fitur dari 149 negara siap dan terstandarisasi, bagaimana proses clustering serta perbedaan 5 metode linkage pada dendrogram akan dijelaskan oleh [Nama Orang 2]."*

---

## Orang 2 — Cara Kerja 5 Metode Linkage & Analisis Dendrogram (`fig1`)

### File yang Digunakan
- [`03_dendrogram_fig1/fig1_dendrogram_2x3.png`](03_dendrogram_fig1/fig1_dendrogram_2x3.png)

### Materi yang Disampaikan
1. **Konsep Algoritma & Metrik Jarak**:
   - Menjelaskan bahwa algoritmanya ada 1, yaitu **Agglomerative Hierarchical Clustering** (*bottom-up*): dimulai dari 149 *cluster* tunggal (tiap negara 1 *cluster*), lalu digabung bertahap hingga menjadi 1 pohon utuh.
   - Menggunakan **Euclidean Distance** karena wajib secara matematis untuk metode `ward` dan `centroid`.
2. **Cara Kerja 5 Metode *Linkage*** (kriteria penggabungan):
   - **`Single`**: jarak antara dua titik terdekat (*minimum*).
   - **`Complete`**: jarak antara dua titik terjauh (*maximum*).
   - **`Average` (UPGMA)**: rata-rata jarak seluruh pasangan titik antar dua *cluster*.
   - **`Centroid`**: jarak antar titik pusat (*centroid*) masing-masing *cluster*.
   - **`Ward`**: meminimalkan peningkatan total *within-cluster variance*.
   - Semua dendrogram dipotong pada jumlah *cluster* yang sama: **$k = 3$** (garis putus-putus merah) dan **$k = 4$** (garis titik-titik biru).
3. **Membaca `fig1_dendrogram_2x3.png`**:
   - Sumbu X = 149 negara; Sumbu Y (*Merge Height*) = jarak Euclidean saat penggabungan (makin rendah = makin mirip).
   - **`Single`**: terlihat efek tangga miring panjang (***chaining effect***) — hampir semua negara membentuk satu rantai besar, hanya 2–3 *outlier* ekstrem yang terpisah di puncak.
   - **`Centroid`**: terlihat cabang menurun ke bawah (***non-monotonic* / 19 kali inversi**), meski *Cophenetic Correlation*-nya tertinggi (`0.7189`).
   - **`Complete` & `Ward`**: percabangan jauh lebih tegas dan kompak; **`Ward`** menghasilkan struktur pohon paling seimbang.
   - **Panel ke-6 (kanan bawah)**: menjelaskan *Cophenetic Correlation* (seberapa setia dendrogram menjaga jarak asli sebelum dipotong: `centroid 0.72`, `average 0.70`, `complete 0.64`, `ward 0.63`, `single 0.55`) dibanding *Silhouette* ($k=3$ dan $k=4$).

### Kalimat Transisi ke Orang 3
> *"Dari dendrogram terlihat bentuk pohonnya sangat berbeda. Bagaimana evaluasi angkanya, pembagian cluster di ruang 2D, dan di mana posisi Indonesia di tiap metode akan dilanjutkan oleh [Nama Orang 3]."*

---

## Orang 3 — Evaluasi Metrik (`fig2`), Peta PCA 2D & Posisi Indonesia (`fig4`), serta Kesimpulan

### File yang Digunakan
- [`04_evaluasi_linkage_fig2/fig2_evaluasi_linkage.png`](04_evaluasi_linkage_fig2/fig2_evaluasi_linkage.png)
- [`04_evaluasi_linkage_fig2/evaluasi_linkage.csv`](04_evaluasi_linkage_fig2/evaluasi_linkage.csv)
- [`05_pca_dan_indonesia_fig4/fig4_pca_clusters_k4.png`](05_pca_dan_indonesia_fig4/fig4_pca_clusters_k4.png)
- [`05_pca_dan_indonesia_fig4/indonesia_clusters.csv`](05_pca_dan_indonesia_fig4/indonesia_clusters.csv)
- [`05_pca_dan_indonesia_fig4/profile_ward_k4.csv`](05_pca_dan_indonesia_fig4/profile_ward_k4.csv)

### Materi yang Disampaikan
1. **Analisis Evaluasi Kuantitatif (`04_evaluasi_linkage_fig2/`)**:
   - **Panel 1 — Silhouette Coefficient** (makin tinggi makin baik): di $k = 4$, `single` jatuh ke **`0.086`**, sedangkan `average` (`0.302`), `complete` (`0.287`), dan `ward` (`0.241`) jauh lebih baik.
   - **Panel 2 — Davies-Bouldin Index / DBI** (makin rendah makin baik) **+ catatan kritis *singleton***: di $k = 3$, `single`, `average`, dan `centroid` sama-sama punya `DBI = 0.465` dan `Silhouette = 0.321` yang tampak bagus, **padahal ukuran *cluster*-nya `147, 1, 1`** (hanya memisahkan `Afghanistan` dan `Rwanda` sebagai *singleton* bersebaran nol).
   - **Panel 3 — Ukuran *Cluster* Terbesar**: membuktikan `single` menumpuk **`147` negara ($k=3$)** dan **`146` negara ($k=4$)**, sedangkan **`Ward`** adalah satu-satunya metode dengan **`0 singleton`** (`40, 15, 94` di $k=3$; `40, 15, 18, 76` di $k=4$). `Complete` juga kompak (`21, 81, 46` di $k=4$), tetapi menyisakan 1 *singleton* (`Afghanistan`).
2. **Analisis Peta PCA 2D & Posisi Indonesia (`05_pca_dan_indonesia_fig4/`)**:
   - Jelaskan singkat: *clustering* tetap pakai 7 fitur asli; **PCA 2D** hanya alat bantu visualisasi (`74.3%` total variansi).
   - Baca **Panel ke-6 (*PCA Feature Loadings*)** sebagai kompas: ke kanan (`PC1`, `55.9%`) = ekonomi–sosial makin tinggi; ke atas (`PC2`, `18.4%`) = `Generosity` & `Freedom` makin tinggi; ke kiri-bawah = `Perceptions of corruption` makin tinggi.
   - Jelaskan **4 profil *cluster* `Ward` (`profile_ward_k4.csv`)**:
     - `C2` hijau (`n = 15`, `Ladder = 7.2725`, `Corruption = 0.3222`): paling sejahtera & bersih korupsi (Finlandia, Singapura).
     - `C4` merah (`n = 76`, `Ladder = 5.9567`, `Log GDP = 9.9216`): kelompok menengah-atas (**Indonesia** berada di sini).
     - `C3` kuning (`n = 18`, `Ladder = 4.7771`, `Freedom = 0.6797`, `Corruption = 0.8040`): GDP cukup baik, tetapi kebebasan rendah & korupsi tinggi.
     - `C1` biru (`n = 40`, `Ladder = 4.4152`, `Log GDP = 7.9149`): kesejahteraan terendah (`Afghanistan`, `Rwanda`, Laos, Kamboja).
   - Bandingkan **posisi Indonesia antar metode (`indonesia_clusters.csv`, $k = 4$)**:
     - **`Ward`**: `C4` (`n = 76`, mean `Ladder = 5.9567`) bersama 5 negara SEA lain (**Thailand, Filipina, Vietnam, Malaysia, Myanmar**).
     - **`Complete`** (`C3`, `n = 46`, `Ladder = 4.6348`) & **`Average`** (`C2`, `n = 56`, `Ladder = 4.5577`): menarik Indonesia ke kelompok menengah-bawah bersama Laos, Kamboja, dan Myanmar (salah satunya dipengaruhi `Generosity` Indonesia yang ekstrem, $z = +3.71$).
     - **`Centroid`** (`C2`, `n = 126`) & **`Single`** (`C1`, `n = 146`): masih menggabungkan Indonesia dengan hampir semua negara SEA.
3. **Kesimpulan & Penutup**:
   - Pemilihan metode *linkage* sangat menentukan struktur dan interpretasi *cluster*.
   - `Single` gagal karena *chaining* (`146/149` negara menumpuk, Silhouette `0.0857` di $k=4$); `Centroid` tidak stabil karena *non-monotonic* (`19` inversi) meski *cophenetic* tertinggi (`0.7189`).
   - Metrik internal (Silhouette/DBI) wajib dibaca bersama ukuran *cluster* agar tidak tertipu efek *singleton*.
   - **`Ward`** paling direkomendasikan untuk segmentasi negara WHR 2021 karena paling seimbang (**`0 singleton`**), diikuti **`Complete`** sebagai alternatif kompak dengan Silhouette lebih tinggi di $k = 4$ (`0.2869`).

---

## Pembagian Fokus Saat Sesi Tanya Jawab (Q&A)

- **Orang 1**: Sumber data, alasan pilih 7 fitur (dan buang 11 kolom), fungsi `StandardScaler`, dan alasan 15 *outlier* tidak dihapus.
- **Orang 2**: Alasan jarak Euclidean, perbedaan rumus 5 *linkage*, cara baca dendrogram (`merge height`, *cut line*), *chaining*, *non-monotonic* `centroid`, dan *Cophenetic Correlation*.
- **Orang 3**: Perbedaan Silhouette vs DBI, jebakan *singleton*, cara baca PCA 2D (*loadings*), profil 4 *cluster* `Ward`, serta alasan posisi Indonesia berbeda di `Ward` vs `Complete`/`Average`.
