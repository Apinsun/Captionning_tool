# Dataset Studio - Guide de Démarrage

Dataset Studio est une application Tkinter complète pour gérer, générer et vérifier des datasets d'images avec captions. Elle inclut 4 outils intégrés:
- 🎨 **Captioning** : Générer des descriptions automatiques avec Ollama
- 🗂️ **Sorting** : Trier les images vers des dossiers avec le clavier (1-9)
- ✅ **Checker** : Vérifier l'intégrité du dataset (captions manquantes/vides)
- 🚀 **Launcher** : Interface de configuration centralisée

## 📋 Prérequis

- Python 3.9+
- Ollama en cours d'exécution (`ollama serve`)
- Les dépendances Python (voir `pyproject.toml`)

## 🚀 Installation et Démarrage

### Lancer l'application complète (recommandé)
Lance l'interface Hub permettant d'accéder aux 4 outils.

```bash
python main.py --launcher
```

**Interface Hub - 4 Boutons:**
- 🎨 **Captioning** : Générer des descriptions pour images
- 🗂️ **Tri** : Organiser les images rapidement avec clavier
- ✅ **Vérificateur** : Analyzer l'intégrité du dataset
- ⚙️ **Configuration** : Ajuster paramètres Ollama, température, etc.

#### 🎨 Outil de Captioning (Génération de Descriptions)

Génère des descriptions pour toutes les images du dossier via Ollama.

**Caractéristiques:**
- Génération IA automatique si fichier `.txt` manquant
- Mode édition pure (sans IA)
- Surlignage orthographique (rouge ondulé)
- Analyse syntaxique (noms/adjectifs en cyan)
- Annuler/Refaire (`Ctrl+Z`, `Ctrl+Y`)
- Sauvegarde persistante

**Raccourcis clavier:**
- `Alt + ◀` / `Page Up` : Image précédente
- `Alt + ▶` / `Page Down` : Image suivante
- `Ctrl + S` : Sauvegarder
- `Ctrl + Z` : Annuler
- `Ctrl + Y` : Refaire

#### 🗂️ Outil de Tri (Image Sorting)

Trie les images vers des dossiers de destination en utilisant le clavier.

**Configuration:**
- Mode **Copier** ou **Déplacer**
- Jusqu'à **9 destinations** (touches 1-9)
- Sélection interactive via Browse buttons

**Interface de tri:**
- Affichage grande image (redimensionné automatiquement)
- **Légende des touches** showing [1]→folder, [2]→folder, etc.
- **Raccourcis clavier:**
  - `[1-9]` : Trier vers dossier corresponding
  - `[Espace]` : Passer à l'image suivante
  - `[Suppr]` : Supprimer l'image + .txt sidecar
- Auto-avance après chaque action
- Gestion intelligente des collisions de noms (ComfyUI)

#### ✅ Outil Checker (Vérification Dataset)

Scan récursif du dataset pour détecter les erreurs de captions.

**Erreurs détectées:**
- ❌ **Manquant** : Image sans fichier `.txt` associé
- ❌ **Vide** : Fichier `.txt` vide ou contenant seulement des espaces

**Résultats:**
- Affichage formaté avec résumé et détails
- Liste complète des images problématiques
- Chemin relatif pour localisation rapide
- Support récursif (tous les sous-dossiers)

#### ⚙️ Onglet Configuration

**Configuration Ollama:**
- Sélection du modèle (récupération dynamique)
- Test de connexion
- URL personnalisée

**Données du dataset:**
- Sélection du dossier images
- Chargement de prompts customs
- Persistance automatique des paramètres

**Onglet Avancé:**
- Température (0.0 - 2.0)
- Taille du contexte
- Options supplémentaires

### Mode Génération direct (défaut)
Génère des descriptions pour toutes les images du dossier.

```bash
python main.py --dir "C:\Chemin\Vers\Images"
```

### Mode Édition pur
Charge uniquement les fichiers `.txt` existants, aucune génération IA.

```bash
python main.py --dir "C:\Chemin\Vers\Images" --edit
```

### Mode Édition avec prompt custom

```bash
python main.py --dir "C:\Chemin\Vers\Images" --prompt custom_prompt.txt
```

## 📁 Structure des fichiers

```
dataset-studio/
├── main.py                    # Point d'entrée + CLI parser
├── config.py                  # Configuration globale (couleurs, constantes)
├── settings.json              # Paramètres persistants (sauvegardés automatiquement)
├── core/
│   └── ai_client.py           # Client Ollama + traitement des images
├── utils/
│   ├── text_tools.py          # Outils textuels (NLTK, SpellChecker, Regex)
│   └── file_tools.py          # Gestion fichiers (copie, déplacement, scan)
├── ui/
│   ├── launcher_window.py     # Hub 4 boutons + Configuration (LauncherApp)
│   ├── caption_window.py      # Génération captions (CaptionApp)
│   ├── sorting_window.py      # Tri rapide images (SortingApp)
│   └── checker_window.py      # Vérification intégrité (CheckerApp)
└── tests/
    ├── test_ai_client.py      # Tests Ollama + processing
    ├── test_text_tools.py     # Tests outils texte
    └── test_sorting_window.py # Tests tri + scan + collisions (64 tests)
```

## ⌨️ Arguments CLI disponibles

| Argument | Description |
|----------|-------------|
| `--launcher` | Lance l'interface de configuration (recommandé pour la première utilisation) |
| `--dir` | Chemin vers le dossier contenant les images (obligatoire sans launcher) |
| `--edit` | Mode édition pur (pas de génération IA) |
| `--prompt` | Chemin vers un fichier `.txt` contenant un prompt custom |

**Exemples :**
```bash
python main.py --launcher
python main.py --dir "C:\Images" --edit
python main.py --dir "C:\Images" --prompt custom.txt
```

## ⌨️ Raccourcis clavier

| Raccourci | Action |
|-----------|--------|
| `Alt + ◀` / `Page Up` | Image précédente |
| `Alt + ▶` / `Page Down` | Image suivante |
| `Ctrl + S` | Sauvegarder |
| `Ctrl + Z` | Annuler |
| `Ctrl + Y` / `Ctrl + Shift + Z` | Refaire |
| `Ctrl + BackSpace` | Supprimer mot précédent |
| `Ctrl + Delete` | Supprimer mot suivant |
| `Ctrl + +` | Augmenter police |
| `Ctrl + -` | Diminuer police |
| `Clic droit` | Suggestions orthographiques |

## 🔍 Surlignages

- **Rouge ondulé** : Faute orthographique
- **Jaune** : Résultats de la barre de recherche
- **Cyan gras** : Noms et adjectifs (analyse NLTK)

## 🔄 Architecture

- **config.py** : Toutes les constantes
- **text_tools.py** : Fonctions pures pour l'analyse textuelle (0 dépendance Tkinter)
- **ai_client.py** : Client Ollama et traitement batch (0 dépendance Tkinter)
- **launcher_window.py** : Interface de configuration avec persistence (LauncherApp)
- **caption_window.py** : Interface principale orchestrant tout (CaptionApp)

## 💾 Fichier settings.json

Le launcher génère automatiquement un fichier `settings.json` à la racine du projet contenant :

```json
{
  "mode": "edition",
  "dossier_images": "C:\\Mes\\Images",
  "prompt_custom": "",
  "modele": "huihui_ai/qwen3-vl-abliterated:32b-thinking-q4_K_M",
  "temperature": 0.2,
  "num_ctx": 4096,
  "url_ollama": "http://127.0.0.1:11434"
}
```

Ces paramètres sont **automatiquement chargés** au prochain lancement du launcher, ce qui permet de ne pas reconfigurer à chaque fois.

## 📝 Exemple d'utilisation

```python
# Lancer depuis Python directement
from main import main
main()
```

## 🐛 Dépannage

**Les images ne s'affichent pas :**
- Vérifiez que le dossier contient des images `.png`, `.jpg`, `.jpeg` ou `.webp`
- Vérifiez les permissions d'accès au dossier

**Ollama ne répond pas :**
- Assurez-vous qu'Ollama est en cours d'exécution sur `http://localhost:11434`
- Vérifiez que le modèle est installé : `ollama list`

**NLTK data missing :**
- L'app télécharge les données automatiquement au démarrage
- Si problème, lancez manuellement : `python -c "import nltk; nltk.download('punkt', force=True)"`

## 🧪 Tests

La suite de tests utilise **pytest** avec 90+ tests unitaires.

### Installation des dépendances de test

```bash
pip install -r test-requirements.txt
```

### Exécuter les tests

```bash
# Suite complète
pytest

# Avec couverture de code
pytest --cov=utils --cov=core --cov-report=term-missing

# Rapide (parallèle)
pytest -n auto

# Tests verbose
pytest -vv
```

### Couverture des tests

- **utils/text_tools.py** : 40+ tests (NLTK, SpellChecker, manipulation textuelle)
- **core/ai_client.py** : 50+ tests (Ollama, traitement images, batch processing)

📖 Pour plus de détails, consultez [TESTING.md](TESTING.md)
