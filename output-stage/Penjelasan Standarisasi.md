Dalam *data science* (`scikit-learn`), **`StandardScaler` ($\mu = 0, \sigma = 1$) sebenarnya adalah metode standarisasi standar (*Z-score standardization*)**, dengan rumus $z = (x - \mu)/\sigma$.

Jika yang Anda maksud sebagai "normalisasi / standarisasi normal" adalah **`MinMaxScaler`** (mengubah rentang ke `[0, 1]`), **`Normalizer`**, atau **transformasi distribusi Gaussian**, berikut alasan mengapa `StandardScaler` dipilih pada dataset WHR 2021 ini:

### 1. Dibanding `MinMaxScaler` (skala `[0, 1]`)
`MinMaxScaler` sangat sensitif terhadap *outlier* karena memakai nilai minimum dan maksimum mutlak sebagai batas `0` dan `1`:
- Di dataset WHR 2021 terdapat **15 negara *outlier*** ([outliers_zscore.csv](file:///c:/Users/13faa/Workspace/ObsidianVaults/Academic/Semester%203/03%20Data%20Science/WHR2021_Hierarchical_Clustering/output-stage/02_preprocessing_data/outliers_zscore.csv)). Misalnya pada [raw_describe.csv](file:///c:/Users/13faa/Workspace/ObsidianVaults/Academic/Semester%203/03%20Data%20Science/WHR2021_Hierarchical_Clustering/output-stage/01_data_mentah/raw_describe.csv):
  - `Generosity`: kuartil tengah (25%–75%) hanya berada di `-0.13` s.d. `+0.08`, tetapi nilai maksimumnya melonjak hingga `+0.5416` (Indonesia, $z = +3.71$).
  - `Perceptions of corruption`: mayoritas negara (25%–75%) berada di `0.67`–`0.84`, tetapi nilai minimumnya turun drastis ke `0.082` (Singapura, $z = -3.61$).
- Jika memakai `MinMaxScaler`, satu *outlier* ekstrem akan menarik rentang `[0, 1]` dan **memeras mayoritas negara lain ke interval yang sempit**, sehingga jarak antarnegara normal menjadi terlalu kecil dibanding fitur lain yang menyebar merata.
- Sebaliknya, `StandardScaler` menyamakan **variansi setiap fitur menjadi tepat 1** ($\sigma^2 = 1$). Ini sangat penting karena proyek ini memakai **jarak Euclidean** dan metode **Ward** (yang berbasis *within-cluster variance* / SSE), sehingga ketujuh fitur berkontribusi secara adil.
- Selain itu, hasil `StandardScaler` langsung menunjukkan posisi relatif terhadap rata-rata dunia (`0`) dalam satuan simpangan baku ($\sigma$), yang memudahkan deteksi 15 *outlier* dengan ambang $|z| > 2.5$.

### 2. Dibanding `Normalizer` (normalisasi vektor per baris, $L_2 = 1$)
- `Normalizer` menyamakan panjang vektor tiap negara, bukan skala antarfitur. Akibatnya, negara yang tinggi di semua indikator dan negara yang rendah di semua indikator dengan proporsi serupa bisa dianggap mirip—padahal dalam *clustering* kesejahteraan, **level/magnitudo** skor negara tetap harus dibedakan.

### 3. Dibanding Transformasi Distribusi Normal (mis. `QuantileTransformer` / `PowerTransformer`)
- Transformasi non-linear seperti itu mengubah bentuk distribusi asli (misalnya meratakan jarak negara ekstrem agar menyerupai kurva lonceng).
- Dalam proyek ini, jarak relatif dan keberadaan 15 *outlier* sengaja dipertahankan (tidak dihapus maupun diratakan) agar perbedaan perilaku **5 metode *linkage*** (Single, Complete, Average, Centroid, Ward) terlihat jelas saat menghadapi data nyata WHR 2021.