# test_simple.py (à mettre dans model/)
import sys
import os
import cv2
import time

# Ajouter le dossier courant au chemin
sys.path.insert(0, os.path.dirname(__file__))

print("📁 Dossier courant:", os.getcwd())
print("📁 Contenu de sign_language_traductor:", os.listdir('sign_language_traductor'))

# Import avec le bon chemin
from sign_language_traductor.traducteur_complet import traducteur

print("✅ Module importé avec succès!")
print("🎯 TEST PHRASES COMPLÈTES")
print("=" * 50)

cap = cv2.VideoCapture(0)

if not cap.isOpened():
    print("❌ Caméra non trouvée!")
    exit()

print("✅ Caméra ouverte - Fais des signes !")
print("⏱️  Pause de 2 secondes = je parle")
print("❌ ESC pour quitter")
print("-" * 50)

while True:
    ret, frame = cap.read()
    if not ret:
        break
    
    frame = cv2.flip(frame, 1)
    
    # Convertir en bytes
    _, buffer = cv2.imencode('.jpg', frame)
    image_bytes = buffer.tobytes()
    
    # Analyser
    resultat = traducteur.analyser_image(image_bytes)
    
    # Afficher
    if resultat.get("dernier_mot"):
        print(f"📝 {resultat.get('phrase_en_cours', '')}")
    
    if resultat.get("phrase_terminee"):
        print(f"\n🔊 {resultat['phrase_terminee']}\n")
    
    cv2.imshow('Test', frame)
    
    if cv2.waitKey(1) & 0xFF == 27:
        break

cap.release()
cv2.destroyAllWindows()