Ran verify whisker CI formula and Dystopia+residual decomposition

### 1. `upperwhisker` dan `lowerwhisker` (Interval Kepercayaan 95%)

Keduanya adalah **batas atas dan batas bawah *95% Confidence Interval* (CI)** dari estimasi `Ladder score` hasil survei Gallup World Poll (dinamakan *whisker* karena pada grafik batang World Happiness Report digambar sebagai garis "kumis" *error bar* di ujung batang).

Pada dataset kita ([world_happiness_report_2021_raw.csv](file:///c:/Users/13faa/Workspace/ObsidianVaults/Academic/Semester%203/03%20Data%20Science/WHR2021_Hierarchical_Clustering/output/world_happiness_report_2021_raw.csv)), hubungannya tepat eksak (`max diff = 0.0`) dengan `Standard error of ladder score` ($\text{SE}$):

$$\text{upperwhisker} = \text{Ladder score} + 1.96 \times \text{SE}$$
$$\text{lowerwhisker} = \text{Ladder score} - 1.96 \times \text{SE}$$

- **Contoh Indonesia**: `Ladder score = 5.3445`, `SE = 0.0558`, sehingga `lowerwhisker = 5.2351` dan `upperwhisker = 5.4539` (rentang perkiraan skor populasi sebenarnya dengan tingkat keyakinan 95%).

---

### 2. `Dystopia + residual`

Kolom ini berasal dari dekomposisi model regresi pada World Happiness Report untuk menjelaskan dari mana angka `Ladder score` berasal:

$$\text{Ladder score} = \sum_{i=1}^{6} (\text{Explained by}_i) + (\text{Dystopia} + \text{residual})$$

*(Terverifikasi pada seluruh 149 baris dengan selisih maks hanya `0.00005`.)*

Artinya ada dua bagian yang digabung di kolom ini:

1. **Dystopia (`Ladder score in Dystopia = 2.4303`)**:
   Nilai acuan (*benchmark*) dari **negara hipotetis paling menyedihkan di dunia** yang seluruh 6 faktornya (`GDP`, `Social support`, `Life expectancy`, `Freedom`, `Generosity`, `Corruption`) berada di titik terburuk di dataset (`Explained by` = `0`). Skor dasar negara hipotetis tersebut adalah `2.4303` pada seluruh 149 baris. Jadi keenam kolom `Explained by: ...` menunjukkan seberapa besar kontribusi di atas kondisi *Dystopia*.
2. **Residual**:
   **Selisih/sisa yang tidak tertangkap oleh 6 faktor utama** (misalnya budaya, stabilitas politik, faktor lokal, atau *noise* survei):
   $$\text{residual} = (\text{Dystopia} + \text{residual}) - 2.4303$$
   - **Finland**: `Dystopia + residual = 3.2534` $\to$ `residual = +0.8231` (warga Finlandia lebih bahagia `+0.82` poin daripada yang diprediksi oleh 6 faktor saja).
   - **Indonesia**: `Dystopia + residual = 1.9870` $\to$ `residual = -0.4434` (skor aktual Indonesia `0.44` poin lebih rendah dari prediksi murni 6 faktor + *Dystopia*).

---

### Mengapa Keduanya Dikeluarkan Saat Preprocessing Clustering?

- `upperwhisker` & `lowerwhisker` hanya pengulangan dari `Ladder score` $\pm$ ketidakpastian sampling (`SE`), bukan karakteristik sosial-ekonomi negara.
- `Dystopia + residual` dan 6 kolom `Explained by: ...` adalah **pecahan linear** yang jika dijumlahkan menghasilkan `Ladder score` — memasukkannya bersamaan dengan `Ladder score` akan menyebabkan penghitungan ganda (*double counting*) dan multikolinearitas.