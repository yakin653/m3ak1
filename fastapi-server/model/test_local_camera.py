"""
TEST LOCAL - Traducteur Langue des Signes
Ce programme ouvre ta caméra et utilise le serveur FastAPI pour traduire
"""

import cv2
import requests
import time
import os
import tempfile

# Configuration
API_URL = "http://localhost:8000"  # Ton serveur FastAPI

print("=" * 60)
print("🤟 TEST LOCAL - Traducteur Langue des Signes")
print("=" * 60)
print(f"📡 Connexion au serveur: {API_URL}")
print("👋 Montre tes signes à la caméra")
print("⏸️  Fais une pause de 2 secondes pour valider la phrase")
print("❌ Appuie sur ESC pour quitter")
print("-" * 60)

# Tester si le serveur répond
try:
    response = requests.get(f"{API_URL}/")
    print("✅ Serveur connecté!")
except:
    print("❌ Serveur non disponible! Lance d'abord: uvicorn main:app --reload")
    exit()

# Ouvrir la caméra
cap = cv2.VideoCapture(0)

if not cap.isOpened():
    print("❌ Caméra non trouvée!")
    exit()

print("✅ Caméra ouverte!")
print("-" * 60)

# Variables pour la phrase
phrase_en_cours = ""
dernier_mot = ""
temps_dernier_mot = time.time()

while True:
    ret, frame = cap.read()
    if not ret:
        break
    
    # Effet miroir
    frame = cv2.flip(frame, 1)
    h, w = frame.shape[:2]
    
    # Sauvegarder l'image temporairement
    with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as f:
        temp_path = f.name
        cv2.imwrite(temp_path, frame)
    
    # Envoyer au serveur pour analyse
    try:
        with open(temp_path, 'rb') as f:
            files = {'file': ('image.jpg', f, 'image/jpeg')}
            response = requests.post(f"{API_URL}/api/lsf/analyser", files=files)
        
        if response.status_code == 200:
            resultat = response.json()
            
            # Afficher les signes détectés
            if resultat['signes']:
                for signe in resultat['signes']:
                    mot = signe['mot']
                    cv2.putText(frame, f"👉 {mot}", (50, 150), 
                               cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
            
            # Mise à jour de la phrase
            if resultat['dernier_mot_ajoute']:
                nouveau_mot = resultat['dernier_mot_ajoute']['mot']
                print(f"➕ Mot ajouté: {nouveau_mot}")
            
            # Phrase terminée (pause de 2 secondes)
            if resultat['phrase_terminee']:
                phrase = resultat['phrase_terminee']
                print(f"\n🔊 PHRASE COMPLÈTE: {phrase}")
                print(f"🗣️  L'ordinateur DIT: {phrase}")
                print("-" * 40)
            
            # Mise à jour de l'affichage
            phrase_en_cours = resultat['phrase_en_cours']
    
    except Exception as e:
        print(f"⚠️ Erreur: {e}")
    
    # Nettoyer le fichier temporaire
    os.unlink(temp_path)
    
    # Interface
    cv2.rectangle(frame, (10, 10), (w-10, 70), (0, 0, 0), -1)
    cv2.rectangle(frame, (10, 10), (w-10, 70), (0, 255, 0), 2)
    
    if phrase_en_cours:
        cv2.putText(frame, phrase_en_cours, (20, 45),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
    else:
        cv2.putText(frame, "Fais un signe...", (20, 45),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.8, (150, 150, 150), 2)
    
    cv2.imshow('Test Local - Traducteur LSF', frame)
    
    if cv2.waitKey(1) & 0xFF == 27:  # ESC
        break

cap.release()
cv2.destroyAllWindows()
print("\n👋 Test terminé!")