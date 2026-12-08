Berikut penjelasan menyeluruh dan mendalam mengenai isi [presentasi_linkage_whr2021.pdf], disusun per tahap analisis beserta rumus, intuisi, angka terverifikasi, dan **glosarium lengkap** di bagian akhir.

---

## 1. Gambaran Umum Presentasi (15 Slide, 3 Pembicara)

Presentasi ini membahas **Pengaruh Metode *Linkage* pada *Agglomerative Hierarchical Clustering*** menggunakan dataset resmi **World Happiness Report (WHR) 2021** (`149` negara × `7` fitur numerik, jarak Euclidean, dipotong pada `k = 3` dan `k = 4`, deterministik dengan `RANDOM_STATE = 42`).

| Pembicara | Slide | Sumber Bahan di `output-stage/` | Fokus Utama |
|---|---:|---|---|
| **Sampul** | 1 | — | Judul, ruang lingkup eksperimen, dan peta alur 3 pembicara |
| **Orang 1** | 2–5 | `01_data_mentah/`, `02_preprocessing_data/` | Pengambilan data resmi, profil 7 indikator, seleksi fitur, `StandardScaler`, dan 15 negara *outlier* |
| **Orang 2** | 6–8 | `03_dendrogram_fig1/` | Cara kerja *Agglomerative Clustering*, 5 metode *linkage*, dan bedah dendrogram 2×3 (`fig1`) |
| **Orang 3** | 9–14 | `04_evaluasi_linkage_fig2/`, `05_pca_dan_indonesia_fig4/` | Evaluasi Silhouette/DBI/ukuran cluster (`fig2`), peta PCA 2D (`fig4`), profil `Ward`, posisi Indonesia, & 5 temuan utama |
| **Penutup** | 15 | — | Peta pembagian fokus sesi Tanya Jawab (Q&A) untuk tiap pembicara |

---

## 2. Penjelasan Mendalam Tahap demi Tahap

### Tahap 1 — Pengambilan & Pemahaman Data Mentah (Slide 2–3 · Orang 1)

#### Slide 2: Sumber & Integritas Data
- **Sumber resmi:** Diunduh langsung dari portal [World Happiness Report 2021](https://worldhappiness.report/ed/2021/) (`WHR21_Data_Figure_2.1.xls`), dibaca via `pandas.read_excel()`, dan diekspor ke [world_happiness_report_2021_raw.csv](file:///c:/Users/13faa/Workspace/ObsidianVaults/Academic/Semester%203/03%20Data%20Science/WHR2021_Hierarchical_Clustering/output-stage/01_data_mentah/world_happiness_report_2021_raw.csv).
- **Profil data:** **149 baris (negara)** × **20 kolom** (`18` numerik `float64`, `2` teks `Country name` dan `Regional indicator`).
- **Kualitas awal:** **0 *missing value*** dan **0 duplikat** (baik baris penuh maupun nama negara), sehingga seluruh 149 negara dapat diproses tanpa imputasi atau penghapusan baris.

#### Slide 3: Makna 7 Indikator Utama & Kontras Negara
Slide ini membandingkan **Top 3** (`Finland #1`, `Denmark #2`, `Switzerland #3`), **Indonesia (`#82`)**, dan **terbawah (`Afghanistan #149`)**:
1. **`Ladder score` (0–10):** Skor evaluasi kebahagiaan hidup nasional (*Cantril Ladder*, Gallup World Poll). Rata-rata global `5.533`; Finlandia `7.842`, Indonesia `5.345` (sedikit di bawah rata-rata global), Afghanistan `2.523`.
2. **`Logged GDP per capita`:** Logaritma natural ($\ln$) PDB per kapita (PPP). Dipakai dalam bentuk log agar ketimpangan ekonomi ekstrem tidak terlalu miring (*skewed*) dan mencerminkan *diminishing returns* (tambahan pendapatan berdampak lebih besar pada negara berpendapatan rendah daripada negara kaya).
3. **`Social support` (0–1):** Proporsi responden yang memiliki kerabat/teman yang bisa diandalkan saat kesulitan (`0.954` Finlandia vs `0.811` Indonesia vs `0.463` Afghanistan).
4. **`Healthy life expectancy` (tahun):** Harapan hidup sehat sejak lahir (`74.40` Swiss vs `62.24` Indonesia vs `52.49` Afghanistan).
5. **`Freedom to make life choices` (0–1):** Persepsi kebebasan menentukan pilihan hidup (`0.873` Indonesia cukup tinggi dibanding rata-rata global, jauh di atas Afghanistan `0.382`).
6. **`Generosity`:** Residual regresi donasi amal terhadap PDB per kapita. **Indonesia menempati peringkat #1 dunia (`+0.542`)**, jauh melampaui negara-negara Nordik (Finlandia `-0.098`).
7. **`Perceptions of corruption` (0–1):** **Arahnya terbalik** — makin tinggi angkanya berarti makin dipersepsikan korup. Finlandia `0.186` (sangat bersih), sedangkan Indonesia `0.867` dan Afghanistan `0.924` (dipersepsikan sangat korup).

---

### Tahap 2 — *Preprocessing* Data (Slide 4–5 · Orang 1)

#### Slide 4: Seleksi Fitur (`20 → 7`) & Standarisasi (`StandardScaler`)
**A. Mengapa 11 kolom dibuang dan hanya 7 fitur numerik yang dipakai?**
- **2 kolom identitas** (`Country name`, `Regional indicator`): disimpan sebagai label & referensi wilayah, **tidak** dimasukkan ke perhitungan jarak.
- **3 kolom ketidakpastian survei** (`Standard error of ladder score`, `upperwhisker`, `lowerwhisker`): hanya menunjukkan interval kepercayaan 95% ($\text{Ladder} \pm 1.96 \times \text{SE}$), bukan karakteristik substantif negara.
- **1 kolom konstan** (`Ladder score in Dystopia = 2.4303` di seluruh 149 baris): memiliki standar deviasi $0$, sehingga tidak membawa informasi pembeda apa pun.
- **7 kolom dekomposisi linear** (6 kolom `Explained by: ...` + `Dystopia + residual`): secara matematis jumlah ketujuh kolom ini persis sama dengan `Ladder score`. Jika ikut dimasukkan bersama `Ladder score`, akan terjadi ***double counting*** dan **multikolinearitas** (memberi bobot berlipat pada `Ladder score` dan komponennya dalam jarak Euclidean).

**B. Mengapa `StandardScaler` wajib dilakukan?**
Setiap fitur diubah menjadi *z-score* dengan rata-rata $\mu = 0$ dan standar deviasi $\sigma = 1$:
$$z_{ij} = \frac{x_{ij} - \mu_j}{\sigma_j}$$
- Sebelum standarisasi, `Healthy life expectancy` memiliki rentang `48.5–77.0` (`std = 6.762`), sedangkan `Freedom` hanya `0.38–0.97` (`std = 0.113`) — selisih standar deviasi hampir **60× lipat**.
- Karena jarak Euclidean mengkuadratkan selisih antar fitur, tanpa standarisasi variansi `Healthy life expectancy` akan mendominasi sekitar $60^2 \approx 3{,}600\times$ dibanding `Freedom`, sehingga *clustering* praktis hanya mengelompokkan negara berdasarkan usia harapan hidup.

#### Slide 5: Identifikasi 15 Negara *Outlier* ($|z| > 2.5$)
Setelah seluruh 7 fitur distandarisasi, sebuah negara ditandai sebagai *outlier* jika memiliki minimal satu fitur dengan $|z| > 2.5$, lalu diurutkan menurut **norma $L_2$** (jarak Euclidean dari titik pusat rata-rata dunia $\mathbf{0}$):
$$\|\mathbf{z}_i\|_2 = \sqrt{\sum_{j=1}^{7} z_{ij}^2}$$
Ditemukan **15 negara *outlier*** ([outliers_zscore.csv](file:///c:/Users/13faa/Workspace/ObsidianVaults/Academic/Semester%203/03%20Data%20Science/WHR2021_Hierarchical_Clustering/output-stage/02_preprocessing_data/outliers_zscore.csv)), dengan 5 sorotan di slide:
- **Afghanistan ($L_2 = 6.15$):** ekstrem negatif di `Freedom` (`z = -3.63`), `Social support` (`-3.08`), `Ladder` (`-2.81`).
- **Haiti ($L_2 = 5.03$):** `Generosity` tinggi (`+2.91`), `Social support` rendah (`-2.40`).
- **Rwanda ($L_2 = 4.77$):** kombinasi unik `Perceptions of corruption` sangat rendah (`-3.14`, sangat bersih) namun `Social support` sangat rendah (`-2.29`).
- **Singapore ($L_2 = 4.71$):** `Perceptions of corruption` paling bersih (`-3.61`) plus GDP & harapan hidup sangat tinggi.
- **Indonesia (#13, $L_2 = 3.88$):** hampir rata-rata di fitur ekonomi-sosial, tetapi ekstrem luar biasa pada **`Generosity` (`z = +3.71`, #1 dunia)**.

> **Keputusan metodologis penting:** Ke-15 *outlier* **sengaja tidak dibuang** agar (1) cakupan 149 negara tetap utuh secara substantif, dan (2) sensitivitas kelima metode *linkage* terhadap *outlier* nyata dapat diuji langsung.

---

### Tahap 3 — Metodologi *Agglomerative Clustering*, 5 *Linkage*, & Dendrogram (Slide 6–8 · Orang 2)

#### Slide 6: Cara Kerja 1 Algoritma dengan 5 Kriteria *Linkage*
Algoritma **Agglomerative Hierarchical Clustering** bekerja secara ***bottom-up***:
1. Mulai dengan **149 cluster** (setiap negara adalah 1 cluster).
2. Hitung matriks jarak berpasangan antar titik menggunakan **Euclidean Distance**:
   $$d(\mathbf{x}, \mathbf{y}) = \sqrt{\sum_{j=1}^{7} (x_j - y_j)^2}$$
   Jarak Euclidean **wajib secara matematis** untuk `Ward` (berbasis *Sum of Squared Errors*) dan `Centroid` (berbasis pusat massa geometris di ruang vektor).
3. Pada setiap langkah (total $149 - 1 = 148$ langkah penggabungan), gabungkan dua cluster $A$ dan $B$ dengan jarak antar-cluster $D(A, B)$ terkecil sesuai aturan **linkage**:

| Metode Linkage | Rumus Jarak Antar-Cluster $D(A, B)$ | Intuisi & Karakteristik |
|---|---|---|
| **Single** (*Minimum*) | $\min_{x \in A,\, y \in B} d(x, y)$ | Hanya melihat 2 titik terdekat; sangat rentan ***chaining effect*** (rantai memanjang) dan sensitif *outlier*. |
| **Complete** (*Maximum*) | $\max_{x \in A,\, y \in B} d(x, y)$ | Melihat 2 titik terjauh; mencegah rantai panjang sehingga cluster lebih kompak & bulat, namun sensitif *outlier* ekstrem. |
| **Average** (*UPGMA*) | $\frac{1}{\|A\|\|B\|} \sum_{x \in A} \sum_{y \in B} d(x, y)$ | Rata-rata semua pasangan jarak; kompromi antara *Single* dan *Complete*. |
| **Centroid** | $\|\boldsymbol{\mu}_A - \boldsymbol{\mu}_B\|_2$ | Jarak antar pusat massa (*centroid*). Setelah $A$ dan $B$ digabung, pusat baru bisa bergeser lebih dekat ke cluster $C$ dibanding jarak gabung sebelumnya → memicu **inversi (*non-monotonic*)**. |
| **Ward** (*Minimum Variance*) | $\sqrt{\frac{2\|A\|\|B\|}{\|A\|+\|B\|}} \|\boldsymbol{\mu}_A - \boldsymbol{\mu}_B\|_2$ *(meminimalkan $\Delta\text{SSE}$)* | Memilih penggabungan dengan kenaikan variansi internal terkecil → cenderung membentuk cluster paling kompak dan ukurannya paling seimbang. |

4. Potong kelima pohon pada jumlah cluster yang sama (**`k = 3`** dan **`k = 4`**) agar perbandingan adil.

#### Slide 7–8: Membaca Dendrogram 2×3 (`fig1`) & 3 Perbedaan Utama
- **Cara baca sumbu:** Sumbu X = 149 negara (*leaves*); Sumbu Y = ***Merge Height*** (jarak saat dua cluster bergabung — makin rendah makin mirip). Garis horizontal putus-putus merah = batas potong `k = 3`, garis biru = batas potong `k = 4` (hitung jumlah garis vertikal yang terpotong).
- **3 temuan visual utama pada dendrogram:**
  1. **`Single` (*Chaining*):** Membentuk "tangga miring" panjang — negara menempel satu per satu ke 1 rantai raksasa, sementara hanya 2–3 *outlier* ekstrem terlepas di puncak (`Cophenetic = 0.5465`, terendah).
  2. **`Centroid` (Inversi / *Non-monotonic*):** Terlihat jelas cabang yang **menurun/melipat ke bawah** pada sub-pohon hijau. Tercatat **19 kali inversi** (`is_monotonic = False`, penurunan terbesar $\Delta = -0.1689$ pada langkah $103 \to 104$).
  3. **`Ward` & `Complete`:** Percabangan vertikal tinggi dan tegas; **`Ward`** membelah data menjadi 4 cabang yang sangat seimbang tanpa *singleton*.
- **Pelajaran kunci Panel 6 (*Cophenetic Correlation*):** `Centroid` punya *Cophenetic Correlation* tertinggi (`0.7189`), diikuti `Average` (`0.6986`), `Complete` (`0.6411`), `Ward` (`0.6302`), dan `Single` (`0.5465`). **Pesan penting:** *Cophenetic* mengukur kesetiaan pohon secara global terhadap matriks jarak asli *sebelum dipotong* — nilai tinggi **tidak menjamin** partisi hasil potongan di $k=3$ atau $k=4$ akan seimbang atau berguna!

---

### Tahap 4 — Evaluasi Kuantitatif & Jebakan *Singleton* (Slide 9–10 · Orang 3)

Slide 9 menampilkan `fig2` (3 grafik batang berdampingan) dan Slide 10 merangkum angka pastinya dari [evaluasi_linkage.csv](file:///c:/Users/13faa/Workspace/ObsidianVaults/Academic/Semester%203/03%20Data%20Science/WHR2021_Hierarchical_Clustering/output-stage/04_evaluasi_linkage_fig2/evaluasi_linkage.csv):

| Linkage | Cophenetic | Silhouette (`k=3` / `k=4`) | DBI (`k=3` / `k=4`) | Singleton (`k=3` / `k=4`) | Distribusi Cluster (`k=4`) |
|---|---:|---:|---:|---:|---|
| **Single** | `0.5465` | `0.321` / **`0.086`** | `0.465` / `0.602` | `2 / 3` | `146, 1, 1, 1` |
| **Complete** | `0.6411` | `0.298` / `0.287` | `0.963` / `0.950` | `1 / 1` | `21, 81, 46, 1` |
| **Average** | `0.6986` | `0.321` / **`0.302`** | `0.465` / `0.820` | `2 / 2` | `91, 56, 1, 1` |
| **Centroid** | **`0.7189`** | `0.321` / `0.231` | `0.465` / `0.672` | `2 / 2` | `21, 126, 1, 1` |
| **Ward** | `0.6302` | `0.310` / `0.241` | `0.995` / `1.224` | **`0 / 0`** | **`40, 15, 18, 76`** |

#### Bedah Mendalam 3 Metrik & "Jebakan *Singleton*"
1. **Silhouette Coefficient** (makin mendekati `+1` makin baik):
   $$s(i) = \frac{b(i) - a(i)}{\max(a(i), b(i))}$$
   di mana $a(i)$ = jarak rata-rata titik $i$ ke anggota clusternya sendiri (*kohesi*) dan $b(i)$ = jarak rata-rata ke cluster terdekat lainnya (*separasi*). Di `k = 4`, `Single` anjlok drastis ke **`0.086`** (cluster tumpang tindih/tidak terpisah), sementara `Average` (`0.302`), `Complete` (`0.287`), dan `Ward` (`0.241`) jauh lebih stabil.
2. **Davies-Bouldin Index (DBI)** (makin rendah/mendekati `0` makin baik):
   $$\text{DBI} = \frac{1}{k} \sum_{i=1}^{k} \max_{j \neq i} \left( \frac{\sigma_i + \sigma_j}{d(c_i, c_j)} \right)$$
   di mana $\sigma_i$ = rata-rata jarak anggota cluster $i$ ke pusatnya (sebaran internal), dan $d(c_i, c_j)$ = jarak antar pusat cluster.
3. **Mengapa `DBI = 0.465` & `Silhouette = 0.321` di `k = 3` disebut "Jebakan *Singleton*"?**
   - Pada `k = 3`, `Single`, `Average`, dan `Centroid` menghasilkan partisi identik **`147, 1, 1`** (hanya mengisolasi **Afghanistan** dan **Rwanda** masing-masing sebagai cluster berisi 1 negara / *singleton*, sementara 147 negara lainnya menumpuk jadi satu!).
   - Untuk *singleton*, sebaran internalnya $\sigma_i = 0$ dan jaraknya ke cluster utama $d(c_i, c_j)$ besar karena mereka *outlier* ekstrem. Akibatnya rasio $(\sigma_i + \sigma_j)/d(c_i, c_j)$ menjadi sangat kecil, sehingga **DBI turun secara semu** seolah-olah clusternya sangat bagus — padahal segmentasi 147 negara tidak terjadi sama sekali!
4. **Keunggulan `Ward` (dan `Complete` sebagai alternatif):**
   - **`Ward`** adalah **satu-satunya metode dengan `0 singleton`** baik di `k = 3` (`40, 15, 94`) maupun `k = 4` (`40, 15, 18, 76`). DBI-nya lebih tinggi (`1.224`) justru karena semua 4 cluster berisi banyak negara (sebaran internal nyata, bukan `0`).
   - **`Complete`** membentuk 3 cluster besar kompak (`21, 81, 46`) dengan Silhouette lebih tinggi (`0.287`) dan DBI lebih rendah (`0.950`), namun masih menyisakan `1 singleton` (`Afghanistan`).

---

### Tahap 5 — Visualisasi PCA 2D, Profil `Ward`, & Posisi Indonesia (Slide 11–13 · Orang 3)

#### Slide 11: Proyeksi PCA 2D pada `k = 4` (`fig4`)
- **Catatan metodologis penting:** Proses *clustering* **tetap dilakukan pada seluruh 7 fitur terstandarisasi**; PCA 2D hanya dipakai untuk memproyeksikan ruang 7-dimensi ke bidang 2D agar bisa dilihat mata.
- **Total variansi yang dijelaskan: `74.3%`** (`PC1 = 55.9%` + `PC2 = 18.4%`).
- **Cara membaca Panel 6 (*PCA Feature Loadings* — "Kompas PCA"):**
  - **Ke kanan (`PC1` positif, `55.9%`):** kesejahteraan ekonomi & sosial makin tinggi (`Ladder score`, `Logged GDP`, `Social support`, `Healthy life expectancy`).
  - **Ke atas (`PC2` positif, `18.4%`):** `Generosity` (hampir tegak lurus ke atas) dan `Freedom` makin tinggi.
  - **Ke kiri-bawah:** `Perceptions of corruption` makin tinggi.
- Karena itu, di peta scatter 2D: **Finlandia & Singapura** berada di kanan-tengah/atas (kaya, bahagia, bersih), **Afghanistan** terlempar jauh di kiri-bawah, sedangkan **Indonesia (`★`)** dan **Rwanda (`◆`)** terdorong tinggi ke bagian atas peta karena nilai ekstrem di sumbu PC2 (`Generosity` untuk Indonesia, `Freedom` tinggi & korupsi rendah untuk Rwanda).

#### Slide 12: Profil Rata-rata 4 Cluster `Ward` (`k = 4`)
Berdasarkan [profile_ward_k4.csv](file:///c:/Users/13faa/Workspace/ObsidianVaults/Academic/Semester%203/03%20Data%20Science/WHR2021_Hierarchical_Clustering/output-stage/05_pca_dan_indonesia_fig4/profile_ward_k4.csv), `Ward` menghasilkan 4 segmen negara yang maknanya sangat jelas dan terpisah:
1. **`C2` — Elite / Sangat Sejahtera & Bersih (`n = 15`, hijau):** `Ladder = 7.273`, `Log GDP = 10.990`, `Freedom = 0.916`, `Corruption = 0.322` (sangat bersih). Contoh: **Finlandia, Denmark, Singapura**.
2. **`C4` — Menengah-Atas (`n = 76`, merah ★):** `Ladder = 5.957`, `Log GDP = 9.922`, `Freedom = 0.830`, namun persepsi korupsi masih cukup tinggi (`0.773`). Mencakup **Indonesia, Thailand, Malaysia, Vietnam, Filipina, Myanmar**.
3. **`C3` — *Freedom* Rendah & Korupsi Tinggi (`n = 18`, kuning):** GDP sebenarnya cukup baik (`9.439`), tetapi `Freedom` paling rendah (`0.680`) dan persepsi korupsi tertinggi (`0.804`), sehingga `Ladder` tertahan di `4.777`. Contoh: **Yunani, Turki, Afrika Selatan, Maroko**.
4. **`C1` — Kesejahteraan Rendah (`n = 40`, biru):** `Ladder = 4.415`, `Log GDP = 7.915`, `Life expectancy = 56.17`. Contoh: **Afghanistan, Rwanda, Laos, Kamboja**.

#### Slide 13: Mengapa Posisi Indonesia Berpindah antar 5 Metode *Linkage* (`k = 4`)?
- **`Ward` (`C4`, `n = 76`, mean `Ladder = 5.957`):** Indonesia bergabung bersama **5 negara ASEAN lain** (*Thailand, Filipina, Vietnam, Malaysia, Myanmar* — total 6 negara SEA); Singapura di `C2` (elite), Laos & Kamboja di `C1` (rendah).
- **`Complete` (`C3`, `n = 46`, mean `Ladder = 4.635`) & `Average` (`C2`, `n = 56`, mean `Ladder = 4.558`):** Indonesia tertarik turun ke kelompok menengah-bawah bersama *Laos, Kamboja, Myanmar* (plus *Thailand* di `Complete`).
- **`Centroid` (`C2`, `n = 126`) & `Single` (`C1`, `n = 146`):** Indonesia larut dalam cluster raksasa bersama 8–9 negara SEA akibat *chaining* / penggabungan timpang.
- **Penyebab matematis pergeseran Indonesia:** Secara ekonomi-sosial (`Ladder = 5.345`, `Log GDP = 9.365`, `Social support = 0.811`), Indonesia berada di level menengah. Namun karena `Generosity` Indonesia sangat ekstrem (`+0.542`, $z = +3.71$, #1 dunia — mirip pola kedermawanan tinggi di Myanmar $z = +3.49$, Gambia $z = +2.93$, Haiti $z = +2.91$ yang mayoritas ber-GDP lebih rendah), jarak *pairwise* terjauh (`Complete`) dan rata-rata (`Average`) menarik Indonesia ke kelompok negara berkembang menengah-bawah. Sebaliknya, `Ward` mempertimbangkan keseimbangan variansi di seluruh 7 fitur secara serentak sehingga menempatkan Indonesia di kelompok menengah-atas bersama mayoritas ASEAN.

---

### Tahap 6 — 5 Temuan Utama & Persiapan Q&A (Slide 14–15)

- **Slide 14 (5 Temuan Utama Berbasis Angka):**
  1. **`Single` gagal karena *chaining*** (`147/149` di `k=3`, `146/149` di `k=4`, Silhouette jatuh ke `0.0857`).
  2. **`Centroid` tidak stabil (*non-monotonic*)** dengan `19` inversi dendrogram, dan meski *Cophenetic* tertinggi (`0.7189`), gagal membelah `k=3` (`147, 1, 1`).
  3. **Evaluasi wajib memeriksa ukuran cluster** — `DBI = 0.465` di `k=3` bersifat semu akibat `2 singleton` (`Afghanistan` & `Rwanda`).
  4. **Posisi Indonesia sensitif terhadap metode *linkage*** akibat *outlier* `Generosity` #1 dunia ($z = +3.71$).
  5. **Rekomendasi terbaik:** **`Ward's Linkage`** (satu-satunya `0 singleton`, segmen paling seimbang & interpretatif), dengan **`Complete`** sebagai alternatif kompak (`Silhouette = 0.2869` di `k=4`).
- **Slide 15 (Sesi Q&A):** Memetakan wilayah pertanyaan untuk masing-masing pembicara (Orang 1: data & preprocessing; Orang 2: Euclidean, 5 linkage, & dendrogram; Orang 3: Silhouette/DBI, singleton, PCA, profil Ward, & posisi Indonesia).

---

## 3. Glosarium Istilah Kunci

| Istilah | Definisi Ringkas | Konteks di Presentasi Ini |
|---|---|---|
| **Agglomerative Hierarchical Clustering** | Algoritma pengelompokan hierarkis *bottom-up*: mulai dari setiap observasi sebagai 1 cluster, lalu menggabungkan pasangan terdekat berulang kali hingga menjadi 1 pohon. | Dimulai dari `149` negara → `148` langkah penggabungan → dipotong pada `k = 3` dan `k = 4`. |
| **Average Linkage (UPGMA)** | Kriteria jarak antar-cluster berdasarkan rata-rata jarak seluruh pasangan titik dari kedua cluster. | *Cophenetic* tertinggi ke-2 (`0.6986`) & Silhouette tertinggi di `k=4` (`0.302`), tapi masih menyisakan `2 singleton`. |
| **Cantril Ladder (`Ladder score`)** | Skala survei evaluasi kualitas hidup `0` (terburuk) hingga `10` (terbaik) dari Gallup World Poll. | Skor kebahagiaan utama: Finlandia `7.842`, Indonesia `5.345`, Afghanistan `2.523`. |
| **Centroid** | Titik pusat (rata-rata vektor seluruh fitur) dari suatu cluster. | Digunakan oleh `Centroid Linkage` (jarak antar pusat) dan `Davies-Bouldin Index`. |
| **Centroid Linkage** | Metode linkage yang mengukur jarak antar dua cluster dari jarak Euclidean kedua centroid-nya. | *Cophenetic* tertinggi (`0.7189`), tetapi **satu-satunya metode *non-monotonic*** (`19` inversi). |
| **Chaining Effect** | Fenomena titik/negara bergabung satu per satu membentuk satu rantai panjang raksasa alih-alih kelompok kompak. | Terjadi ekstrem pada `Single Linkage` (`146/149` negara menumpuk di `C1` pada `k=4`). |
| **Complete Linkage** | Metode linkage berdasarkan jarak **terjauh** (*maximum*) antara dua titik di dua cluster berbeda. | Membentuk cluster kompak (`Silhouette = 0.287` di `k=4`), tetapi masih mengisolasi `Afghanistan` (`1 singleton`). |
| **Cophenetic Correlation ($r_c$)** | Korelasi Pearson antara jarak asli antar pasangan titik dan tinggi penggabungan (*cophenetic distance*) keduanya di dendrogram. | Mengukur kesetiaan pohon terhadap jarak asli (`Centroid 0.7189` tertinggi, `Single 0.5465` terendah); tinggi bukan jaminan partisi seimbang. |
| **Cut-off ($k$)** | Pemotongan dendrogram secara horizontal untuk menghasilkan tepat $k$ cluster. | Diuji seragam pada `k = 3` (garis merah) dan `k = 4` (garis biru). |
| **Davies-Bouldin Index (DBI)** | Metrik evaluasi internal rasio sebaran dalam cluster terhadap jarak antar-centroid; **makin rendah makin baik**. | Rawan tertipu *singleton*: `DBI = 0.465` di `k=3` bersifat semu karena `2 singleton` punya sebaran `0`. |
| **Dendrogram** | Diagram pohon yang memvisualisasikan urutan dan ketinggian (*merge height*) penggabungan cluster. | Ditampilkan pada `fig1` (Slide 7) untuk membandingkan kelima metode linkage secara visual. |
| **Double Counting / Multikolinearitas** | Menghitung informasi yang sama lebih dari sekali karena adanya fitur yang merupakan kombinasi linear fitur lain. | Alasan 6 kolom `Explained by: ...` + `Dystopia + residual` dibuang (jumlahnya = `Ladder score`). |
| **Dystopia (`2.4303`)** | Negara hipotetis acuan di WHR dengan nilai terburuk di seluruh 6 faktor penjelas. | Kolom `Ladder score in Dystopia` dibuang karena konstan `2.4303` (`std = 0`). |
| **Euclidean Distance** | Jarak garis lurus antara dua titik di ruang multidimensi: $\sqrt{\sum (x_j - y_j)^2}$. | Metrik jarak yang digunakan; wajib secara matematis untuk `Ward` dan `Centroid`. |
| **Inversi (*Non-monotonic*)** | Kondisi saat ketinggian penggabungan (*merge height*) pada langkah selanjutnya **lebih kecil** dari langkah sebelumnya, membuat cabang dendrogram melipat ke bawah. | Hanya terjadi pada `Centroid Linkage` (`19` kali inversi; `is_monotonic = False`). |
| **Linkage Method** | Aturan matematis untuk menentukan jarak antara dua cluster (himpunan titik) saat proses penggabungan hierarkis. | Variabel utama eksperimen: `Single`, `Complete`, `Average`, `Centroid`, dan `Ward`. |
| **Logged GDP per capita** | Logaritma natural ($\ln$) dari PDB per kapita berdasarkan *Purchasing Power Parity* (PPP). | Rentang `6.64–11.65` (Indonesia `9.365` $\approx e^{9.365} \approx \$11{,}670$ PPP). |
| **Merge Height** | Nilai sumbu Y pada dendrogram yang menunjukkan jarak penggabungan dua cluster pada langkah tertentu. | Makin rendah *merge height*, makin mirip kedua negara/cluster yang digabungkan. |
| **Norma $L_2$** | Panjang vektor *z-score* suatu negara dari titik pusat dunia $\mathbf{0}$: $\sqrt{\sum z_j^2}$. | Dipakai untuk mengurutkan 15 *outlier* paling ekstrem (tertinggi `Afghanistan = 6.15`; `Indonesia = 3.88`). |
| **Outlier** | Observasi dengan nilai sangat ekstrem dibanding distribusi mayoritas data. | Didefinisikan dengan $|z| > 2.5$ pada minimal 1 fitur (`15` negara); sengaja dipertahankan untuk uji sensitivitas linkage. |
| **PCA (Principal Component Analysis)** | Teknik reduksi dimensi linear yang memproyeksikan data ke sumbu ortogonal baru (`PC1`, `PC2`, ...) yang memaksimalkan variansi. | Hanya untuk visualisasi 2D di `fig4` (`PC1 55.9%` + `PC2 18.4%` = `74.3%` variansi); *clustering* tetap pakai 7 fitur asli. |
| **PCA Feature Loadings** | Vektor kontribusi/arah setiap fitur asli terhadap sumbu komponen utama (`PC1`, `PC2`). | Panel 6 di `fig4` yang berfungsi sebagai "kompas" arah ekonomi-sosial, `Generosity`/`Freedom`, dan korupsi. |
| **Silhouette Coefficient** | Metrik evaluasi internal yang mengukur kombinasi kohesi dan separasi cluster pada rentang `[-1, +1]`; **makin tinggi makin baik**. | Di `k=4`, `Single` anjlok ke `0.086`, sementara `Average` (`0.302`), `Complete` (`0.287`), dan `Ward` (`0.241`) jauh lebih baik. |
| **Single Linkage** | Metode linkage berdasarkan jarak **terdekat** (*minimum*) antara dua titik di dua cluster berbeda. | Gagal membentuk segmentasi negara karena *chaining* ekstrem (`146/149` negara di 1 cluster). |
| **Singleton** | Cluster yang hanya berisi **1 observasi (1 negara)** saja, biasanya akibat *outlier* ekstrem yang terisolasi. | Menjadi jebakan metrik di `Single`/`Average`/`Centroid`; hanya `Ward` yang mencapai `0 singleton`. |
| **StandardScaler (*Z-score*)** | Transformasi fitur agar memiliki rata-rata `0` dan standar deviasi `1`: $z = (x - \mu)/\sigma$. | Wajib agar fitur berskala besar (`Healthy life expectancy`, `std = 6.762`) tidak mendominasi `Freedom` (`std = 0.113`). |
| **Ward's Linkage** | Metode linkage yang menggabungkan pasangan cluster dengan kenaikan total variansi internal ($\Delta\text{SSE}$) terkecil. | Metode paling direkomendasikan di studi ini: `0 singleton`, 4 segmen seimbang (`40, 15, 18, 76`), dan paling interpretatif. |
| **Whisker (`upper`/`lower`)** | Batas atas dan bawah *95% Confidence Interval* dari `Ladder score` ($\text{Ladder} \pm 1.96 \times \text{SE}$). | Dibuang saat seleksi fitur karena hanya merepresentasikan ketidakpastian sampling survei. |
