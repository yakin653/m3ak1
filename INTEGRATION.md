# M3ak — intégration backend + Flutter (partage par zip)

## Dossier à ouvrir

Ouvre le projet à la **racine du zip** (là où se trouve ce fichier et `pubspec.yaml`).

Ignore le sous-dossier dupliqué `m3ak/` à l’intérieur s’il est présent : c’est une ancienne copie.

## 1. Backend FastAPI (IA)

```powershell
cd fastapi-server
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python main.py
```

Le serveur écoute sur **toutes les interfaces** : `http://0.0.0.0:8000` (depuis une autre machine sur le même Wi‑Fi : `http://<IP_DU_PC>:8000`).

**Pare-feu Windows** : autoriser le port **8000** en entrant si besoin.

**Modèle / dépendances signes** (traducteur tunisien séparé) : voir `fastapi-server\model\requirements.txt` et `mediapipe==0.10.14` si tu utilises l’ancienne API `mp.solutions`.

## 2. Flutter — URL du serveur

L’URL n’est **pas** en dur : elle vient de `lib/config/m3ak_api_base_url.dart`.

### Option A — fichier d’exemple (recommandé)

1. Copie `dart_defines.example.json` vers `dart_defines.json`.
2. Remplace l’URL par l’IP ou l’URL réelle du PC qui lance FastAPI.
3. Lance l’app :

```powershell
flutter pub get
flutter run --dart-define-from-file=dart_defines.json
```

Pour un build release / APK :

```powershell
flutter build apk --dart-define-from-file=dart_defines.json
```

### Option B — ligne de commande

```powershell
flutter run --dart-define=M3AK_API_HOST=192.168.1.42
```

ou URL complète :

```powershell
flutter run --dart-define=M3AK_API_BASE_URL=http://192.168.1.42:8000
```

- **Émulateur Android** : par défaut `http://10.0.2.2:8000` (PC hôte).
- **Téléphone sur le même Wi‑Fi** : `M3AK_API_HOST` = IP locale du PC (ex. `192.168.x.x`).
- **USB** : `adb reverse tcp:8000 tcp:8000` puis `M3AK_API_BASE_URL=http://127.0.0.1:8000`.

**Ne commite pas** `dart_defines.json` s’il contient des IPs perso (déjà ignoré via `.gitignore`).

## 3. Créer le zip (Windows)

À la racine du projet :

```powershell
.\scripts\make_share_zip.ps1
```

Le script produit `m3ak_partage_<date-heure>.zip` à la racine, sans `venv`, `.dart_tool`, `build`, `.git`, la copie dupliquée `m3ak/`, etc.
