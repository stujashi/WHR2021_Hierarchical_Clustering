# Panduan Presentasi: Pengaruh Metode Linkage pada Agglomerative Hierarchical Clustering (WHR 2021)

Folder ini berisi bahan presentasi yang sudah disusun urut dari `01` sampai `05`, mengikuti tiga syarat utama presentasi: **(1) sumber & data mentah**, **(2) langkah-langkah preprocessing & pemrosesan data**, serta **(3) cara membaca hasil visualisasi & kesimpulan**.

---

## `01_data_mentah/` — Sumber & Data Mentah

**File pada folder ini:**
- `world_happiness_report_2021_raw.csv` — tabel lengkap data mentah (`149 baris × 20 kolom`)
- `raw_head10.csv` — cuplikan 10 baris pertama (`Finland` hingga `Austria`)
- `raw_info.txt` — struktur kolom, tipe data (`18 float64`, `2 str`), dan `0 missing value`
- `raw_describe.csv` — statistik deskriptif seluruh kolom numerik

**Poin bicara (Sumber & Cara Pengambilan Data):**
1. **Sumber resmi yang diunduh**: Data diambil langsung dari situs resmi **World Happiness Report 2021** pada halaman `https://worldhappiness.report/ed/2021/`, tepatnya file Excel **`WHR21_Data_Figure_2.1.xls`** (`https://files.worldhappiness.report/WHR21_Data_Figure_2.1.xls`), diakses pada **3 Desember 2026**, lalu diekspor ke `world_happiness_report_2021_raw.csv`.
2. **Profil data mentah**: terdiri dari **149 negara** dan **20 kolom** dengan **0 missing value** dan **0 duplikat**.
3. **Cara membaca 7 indikator utama**:
   - `Ladder score` (`0–10`): skor kebahagiaan nasional (rata-rata `5.53`, min `2.52` Afghanistan, maks `7.84` Finlandia; Indonesia `5.34`).
   - `Logged GDP per capita`: log natural PDB per kapita (makin tinggi makin makmur; `6.64–11.65`).
   - `Social support` (`0–1`): tingkat dukungan sosial (`0.46–0.98`).
   - `Healthy life expectancy` (tahun): usia harapan hidup sehat (`48.48–76.95`).
   - `Freedom to make life choices` (`0–1`): kebebasan menentukan pilihan hidup (`0.38–0.97`).
   - `Generosity`: tingkat kedermawanan relatif terhadap PDB (**Indonesia tertinggi di dunia = `+0.5416`**).
   - `Perceptions of corruption` (`0–1`): persepsi tingkat korupsi (**makin tinggi berarti makin dipersepsikan korup**, `0.08–0.94`).

---

## `02_preprocessing_data/` — Pengolahan Data (*Preprocessing*)

**File pada folder ini:**
- `whr2021_scaled.csv` — hasil standarisasi `StandardScaler` untuk 7 fitur terpilih
- `outliers_zscore.csv` — daftar 15 negara outlier dengan $|z| > 2.5$

**Poin bicara (mengacu pada `notes/fiturYangDigunakan.md`):**
1. **Cek *missing value* & duplikat**: `0` *missing value*, `0` baris duplikat penuh, `0` duplikat `Country name` → seluruh 149 negara dipertahankan.
2. **Seleksi fitur (*Feature Selection*)**:
   - **7 fitur numerik dipakai**: `Ladder score`, `Logged GDP per capita`, `Social support`, `Healthy life expectancy`, `Freedom to make life choices`, `Generosity`, dan `Perceptions of corruption`.
   - **2 kolom label (tidak ikut jarak Euclidean)**: `Country name` (unit analisis) dan `Regional indicator` (referensi wilayah Asia Tenggara).
   - **11 kolom numerik dikeluarkan**:
     - `Standard error of ladder score`, `upperwhisker`, `lowerwhisker` → ukuran ketidakpastian survei, bukan indikator negara.
     - `Ladder score in Dystopia` → bernilai konstan `2.4303` di semua baris (tidak memiliki variasi).
     - 6 kolom `Explained by: ...` + `Dystopia + residual` → dekomposisi linear dari `Ladder score` (dikeluarkan agar tidak terjadi *double counting* / multikolinearitas).
3. **Alasan `StandardScaler` ($\mu = 0, \sigma = 1$)**:
   - Rentang skala antar fitur sangat timpang, misalnya `Healthy life expectancy` memiliki `std = 6.7621` sedangkan `Freedom to make life choices` hanya `std = 0.1133`. Tanpa standarisasi, jarak Euclidean akan didominasi satu fitur saja.
4. **Kenapa *outlier* tidak dibuang**:
   - Ditemukan **15 negara outlier** ($|z| > 2.5$), seperti `Afghanistan` ($L_2 = 6.15$), `Haiti` ($L_2 = 5.03$), `Rwanda` ($L_2 = 4.77$), `Singapore` ($L_2 = 4.71$), dan `Indonesia` (`Generosity` $z = +3.71$, peringkat #1 dunia).
   - *Outlier* sengaja dipertahankan agar seluruh 149 negara teranalisis dan **sensitivitas tiap metode *linkage* terhadap *outlier*** dapat dibandingkan secara langsung.
5. **Proses *Clustering***:
   - Menggunakan *Agglomerative Hierarchical Clustering* (*bottom-up*) dengan **Euclidean Distance** (wajib untuk `ward` dan `centroid`) pada **5 metode *linkage*** (`single`, `complete`, `average`, `centroid`, `ward`), lalu dipotong pada $k = 3$ dan $k = 4$.

---

## `03_dendrogram_fig1/` — Dendrogram 5 Metode Linkage

**File pada folder ini:**
- `fig1_dendrogram_2x3.png`

**Cara membaca & poin bicara:**
- **Sumbu X**: 149 negara (*leaves*) yang diurutkan mengikuti penggabungan *cluster*.
- **Sumbu Y (*Merge Height*)**: jarak Euclidean saat dua *cluster* bergabung — **makin rendah garis gabungnya, makin mirip kedua kelompok tersebut**.
- **Garis putus-putus horizontal (`Cut k=3` merah, `Cut k=4` biru)**: hitung jumlah garis vertikal yang terpotong untuk mendapatkan $k$ *cluster*.
- **Perbedaan visual utama**:
  - **`Single`**: terlihat pola tangga miring panjang (*chaining effect*) — negara bergabung satu per satu menjadi satu rantai besar, sementara *outlier* ekstrem lepas di puncak.
  - **`Centroid`**: terlihat cabang yang **menurun/melipat ke bawah** (*non-monotonic* / inversi — tercatat **19 kali inversi** pada struktur penggabungan, meski *cophenetic correlation*-nya paling tinggi `0.7189`).
  - **`Complete` & `Ward`**: percabangan jauh lebih kompak dan tegas; **`Ward`** membentuk struktur pohon paling seimbang di antara kelima metode.
- **Panel ke-6 (kanan bawah)**: perbandingan *Cophenetic Correlation* (`centroid = 0.72`, `average = 0.70`, `complete = 0.64`, `ward = 0.63`, `single = 0.55`) terhadap *Silhouette* ($k=3$ dan $k=4$).

---

## `04_evaluasi_linkage_fig2/` — Evaluasi Kuantitatif Linkage

**File pada folder ini:**
- `fig2_evaluasi_linkage.png`
- `evaluasi_linkage.csv`

**Cara membaca & poin bicara:**
- **Panel 1 — Silhouette Coefficient** (makin tinggi makin baik):
  - Pada $k = 4$, `single` jatuh drastis ke **`0.086`**, sedangkan `average` (`0.302`), `complete` (`0.287`), dan `ward` (`0.241`) jauh lebih stabil.
- **Panel 2 — Davies-Bouldin Index / DBI** (makin rendah makin baik) **& catatan kritis *singleton***:
  - Pada $k = 3$, `single`, `average`, dan `centroid` sama-sama memiliki `DBI = 0.465` dan `Silhouette = 0.321` yang tampak bagus, **padahal ukuran *cluster*-nya `147, 1, 1`** (hanya mengisolasi `Afghanistan` dan `Rwanda` sebagai *singleton*). Nilai DBI turun secara semu karena *singleton* memiliki sebaran internal nol.
- **Panel 3 — Ukuran Cluster Terbesar (Indikator *Chaining*)**:
  - Menunjukkan perbedaan paling nyata: `single` menumpuk **`147` negara ($k=3$)** dan **`146` negara ($k=4$)** dalam satu *cluster*.
  - **`Ward`** adalah **satu-satunya metode tanpa *singleton* (`0 singleton`)** baik di $k = 3$ (`40, 15, 94`) maupun $k = 4$ (`40, 15, 18, 76`).
  - **`Complete`** juga membentuk *cluster* kompak (`21, 81, 46` di $k=4$), tetapi masih memisahkan `Afghanistan` sebagai 1 *singleton*.

---

## `05_pca_dan_indonesia_fig4/` — Visualisasi PCA 2D & Posisi Indonesia ($k = 4$)

**File pada folder ini:**
- `fig4_pca_clusters_k4.png`
- `indonesia_clusters.csv`
- `profile_ward_k4.csv`

**Cara membaca `fig4_pca_clusters_k4.png`:**
1. **Mulai dari Panel ke-6 (*PCA Feature Loadings*, kanan bawah)** sebagai "kompas" (menjelaskan **74.3%** total variansi):
   - Ke **kanan (`PC1`, 55.9%)** = kesejahteraan ekonomi–sosial makin tinggi (`Ladder score`, `Log GDP`, `Social support`, `Life Expectancy`).
   - Ke **atas (`PC2`, 18.4%)** = `Generosity` & `Freedom` makin tinggi.
   - Ke **kiri-bawah** = `Perceptions of corruption` makin tinggi.
2. **Warna ikon negara sorotan** (bintang `*` = Indonesia, belah ketupat `◆` = Afghanistan, Rwanda, Singapore, Finland) mengikuti warna cluster masing-masing (`C1` biru, `C2` hijau, `C3` kuning, `C4` merah) dengan *outline* hitam.
3. **Membaca profil 4 cluster `Ward` (`profile_ward_k4.csv`)**:
   - **Hijau (`C2`, `n = 15`)** di kanan: negara paling bahagia & bersih korupsi (`Ladder = 7.2725`, `Log GDP = 10.9903`, `Corruption = 0.3222`), mencakup **Finlandia** dan **Singapura**.
   - **Merah (`C4`, `n = 76`)** di tengah-kanan: kelompok menengah-atas (`Ladder = 5.9567`, `Log GDP = 9.9216`, `Social support = 0.8731`), mencakup **Indonesia**.
   - **Kuning (`C3`, `n = 18`)** di tengah-bawah: GDP cukup baik (`9.4394`), tetapi kebebasan terendah (`0.6797`) dan korupsi tinggi (`0.8040`).
   - **Biru (`C1`, `n = 40`)** di kiri: kesejahteraan terendah (`Ladder = 4.4152`, `Log GDP = 7.9149`, `Life expectancy = 56.1733`), mencakup **Afghanistan**, **Rwanda**, Laos, dan Kamboja.
4. **Perbandingan posisi Indonesia antar metode (`indonesia_clusters.csv`, $k = 4$)**:
   - **`Ward`**: `C4` merah (`n = 76`, mean `Ladder = 5.9567`) — bersama **Thailand, Filipina, Vietnam, Malaysia, dan Myanmar** (6 negara SEA); Singapura di `C2`, Laos & Kamboja di `C1`.
   - **`Complete`**: `C3` kuning (`n = 46`, mean `Ladder = 4.6348`) — bersama **Thailand, Laos, Kamboja, dan Myanmar** (5 negara SEA).
   - **`Average`**: `C2` hijau (`n = 56`, mean `Ladder = 4.5577`) — bersama **Laos, Kamboja, dan Myanmar** (4 negara SEA).
   - **`Centroid`**: `C2` hijau (`n = 126`, mean `Ladder = 5.3141`) — bersama 8 negara SEA (hanya Singapura terpisah di `C1`).
   - **`Single`**: `C1` biru (`n = 146`, mean `Ladder = 5.5635`) — seluruh 9 negara SEA tergabung akibat *chaining*.

---

## Kesimpulan Singkat (Berbasis Angka)

1. **Pemilihan metode *linkage* mengubah bentuk, keseimbangan, dan interpretasi *cluster* secara signifikan** pada dataset WHR 2021 (`149` negara, `7` fitur terstandarisasi, jarak Euclidean).
2. **`Single` linkage tidak layak untuk segmentasi negara** karena efek *chaining* menggabungkan `147/149` negara (`98.7%`) pada $k = 3$ dan `146/149` (`98.0%`) pada $k = 4$, serta menjatuhkan Silhouette ke **`0.0857`** pada $k = 4$.
3. **`Centroid` linkage terbukti *non-monotonic*** dengan **19 inversi** (`is_monotonic = False`), dan meskipun *cophenetic correlation*-nya tertinggi (**`0.7189`**), pada $k = 3$ tetap gagal membelah kelompok utama (`147, 1, 1`).
4. **Metrik internal harus selalu dibaca bersama ukuran *cluster***: nilai `DBI = 0.4652` pada `single`, `average`, dan `centroid` ($k = 3$) bersifat semu karena efek `2` *singleton* (`Rwanda` dan `Afghanistan`).
5. **`Ward` (dan `Complete`) paling direkomendasikan untuk segmentasi negara**: **`Ward`** menjadi satu-satunya metode dengan **`0 singleton`** pada $k = 3$ (`40, 15, 94`; Silhouette `0.3101`) dan $k = 4$ (`40, 15, 18, 76`; Silhouette `0.2414`), menempatkan **Indonesia** di cluster menengah-atas (`C4`, rata-rata `Ladder = 5.9567`) bersama mayoritas negara ASEAN; sementara **`Complete`** menjaga Silhouette lebih tinggi pada $k = 4$ (`0.2869`, DBI `0.9496`) dengan mengisolasi 1 *outlier* ekstrem (`Afghanistan`).