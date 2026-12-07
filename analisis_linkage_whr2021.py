"""
Analisis Pengaruh Metode Linkage (Single, Complete, Average, Centroid, Ward)
pada Hierarchical Clustering (Agglomerative) — Dataset World Happiness Report 2021.

Mengacu pada:
- Materi Kuliah Clustering, Pengantar Sains Data (Universitas Pertamina)
- Notebook acuan: https://www.kaggle.com/code/dimitriirfan/indonesia-happiness-report
- Sumber data resmi: https://worldhappiness.report/ed/2021/
  (https://files.worldhappiness.report/WHR21_Data_Figure_2.1.xls)
"""

import io
import os
import warnings
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import requests
import seaborn as sns
from scipy.cluster.hierarchy import (
    cophenet,
    dendrogram,
    fcluster,
    is_monotonic,
    linkage,
)
from scipy.spatial.distance import pdist
from sklearn.decomposition import PCA
from sklearn.metrics import (
    adjusted_rand_score,
    davies_bouldin_score,
    silhouette_score,
)
from sklearn.preprocessing import StandardScaler

warnings.filterwarnings("ignore", category=FutureWarning)
warnings.filterwarnings("ignore", message=".*xlrd engine is deprecated.*")

RANDOM_STATE = 42
np.random.seed(RANDOM_STATE)

BASE_DIR = Path(__file__).resolve().parent
OUT_DIR = BASE_DIR / "output"
OUT_DIR.mkdir(parents=True, exist_ok=True)

RAW_XLS_URL = "https://files.worldhappiness.report/WHR21_Data_Figure_2.1.xls"
RAW_XLS_PATH = BASE_DIR / "WHR21_Data_Figure_2.1.xls"
RAW_CSV_PATH = OUT_DIR / "world_happiness_report_2021_raw.csv"

FEATURES = [
    "Ladder score",
    "Logged GDP per capita",
    "Social support",
    "Healthy life expectancy",
    "Freedom to make life choices",
    "Generosity",
    "Perceptions of corruption",
]

LINKAGE_METHODS = ["single", "complete", "average", "centroid", "ward"]
K_VALUES = [3, 4]


def fetch_raw_data() -> pd.DataFrame:
    """Unduh dataset resmi WHR 2021 jika belum ada, lalu simpan versi CSV mentah."""
    if not RAW_XLS_PATH.exists():
        resp = requests.get(
            RAW_XLS_URL,
            timeout=30,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        resp.raise_for_status()
        RAW_XLS_PATH.write_bytes(resp.content)

    df = pd.read_excel(RAW_XLS_PATH)
    df.to_csv(RAW_CSV_PATH, index=False)
    return df


def save_raw_inspection(df: pd.DataFrame) -> None:
    """Simpan 10 baris pertama, df.info(), dan df.describe()."""
    df.head(10).to_csv(OUT_DIR / "raw_head10.csv", index=False)

    buf = io.StringIO()
    df.info(buf=buf)
    (OUT_DIR / "raw_info.txt").write_text(buf.getvalue(), encoding="utf-8")

    df.describe().T.to_csv(OUT_DIR / "raw_describe.csv")


def preprocess_data(df: pd.DataFrame):
    """Cek missing/duplikat, pilih fitur numerik, standarisasi, dan deteksi outlier."""
    missing_total = int(df.isna().sum().sum())
    dup_rows = int(df.duplicated().sum())
    dup_countries = int(df["Country name"].duplicated().sum())

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(df[FEATURES])

    scaled_df = pd.DataFrame(X_scaled, columns=FEATURES)
    scaled_df.insert(0, "Country name", df["Country name"])
    scaled_df.insert(1, "Regional indicator", df["Regional indicator"])
    scaled_df.to_csv(OUT_DIR / "whr2021_scaled.csv", index=False)

    # Identifikasi outlier berdasarkan |z| > 2.5 pada minimal satu fitur
    z_df = pd.DataFrame(X_scaled, columns=FEATURES)
    z_df["Country name"] = df["Country name"]
    z_df["Regional indicator"] = df["Regional indicator"]
    z_df["l2_norm"] = np.linalg.norm(X_scaled, axis=1)
    outlier_mask = (z_df[FEATURES].abs() > 2.5).any(axis=1)
    outliers = z_df[outlier_mask].sort_values("l2_norm", ascending=False)
    outliers.to_csv(OUT_DIR / "outliers_zscore.csv", index=False)

    prep_summary = {
        "n_rows": len(df),
        "n_cols": df.shape[1],
        "missing_total": missing_total,
        "dup_rows": dup_rows,
        "dup_countries": dup_countries,
        "n_features": len(FEATURES),
        "n_outliers_z25": int(outlier_mask.sum()),
    }
    return X_scaled, scaled_df, outliers, prep_summary


def run_linkage_analysis(df: pd.DataFrame, X_scaled: np.ndarray):
    """Jalankan 5 metode linkage (Euclidean) dan hitung seluruh metrik evaluasi."""
    dist_vec = pdist(X_scaled, metric="euclidean")
    linkage_matrices = {}
    eval_rows = []
    inversion_rows = []
    cluster_assignments = df[["Country name", "Regional indicator"]].copy()
    indo_idx = df[df["Country name"] == "Indonesia"].index[0]
    sea_countries = df[df["Regional indicator"] == "Southeast Asia"][
        "Country name"
    ].tolist()
    indo_rows = []

    for method in LINKAGE_METHODS:
        Z = linkage(X_scaled, method=method, metric="euclidean")
        linkage_matrices[method] = Z
        coph_corr, _ = cophenet(Z, dist_vec)
        mono = bool(is_monotonic(Z))

        diffs = np.diff(Z[:, 2])
        inv_indices = np.where(diffs < 0)[0]
        for idx in inv_indices:
            inversion_rows.append(
                {
                    "method": method,
                    "step_from": int(idx),
                    "step_to": int(idx + 1),
                    "height_from": float(Z[idx, 2]),
                    "height_to": float(Z[idx + 1, 2]),
                    "delta": float(diffs[idx]),
                }
            )

        for k in K_VALUES:
            labels = fcluster(Z, t=k, criterion="maxclust")
            cluster_assignments[f"{method}_k{k}"] = labels

            sil = float(silhouette_score(X_scaled, labels, metric="euclidean"))
            dbi = float(davies_bouldin_score(X_scaled, labels))
            sizes = pd.Series(labels).value_counts().sort_index()
            sizes_str = ", ".join(f"C{cid}:{cnt}" for cid, cnt in sizes.items())
            n_singletons = int((sizes == 1).sum())

            eval_rows.append(
                {
                    "method": method,
                    "k": k,
                    "cophenetic_corr": float(coph_corr),
                    "is_monotonic": mono,
                    "n_inversions": int(len(inv_indices)),
                    "silhouette": sil,
                    "davies_bouldin": dbi,
                    "n_singletons": n_singletons,
                    "max_cluster_size": int(sizes.max()),
                    "min_cluster_size": int(sizes.min()),
                    "cluster_sizes": sizes_str,
                }
            )

            indo_cid = int(labels[indo_idx])
            indo_members = df.loc[labels == indo_cid, "Country name"].tolist()
            indo_sea = [c for c in sea_countries if c in indo_members]
            indo_mean_ladder = float(df.loc[labels == indo_cid, "Ladder score"].mean())
            indo_rows.append(
                {
                    "method": method,
                    "k": k,
                    "indonesia_cluster": f"C{indo_cid}",
                    "cluster_size": len(indo_members),
                    "cluster_mean_ladder": round(indo_mean_ladder, 4),
                    "sea_countries_in_cluster": ", ".join(indo_sea),
                    "n_sea_in_cluster": len(indo_sea),
                }
            )

    eval_df = pd.DataFrame(eval_rows)
    eval_df.to_csv(OUT_DIR / "evaluasi_linkage.csv", index=False)

    inv_df = pd.DataFrame(inversion_rows)
    inv_df.to_csv(OUT_DIR / "centroid_inversions.csv", index=False)

    indo_df = pd.DataFrame(indo_rows)
    indo_df.to_csv(OUT_DIR / "indonesia_clusters.csv", index=False)

    cluster_assignments.to_csv(OUT_DIR / "hasil_clustering_whr2021.csv", index=False)

    # Hitung ARI matrix antar metode untuk k=3 dan k=4
    ari_matrices = {}
    for k in K_VALUES:
        mat = pd.DataFrame(
            index=LINKAGE_METHODS, columns=LINKAGE_METHODS, dtype=float
        )
        for m1 in LINKAGE_METHODS:
            for m2 in LINKAGE_METHODS:
                mat.loc[m1, m2] = adjusted_rand_score(
                    cluster_assignments[f"{m1}_k{k}"],
                    cluster_assignments[f"{m2}_k{k}"],
                )
        ari_matrices[k] = mat
        mat.to_csv(OUT_DIR / f"ari_matrix_k{k}.csv")

    return (
        linkage_matrices,
        eval_df,
        inv_df,
        indo_df,
        cluster_assignments,
        ari_matrices,
    )


def plot_dendrograms_2x3(linkage_matrices: dict, eval_df: pd.DataFrame) -> None:
    """Plot 5 dendrogram metode linkage + panel ringkasan metrik dalam 1 figure 2x3."""
    fig, axes = plt.subplots(2, 3, figsize=(21, 12), dpi=200)
    axes_flat = axes.flatten()

    titles = {
        "single": "Single Linkage (Minimum)",
        "complete": "Complete Linkage (Maximum)",
        "average": "Average Linkage (UPGMA)",
        "centroid": "Centroid Linkage (Non-monotonic)",
        "ward": "Ward's Linkage (Minimum Variance)",
    }

    for i, method in enumerate(LINKAGE_METHODS):
        ax = axes_flat[i]
        Z = linkage_matrices[method]
        row_k3 = eval_df[(eval_df["method"] == method) & (eval_df["k"] == 3)].iloc[0]

        cut_k3 = float((Z[-3, 2] + Z[-2, 2]) / 2.0)
        cut_k4 = float((Z[-4, 2] + Z[-3, 2]) / 2.0)

        dendrogram(
            Z,
            ax=ax,
            no_labels=True,
            color_threshold=cut_k4,
            above_threshold_color="#4B5563",
        )
        ax.axhline(
            cut_k3,
            color="#DC2626",
            linestyle="--",
            linewidth=1.5,
            label=f"Cut k=3 (h={cut_k3:.2f})",
        )
        ax.axhline(
            cut_k4,
            color="#2563EB",
            linestyle=":",
            linewidth=1.8,
            label=f"Cut k=4 (h={cut_k4:.2f})",
        )
        mono_txt = "Monotonic" if row_k3["is_monotonic"] else f"Non-monotonic ({row_k3['n_inversions']} inv.)"
        ax.set_title(
            f"{titles[method]}\nCophenetic r = {row_k3['cophenetic_corr']:.4f} | {mono_txt}",
            fontsize=12,
            fontweight="bold",
            pad=8,
        )
        ax.set_xlabel("149 Negara (urut dendrogram)", fontsize=10)
        ax.set_ylabel("Jarak Euclidean / Merge Height", fontsize=10)
        ax.legend(loc="upper right", fontsize=9, frameon=True)
        ax.grid(axis="y", alpha=0.25)

    # Panel ke-6: Ringkasan Cophenetic Correlation & Silhouette (k=3, k=4)
    ax_sum = axes_flat[5]
    x_pos = np.arange(len(LINKAGE_METHODS))
    width = 0.25

    coph_vals = [
        eval_df[(eval_df["method"] == m) & (eval_df["k"] == 3)][
            "cophenetic_corr"
        ].values[0]
        for m in LINKAGE_METHODS
    ]
    sil_k3 = [
        eval_df[(eval_df["method"] == m) & (eval_df["k"] == 3)][
            "silhouette"
        ].values[0]
        for m in LINKAGE_METHODS
    ]
    sil_k4 = [
        eval_df[(eval_df["method"] == m) & (eval_df["k"] == 4)][
            "silhouette"
        ].values[0]
        for m in LINKAGE_METHODS
    ]

    b1 = ax_sum.bar(x_pos - width, coph_vals, width, label="Cophenetic Corr.", color="#0F766E")
    b2 = ax_sum.bar(x_pos, sil_k3, width, label="Silhouette (k=3)", color="#DC2626")
    b3 = ax_sum.bar(x_pos + width, sil_k4, width, label="Silhouette (k=4)", color="#2563EB")

    for bars in (b1, b2, b3):
        for bar in bars:
            h = bar.get_height()
            ax_sum.text(
                bar.get_x() + bar.get_width() / 2,
                h + 0.015,
                f"{h:.2f}",
                ha="center",
                va="bottom",
                fontsize=8,
            )

    ax_sum.set_xticks(x_pos)
    ax_sum.set_xticklabels([m.capitalize() for m in LINKAGE_METHODS], fontsize=10)
    ax_sum.set_ylim(0, 0.85)
    ax_sum.set_ylabel("Skor Metrik", fontsize=10)
    ax_sum.set_title(
        "Perbandingan Cophenetic Correlation & Silhouette",
        fontsize=12,
        fontweight="bold",
        pad=8,
    )
    ax_sum.legend(loc="upper right", fontsize=9)
    ax_sum.grid(axis="y", alpha=0.25)

    fig.suptitle(
        "Dendrogram Agglomerative Hierarchical Clustering (5 Metode Linkage, Jarak Euclidean)\nDataset World Happiness Report 2021 (n = 149 Negara, 7 Fitur Terstandarisasi)",
        fontsize=15,
        fontweight="bold",
        y=0.98,
    )
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(OUT_DIR / "fig1_dendrogram_2x3.png", dpi=200)
    plt.close(fig)


def plot_evaluation_metrics(eval_df: pd.DataFrame) -> None:
    """Plot perbandingan Silhouette, DBI, Cophenetic, dan ukuran cluster k=3 vs k=4."""
    fig, axes = plt.subplots(1, 3, figsize=(18, 5.5), dpi=200)
    x = np.arange(len(LINKAGE_METHODS))
    w = 0.35

    # 1. Silhouette
    s3 = [eval_df[(eval_df["method"] == m) & (eval_df["k"] == 3)]["silhouette"].values[0] for m in LINKAGE_METHODS]
    s4 = [eval_df[(eval_df["method"] == m) & (eval_df["k"] == 4)]["silhouette"].values[0] for m in LINKAGE_METHODS]
    axes[0].bar(x - w / 2, s3, w, label="k = 3", color="#DC2626")
    axes[0].bar(x + w / 2, s4, w, label="k = 4", color="#2563EB")
    axes[0].set_title("Silhouette Coefficient (Lebih tinggi lebih baik)", fontweight="bold")
    axes[0].set_xticks(x)
    axes[0].set_xticklabels([m.capitalize() for m in LINKAGE_METHODS])
    axes[0].set_ylim(0, 0.42)
    axes[0].legend()
    axes[0].grid(axis="y", alpha=0.25)
    for i, (v3, v4) in enumerate(zip(s3, s4)):
        axes[0].text(i - w / 2, v3 + 0.008, f"{v3:.3f}", ha="center", fontsize=8)
        axes[0].text(i + w / 2, v4 + 0.008, f"{v4:.3f}", ha="center", fontsize=8)

    # 2. Davies-Bouldin Index
    d3 = [eval_df[(eval_df["method"] == m) & (eval_df["k"] == 3)]["davies_bouldin"].values[0] for m in LINKAGE_METHODS]
    d4 = [eval_df[(eval_df["method"] == m) & (eval_df["k"] == 4)]["davies_bouldin"].values[0] for m in LINKAGE_METHODS]
    axes[1].bar(x - w / 2, d3, w, label="k = 3", color="#EA580C")
    axes[1].bar(x + w / 2, d4, w, label="k = 4", color="#0284C7")
    axes[1].set_title("Davies-Bouldin Index (Lebih rendah lebih baik)", fontweight="bold")
    axes[1].set_xticks(x)
    axes[1].set_xticklabels([m.capitalize() for m in LINKAGE_METHODS])
    axes[1].set_ylim(0, 1.45)
    axes[1].legend()
    axes[1].grid(axis="y", alpha=0.25)
    for i, (v3, v4) in enumerate(zip(d3, d4)):
        axes[1].text(i - w / 2, v3 + 0.02, f"{v3:.3f}", ha="center", fontsize=8)
        axes[1].text(i + w / 2, v4 + 0.02, f"{v4:.3f}", ha="center", fontsize=8)

    # 3. Max Cluster Size (%) untuk melihat efek chaining vs keseimbangan
    m3 = [eval_df[(eval_df["method"] == m) & (eval_df["k"] == 3)]["max_cluster_size"].values[0] for m in LINKAGE_METHODS]
    m4 = [eval_df[(eval_df["method"] == m) & (eval_df["k"] == 4)]["max_cluster_size"].values[0] for m in LINKAGE_METHODS]
    axes[2].bar(x - w / 2, m3, w, label="k = 3", color="#7C3AED")
    axes[2].bar(x + w / 2, m4, w, label="k = 4", color="#0D9488")
    axes[2].axhline(149, color="gray", linestyle="--", linewidth=1, alpha=0.6, label="Total (149)")
    axes[2].set_title("Ukuran Cluster Terbesar (Indikator Chaining)", fontweight="bold")
    axes[2].set_xticks(x)
    axes[2].set_xticklabels([m.capitalize() for m in LINKAGE_METHODS])
    axes[2].set_ylim(0, 165)
    axes[2].legend()
    axes[2].grid(axis="y", alpha=0.25)
    for i, (v3, v4) in enumerate(zip(m3, m4)):
        axes[2].text(i - w / 2, v3 + 2.5, f"{v3}", ha="center", fontsize=8)
        axes[2].text(i + w / 2, v4 + 2.5, f"{v4}", ha="center", fontsize=8)

    fig.suptitle(
        "Evaluasi Kuantitatif Pengaruh Metode Linkage (k = 3 dan k = 4)",
        fontsize=14,
        fontweight="bold",
        y=1.02,
    )
    plt.tight_layout()
    fig.savefig(OUT_DIR / "fig2_evaluasi_linkage.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


def plot_ari_heatmaps(ari_matrices: dict) -> None:
    """Plot matriks Adjusted Rand Index antar metode linkage untuk k=3 dan k=4."""
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.2), dpi=200)
    for ax, k in zip(axes, K_VALUES):
        mat = ari_matrices[k].copy()
        mat.index = [m.capitalize() for m in mat.index]
        mat.columns = [m.capitalize() for m in mat.columns]
        sns.heatmap(
            mat,
            annot=True,
            fmt=".3f",
            cmap="YlGnBu",
            vmin=0.0,
            vmax=1.0,
            square=True,
            ax=ax,
            cbar_kws={"shrink": 0.8},
        )
        ax.set_title(f"Adjusted Rand Index (ARI) — k = {k}", fontweight="bold", fontsize=12)
    fig.suptitle(
        "Kesepakatan Partisi Cluster Antar Metode Linkage (ARI)",
        fontsize=14,
        fontweight="bold",
        y=1.02,
    )
    plt.tight_layout()
    fig.savefig(OUT_DIR / "fig3_ari_heatmaps.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


def plot_pca_clusters(df: pd.DataFrame, X_scaled: np.ndarray, cluster_assignments: pd.DataFrame) -> None:
    """Proyeksi PCA 2D untuk memvisualisasikan bentuk cluster (k=4) dan posisi Indonesia."""
    pca = PCA(n_components=2, random_state=RANDOM_STATE)
    coords = pca.fit_transform(X_scaled)
    var_exp = pca.explained_variance_ratio_ * 100

    fig, axes = plt.subplots(2, 3, figsize=(20, 11.5), dpi=200)
    axes_flat = axes.flatten()
    palette = ["#2563EB", "#16A34A", "#F59E0B", "#DC2626", "#9333EA"]

    highlight_countries = ["Indonesia", "Afghanistan", "Rwanda", "Finland", "Singapore"]

    for i, method in enumerate(LINKAGE_METHODS):
        ax = axes_flat[i]
        labs = cluster_assignments[f"{method}_k4"].values
        for cid in sorted(np.unique(labs)):
            mask = labs == cid
            ax.scatter(
                coords[mask, 0],
                coords[mask, 1],
                s=42,
                alpha=0.8,
                color=palette[(cid - 1) % len(palette)],
                label=f"C{cid} (n={mask.sum()})",
                edgecolors="white",
                linewidths=0.4,
            )

        for cname in highlight_countries:
            idx = df[df["Country name"] == cname].index[0]
            cid = int(labs[idx])
            cluster_color = palette[(cid - 1) % len(palette)]
            marker = "*" if cname == "Indonesia" else "D"
            size = 180 if cname == "Indonesia" else 65
            ax.scatter(
                coords[idx, 0],
                coords[idx, 1],
                s=size,
                marker=marker,
                color=cluster_color,
                edgecolors="black",
                linewidths=1.4,
                zorder=5,
            )
            ax.annotate(
                cname,
                (coords[idx, 0], coords[idx, 1]),
                xytext=(5, 5),
                textcoords="offset points",
                fontsize=8.5,
                fontweight="bold" if cname == "Indonesia" else "normal",
                bbox=dict(boxstyle="round,pad=0.15", fc="white", alpha=0.75, lw=0.5),
            )

        ax.set_title(f"{method.capitalize()} Linkage (k = 4)", fontsize=12, fontweight="bold")
        ax.set_xlabel(f"PC1 ({var_exp[0]:.1f}% var.)", fontsize=9.5)
        ax.set_ylabel(f"PC2 ({var_exp[1]:.1f}% var.)", fontsize=9.5)
        ax.legend(loc="lower left", fontsize=8.5, frameon=True)
        ax.grid(alpha=0.25)

    # Panel ke-6: PCA Feature Loadings Biplot
    ax_load = axes_flat[5]
    loadings = pca.components_.T
    ax_load.axhline(0, color="gray", linewidth=0.8, linestyle="--")
    ax_load.axvline(0, color="gray", linewidth=0.8, linestyle="--")
    custom_offsets = {
        "Ladder score": (0.14, 0.04),
        "Logged GDP per capita": (0.14, -0.14),
        "Social support": (0.16, -0.02),
        "Healthy life expectancy": (0.14, -0.08),
        "Freedom to make life choices": (0.04, 0.06),
        "Generosity": (0.05, 0.04),
        "Perceptions of corruption": (-0.06, -0.06),
    }
    for j, feat in enumerate(FEATURES):
        ax_load.arrow(
            0, 0, loadings[j, 0], loadings[j, 1],
            head_width=0.03, head_length=0.03, fc="#0F766E", ec="#0F766E", linewidth=1.6
        )
        dx, dy = custom_offsets.get(feat, (0.05, 0.05))
        short_name = (
            feat.replace("Freedom to make life choices", "Freedom")
            .replace("Perceptions of corruption", "Corruption")
            .replace("Healthy life expectancy", "Life Expectancy")
            .replace("Logged GDP per capita", "Log GDP")
        )
        ax_load.text(
            loadings[j, 0] + dx,
            loadings[j, 1] + dy,
            short_name,
            fontsize=8.5,
            ha="center",
            va="center",
            fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.12", fc="white", alpha=0.8, lw=0.4),
        )
    ax_load.set_xlim(-0.85, 0.90)
    ax_load.set_ylim(-0.85, 0.90)
    ax_load.set_title(
        f"PCA Feature Loadings (Total Var: {var_exp.sum():.1f}%)",
        fontsize=12,
        fontweight="bold",
    )
    ax_load.set_xlabel(f"PC1 ({var_exp[0]:.1f}%)", fontsize=9.5)
    ax_load.set_ylabel(f"PC2 ({var_exp[1]:.1f}%)", fontsize=9.5)
    ax_load.grid(alpha=0.25)

    fig.suptitle(
        "Visualisasi Ruang Fitur PCA 2D pada Pemotongan k = 4 (Menyorot Indonesia & Outlier)",
        fontsize=15,
        fontweight="bold",
        y=0.98,
    )
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(OUT_DIR / "fig4_pca_clusters_k4.png", dpi=200)
    plt.close(fig)


def main() -> None:
    df = fetch_raw_data()
    save_raw_inspection(df)
    X_scaled, _, outliers, prep_summary = preprocess_data(df)
    linkage_matrices, eval_df, inv_df, indo_df, cluster_assignments, ari_matrices = (
        run_linkage_analysis(df, X_scaled)
    )

    plot_dendrograms_2x3(linkage_matrices, eval_df)
    plot_evaluation_metrics(eval_df)
    plot_ari_heatmaps(ari_matrices)
    plot_pca_clusters(df, X_scaled, cluster_assignments)

    # Ringkasan profil rata-rata tiap cluster untuk Ward & Complete (k=4)
    for m in ["complete", "average", "centroid", "ward"]:
        tmp = df.copy()
        tmp["cluster"] = cluster_assignments[f"{m}_k4"]
        prof = tmp.groupby("cluster")[FEATURES].mean().round(4)
        prof["count"] = tmp.groupby("cluster").size()
        prof.to_csv(OUT_DIR / f"profile_{m}_k4.csv")

    print("Preprocessing summary:", prep_summary)
    print("\nEvaluasi Linkage:")
    print(eval_df.to_string(index=False))
    print("\nPosisi Indonesia:")
    print(indo_df.to_string(index=False))
    print(f"\nSemua output tersimpan di: {OUT_DIR}")


if __name__ == "__main__":
    main()
