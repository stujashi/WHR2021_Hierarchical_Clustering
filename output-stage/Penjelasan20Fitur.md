Dari total **20 kolom** pada dataset *World Happiness Report 2021* (149 negara), terdapat **2 kolom identitas teks** dan **18 kolom numerik**. Dari 18 kolom numerik inilah **7 fitur digunakan** untuk *clustering* dan **11 kolom dikeluarkan** (lihat [fiturYangDigunakan.md](file:///c:/Users/13faa/Workspace/ObsidianVaults/Academic/Semester%203/03%20Data%20Science/WHR2021_Hierarchical_Clustering/notes/fiturYangDigunakan.md) dan [analysis_engine.py](file:///c:/Users/13faa/Workspace/ObsidianVaults/Academic/Semester%203/03%20Data%20Science/WHR2021_Hierarchical_Clustering/web_presentasi/analysis_engine.py#L58-L126)).

---

### A. 7 Fitur Numerik yang Digunakan (`FEATURES`)

Ketujuh fitur ini dipilih karena merupakan **indikator substantif inti** yang langsung mengukur kesejahteraan dan kondisi sosial-ekonomi tiap negara secara independen tanpa pengulangan (*non-redundant*):

| No | Fitur | Makna / Pengukuran | Rentang (Min – Max) | Alasan Digunakan |
|---|---|---|---|---|
| 1 | `Ladder score` | Skor kebahagiaan utama (*Cantril Ladder*, skala 0–10 dari Gallup World Poll). | 2.52 – 7.84 (std 1.07) | Menjadi ukuran keseluruhan evaluasi hidup warga suatu negara. |
| 2 | `Logged GDP per capita` | Logaritma natural PDB per kapita berbasis paritas daya beli (PPP). | 6.64 – 11.65 (std 1.16) | Mewakili tingkat kemakmuran ekonomi suatu negara. |
| 3 | `Social support` | Rata-rata nasional proporsi warga yang punya kerabat/teman untuk diandalkan saat kesulitan (0–1). | 0.46 – 0.98 (std 0.11) | Menggambarkan kekuatan jaring pengaman sosial masyarakat. |
| 4 | `Healthy life expectancy` | Angka harapan hidup sehat saat lahir dalam satuan tahun (data WHO). | 48.48 – 76.95 (std 6.76) | Mengukur kualitas kesehatan publik dan akses layanan medis. |
| 5 | `Freedom to make life choices` | Proporsi warga yang puas dengan kebebasan menentukan pilihan hidupnya (0–1). | 0.38 – 0.97 (std 0.11) | Mencerminkan kebebasan individu dan otonomi sosial-politik. |
| 6 | `Generosity` | Residual regresi rata-rata donasi amal terhadap `Logged GDP per capita` (bisa negatif/positif). | −0.29 – +0.54 (std 0.15) | Menangkap budaya kedermawanan yang unik (mis. Indonesia #1 dunia di +0.5416). |
| 7 | `Perceptions of corruption` | Rata-rata persepsi warga bahwa korupsi meluas di pemerintahan dan bisnis (0–1; makin tinggi makin buruk). | 0.08 – 0.94 (std 0.18) | Mengukur kepercayaan publik terhadap institusi dan tata kelola negara. |

> **Catatan skala:** Karena rentang dan standar deviasinya sangat timpang (mis. `Healthy life expectancy` std = `6.7621` vs `Freedom` std = `0.1133`, lihat [raw_describe.csv](file:///c:/Users/13faa/Workspace/ObsidianVaults/Academic/Semester%203/03%20Data%20Science/WHR2021_Hierarchical_Clustering/output-stage/01_data_mentah/raw_describe.csv)), ketujuh fitur wajib distandarisasi dengan `StandardScaler` ($\mu = 0, \sigma = 1$) agar perhitungan jarak Euclidean tidak didominasi satu fitur saja.

---

### B. 11 Kolom Numerik yang Tidak Digunakan (`EXCLUDED_COLUMNS`)

Ke-11 kolom ini dibuang karena termasuk dalam **3 kategori bermasalah** jika dimasukkan ke perhitungan jarak Euclidean:

#### 1. Ketidakpastian Survei / Statistik Sampling (3 kolom)
1. `Standard error of ladder score` — galat baku (*standard error*) dari estimasi survei `Ladder score`.
2. `upperwhisker` — batas atas interval kepercayaan 95% dari `Ladder score`.
3. `lowerwhisker` — batas bawah interval kepercayaan 95% dari `Ladder score`.

- **Alasan dibuang:** Bukan karakteristik substantif negara, melainkan ukuran *margin of error* survei (dipengaruhi ukuran sampel). Selain itu, `upperwhisker` dan `lowerwhisker` berkorelasi hampir sempurna dengan `Ladder score`, sehingga jika dimasukkan akan menggandakan bobot `Ladder score` hingga 3× lipat.

#### 2. Nilai Konstan / Tanpa Variasi (1 kolom)
4. `Ladder score in Dystopia` — skor negara hipotetis terburuk (*Dystopia*) yang dijadikan *baseline* laporan WHR.

- **Alasan dibuang:** Nilainya **konstan `2.4303`** pada seluruh 149 negara (`std = 0.0`, `min = max = 2.4303`). Fitur tanpa variasi tidak punya daya pembeda antarnegara (kontribusinya terhadap jarak Euclidean = 0) dan justru menghasilkan pembagian nol (`0/0`) saat standarisasi.

#### 3. Dekomposisi Linear dari `Ladder score` (7 kolom)
5. `Explained by: Log GDP per capita`
6. `Explained by: Social support`
7. `Explained by: Healthy life expectancy`
8. `Explained by: Freedom to make life choices`
9. `Explained by: Generosity`
10. `Explained by: Perceptions of corruption`
11. `Dystopia + residual`

- **Alasan dibuang:** Keenam kolom `Explained by: ...` hanyalah hasil perkalian linear dari 6 indikator inti terhadap koefisien regresi WHR (untuk menggambar *stacked bar chart* di laporan resmi), sedangkan `Dystopia + residual` adalah sisa selisihnya sehingga total ketujuh kolom ini **persis sama dengan `Ladder score`**:
  $$\text{Ladder score} = \sum \text{Explained by}_i + (\text{Dystopia} + \text{residual})$$
  Jika dimasukkan bersama 7 fitur inti, akan terjadi ***double counting*** (setiap indikator dihitung dua kali) dan **multikolinearitas sempurna**, yang mendistorsi ruang jarak Euclidean serta hasil *clustering*.

---

### C. Melengkapi Total 20 Kolom: 2 Kolom Identitas (`ID_COLUMNS`)
- `Country name` dan `Regional indicator` bertipe teks (*non-numeric*). Keduanya tidak ikut dalam perhitungan jarak Euclidean, melainkan hanya disimpan sebagai **label identitas unit analisis** (149 negara) dan **referensi wilayah** (misalnya untuk melacak posisi Indonesia bersama negara-negara *Southeast Asia*).