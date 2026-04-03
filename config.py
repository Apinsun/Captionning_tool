"""
Configuration globale et constantes pour Dataset Studio.

Ce module centralise tous les paramètres de l'application :
- Modèle IA et API
- Limites de traitement
- Prompt par défaut
- Paramètres UI
"""

# ==========================================
# 🤖 CONFIGURATION IA (OLLAMA)
# ==========================================
MODELE_OLLAMA = "huihui_ai/qwen3-vl-abliterated:32b-thinking-q4_K_M"
URL_OLLAMA = "http://localhost:11434/api/generate"
TAILLE_CONTEXTE = 4096
MAX_PIXELS = 1_000_000

# Paramètres de génération
GENERATION_PARAMS = {
    "temperature": 0.2,
    "top_p": 0.9,
    "num_ctx": TAILLE_CONTEXTE,
}

# Option: décharger le modèle de la VRAM après génération des captions
UNLOAD_AFTER_CAPTION = False  # Peut être changé par le launcher

# ==========================================
# 📝 PROMPT PAR DÉFAUT
# ==========================================
DEFAULT_PROMPT = """
Describe this image in a natural and highly detailed manner. 
Focus on the following elements in order:
1. Subject: Identify the main subject, their appearance, clothing, and textures.
2. Pose & Action: Describe the exact posture, placement of hands, and the overall movement or stillness.
3. Lighting & Colors: Detail the lighting source, shadows, and the dominant color palette.
4. Environment: Describe the background elements and the spatial relationship between the subject and the setting.
5. Style: Mention the artistic medium (photography, 2.5D digital art, oil painting, etc.) and the overall atmosphere.

Avoid buzzwords like "masterpiece" or "stunning". Be literal, objective, and exhaustive. 
Start the description directly without any introductory filler.
"""

# Sera remplacé par main.py si un fichier --prompt est fourni
PROMPT = DEFAULT_PROMPT

# ==========================================
# ✅ PROMPT D'ÉVALUATION
# ==========================================
DEFAULT_EVAL_PROMPT = """Voici une image et sa description : '{caption}'. Cette description est-elle globalement correcte ? Sois tolérant : ignore les petits détails manquants et si tu as un doute, considère qu'elle est bonne. S'il n'y a pas de contradiction majeure ou d'hallucination évidente, réponds UNIQUEMENT par 'OUI'. Si tu détectes une erreur grave et flagrante, réponds 'NON - ' suivi d'une courte explication."""

# ==========================================
# 🎨 CONFIGURATION UI (TKINTER)
# ==========================================
# Palette de couleurs
BG_MAIN = "#1e1e1e"           # Fond principal (sombre)
BG_TEXT = "#2d2d2d"           # Fond du texte
FG_TEXT = "#e0e0e0"           # Texte principal
ACCENT = "#4da6ff"            # Accent (bleu)
COLOR_ERROR = "#f44336"        # Rouge erreur
COLOR_SUCCESS = "#4CAF50"      # Vert succès
COLOR_WARNING = "#ff9800"      # Orange warning

# Police par défaut
FONT_NORMAL = ("Consolas", 14)
FONT_TITLE = ("Arial", 14, "bold")
FONT_BOLD = ("Consolas", 14, "bold")
TAILLE_POLICE_INITIALE = 14

# Fenêtre
WINDOW_WIDTH = 1100
WINDOW_HEIGHT = 650
RATIO_IMAGE = 0.6              # 60% de l'écran pour l'image
RATIO_TEXT = 0.4               # 40% pour le texte

# ==========================================
# 📁 FORMATS DE FICHIERS ACCEPTÉS
# ==========================================
FORMATS_IMAGE = ('.png', '.jpg', '.jpeg', '.webp')

# ==========================================
# 🏷️ TAGS TKINTER TEXT WIDGET
# ==========================================
TAGS_CONFIG = {
    "faute": {
        "underline": True,
        "foreground": "#ff5555"
    },
    "search_match": {
        "background": "#ffe600",
        "foreground": "black",
        "font": ("Consolas", 14, "bold")
    },
    "mot_important": {
        "foreground": "#7fb3d5",
        "font": ("Consolas", 14, "bold")
    }
}
