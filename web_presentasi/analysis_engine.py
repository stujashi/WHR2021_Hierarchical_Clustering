"""
Mesin komputasi nyata (pandas, NumPy, SciPy, scikit-learn) untuk aplikasi
presentasi interaktif Pengaruh Metode Linkage pada Agglomerative Hierarchical
Clustering (Dataset World Happiness Report 2021).

Seluruh angka dihasilkan langsung dari dataset asli:
../output-stage/01_data_mentah/world_happiness_report_2021_raw.csv
dengan RANDOM_STATE = 42, konsisten dengan analisis_linkage_whr2021.py.
"""

from __future__ import annotations

import inspect
import io
import time
from pathlib import Path
from typing import Any
from urllib.parse import quote

import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import (
    cophenet,
    dendrogram,
    fcluster,
    is_monotonic,
    linkage,
)
from scipy.spatial.distance import pdist
from sklearn.decomposition import PCA
from sklearn.metrics import davies_bouldin_score, silhouette_score
from sklearn.preprocessing import MinMaxScaler, StandardScaler

RANDOM_STATE = 42
np.random.seed(RANDOM_STATE)

BASE_DIR = Path(__file__).resolve().parent
REPO_ROOT = BASE_DIR.parent
DATA_CANDIDATE_PATHS = [
    REPO_ROOT / "output-stage" / "01_data_mentah" / "world_happiness_report_2021_raw.csv",
    REPO_ROOT / "output" / "world_happiness_report_2021_raw.csv",
    REPO_ROOT / "WHR21_Data_Figure_2.1.xls",
]
DATA_CSV_PATH = DATA_CANDIDATE_PATHS[0]


def resolve_dataset_path(preferred: Path | None = None) -> Path:
    """Cari file dataset WHR 2021 dari lokasi utama atau fallback di repository."""
    candidates = [preferred, *DATA_CANDIDATE_PATHS] if preferred else DATA_CANDIDATE_PATHS
    for path in candidates:
        if path is not None and path.exists():
            return path
    searched = ", ".join(str(p) for p in candidates if p is not None)
    raise FileNotFoundError(
        f"Dataset WHR 2021 tidak ditemukan. Lokasi yang diperiksa: {searched}"
    )

FEATURES = [
    "Ladder score",
    "Logged GDP per capita",
    "Social support",
    "Healthy life expectancy",
    "Freedom to make life choices",
    "Generosity",
    "Perceptions of corruption",
]

ID_COLUMNS = ["Country name", "Regional indicator"]

EXCLUDED_COLUMNS = [
    {
        "name": "Standard error of ladder score",
        "category": "Ketidakpastian survei",
        "reason": "Ukuran ketidakpastian survei (standard error), bukan indikator substantif negara.",
    },
    {
        "name": "upperwhisker",
        "category": "Ketidakpastian survei",
        "reason": "Batas atas interval kepercayaan Ladder score.",
    },
    {
        "name": "lowerwhisker",
        "category": "Ketidakpastian survei",
        "reason": "Batas bawah interval kepercayaan Ladder score.",
    },
    {
        "name": "Ladder score in Dystopia",
        "category": "Konstan (tanpa variasi)",
        "reason": "Bernilai konstan 2.4303 di seluruh 149 negara (std = 0).",
    },
    {
        "name": "Explained by: Log GDP per capita",
        "category": "Dekomposisi linear",
        "reason": "Pecahan linear Ladder score; dibuang untuk mencegah double counting & multikolinearitas.",
    },
    {
        "name": "Explained by: Social support",
        "category": "Dekomposisi linear",
        "reason": "Pecahan linear Ladder score; dibuang untuk mencegah double counting & multikolinearitas.",
    },
    {
        "name": "Explained by: Healthy life expectancy",
        "category": "Dekomposisi linear",
        "reason": "Pecahan linear Ladder score; dibuang untuk mencegah double counting & multikolinearitas.",
    },
    {
        "name": "Explained by: Freedom to make life choices",
        "category": "Dekomposisi linear",
        "reason": "Pecahan linear Ladder score; dibuang untuk mencegah double counting & multikolinearitas.",
    },
    {
        "name": "Explained by: Generosity",
        "category": "Dekomposisi linear",
        "reason": "Pecahan linear Ladder score; dibuang untuk mencegah double counting & multikolinearitas.",
    },
    {
        "name": "Explained by: Perceptions of corruption",
        "category": "Dekomposisi linear",
        "reason": "Pecahan linear Ladder score; dibuang untuk mencegah double counting & multikolinearitas.",
    },
    {
        "name": "Dystopia + residual",
        "category": "Dekomposisi linear",
        "reason": "Komponen residual dari dekomposisi linear Ladder score.",
    },
]

WHR_2021_CH2_URL = "https://www.worldhappiness.report/ed/2021/happiness-trust-and-deaths-under-covid-19/"
WHR_2022_CH2_URL = "https://www.worldhappiness.report/ed/2022/happiness-benevolence-and-trust-during-covid-19-and-beyond/"
WHR_FAQ_URL = "https://www.worldhappiness.report/faq/"


def _whr_text_url(base_url: str, text_start: str, text_end: str, anchor: str = "") -> str:
    """Bangun URL dengan Scroll-To-Text Fragment (#:~:text=start,end) + fallback anchor."""
    enc_start = quote(text_start, safe="").replace("-", "%2D")
    enc_end = quote(text_end, safe="").replace("-", "%2D")
    return f"{base_url}#{anchor}:~:text={enc_start},{enc_end}"


FEATURE_WHR_LINKS: dict[str, dict[str, str]] = {
    # 7 fitur numerik terpilih
    "Ladder score": {
        "url": _whr_text_url(
            WHR_2021_CH2_URL,
            "The Gallup World Poll",
            "referred to as the Cantril ladder",
        ),
        "source": "WHR 2021 Bab 2 — Technical Box 1 (Cantril Ladder)",
    },
    "Logged GDP per capita": {
        "url": _whr_text_url(
            WHR_2022_CH2_URL,
            "GDP per capita is in terms of Purchasing Power Parity",
            "World Development Indicators",
        ),
        "source": "WHR Technical Box 2 — Definisi GDP per capita",
    },
    "Social support": {
        "url": _whr_text_url(
            WHR_2022_CH2_URL,
            "Social support is the national average",
            "whenever you need them",
        ),
        "source": "WHR Technical Box 2 — Definisi Social support",
    },
    "Healthy life expectancy": {
        "url": _whr_text_url(
            WHR_2022_CH2_URL,
            "The time series for healthy life expectancy at birth",
            "Global Health Observatory data repository",
        ),
        "source": "WHR Technical Box 2 — Definisi Healthy life expectancy",
    },
    "Freedom to make life choices": {
        "url": _whr_text_url(
            WHR_2022_CH2_URL,
            "Freedom to make life choices is the national average",
            "do with your life",
        ),
        "source": "WHR Technical Box 2 — Definisi Freedom to make life choices",
    },
    "Generosity": {
        "url": _whr_text_url(
            WHR_2022_CH2_URL,
            "Generosity is the residual of regressing",
            "on log GDP per capita",
        ),
        "source": "WHR Technical Box 2 — Definisi Generosity",
    },
    "Perceptions of corruption": {
        "url": _whr_text_url(
            WHR_2022_CH2_URL,
            "Perceptions of corruption are the average of binary answers",
            "businesses in this country or not",
        ),
        "source": "WHR Technical Box 2 — Definisi Perceptions of corruption",
    },
    # 2 kolom label
    "Country name": {
        "url": _whr_text_url(
            WHR_2021_CH2_URL,
            "The figure covers 149 countries",
            "averaging period",
        ),
        "source": "WHR 2021 Bab 2 — Cakupan 149 Negara (Figure 2.1)",
    },
    "Regional indicator": {
        "url": _whr_text_url(
            WHR_2021_CH2_URL,
            "The results in Table 2.2 reveal a considerable variety",
            "global and regional trends comprising differing national experiences",
        ),
        "source": "WHR 2021 Bab 2 — Tren Global & Regional",
    },
    # 11 kolom numerik dikeluarkan
    "Standard error of ladder score": {
        "url": _whr_text_url(
            WHR_2021_CH2_URL,
            "Whiskers indicate 95% confidence intervals",
            "clustered at the country level",
        ),
        "source": "WHR 2021 Bab 2 — Standard Errors & Confidence Intervals",
    },
    "upperwhisker": {
        "url": _whr_text_url(
            WHR_2022_CH2_URL,
            "The total sample sizes are reported in Statistical Appendix 1",
            "tighter for countries with larger samples",
        ),
        "source": "WHR Bab 2 — Confidence Intervals (Whiskers) Figure 2.1",
    },
    "lowerwhisker": {
        "url": _whr_text_url(
            WHR_2022_CH2_URL,
            "The total sample sizes are reported in Statistical Appendix 1",
            "tighter for countries with larger samples",
        ),
        "source": "WHR Bab 2 — Confidence Intervals (Whiskers) Figure 2.1",
    },
    "Ladder score in Dystopia": {
        "url": _whr_text_url(
            WHR_2021_CH2_URL,
            "The second is the estimated life evaluation in a mythical country called dystopia",
            "for each of the six variables",
        ),
        "source": "WHR 2021 Bab 2 — Dystopia (Skor 2.43)",
    },
    "Explained by: Log GDP per capita": {
        "url": _whr_text_url(
            WHR_2022_CH2_URL,
            "The first six sub-bars show how much each of the six key variables",
            "used in Table 2.1",
        ),
        "source": "WHR Bab 2 — Cara Menghitung Sub-bars (Explained by)",
    },
    "Explained by: Social support": {
        "url": _whr_text_url(
            WHR_2022_CH2_URL,
            "The first six sub-bars show how much each of the six key variables",
            "used in Table 2.1",
        ),
        "source": "WHR Bab 2 — Cara Menghitung Sub-bars (Explained by)",
    },
    "Explained by: Healthy life expectancy": {
        "url": _whr_text_url(
            WHR_2022_CH2_URL,
            "Taking the example of healthy life expectancy",
            "international ladder differences",
        ),
        "source": "WHR Bab 2 — Contoh Perhitungan Sub-bar Healthy life expectancy",
    },
    "Explained by: Freedom to make life choices": {
        "url": _whr_text_url(
            WHR_2022_CH2_URL,
            "The colour-coded sub-bars in each country row",
            "generosity, and corruption",
        ),
        "source": "WHR Bab 2 — Penjelasan Sub-bars 6 Faktor",
    },
    "Explained by: Generosity": {
        "url": _whr_text_url(
            WHR_2022_CH2_URL,
            "The colour-coded sub-bars in each country row",
            "generosity, and corruption",
        ),
        "source": "WHR Bab 2 — Penjelasan Sub-bars 6 Faktor",
    },
    "Explained by: Perceptions of corruption": {
        "url": _whr_text_url(
            WHR_2022_CH2_URL,
            "The colour-coded sub-bars in each country row",
            "generosity, and corruption",
        ),
        "source": "WHR Bab 2 — Penjelasan Sub-bars 6 Faktor",
    },
    "Dystopia + residual": {
        "url": _whr_text_url(
            WHR_2021_CH2_URL,
            "The final bar includes two elements",
            "on which the rankings are based",
        ),
        "source": "WHR 2021 Bab 2 — Penjelasan Dystopia + Residual",
    },
}

LINKAGE_METHODS = ["single", "complete", "average", "centroid", "ward"]
K_RANGE = [2, 3, 4, 5, 6]
HIGHLIGHT_COUNTRIES = ["Indonesia", "Afghanistan", "Rwanda", "Singapore", "Finland"]
CLUSTER_PALETTE = ["#2563EB", "#16A34A", "#F59E0B", "#DC2626", "#9333EA", "#0891B2"]


# =============================================================================
# FUNGSI KOMPUTASI NYATA (Source code-nya dikirim langsung ke UI via inspect)
# =============================================================================


def check_quality(df: pd.DataFrame) -> dict[str, int]:
    """Tahap 1: Cek missing value, duplikat baris, dan duplikat nama negara."""
    return {
        "n_rows": int(df.shape[0]),
        "n_cols": int(df.shape[1]),
        "missing_total": int(df.isna().sum().sum()),
        "dup_rows": int(df.duplicated().sum()),
        "dup_countries": int(df["Country name"].duplicated().sum()),
    }


def select_features(df: pd.DataFrame) -> pd.DataFrame:
    """Tahap 2: Pilih 7 fitur numerik substantif (keluarkan 11 kolom redundan)."""
    return df[FEATURES].copy()


def standardize_features(df_feat: pd.DataFrame) -> np.ndarray:
    """Tahap 3: Standarisasi z-score (mean = 0, std = 1) dengan StandardScaler."""
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(df_feat)
    return X_scaled


def standardize_minmax(df_feat: pd.DataFrame) -> np.ndarray:
    """Tahap 3 (Pembanding): Normalisasi Min-Max ke rentang [0, 1] dengan MinMaxScaler."""
    scaler = MinMaxScaler()
    X_minmax = scaler.fit_transform(df_feat)
    return X_minmax


def detect_outliers(
    df: pd.DataFrame, X_scaled: np.ndarray, threshold: float = 2.5
) -> pd.DataFrame:
    """Tahap 4: Deteksi negara outlier (|z| > threshold) — ditandai, tidak dihapus."""
    z_df = pd.DataFrame(X_scaled, columns=FEATURES)
    z_df["Country name"] = df["Country name"].values
    z_df["Regional indicator"] = df["Regional indicator"].values
    z_df["l2_norm"] = np.linalg.norm(X_scaled, axis=1)
    mask = (z_df[FEATURES].abs() > threshold).any(axis=1)
    return z_df[mask].sort_values("l2_norm", ascending=False).reset_index(drop=True)


def compute_linkage_model(X_scaled: np.ndarray, method: str, k: int = 4) -> dict[str, Any]:
    """Jalankan Agglomerative Hierarchical Clustering (Euclidean) & evaluasi."""
    dist_vec = pdist(X_scaled, metric="euclidean")
    Z = linkage(X_scaled, method=method, metric="euclidean")
    coph_corr, _ = cophenet(Z, dist_vec)
    mono = bool(is_monotonic(Z))
    inversions = np.where(np.diff(Z[:, 2]) < 0)[0]
    labels = fcluster(Z, t=k, criterion="maxclust")
    sil = float(silhouette_score(X_scaled, labels, metric="euclidean"))
    dbi = float(davies_bouldin_score(X_scaled, labels))
    return {
        "Z": Z,
        "cophenetic_corr": float(coph_corr),
        "is_monotonic": mono,
        "inversion_steps": [int(i) for i in inversions],
        "labels": labels,
        "silhouette": sil,
        "davies_bouldin": dbi,
    }


def compute_pca_projection(X_scaled: np.ndarray) -> dict[str, Any]:
    """Proyeksi PCA 2D (RANDOM_STATE = 42) untuk visualisasi ruang fitur."""
    pca = PCA(n_components=2, random_state=RANDOM_STATE)
    coords = pca.fit_transform(X_scaled)
    return {
        "coords": coords,
        "explained_variance_ratio": pca.explained_variance_ratio_,
        "components": pca.components_,
    }


# =============================================================================
# ENGINE BUILDER & SERIALIZER UNTUK API FLASK
# =============================================================================


class WHRAnalysisEngine:
    """Memuat data asli WHR 2021 dan menyajikan seluruh komputasi nyata."""

    def __init__(self, csv_path: Path | None = None) -> None:
        resolved = resolve_dataset_path(csv_path)
        self.csv_path = resolved
        if resolved.suffix.lower() in {".xls", ".xlsx"}:
            self.df = pd.read_excel(resolved)
        else:
            self.df = pd.read_csv(resolved)
        self.countries = self.df["Country name"].tolist()
        self.regions = self.df["Regional indicator"].tolist()
        self.indo_idx = int(self.df[self.df["Country name"] == "Indonesia"].index[0])
        self.sea_countries = self.df[
            self.df["Regional indicator"] == "Southeast Asia"
        ]["Country name"].tolist()

        # Jalankan pipeline nyata saat inisialisasi
        self.quality = check_quality(self.df)
        self.df_feat = select_features(self.df)
        self.X_scaled = standardize_features(self.df_feat)
        self.X_minmax = standardize_minmax(self.df_feat)
        self.outliers_df = detect_outliers(self.df, self.X_scaled, threshold=2.5)
        self.outliers_df_3 = detect_outliers(self.df, self.X_scaled, threshold=3.0)
        self.pca_raw = compute_pca_projection(self.X_scaled)

        # Precompute 5 metode linkage untuk k = 2..6
        self.linkage_payloads: dict[str, dict[str, Any]] = {}
        for m in LINKAGE_METHODS:
            self.linkage_payloads[m] = self._build_linkage_payload(m)

    def _build_linkage_payload(self, method: str) -> dict[str, Any]:
        """Bangun struktur dendrogram SVG-ready + metrik k = 2..6 untuk satu metode."""
        base = compute_linkage_model(self.X_scaled, method=method, k=4)
        Z = base["Z"]
        n = len(self.countries)

        # Urutan daun (leaves) persis mengikuti scipy dendrogram
        ddata = dendrogram(Z, no_plot=True)
        leaf_order = [int(i) for i in ddata["leaves"]]
        leaf_pos = {orig_idx: pos for pos, orig_idx in enumerate(leaf_order)}

        # Hitung koordinat setiap node (0..n-1 adalah daun, n..2n-2 adalah hasil merge)
        node_x: list[float] = [0.0] * (2 * n - 1)
        node_y: list[float] = [0.0] * (2 * n - 1)
        node_leaves: list[list[int]] = [[] for _ in range(2 * n - 1)]

        for orig_idx in range(n):
            node_x[orig_idx] = float(leaf_pos[orig_idx])
            node_y[orig_idx] = 0.0
            node_leaves[orig_idx] = [orig_idx]

        # Precompute fcluster untuk k = 2..6
        cuts: dict[str, dict[str, Any]] = {}
        labels_by_k: dict[int, np.ndarray] = {}
        for k in K_RANGE:
            res_k = compute_linkage_model(self.X_scaled, method=method, k=k)
            labs = res_k["labels"]
            labels_by_k[k] = labs

            vc = pd.Series(labs).value_counts().sort_index()
            sizes_dict = {f"C{int(cid)}": int(cnt) for cid, cnt in vc.items()}
            sizes_str = ", ".join(f"C{int(cid)}:{int(cnt)}" for cid, cnt in vc.items())
            n_singletons = int((vc == 1).sum())

            # Cut height di antara merge ke-(n-k) dan ke-(n-k+1)
            cut_height = float((Z[-k, 2] + Z[-(k - 1), 2]) / 2.0)

            indo_cid = int(labs[self.indo_idx])
            indo_mask = labs == indo_cid
            indo_members = self.df.loc[indo_mask, "Country name"].tolist()
            indo_sea = [c for c in self.sea_countries if c in indo_members]
            indo_mean_ladder = float(self.df.loc[indo_mask, "Ladder score"].mean())

            # Daftar singleton (untuk tooltip/catatan kritis)
            singletons = [
                {
                    "cluster": f"C{int(cid)}",
                    "country": self.df.loc[labs == cid, "Country name"].iloc[0],
                }
                for cid, cnt in vc.items()
                if cnt == 1
            ]

            cuts[str(k)] = {
                "k": k,
                "cut_height": round(cut_height, 6),
                "silhouette": round(res_k["silhouette"], 6),
                "davies_bouldin": round(res_k["davies_bouldin"], 6),
                "n_singletons": n_singletons,
                "singletons": singletons,
                "max_cluster_size": int(vc.max()),
                "min_cluster_size": int(vc.min()),
                "cluster_sizes": sizes_dict,
                "cluster_sizes_str": sizes_str,
                "labels": [int(x) for x in labs],
                "indonesia": {
                    "cluster": f"C{indo_cid}",
                    "cluster_id": indo_cid,
                    "cluster_size": len(indo_members),
                    "cluster_mean_ladder": round(indo_mean_ladder, 4),
                    "sea_countries": indo_sea,
                    "n_sea": len(indo_sea),
                },
            }

        # Bangun daftar 148 langkah merge (0..147)
        merges: list[dict[str, Any]] = []
        diffs = np.diff(Z[:, 2])
        inv_set = set(base["inversion_steps"])

        for step in range(n - 1):
            left = int(Z[step, 0])
            right = int(Z[step, 1])
            height = float(Z[step, 2])
            count = int(Z[step, 3])
            nid = n + step

            xl, xr = node_x[left], node_x[right]
            yl, yr = node_y[left], node_y[right]
            xm = (xl + xr) / 2.0

            node_x[nid] = xm
            node_y[nid] = height
            members_idx = node_leaves[left] + node_leaves[right]
            node_leaves[nid] = members_idx

            # Deteksi inversi geometris (cabang turun) maupun inversi langkah Z
            branch_inversion = (height < yl) or (height < yr)
            step_inversion = (step - 1) in inv_set
            delta = float(diffs[step - 1]) if step > 0 else 0.0

            # Warna cluster node untuk tiap k (jika semua daun di bawahnya satu cluster)
            cluster_by_k: dict[str, int] = {}
            for k in K_RANGE:
                labs_k = labels_by_k[k]
                cset = {int(labs_k[idx]) for idx in members_idx}
                cluster_by_k[str(k)] = next(iter(cset)) if len(cset) == 1 else 0

            member_names = [self.countries[idx] for idx in members_idx]
            sample_names = member_names[:6]
            if "Indonesia" in member_names and "Indonesia" not in sample_names:
                sample_names = ["Indonesia"] + sample_names[:5]

            merges.append(
                {
                    "step": step + 1,
                    "node_id": nid,
                    "left": left,
                    "right": right,
                    "x_left": round(xl, 4),
                    "x_right": round(xr, 4),
                    "y_left": round(yl, 6),
                    "y_right": round(yr, 6),
                    "x": round(xm, 4),
                    "y": round(height, 6),
                    "size": count,
                    "branch_inversion": bool(branch_inversion),
                    "step_inversion": bool(step_inversion),
                    "delta": round(delta, 6),
                    "includes_indonesia": "Indonesia" in member_names,
                    "sample_members": sample_names,
                    "cluster_by_k": cluster_by_k,
                }
            )

        leaf_labels = [
            {
                "pos": pos,
                "orig_idx": orig_idx,
                "country": self.countries[orig_idx],
                "region": self.regions[orig_idx],
            }
            for pos, orig_idx in enumerate(leaf_order)
        ]

        return {
            "method": method,
            "cophenetic_corr": round(base["cophenetic_corr"], 6),
            "is_monotonic": base["is_monotonic"],
            "n_inversions": len(base["inversion_steps"]),
            "max_height": round(float(Z[:, 2].max()), 6),
            "leaves": leaf_labels,
            "merges": merges,
            "cuts": cuts,
        }

    def get_source_code_blocks(
        self, scaler_mode: str = "scaled", outlier_threshold: float = 2.5
    ) -> dict[str, Any]:
        """Ambil kode sumber Python nyata langsung dari modul ini via inspect."""
        is_minmax = scaler_mode == "minmax"
        thr_label = "3" if float(outlier_threshold) >= 3.0 else "2.5"
        n_out = len(self.outliers_df_3) if float(outlier_threshold) >= 3.0 else len(self.outliers_df)
        prep_blocks = [
            {
                "id": "check_quality",
                "title": "1. Cek Missing Value & Duplikat",
                "code": inspect.getsource(check_quality),
            },
            {
                "id": "select_features",
                "title": "2. Seleksi 7 Fitur Numerik",
                "code": inspect.getsource(select_features),
            },
            {
                "id": "standardize_features",
                "title": "3. Normalisasi MinMaxScaler [0, 1]" if is_minmax else "3. Standarisasi StandardScaler",
                "code": inspect.getsource(standardize_minmax if is_minmax else standardize_features),
            },
            {
                "id": "detect_outliers",
                "title": f"4. Deteksi {n_out} Outlier (|z| > {thr_label})",
                "code": inspect.getsource(detect_outliers),
            },
        ]

        linkage_code = inspect.getsource(compute_linkage_model)
        pca_code = inspect.getsource(compute_pca_projection)
        return {
            "preprocessing": prep_blocks,
            "linkage": linkage_code,
            "pca": pca_code,
        }

    def run_preprocessing_live(
        self, scaler_mode: str = "scaled", outlier_threshold: float = 2.5
    ) -> dict[str, Any]:
        """Jalankan ulang 4 tahap preprocessing secara nyata & ukur durasi eksekusi."""
        mode = "minmax" if scaler_mode == "minmax" else "scaled"
        thr = 3.0 if float(outlier_threshold) >= 3.0 else 2.5
        thr_label = "3" if thr >= 3.0 else "2.5"

        t0 = time.perf_counter()
        q = check_quality(self.df)
        t1 = time.perf_counter()
        df_f = select_features(self.df)
        t2 = time.perf_counter()
        X_z = standardize_features(df_f)
        if mode == "minmax":
            X_mm = standardize_minmax(df_f)
            scaler_summary = (
                f"MinMaxScaler [0, 1] selesai: min={X_mm.min():.2f}, "
                f"max={X_mm.max():.2f}, std rata-rata={X_mm.std(axis=0).mean():.4f}"
            )
        else:
            scaler_summary = (
                f"StandardScaler selesai: mean={X_z.mean():.4f}, "
                f"std={X_z.std():.4f}"
            )
        t3 = time.perf_counter()
        out_df = detect_outliers(self.df, X_z, threshold=thr)
        t4 = time.perf_counter()

        return {
            "status": "ok",
            "scaler_mode": mode,
            "outlier_threshold": thr,
            "total_ms": round((t4 - t0) * 1000, 2),
            "stages": [
                {
                    "id": "check_quality",
                    "duration_ms": round((t1 - t0) * 1000, 2),
                    "summary": (
                        f"{q['n_rows']} baris × {q['n_cols']} kolom | "
                        f"missing={q['missing_total']} | duplikat={q['dup_rows']}"
                    ),
                },
                {
                    "id": "select_features",
                    "duration_ms": round((t2 - t1) * 1000, 2),
                    "summary": f"Matriks terpilih: {df_f.shape[0]} × {df_f.shape[1]} (11 kolom dibuang)",
                },
                {
                    "id": "standardize_features",
                    "duration_ms": round((t3 - t2) * 1000, 2),
                    "summary": scaler_summary,
                },
                {
                    "id": "detect_outliers",
                    "duration_ms": round((t4 - t3) * 1000, 2),
                    "summary": f"{len(out_df)} negara outlier (|z| > {thr_label}) terdeteksi & dipertahankan",
                },
            ],
            "code_blocks": self.get_source_code_blocks(
                scaler_mode=mode, outlier_threshold=thr
            )["preprocessing"],
        }

    def run_linkage_live(self, method: str, k: int) -> dict[str, Any]:
        """Jalankan ulang komputasi linkage & fcluster secara nyata untuk tombol Run."""
        if method not in LINKAGE_METHODS:
            raise ValueError(f"Metode tidak valid: {method}")
        if k not in K_RANGE:
            raise ValueError(f"Nilai k harus di antara 2–6, diterima: {k}")

        t0 = time.perf_counter()
        res = compute_linkage_model(self.X_scaled, method=method, k=k)
        elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)

        payload = self.linkage_payloads[method]
        cut = payload["cuts"][str(k)]

        return {
            "status": "ok",
            "method": method,
            "k": k,
            "duration_ms": elapsed_ms,
            "cophenetic_corr": round(res["cophenetic_corr"], 6),
            "is_monotonic": res["is_monotonic"],
            "n_inversions": len(res["inversion_steps"]),
            "silhouette": round(res["silhouette"], 6),
            "davies_bouldin": round(res["davies_bouldin"], 6),
            "cluster_sizes_str": cut["cluster_sizes_str"],
            "n_singletons": cut["n_singletons"],
            "indonesia": cut["indonesia"],
            "code": self.get_source_code_blocks()["linkage"],
        }

    def build_bootstrap_payload(self) -> dict[str, Any]:
        """Susun seluruh payload JSON untuk 7 slide presentasi."""
        # 1. Data Mentah (df.info, df.describe, 149 rows)
        buf = io.StringIO()
        self.df.info(buf=buf)
        info_text = buf.getvalue()

        desc_df = self.df[FEATURES].describe().T
        describe_rows = []
        for feat, row in desc_df.iterrows():
            describe_rows.append(
                {
                    "feature": feat,
                    "count": int(row["count"]),
                    "mean": round(float(row["mean"]), 4),
                    "std": round(float(row["std"]), 4),
                    "min": round(float(row["min"]), 4),
                    "q25": round(float(row["25%"]), 4),
                    "median": round(float(row["50%"]), 4),
                    "q75": round(float(row["75%"]), 4),
                    "max": round(float(row["max"]), 4),
                }
            )

        raw_rows = []
        for idx, row in self.df.iterrows():
            raw_rows.append(
                {
                    "rank": int(idx) + 1,
                    "country": row["Country name"],
                    "region": row["Regional indicator"],
                    "ladder": round(float(row["Ladder score"]), 4),
                    "gdp": round(float(row["Logged GDP per capita"]), 4),
                    "social": round(float(row["Social support"]), 4),
                    "life": round(float(row["Healthy life expectancy"]), 3),
                    "freedom": round(float(row["Freedom to make life choices"]), 4),
                    "generosity": round(float(row["Generosity"]), 4),
                    "corruption": round(float(row["Perceptions of corruption"]), 4),
                    "is_indonesia": row["Country name"] == "Indonesia",
                    "is_sea": row["Regional indicator"] == "Southeast Asia",
                }
            )

        # 2. Preprocessing: before/after StandardScaler & MinMaxScaler + outliers (2.5 & 3)
        scaler_compare = []
        for j, feat in enumerate(FEATURES):
            raw_col = self.df[feat].values
            scaled_col = self.X_scaled[:, j]
            mm_col = self.X_minmax[:, j]
            mm_q25, mm_q75 = np.percentile(mm_col, [25, 75])
            scaler_compare.append(
                {
                    "feature": feat,
                    "raw_mean": round(float(raw_col.mean()), 4),
                    "raw_std": round(float(raw_col.std(ddof=1)), 4),
                    "raw_min": round(float(raw_col.min()), 4),
                    "raw_max": round(float(raw_col.max()), 4),
                    "scaled_mean": round(float(scaled_col.mean()), 4),
                    "scaled_std": round(float(scaled_col.std(ddof=0)), 4),
                    "scaled_min": round(float(scaled_col.min()), 3),
                    "scaled_max": round(float(scaled_col.max()), 3),
                    "minmax_mean": round(float(mm_col.mean()), 4),
                    "minmax_std": round(float(mm_col.std(ddof=0)), 4),
                    "minmax_min": round(float(mm_col.min()), 3),
                    "minmax_max": round(float(mm_col.max()), 3),
                    "minmax_q25": round(float(mm_q25), 3),
                    "minmax_q75": round(float(mm_q75), 3),
                    "minmax_iqr": round(float(mm_q75 - mm_q25), 3),
                }
            )

        def _serialize_outliers(out_df: pd.DataFrame, threshold: float) -> list[dict[str, Any]]:
            rows = []
            for _, row in out_df.iterrows():
                extremes = [
                    {"feature": f, "z": round(float(row[f]), 2)}
                    for f in FEATURES
                    if abs(float(row[f])) > threshold
                ]
                rows.append(
                    {
                        "country": row["Country name"],
                        "region": row["Regional indicator"],
                        "l2_norm": round(float(row["l2_norm"]), 2),
                        "extremes": extremes,
                        "is_indonesia": row["Country name"] == "Indonesia",
                    }
                )
            return rows

        outliers_rows = _serialize_outliers(self.outliers_df, 2.5)
        outliers_rows_3 = _serialize_outliers(self.outliers_df_3, 3.0)

        # 3. Evaluasi ringkas untuk k = 3 dan k = 4
        eval_rows = []
        for m in LINKAGE_METHODS:
            p = self.linkage_payloads[m]
            for k in [3, 4]:
                c = p["cuts"][str(k)]
                eval_rows.append(
                    {
                        "method": m,
                        "k": k,
                        "cophenetic_corr": p["cophenetic_corr"],
                        "is_monotonic": p["is_monotonic"],
                        "n_inversions": p["n_inversions"],
                        "silhouette": c["silhouette"],
                        "davies_bouldin": c["davies_bouldin"],
                        "n_singletons": c["n_singletons"],
                        "singletons": c["singletons"],
                        "max_cluster_size": c["max_cluster_size"],
                        "min_cluster_size": c["min_cluster_size"],
                        "cluster_sizes_str": c["cluster_sizes_str"],
                        "cluster_sizes": c["cluster_sizes"],
                        "indonesia": c["indonesia"],
                    }
                )

        # 4. PCA 2D & Profil Ward k=4
        coords = self.pca_raw["coords"]
        var_exp = self.pca_raw["explained_variance_ratio"] * 100.0
        comps = self.pca_raw["components"]

        pca_points = []
        for i in range(len(self.countries)):
            clusters_k4 = {
                m: int(self.linkage_payloads[m]["cuts"]["4"]["labels"][i])
                for m in LINKAGE_METHODS
            }
            clusters_k3 = {
                m: int(self.linkage_payloads[m]["cuts"]["3"]["labels"][i])
                for m in LINKAGE_METHODS
            }
            pca_points.append(
                {
                    "idx": i,
                    "country": self.countries[i],
                    "region": self.regions[i],
                    "pc1": round(float(coords[i, 0]), 4),
                    "pc2": round(float(coords[i, 1]), 4),
                    "ladder": round(float(self.df.loc[i, "Ladder score"]), 4),
                    "gdp": round(float(self.df.loc[i, "Logged GDP per capita"]), 4),
                    "generosity": round(float(self.df.loc[i, "Generosity"]), 4),
                    "corruption": round(float(self.df.loc[i, "Perceptions of corruption"]), 4),
                    "is_highlight": self.countries[i] in HIGHLIGHT_COUNTRIES,
                    "is_indonesia": self.countries[i] == "Indonesia",
                    "is_sea": self.regions[i] == "Southeast Asia",
                    "clusters_k4": clusters_k4,
                    "clusters_k3": clusters_k3,
                }
            )

        short_labels = {
            "Ladder score": "Ladder score",
            "Logged GDP per capita": "Log GDP",
            "Social support": "Social support",
            "Healthy life expectancy": "Life Expectancy",
            "Freedom to make life choices": "Freedom",
            "Generosity": "Generosity",
            "Perceptions of corruption": "Corruption",
        }
        pca_loadings = [
            {
                "feature": feat,
                "short": short_labels[feat],
                "pc1": round(float(comps[0, j]), 4),
                "pc2": round(float(comps[1, j]), 4),
            }
            for j, feat in enumerate(FEATURES)
        ]

        # Profil 4 cluster Ward (k = 4)
        ward_labs = np.array(self.linkage_payloads["ward"]["cuts"]["4"]["labels"])
        df_ward = self.df.copy()
        df_ward["cluster"] = ward_labs
        ward_profiles = []
        ward_descriptions = {
            1: "Kesejahteraan rendah (Afghanistan, Rwanda, Laos, Kamboja)",
            2: "Paling sejahtera & sangat bersih korupsi (Finlandia, Singapura)",
            3: "GDP cukup baik, namun kebebasan rendah & korupsi tinggi",
            4: "Kelompok menengah-atas (Indonesia + 5 negara ASEAN lainnya)",
        }
        for cid in sorted(np.unique(ward_labs)):
            grp = df_ward[df_ward["cluster"] == cid]
            sea_in = [c for c in self.sea_countries if c in grp["Country name"].values]
            ward_profiles.append(
                {
                    "cluster": f"C{int(cid)}",
                    "cluster_id": int(cid),
                    "count": int(len(grp)),
                    "ladder": round(float(grp["Ladder score"].mean()), 4),
                    "gdp": round(float(grp["Logged GDP per capita"].mean()), 4),
                    "social": round(float(grp["Social support"].mean()), 4),
                    "life": round(float(grp["Healthy life expectancy"].mean()), 2),
                    "freedom": round(float(grp["Freedom to make life choices"].mean()), 4),
                    "generosity": round(float(grp["Generosity"].mean()), 4),
                    "corruption": round(float(grp["Perceptions of corruption"].mean()), 4),
                    "sea_countries": sea_in,
                    "description": ward_descriptions.get(int(cid), ""),
                }
            )

        # Ringkasan posisi Indonesia untuk semua linkage pada k=4 dan k=3
        indonesia_summary = {
            m: {
                "k3": self.linkage_payloads[m]["cuts"]["3"]["indonesia"],
                "k4": self.linkage_payloads[m]["cuts"]["4"]["indonesia"],
            }
            for m in LINKAGE_METHODS
        }

        # 5. Kesimpulan dinamis berbasis angka nyata dari backend
        single_k3 = self.linkage_payloads["single"]["cuts"]["3"]
        single_k4 = self.linkage_payloads["single"]["cuts"]["4"]
        centroid_p = self.linkage_payloads["centroid"]
        centroid_k3 = centroid_p["cuts"]["3"]
        ward_k3 = self.linkage_payloads["ward"]["cuts"]["3"]
        ward_k4 = self.linkage_payloads["ward"]["cuts"]["4"]
        complete_k4 = self.linkage_payloads["complete"]["cuts"]["4"]
        avg_k4 = self.linkage_payloads["average"]["cuts"]["4"]

        indo_row = self.df.iloc[self.indo_idx]
        indo_gen_z = float(self.X_scaled[self.indo_idx, FEATURES.index("Generosity")])

        conclusions = [
            {
                "num": 1,
                "tag": "Efek Chaining",
                "title": "Single Linkage Tidak Layak untuk Segmentasi Negara",
                "metric": f"146/149 negara (98.0%) | Sil = {single_k4['silhouette']:.4f}",
                "body": (
                    f"Single linkage mengalami chaining ekstrem: menggabungkan "
                    f"{single_k3['max_cluster_size']}/149 negara (98.7%) di k=3 dan "
                    f"{single_k4['max_cluster_size']}/149 negara (98.0%) di k=4 ke satu cluster raksasa, "
                    f"menjatuhkan Silhouette ke {single_k4['silhouette']:.4f}."
                ),
            },
            {
                "num": 2,
                "tag": "Non-Monotonic",
                "title": "Centroid Linkage Tidak Stabil Meski Cophenetic Tertinggi",
                "metric": f"{centroid_p['n_inversions']} inversi | Cophenetic = {centroid_p['cophenetic_corr']:.4f}",
                "body": (
                    f"Centroid linkage adalah satu-satunya metode non-monotonic "
                    f"(is_monotonic = False) dengan {centroid_p['n_inversions']} kali inversi. "
                    f"Walau Cophenetic Correlation tertinggi ({centroid_p['cophenetic_corr']:.4f}), "
                    f"pada k=3 tetap menghasilkan partisi timpang ({centroid_k3['cluster_sizes_str']})."
                ),
            },
            {
                "num": 3,
                "tag": "Evaluasi Kritis",
                "title": "Jebakan Singleton pada Davies-Bouldin Index & Silhouette",
                "metric": f"DBI = {single_k3['davies_bouldin']:.4f} (Semu di 147, 1, 1)",
                "body": (
                    f"Pada k=3, single, average, dan centroid mencatat DBI={single_k3['davies_bouldin']:.4f} "
                    f"dan Silhouette={single_k3['silhouette']:.4f} yang tampak unggul, tetapi bersifat semu "
                    f"karena hanya memisahkan 2 outlier (Rwanda & Afghanistan) menjadi singleton bersebaran nol."
                ),
            },
            {
                "num": 4,
                "tag": "Rekomendasi Utama",
                "title": "Ward Paling Seimbang (0 Singleton), Complete Alternatif Kompak",
                "metric": f"Ward: 0 singleton | Complete k=4 Sil = {complete_k4['silhouette']:.4f}",
                "body": (
                    f"Ward adalah satu-satunya metode dengan 0 singleton di k=3 "
                    f"({ward_k3['cluster_sizes_str']}; Sil={ward_k3['silhouette']:.4f}) dan k=4 "
                    f"({ward_k4['cluster_sizes_str']}; Sil={ward_k4['silhouette']:.4f}). "
                    f"Complete menjadi alternatif kompak dengan Silhouette lebih tinggi di k=4 "
                    f"({complete_k4['silhouette']:.4f}, DBI={complete_k4['davies_bouldin']:.4f}) "
                    f"meski menyisakan 1 singleton (Afghanistan)."
                ),
            },
            {
                "num": 5,
                "tag": "Posisi Indonesia",
                "title": "Cluster Indonesia Bergeser Tergantung Sensitivitas Linkage",
                "metric": f"Generosity #1 Dunia (+{indo_row['Generosity']:.4f}, z = +{indo_gen_z:.2f})",
                "body": (
                    f"Dengan Generosity tertinggi di dunia (+{indo_row['Generosity']:.4f}, z=+{indo_gen_z:.2f}), "
                    f"Ward (k=4) menempatkan Indonesia di {ward_k4['indonesia']['cluster']} "
                    f"(n={ward_k4['indonesia']['cluster_size']}, mean Ladder={ward_k4['indonesia']['cluster_mean_ladder']:.4f}) "
                    f"bersama 5 negara SEA lain; sedangkan Complete ({complete_k4['indonesia']['cluster']}, "
                    f"n={complete_k4['indonesia']['cluster_size']}, Ladder={complete_k4['indonesia']['cluster_mean_ladder']:.4f}) "
                    f"dan Average ({avg_k4['indonesia']['cluster']}, n={avg_k4['indonesia']['cluster_size']}, "
                    f"Ladder={avg_k4['indonesia']['cluster_mean_ladder']:.4f}) menarik Indonesia ke kelompok menengah-bawah."
                ),
            },
        ]

        return {
            "meta": {
                "title": "Pengaruh Metode Linkage pada Agglomerative Hierarchical Clustering",
                "subtitle": "Dataset World Happiness Report 2021 (149 Negara × 7 Fitur Numerik)",
                "source_url": "https://worldhappiness.report/ed/2021/",
                "source_file": "WHR21_Data_Figure_2.1.xls",
                "csv_file": "world_happiness_report_2021_raw.csv",
                "kaggle_ref": "dimitriirfan/indonesia-happiness-report",
                "kaggle_slug": "ajaypalsinghls/world-happiness-report-2021",
                "access_date": "3 Desember 2026",
                "random_state": RANDOM_STATE,
                "palette": CLUSTER_PALETTE,
            },
            "raw": {
                "quality": self.quality,
                "info_text": info_text,
                "describe": describe_rows,
                "rows": raw_rows,
                "features": FEATURES,
                "id_columns": ID_COLUMNS,
                "excluded_columns": EXCLUDED_COLUMNS,
                "feature_links": FEATURE_WHR_LINKS,
            },
            "preprocessing": {
                "scaler_compare": scaler_compare,
                "outliers": outliers_rows,
                "n_outliers": len(outliers_rows),
                "outliers_3": outliers_rows_3,
                "n_outliers_3": len(outliers_rows_3),
            },
            "linkages": self.linkage_payloads,
            "evaluation": eval_rows,
            "pca": {
                "pc1_var": round(float(var_exp[0]), 2),
                "pc2_var": round(float(var_exp[1]), 2),
                "total_var": round(float(var_exp.sum()), 2),
                "points": pca_points,
                "loadings": pca_loadings,
                "ward_profiles": ward_profiles,
                "indonesia_summary": indonesia_summary,
                "sea_countries": self.sea_countries,
            },
            "conclusions": conclusions,
            "code": self.get_source_code_blocks(),
        }
