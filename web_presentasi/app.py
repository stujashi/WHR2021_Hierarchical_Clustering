"""
Aplikasi Presentasi Interaktif Lokal & Offline (Flask).
Menjalankan komputasi nyata Python (pandas, NumPy, SciPy, scikit-learn) pada
dataset asli World Happiness Report 2021.

Jalankan dari root repository:
    python web_presentasi/app.py
atau dari folder web_presentasi/:
    python app.py
Lalu buka:
    http://localhost:5000
"""

from __future__ import annotations

import argparse
import os
import sys
import threading
import webbrowser
from pathlib import Path

from flask import Flask, jsonify, render_template, request

APP_DIR = Path(__file__).resolve().parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from analysis_engine import K_RANGE, LINKAGE_METHODS, WHRAnalysisEngine

app = Flask(
    __name__,
    template_folder=str(APP_DIR / "templates"),
    static_folder=str(APP_DIR / "static"),
)
engine = WHRAnalysisEngine()
BOOTSTRAP_CACHE = engine.build_bootstrap_payload()


@app.route("/")
def index():
    """Sajikan aplikasi presentasi interaktif 7-slide (100% offline)."""
    return render_template("index.html")


@app.route("/api/health")
def api_health():
    """Cek status server lokal."""
    return jsonify(
        {
            "status": "ok",
            "rows": engine.quality["n_rows"],
            "cols": engine.quality["n_cols"],
            "methods": LINKAGE_METHODS,
        }
    )


@app.route("/api/bootstrap")
def api_bootstrap():
    """Kirim seluruh data, dendrogram, evaluasi, PCA, kesimpulan, dan kode nyata."""
    return jsonify(BOOTSTRAP_CACHE)


@app.route("/api/linkage/<method>")
def api_linkage_method(method: str):
    """Ambil data dendrogram & hasil pemotongan k untuk satu metode linkage."""
    if method not in LINKAGE_METHODS:
        return jsonify({"error": f"Metode tidak dikenal: {method}"}), 400
    k = request.args.get("k", default=4, type=int)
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
    result = engine.run_preprocessing_live()
    return jsonify(result)


@app.route("/api/run/linkage", methods=["POST"])
def api_run_linkage():
    """Jalankan ulang komputasi SciPy linkage & fcluster secara nyata."""
    body = request.get_json(silent=True) or {}
    method = str(body.get("method", "ward")).lower()
    k = int(body.get("k", 4))
    try:
        result = engine.run_linkage_live(method=method, k=k)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    return jsonify(result)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Server presentasi interaktif WHR 2021 (Agglomerative Hierarchical Clustering)."
    )
    parser.add_argument(
        "--host",
        default=os.environ.get("HOST", "127.0.0.1"),
        help="Host bind address (default: 127.0.0.1 atau env HOST).",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=int(os.environ.get("PORT", "5000")),
        help="Port server lokal (default: 5000 atau env PORT).",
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
    print("Presentasi Interaktif WHR 2021 — Agglomerative Hierarchical Clustering")
    print(f"Buka di browser: {url}  (100% Lokal & Offline)")
    print("=" * 68)
    if args.open_browser:
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    app.run(host=args.host, port=args.port, debug=args.debug)
