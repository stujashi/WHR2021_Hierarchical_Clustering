"""
Aplikasi Presentasi Interaktif Lokal & Offline (Flask) — Dataset Palmer Penguins.
Menjalankan komputasi nyata Python (pandas, NumPy, SciPy, scikit-learn) pada
dataset Palmer Penguins (344 baris mentah -> 333 penguin lengkap × 4 fitur numerik).

Jalankan dari root repository:
    python web_presentasi_penguins/app.py
atau dari folder web_presentasi_penguins/:
    python app.py
Lalu buka:
    http://localhost:5001
"""

from __future__ import annotations

import argparse
import os
import sys
import threading
import webbrowser
from pathlib import Path
from urllib.parse import quote

import pandas as pd
from flask import Flask, abort, jsonify, render_template, request, send_file

APP_DIR = Path(__file__).resolve().parent
REPO_ROOT = APP_DIR.parent.resolve()
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from analysis_engine import K_RANGE, LINKAGE_METHODS, PenguinsAnalysisEngine

BLOCKED_TOP_DIRS = {".git", ".venv", "venv", "__pycache__"}
ALLOWED_EXTERNAL_FILES = {
    "Clustering Semester Ganjil 2024 2025.pdf": (
        REPO_ROOT.parent / "Clustering Semester Ganjil 2024 2025.pdf"
    ).resolve(),
}

FILE_DESCRIPTIONS: dict[str, dict[str, str]] = {
    "web_presentasi_penguins/data/penguins_raw.csv": {
        "stage": "Tahap 01 · Data Mentah Palmer Penguins",
        "title": "Dataset Asli Palmer Penguins (344 Baris × 7 Kolom)",
        "summary": (
            "Dataset pengukuran biologis penguin dari Palmer Station, Antartika (Gorman et al., 2014). "
            "Memuat 3 spesies (Adelie, Chinstrap, Gentoo), 3 pulau (Biscoe, Dream, Torgersen), jenis kelamin, "
            "serta 4 fitur numerik inti tanpa kolom redundan."
        ),
        "hint": "Terdapat 11 baris dengan nilai kosong (2 di fitur numerik, 9 di kolom sex) sehingga setelah dropna tersisa 333 baris lengkap.",
    },
    "web_presentasi_penguins/data/penguins_minmax.csv": {
        "stage": "Tahap 02 · Preprocessing Data (MinMaxScaler)",
        "title": "Dataset 4 Fitur Hasil Normalisasi MinMaxScaler [0, 1]",
        "summary": (
            "Matriks akhir 333 penguin × 4 fitur numerik yang seluruhnya dipetakan ke rentang [0, 1] "
            "dengan MinMaxScaler. Karena 0 outlier ekstrem di |z| > 3, rentang [0, 1] merata tanpa penyempitan."
        ),
        "hint": "Data inilah yang menjadi input langsung untuk perhitungan jarak Euclidean dan 5 metode linkage.",
    },
    "web_presentasi_penguins/analysis_engine.py": {
        "stage": "Backend Komputasi · Aplikasi Web Palmer Penguins",
        "title": "Mesin Komputasi Python Aplikasi Presentasi Palmer Penguins",
        "summary": (
            "Modul Python yang menjalankan pembersihan missing value, MinMaxScaler/StandardScaler, deteksi outlier "
            "(|z| > 3 & |z| > 2.5), serta 5 metode Agglomerative Hierarchical Clustering (SciPy pdist, linkage, "
            "cophenet, is_monotonic, fcluster) dan evaluasi Silhouette, DBI, serta ARI spesies."
        ),
        "hint": "Potongan kode di Slide 2 dan Slide 4 diekstrak langsung dari file ini via inspect.getsource().",
    },
    "Clustering Semester Ganjil 2024 2025.pdf": {
        "stage": "Referensi Kuliah · Pengantar Sains Data",
        "title": "Slide Materi Kuliah Clustering (Universitas Pertamina)",
        "summary": (
            "Dokumen PDF materi kuliah Pengantar Sains Data yang menjadi acuan teori konsep Agglomerative "
            "Hierarchical Clustering, 5 kriteria linkage (hal. 43–51), serta pembacaan dendrogram (hal. 52–57)."
        ),
        "hint": "PDF terbuka langsung pada nomor halaman yang dirujuk oleh slide presentasi.",
    },
}


def _get_file_description(clean_rel: str) -> dict[str, str]:
    info = FILE_DESCRIPTIONS.get(clean_rel)
    if info:
        return dict(info)
    name = Path(clean_rel).name
    return {
        "stage": "Arsip Proyek · Palmer Penguins Hierarchical Clustering",
        "title": f"Pratinjau File Proyek: {name}",
        "summary": f"Berkas lokal di lokasi '{clean_rel}' yang ditampilkan langsung dari repository proyek.",
        "hint": "Gunakan tombol 'Buka Raw' atau 'Unduh' di kanan atas untuk mengakses berkas aslinya.",
    }


app = Flask(
    __name__,
    template_folder=str(APP_DIR / "templates"),
    static_folder=str(APP_DIR / "static"),
)
engine = PenguinsAnalysisEngine()
BOOTSTRAP_CACHE = engine.build_bootstrap_payload()


@app.route("/")
def index():
    """Sajikan aplikasi presentasi interaktif 5-slide Palmer Penguins (100% offline)."""
    return render_template("index.html")


@app.route("/api/health")
def api_health():
    """Cek status server lokal."""
    return jsonify(
        {
            "status": "ok",
            "dataset": "palmer_penguins",
            "rows_raw": engine.quality["n_rows_raw"],
            "rows_clean": engine.quality["n_rows_clean"],
            "cols": engine.quality["n_cols"],
            "methods": LINKAGE_METHODS,
        }
    )


@app.route("/api/bootstrap")
def api_bootstrap():
    """Kirim seluruh data, dendrogram, evaluasi, dan kode Python nyata."""
    return jsonify(BOOTSTRAP_CACHE)


@app.route("/api/linkage/<method>")
def api_linkage_method(method: str):
    """Ambil data dendrogram & hasil pemotongan k untuk satu metode linkage."""
    if method not in LINKAGE_METHODS:
        return jsonify({"error": f"Metode tidak dikenal: {method}"}), 400
    k = request.args.get("k", default=3, type=int)
    if k not in K_RANGE:
        return jsonify({"error": "Parameter k harus antara 2 dan 6"}), 400
    payload = engine.linkage_payloads[method]
    return jsonify(
        {
            "method": method,
            "k": k,
            "cophenetic_corr": payload["cophenetic_corr"],
            "is_monotonic": payload["is_monotonic"],
            "n_inversions": payload["n_inversions"],
            "max_height": payload["max_height"],
            "cut": payload["cuts"][str(k)],
        }
    )


@app.route("/api/run/preprocessing", methods=["POST"])
def api_run_preprocessing():
    """Jalankan ulang 4 tahap preprocessing Python secara nyata."""
    body = request.get_json(silent=True) or {}
    scaler_mode = str(body.get("scaler_mode", "minmax")).lower()
    try:
        outlier_threshold = float(body.get("outlier_threshold", 3.0))
    except (TypeError, ValueError):
        outlier_threshold = 3.0
    result = engine.run_preprocessing_live(
        scaler_mode=scaler_mode, outlier_threshold=outlier_threshold
    )
    return jsonify(result)


@app.route("/api/run/linkage", methods=["POST"])
def api_run_linkage():
    """Jalankan ulang komputasi SciPy linkage & fcluster secara nyata."""
    body = request.get_json(silent=True) or {}
    method = str(body.get("method", "ward")).lower()
    k = int(body.get("k", 3))
    try:
        result = engine.run_linkage_live(method=method, k=k)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    return jsonify(result)


def _format_file_size(size_bytes: int) -> str:
    if size_bytes < 1024:
        return f"{size_bytes} B"
    if size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    return f"{size_bytes / (1024 * 1024):.2f} MB"


def _resolve_viewable_file(raw_path: str) -> tuple[Path | None, str, str | None]:
    """Validasi dan petakan path relatif file proyek secara aman."""
    clean = (raw_path or "").strip().replace("\\", "/").lstrip("./")
    if not clean:
        return None, "", "Path file tidak diberikan."

    if clean in ALLOWED_EXTERNAL_FILES:
        ext_path = ALLOWED_EXTERNAL_FILES[clean]
        if ext_path.is_file():
            return ext_path, clean, None
        return None, clean, "File referensi PDF tidak tersedia di komputer ini."

    parts = Path(clean).parts
    if not parts or any(p in {"..", ""} for p in parts) or Path(clean).is_absolute():
        return None, clean, "Path file tidak valid."
    if parts[0] in BLOCKED_TOP_DIRS:
        return None, clean, "Akses ke folder sistem/internal tidak diizinkan."

    candidate = (REPO_ROOT / clean).resolve()
    try:
        candidate.relative_to(REPO_ROOT)
    except ValueError:
        return None, clean, "Path berada di luar direktori proyek."

    if not candidate.is_file():
        return None, clean, f"File tidak ditemukan: {clean}"
    return candidate, clean, None


@app.route("/raw")
def serve_raw_file():
    """Sajikan file asli atau unduhan."""
    rel_path = request.args.get("path", "")
    resolved, _, err = _resolve_viewable_file(rel_path)
    if err or resolved is None:
        abort(404, description=err or "File tidak ditemukan.")
    as_download = request.args.get("download", "").lower() in {"1", "true", "yes"}
    return send_file(resolved, as_attachment=as_download)


@app.route("/view")
def view_file():
    """Halaman tab baru terformat untuk melihat CSV, kode Python, atau PDF."""
    rel_path = request.args.get("path", "")
    page_num = request.args.get("page", type=int)
    resolved, clean_rel, err = _resolve_viewable_file(rel_path)

    if err or resolved is None:
        return (
            render_template(
                "viewer.html",
                error=err or "File tidak ditemukan.",
                rel_path=clean_rel or rel_path,
                file_name=Path(clean_rel or rel_path).name or "File",
                kind="error",
                kind_label="TIDAK TERSEDIA",
                file_size="-",
                raw_url="",
                download_url="",
                meta_items=[],
            ),
            404,
        )

    ext = resolved.suffix.lower()
    stat_size = _format_file_size(resolved.stat().st_size)
    encoded_rel = quote(clean_rel)
    raw_url = f"/raw?path={encoded_rel}"
    download_url = f"/raw?path={encoded_rel}&download=1"

    ctx: dict = {
        "error": None,
        "rel_path": clean_rel,
        "file_name": resolved.name,
        "file_size": stat_size,
        "raw_url": raw_url,
        "download_url": download_url,
        "meta_items": [("Ukuran", stat_size)],
        "page_num": page_num,
        "file_desc": _get_file_description(clean_rel),
    }

    if ext == ".csv":
        df = pd.read_csv(resolved)
        numeric_cols = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
        columns = [str(c) for c in df.columns]
        table_rows = []
        for idx, row in df.iterrows():
            cells = []
            for col in df.columns:
                val = row[col]
                if pd.isna(val):
                    cells.append({"display": "NaN", "raw": "", "is_num": col in numeric_cols})
                elif isinstance(val, float):
                    cells.append(
                        {
                            "display": f"{val:.4f}" if abs(val) < 10 else f"{val:.1f}",
                            "raw": val,
                            "is_num": True,
                        }
                    )
                else:
                    cells.append(
                        {
                            "display": str(val),
                            "raw": val if isinstance(val, (int, float)) else str(val),
                            "is_num": col in numeric_cols,
                        }
                    )
            table_rows.append({"idx": int(idx) + 1, "is_highlight": False, "cells": cells})

        ctx.update(
            {
                "kind": "table",
                "kind_label": "CSV",
                "columns": columns,
                "numeric_cols": set(numeric_cols),
                "table_rows": table_rows,
                "raw_text": resolved.read_text(encoding="utf-8", errors="replace"),
                "meta_items": [
                    ("Baris", f"{len(df):,}"),
                    ("Kolom", str(len(df.columns))),
                    ("Ukuran", stat_size),
                ],
            }
        )
    elif ext == ".py":
        text = resolved.read_text(encoding="utf-8", errors="replace")
        ctx.update(
            {
                "kind": "python",
                "kind_label": "PYTHON",
                "code_text": text,
                "meta_items": [
                    ("Baris Kode", f"{len(text.splitlines()):,}"),
                    ("Ukuran", stat_size),
                ],
            }
        )
    elif ext == ".pdf":
        pdf_src = f"{raw_url}#page={page_num}" if page_num else raw_url
        meta = [("Format", "PDF"), ("Ukuran", stat_size)]
        if page_num:
            meta.insert(0, ("Halaman Acuan", f"hal. {page_num}"))
        ctx.update({"kind": "pdf", "kind_label": "PDF", "pdf_src": pdf_src, "meta_items": meta})
    else:
        text = resolved.read_text(encoding="utf-8", errors="replace")
        ctx.update(
            {
                "kind": "text",
                "kind_label": ext.lstrip(".").upper() or "TEXT",
                "raw_text": text,
                "meta_items": [
                    ("Baris", f"{len(text.splitlines()):,}"),
                    ("Ukuran", stat_size),
                ],
            }
        )

    return render_template("viewer.html", **ctx)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Server presentasi interaktif Palmer Penguins (Agglomerative Hierarchical Clustering)."
    )
    parser.add_argument(
        "--host",
        default=os.environ.get("HOST", "127.0.0.1"),
        help="Host bind address (default: 127.0.0.1 atau env HOST).",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=int(os.environ.get("PORT", "5001")),
        help="Port server lokal (default: 5001 atau env PORT).",
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        default=os.environ.get("FLASK_DEBUG", "").lower() in {"1", "true", "yes"},
        help="Aktifkan mode debug Flask.",
    )
    parser.add_argument(
        "--open",
        dest="open_browser",
        action="store_true",
        help="Buka browser otomatis setelah server siap.",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    display_host = "localhost" if args.host in {"127.0.0.1", "0.0.0.0"} else args.host
    url = f"http://{display_host}:{args.port}"
    print("=" * 68)
    print("Presentasi Interaktif Palmer Penguins — Agglomerative Clustering")
    print(f"Buka di browser: {url}  (100% Lokal & Offline)")
    print("=" * 68)
    if args.open_browser:
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    app.run(host=args.host, port=args.port, debug=args.debug)
