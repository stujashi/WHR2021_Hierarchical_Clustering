Ran check correlation and examples of Logged GDP vs Ladder score
Ran print exact values for sample countries

### 1. Apa itu `Logged GDP per capita`?

`Logged GDP per capita` adalah **logaritma natural ($\ln$)** dari Produk Domestik Bruto (PDB) per kapita suatu negara (dalam satuan *Purchasing Power Parity* / PPP). Pada dataset kita ([world_happiness_report_2021_raw.csv](file:///c:/Users/13faa/Workspace/ObsidianVaults/Academic/Semester%203/03%20Data%20Science/WHR2021_Hierarchical_Clustering/output/world_happiness_report_2021_raw.csv)), nilainya berada di rentang **`6.6353` sampai `11.6466`** (rata-rata `9.4322`):

- Contoh **Indonesia**: `Logged GDP per capita = 9.3648` (setara $\approx e^{9.3648} \approx 11{,}670$ dolar PPP per kapita).

**Mengapa pakai logaritma ($\ln$), bukan GDP mentah?**
1. **Mengurangi kemiringan data (*skewness*)**: GDP mentah antar negara sangat timpang, sedangkan $\ln(\text{GDP})$ membuat jaraknya lebih seimbang.
2. **Efek hasil yang menurun (*diminishing returns*)**: kenaikan pendapatan 2× lipat (mis. dari \$2.000 ke \$4.000) memberi tambahan kebahagiaan yang jauh lebih besar dibanding kenaikan nominal yang sama pada negara yang sudah kaya (mis. \$50.000 ke \$52.000).

---

### 2. Apa itu `Ladder score`?

*(Catatan: penulisan "leader score" yang dimaksud di dataset adalah **`Ladder score`**).*

`Ladder score` adalah **skor kebahagiaan / evaluasi hidup nasional** (berdasarkan pertanyaan *Cantril Ladder* pada Gallup World Poll, skala `0`–`10`). Pada dataset WHR 2021, nilainya berkisar dari **`2.5229`** (Afghanistan) hingga **`7.8421`** (Finland), dengan **Indonesia** di **`5.3445`**.

---

### 3. Apa Hubungan Keduanya di Dataset WHR 2021?

1. **Korelasi positif yang kuat**:
   Pada 149 negara di dataset ini, korelasi antara `Logged GDP per capita` dan `Ladder score` mencapai **Pearson $r = 0.7897$** (Spearman $\rho = 0.8093$). Artinya, secara umum negara dengan ekonomi per kapita lebih tinggi cenderung memiliki tingkat kebahagiaan lebih tinggi.
2. **Salah satu dari 6 faktor penjelas utama**:
   Di laporan WHR, `Logged GDP per capita` adalah komponen ekonomi yang menyumbang langsung terhadap estimasi `Ladder score` (tercatat pada kolom `Explained by: Log GDP per capita`), misalnya:
   - **Afghanistan**: `Logged GDP = 7.6947` $\to$ menyumbang `0.3701` poin (`Ladder = 2.5229`)
   - **Indonesia**: `Logged GDP = 9.3648` $\to$ menyumbang `0.9536` poin (`Ladder = 5.3445`)
   - **Finland**: `Logged GDP = 10.7752` $\to$ menyumbang `1.4464` poin (`Ladder = 7.8421`)
3. **Berhubungan kuat, tetapi bukan satu-satunya penentu**:
   Kekayaan ekonomi tidak otomatis menentukan peringkat kebahagiaan secara mutlak. Contohnya di dataset kita: **Singapore** (`Logged GDP = 11.4880`) dan **Luxembourg** (`11.6466`) memiliki `Logged GDP per capita` lebih tinggi dari **Finland** (`10.7752`), namun `Ladder score` Singapore (`6.3765`) dan Luxembourg (`7.3244`) masih di bawah Finland (`7.8421`) karena pengaruh faktor non-ekonomi (`Social support`, `Freedom`, `Generosity`, dan *residual*).

Inilah sebabnya pada grafik *PCA loadings* ([fig4_pca_clusters_k4.png](file:///c:/Users/13faa/Workspace/ObsidianVaults/Academic/Semester%203/03%20Data%20Science/WHR2021_Hierarchical_Clustering/output/fig4_pca_clusters_k4.png)) panah `Log GDP` dan `Ladder score` mengarah ke sisi yang sama (positif searah pada PC1), tetapi tetap terpisah secara dimensi dari `Generosity` dan `Perceptions of corruption`.