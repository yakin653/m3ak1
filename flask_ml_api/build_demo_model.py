"""Génère un petit modèle sklearn dans modeles/ pour tester /predict sans rien copier."""

from pathlib import Path

import joblib
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.datasets import load_iris

if __name__ == "__main__":
    base = Path(__file__).resolve().parent
    out_dir = base / "modeles"
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "demo_iris.pkl"

    X, y = load_iris(return_X_y=True)
    clf = LogisticRegression(max_iter=200).fit(X, y)
    joblib.dump(clf, path)
    print(f"OK -> {path}")
    print("4 features attendues (comme Iris). Exemple POST JSON :")
    print('  {"model":"demo_iris","input":[5.1,3.5,1.4,0.2]}')
