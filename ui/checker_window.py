"""
Interface de Vérification d'Intégrité Dataset - Outil Dataset Studio.

Responsabilités:
- Scan récursif du dataset pour détecter erreurs de captions
- Affichage des résultats en interface sombre
- Rapport détaillé des fichiers manquants/vides

Architecture:
- CheckerApp : classe principale (fenêtre modale)
- Utilise utils.file_tools.scan_dataset_errors() pour la logique
"""

import tkinter as tk
from tkinter import filedialog, scrolledtext
from pathlib import Path
import os
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

import config
from utils import file_tools


class CheckerApp:
    """Application de vérification d'intégrité dataset."""
    
    def __init__(self, dataset_dir: str = "", parent=None):
        """
        Initialise l'application de vérification.
        
        Args:
            dataset_dir (str): Dossier du dataset à vérifier
            parent: Fenêtre parent (tk.Tk) pour créer une fenêtre modale (tk.Toplevel)
        """
        # Créer une fenêtre modale si parent fourni, sinon fenêtre principale
        self.is_modal = parent is not None
        if parent:
            self.root = tk.Toplevel(parent)
            self.root.transient(parent)
            self.root.grab_set()
        else:
            self.root = tk.Tk()
        
        self.root.title("Dataset Studio - Vérificateur d'Intégrité")
        self.root.geometry("1000x700")
        self.root.configure(bg=config.BG_MAIN)
        
        # Données
        self.dataset_dir = dataset_dir
        self.errors = []
        
        # Centrer la fenêtre
        self.center_window()
        
        # Créer l'UI
        self.setup_ui()
    
    def center_window(self):
        """Centre la fenêtre sur l'écran."""
        self.root.update_idletasks()
        x = (self.root.winfo_screenwidth() // 2) - (1000 // 2)
        y = (self.root.winfo_screenheight() // 2) - (700 // 2)
        self.root.geometry(f"+{x}+{y}")
    
    def setup_ui(self):
        """Crée l'interface."""
        # === HEADER ===
        header = tk.Frame(self.root, bg=config.ACCENT, height=50)
        header.pack(fill=tk.X, padx=0, pady=0)
        header.pack_propagate(False)
        
        title = tk.Label(
            header,
            text="🔍 Vérificateur d'Intégrité Dataset",
            bg=config.ACCENT,
            fg="white",
            font=("Arial", 18, "bold")
        )
        title.pack(pady=10)
        
        # === ZONE SÉLECTION ===
        frame_select = tk.Frame(self.root, bg=config.BG_TEXT)
        frame_select.pack(fill=tk.X, padx=10, pady=10)
        
        tk.Label(
            frame_select,
            text="📁 Dossier dataset:",
            bg=config.BG_TEXT,
            fg=config.ACCENT,
            font=("Arial", 10, "bold")
        ).pack(anchor=tk.W, padx=10, pady=5)
        
        frame_select_input = tk.Frame(frame_select, bg=config.BG_TEXT)
        frame_select_input.pack(fill=tk.X, padx=10, pady=5)
        
        self.dataset_var = tk.StringVar(value=self.dataset_dir)
        entry_dataset = tk.Entry(
            frame_select_input,
            textvariable=self.dataset_var,
            bg=config.BG_MAIN,
            fg=config.FG_TEXT,
            font=("Arial", 10),
            width=80
        )
        entry_dataset.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
        
        btn_browse = tk.Button(
            frame_select_input,
            text="Parcourir",
            command=self.browse_dataset_dir,
            bg="#666666",
            fg="white",
            font=("Arial", 9),
            relief=tk.RAISED,
            bd=1,
            width=12
        )
        btn_browse.pack(side=tk.LEFT)
        
        # === BOUTON LANCER ANALYSE ===
        frame_button = tk.Frame(self.root, bg=config.BG_MAIN)
        frame_button.pack(fill=tk.X, padx=10, pady=5)
        
        btn_scan = tk.Button(
            frame_button,
            text="🚀 Lancer l'analyse",
            command=self.run_scan,
            bg=config.COLOR_SUCCESS,
            fg="white",
            font=("Arial", 12, "bold"),
            height=2,
            relief=tk.RAISED,
            bd=1
        )
        btn_scan.pack(fill=tk.X)
        
        # === ZONE D'AFFICHAGE DES RÉSULTATS ===
        frame_results = tk.Frame(self.root, bg=config.BG_TEXT)
        frame_results.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        tk.Label(
            frame_results,
            text="📋 Résultats:",
            bg=config.BG_TEXT,
            fg=config.ACCENT,
            font=("Arial", 10, "bold")
        ).pack(anchor=tk.W, padx=5, pady=5)
        
        self.text_results = scrolledtext.ScrolledText(
            frame_results,
            bg="#2d2d2d",
            fg="#e0e0e0",
            font=("Courier", 9),
            relief=tk.FLAT,
            borderwidth=1,
            state=tk.DISABLED
        )
        self.text_results.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # === ZONE BOUTONS BAS ===
        frame_bottom = tk.Frame(self.root, bg=config.BG_MAIN)
        frame_bottom.pack(fill=tk.X, padx=10, pady=10)
        
        btn_close = tk.Button(
            frame_bottom,
            text="❌ Fermer",
            command=self.root.destroy,
            bg="#666666",
            fg="white",
            font=("Arial", 10),
            relief=tk.RAISED,
            bd=1,
            height=1
        )
        btn_close.pack(fill=tk.X)
    
    def browse_dataset_dir(self):
        """Parcourir pour sélectionner le dossier dataset."""
        directory = filedialog.askdirectory(
            title="Sélectionner le dossier dataset à vérifier",
            initialdir=self.dataset_dir or os.path.expanduser("~")
        )
        if directory:
            self.dataset_var.set(directory)
            self.dataset_dir = directory
    
    def run_scan(self):
        """Lance l'analyse du dataset."""
        dataset_path = self.dataset_var.get()
        
        if not dataset_path:
            self.display_error("Veuillez sélectionner un dossier dataset")
            return
        
        if not os.path.isdir(dataset_path):
            self.display_error("Le dossier sélectionné n'existe pas")
            return
        
        # Lancer le scan
        try:
            self.errors = file_tools.scan_dataset_errors(dataset_path)
            self.display_results()
        except Exception as e:
            self.display_error(f"Erreur lors du scan: {str(e)}")
    
    def display_results(self):
        """Affiche les résultats du scan."""
        # Activer l'édition du texte
        self.text_results.config(state=tk.NORMAL)
        
        # Effacer le contenu précédent
        self.text_results.delete("1.0", tk.END)
        
        if not self.errors:
            # Pas d'erreurs trouvées
            success_message = (
                "✅ SUCCÈS !\n\n"
                "Aucun problème détecté.\n"
                "Tous les fichiers ont leurs captions associées et non-vides.\n"
                "Le dataset est parfait !\n"
            )
            self.text_results.insert(tk.END, success_message)
            self.text_results.tag_config("success", foreground="#4CAF50")
            self.text_results.tag_add("success", "1.0", "6.0")
        else:
            # Afficher les erreurs groupées par type
            self.text_results.insert(tk.END, f"🔴 {len(self.errors)} erreur(s) détectée(s):\n\n")
            
            # Compter par type d'erreur
            error_summary = {}
            for error in self.errors:
                error_type = error["erreur"]
                error_summary[error_type] = error_summary.get(error_type, 0) + 1
            
            # Afficher le résumé
            self.text_results.insert(tk.END, "📊 RÉSUMÉ:\n")
            for error_type, count in sorted(error_summary.items()):
                self.text_results.insert(tk.END, f"  • [{error_type}] {count} fichier(s)\n")
            
            self.text_results.insert(tk.END, "\n" + "="*80 + "\n\n")
            
            # Afficher les détails
            self.text_results.insert(tk.END, "📝 DÉTAILS:\n\n")
            
            for i, error in enumerate(self.errors, 1):
                line = f"{i}. [{error['erreur']}] {error['image']}\n"
                self.text_results.insert(tk.END, line)
        
        # Désactiver l'édition du texte (lecture seule)
        self.text_results.config(state=tk.DISABLED)
        
        # Retour en haut du document
        self.text_results.see("1.0")
    
    def display_error(self, message: str):
        """Affiche un message d'erreur dans la zone de résultats."""
        self.text_results.config(state=tk.NORMAL)
        self.text_results.delete("1.0", tk.END)
        self.text_results.insert(tk.END, f"❌ Erreur:\n\n{message}")
        self.text_results.config(state=tk.DISABLED)
    
    def run(self):
        """Lance la boucle Tkinter (seulement si fenêtre principale)."""
        if not self.is_modal:
            self.root.mainloop()


def launch_checker_app(dataset_dir: str = ""):
    """Démarre l'application de vérification."""
    app = CheckerApp(dataset_dir=dataset_dir)
    app.run()


if __name__ == "__main__":
    launch_checker_app()
