# test_simple.py - Test direct depuis le dossier model
import sys
import os
sys.path.append(os.path.dirname(__file__))  # Ajoute le dossier courant au chemin

import cv2
import time
from sign_language_traductor.traducteur import traducteur

print("🎯 TEST PHRASES COMPLÈTES")
print("=" * 50)
print("📁 Dossier courant:", os.getcwd())
print("📁 Module trouvé dans: sign_language_traductor/")
print("-" * 50)

# Vérifier que le module est accessible
try:
    print("✅ Module chargé avec succès!")
except:
    print("❌ Erreur de chargement")
    exit()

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
    
    # Miroir
    frame = cv2.flip(frame, 1)
    
    # Convertir l'image en bytes
    _, buffer = cv2.imencode('.jpg', frame)
    image_bytes = buffer.tobytes()
    
    # Analyser
    resultat = traducteur.analyser_image(image_bytes)
    
    # Afficher les résultats
    if resultat["dernier_mot"]:
        print(f"📝 Phrase: {resultat['phrase_en_cours']}")
    
    if resultat["phrase_terminee"]:
        print(f"\n🔊 PHRASE COMPLÈTE: {resultat['phrase_terminee']}\n")
    
    # Interface
    h, w = frame.shape[:2]
    cv2.rectangle(frame, (10, 10), (w-10, 70), (0, 0, 0), -1)
    cv2.rectangle(frame, (10, 10), (w-10, 70), (0, 255, 0), 2)
    
    if resultat['phrase_en_cours']:
        cv2.putText(frame, resultat['phrase_en_cours'], (20, 45),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
    else:
        cv2.putText(frame, "Fais un signe...", (20, 45),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.8, (150, 150, 150), 2)
    
    cv2.imshow('Test Phrases - LSF', frame)
    
    if cv2.waitKey(1) & 0xFF == 27:
        break

cap.release()
cv2.destroyAllWindows()
print("\n👋 Test terminé!")