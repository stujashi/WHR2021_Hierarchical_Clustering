**TL;DR: keputusan preprocessing proyek WHR 2021 (149 negara)**

**1. Pemilihan fitur (7 dari 20 kolom)**
- Dari 20 kolom ada 2 identitas teks (`Country name`, `Regional indicator`) dan 18 numerik.
- Yang dipakai adalah 7 indikator inti: `Ladder score`, `Logged GDP per capita`, `Social support`, `Healthy life expectancy`, `Freedom to make life choices`, `Generosity`, dan `Perceptions of corruption`.
- 11 kolom dibuang karena tiga masalah:
  - **Ketidakpastian survei** (3 kolom: standard error, upper/lower whisker): bukan karakteristik negara dan menggandakan bobot `Ladder score`.
  - **Konstan** (1 kolom: `Ladder score in Dystopia`, selalu 2.4303): tidak membedakan negara dan menyebabkan pembagian nol saat standarisasi.
  - **Dekomposisi linear dari `Ladder score`** (7 kolom: `Explained by: ...` dan `Dystopia + residual`): terjadi *double counting* dan multikolinearitas sempurna.

**2. Standarisasi: kenapa `StandardScaler` (z-score)**
- Skala fitur sangat timpang (std `Healthy life expectancy` ≈ 6,76 vs `Freedom` ≈ 0,11), jadi tanpa standarisasi satu fitur mendominasi jarak Euclidean.
- Dibanding `MinMaxScaler`: ia sensitif outlier (satu nilai ekstrem memeras mayoritas negara ke rentang sempit), sedangkan z-score menyamakan variansi tiap fitur dan cocok untuk metode Ward.
- Dibanding `Normalizer`: ia menyamakan panjang vektor per baris sehingga level/magnitudo skor negara hilang.
- Dibanding `QuantileTransformer`/`PowerTransformer`: ia mengubah bentuk distribusi dan meratakan outlier, padahal outlier sengaja dipertahankan untuk membandingkan 5 metode *linkage*.

**3. Ambang outlier `|z| > 2.5` (bukan 3)**
- N kecil (149): pada `|z| > 3` hanya ~0,4 negara per fitur yang diharapkan terdeteksi, jadi terlalu ketat.
- `|z| > 3` hanya menangkap 7 dari 15 kasus ekstrem. Yang terlewat termasuk Haiti (jarak multivariat L₂ = 5,03, peringkat #2) dan Burundi (L₂ = 4,71, peringkat #5), serta Gambia, Benin, Algeria, Sweden, New Zealand, dan Norway.
- Clustering memakai jarak di 7 dimensi sekaligus, jadi negara dengan 2,5 < |z| ≤ 3 sudah cukup memengaruhi *linkage*.
- Outlier hanya **ditandai (diagnostik), tidak dihapus**. Hasilnya 15 negara (~10%) yang berpotensi memicu *singleton* atau *chaining*.