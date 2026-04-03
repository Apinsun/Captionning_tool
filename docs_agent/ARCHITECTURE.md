# 📐 Architecture du Projet Dataset Studio

## 🎯 Vue d'ensemble

**Dataset Studio** est une application de desktop pour éditer et générer automatiquement des descriptions d'images à l'aide d'Ollama (modèles de vision locale). L'application a été refactorisée d'un **script monolithique de 600+ lignes** vers une **architecture modulaire et découplée**.

### Objectif du refactoring
- ✅ **Éliminer les variables globales**
- ✅ **Séparer les responsabilités** (UI, IA, traitement texte)
- ✅ **Faciliter la maintenance et les tests**
- ✅ **Permettre la réutilisation des modules**

---

## 📁 Structure du projet

```
dataset-studio/
├── main.py                    # Point d'entrée (CLI, orchestration)
├── config.py                  # Configuration centralisée (0 import interne)
├── core/
│   ├── __init__.py
│   └── ai_client.py           # Logique Ollama + traitement images
├── utils/
│   ├── __init__.py
│   └── text_tools.py          # Analyse textuelle (NLTK, Regex, SpellChecker)
├── ui/
│   ├── __init__.py
│   └── caption_window.py      # Interface Tkinter (classe CaptionApp)
├── README.md                  # Guide utilisateur
└── ARCHITECTURE.md            # Ce document
```

---

## 🔌 Architecture en couches

```
┌─────────────────────────────────────────────────┐
│           MAIN.PY (Orchestration)              │
│    - Parse arguments CLI                       │
│    - Charge prompt custom                      │
│    - Instancie et lance CaptionApp            │
└─────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────┐
│        CONFIG.PY (Configuration statique)       │
│    - Constantes IA (modèle, URL, tokens)       │
│    - Palette de couleurs UI                    │
│    - Polices, dimensions                       │
│    - Tags Tkinter                              │
└─────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────┐
│     CAPTION_WINDOW.PY (CaptionApp - Contrôleur)│
│    • État applicatif (historique, index)       │
│    • Coordonne UI ↔ AI ↔ Text tools           │
│    • Gère les événements Tkinter               │
│    • Orchestre BatchImageProcessor             │
└─────────────────────────────────────────────────┘
         ↙              ↓              ↘
  ┌──────────┐  ┌──────────┐  ┌──────────────────┐
  │ AI_CLIENT│  │TEXT_TOOLS│  │TKINTER WIDGETS  │
  └──────────┘  └──────────┘  └──────────────────┘
```

---

## 📦 Responsabilités de chaque module

### 🚀 **main.py** - Orchestration CLI
**Responsabilité** : Point d'entrée, parsing, configuration

```python
def main():
    args = parse_arguments()           # --dir, --edit, --prompt
    validate_image_directory(args.dir) # Validation
    config.PROMPT = load_custom_prompt(args.prompt)  # Override prompt
    app = CaptionApp(args.dir, args.edit)  # Instanciation
    app.run()                          # Lancement UI
```

**Dépendances** : `config`, `ui.caption_window`  
**Pas de** : Tkinter, Ollama, traitement texte

---

### ⚙️ **config.py** - Configuration centralisée
**Responsabilité** : Toutes les constantes (modèle, couleurs, dimensions, etc.)

```python
# Modèle IA
MODELE_OLLAMA = "huihui_ai/qwen3-vl-abliterated:32b-thinking-q4_K_M"
URL_OLLAMA = "http://localhost:11434/api/generate"
TAILLE_CONTEXTE = 4096

# Palette UI
BG_MAIN = "#1e1e1e"
FG_TEXT = "#e0e0e0"
ACCENT = "#4da6ff"

# Layout
WINDOW_WIDTH = 1100
RATIO_IMAGE = 0.6   # 60% écran pour image
RATIO_TEXT = 0.4    # 40% pour texte

# Prompt
PROMPT = DEFAULT_PROMPT  # Overridable via --prompt
```

**Avantage** : Changer la config sans toucher au code  
**Dépendances** : Aucune (module indépendant)

---

### 🤖 **core/ai_client.py** - Intelligence Artificielle & Images

#### **Classe OllamaClient**
Communique avec l'API Ollama.

```python
client = OllamaClient(model=config.MODELE_OLLAMA, url=config.URL_OLLAMA)
description, metadata = client.generate_description(
    image_b64=base64_image,
    prompt=config.PROMPT,
    temperature=0.2
)
# metadata = {"duree": 4.2, "tokens": 512, "tokens_per_sec": 121.9}
```

#### **Classe BatchImageProcessor**
Orchestre le traitement complet (chargement + génération).

```python
processor = BatchImageProcessor(
    dossier_images="C:\\Images",
    mode_edition=False,  # Ou True pour édition pur
    on_progress=callback_ui,    # Appelé après chaque image
    on_complete=callback_final  # Appelé à la fin
)
historique = processor.process_images(config.PROMPT)
```

**Mode édition** : Charger les fichiers .txt existants  
**Mode génération** : Générér via Ollama OU charger si fichier existe déjà

**Fonctions statiques** :
- `encode_image_to_base64(path)` - Redimensionne + encode en JPEG
- `resize_image(path, max_pixels)` - Limiter la résolution

**Dépendances** : `requests`, `PIL`, `tqdm`, `config`  
**Pas de** : Tkinter, NLTK, SpellChecker

---

### 📝 **utils/text_tools.py** - Analyse Textuelle

**Responsabilité** : Toutes les opérations sur le texte

#### Surlignages
```python
# Détecte fautes orthographiques
highlight_spelling_errors(text_widget, spell_checker)

# Surligne résultats recherche (regex avec `|` pour OR)
highlight_search(text_widget, "mot1|mot2|mot3")

# Surligne noms (NN) et adjectifs (JJ) avec NLTK
highlight_grammar(text_widget)
```

#### Corrections orthographiques
```python
suggestions = get_spelling_suggestions(spell_checker, "helo")  # ["hello", "help"]
apply_spelling_correction(text_widget, word_start, word_end, "hello")
```

#### Manipulation textuelle
```python
delete_previous_word(text_widget)  # Ctrl+Backspace smart
delete_next_word(text_widget)      # Ctrl+Delete smart
undo_action(text_widget)           # Ctrl+Z
redo_action(text_widget)           # Ctrl+Y
clear_undo_stack(text_widget)      # Reset historique
```

#### Initialisation NLTK
```python
init_nltk_async()  # Lance en thread non-bloquant
setup_nltk()       # Télécharge ressources
```

**Philosophie** : **Fonctions pures**, pas de logique UI  
**All arguments** : Widgets/données passées en paramètres  
**Dépendances** : `nltk`, `spellchecker`, `re`, `tkinter` (widgets uniquement)  
**Pas de** : `config`, `ai_client`, architecture globale

---

### 🎨 **ui/caption_window.py** - Interface Tkinter

#### **Classe CaptionApp**
Chef d'orchestre principal. Encapsule :
- **État applicatif** : `historique`, `index_actuel`, `taille_police_texte`
- **Widgets Tkinter** : `text_box`, `label_img`, `entry_search`, boutons
- **Coordonnation** : Relie UI ↔ text_tools ↔ ai_client

#### Cycle de vie
```python
app = CaptionApp(dossier_images, mode_edition)
app.run()
    ├─ setup_ui()              # Crée tous les widgets
    ├─ setup_keybindings()     # Raccourcis clavier
    ├─ setup_text_tags()       # Surlignages
    ├─ start_image_processing()  # Lance worker thread
    └─ root.mainloop()         # Boucle Tkinter
```

#### Événements clavier
| Raccourci | Méthode | Action |
|-----------|---------|--------|
| Alt+← / Page Up | `on_previous()` | Image précédente |
| Alt+→ / Page Down | `on_next()` | Image suivante |
| Ctrl+S | `on_save()` | Sauvegarde .txt |
| Ctrl+Z | `on_undo()` | Annuler |
| Ctrl+Y | `on_redo()` | Refaire |
| Ctrl++ | `on_zoom_in()` | Augmenter police |
| Ctrl+- | `on_zoom_out()` | Diminuer police |
| Clic droit | `on_right_click()` | Menu suggestions |

#### Intégration text_tools
```python
# Au changement du texte
self.text_box.bind("<KeyRelease>", self.on_text_change)
    └─ highlight_spelling_errors(...)  # Détecte fautes
    └─ highlight_search(...)           # Surligne recherche
    └─ highlight_grammar(...)          # NLTK tags
```

#### Intégration ai_client
```python
self.processor = BatchImageProcessor(
    dossier_images=self.dossier_images,
    mode_edition=self.mode_edition,
    on_progress=self.update_progress_label,  # Appelé après chaque image
    on_complete=self.on_generation_complete  # Appelé à la fin
)
```

**Callback update_progress_label** : Le pont de données
```python
def update_progress_label(self, index: int, total: int, nom_fichier: str, item_dict: Dict):
    self.historique.append(item_dict)  # ← Pont de données !
    self.display_image_at_index(len(self.historique) - 1)
```

**Dépendances** : `config`, `utils.text_tools`, `core.ai_client`, `tkinter`, `PIL`

---

## 🔄 Flux de données

### Mode Édition (Lire fichiers existants)

```
1. main.py --dir "C:\Images" --edit
    ↓
2. CaptionApp.__init__() crée l'UI
    ↓
3. CaptionApp.start_image_processing() lance thread
    ↓
4. BatchImageProcessor._process_mode_edition()
    - Lit C:\Images\*.{jpg,png,jpeg,webp}
    - Pour chaque image, lit le fichier .txt associé
    - Crée item = {"image": path, "texte": contenu, "metadata": {}}
    ↓
5. Appelle on_progress(index, total, nom_fichier, item)
    ↓
6. CaptionApp.update_progress_label() reçoit item
    - Ajoute à self.historique
    - Affiche avec display_image_at_index()
    ↓
7. Boucle jusqu'à fin
    ↓
8. Appelle on_complete(total, message)
    ↓
9. CaptionApp.on_generation_complete()
    - Affiche premier item
    - Cleanup
```

### Mode Génération (Avec Ollama)

```
1. main.py --dir "C:\Images"  (sans --edit)
    ↓
2. CaptionApp.__init__() + start_image_processing()
    ↓
3. BatchImageProcessor._process_mode_generation()
    ┌─────────────────────────────────────────┐
    │ Pour chaque image :                     │
    ├─────────────────────────────────────────┤
    ├─ Vérifie si .txt existe                │
    │   ✓ Oui → Charge et saute à #5        │
    │   ✗ Non → Génère via Ollama (#4)      │
    ├─ Redimensionne si > MAX_PIXELS        │
    ├─ Encode en Base64                      │
    ├─ Appelle OllamaClient.generate_description()
    │   │   ↓ POST http://localhost:11434/api/generate
    │   │   ↓ Retourne description + metadata
    │   └─ Sauvegarde dans fichier .txt      │
    ├─ Crée item {"image", "texte", "metadata"} │
    └─ Ajoute à self.historique              │
    ↓
5. Appelle on_progress(index, total, nom_fichier, item)
    ↓
6. CaptionApp.update_progress_label()
    - Ajoute à self.historique (pont de données!)
    - Affiche via display_image_at_index()
    ↓
7. root.after() pour thread-safety Tkinter
    ↓
Boucle + on_complete() → on_generation_complete()
```

---

## 🌉 Le Pont de Données (Clé de l'architecture)

### Problème original (monolithique)
```python
# Tout en une seule fonction avec une boucle
for image in images:
    generate_description(image)  # Appel IA
    historique.append(result)
    afficher_index(len(historique) - 1)  # Direct !
```

### Problème du refactoring initial
```
BatchImageProcessor.historique ≠ CaptionApp.historique
"Dossier vide" ! ❌
```

### Solution : Transmission via callback

```python
# ① ai_client.py : on_progress reçoit maintenant l'item
self.on_progress(index, total, nom_fichier, item_dict)

# ② caption_window.py : Le callback reçoit et ajoute
def update_progress_label(self, index, total, nom_fichier, item_dict):
    self.historique.append(item_dict)  # ← Pont !
    self.display_image_at_index(len(self.historique) - 1)
```

**Avantage** : Couplage faible, données transmises explicitement ✅

---

## 🎯 Avantages de cette architecture

| Aspect | Avant (Monolithique) | Après (Modulaire) |
|--------|----------------------|-------------------|
| **Lignes de code** | 600+ en 1 fichier | 300-400 par module |
| **Variables globales** | 20+ | 0 |
| **Testabilité** | Difficile | Facile (modules découplés) |
| **Réutilisabilité** | Impossible | ✓ text_tools, ai_client |
| **Maintenabilité** | Fastidieuse | Claire (séparation responsabilités) |
| **Scalabilité** | Limitée | ✓ Peut ajouter d'autres UIs |

---

## 🔗 Dépendances

### Interne (modules du projet)
- `main.py` → `config`, `ui.caption_window`
- `caption_window.py` → `config`, `utils.text_tools`, `core.ai_client`
- `ai_client.py` → `config`
- `text_tools.py` → aucun module interne

### Externes (packages)
```
requests        # Communication HTTP Ollama
pillow          # Redimensionnement images
tqdm            # Barre de progression
pyspellchecker  # Correction orthographique
nltk            # Tokenization, POS tagging
tkinter         # Interface (stdlib)
```

---

## 🐛 Débogage et logs

### Terminal (stdout)
```
✅ Prompt custom chargé depuis : custom.txt
✅ NLTK est prêt !
🚀 Démarrage en mode GÉNÉRATION
📊 [DEBUG] image_001.jpg:
   Temps IA    : 4.2 secondes
   Tokens      : 512 / 4096 (Prompt:128 + Rép:384)
   Vitesse     : 91.4 tokens/sec
🎉 Terminé ! 203 images traitées.
```

### UI (Labels)
- `lbl_titre` : Statut actuel ("Traitement 4/203 : image.jpg")
- `lbl_status` : Messages (✅ Sauvegardé, ❌ Erreur)
- `lbl_nom_affichage` : Fichier actuel

---

## 📖 Concepts clés

### État vs Stateless
- **CaptionApp** : **Stateful** (conserve historique, index)
- **text_tools** : **Stateless** (fonctions pures)
- **ai_client** : **Semi-stateful** (conserve historique pour la classe)

### Thread Safety
- Les callbacks utilisent `root.after()` pour éviter les race conditions
- NLTK est initialisé en thread séparé pour ne pas bloquer UI

### Callback Pattern
```
Producer (ai_client) → emit(data) → Consumer (caption_window)
```
Découpage des responsabilités via callbacks au lieu de return synchrone.

---

## 🚀 Points d'extensibilité

1. **Nouvelle UI** : Créer `ui/other_ui.py` avec CaptionApp interface
2. **Autre modèle IA** : Remplacer OllamaClient par GroqClient, AnthropicClient, etc.
3. **Autre correcteur** : Remplacer pyspellchecker dans text_tools
4. **Parsers texte** : Ajouter spaCy, transformers, BERTopic

---

## 📚 Résumé

- **main.py** : Chauffeur (arguments → démarrage)
- **config.py** : Coffre-fort de constantes
- **ai_client.py** : Cerveau IA + gestion d'images
- **text_tools.py** : Boîte à outils textuelle (pure)
- **caption_window.py** : Cœur de l'app (orchestration + UI)

Chaque module a une responsabilité unique, testable, maintenable. 🎉
