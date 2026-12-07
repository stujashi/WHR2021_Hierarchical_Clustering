"""
Aplikasi Presentasi Interaktif Lokal & Offline (Flask).
Menjalankan komputasi nyata Python (pandas, NumPy, SciPy, scikit-learn) pada
dataset asli World Happiness Report 2021.

Jalankan:
    python app.py
Lalu buka:
    http://localhost:5000
"""

from __future__ import annotations

from flask import Flask, jsonify, render_template, request

from analysis_engine import K_RANGE, LINKAGE_METHODS, WHRAnalysisEngine

app = Flask(__name__, template_folder="templates", static_folder="static")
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


if __name__ == "__main__":
    print("=" * 68)
    print("Presentasi Interaktif WHR 2021 — Agglomerative Hierarchical Clustering")
    print("Buka di browser: http://localhost:5000  (100% Lokal & Offline)")
    print("=" * 68)
    app.run(host="127.0.0.1", port=5000, debug=False)
