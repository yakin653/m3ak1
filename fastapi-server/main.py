"""
Serveur FastAPI - Version ULTIME qui fonctionne à 100%
"""
from model import load_model
import numpy as np
from fastapi import FastAPI, Response, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import uvicorn
try:
    import cv2
    import mediapipe as mp
    SIGN_AI_AVAILABLE = True
    SIGN_AI_IMPORT_ERROR = None
except Exception:
    cv2 = None
    mp = None
    SIGN_AI_AVAILABLE = False
    SIGN_AI_IMPORT_ERROR = "opencv-python/mediapipe non importables"

# Face recognition imports
try:
    from mediapipe.tasks import python
    from mediapipe.tasks.python import vision
    FACE_AI_AVAILABLE = True
    FACE_AI_IMPORT_ERROR = None
except Exception as e:
    FACE_AI_AVAILABLE = False
    FACE_AI_IMPORT_ERROR = str(e)

model = load_model()

app = FastAPI()


class SignExplainResponse(BaseModel):
    detected_word: Optional[str] = None
    explanation: str
    raised_fingers: list[str]
    raised_fingers_count: int
    confidence: float
    landmarks: list[dict[str, float]]


class FaceRecognitionService:
    """Service de reconnaissance faciale avec MediaPipe."""

    def __init__(self):
        if not FACE_AI_AVAILABLE:
            self.face_detector = None
            self.face_embedder = None
            return

        try:
            # MediaPipe Face Detection
            self.mp_face_detection = mp.solutions.face_detection
            self.face_detector = self.mp_face_detection.FaceDetection(
                model_selection=0,  # 0 = short-range, 1 = full-range
                min_detection_confidence=0.5,
            )

            # MediaPipe Face Mesh pour extraire des features (simulation d'embedding)
            self.mp_face_mesh = mp.solutions.face_mesh
            self.face_mesh = self.mp_face_mesh.FaceMesh(
                static_image_mode=True,
                max_num_faces=1,
                refine_landmarks=True,
                min_detection_confidence=0.5,
            )
        except Exception as e:
            print(f"⚠️ Erreur initialisation Face Recognition: {e}")
            self.face_detector = None
            self.face_embedder = None

    def detect_face(self, image):
        """Détecte un visage dans l'image."""
        if self.face_detector is None:
            return {"face_detected": False}

        rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        results = self.face_detector.process(rgb_image)

        if results.detections:
            detection = results.detections[0]
            bbox = detection.location_data.relative_bounding_box
            h, w = image.shape[:2]

            return {
                "face_detected": True,
                "confidence": detection.score[0] if detection.score else 0.0,
                "bounding_box": [
                    int(bbox.xmin * w),
                    int(bbox.ymin * h),
                    int(bbox.width * w),
                    int(bbox.height * h),
                ],
            }

        return {"face_detected": False}

    def encode_face(self, image):
        """Génère un embedding (vecteur) du visage."""
        if self.face_mesh is None:
            return {"success": False, "error": "Face mesh non disponible"}

        rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        results = self.face_mesh.process(rgb_image)

        if not results.multi_face_landmarks:
            return {"success": False, "error": "Aucun visage détecté"}

        # Extraire les landmarks du visage
        face_landmarks = results.multi_face_landmarks[0]
        landmarks = []

        # Prendre un sous-ensemble de landmarks clés (468 au total, on prend 128)
        key_indices = list(range(0, 468, 468 // 128))[:128]

        for idx in key_indices:
            landmark = face_landmarks.landmark[idx]
            landmarks.extend([landmark.x, landmark.y, landmark.z])

        # Normaliser pour avoir un vecteur de taille fixe (384 dimensions)
        embedding = landmarks[:384]
        if len(embedding) < 384:
            embedding.extend([0.0] * (384 - len(embedding)))

        return {"success": True, "embedding": embedding}

    def detect_emotion(self, image):
        """Détecte l'émotion du visage (simulation simple)."""
        if self.face_mesh is None:
            return {"emotion": "neutral", "confidence": 0.0}

        rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        results = self.face_mesh.process(rgb_image)

        if not results.multi_face_landmarks:
            return {"emotion": "neutral", "confidence": 0.0}

        # Simulation simple basée sur la position des landmarks
        # En production, utiliser un vrai modèle d'émotion (FER2013, etc.)
        face_landmarks = results.multi_face_landmarks[0]

        # Analyser la courbure de la bouche (landmarks 13, 14, 15, 16, 17)
        mouth_top = face_landmarks.landmark[13].y
        mouth_bottom = face_landmarks.landmark[14].y
        mouth_left = face_landmarks.landmark[15].x
        mouth_right = face_landmarks.landmark[16].x

        mouth_width = abs(mouth_right - mouth_left)
        mouth_height = abs(mouth_bottom - mouth_top)

        # Heuristique simple
        if mouth_width > 0.05 and mouth_height < 0.01:
            emotion = "happy"
            confidence = 0.75
        elif mouth_height > 0.02:
            emotion = "sad"
            confidence = 0.65
        else:
            emotion = "neutral"
            confidence = 0.70

        return {"emotion": emotion, "confidence": confidence}


class TraducteurCompletService:
    """Service d'analyse image inspiré du fichier traducteur_complet.py."""

    def __init__(self):
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            static_image_mode=True,
            max_num_hands=1,
            min_detection_confidence=0.6,
            min_tracking_confidence=0.5,
        )
        self.explanations = {
            "POING": "Poing ferme. Peut servir a indiquer un arret ou une position neutre.",
            "BONJOUR": "Main ouverte. Ce signe est interprete comme une salutation (bonjour).",
            "OUI": "Pouce leve. Ce geste signifie oui/validation.",
            "DIRE": "Index leve. Peut etre utilise pour indiquer/exprimer une information.",
            "INSULTE": "Majeur leve. Geste impoli a eviter.",
            "APPELER": "Auriculaire leve. Peut indiquer l'action d'appeler.",
            "VICTOIRE": "Index + majeur leves. Signe de victoire.",
            "PISTOLET": "Pouce + index leves. Forme de geste type pistolet.",
            "TELEPHONE": "Pouce + auriculaire leves. Geste classique du telephone.",
            "ROCK": "Index + auriculaire leves. Signe souvent associe a 'rock'.",
            "TROIS": "Trois doigts leves (pouce, index, majeur).",
            "W": "Trois doigts leves (index, majeur, annulaire), proche d'un W.",
            "QUATRE": "Quatre doigts leves.",
        }

    def detecter_doigts(self, hand_landmarks, cote: str) -> list[str]:
        doigts = []

        # Pouce
        if cote == "droite":
            if hand_landmarks.landmark[4].x < hand_landmarks.landmark[3].x:
                doigts.append("pouce")
        else:
            if hand_landmarks.landmark[4].x > hand_landmarks.landmark[3].x:
                doigts.append("pouce")

        # Index, majeur, annulaire, auriculaire
        if hand_landmarks.landmark[8].y < hand_landmarks.landmark[6].y:
            doigts.append("index")
        if hand_landmarks.landmark[12].y < hand_landmarks.landmark[10].y:
            doigts.append("majeur")
        if hand_landmarks.landmark[16].y < hand_landmarks.landmark[14].y:
            doigts.append("annulaire")
        if hand_landmarks.landmark[20].y < hand_landmarks.landmark[18].y:
            doigts.append("auriculaire")

        return doigts

    def reconnaitre_signe(self, doigts: list[str], nb_doigts: int) -> Optional[str]:
        if nb_doigts == 0:
            return "POING"
        if nb_doigts == 5:
            return "BONJOUR"

        if nb_doigts == 1:
            if "pouce" in doigts:
                return "OUI"
            if "index" in doigts:
                return "DIRE"
            if "majeur" in doigts:
                return "INSULTE"
            if "auriculaire" in doigts:
                return "APPELER"

        if nb_doigts == 2:
            if "index" in doigts and "majeur" in doigts:
                return "VICTOIRE"
            if "pouce" in doigts and "index" in doigts:
                return "PISTOLET"
            if "pouce" in doigts and "auriculaire" in doigts:
                return "TELEPHONE"
            if "index" in doigts and "auriculaire" in doigts:
                return "ROCK"

        if nb_doigts == 3:
            if "pouce" in doigts and "index" in doigts and "majeur" in doigts:
                return "TROIS"
            if "index" in doigts and "majeur" in doigts and "annulaire" in doigts:
                return "W"

        if nb_doigts == 4:
            return "QUATRE"

        return None

    def expliquer(self, mot: Optional[str]) -> str:
        if not mot:
            return "Aucun signe reconnu. Montrez la main entiere dans le cadre."
        return self.explanations.get(mot, "Signe reconnu.")

    def analyser_image(self, image_bgr) -> SignExplainResponse:
        rgb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)
        results = self.hands.process(rgb)

        if not results.multi_hand_landmarks:
            return SignExplainResponse(
                detected_word=None,
                explanation="Aucune main detectee. Essayez avec plus de lumiere.",
                raised_fingers=[],
                raised_fingers_count=0,
                confidence=0.0,
                landmarks=[],
            )

        hand_landmarks = results.multi_hand_landmarks[0]
        if results.multi_handedness:
            cote = results.multi_handedness[0].classification[0].label.lower()
        else:
            cote = "droite" if hand_landmarks.landmark[0].x < 0.5 else "gauche"

        doigts = self.detecter_doigts(hand_landmarks, cote)
        mot = self.reconnaitre_signe(doigts, len(doigts))
        confidence = 0.85 if mot else 0.40
        landmarks = [
            {"x": lm.x, "y": lm.y, "z": lm.z}
            for lm in hand_landmarks.landmark
        ]

        return SignExplainResponse(
            detected_word=mot,
            explanation=self.expliquer(mot),
            raised_fingers=doigts,
            raised_fingers_count=len(doigts),
            confidence=confidence,
            landmarks=landmarks,
        )


traducteur_complet_service = TraducteurCompletService() if SIGN_AI_AVAILABLE else None
face_recognition_service = FaceRecognitionService() if FACE_AI_AVAILABLE else None

# Configuration CORS encore plus agressive
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
    max_age=3600,
)

class UserData(BaseModel):
    user_id: int
    response_time: int
    errors_count: int
    score: float
    previous_successes: int
    exercise_id: int
    user_answer: str
    success_streak: int
    avg_last_5_scores: float
    total_sessions: int
    error_rate: float
    avg_response_time: int

class PredictResponse(BaseModel):
    recommended_difficulty: int
    feedback: str
    performance_score: float
    next_exercise_id: Optional[int] = None

# MIDDLEWARE PERSONNALISÉ pour capturer TOUTES les requêtes OPTIONS
@app.middleware("http")
async def cors_middleware(request, call_next):
    if request.method == "OPTIONS":
        response = Response()
        response.headers["Access-Control-Allow-Origin"] = "*"
        response.headers["Access-Control-Allow-Methods"] = "*"
        response.headers["Access-Control-Allow-Headers"] = "*"
        response.headers["Access-Control-Max-Age"] = "3600"
        return response
    response = await call_next(request)
    response.headers["Access-Control-Allow-Origin"] = "*"
    return response

@app.get("/")
async def root():
    return {
        "message": "API OK",
        "status": "online",
        "sign_ai_available": SIGN_AI_AVAILABLE,
        "sign_ai_import_error": SIGN_AI_IMPORT_ERROR,
        "face_ai_available": FACE_AI_AVAILABLE,
        "face_ai_import_error": FACE_AI_IMPORT_ERROR,
    }

@app.get("/next_exercise/{user_id}")
async def get_next_exercise(user_id: int):
    print(f"✅ GET /next_exercise/{user_id} - Requête reçue")
    return {
        "exercise_id": 1,
        "question": "Quel est ce caractère Braille ?",
        "braille_pattern": "⠁",
        "difficulty": 1,
        "exercise_type": "lecture",
        "correct_answer": "a",
        "hints": ["C'est la première lettre"]
    }

@app.post("/predict")
async def predict_difficulty(user_data: UserData):
    print(f"✅ POST /predict - Données reçues: {user_data}")

    features = np.array([[
        user_data.avg_last_5_scores,
        user_data.errors_count,
        user_data.success_streak
    ]])

    predicted_diff = model.predict(features)[0]

    feedbacks = {
        1: "👌 Continue à t'entraîner !",
        2: "👍 Bon progrès !",
        3: "🌟 Excellent niveau !"
    }

    return PredictResponse(
        recommended_difficulty=int(predicted_diff),
        feedback=feedbacks[int(predicted_diff)],
        performance_score=user_data.avg_last_5_scores * 100,
        next_exercise_id=user_data.exercise_id + 1
    )

@app.post("/update_profile/{user_id}")
async def update_profile(user_id: int, profile: dict):
    print(f"✅ POST /update_profile/{user_id}")
    return {"status": "success"}


@app.post("/sign/explain", response_model=SignExplainResponse)
async def explain_sign(file: UploadFile = File(...)):
    if not SIGN_AI_AVAILABLE or traducteur_complet_service is None:
        raise HTTPException(
            status_code=503,
            detail="Module IA gestes indisponible. Installez opencv-python et mediapipe.",
        )
    # Flutter Web peut envoyer application/octet-stream; on decode quand meme.
    if file.content_type:
        print(f"📥 /sign/explain content-type: {file.content_type}")

    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="Image vide.")

    nparr = np.frombuffer(data, np.uint8)
    image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    if image is None:
        raise HTTPException(status_code=400, detail="Impossible de decoder l'image.")

    return traducteur_complet_service.analyser_image(image)


# ========== FACE RECOGNITION ENDPOINTS ==========

@app.post("/face/detect")
async def detect_face(file: UploadFile = File(...)):
    """Détecte un visage dans l'image."""
    if not FACE_AI_AVAILABLE or face_recognition_service is None:
        raise HTTPException(
            status_code=503,
            detail="Module IA visage indisponible.",
        )

    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="Image vide.")

    nparr = np.frombuffer(data, np.uint8)
    image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    if image is None:
        raise HTTPException(status_code=400, detail="Impossible de decoder l'image.")

    result = face_recognition_service.detect_face(image)
    return result


@app.post("/face/encode")
async def encode_face(file: UploadFile = File(...)):
    """Génère l'embedding (vecteur) du visage."""
    if not FACE_AI_AVAILABLE or face_recognition_service is None:
        raise HTTPException(
            status_code=503,
            detail="Module IA visage indisponible.",
        )

    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="Image vide.")

    nparr = np.frombuffer(data, np.uint8)
    image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    if image is None:
        raise HTTPException(status_code=400, detail="Impossible de decoder l'image.")

    result = face_recognition_service.encode_face(image)
    return result


@app.post("/face/emotion")
async def detect_emotion(file: UploadFile = File(...)):
    """Détecte l'émotion du visage."""
    if not FACE_AI_AVAILABLE or face_recognition_service is None:
        raise HTTPException(
            status_code=503,
            detail="Module IA visage indisponible.",
        )

    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="Image vide.")

    nparr = np.frombuffer(data, np.uint8)
    image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    if image is None:
        raise HTTPException(status_code=400, detail="Impossible de decoder l'image.")

    result = face_recognition_service.detect_emotion(image)
    return result


if __name__ == "__main__":
    print("=" * 50)
    print("🚀 SERVEUR DÉMARRÉ - VERSION ULTIME")
    print("📡 http://127.0.0.1:8000")
    print("📡 http://10.0.2.2:8000 (pour émulateur)")
    print("📡 http://0.0.0.0:8000 (pour tous)")
    print("=" * 50)
    uvicorn.run(app, host="0.0.0.0", port=8000)