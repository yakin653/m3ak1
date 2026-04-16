"""
TRADUCTEUR LANGUE DES SIGNES - VERSION COMPLÈTE
Reconnaît les signes, construit des phrases et les dit à voix haute
"""

import cv2
import mediapipe as mp
import numpy as np
import time
import pyttsx3
import threading
from datetime import datetime
import os

class TraducteurSignes:
    def __init__(self):
        print("🚀 Initialisation du traducteur de langue des signes...")
        
        # ==========================================
        # INITIALISATION MEDIAPIPE
        # ==========================================
        self.mp_hands = mp.solutions.hands
        self.mp_drawing = mp.solutions.drawing_utils
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=2,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.5
        )
        
        # ==========================================
        # INITIALISATION DE LA VOIX
        # ==========================================
        try:
            self.engine = pyttsx3.init()
            self.engine.setProperty('rate', 150)  # Vitesse de parole
            self.engine.setProperty('volume', 1.0)  # Volume max
            
            # Choisir une voix française si disponible
            voix = self.engine.getProperty('voices')
            for v in voix:
                if 'franc' in v.name.lower() or 'french' in v.name.lower():
                    self.engine.setProperty('voice', v.id)
                    print(f"✅ Voix française: {v.name}")
                    break
            print("✅ Synthèse vocale activée")
        except Exception as e:
            print(f"⚠️ Erreur voix: {e}")
            self.engine = None
        
        # ==========================================
        # DICTIONNAIRE COMPLET DES SIGNES
        # ==========================================
        self.dictionnaire = {
            # SALUTATIONS (basé sur nombre de doigts)
            (5,): "BONJOUR",                    # 🖐️ Main ouverte
            (0,): "AU REVOIR",                   # ✊ Poing fermé
            ("pouce", "index"): "SALUT",         # 👈
            
            # RÉPONSES (1 doigt)
            ("pouce",): "OUI",                    # 👍
            ("pouce", "gauche"): "NON",           # 👎 (main gauche)
            ("index", "majeur", "gauche"): "PEUT-ÊTRE",  # 🤷
            
            # VERBES (2-3 doigts)
            ("index",): "DIRE",                    # 👉
            ("index", "majeur"): "VOIR",           # ✌️
            ("pouce", "auriculaire"): "APPELER",   # 🤙
            ("pouce", "index", "majeur"): "AIMER", # 🤟
            ("index", "majeur", "annulaire"): "AIDER",  # 🤘
            ("pouce", "index"): "MANGER",          # 🤏
            ("pouce", "majeur"): "BOIRE",          # 
            ("index", "majeur", "annulaire", "auriculaire"): "MARCHER",
            ("pouce", "index", "annulaire"): "DORMIR",
            
            # QUESTIONS
            ("index", "majeur", "pouce"): "COMMENT",
            ("auriculaire",): "POURQUOI",
            ("index", "majeur", "annulaire", "auriculaire"): "QUAND",
            ("index", "annulaire"): "OÙ",
            ("index", "majeur", "droit"): "QUI",
            
            # PRONOMS PERSONNELS
            ("pouce", "droit"): "JE",
            ("pouce", "gauche"): "TU",
            ("pouce", "index", "droit"): "NOUS",
            ("pouce", "index", "gauche"): "VOUS",
            ("index", "majeur", "droit"): "IL",
            ("index", "majeur", "gauche"): "ELLE",
            
            # SENTIMENTS
            ("pouce", "index", "majeur", "droit"): "CONTENT",
            ("pouce", "index", "majeur", "gauche"): "TRISTE",
            ("index", "majeur", "annulaire", "droit"): "FÂCHÉ",
            ("index", "majeur", "annulaire", "gauche"): "PEUR",
            ("pouce", "index", "auriculaire"): "SURPRIS",
            ("pouce", "majeur", "annulaire"): "CALME",
            
            # BESOINS
            ("pouce", "index", "majeur", "annulaire"): "AIDE",
            ("pouce", "majeur", "annulaire", "droit"): "MÉDECIN",
            ("pouce", "majeur", "annulaire", "gauche"): "HÔPITAL",
            ("index", "majeur", "annulaire", "droit"): "TOILETTES",
            ("pouce", "auriculaire", "droit"): "MAISON",
            ("pouce", "auriculaire", "gauche"): "ÉCOLE",
            ("index", "majeur", "droit"): "NOURRITURE",
            ("index", "majeur", "gauche"): "EAU",
            
            # FAMILLE
            ("pouce", "index", "droit"): "PÈRE",
            ("pouce", "index", "gauche"): "MÈRE",
            ("index", "auriculaire", "droit"): "FRÈRE",
            ("index", "auriculaire", "gauche"): "SOEUR",
            ("pouce", "index", "auriculaire"): "BÉBÉ",
            ("pouce", "majeur", "droit"): "GRAND-PÈRE",
            ("pouce", "majeur", "gauche"): "GRAND-MÈRE",
            
            # ACTIONS QUOTIDIENNES
            ("index", "majeur", "pouce", "droit"): "VENIR",
            ("index", "majeur", "pouce", "gauche"): "PARTIR",
            ("pouce", "index", "majeur", "annulaire", "auriculaire"): "ATTENDRE",
            ("index", "majeur", "annulaire", "droit"): "TRAVAILLER",
            ("index", "majeur", "annulaire", "gauche"): "JOUER",
            ("pouce", "index", "majeur", "droit"): "ACHETER",
            ("pouce", "index", "majeur", "gauche"): "VENDRE",
            ("index", "annulaire", "droit"): "OUVRIR",
            ("index", "annulaire", "gauche"): "FERMER",
            
            # OBJETS
            ("pouce", "index", "majeur", "droit"): "VOITURE",
            ("pouce", "index", "majeur", "gauche"): "VÉLO",
            ("index", "majeur", "annulaire", "auriculaire", "droit"): "LIVRE",
            ("index", "majeur", "annulaire", "auriculaire", "gauche"): "STYLO",
            ("pouce", "index", "annulaire", "droit"): "TÉLÉPHONE",
            ("pouce", "index", "annulaire", "gauche"): "ORDINATEUR",
            
            # TEMPS
            ("pouce", "index", "droit"): "AUJOURD'HUI",
            ("pouce", "index", "gauche"): "DEMAIN",
            ("index", "majeur", "droit"): "HIER",
            ("auriculaire", "droit"): "MAINTENANT",
            ("auriculaire", "gauche"): "PLUS TARD",
        }
        
        # ==========================================
        # GESTION DES PHRASES
        # ==========================================
        self.phrase_actuelle = []        # Mots accumulés
        self.dernier_mot = None
        self.temps_dernier_mot = time.time()
        self.SEUIL_PHRASE = 2.0           # 2 secondes = fin de phrase
        self.en_train_de_parler = False
        self.conversations = []
        
        print("✅ Traducteur prêt!")
        print(f"📚 Dictionnaire: {len(self.dictionnaire)} signes")
        print("👋 Montre tes signes - je construis des phrases!")
        print("⏱️  Pause de 2 secondes = je parle")
        print("-" * 40)
    
    def detecter_doigts(self, hand_landmarks, cote):
        """Détecte quels doigts sont levés"""
        doigts = []
        
        # Pouce (orientation différente selon la main)
        if cote == "droite":
            if hand_landmarks.landmark[4].x < hand_landmarks.landmark[3].x:
                doigts.append("pouce")
        else:  # main gauche
            if hand_landmarks.landmark[4].x > hand_landmarks.landmark[3].x:
                doigts.append("pouce")
        
        # Index
        if hand_landmarks.landmark[8].y < hand_landmarks.landmark[6].y:
            doigts.append("index")
        
        # Majeur
        if hand_landmarks.landmark[12].y < hand_landmarks.landmark[10].y:
            doigts.append("majeur")
        
        # Annulaire
        if hand_landmarks.landmark[16].y < hand_landmarks.landmark[14].y:
            doigts.append("annulaire")
        
        # Auriculaire
        if hand_landmarks.landmark[20].y < hand_landmarks.landmark[18].y:
            doigts.append("auriculaire")
        
        return doigts
    
    def reconnaitre_mot(self, doigts, cote):
        """Trouve le mot correspondant aux doigts levés"""
        nb_doigts = len(doigts)
        
        # Cas spéciaux (basés sur le nombre de doigts)
        if nb_doigts == 0:
            return self.dictionnaire.get((0,), "POING")
        if nb_doigts == 5:
            return self.dictionnaire.get((5,), "MAIN OUVERTE")
        
        # Trier les doigts pour avoir une clé cohérente
        doigts_tries = tuple(sorted(doigts))
        
        # Chercher d'abord avec doigts seuls
        if doigts_tries in self.dictionnaire:
            return self.dictionnaire[doigts_tries]
        
        # Chercher avec doigts + côté
        cle_avec_cote = doigts_tries + (cote,)
        if cle_avec_cote in self.dictionnaire:
            return self.dictionnaire[cle_avec_cote]
        
        # Cas particulier pour OUI/NON
        if nb_doigts == 1 and "pouce" in doigts:
            if cote == "gauche":
                return self.dictionnaire.get(("pouce", "gauche"), "NON")
            return self.dictionnaire.get(("pouce",), "OUI")
        
        return None
    
    def ajouter_a_la_phrase(self, mot):
        """Ajoute un mot à la phrase en cours"""
        temps_maintenant = time.time()
        
        # Éviter les répétitions trop rapides
        if mot != self.dernier_mot or (temps_maintenant - self.temps_dernier_mot) > 1.0:
            self.phrase_actuelle.append(mot)
            self.dernier_mot = mot
            self.temps_dernier_mot = temps_maintenant
            
            phrase_intermediaire = " ".join(self.phrase_actuelle)
            print(f"📝 Phrase: {phrase_intermediaire}")
            
            return phrase_intermediaire
        return None
    
    def detecter_fin_phrase(self):
        """Vérifie si la phrase est terminée (pause prolongée)"""
        if not self.phrase_actuelle:
            return None
        
        temps_maintenant = time.time()
        if (temps_maintenant - self.temps_dernier_mot) > self.SEUIL_PHRASE:
            phrase_complete = " ".join(self.phrase_actuelle)
            
            # DIRE LA PHRASE (dans un thread pour ne pas bloquer)
            if self.engine and not self.en_train_de_parler:
                self.en_train_de_parler = True
                thread = threading.Thread(target=self.dire_phrase, args=(phrase_complete,))
                thread.daemon = True
                thread.start()
            
            # Sauvegarder la phrase
            self.sauvegarder_phrase(phrase_complete)
            
            # Réinitialiser
            self.phrase_actuelle = []
            self.dernier_mot = None
            
            return phrase_complete
        return None
    
    def dire_phrase(self, phrase):
        """Dit la phrase à haute voix"""
        try:
            print(f"🔊 DIT: {phrase}")
            self.engine.say(phrase)
            self.engine.runAndWait()
        except Exception as e:
            print(f"⚠️ Erreur voix: {e}")
        finally:
            self.en_train_de_parler = False
    
    def sauvegarder_phrase(self, phrase):
        """Sauvegarde la phrase dans l'historique"""
        try:
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            with open("conversations.txt", "a", encoding='utf-8') as f:
                f.write(f"[{timestamp}] {phrase}\n")
            self.conversations.append({"timestamp": timestamp, "phrase": phrase})
        except Exception as e:
            print(f"⚠️ Erreur sauvegarde: {e}")
    
    def analyser_image(self, image_bytes):
        """Analyse une image et retourne les résultats"""
        try:
            # Convertir l'image
            nparr = np.frombuffer(image_bytes, np.uint8)
            frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            frame = cv2.flip(frame, 1)
            
            # Traitement MediaPipe
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = self.hands.process(rgb)
            
            mots_trouves = []
            
            if results.multi_hand_landmarks:
                for idx, hand_landmarks in enumerate(results.multi_hand_landmarks):
                    # Déterminer main droite/gauche
                    if results.multi_handedness:
                        cote = results.multi_handedness[idx].classification[0].label.lower()
                    else:
                        cote = "droite" if hand_landmarks.landmark[0].x < 0.5 else "gauche"
                    
                    # Détecter les doigts
                    doigts = self.detecter_doigts(hand_landmarks, cote)
                    
                    # Reconnaître le mot
                    mot = self.reconnaitre_mot(doigts, cote)
                    if mot:
                        mots_trouves.append({
                            "mot": mot,
                            "main": cote,
                            "doigts": doigts,
                            "nb_doigts": len(doigts)
                        })
            
            # Gestion de la phrase
            phrase_intermediaire = None
            phrase_terminee = None
            
            if mots_trouves:
                # Prendre le premier mot détecté
                mot = mots_trouves[0]["mot"]
                phrase_intermediaire = self.ajouter_a_la_phrase(mot)
            
            # Vérifier si la phrase est terminée
            phrase_terminee = self.detecter_fin_phrase()
            
            return {
                "success": True,
                "mots_detectes": mots_trouves,
                "phrase_en_cours": " ".join(self.phrase_actuelle),
                "dernier_mot": phrase_intermediaire,
                "phrase_terminee": phrase_terminee
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "mots_detectes": [],
                "phrase_en_cours": "",
                "dernier_mot": None,
                "phrase_terminee": None
            }
    
    def reset(self):
        """Réinitialise la phrase en cours"""
        self.phrase_actuelle = []
        self.dernier_mot = None
        return {"message": "✅ Phrase réinitialisée"}

# Instance globale du traducteur
traducteur = TraducteurSignes()

# Point d'entrée pour test direct
if __name__ == "__main__":
    print("=" * 60)
    print("🤟 TEST DIRECT DU TRADUCTEUR")
    print("=" * 60)
    
    # Test avec la caméra
    cap = cv2.VideoCapture(0)
    
    if not cap.isOpened():
        print("❌ Caméra non trouvée!")
        exit()
    
    print("✅ Caméra ouverte - Fais des signes !")
    print("⏱️  Pause de 2 secondes = je parle")
    print("❌ ESC pour quitter")
    print("-" * 40)
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        # Convertir l'image en bytes
        _, buffer = cv2.imencode('.jpg', frame)
        image_bytes = buffer.tobytes()
        
        # Analyser
        resultat = traducteur.analyser_image(image_bytes)
        
        # Afficher sur l'image
        frame = cv2.flip(frame, 1)
        h, w = frame.shape[:2]
        
        # Fond pour la phrase
        cv2.rectangle(frame, (10, 10), (w-10, 70), (0, 0, 0), -1)
        cv2.rectangle(frame, (10, 10), (w-10, 70), (0, 255, 0), 2)
        
        # Afficher la phrase en cours
        if resultat['phrase_en_cours']:
            cv2.putText(frame, resultat['phrase_en_cours'], (20, 45),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
        else:
            cv2.putText(frame, "Fais un signe...", (20, 45),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.8, (150, 150, 150), 2)
        
        # Afficher les mots détectés
        if resultat['mots_detectes']:
            y = 100
            for mot in resultat['mots_detectes'][:3]:
                cv2.putText(frame, f"👉 {mot['mot']}", (20, y),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
                y += 30
        
        cv2.imshow('Traducteur Langue des Signes', frame)
        
        if cv2.waitKey(1) & 0xFF == 27:
            break
    
    cap.release()
    cv2.destroyAllWindows()
    print("\n👋 Test terminé!")