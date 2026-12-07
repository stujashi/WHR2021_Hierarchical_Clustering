# Analisis Pengaruh Metode Linkage pada Agglomerative Hierarchical Clustering (World Happiness Report 2021)

---

## 1. Pengambilan Data

- **Notebook Acuan**: `https://www.kaggle.com/code/dimitriirfan/indonesia-happiness-report` (salinan lokal: [`indonesia-happiness-report.ipynb`](../indonesia-happiness-report.ipynb)). Dari inspeksi sel kode ke-2 dan ke-7 pada notebook tersebut, dataset yang digunakan adalah `/kaggle/input/world-happiness-report-2021/world-happiness-report-2021.csv` yang merujuk pada slug Kaggle **`ajaypalsinghls/world-happiness-report-2021`**.
- **Kendala Akses API Kaggle & Solusi Sumber Asli**: Upaya unduh otomatis via `kagglehub.dataset_download('ajaypalsinghls/world-happiness-report-2021')` menghasilkan galat `403 Client Error: Forbidden` karena tidak ada kredensial API Kaggle (`kaggle.json`). Sesuai arahan, data diunduh langsung dari **sumber asli resmi World Happiness Report 2021** pada halaman [`https://worldhappiness.report/ed/2021/`](https://worldhappiness.report/ed/2021/).
- **URL Sumber Resmi**: [`https://files.worldhappiness.report/WHR21_Data_Figure_2.1.xls`](https://files.worldhappiness.report/WHR21_Data_Figure_2.1.xls)
- **Cara Unduh & Konversi**: Diunduh menggunakan `requests.get()` di Python, dibaca dengan `pandas.read_excel()`, lalu diekspor menjadi file CSV mentah [`output/world_happiness_report_2021_raw.csv`](output/world_happiness_report_2021_raw.csv). Data juga diverifikasi identik secara struktur (`149 baris × 20 kolom`, nama kolom identik 100%, selisih numerik maks `0.0005` akibat pembulatan 3 desimal pada CSV Kaggle).
- **Nama File Mentah**: [`WHR21_Data_Figure_2.1.xls`](WHR21_Data_Figure_2.1.xls) dan [`output/world_happiness_report_2021_raw.csv`](output/world_happiness_report_2021_raw.csv)
- **Dimensi Dataset**: **149 baris** (negara) × **20 kolom**
- **Tanggal Akses**: **3 Desember 2026**

---

## 2. Data Mentah

File tabel lengkap tersedia dalam format CSV pada [`output/world_happiness_report_2021_raw.csv`](output/world_happiness_report_2021_raw.csv). Berikut ringkasan inspeksi data mentah (tabel 10 baris pertama, `df.info()`, dan `df.describe()`):

### 2.1. 10 Baris Pertama (`df.head(10)`)

*(Nilai numerik ditampilkan 3–4 desimal untuk keterbacaan tabel; nilai presisi penuh tersedia pada [`output/raw_head10.csv`](output/raw_head10.csv) dan [`output/world_happiness_report_2021_raw.csv`](output/world_happiness_report_2021_raw.csv).)*

| # | Country name | Regional indicator | Ladder score | Std. error | upperwhisker | lowerwhisker | Logged GDP per capita | Social support | Healthy life expectancy | Freedom to make life choices | Generosity | Perceptions of corruption | Dystopia + residual |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | Finland | Western Europe | 7.8421 | 0.0316 | 7.9041 | 7.7801 | 10.7752 | 0.9536 | 72.0000 | 0.9493 | -0.0978 | 0.1858 | 3.2534 |
| 1 | Denmark | Western Europe | 7.6195 | 0.0347 | 7.6874 | 7.5516 | 10.9332 | 0.9544 | 72.6998 | 0.9456 | 0.0301 | 0.1788 | 2.8683 |
| 2 | Switzerland | Western Europe | 7.5715 | 0.0362 | 7.6425 | 7.5005 | 11.1174 | 0.9417 | 74.4001 | 0.9188 | 0.0246 | 0.2917 | 2.8391 |
| 3 | Iceland | Western Europe | 7.5539 | 0.0594 | 7.6703 | 7.4375 | 10.8778 | 0.9829 | 73.0000 | 0.9551 | 0.1603 | 0.6729 | 2.9669 |
| 4 | Netherlands | Western Europe | 7.4640 | 0.0273 | 7.5176 | 7.4104 | 10.9318 | 0.9416 | 72.4001 | 0.9131 | 0.1754 | 0.3379 | 2.7978 |
| 5 | Norway | Western Europe | 7.3925 | 0.0354 | 7.4620 | 7.3230 | 11.0531 | 0.9544 | 73.3000 | 0.9596 | 0.0934 | 0.2700 | 2.5803 |
| 6 | Sweden | Western Europe | 7.3627 | 0.0357 | 7.4327 | 7.2927 | 10.8670 | 0.9338 | 72.7001 | 0.9446 | 0.0862 | 0.2375 | 2.6831 |
| 7 | Luxembourg | Western Europe | 7.3244 | 0.0367 | 7.3963 | 7.2525 | 11.6466 | 0.9078 | 72.6000 | 0.9072 | -0.0336 | 0.3864 | 2.6529 |
| 8 | New Zealand | North America and ANZ | 7.2766 | 0.0402 | 7.3554 | 7.1978 | 10.6427 | 0.9481 | 73.4001 | 0.9286 | 0.1343 | 0.2416 | 2.6118 |
| 9 | Austria | Western Europe | 7.2678 | 0.0355 | 7.3374 | 7.1982 | 10.9063 | 0.9342 | 73.2997 | 0.9077 | 0.0416 | 0.4814 | 2.7843 |

*(Catatan: 7 kolom tambahan berupa `Ladder score in Dystopia` bernilai konstan `2.4303` dan 6 kolom `Explained by: ...` tetap ada pada file CSV lengkap.)*

### 2.2. Struktur Dataset (`df.info()`)

Output lengkap tersimpan di [`output/raw_info.txt`](output/raw_info.txt):
- **RangeIndex**: `149 entries, 0 to 148`
- **Data columns**: `20 columns` (`2` bertipe `str`: `Country name`, `Regional indicator`; `18` bertipe `float64`)
- **Non-Null Count**: Seluruh 20 kolom memiliki `149 non-null` (**0 missing values**)
- **Memory usage**: `23.4 KB`

### 2.3. Statistik Deskriptif (`df.describe()`)

Ringkasan statistik untuk seluruh 18 kolom numerik (file lengkap: [`output/raw_describe.csv`](output/raw_describe.csv)):

| Kolom | count | mean | std | min | 25% | 50% | 75% | max |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Ladder score | 149 | 5.5328 | 1.0739 | 2.5229 | 4.8518 | 5.5335 | 6.2554 | 7.8421 |
| Standard error of ladder score | 149 | 0.0588 | 0.0220 | 0.0256 | 0.0434 | 0.0542 | 0.0699 | 0.1727 |
| upperwhisker | 149 | 5.6480 | 1.0543 | 2.5965 | 4.9911 | 5.6247 | 6.3443 | 7.9041 |
| lowerwhisker | 149 | 5.4177 | 1.0949 | 2.4493 | 4.7057 | 5.4131 | 6.1280 | 7.7801 |
| Logged GDP per capita | 149 | 9.4322 | 1.1586 | 6.6353 | 8.5410 | 9.5687 | 10.4212 | 11.6466 |
| Social support | 149 | 0.8147 | 0.1149 | 0.4626 | 0.7498 | 0.8319 | 0.9047 | 0.9829 |
| Healthy life expectancy | 149 | 64.9928 | 6.7621 | 48.4780 | 59.8016 | 66.6031 | 69.6000 | 76.9529 |
| Freedom to make life choices | 149 | 0.7916 | 0.1133 | 0.3817 | 0.7181 | 0.8044 | 0.8773 | 0.9701 |
| Generosity | 149 | -0.0151 | 0.1507 | -0.2882 | -0.1265 | -0.0360 | 0.0788 | 0.5416 |
| Perceptions of corruption | 149 | 0.7275 | 0.1793 | 0.0820 | 0.6666 | 0.7806 | 0.8446 | 0.9393 |
| Ladder score in Dystopia | 149 | 2.4303 | 0.0000 | 2.4303 | 2.4303 | 2.4303 | 2.4303 | 2.4303 |
| Explained by: Log GDP per capita | 149 | 0.9772 | 0.4048 | 0.0000 | 0.6658 | 1.0248 | 1.3227 | 1.7508 |
| Explained by: Social support | 149 | 0.7933 | 0.2588 | 0.0000 | 0.6470 | 0.8320 | 0.9960 | 1.1723 |
| Explained by: Healthy life expectancy | 149 | 0.5201 | 0.2130 | 0.0000 | 0.3566 | 0.5708 | 0.6652 | 0.8968 |
| Explained by: Freedom to make life choices | 149 | 0.4987 | 0.1379 | 0.0000 | 0.4092 | 0.5143 | 0.6030 | 0.7160 |
| Explained by: Generosity | 149 | 0.1781 | 0.0983 | 0.0000 | 0.1055 | 0.1645 | 0.2394 | 0.5412 |
| Explained by: Perceptions of corruption | 149 | 0.1351 | 0.1143 | 0.0000 | 0.0604 | 0.1012 | 0.1739 | 0.5468 |
| Dystopia + residual | 149 | 2.4303 | 0.5377 | 0.6485 | 2.1383 | 2.5094 | 2.7936 | 3.4825 |

---

## 3. Preprocessing

1. **Pemeriksaan Missing Value & Duplikat**:
   - Total missing value di seluruh kolom: **0**.
   - Jumlah baris duplikat penuh: **0**; jumlah duplikat pada `Country name`: **0**.
2. **Pemilihan Unit Analisis & Fitur Numerik**:
   - **Unit analisis**: Negara (`Country name`, $n = 149$).
   - **7 fitur numerik terpilih**:
     1. `Ladder score`
     2. `Logged GDP per capita`
     3. `Social support`
     4. `Healthy life expectancy`
     5. `Freedom to make life choices`
     6. `Generosity`
     7. `Perceptions of corruption`
   - Kolom lain dikeluarkan agar tidak terjadi redundansi/multikolinearitas: `Standard error of ladder score`, `upperwhisker`, `lowerwhisker` (ukuran ketidakpastian), `Ladder score in Dystopia` (konstan `2.4303`), serta 6 kolom `Explained by: ...` dan `Dystopia + residual` (dekomposisi linear dari `Ladder score`).
3. **Standarisasi (`StandardScaler`)**:
   - Skala asli antar fitur sangat berbeda (mis. `Healthy life expectancy` 48.48–76.95 dengan std `6.7621` vs `Social support` 0.4626–0.9829 dengan std `0.1149`). Tanpa standarisasi, jarak Euclidean akan didominasi oleh `Healthy life expectancy`.
   - Seluruh 7 fitur distandarisasi ke mean `0` dan standar deviasi `1` (hasil tersimpan di [`output/whr2021_scaled.csv`](output/whr2021_scaled.csv)).
4. **Identifikasi Outlier (`|z| > 2.5`)**:
   - Terdapat **15 negara** yang memiliki $|z| > 2.5$ pada minimal satu fitur ([`output/outliers_zscore.csv`](output/outliers_zscore.csv)), dengan outlier paling ekstrem berdasarkan norma Euclidean $L_2$:
     - **Afghanistan** ($L_2 = 6.15$): `Freedom` ($z = -3.63$), `Social support` ($z = -3.08$), `Ladder score` ($z = -2.81$).
     - **Haiti** ($L_2 = 5.03$): `Generosity` ($z = +2.91$), `Social support` ($z = -2.40$).
     - **Rwanda** ($L_2 = 4.77$): `Perceptions of corruption` ($z = -3.14$), `Social support` ($z = -2.29$).
     - **Singapore** ($L_2 = 4.71$): `Perceptions of corruption` ($z = -3.61$).
     - **Burundi** ($L_2 = 4.71$): `Social support` ($z = -2.83$), `Logged GDP per capita` ($z = -2.42$).
     - **Indonesia** sendiri berada di urutan ke-13 outlier ($L_2 = 3.88$) karena **`Generosity` peringkat #1 dunia** ($0.5416$, $z = +3.71$), diikuti Myanmar ($0.5089$, $z = +3.49$).

---

## 4. Metode

Mengikuti materi kuliah *Clustering and Association Analysis* ([`Clustering Semester Ganjil 2024 2025.pdf`](../Clustering%20Semester%20Ganjil%202024%202025.pdf), hal. 43–57):

1. **Algoritma**: Agglomerative Hierarchical Clustering (bottom-up), dimulai dari 149 cluster tunggal (masing-masing negara sebagai 1 cluster) lalu menggabungkan pasangan cluster terdekat secara iteratif hingga tersisa 1 cluster.
2. **Metrik Jarak**: **Euclidean Distance** ($d(x, y) = \sqrt{\sum_{i=1}^{7}(x_i - y_i)^2}$), yang wajib digunakan pada Ward's linkage dan Centroid linkage.
3. **Lima Metode Linkage** (`scipy.cluster.hierarchy.linkage`):
   - **Single Linkage** (*minimum*): $D(A, B) = \min\{d(x, y) : x \in A, y \in B\}$
   - **Complete Linkage** (*maximum*): $D(A, B) = \max\{d(x, y) : x \in A, y \in B\}$
   - **Average Linkage** (*UPGMA*): $D(A, B) = \frac{1}{|A||B|}\sum_{x \in A}\sum_{y \in B} d(x, y)$
   - **Centroid Linkage**: $D(A, B) = d(\text{centroid}(A), \text{centroid}(B))$
   - **Ward's Linkage** (*minimum variance*): $D_{\text{ward}}(A, B) = \frac{|A||B|}{|A|+|B|}\|\text{centroid}(A) - \text{centroid}(B)\|^2$ (meminimalkan peningkatan total *within-cluster variance*).
4. **Pemotongan Dendrogram**: Dilakukan pada jumlah cluster yang sama, yaitu **$k = 3$** dan **$k = 4$**, menggunakan `fcluster(Z, t=k, criterion='maxclust')`.
5. **Metrik Evaluasi**:
   - **Cophenetic Correlation Coefficient** ($r_c$): korelasi antara jarak asli (`pdist`) dan jarak pada dendrogram (`cophenet`).
   - **Silhouette Coefficient**: mengukur kohesi intra-cluster dan separasi antar-cluster (rentang $[-1, 1]$, lebih tinggi lebih baik).
   - **Davies-Bouldin Index (DBI)**: rasio sebaran intra-cluster terhadap jarak antar-centroid (lebih rendah lebih baik).
   - **Ukuran Cluster** dan **Adjusted Rand Index (ARI)**: mengukur kesepakatan partisi antar dua metode linkage.
   - **Monotonicity Check** (`is_monotonic(Z)`): mendeteksi *inversions* (penurunan *merge height*) khususnya pada Centroid linkage.

---

## 5. Hasil & Tabel Perbandingan Linkage

### 5.1. Visualisasi Dendrogram (Figure 2×3) & Evaluasi Ruang Fitur

- **Figure 1 (`2×3` Dendrogram + Ringkasan Metrik)**: ![Dendrogram 2x3](output/fig1_dendrogram_2x3.png)
- **Figure 2 (Evaluasi Silhouette, DBI, Ukuran Cluster Maks)**: ![Evaluasi Linkage](output/fig2_evaluasi_linkage.png)
- **Figure 3 (Adjusted Rand Index Heatmaps)**: ![ARI Heatmaps](output/fig3_ari_heatmaps.png)
- **Figure 4 (Proyeksi PCA 2D pada $k = 4$)**: ![PCA Clusters](output/fig4_pca_clusters_k4.png)

### 5.2. Tabel Perbandingan Evaluasi Tiap Linkage ($k = 3$ dan $k = 4$)

Data lengkap tersimpan di [`output/evaluasi_linkage.csv`](output/evaluasi_linkage.csv):

| Linkage | $k$ | Cophenetic Corr. | Monotonic? | Inversions | Silhouette | Davies-Bouldin | Singletons ($n=1$) | Ukuran Tiap Cluster |
|---|---:|---:|:---:|---:|---:|---:|---:|---|
| **Single** | 3 | 0.5465 | Ya | 0 | 0.3212 | 0.4652 | 2 | `C1:147, C2:1, C3:1` |
| **Single** | 4 | 0.5465 | Ya | 0 | 0.0857 | 0.6023 | 3 | `C1:146, C2:1, C3:1, C4:1` |
| **Complete** | 3 | 0.6411 | Ya | 0 | 0.2976 | 0.9627 | 1 | `C1:102, C2:46, C3:1` |
| **Complete** | 4 | 0.6411 | Ya | 0 | 0.2869 | 0.9496 | 1 | `C1:21, C2:81, C3:46, C4:1` |
| **Average** | 3 | 0.6986 | Ya | 0 | 0.3212 | 0.4652 | 2 | `C1:147, C2:1, C3:1` |
| **Average** | 4 | 0.6986 | Ya | 0 | 0.3022 | 0.8196 | 2 | `C1:91, C2:56, C3:1, C4:1` |
| **Centroid** | 3 | **0.7189** | **Tidak** | **19** | 0.3212 | 0.4652 | 2 | `C1:147, C2:1, C3:1` |
| **Centroid** | 4 | **0.7189** | **Tidak** | **19** | 0.2314 | 0.6720 | 2 | `C1:21, C2:126, C3:1, C4:1` |
| **Ward** | 3 | 0.6302 | Ya | 0 | 0.3101 | 0.9947 | **0** | `C1:40, C2:15, C3:94` |
| **Ward** | 4 | 0.6302 | Ya | 0 | 0.2414 | 1.2237 | **0** | `C1:40, C2:15, C3:18, C4:76` |

### 5.3. Adjusted Rand Index (ARI) Antar Metode

File lengkap: [`output/ari_matrix_k3.csv`](output/ari_matrix_k3.csv) dan [`output/ari_matrix_k4.csv`](output/ari_matrix_k4.csv).

**Matriks ARI pada $k = 3$:**

| | Single | Complete | Average | Centroid | Ward |
|---|---:|---:|---:|---:|---:|
| **Single** | 1.0000 | 0.0494 | 1.0000 | 1.0000 | 0.0221 |
| **Complete** | 0.0494 | 1.0000 | 0.0494 | 0.0494 | **0.5985** |
| **Average** | 1.0000 | 0.0494 | 1.0000 | 1.0000 | 0.0221 |
| **Centroid** | 1.0000 | 0.0494 | 1.0000 | 1.0000 | 0.0221 |
| **Ward** | 0.0221 | **0.5985** | 0.0221 | 0.0221 | 1.0000 |

**Matriks ARI pada $k = 4$:**

| | Single | Complete | Average | Centroid | Ward |
|---|---:|---:|---:|---:|---:|
| **Single** | 1.0000 | 0.0280 | 0.0501 | 0.1261 | 0.0010 |
| **Complete** | 0.0280 | 1.0000 | 0.2984 | 0.3509 | **0.5399** |
| **Average** | 0.0501 | 0.2984 | 1.0000 | 0.0121 | **0.5536** |
| **Centroid** | 0.1261 | 0.3509 | 0.0121 | 1.0000 | 0.1722 |
| **Ward** | 0.0010 | **0.5399** | **0.5536** | 0.1722 | 1.0000 |

### 5.4. Analisis Bentuk/Ukuran Cluster, Non-Monotonicity, dan Sensitivitas Outlier

1. **Efek Chaining pada Single Linkage**:
   - Single linkage menggabungkan 147 dari 149 negara (98.7%) menjadi satu cluster raksasa pada $k = 3$ (`C1: 147`), dan 146 negara (98.0%) pada $k = 4$ (`C1: 146`). Negara dengan profil jauh berbeda (Finlandia hingga Haiti) terhubung lewat rantai tetangga terdekat (*chaining*). Akibatnya, Silhouette jatuh drastis ke `0.0857` pada $k = 4$, dan partisi Single sangat berbeda dari Ward ($\text{ARI} = 0.0221$ pada $k = 3$; $\text{ARI} = 0.0010$ pada $k = 4$).
2. **Kekompakan pada Complete & Ward Linkage**:
   - **Ward** adalah satu-satunya metode dengan **0 singleton** baik pada $k = 3$ (`40, 15, 94`) maupun $k = 4$ (`40, 15, 18, 76`). Dengan meminimalkan peningkatan *within-cluster variance*, Ward membentuk 4 cluster bermakna ([`output/profile_ward_k4.csv`](output/profile_ward_k4.csv)):
     - `C2 (n=15)`: negara paling sejahtera & sangat rendah korupsi (`Ladder = 7.2725`, `Log GDP = 10.9903`, `Corruption = 0.3222`, mencakup Nordik, Eropa Barat, ANZ, dan Singapura).
     - `C4 (n=76)`: kelompok menengah-atas (`Ladder = 5.9567`, `Log GDP = 9.9216`, `Social support = 0.8731`).
     - `C3 (n=18)`: negara berpendapatan cukup baik namun kebebasan rendah dan korupsi tinggi (`Ladder = 4.7771`, `Log GDP = 9.4394`, `Freedom = 0.6797`, `Corruption = 0.8040`, mis. Yunani, Turki, Afrika Selatan, Albania, Maroko).
     - `C1 (n=40)`: kelompok kesejahteraan rendah (`Ladder = 4.4152`, `Log GDP = 7.9149`, `Life expectancy = 56.1733`).
   - **Complete** juga menghasilkan cluster utama yang kompak (`C1: 21`, `C2: 81`, `C3: 46` pada $k = 4$), dengan kesepakatan tertinggi terhadap Ward pada $k = 3$ ($\text{ARI} = 0.5985$) dan tinggi pada $k = 4$ ($\text{ARI} = 0.5399$). Namun Complete tetap memisahkan `Afghanistan` sebagai 1 singleton (`C4: 1`) karena jarak *maximum pairwise*-nya sangat besar terhadap cluster lain.
3. **Non-Monotonicity pada Centroid Linkage**:
   - Fungsi `is_monotonic(Z)` bernilai `False` **hanya pada Centroid linkage**, dengan **19 kali inversi** ([`output/centroid_inversions.csv`](output/centroid_inversions.csv)), di antaranya pada langkah $1 \to 2$ (`0.4053 -> 0.3717`), langkah $103 \to 104$ (`1.4805 -> 1.3115`, $\Delta = -0.1689$), dan bahkan di bagian atas pohon pada langkah $143 \to 144$ (`3.1343 -> 3.0674`). Hal ini terjadi karena setelah dua cluster bergabung, centroid baru dapat bergeser lebih dekat ke cluster ketiga dibanding jarak antar cluster sebelum penggabungan—terlihat jelas pada dendrogram Centroid (Figure 1) sebagai cabang yang turun ke bawah.
4. **Cophenetic Correlation vs Kualitas Partisi (Trade-off Outlier)**:
   - Meskipun **Centroid** ($r_c = 0.7189$) dan **Average** ($r_c = 0.6986$) memiliki *cophenetic correlation* tertinggi, keduanya pada $k = 3$ justru menghasilkan partisi identik dengan Single ($\text{ARI} = 1.0000$, ukuran `147, 1, 1`), karena outlier ekstrem `Afghanistan` ($L_2 = 6.15$) dan `Rwanda` ($L_2 = 4.77$, korupsi sangat rendah $z = -3.14$ namun dukungan sosial rendah $z = -2.29$) terpisah di puncak dendrogram.
   - Nilai Silhouette (`0.3212`) dan DBI (`0.4652`) pada partisi `{147, 1, 1}` tampak tinggi/rendah secara semu karena cluster singleton memiliki sebaran internal nol ($s_i = 0$). Oleh karena itu, metrik internal tidak boleh dibaca tanpa memeriksa distribusi ukuran cluster.

### 5.5. Posisi Cluster Indonesia di Tiap Metode

Data lengkap tersimpan di [`output/indonesia_clusters.csv`](output/indonesia_clusters.csv). Dari 9 negara Asia Tenggara (SEA) pada dataset (`Singapore`, `Thailand`, `Philippines`, `Vietnam`, `Malaysia`, `Indonesia`, `Laos`, `Cambodia`, `Myanmar`):

| Metode | $k$ | Cluster Indonesia | Ukuran Cluster | Rata-rata `Ladder score` Cluster | Negara Asia Tenggara Satu Cluster dengan Indonesia |
|---|---:|---|---:|---:|---|
| **Single** | 3 | `C1` | 147 | 5.5677 | Semua 9 negara SEA (karena *chaining*) |
| **Single** | 4 | `C1` | 146 | 5.5635 | Semua 9 negara SEA (karena *chaining*) |
| **Complete** | 3 | `C2` | 46 | 4.6348 | Thailand, Indonesia, Laos, Cambodia, Myanmar (5 SEA) |
| **Complete** | 4 | `C3` | 46 | 4.6348 | Thailand, Indonesia, Laos, Cambodia, Myanmar (5 SEA) |
| **Average** | 3 | `C1` | 147 | 5.5677 | Semua 9 negara SEA |
| **Average** | 4 | `C2` | 56 | 4.5577 | Indonesia, Laos, Cambodia, Myanmar (4 SEA) |
| **Centroid** | 3 | `C1` | 147 | 5.5677 | Semua 9 negara SEA |
| **Centroid** | 4 | `C2` | 126 | 5.3141 | Thailand, Philippines, Vietnam, Malaysia, Indonesia, Laos, Cambodia, Myanmar (8 SEA; Singapore terpisah di `C1`) |
| **Ward** | 3 | `C3` | 94 | 5.7308 | Thailand, Philippines, Vietnam, Malaysia, Indonesia, Myanmar (6 SEA) |
| **Ward** | 4 | `C4` | 76 | 5.9567 | Thailand, Philippines, Vietnam, Malaysia, Indonesia, Myanmar (6 SEA) |

**Temuan Kunci Posisi Indonesia**:
- `Indonesia` memiliki `Ladder score = 5.3445`, `Logged GDP = 9.3648`, `Social support = 0.8114`, `Healthy life expectancy = 62.2364`, `Freedom = 0.8729`, `Perceptions of corruption = 0.8673`, dan **`Generosity = 0.5416` ($z = +3.71$, peringkat #1 dunia)**.
- Karena nilai `Generosity` yang tinggi dan kemiripan dengan kelompok menengah-bawah pada jarak maksimum/rata-rata, **Complete ($k=3,4$)** dan **Average ($k=4$)** menempatkan Indonesia ke cluster berpenghasilan lebih rendah (`C3`, `n=46`, mean `Ladder = 4.6348` pada Complete; `C2`, `n=56`, mean `Ladder = 4.5577` pada Average) bersama Laos, Kamboja, dan Myanmar.
- Sebaliknya, **Ward ($k=3,4$)** mengelompokkan Indonesia ke dalam cluster menengah-atas (`C4`, `n=76`, mean `Ladder = 5.9567`, mean `Log GDP = 9.9216`) bersama **Thailand, Filipina, Vietnam, Malaysia, dan Myanmar**—sementara **Laos dan Kamboja** masuk cluster bawah (`C1`, `n=40`, mean `Ladder = 4.4152`) dan **Singapura** konsisten masuk cluster teratas (`C2`, `n=15`, mean `Ladder = 7.2725`).

---

## 6. Kesimpulan

1. **Pemilihan metode linkage sangat menentukan struktur cluster pada dataset WHR 2021 ($n = 149$ negara, 7 fitur terstandarisasi Euclidean)**, ditunjukkan oleh rendahnya kesepakatan partisi antar metode tertentu (mis. $\text{ARI} = 0.0010$ antara Single dan Ward pada $k = 4$, serta $\text{ARI} = 0.0121$ antara Average dan Centroid pada $k = 4$).
2. **Single linkage mengalami *chaining* ekstrem**, menggabungkan `147/149` negara (`98.7%`) pada $k = 3$ dan `146/149` negara (`98.0%`) pada $k = 4$ sambil menyisakan 2–3 outlier sebagai singleton (`Rwanda`, `Afghanistan`, `Uzbekistan`), sehingga menghasilkan Silhouette terendah pada $k = 4$ (`0.0857`).
3. **Centroid linkage terbukti non-monotonic**, mengalami **19 kali inversi** pada matriks linkage (`is_monotonic = False`, penurunan terbesar $\Delta = -0.1689$ pada langkah $103 \to 104$). Meskipun memiliki *cophenetic correlation* tertinggi ($r_c = 0.7189$), Centroid pada $k = 3$ masih terjebak memisahkan 2 singleton (`147, 1, 1`, $\text{ARI} = 1.0000$ dengan Single).
4. **Average linkage memiliki *cophenetic correlation* tertinggi kedua ($r_c = 0.6986$)** dan pada $k = 4$ mampu membelah bulk utama menjadi `91` dan `56` negara (Silhouette `0.3022`, $\text{ARI} = 0.5536$ terhadap Ward), namun tetap sensitif terhadap outlier ekstrem dengan menyisakan 2 singleton (`Rwanda` dan `Afghanistan`).
5. **Ward's linkage dan Complete linkage menghasilkan cluster paling kompak untuk segmentasi negara**, dengan kesepakatan tertinggi antar metode ($\text{ARI} = 0.5985$ pada $k = 3$; $\text{ARI} = 0.5399$ pada $k = 4$). **Ward** unggul untuk interpretasi kebijakan/negara karena bebas singleton (**0 singleton**) pada $k = 3$ (`40, 15, 94`; Silhouette `0.3101`) dan $k = 4$ (`40, 15, 18, 76`; Silhouette `0.2414`), sedangkan **Complete** menyisakan 1 singleton (`Afghanistan`) namun mempertahankan Silhouette lebih stabil pada $k = 4$ (`0.2869`, DBI `0.9496`).
6. **Posisi Indonesia bergantung pada trade-off antara kedekatan fitur ekonomi-sosial vs jarak ke outlier `Generosity` ($z = +3.71$, #1 dunia)**: pada **Ward ($k=4$)** Indonesia berada di cluster menengah-atas (`C4`, `n=76`, rata-rata `Ladder = 5.9567`) bersama mayoritas tetangga ASEAN (Thailand, Filipina, Vietnam, Malaysia, Myanmar), sedangkan pada **Complete ($k=4$)** dan **Average ($k=4$)** Indonesia tertarik ke cluster menengah-bawah (`C3`, `n=46`, rata-rata `Ladder = 4.6348` dan `C2`, `n=56`, rata-rata `Ladder = 4.5577`) bersama Laos, Kamboja, dan Myanmar.

---

## Reproducibility

Seluruh analisis dapat dijalankan ulang secara deterministik (`RANDOM_STATE = 42`) menggunakan perintah:

```powershell
cd "c:\Users\13faa\Workspace\ObsidianVaults\Academic\Semester 3\03 Data Science\WHR2021_Hierarchical_Clustering"
.\.venv\Scripts\python.exe analisis_linkage_whr2021.py
```
