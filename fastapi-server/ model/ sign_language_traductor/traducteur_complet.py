"""
TRADUCTEUR LANGUE DES SIGNES - VERSION COMPLÈTE
Avec : voix qui dit CHAQUE mot, sauvegarde, couleurs
"""

import cv2
import mediapipe as mp
import time
import pyttsx3
from datetime import datetime

class TraducteurSignesComplet:
    def __init__(self):
        print("🚀 Initialisation du traducteur complet...")
        
        # ==========================================
        # 1. INITIALISATION MEDIAPIPE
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
        # 2. INITIALISATION DE LA VOIX
        # ==========================================
        try:
            self.engine = pyttsx3.init()
            self.engine.setProperty('rate', 150)  # Vitesse de parole
            self.engine.setProperty('volume', 1.0)  # Volume max
            
            # Choisir la voix française si disponible
            voix = self.engine.getProperty('voices')
            voix_francaise = None
            for v in voix:
                if 'franc' in v.name.lower() or 'french' in v.name.lower():
                    voix_francaise = v
                    break
            
            if voix_francaise:
                self.engine.setProperty('voice', voix_francaise.id)
                print(f"✅ Voix française: {voix_francaise.name}")
            elif voix:
                self.engine.setProperty('voice', voix[0].id)
                print(f"✅ Voix: {voix[0].name}")
            
            print("✅ Synthèse vocale activée")
            
            # Test rapide
            self.engine.say("Prêt à traduire")
            self.engine.runAndWait()
            
        except Exception as e:
            print(f"⚠️ Erreur voix: {e}")
            self.engine = None
        
        # ==========================================
        # 3. DICTIONNAIRE DES SIGNES
        # ==========================================
        self.dictionnaire = {
            0: "POING",
            5: "BONJOUR",
            "pouce": "OUI",
            "index": "DIRE",
            "majeur": "INSULTE",
            "auriculaire": "APPELER",
            ("index", "majeur"): "VICTOIRE",
            ("pouce", "index"): "PISTOLET",
            ("pouce", "auriculaire"): "TELEPHONE",
            ("index", "auriculaire"): "ROCK",
            ("pouce", "index", "majeur"): "TROIS",
            ("index", "majeur", "annulaire"): "W",
            4: "QUATRE",
        }
        
        # ==========================================
        # 4. VARIABLES POUR LA PHRASE
        # ==========================================
        self.phrase = []
        self.dernier_mot = None
        self.temps_dernier_mot = time.time()
        self.mots_en_attente = []  # File d'attente pour la voix
        
        print("✅ Traducteur prêt!")
        print("👋 Fais des signes - CHAQUE mot sera dit !")
        print("-" * 40)
    
    def detecter_doigts(self, hand_landmarks, cote):
        """Détecte quels doigts sont levés"""
        doigts = []
        
        # Pouce
        if cote == "droite":
            if hand_landmarks.landmark[4].x < hand_landmarks.landmark[3].x:
                doigts.append("pouce")
        else:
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
    
    def reconnaitre_signe(self, doigts, nb_doigts):
        """Reconnaît le signe et retourne le mot à dire"""
        
        # Poing fermé
        if nb_doigts == 0:
            return "POING"
        
        # Main ouverte
        if nb_doigts == 5:
            return "BONJOUR"
        
        # 1 doigt
        if nb_doigts == 1:
            if "pouce" in doigts:
                return "OUI"
            elif "index" in doigts:
                return "DIRE"
            elif "majeur" in doigts:
                return "INSULTE"
            elif "auriculaire" in doigts:
                return "APPELER"
        
        # 2 doigts
        if nb_doigts == 2:
            if "index" in doigts and "majeur" in doigts:
                return "VICTOIRE"
            elif "pouce" in doigts and "index" in doigts:
                return "PISTOLET"
            elif "pouce" in doigts and "auriculaire" in doigts:
                return "TELEPHONE"
            elif "index" in doigts and "auriculaire" in doigts:
                return "ROCK"
        
        # 3 doigts
        if nb_doigts == 3:
            if "pouce" in doigts and "index" in doigts and "majeur" in doigts:
                return "TROIS"
            elif "index" in doigts and "majeur" in doigts and "annulaire" in doigts:
                return "W"
        
        # 4 doigts
        if nb_doigts == 4:
            return "QUATRE"
        
        return None
    
    def parler(self, texte):
        """Dit le texte immédiatement"""
        if self.engine and texte:
            try:
                print(f"🔊 DIT: {texte}")
                self.engine.say(texte)
                self.engine.runAndWait()
            except:
                print(f"🔊 [{texte}]")
    
    def sauvegarder_conversation(self):
        """Sauvegarde la phrase"""
        try:
            with open("conversations.txt", "a", encoding='utf-8') as f:
                timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                phrase_texte = " ".join(self.phrase)
                f.write(f"[{timestamp}] {phrase_texte}\n")
            print("💾 Conversation sauvegardée!")
            self.parler("Conversation sauvegardée")
        except Exception as e:
            print(f"⚠️ Erreur sauvegarde: {e}")
    
    def get_couleur_mot(self, mot):
        """Couleur selon le mot"""
        couleurs = {
            "BONJOUR": (0, 255, 0),    # Vert
            "OUI": (255, 255, 0),       # Jaune
            "NON": (0, 0, 255),         # Rouge
            "INSULTE": (0, 0, 255),     # Rouge
            "VICTOIRE": (255, 0, 255),  # Magenta
            "APPELER": (255, 165, 0),   # Orange
            "TELEPHONE": (255, 165, 0), # Orange
            "ROCK": (255, 0, 255),      # Magenta
            "POING": (128, 128, 128),   # Gris
        }
        return couleurs.get(mot, (255, 255, 255))  # Blanc par défaut
    
    def run(self):
        """Boucle principale"""
        cap = cv2.VideoCapture(0)
        
        if not cap.isOpened():
            print("❌ Erreur: Caméra non trouvée!")
            return
        
        print("✅ Caméra ouverte")
        print("🎯 CHAQUE SIGNE SERA DIT HAUT!")
        print("-" * 40)
        
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break
            
            frame = cv2.flip(frame, 1)
            h, w = frame.shape[:2]
            
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = self.hands.process(rgb)
            
            signe_trouve = None
            
            if results.multi_hand_landmarks:
                for idx, hand_landmarks in enumerate(results.multi_hand_landmarks):
                    # Dessiner la main
                    self.mp_drawing.draw_landmarks(
                        frame, hand_landmarks, self.mp_hands.HAND_CONNECTIONS,
                        self.mp_drawing.DrawingSpec(color=(0, 255, 0), thickness=2),
                        self.mp_drawing.DrawingSpec(color=(0, 0, 255), thickness=2)
                    )
                    
                    # Déterminer main droite/gauche
                    if results.multi_handedness:
                        cote = results.multi_handedness[idx].classification[0].label.lower()
                    else:
                        cote = "droite" if hand_landmarks.landmark[0].x < 0.5 else "gauche"
                    
                    # Détecter les doigts
                    doigts = self.detecter_doigts(hand_landmarks, cote)
                    nb_doigts = len(doigts)
                    
                    # Reconnaître le signe
                    mot = self.reconnaitre_signe(doigts, nb_doigts)
                    
                    if mot:
                        signe_trouve = mot
                        
                        # Afficher près de la main
                        x = int(hand_landmarks.landmark[0].x * w)
                        y = int(hand_landmarks.landmark[0].y * h) - 50
                        
                        couleur = self.get_couleur_mot(mot)
                        cv2.rectangle(frame, (x-10, y-30), (x+150, y+10), (0,0,0), -1)
                        cv2.putText(frame, mot, (x, y), 
                                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, couleur, 2)
                        
                        # Afficher les doigts
                        doigts_str = "+".join(doigts) if doigts else "poing"
                        cv2.putText(frame, doigts_str, (x, y+25),
                                   cv2.FONT_HERSHEY_SIMPLEX, 0.4, (200,200,200), 1)
            
            # Gestion de la phrase et de la voix
            temps_actuel = time.time()
            if signe_trouve and signe_trouve != self.dernier_mot:
                # Nouveau signe détecté
                self.dernier_mot = signe_trouve
                self.temps_dernier_mot = temps_actuel
                
                # Ajouter à la phrase
                self.phrase.append(signe_trouve)
                print(f"✅ Ajouté: {signe_trouve}")
                
                # DIRE LE MOT IMMÉDIATEMENT !
                self.parler(signe_trouve)
            
            # Interface
            self.afficher_interface(frame)
            
            # Commandes clavier
            key = cv2.waitKey(1) & 0xFF
            if key == ord('c'):  # Effacer
                self.phrase = []
                print("🗑️ Phrase effacée")
                self.parler("Phrase effacée")
            elif key == ord(' '):  # Espace
                self.phrase.append(" ")
                print("➕ Espace")
            elif key == ord('s'):  # Sauvegarder
                self.sauvegarder_conversation()
            elif key == 27:  # Quitter
                if self.phrase:
                    self.sauvegarder_conversation()
                self.parler("Au revoir")
                break
            
            cv2.imshow('Traducteur - CHAQUE MOT DIT !', frame)
        
        cap.release()
        cv2.destroyAllWindows()
    
    def afficher_interface(self, frame):
        """Affiche la phrase en haut"""
        h, w = frame.shape[:2]
        
        # Fond pour la phrase
        cv2.rectangle(frame, (10, 10), (w-10, 70), (0, 0, 0), -1)
        cv2.rectangle(frame, (10, 10), (w-10, 70), (0, 255, 0), 2)
        
        if self.phrase:
            phrase_affichee = " ".join(self.phrase[-8:])
            cv2.putText(frame, phrase_affichee, (20, 45),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
        else:
            cv2.putText(frame, "Fais un signe...", (20, 45),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.8, (150, 150, 150), 2)
        
        # Aide
        cv2.putText(frame, "ESPACE:espace | C:effacer | S:sauvegarder | ESC:quitter", 
                   (20, h-20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)

# Lancement
if __name__ == "__main__":
    print("=" * 60)
    print("🤟 TRADUCTEUR - CHAQUE MOT EST DIT !")
    print("=" * 60)
    
    traducteur = TraducteurSignesComplet()
    traducteur.run()