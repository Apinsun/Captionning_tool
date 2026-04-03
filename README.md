# Dataset Studio - Guide de Démarrage

Dataset Studio est une application Tkinter pour éditer et générer des descriptions d'images avec Ollama.

## 📋 Prérequis

- Python 3.9+
- Ollama en cours d'exécution (`ollama serve`)
- Les dépendances Python (voir `pyproject.toml`)

## 🚀 Installation et Démarrage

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
├── main.py                 # Point d'entrée
├── config.py               # Configuration globale
├── core/
│   └── ai_client.py        # Client Ollama + traitement images
├── utils/
│   └── text_tools.py       # Outils textuels (NLTK, SpellChecker, Regex)
└── ui/
    └── caption_window.py   # Interface Tkinter (classe CaptionApp)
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
- **caption_window.py** : Interface Tkinter orchestrant tout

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
