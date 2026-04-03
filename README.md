# Dataset Studio - Guide de Démarrage

Dataset Studio est une application Tkinter pour éditer et générer des descriptions d'images avec Ollama.

## 📋 Prérequis

- Python 3.9+
- Ollama en cours d'exécution (`ollama serve`)
- Les dépendances Python (voir `pyproject.toml`)

## 🚀 Installation et Démarrage

### Launcher - Interface de Configuration (recommandé)
Lance l'interface de configuration avancée permettant de choisir le mode, configurer Ollama, et gérer les paramètres.

```bash
python main.py --launcher
```

**Fonctionnalités du Launcher :**
- ⚙️ **Onglet Configuration** : Sélection du mode (édition/captioning), test de connexion Ollama, sélection du modèle, choix des fichiers
- 🔧 **Onglet Avancé** : Ajustement de la température, taille du contexte, URL personnalisée d'Ollama
- 💾 **Persistance des paramètres** : Les réglages sont sauvegardés dans `settings.json` et réutilisés au prochain démarrage
- 🌙 **Dark Mode** : Interface cohérente avec thème sombre

### Mode Génération (défaut)
Génère des descriptions pour toutes les images du dossier (si pas déjà générées).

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
├── config.py                  # Configuration globale
├── settings.json              # Paramètres persistants (générés au premier démarrage)
├── core/
│   └── ai_client.py           # Client Ollama + traitement images
├── utils/
│   └── text_tools.py          # Outils textuels (NLTK, SpellChecker, Regex)
└── ui/
    ├── launcher_window.py     # Interface de configuration (LauncherApp)
    └── caption_window.py      # Interface principale (CaptionApp)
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
