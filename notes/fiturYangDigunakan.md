Analyzed analisis_linkage_whr2021.py:L45-125

Pada skrip [analisis_linkage_whr2021.py](file:///c:/Users/13faa/Workspace/ObsidianVaults/Academic/Semester%203/03%20Data%20Science/WHR2021_Hierarchical_Clustering/analisis_linkage_whr2021.py#L52-L125), dari total **20 kolom** data mentah, hanya **7 fitur numerik** yang masuk ke proses *clustering*, ditambah **2 kolom identitas/referensi** dan **4 tahap preprocessing**:

---

### 1. Kolom yang Digunakan vs Dikeluarkan

- **7 Fitur Numerik untuk *Clustering* (`FEATURES`)**:
  1. `Ladder score`
  2. `Logged GDP per capita`
  3. `Social support`
  4. `Healthy life expectancy`
  5. `Freedom to make life choices`
  6. `Generosity`
  7. `Perceptions of corruption`

- **2 Kolom Identitas (tidak dihitung dalam jarak Euclidean, hanya sebagai label)**:
  - `Country name` (unit analisis: `149` negara)
  - `Regional indicator` (hanya referensi wilayah, mis. melacak negara *Southeast Asia*)

- **11 Kolom Numerik yang Dikeluarkan**:
  - `Standard error of ladder score`, `upperwhisker`, `lowerwhisker` $\to$ ukuran ketidakpastian survei, bukan indikator negara.
  - `Ladder score in Dystopia` $\to$ bernilai konstan `2.4303` di seluruh `149` baris (tidak punya variasi).
  - 6 kolom `Explained by: ...` + `Dystopia + residual` $\to$ pecahan linear dari `Ladder score` (mencegah *double counting* / multikolinearitas).

---

### 2. Tahapan Preprocessing yang Dijalankan (`preprocess_data`)

1. **Cek *Missing Value* & Duplikat**:
   - Hasil: `0` *missing value*, `0` baris duplikat penuh, dan `0` duplikat `Country name` $\to$ tidak ada baris yang perlu dihapus atau diimputasi.
2. **Seleksi Fitur (*Feature Selection*)**:
   - Mengambil matriks `149 × 7` dari 7 fitur numerik di atas.
3. **Standarisasi (`StandardScaler`)**:
   - Menyamakan skala seluruh 7 fitur menjadi *z-score* ($\mu = 0, \sigma = 1$).
   - Wajib dilakukan karena rentang aslinya sangat timpang (mis. `Healthy life expectancy` `48.48–76.95` dengan `std = 6.7621` vs `Freedom to make life choices` `0.3817–0.9701` dengan `std = 0.1133`), sehingga jarak Euclidean tidak didominasi satu fitur saja.
   - Hasil tersimpan di [whr2021_scaled.csv](file:///c:/Users/13faa/Workspace/ObsidianVaults/Academic/Semester%203/03%20Data%20Science/WHR2021_Hierarchical_Clustering/output/whr2021_scaled.csv).
4. **Identifikasi *Outlier* (`|z| > 2.5`) — Ditandai, Tidak Dihapus**:
   - Menandai **15 negara** yang memiliki $|z| > 2.5$ pada minimal satu fitur ([outliers_zscore.csv](file:///c:/Users/13faa/Workspace/ObsidianVaults/Academic/Semester%203/03%20Data%20Science/WHR2021_Hierarchical_Clustering/output/outliers_zscore.csv)), misalnya `Afghanistan`, `Rwanda`, `Singapore`, dan `Indonesia` (`Generosity` $z = +3.71$).
   - **Sengaja tidak dibuang** agar seluruh `149` negara tetap dianalisis dan sensitivitas tiap metode *linkage* (`single`, `complete`, `average`, `centroid`, `ward`) terhadap *outlier* bisa dibandingkan secara langsung.