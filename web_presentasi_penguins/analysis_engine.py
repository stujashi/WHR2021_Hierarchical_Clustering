"""
Mesin komputasi nyata (pandas, NumPy, SciPy, scikit-learn) untuk aplikasi
presentasi interaktif Pengaruh Metode Linkage pada Agglomerative Hierarchical
Clustering (Dataset Palmer Penguins — 344 Baris Mentah -> 333 Penguin Lengkap).

Default Preprocessing:
- 4 fitur numerik langsung dipakai (tanpa penyaringan kolom redundan)
- Normalisasi utama: MinMaxScaler [0, 1] (StandardScaler sebagai pembanding)
- Deteksi outlier utama: |z| > 3 (|z| > 2.5 sebagai pembanding)
"""

from __future__ import annotations

import inspect
import io
import time
from pathlib import Path
from typing import Any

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
from sklearn.metrics import adjusted_rand_score, davies_bouldin_score, silhouette_score
from sklearn.preprocessing import MinMaxScaler, StandardScaler

RANDOM_STATE = 42
np.random.seed(RANDOM_STATE)

BASE_DIR = Path(__file__).resolve().parent
DATA_CSV_PATH = BASE_DIR / "data" / "penguins_raw.csv"
MINMAX_CSV_PATH = BASE_DIR / "data" / "penguins_minmax.csv"

FEATURES = [
    "bill_length_mm",
    "bill_depth_mm",
    "flipper_length_mm",
    "body_mass_g",
]

FEATURE_LABELS = {
    "bill_length_mm": "Bill Length (mm)",
    "bill_depth_mm": "Bill Depth (mm)",
    "flipper_length_mm": "Flipper Length (mm)",
    "body_mass_g": "Body Mass (g)",
}

ID_COLUMNS = ["species", "island", "sex"]

PALMER_DOCS_URL = "https://allisonhorst.github.io/palmerpenguins/reference/penguins.html"

FEATURE_DOCS_LINKS: dict[str, dict[str, str]] = {
    "bill_length_mm": {
        "url": PALMER_DOCS_URL,
        "source": "Dokumentasi palmerpenguins — panjang culmen/paruh (mm)",
    },
    "bill_depth_mm": {
        "url": PALMER_DOCS_URL,
        "source": "Dokumentasi palmerpenguins — kedalaman/tebal paruh (mm)",
    },
    "flipper_length_mm": {
        "url": PALMER_DOCS_URL,
        "source": "Dokumentasi palmerpenguins — panjang sirip/flipper (mm)",
    },
    "body_mass_g": {
        "url": PALMER_DOCS_URL,
        "source": "Dokumentasi palmerpenguins — massa tubuh penguin (gram)",
    },
    "species": {
        "url": PALMER_DOCS_URL,
        "source": "Label spesies (Adelie, Chinstrap, Gentoo) — hanya untuk evaluasi eksternal",
    },
    "island": {
        "url": PALMER_DOCS_URL,
        "source": "Label pulau di Kepulauan Palmer (Biscoe, Dream, Torgersen)",
    },
    "sex": {
        "url": PALMER_DOCS_URL,
        "source": "Label jenis kelamin penguin (male / female)",
    },
}

LINKAGE_METHODS = ["single", "complete", "average", "centroid", "ward"]
K_RANGE = [2, 3, 4, 5, 6]
CLUSTER_PALETTE = ["#2563EB", "#16A34A", "#F59E0B", "#DC2626", "#9333EA", "#0891B2"]


# =============================================================================
# FUNGSI KOMPUTASI NYATA (Source code dikirim langsung ke UI via inspect)
# =============================================================================


def clean_missing_values(df_raw: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, int]]:
    """Tahap 1: Cek missing value & duplikat, lalu hapus baris tak lengkap."""
    missing_rows = int(df_raw.isna().any(axis=1).sum())
    df_clean = df_raw.dropna().reset_index(drop=True)
    quality = {
        "n_rows_raw": int(df_raw.shape[0]),
        "n_cols": int(df_raw.shape[1]),
        "missing_cells": int(df_raw.isna().sum().sum()),
        "missing_rows": missing_rows,
        "dup_rows": int(df_raw.duplicated().sum()),
        "n_rows_clean": int(df_clean.shape[0]),
    }
    return df_clean, quality


def select_features(df_clean: pd.DataFrame) -> pd.DataFrame:
    """Tahap 2: Ambil seluruh 4 fitur numerik langsung (tanpa buang fitur)."""
    return df_clean[FEATURES].copy()


def normalize_minmax(df_feat: pd.DataFrame) -> np.ndarray:
    """Tahap 3 (Utama): Normalisasi Min-Max ke rentang [0, 1] (MinMaxScaler)."""
    scaler = MinMaxScaler()
    X_minmax = scaler.fit_transform(df_feat)
    return X_minmax


def standardize_zscore(df_feat: pd.DataFrame) -> np.ndarray:
    """Tahap 3 (Pembanding): Standarisasi z-score (mean = 0, std = 1)."""
    scaler = StandardScaler()
    X_zscore = scaler.fit_transform(df_feat)
    return X_zscore


def detect_outliers(
    df_clean: pd.DataFrame, X_zscore: np.ndarray, threshold: float = 3.0
) -> pd.DataFrame:
    """Tahap 4: Deteksi outlier berbasis z-score (default |z| > 3) — diagnostik."""
    z_df = pd.DataFrame(X_zscore, columns=FEATURES)
    z_df["penguin_id"] = np.arange(1, len(df_clean) + 1)
    z_df["species"] = df_clean["species"].values
    z_df["island"] = df_clean["island"].values
    z_df["sex"] = df_clean["sex"].values
    z_df["l2_norm"] = np.linalg.norm(X_zscore, axis=1)
    mask = (z_df[FEATURES].abs() > threshold).any(axis=1)
    return z_df[mask].sort_values("l2_norm", ascending=False).reset_index(drop=True)


def compute_linkage_model(
    X_scaled: np.ndarray,
    method: str,
    k: int = 3,
    species_labels: list[str] | None = None,
) -> dict[str, Any]:
    """Jalankan Agglomerative Hierarchical Clustering (Euclidean) & evaluasi."""
    dist_vec = pdist(X_scaled, metric="euclidean")
    Z = linkage(X_scaled, method=method, metric="euclidean")
    coph_corr, _ = cophenet(Z, dist_vec)
    mono = bool(is_monotonic(Z))
    inversions = np.where(np.diff(Z[:, 2]) < 0)[0]
    labels = fcluster(Z, t=k, criterion="maxclust")
    sil = float(silhouette_score(X_scaled, labels, metric="euclidean"))
    dbi = float(davies_bouldin_score(X_scaled, labels))
    ari = (
        float(adjusted_rand_score(species_labels, labels))
        if species_labels is not None
        else 0.0
    )
    return {
        "Z": Z,
        "cophenetic_corr": float(coph_corr),
        "is_monotonic": mono,
        "inversion_steps": [int(i) for i in inversions],
        "labels": labels,
        "silhouette": sil,
        "davies_bouldin": dbi,
        "ari_species": ari,
    }


def compute_pca_projection(X_scaled: np.ndarray) -> dict[str, Any]:
    """Proyeksi PCA 2D (RANDOM_STATE = 42) untuk visualisasi ruang 4 fitur."""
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


class PenguinsAnalysisEngine:
    """Memuat data asli Palmer Penguins dan menyajikan seluruh komputasi nyata."""

    def __init__(self, csv_path: Path | None = None) -> None:
        self.csv_path = csv_path or DATA_CSV_PATH
        if not self.csv_path.exists():
            raise FileNotFoundError(f"Dataset Palmer Penguins tidak ditemukan: {self.csv_path}")

        self.df_raw = pd.read_csv(self.csv_path)
        self.df, self.quality = clean_missing_values(self.df_raw)
        self.df_feat = select_features(self.df)

        # Default normalisasi: MinMaxScaler [0, 1]; pembanding: StandardScaler
        self.X_minmax = normalize_minmax(self.df_feat)
        self.X_zscore = standardize_zscore(self.df_feat)

        # Simpan salinan hasil MinMaxScaler untuk file viewer
        if not MINMAX_CSV_PATH.exists():
            mm_out = pd.DataFrame(self.X_minmax, columns=FEATURES)
            mm_out.insert(0, "island", self.df["island"].values)
            mm_out.insert(0, "species", self.df["species"].values)
            mm_out.to_csv(MINMAX_CSV_PATH, index=False)

        # Default outlier: |z| > 3 (0 penguin); pembanding: |z| > 2.5 (3 penguin)
        self.outliers_df_3 = detect_outliers(self.df, self.X_zscore, threshold=3.0)
        self.outliers_df_25 = detect_outliers(self.df, self.X_zscore, threshold=2.5)

        self.species = self.df["species"].tolist()
        self.islands = self.df["island"].tolist()
        self.sexes = self.df["sex"].tolist()
        self.labels_text = [
            f"#{i + 1} {sp} ({isl})"
            for i, (sp, isl) in enumerate(zip(self.species, self.islands))
        ]

        self.pca_raw = compute_pca_projection(self.X_minmax)

        # Precompute 5 metode linkage (input = MinMaxScaler) untuk k = 2..6
        self.linkage_payloads: dict[str, dict[str, Any]] = {}
        for m in LINKAGE_METHODS:
            self.linkage_payloads[m] = self._build_linkage_payload(m)

    def _build_linkage_payload(self, method: str) -> dict[str, Any]:
        """Bangun struktur dendrogram SVG-ready + metrik k = 2..6 untuk satu metode."""
        base = compute_linkage_model(
            self.X_minmax, method=method, k=3, species_labels=self.species
        )
        Z = base["Z"]
        n = len(self.df)

        ddata = dendrogram(Z, no_plot=True)
        leaf_order = [int(i) for i in ddata["leaves"]]
        leaf_pos = {orig_idx: pos for pos, orig_idx in enumerate(leaf_order)}

        node_x: list[float] = [0.0] * (2 * n - 1)
        node_y: list[float] = [0.0] * (2 * n - 1)
        node_leaves: list[list[int]] = [[] for _ in range(2 * n - 1)]

        for orig_idx in range(n):
            node_x[orig_idx] = float(leaf_pos[orig_idx])
            node_y[orig_idx] = 0.0
            node_leaves[orig_idx] = [orig_idx]

        cuts: dict[str, dict[str, Any]] = {}
        labels_by_k: dict[int, np.ndarray] = {}
        for k in K_RANGE:
            res_k = compute_linkage_model(
                self.X_minmax, method=method, k=k, species_labels=self.species
            )
            labs = res_k["labels"]
            labels_by_k[k] = labs

            vc = pd.Series(labs).value_counts().sort_index()
            sizes_dict = {f"C{int(cid)}": int(cnt) for cid, cnt in vc.items()}
            sizes_str = ", ".join(f"C{int(cid)}:{int(cnt)}" for cid, cnt in vc.items())
            n_singletons = int((vc == 1).sum())
            cut_height = float((Z[-k, 2] + Z[-(k - 1), 2]) / 2.0)

            singletons = []
            for cid, cnt in vc.items():
                if cnt == 1:
                    idx_s = int(np.where(labs == cid)[0][0])
                    singletons.append(
                        {
                            "cluster": f"C{int(cid)}",
                            "penguin": self.labels_text[idx_s],
                        }
                    )

            # Dominasi spesies per cluster
            cluster_species: dict[str, str] = {}
            for cid in vc.index:
                sp_counts = self.df.loc[labs == cid, "species"].value_counts()
                top_sp = sp_counts.index[0]
                top_pct = int(round(100 * sp_counts.iloc[0] / sp_counts.sum()))
                cluster_species[f"C{int(cid)}"] = f"{top_sp} ({top_pct}%)"

            cuts[str(k)] = {
                "k": k,
                "cut_height": round(cut_height, 6),
                "silhouette": round(res_k["silhouette"], 6),
                "davies_bouldin": round(res_k["davies_bouldin"], 6),
                "ari_species": round(res_k["ari_species"], 6),
                "n_singletons": n_singletons,
                "singletons": singletons,
                "max_cluster_size": int(vc.max()),
                "min_cluster_size": int(vc.min()),
                "cluster_sizes": sizes_dict,
                "cluster_sizes_str": sizes_str,
                "cluster_species": cluster_species,
                "labels": [int(x) for x in labs],
            }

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

            branch_inversion = (height < yl) or (height < yr)
            step_inversion = (step - 1) in inv_set
            delta = float(diffs[step - 1]) if step > 0 else 0.0

            cluster_by_k: dict[str, int] = {}
            for k in K_RANGE:
                labs_k = labels_by_k[k]
                cset = {int(labs_k[idx]) for idx in members_idx}
                cluster_by_k[str(k)] = next(iter(cset)) if len(cset) == 1 else 0

            sp_series = pd.Series([self.species[idx] for idx in members_idx]).value_counts()
            sp_summary = ", ".join(f"{sp}: {int(cnt)}" for sp, cnt in sp_series.items())
            sample_names = [self.labels_text[idx] for idx in members_idx[:4]]

            merges.append(
                {
                    "step": step + 1,
                    "node_id": nid,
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
                    "species_summary": sp_summary,
                    "sample_members": sample_names,
                    "cluster_by_k": cluster_by_k,
                }
            )

        leaf_labels = [
            {
                "pos": pos,
                "orig_idx": orig_idx,
                "label": self.labels_text[orig_idx],
                "species": self.species[orig_idx],
                "island": self.islands[orig_idx],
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
        self, scaler_mode: str = "minmax", outlier_threshold: float = 3.0
    ) -> dict[str, Any]:
        """Ambil kode sumber Python nyata langsung dari modul ini via inspect."""
        is_zscore = scaler_mode == "scaled"
        thr_label = "2.5" if float(outlier_threshold) < 3.0 else "3"
        n_out = (
            len(self.outliers_df_25)
            if float(outlier_threshold) < 3.0
            else len(self.outliers_df_3)
        )
        prep_blocks = [
            {
                "id": "clean_missing_values",
                "title": "1. Cek & Bersihkan Missing (344 → 333)",
                "code": inspect.getsource(clean_missing_values),
            },
            {
                "id": "select_features",
                "title": "2. Pakai Langsung 4 Fitur Numerik",
                "code": inspect.getsource(select_features),
            },
            {
                "id": "normalize_features",
                "title": (
                    "3. Standarisasi StandardScaler (z-score)"
                    if is_zscore
                    else "3. Normalisasi MinMaxScaler [0, 1]"
                ),
                "code": inspect.getsource(
                    standardize_zscore if is_zscore else normalize_minmax
                ),
            },
            {
                "id": "detect_outliers",
                "title": f"4. Deteksi {n_out} Outlier (|z| > {thr_label})",
                "code": inspect.getsource(detect_outliers),
            },
        ]
        return {
            "preprocessing": prep_blocks,
            "linkage": inspect.getsource(compute_linkage_model),
            "pca": inspect.getsource(compute_pca_projection),
        }

    def run_preprocessing_live(
        self, scaler_mode: str = "minmax", outlier_threshold: float = 3.0
    ) -> dict[str, Any]:
        """Jalankan ulang 4 tahap preprocessing secara nyata & ukur durasi eksekusi."""
        mode = "scaled" if scaler_mode == "scaled" else "minmax"
        thr = 2.5 if float(outlier_threshold) < 3.0 else 3.0
        thr_label = "2.5" if thr < 3.0 else "3"

        t0 = time.perf_counter()
        df_c, q = clean_missing_values(self.df_raw)
        t1 = time.perf_counter()
        df_f = select_features(df_c)
        t2 = time.perf_counter()
        X_z = standardize_zscore(df_f)
        if mode == "minmax":
            X_mm = normalize_minmax(df_f)
            scaler_summary = (
                f"MinMaxScaler [0, 1] selesai: min={X_mm.min():.2f}, "
                f"max={X_mm.max():.2f}, std rata-rata={X_mm.std(axis=0).mean():.4f}"
            )
        else:
            scaler_summary = (
                f"StandardScaler selesai: mean={X_z.mean():.4f}, std={X_z.std():.4f}"
            )
        t3 = time.perf_counter()
        out_df = detect_outliers(df_c, X_z, threshold=thr)
        t4 = time.perf_counter()

        return {
            "status": "ok",
            "scaler_mode": mode,
            "outlier_threshold": thr,
            "total_ms": round((t4 - t0) * 1000, 2),
            "stages": [
                {
                    "id": "clean_missing_values",
                    "duration_ms": round((t1 - t0) * 1000, 2),
                    "summary": (
                        f"{q['n_rows_raw']} baris → {q['n_rows_clean']} lengkap "
                        f"({q['missing_rows']} baris missing dihapus, duplikat={q['dup_rows']})"
                    ),
                },
                {
                    "id": "select_features",
                    "duration_ms": round((t2 - t1) * 1000, 2),
                    "summary": f"Seluruh {df_f.shape[1]} fitur numerik langsung dipakai (0 fitur redundan dibuang)",
                },
                {
                    "id": "normalize_features",
                    "duration_ms": round((t3 - t2) * 1000, 2),
                    "summary": scaler_summary,
                },
                {
                    "id": "detect_outliers",
                    "duration_ms": round((t4 - t3) * 1000, 2),
                    "summary": (
                        f"{len(out_df)} penguin outlier (|z| > {thr_label}) terdeteksi"
                        + (" — data bersih, aman untuk MinMaxScaler!" if len(out_df) == 0 else " & dipertahankan")
                    ),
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
        res = compute_linkage_model(
            self.X_minmax, method=method, k=k, species_labels=self.species
        )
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
            "ari_species": round(res["ari_species"], 6),
            "cluster_sizes_str": cut["cluster_sizes_str"],
            "n_singletons": cut["n_singletons"],
            "code": self.get_source_code_blocks()["linkage"],
        }

    def build_bootstrap_payload(self) -> dict[str, Any]:
        """Susun seluruh payload JSON untuk 5 slide presentasi Palmer Penguins."""
        buf = io.StringIO()
        self.df_raw.info(buf=buf)
        info_text = buf.getvalue()

        desc_df = self.df[FEATURES].describe().T
        describe_rows = []
        for feat, row in desc_df.iterrows():
            describe_rows.append(
                {
                    "feature": feat,
                    "label": FEATURE_LABELS[feat],
                    "count": int(row["count"]),
                    "mean": round(float(row["mean"]), 2),
                    "std": round(float(row["std"]), 2),
                    "min": round(float(row["min"]), 2),
                    "q25": round(float(row["25%"]), 2),
                    "median": round(float(row["50%"]), 2),
                    "q75": round(float(row["75%"]), 2),
                    "max": round(float(row["max"]), 2),
                }
            )

        raw_rows = []
        for idx, row in self.df.iterrows():
            raw_rows.append(
                {
                    "id": int(idx) + 1,
                    "species": row["species"],
                    "island": row["island"],
                    "sex": row["sex"],
                    "bill_length": round(float(row["bill_length_mm"]), 1),
                    "bill_depth": round(float(row["bill_depth_mm"]), 1),
                    "flipper_length": round(float(row["flipper_length_mm"]), 1),
                    "body_mass": int(round(float(row["body_mass_g"]))),
                }
            )

        scaler_compare = []
        for j, feat in enumerate(FEATURES):
            raw_col = self.df[feat].values
            mm_col = self.X_minmax[:, j]
            z_col = self.X_zscore[:, j]
            mm_q25, mm_q75 = np.percentile(mm_col, [25, 75])
            scaler_compare.append(
                {
                    "feature": feat,
                    "label": FEATURE_LABELS[feat],
                    "raw_mean": round(float(raw_col.mean()), 2),
                    "raw_std": round(float(raw_col.std(ddof=1)), 2),
                    "raw_min": round(float(raw_col.min()), 2),
                    "raw_max": round(float(raw_col.max()), 2),
                    "minmax_mean": round(float(mm_col.mean()), 4),
                    "minmax_std": round(float(mm_col.std(ddof=0)), 4),
                    "minmax_min": round(float(mm_col.min()), 3),
                    "minmax_max": round(float(mm_col.max()), 3),
                    "minmax_q25": round(float(mm_q25), 3),
                    "minmax_q75": round(float(mm_q75), 3),
                    "minmax_iqr": round(float(mm_q75 - mm_q25), 3),
                    "scaled_mean": round(float(z_col.mean()), 4),
                    "scaled_std": round(float(z_col.std(ddof=0)), 4),
                    "scaled_min": round(float(z_col.min()), 3),
                    "scaled_max": round(float(z_col.max()), 3),
                }
            )

        def _serialize_outliers(out_df: pd.DataFrame, threshold: float) -> list[dict[str, Any]]:
            rows = []
            for _, row in out_df.iterrows():
                extremes = [
                    {"feature": FEATURE_LABELS[f], "z": round(float(row[f]), 2)}
                    for f in FEATURES
                    if abs(float(row[f])) > threshold
                ]
                rows.append(
                    {
                        "penguin_id": int(row["penguin_id"]),
                        "species": row["species"],
                        "island": row["island"],
                        "sex": row["sex"],
                        "l2_norm": round(float(row["l2_norm"]), 2),
                        "extremes": extremes,
                    }
                )
            return rows

        outliers_3 = _serialize_outliers(self.outliers_df_3, 3.0)
        outliers_25 = _serialize_outliers(self.outliers_df_25, 2.5)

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
                        "ari_species": c["ari_species"],
                        "n_singletons": c["n_singletons"],
                        "singletons": c["singletons"],
                        "max_cluster_size": c["max_cluster_size"],
                        "min_cluster_size": c["min_cluster_size"],
                        "cluster_sizes_str": c["cluster_sizes_str"],
                        "cluster_sizes": c["cluster_sizes"],
                        "cluster_species": c["cluster_species"],
                    }
                )

        species_counts = {
            str(k): int(v) for k, v in self.df["species"].value_counts().items()
        }
        island_counts = {
            str(k): int(v) for k, v in self.df["island"].value_counts().items()
        }

        return {
            "meta": {
                "title": "Pengaruh Metode Linkage pada Agglomerative Hierarchical Clustering",
                "subtitle": "Dataset Palmer Penguins (333 Penguin Lengkap × 4 Fitur Numerik)",
                "source_url": PALMER_DOCS_URL,
                "source_file": "web_presentasi_penguins/data/penguins_raw.csv",
                "csv_file": "penguins_raw.csv",
                "citation": "Gorman, Williams & Fraser (2014) · Horst et al. (palmerpenguins)",
                "random_state": RANDOM_STATE,
                "palette": CLUSTER_PALETTE,
            },
            "raw": {
                "quality": self.quality,
                "info_text": info_text,
                "describe": describe_rows,
                "rows": raw_rows,
                "features": FEATURES,
                "feature_labels": FEATURE_LABELS,
                "id_columns": ID_COLUMNS,
                "feature_links": FEATURE_DOCS_LINKS,
                "species_counts": species_counts,
                "island_counts": island_counts,
            },
            "preprocessing": {
                "scaler_compare": scaler_compare,
                "outliers_3": outliers_3,
                "n_outliers_3": len(outliers_3),
                "outliers_25": outliers_25,
                "n_outliers_25": len(outliers_25),
            },
            "linkages": self.linkage_payloads,
            "evaluation": eval_rows,
            "code": self.get_source_code_blocks(scaler_mode="minmax", outlier_threshold=3.0),
        }
