"""
Écran de configuration/launcher principal.

Responsabilités:
- Interface de sélection du mode
- Test de connexion Ollama
- Récupération dynamique des modèles
- Configuration des paramètres (température, contexte)
- Sélection des fichiers (dossier images, prompt custom)
- Sauvegarde/chargement des paramètres (settings.json)
- Lancement de l'application

Architecture:
- LauncherApp : fenêtre modale principale
- Deux frames : "Configuration" et "Avancé"
- Interface sombre (dark mode)
- Bouton "Lancer" sur chaque page
"""

import os
import json
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from pathlib import Path
from typing import Optional, Dict

import config
from core.ai_client import test_ollama_connection, get_available_models
from ui.caption_window import CaptionApp
from ui.sorting_window import SortingApp
from ui.checker_window import CheckerApp
from ui.evaluator_window import EvaluatorApp


# ==========================================
# ⚙️ GESTION DES SETTINGS
# ==========================================

SETTINGS_FILE = "settings.json"


def load_settings() -> Dict:
    """Charge les paramètres sauvegardés depuis settings.json."""
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return get_default_settings()
    return get_default_settings()


def get_default_settings() -> Dict:
    """Retourne les paramètres par défaut."""
    return {
        "mode": "edition",  # ou "captioning"
        "dossier_images": "",
        "prompt_custom": "",
        "modele": config.MODELE_OLLAMA,
        "temperature": 0.2,
        "num_ctx": config.TAILLE_CONTEXTE,
        "url_ollama": "http://127.0.0.1:11434",
        "unload_after_caption": False,  # Nouveau: décharger le modèle après caption
    }


def save_settings(settings: Dict):
    """Sauvegarde les paramètres dans settings.json."""
    try:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(settings, f, indent=2, ensure_ascii=False)
    except Exception as e:
        print(f"⚠️ Erreur sauvegarde settings: {e}")


# ==========================================
# 🚀 APPLICATION LAUNCHER
# ==========================================

class LauncherApp:
    """Interface de configuration pré-lancement (Dark Mode)."""
    
    def __init__(self):
        """Initialise l'interface."""
        self.root = tk.Tk()
        self.root.title("Dataset Studio - Configuration")
        self.root.geometry("650x550")
        self.root.resizable(False, False)
        self.root.configure(bg=config.BG_MAIN)
        
        # Charger les settings précédents
        self.settings = load_settings()
        
        # États
        self.ollama_ok = False
        self.models = []
        
        # Vue actuelle
        self.current_view = "config"  # "config" ou "advanced"
        
        # Centrer la fenêtre
        self.center_window()
        
        # Créer l'UI
        self.setup_ui()
        
        # Tester Ollama automatiquement au démarrage
        self.root.after(500, self.auto_test_ollama)
    
    def center_window(self):
        """Centre la fenêtre sur l'écran."""
        self.root.update_idletasks()
        x = (self.root.winfo_screenwidth() // 2) - (650 // 2)
        y = (self.root.winfo_screenheight() // 2) - (550 // 2)
        self.root.geometry(f"+{x}+{y}")
    
    def setup_ui(self):
        """Construit l'interface complète."""
        # === HEADER AVEC DEUX BOUTONS ===
        header_frame = tk.Frame(self.root, bg=config.BG_MAIN, height=50)
        header_frame.pack(fill=tk.X, padx=10, pady=10)
        header_frame.pack_propagate(False)
        
        self.btn_config = tk.Button(
            header_frame,
            text="⚙️ Configuration",
            command=self.show_config_view,
            bg=config.ACCENT,
            fg="white",
            font=("Arial", 11, "bold"),
            relief=tk.RAISED,
            bd=2,
            height=2
        )
        self.btn_config.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)
        
        self.btn_advanced = tk.Button(
            header_frame,
            text="🔧 Avancé",
            command=self.show_advanced_view,
            bg="#555555",
            fg=config.FG_TEXT,
            font=("Arial", 11, "bold"),
            relief=tk.FLAT,
            bd=2,
            height=2
        )
        self.btn_advanced.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)
        
        # === CONTENT AREA ===
        self.content_frame = tk.Frame(self.root, bg=config.BG_MAIN)
        self.content_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # === FRAMES DE CONTENU ===
        self.frame_config = tk.Frame(self.content_frame, bg=config.BG_MAIN)
        self.frame_advanced = tk.Frame(self.content_frame, bg=config.BG_MAIN)
        
        self.setup_config_tab()
        self.setup_advanced_tab()
        
        # Afficher la vue Configuration par défaut
        self.show_config_view()
    
    def show_config_view(self):
        """Affiche l'onglet Configuration."""
        self.frame_advanced.pack_forget()
        self.frame_config.pack(fill=tk.BOTH, expand=True)
        
        self.current_view = "config"
        self.btn_config.config(bg=config.ACCENT, relief=tk.RAISED)
        self.btn_advanced.config(bg="#555555", relief=tk.FLAT)
    
    def show_advanced_view(self):
        """Affiche l'onglet Avancé."""
        self.frame_config.pack_forget()
        self.frame_advanced.pack(fill=tk.BOTH, expand=True)
        
        self.current_view = "advanced"
        self.btn_config.config(bg="#555555", relief=tk.FLAT)
        self.btn_advanced.config(bg=config.ACCENT, relief=tk.RAISED)
    
    def create_label_frame(self, parent, title: str):
        """Crée un pseudo-LabelFrame en dark mode."""
        frame = tk.Frame(parent, bg=config.BG_MAIN)
        
        # Titre
        lbl_title = tk.Label(
            frame,
            text=title,
            bg=config.BG_MAIN,
            fg=config.ACCENT,
            font=("Arial", 10, "bold")
        )
        lbl_title.pack(anchor=tk.W, pady=(5, 5))
        
        # Cadre de contenu
        content_frame = tk.Frame(frame, bg=config.BG_TEXT)
        content_frame.pack(fill=tk.X, padx=5, pady=(0, 10))
        
        return frame, content_frame
    
    def setup_config_tab(self):
        """Onglet Configuration: Ollama + fichiers (radio buttons supprimés)."""
        
        # === OLLAMA ===
        frame_ollama, inner_ollama = self.create_label_frame(self.frame_config, "🤖 Ollama")
        frame_ollama.pack(fill=tk.X, pady=5)
        
        # Bouton test
        self.btn_test = tk.Button(
            inner_ollama,
            text="⚡ Tester connexion",
            command=self.test_ollama,
            bg="#666666",
            fg="white",
            font=("Arial", 10, "bold"),
            relief=tk.RAISED,
            bd=1
        )
        self.btn_test.pack(anchor=tk.W, padx=10, pady=5)
        
        # Status
        self.lbl_status = tk.Label(
            inner_ollama,
            text="❌ Ollama non disponible",
            bg=config.BG_TEXT,
            fg="#ff5555",
            font=("Arial", 10, "bold")
        )
        self.lbl_status.pack(anchor=tk.W, padx=10, pady=5)
        
        # Sélection modèle
        frame_model = tk.Frame(inner_ollama, bg=config.BG_TEXT)
        frame_model.pack(fill=tk.X, padx=10, pady=5)
        
        tk.Label(
            frame_model,
            text="Modèle:",
            bg=config.BG_TEXT,
            fg=config.FG_TEXT,
            font=("Arial", 10)
        ).pack(side=tk.LEFT)
        
        self.model_var = tk.StringVar(value=self.settings["modele"])
        self.model_combo = ttk.Combobox(
            frame_model,
            textvariable=self.model_var,
            state="readonly",
            width=35,
            values=self.models,
            font=("Arial", 9)
        )
        self.model_combo.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        
        # === FICHIERS ===
        frame_files, inner_files = self.create_label_frame(self.frame_config, "📁 Fichiers")
        frame_files.pack(fill=tk.X, pady=5)
        
        # Dossier images
        frame_dir = tk.Frame(inner_files, bg=config.BG_TEXT)
        frame_dir.pack(fill=tk.X, padx=10, pady=5)
        
        tk.Label(
            frame_dir,
            text="Dossier images:",
            bg=config.BG_TEXT,
            fg=config.FG_TEXT,
            font=("Arial", 10)
        ).pack(side=tk.LEFT)
        
        self.dir_var = tk.StringVar(value=self.settings["dossier_images"])
        entry_dir = tk.Entry(
            frame_dir,
            textvariable=self.dir_var,
            bg=config.BG_MAIN,
            fg=config.FG_TEXT,
            font=("Arial", 9),
            insertbackground=config.FG_TEXT
        )
        entry_dir.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        
        tk.Button(
            frame_dir,
            text="📂",
            command=self.browse_directory,
            bg="#666666",
            fg="white",
            font=("Arial", 10),
            width=3,
            relief=tk.RAISED,
            bd=1
        ).pack(side=tk.LEFT, padx=2)
        
        # Prompt custom
        frame_prompt = tk.Frame(inner_files, bg=config.BG_TEXT)
        frame_prompt.pack(fill=tk.X, padx=10, pady=5)
        
        tk.Label(
            frame_prompt,
            text="Override prompt:",
            bg=config.BG_TEXT,
            fg=config.FG_TEXT,
            font=("Arial", 10)
        ).pack(side=tk.LEFT)
        
        self.prompt_var = tk.StringVar(value=self.settings["prompt_custom"])
        entry_prompt = tk.Entry(
            frame_prompt,
            textvariable=self.prompt_var,
            bg=config.BG_MAIN,
            fg=config.FG_TEXT,
            font=("Arial", 9),
            insertbackground=config.FG_TEXT
        )
        entry_prompt.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        
        tk.Button(
            frame_prompt,
            text="📄",
            command=self.browse_prompt,
            bg="#666666",
            fg="white",
            font=("Arial", 10),
            width=3,
            relief=tk.RAISED,
            bd=1
        ).pack(side=tk.LEFT, padx=2)
        
        # === GRILLE DE 4 BOUTONS D'ACTION ===
        action_frame = tk.Frame(self.frame_config, bg=config.BG_MAIN)
        action_frame.pack(fill=tk.X, pady=(10, 0))
        
        # Bouton 1: Captioning
        btn_captioning = tk.Button(
            action_frame,
            text="🤖 Captioning",
            command=self.launch_app_captioning,
            bg="#FF6B6B",
            fg="white",
            font=("Arial", 10, "bold"),
            height=2,
            relief=tk.RAISED,
            bd=1
        )
        btn_captioning.pack(fill=tk.BOTH, expand=True, side=tk.LEFT, padx=(0, 5))
        
        # Bouton 2: Édition
        btn_editing = tk.Button(
            action_frame,
            text="✏️ Édition",
            command=self.launch_app_editing,
            bg="#4ECDC4",
            fg="white",
            font=("Arial", 10, "bold"),
            height=2,
            relief=tk.RAISED,
            bd=1
        )
        btn_editing.pack(fill=tk.BOTH, expand=True, side=tk.LEFT, padx=(0, 5))
        
        # Bouton 3: Tri
        btn_sorting = tk.Button(
            action_frame,
            text="📂 Tri",
            command=self.launch_app_sorting,
            bg="#95E1D3",
            fg="white",
            font=("Arial", 10, "bold"),
            height=2,
            relief=tk.RAISED,
            bd=1
        )
        btn_sorting.pack(fill=tk.BOTH, expand=True, side=tk.LEFT, padx=(0, 5))
        
        # Bouton 4: Vérificateur
        btn_checker = tk.Button(
            action_frame,
            text="✅ Vérif.",
            command=self.launch_app_checker,
            bg="#FFE66D",
            fg="#333333",
            font=("Arial", 10, "bold"),
            height=2,
            relief=tk.RAISED,
            bd=1
        )
        btn_checker.pack(fill=tk.BOTH, expand=True, side=tk.LEFT, padx=0)
        
        # Bouton 5: Évaluateur IA
        btn_evaluator = tk.Button(
            action_frame,
            text="🤖 Eval.IA",
            command=self.launch_app_evaluator,
            bg="#B19CD9",
            fg="white",
            font=("Arial", 10, "bold"),
            height=2,
            relief=tk.RAISED,
            bd=1
        )
        btn_evaluator.pack(fill=tk.BOTH, expand=True, side=tk.LEFT, padx=0)
    
    def setup_advanced_tab(self):
        """Onglet Avancé: température, num_ctx, URL Ollama."""
        
        # === TEMPÉRATURE ===
        frame_temp, inner_temp = self.create_label_frame(self.frame_advanced, "🌡️ Température (Créativité)")
        frame_temp.pack(fill=tk.X, pady=5)
        
        frame_temp_inner = tk.Frame(inner_temp, bg=config.BG_TEXT)
        frame_temp_inner.pack(fill=tk.X, padx=10, pady=5)
        
        tk.Label(
            frame_temp_inner,
            text="0.0 (Déterministe)",
            bg=config.BG_TEXT,
            fg=config.FG_TEXT,
            font=("Arial", 9)
        ).pack(side=tk.LEFT)
        
        self.temp_var = tk.DoubleVar(value=self.settings["temperature"])
        temp_scale = tk.Scale(
            frame_temp_inner,
            from_=0.0,
            to=1.0,
            orient=tk.HORIZONTAL,
            variable=self.temp_var,
            resolution=0.05,
            bg=config.BG_MAIN,
            fg=config.FG_TEXT,
            troughcolor=config.BG_TEXT,
            highlightthickness=0
        )
        temp_scale.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=10)
        
        self.lbl_temp_value = tk.Label(
            frame_temp_inner,
            text=f"{self.temp_var.get():.2f}",
            bg=config.BG_TEXT,
            fg=config.FG_TEXT,
            font=("Arial", 9)
        )
        self.lbl_temp_value.pack(side=tk.LEFT, padx=5)
        
        tk.Label(
            frame_temp_inner,
            text="1.0 (Aléatoire)",
            bg=config.BG_TEXT,
            fg=config.FG_TEXT,
            font=("Arial", 9)
        ).pack(side=tk.LEFT)
        
        temp_scale.config(command=lambda v: self.lbl_temp_value.config(
            text=f"{float(v):.2f}"
        ))
        
        # === CONTEXT SIZE ===
        frame_ctx, inner_ctx = self.create_label_frame(self.frame_advanced, "💾 Taille du contexte")
        frame_ctx.pack(fill=tk.X, pady=5)
        
        frame_ctx_inner = tk.Frame(inner_ctx, bg=config.BG_TEXT)
        frame_ctx_inner.pack(fill=tk.X, padx=10, pady=5)
        
        tk.Label(
            frame_ctx_inner,
            text="Tokens:",
            bg=config.BG_TEXT,
            fg=config.FG_TEXT,
            font=("Arial", 10)
        ).pack(side=tk.LEFT)
        
        self.ctx_var = tk.IntVar(value=self.settings["num_ctx"])
        spinbox_ctx = tk.Spinbox(
            frame_ctx_inner,
            from_=512,
            to=32768,
            increment=512,
            textvariable=self.ctx_var,
            width=10,
            bg=config.BG_MAIN,
            fg=config.FG_TEXT,
            font=("Arial", 9)
        )
        spinbox_ctx.pack(side=tk.LEFT, padx=10)
        
        tk.Label(
            frame_ctx_inner,
            text="(Plus = Plus lent + Contexte)",
            bg=config.BG_TEXT,
            fg=config.FG_TEXT,
            font=("Arial", 9)
        ).pack(side=tk.LEFT, padx=10)
        
        # === URL OLLAMA ===
        frame_url, inner_url = self.create_label_frame(self.frame_advanced, "🔗 URL Ollama")
        frame_url.pack(fill=tk.X, pady=5)
        
        frame_url_inner = tk.Frame(inner_url, bg=config.BG_TEXT)
        frame_url_inner.pack(fill=tk.X, padx=10, pady=5)
        
        tk.Label(
            frame_url_inner,
            text="URL:",
            bg=config.BG_TEXT,
            fg=config.FG_TEXT,
            font=("Arial", 10)
        ).pack(side=tk.LEFT)
        
        self.url_var = tk.StringVar(value=self.settings["url_ollama"])
        entry_url = tk.Entry(
            frame_url_inner,
            textvariable=self.url_var,
            bg=config.BG_MAIN,
            fg=config.FG_TEXT,
            font=("Arial", 9),
            insertbackground=config.FG_TEXT
        )
        entry_url.pack(side=tk.LEFT, padx=10, fill=tk.X, expand=True)
        
        # === DÉCHARGER MODÈLE APRÈS CAPTION ===
        frame_unload, inner_unload = self.create_label_frame(self.frame_advanced, "💾 Gestion mémoire GPU")
        frame_unload.pack(fill=tk.X, pady=5)
        
        self.unload_var = tk.BooleanVar(value=self.settings.get("unload_after_caption", False))
        chk_unload = tk.Checkbutton(
            inner_unload,
            text="Décharger le modèle après les captions\n(Libère la VRAM GPU, rend plus lent)",
            variable=self.unload_var,
            bg=config.BG_TEXT,
            fg=config.FG_TEXT,
            selectcolor=config.BG_TEXT,
            activebackground=config.BG_TEXT,
            activeforeground=config.ACCENT,
            font=("Arial", 10),
            justify=tk.LEFT
        )
        chk_unload.pack(anchor=tk.W, padx=10, pady=5)
        
        # === GRILLE DE 4 BOUTONS D'ACTION ===
        action_frame = tk.Frame(self.frame_advanced, bg=config.BG_MAIN)
        action_frame.pack(fill=tk.X, pady=(10, 0))
        
        # Bouton 1: Captioning
        btn_captioning = tk.Button(
            action_frame,
            text="🤖 Captioning",
            command=self.launch_app_captioning,
            bg="#FF6B6B",
            fg="white",
            font=("Arial", 10, "bold"),
            height=2,
            relief=tk.RAISED,
            bd=1
        )
        btn_captioning.pack(fill=tk.BOTH, expand=True, side=tk.LEFT, padx=(0, 5))
        
        # Bouton 2: Édition
        btn_editing = tk.Button(
            action_frame,
            text="✏️ Édition",
            command=self.launch_app_editing,
            bg="#4ECDC4",
            fg="white",
            font=("Arial", 10, "bold"),
            height=2,
            relief=tk.RAISED,
            bd=1
        )
        btn_editing.pack(fill=tk.BOTH, expand=True, side=tk.LEFT, padx=(0, 5))
        
        # Bouton 3: Tri
        btn_sorting = tk.Button(
            action_frame,
            text="📂 Tri",
            command=self.launch_app_sorting,
            bg="#95E1D3",
            fg="white",
            font=("Arial", 10, "bold"),
            height=2,
            relief=tk.RAISED,
            bd=1
        )
        btn_sorting.pack(fill=tk.BOTH, expand=True, side=tk.LEFT, padx=(0, 5))
        
        # Bouton 4: Vérificateur
        btn_checker = tk.Button(
            action_frame,
            text="✅ Vérif.",
            command=self.launch_app_checker,
            bg="#FFE66D",
            fg="#333333",
            font=("Arial", 10, "bold"),
            height=2,
            relief=tk.RAISED,
            bd=1
        )
        btn_checker.pack(fill=tk.BOTH, expand=True, side=tk.LEFT, padx=0)
        
        # Bouton 5: Évaluateur IA
        btn_evaluator = tk.Button(
            action_frame,
            text="🤖 Eval.IA",
            command=self.launch_app_evaluator,
            bg="#B19CD9",
            fg="white",
            font=("Arial", 10, "bold"),
            height=2,
            relief=tk.RAISED,
            bd=1
        )
        btn_evaluator.pack(fill=tk.BOTH, expand=True, side=tk.LEFT, padx=0)
    
    def auto_test_ollama(self):
        """Teste Ollama automatiquement au démarrage."""
        self.test_ollama()
    
    def test_ollama(self):
        """Teste la connexion Ollama et peuple le dropdown."""
        self.btn_test.config(state=tk.DISABLED, text="⏳ Test en cours...")
        self.root.update()
        
        try:
            # Test de connexion simple
            if not test_ollama_connection():
                self.lbl_status.config(
                    text="❌ Ollama introuvable (http://127.0.0.1:11434)",
                    fg="#ff5555"
                )
                self.ollama_ok = False
                return
            
            # Récupérer les modèles
            url = self.url_var.get() or "http://127.0.0.1:11434"
            self.models = get_available_models(url)
            
            if not self.models:
                self.lbl_status.config(
                    text="⚠️ Aucun modèle trouvé (ollama pull qwen-vision)",
                    fg=config.COLOR_WARNING
                )
                self.ollama_ok = False
                return
            
            # Succès
            self.lbl_status.config(
                text=f"✅ Ollama OK - {len(self.models)} modèle(s) trouvé(s)",
                fg=config.COLOR_SUCCESS
            )
            self.ollama_ok = True
            
            # Mettre à jour le dropdown
            self.model_combo.config(values=self.models)
            
            # Si le modèle précédent existe dans la liste, le sélectionner
            if self.model_var.get() in self.models:
                self.model_combo.current(self.models.index(self.model_var.get()))
            else:
                # Sinon, sélectionner le premier
                if self.models:
                    self.model_combo.current(0)
            
        except Exception as e:
            self.lbl_status.config(
                text=f"❌ Erreur: {str(e)[:40]}",
                fg="#ff5555"
            )
            self.ollama_ok = False
        
        finally:
            self.btn_test.config(
                state=tk.NORMAL,
                text="⚡ Tester connexion"
            )
    
    def browse_directory(self):
        """Ouvre un sélecteur de dossier."""
        directory = filedialog.askdirectory(
            title="Sélectionner le dossier contenant les images",
            initialdir=self.dir_var.get() or os.path.expanduser("~")
        )
        if directory:
            self.dir_var.set(directory)
    
    def browse_prompt(self):
        """Ouvre un sélecteur de fichier prompt."""
        filepath = filedialog.askopenfilename(
            title="Sélectionner le fichier prompt (optionnel)",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
            initialdir=os.path.expanduser("~")
        )
        if filepath:
            self.prompt_var.set(filepath)
    
    def _validate_and_prepare(self, mode: str) -> bool:
        """Valide la configuration et prépare le lancement pour un mode donné."""
        
        # Validations
        if not self.dir_var.get():
            messagebox.showerror("Erreur", "Veuillez sélectionner un dossier d'images")
            return False
        
        if not os.path.exists(self.dir_var.get()):
            messagebox.showerror("Erreur", "Le dossier d'images n'existe pas")
            return False
        
        if mode == "captioning" and not self.ollama_ok:
            messagebox.showerror(
                "Erreur",
                "Ollama n'est pas disponible.\nPour le mode Captioning, Ollama est requis."
            )
            return False
        
        # Charger le prompt custom si fourni
        custom_prompt = ""
        if self.prompt_var.get():
            if not os.path.exists(self.prompt_var.get()):
                messagebox.showerror("Erreur", "Le fichier prompt n'existe pas")
                return False
            try:
                with open(self.prompt_var.get(), "r", encoding="utf-8") as f:
                    custom_prompt = f.read()
            except Exception as e:
                messagebox.showerror("Erreur", f"Impossible de lire le prompt: {e}")
                return False
        
        # Sauvegarder les settings
        settings_to_save = {
            "mode": mode,
            "dossier_images": self.dir_var.get(),
            "prompt_custom": self.prompt_var.get(),
            "modele": self.model_var.get(),
            "temperature": self.temp_var.get(),
            "num_ctx": self.ctx_var.get(),
            "url_ollama": self.url_var.get(),
            "unload_after_caption": self.unload_var.get(),
        }
        save_settings(settings_to_save)
        
        # Mettre à jour config
        config.MODELE_OLLAMA = self.model_var.get()
        config.URL_OLLAMA = self.url_var.get()
        config.TAILLE_CONTEXTE = self.ctx_var.get()
        config.GENERATION_PARAMS["temperature"] = self.temp_var.get()
        config.GENERATION_PARAMS["num_ctx"] = self.ctx_var.get()
        config.UNLOAD_AFTER_CAPTION = self.unload_var.get()
        
        if custom_prompt:
            config.PROMPT = custom_prompt
        
        return True
    
    def launch_app_captioning(self):
        """Lance en mode Captioning (IA)."""
        if not self._validate_and_prepare("captioning"):
            return
        
        self.root.destroy()
        
        try:
            app = CaptionApp(
                dossier_images=self.dir_var.get(),
                mode_edition=False
            )
            app.run()
        except Exception as e:
            messagebox.showerror("Erreur", f"Impossible de lancer l'app: {e}")
    
    def launch_app_editing(self):
        """Lance en mode Édition."""
        if not self._validate_and_prepare("editing"):
            return
        
        self.root.destroy()
        
        try:
            app = CaptionApp(
                dossier_images=self.dir_var.get(),
                mode_edition=True
            )
            app.run()
        except Exception as e:
            messagebox.showerror("Erreur", f"Impossible de lancer l'app: {e}")
    
    def launch_app_sorting(self):
        """Lance l'outil de Tri."""
        # Valider que le dossier source est configuré
        if not self.dir_var.get():
            messagebox.showerror("Erreur", "Veuillez d'abord sélectionner un dossier source")
            return
        
        # Fermer le launcher et lancer le tri
        self.root.destroy()
        app = SortingApp(source_dir=self.dir_var.get())
        app.run()
    
    def launch_app_checker(self):
        """Lance le Vérificateur Dataset."""
        # Valider que le dossier source est configuré
        if not self.dir_var.get():
            messagebox.showerror("Erreur", "Veuillez d'abord sélectionner un dossier dataset")
            return
        
        # Fermer le launcher et lancer le checker
        self.root.destroy()
        app = CheckerApp(dataset_dir=self.dir_var.get())
        app.run()
    
    def launch_app_evaluator(self):
        """Lance l'Évaluateur IA des Captions."""
        # Valider que le dossier source est configuré
        if not self.dir_var.get():
            messagebox.showerror("Erreur", "Veuillez d'abord sélectionner un dossier dataset")
            return
        
        # Vérifier qu'Ollama est disponible
        if not test_ollama_connection():
            messagebox.showerror("Erreur", "Ollama n'est pas disponible. Vérifiez que le service est démarré.")
            return
        
        # Fermer le launcher et lancer l'évaluateur
        self.root.destroy()
        model = self.settings.get("modelo", config.MODELE_OLLAMA)
        app = EvaluatorApp(dataset_dir=self.dir_var.get(), model=model)
        app.run()
    
    def run(self):
        """Lance la boucle Tkinter."""
        self.root.mainloop()
