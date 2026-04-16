"""
API Flask — charge les modèles depuis ./modeles/ et expose POST /predict.

Variables d'environnement :
  MODELS_DIR  : chemin vers le dossier des modèles (défaut : ./modeles)
  PORT        : port d'écoute (défaut : 5000), utilisé aussi par gunicorn via le shell Docker
"""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Any

import numpy as np
from flask import Flask, jsonify, request

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

BASE_DIR = Path(__file__).resolve().parent
MODELS_DIR = Path(os.environ.get("MODELS_DIR", BASE_DIR / "modeles"))

SUPPORTED_EXTENSIONS = {".pkl", ".joblib", ".h5", ".keras"}

_loaded_models: dict[str, tuple[str, Any]] = {}


def discover_model_files() -> dict[str, Path]:
    """Retourne {stem: path} pour chaque fichier modèle dans MODELS_DIR."""
    found: dict[str, Path] = {}
    if not MODELS_DIR.is_dir():
        logger.warning("Dossier modèles introuvable : %s", MODELS_DIR)
        return found
    for f in sorted(MODELS_DIR.iterdir()):
        if not f.is_file():
            continue
        if f.suffix.lower() not in SUPPORTED_EXTENSIONS:
            continue
        key = f.stem
        if key in found:
            logger.warning("Deux fichiers pour le même nom '%s' — on garde %s", key, f.name)
        found[key] = f
    return found


DISCOVERED: dict[str, Path] = discover_model_files()


def refresh_discovered() -> dict[str, Path]:
    """Rescanne modeles/ (nouveaux fichiers visibles sans redémarrer le serveur)."""
    global DISCOVERED
    DISCOVERED = discover_model_files()
    for k in list(_loaded_models.keys()):
        if k not in DISCOVERED:
            del _loaded_models[k]
    return DISCOVERED


def load_model(model_key: str) -> tuple[str, Any]:
    """Charge (ou récupère du cache) un modèle. Retourne ('sklearn'|'keras', objet)."""
    if model_key in _loaded_models:
        return _loaded_models[model_key]
    path = DISCOVERED.get(model_key)
    if path is None:
        raise KeyError(model_key)
    ext = path.suffix.lower()
    if ext in (".pkl", ".joblib"):
        import joblib

        obj = joblib.load(path)
        _loaded_models[model_key] = ("sklearn", obj)
        logger.info("Modèle sklearn chargé : %s (%s)", model_key, path.name)
    elif ext in (".h5", ".keras"):
        import tensorflow as tf

        obj = tf.keras.models.load_model(path)
        _loaded_models[model_key] = ("keras", obj)
        logger.info("Modèle Keras chargé : %s (%s)", model_key, path.name)
    else:
        raise ValueError(f"Extension non supportée : {ext}")
    return _loaded_models[model_key]


def _to_numpy(features: Any) -> np.ndarray:
    arr = np.asarray(features, dtype=np.float32)
    if arr.ndim == 1:
        arr = arr.reshape(1, -1)
    return arr


@app.route("/health", methods=["GET"])
def health():
    d = refresh_discovered()
    return jsonify(
        {
            "status": "ok",
            "models_dir": str(MODELS_DIR.resolve()),
            "available_models": list(d.keys()),
        }
    )


@app.route("/models", methods=["GET"])
def list_models():
    d = refresh_discovered()
    return jsonify({"models": list(d.keys())})


@app.route("/predict", methods=["POST"])
def predict():
    """
    Corps JSON attendu :
      - "model" (optionnel) : clé du fichier sans extension (ex. mon_modele pour mon_modele.pkl)
      - "features" : liste 2D [[x1,x2,...], ...]  OU  "input" : liste 1D ou 2D

    Réponse : { "model", "predictions", éventuellement "probabilities" (sklearn avec predict_proba) }
    """
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Corps JSON obligatoire"}), 400

    refresh_discovered()
    if not DISCOVERED:
        return (
            jsonify(
                {
                    "error": "Aucun modèle trouvé. Placez des .pkl, .joblib, .h5 ou .keras dans modeles/.",
                    "models_dir": str(MODELS_DIR.resolve()),
                }
            ),
            503,
        )

    model_key = data.get("model")
    if model_key is None:
        model_key = sorted(DISCOVERED.keys())[0]

    try:
        kind, model = load_model(str(model_key))
    except KeyError:
        return (
            jsonify(
                {
                    "error": f"Modèle inconnu : {model_key}",
                    "available": list(DISCOVERED.keys()),
                }
            ),
            400,
        )

    raw = data.get("features")
    if raw is None:
        raw = data.get("input")
    if raw is None:
        return jsonify({"error": "Fournissez 'features' (matrice) ou 'input' (vecteur ou matrice)"}), 400

    try:
        X = _to_numpy(raw)
    except Exception as e:
        return jsonify({"error": f"Données numériques invalides : {e}"}), 400

    try:
        if kind == "sklearn":
            out: dict[str, Any] = {"model": model_key, "predictions": model.predict(X).tolist()}
            if hasattr(model, "predict_proba"):
                try:
                    out["probabilities"] = model.predict_proba(X).tolist()
                except Exception:
                    pass
        else:
            preds = model.predict(X, verbose=0)
            out = {"model": model_key, "predictions": np.asarray(preds).tolist()}
    except Exception as e:
        logger.exception("Échec predict")
        return jsonify({"error": str(e), "model": model_key}), 500

    return jsonify(out)


@app.route("/", methods=["GET"])
def index():
    return jsonify(
        {
            "service": "Flask ML API",
            "endpoints": {
                "POST /predict": "JSON { model?, features|input }",
                "GET /models": "liste des modèles",
                "GET /health": "statut",
            },
        }
    )


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=False)
