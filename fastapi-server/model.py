import numpy as np
from sklearn.ensemble import RandomForestClassifier
import joblib
import os

MODEL_PATH = "difficulty_model.pkl"

def train_model():
    # Fake training data (à remplacer plus tard par vraies données)
    X = np.array([
        [0.9, 2, 5],
        [0.7, 3, 4],
        [0.4, 5, 2],
        [0.2, 6, 1],
        [0.8, 1, 6],
        [0.3, 7, 1],
    ])

    y = np.array([3, 2, 1, 1, 3, 1])  # difficulté recommandée

    model = RandomForestClassifier()
    model.fit(X, y)

    joblib.dump(model, MODEL_PATH)
    return model

def load_model():
    if os.path.exists(MODEL_PATH):
        return joblib.load(MODEL_PATH)
    else:
        return train_model()