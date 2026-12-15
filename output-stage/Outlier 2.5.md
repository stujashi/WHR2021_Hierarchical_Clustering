Ambang **`|z| > 2.5`** dipilih (bukan `|z| > 3`) karena ukuran dataset yang relatif kecil (**N = 149 negara**), sifat **multivariat 7 dimensi**, serta tujuan deteksi yang hanya bersifat **diagnostik** (ditandai, tidak dihapus).

Dampak konkretnya terlihat langsung pada [outliers_zscore.csv](file:///c:/Users/13faa/Workspace/ObsidianVaults/Academic/Semester%203/03%20Data%20Science/WHR2021_Hierarchical_Clustering/output-stage/02_preprocessing_data/outliers_zscore.csv):

### 1. Ukuran Sampel Kecil ($N = 149$)
- Pada distribusi normal, aturan `|z| > 3` hanya menyisakan **~0,27%** data (~1 dari 370 observasi). Untuk $N = 149$, ekspektasinya kurang dari 1 negara per fitur ($149 \times 0{,}0027 \approx 0{,}4$)—sehingga `|z| > 3` **terlalu ketat** untuk sampel tingkat negara.
- Ambang `|z| > 2.5` (~1,24% ekor distribusi, atau di luar ~98,8% rentang tengah) adalah ambang yang umum dipakai pada sampel kecil–menengah ($N \approx 100\text{–}200$) agar penyimpangan ekstrem tetap tertangkap.

### 2. Data Nyata WHR 2021: `|z| > 3` Melewatkan 8 dari 15 Kasus Ekstrem
Jika menggunakan `|z| > 3`, hanya **7 negara** yang terdeteksi (`Afghanistan`, `Rwanda`, `Singapore`, `Finland`, `Denmark`, `Myanmar`, `Indonesia`). **8 negara lain terlewat**, termasuk dua *outlier* paling ekstrem secara keseluruhan berdasarkan jarak multivariat ($L_2$):
- **Haiti** ($L_2 = 5{,}03$, peringkat **#2** paling ekstrem): tidak ada satu pun fitur yang menembus `3` (tertinggi `Generosity` $z = +2{,}91$, `Social support` $z = -2{,}40$, `Ladder score` $z = -1{,}79$, `Freedom` $z = -1{,}76$), tetapi kombinasi semuanya membuat posisinya sangat jauh dari pusat dunia.
- **Burundi** ($L_2 = 4{,}71$, peringkat **#5** paling ekstrem): tertinggi `Social support` $z = -2{,}83$ dan `Logged GDP` $z = -2{,}42$.
- **6 negara lain** dengan deviasi menonjol di $2{,}5 < |z| \le 3$: `Gambia` (`Generosity` $+2{,}93$), `Benin` (`Social support` $-2{,}85$), `Algeria` (`Freedom` $-2{,}76$), `Sweden` (`Corruption` $-2{,}74$), `New Zealand` (`Corruption` $-2{,}72$), dan `Norway` (`Corruption` $-2{,}56$).

### 3. Sifat Multivariat & Tujuan Diagnostik (*Clustering*)
- Karena *clustering* menghitung jarak Euclidean di **7 dimensi sekaligus**, negara dengan $2{,}5 < |z| \le 3$ sudah cukup menyimpang untuk memengaruhi penggabungan *linkage* (seperti terlihat pada kasus Haiti dan Burundi).
- Selain itu, ke-15 *outlier* ini **tidak dibuang** dari dataset—penandaan hanya dipakai untuk memetakan negara mana saja yang berpotensi memicu *singleton* atau *chaining*. Dengan `2.5`, daftar diagnostiknya mencakup ~10% negara paling ekstrem (`15/149`) secara lebih informatif tanpa terlalu restriktif.