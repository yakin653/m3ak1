# fastapi-server/model/sign_language_traductor/traducteur.py

import cv2
import mediapipe as mp
import numpy as np
import time
import pyttsx3
import threading
from datetime import datetime

class TraducteurPhrases:
    def __init__(self):
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            static_image_mode=True,
            max_num_hands=2,
            min_detection_confidence=0.7
        )
        
        # ==========================================
        # INITIALISATION DE LA VOIX
        # ==========================================
        self.engine = pyttsx3.init()
        self.engine.setProperty('rate', 150)  # Vitesse
        self.engine.setProperty('volume', 1.0)  # Volume max
        
        # Voix française
        voix = self.engine.getProperty('voices')
        for v in voix:
            if 'franc' in v.name.lower() or 'french' in v.name.lower():
                self.engine.setProperty('voice', v.id)
                print(f"✅ Voix française: {v.name}")
                break
        
        # ==========================================
        # DICTIONNAIRE COMPLET DE MOTS
        # ==========================================
        self.mots = {
            # Salutations
            (5,): "BONJOUR",              # 🖐️ Main ouverte
            (0,): "AU REVOIR",             # ✊ Poing fermé
            
            # Réponses
            ("pouce",): "OUI",              # 👍
            ("pouce", "gauche"): "NON",     # 👎 (main gauche)
            
            # Verbes
            ("index",): "DIRE",              # 👉
            ("index", "majeur"): "VOIR",     # ✌️
            ("pouce", "auriculaire"): "APPELER",  # 🤙
            
            # Sentiments
            ("pouce", "index", "majeur"): "AIMER",  # 🤟
            ("index", "majeur", "annulaire", "auriculaire"): "CONTENT",
            
            # Besoins
            ("index", "majeur", "annulaire"): "AIDE",  # 🤘
            ("pouce", "index"): "MANGER",     # 👈
            
            # Questions
            ("index", "majeur", "pouce"): "COMMENT",
            ("auriculaire",): "POURQUOI",
        }
        
        # ==========================================
        # GESTION DES PHRASES
        # ==========================================
        self.phrase_actuelle = []        # Mots accumulés
        self.dernier_mot = None
        self.temps_dernier_mot = time.time()
        self.SEUIL_PHRASE = 2.0           # 2 secondes = fin de phrase
        self.en_train_de_parler = False
        
        print("✅ Traducteur de PHRASES prêt!")
        print("🎯 Fais des signes - je construis une phrase")
        print("⏱️  Pause de 2 secondes = je parle")
    
    def detecter_doigts(self, hand_landmarks, cote):
        """Détecte quels doigts sont levés"""
        doigts = []
        
        # Pouce (spécial)
        if cote == "droite":
            if hand_landmarks.landmark[4].x < hand_landmarks.landmark[3].x:
                doigts.append("pouce")
        else:
            if hand_landmarks.landmark[4].x > hand_landmarks.landmark[3].x:
                doigts.append("pouce")
        
        # Autres doigts
        if hand_landmarks.landmark[8].y < hand_landmarks.landmark[6].y:
            doigts.append("index")
        if hand_landmarks.landmark[12].y < hand_landmarks.landmark[10].y:
            doigts.append("majeur")
        if hand_landmarks.landmark[16].y < hand_landmarks.landmark[14].y:
            doigts.append("annulaire")
        if hand_landmarks.landmark[20].y < hand_landmarks.landmark[18].y:
            doigts.append("auriculaire")
        
        return doigts, len(doigts)
    
    def reconnaitre_mot(self, doigts, nb_doigts, cote):
        """Trouve le mot correspondant aux doigts"""
        
        # Cas spéciaux
        if nb_doigts == 0:
            return self.mots.get((0,), "POING")
        if nb_doigts == 5:
            return self.mots.get((5,), "BONJOUR")
        
        # Cas avec doigts spécifiques
        cle = tuple(doigts)
        if cle in self.mots:
            return self.mots[cle]
        
        # Main gauche pour NON
        if nb_doigts == 1 and "pouce" in doigts and cote == "gauche":
            return self.mots.get(("pouce", "gauche"), "NON")
        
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
        """Vérifie si la phrase est terminée (pause)"""
        if not self.phrase_actuelle:
            return None
        
        temps_maintenant = time.time()
        if (temps_maintenant - self.temps_dernier_mot) > self.SEUIL_PHRASE:
            phrase_complete = " ".join(self.phrase_actuelle)
            
            # DIRE LA PHRASE (dans un thread pour ne pas bloquer)
            if not self.en_train_de_parler:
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
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with open("conversations.txt", "a", encoding='utf-8') as f:
            f.write(f"[{timestamp}] {phrase}\n")
    
    def analyser_image(self, image_bytes):
        """Analyse une image et retourne les résultats"""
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
                doigts, nb_doigts = self.detecter_doigts(hand_landmarks, cote)
                
                # Reconnaître le mot
                mot = self.reconnaitre_mot(doigts, nb_doigts, cote)
                if mot:
                    mots_trouves.append({
                        "mot": mot,
                        "main": cote,
                        "doigts": doigts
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
            "mots_detectes": mots_trouves,
            "phrase_en_cours": " ".join(self.phrase_actuelle),
            "dernier_mot": phrase_intermediaire,
            "phrase_terminee": phrase_terminee
        }
    
    def reset(self):
        """Réinitialise la phrase"""
        self.phrase_actuelle = []
        self.dernier_mot = None
        return "✅ Phrase réinitialisée"

# Instance globale
traducteur = TraducteurPhrases()