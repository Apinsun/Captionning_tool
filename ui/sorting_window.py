"""
Interface de Tri d'images - Outil Dataset Studio.

Responsabilités:
- Configuration des 9 dossiers de destination
- Choix du mode Copier/Déplacer
- Interface de tri rapide avec pavé numérique
- Affichage des images en grand
- Légende des raccourcis clavier

Architecture:
- SortingApp : classe principale (2 vues)
- Vue 1 : Configuration
- Vue 2 : Tri en cours
"""

import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image, ImageTk
from pathlib import Path
import os
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

import config
from utils import file_tools


class SortingApp:
    """Application de tri d'images avec touches 1-9."""
    
    def __init__(self, source_dir: str = "", parent=None):
        """
        Initialise l'application de tri.
        
        Args:
            source_dir (str): Dossier source contenant les images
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
        
        self.root.title("Dataset Studio - Outil de Tri")
        self.root.geometry("900x700")
        self.root.configure(bg=config.BG_MAIN)
        
        # Données
        self.source_dir = source_dir
        self.destinations = {}  # {1: path, 2: path, ...}
        self.mode = "move"  # "move" ou "copy"
        self.images = []
        self.current_image_idx = 0
        self.photo_image = None
        
        # Centrer la fenêtre
        self.center_window()
        
        # Créer l'UI
        self.setup_ui()
    
    def center_window(self):
        """Centre la fenêtre sur l'écran."""
        self.root.update_idletasks()
        x = (self.root.winfo_screenwidth() // 2) - (900 // 2)
        y = (self.root.winfo_screenheight() // 2) - (700 // 2)
        self.root.geometry(f"+{x}+{y}")
    
    def setup_ui(self):
        """Crée l'interface initiale (vue Configuration)."""
        # === HEADER ===
        header = tk.Frame(self.root, bg=config.ACCENT, height=50)
        header.pack(fill=tk.X, padx=0, pady=0)
        header.pack_propagate(False)
        
        title = tk.Label(
            header,
            text="📂 Outil de Tri",
            bg=config.ACCENT,
            fg="white",
            font=("Arial", 18, "bold")
        )
        title.pack(pady=10)
        
        # === CONTENU PRINCIPAL ===
        self.main_frame = tk.Frame(self.root, bg=config.BG_MAIN)
        self.main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Afficher la vue Configuration
        self.show_config_view()
    
    def show_config_view(self):
        """Affiche la vue Configuration."""
        # Vider le frame principal
        for widget in self.main_frame.winfo_children():
            widget.destroy()
        
        # === SOURCE DIR ===
        frame_source = tk.Frame(self.main_frame, bg=config.BG_TEXT)
        frame_source.pack(fill=tk.X, padx=5, pady=5)
        
        tk.Label(
            frame_source,
            text="📁 Dossier source:",
            bg=config.BG_TEXT,
            fg=config.ACCENT,
            font=("Arial", 10, "bold")
        ).pack(anchor=tk.W, padx=10, pady=5)
        
        frame_source_input = tk.Frame(frame_source, bg=config.BG_TEXT)
        frame_source_input.pack(fill=tk.X, padx=10, pady=5)
        
        self.source_var = tk.StringVar(value=self.source_dir)
        entry_source = tk.Entry(
            frame_source_input,
            textvariable=self.source_var,
            bg=config.BG_MAIN,
            fg=config.FG_TEXT,
            font=("Arial", 10),
            width=60
        )
        entry_source.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
        
        btn_browse_source = tk.Button(
            frame_source_input,
            text="Parcourir",
            command=self.browse_source_dir,
            bg="#666666",
            fg="white",
            font=("Arial", 9),
            relief=tk.RAISED,
            bd=1,
            width=12
        )
        btn_browse_source.pack(side=tk.LEFT)
        
        # === MODE ===
        frame_mode = tk.Frame(self.main_frame, bg=config.BG_TEXT)
        frame_mode.pack(fill=tk.X, padx=5, pady=5)
        
        tk.Label(
            frame_mode,
            text="⚙️ Mode:",
            bg=config.BG_TEXT,
            fg=config.ACCENT,
            font=("Arial", 10, "bold")
        ).pack(anchor=tk.W, padx=10, pady=5)
        
        frame_mode_inner = tk.Frame(frame_mode, bg=config.BG_TEXT)
        frame_mode_inner.pack(fill=tk.X, padx=10, pady=5)
        
        self.mode_var = tk.StringVar(value="move")
        
        tk.Radiobutton(
            frame_mode_inner,
            text="Déplacer (Couper)",
            variable=self.mode_var,
            value="move",
            bg=config.BG_TEXT,
            fg=config.FG_TEXT,
            selectcolor=config.BG_TEXT,
            activebackground=config.BG_TEXT,
            activeforeground=config.FG_TEXT,
            font=("Arial", 10)
        ).pack(anchor=tk.W, pady=3)
        
        tk.Radiobutton(
            frame_mode_inner,
            text="Copier",
            variable=self.mode_var,
            value="copy",
            bg=config.BG_TEXT,
            fg=config.FG_TEXT,
            selectcolor=config.BG_TEXT,
            activebackground=config.BG_TEXT,
            activeforeground=config.FG_TEXT,
            font=("Arial", 10)
        ).pack(anchor=tk.W, pady=3)
        
        # === DESTINATIONS GRILLE ===
        frame_dests = tk.Frame(self.main_frame, bg=config.BG_TEXT)
        frame_dests.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        tk.Label(
            frame_dests,
            text="🎯 Configurer les destinations (touches 1-9):",
            bg=config.BG_TEXT,
            fg=config.ACCENT,
            font=("Arial", 10, "bold")
        ).pack(anchor=tk.W, padx=10, pady=(5, 10))
        
        # Canvas avec scrollbar pour les 9 lignes
        canvas = tk.Canvas(
            frame_dests,
            bg=config.BG_MAIN,
            highlightthickness=0
        )
        scrollbar = tk.Scrollbar(frame_dests, orient=tk.VERTICAL, command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10, pady=5)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        frame_destinations = tk.Frame(canvas, bg=config.BG_MAIN)
        canvas.create_window((0, 0), window=frame_destinations, anchor=tk.NW)
        
        self.dest_entries = {}
        
        for i in range(1, 10):
            row_frame = tk.Frame(frame_destinations, bg=config.BG_MAIN)
            row_frame.pack(fill=tk.X, pady=3)
            
            # Label (Touche)
            tk.Label(
                row_frame,
                text=f"[{i}]",
                bg=config.BG_MAIN,
                fg=config.ACCENT,
                font=("Arial", 10, "bold"),
                width=5
            ).pack(side=tk.LEFT, padx=5)
            
            # Entry (Chemin)
            entry_var = tk.StringVar()
            entry = tk.Entry(
                row_frame,
                textvariable=entry_var,
                bg=config.BG_TEXT,
                fg=config.FG_TEXT,
                font=("Arial", 9),
                width=60
            )
            entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
            self.dest_entries[i] = entry_var
            
            # Browse Button
            def make_browse(idx):
                return lambda: self.browse_dest_dir(idx)
            
            btn_browse = tk.Button(
                row_frame,
                text="Browse",
                command=make_browse(i),
                bg="#555555",
                fg="white",
                font=("Arial", 8),
                relief=tk.FLAT,
                bd=1,
                width=10
            )
            btn_browse.pack(side=tk.LEFT, padx=5)
        
        frame_destinations.update_idletasks()
        canvas.configure(scrollregion=canvas.bbox("all"))
        
        # === BOUTONS BAS ===
        frame_buttons = tk.Frame(self.main_frame, bg=config.BG_MAIN)
        frame_buttons.pack(fill=tk.X, pady=(10, 0))
        
        btn_start = tk.Button(
            frame_buttons,
            text="🚀 Démarrer le tri",
            command=self.start_sorting,
            bg=config.COLOR_SUCCESS,
            fg="white",
            font=("Arial", 12, "bold"),
            height=2,
            relief=tk.RAISED,
            bd=1
        )
        btn_start.pack(fill=tk.X, pady=5)
        
        btn_quit = tk.Button(
            frame_buttons,
            text="❌ Quitter",
            command=self.root.destroy,
            bg="#666666",
            fg="white",
            font=("Arial", 10),
            height=1,
            relief=tk.FLAT,
            bd=1
        )
        btn_quit.pack(fill=tk.X)
    
    def browse_source_dir(self):
        """Parcourir pour sélectionner le dossier source."""
        directory = filedialog.askdirectory(
            title="Sélectionner le dossier source contenant les images",
            initialdir=self.source_dir or os.path.expanduser("~")
        )
        if directory:
            self.source_var.set(directory)
            self.source_dir = directory
    
    def browse_dest_dir(self, index: int):
        """Parcourir pour sélectionner un dossier de destination."""
        directory = filedialog.askdirectory(
            title=f"Sélectionner le dossier destination pour la touche [{index}]",
            initialdir=os.path.expanduser("~")
        )
        if directory:
            self.dest_entries[index].set(directory)
    
    def start_sorting(self):
        """Valide la configuration et lance le tri."""
        # Vérifier que le dossier source existe
        if not self.source_var.get():
            messagebox.showerror("Erreur", "Veuillez sélectionner un dossier source")
            return
        
        if not os.path.isdir(self.source_var.get()):
            messagebox.showerror("Erreur", "Le dossier source n'existe pas")
            return
        
        # Charger les images du dossier source
        self.images = file_tools.get_images_in_directory(self.source_var.get())
        
        if not self.images:
            messagebox.showerror("Erreur", "Aucune image trouvée dans le dossier source")
            return
        
        # Récupérer les destinations configurées
        self.destinations = {}
        for i in range(1, 10):
            path = self.dest_entries[i].get()
            if path:  # Ne garder que celles qui ont un path
                self.destinations[i] = path
        
        if not self.destinations:
            messagebox.showerror("Erreur", "Veuillez configurer au moins une destination")
            return
        
        # Sauvegarder le mode
        self.mode = self.mode_var.get()
        
        # Lancer la vue de tri
        self.show_sorting_view()
    
    def show_sorting_view(self):
        """Affiche la vue de Tri."""
        # Vider le frame principal
        for widget in self.main_frame.winfo_children():
            widget.destroy()
        
        # === LAYOUT: Image à gauche + Légende à droite ===
        
        # Frame gauche (Image)
        left_frame = tk.Frame(self.main_frame, bg=config.BG_MAIN)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))
        
        # Frame droite (Légende)
        right_frame = tk.Frame(self.main_frame, bg=config.BG_TEXT)
        right_frame.pack(side=tk.RIGHT, fill=tk.Y, padx=(0, 0), pady=0)
        
        # === LÉGENDE ===
        legend_title = tk.Label(
            right_frame,
            text="🎯 Touches",
            bg=config.BG_TEXT,
            fg=config.ACCENT,
            font=("Arial", 11, "bold")
        )
        legend_title.pack(fill=tk.X, padx=5, pady=5)
        
        for key in sorted(self.destinations.keys()):
            path = self.destinations[key]
            folder_name = os.path.basename(path) or path
            
            label_text = f"[{key}] → {folder_name}"
            
            label = tk.Label(
                right_frame,
                text=label_text,
                bg=config.BG_TEXT,
                fg=config.FG_TEXT,
                font=("Arial", 9),
                wraplength=180,
                justify=tk.LEFT
            )
            label.pack(anchor=tk.W, padx=8, pady=3)
        
        # === AIDE / RACCOURCIS ===
        help_sep = tk.Frame(right_frame, bg=config.ACCENT, height=1)
        help_sep.pack(fill=tk.X, padx=5, pady=(10, 5))
        
        help_title = tk.Label(
            right_frame,
            text="⌨️ Raccourcis",
            bg=config.BG_TEXT,
            fg=config.ACCENT,
            font=("Arial", 10, "bold")
        )
        help_title.pack(fill=tk.X, padx=5, pady=(5, 2))
        
        help_items = [
            "[Espace] Passer",
            "[Suppr] Supprimer",
        ]
        
        for item in help_items:
            help_label = tk.Label(
                right_frame,
                text=item,
                bg=config.BG_TEXT,
                fg=config.FG_TEXT,
                font=("Arial", 8),
                justify=tk.LEFT
            )
            help_label.pack(anchor=tk.W, padx=8, pady=1)
        
        # Bouton Retour
        btn_back_legend = tk.Button(
            right_frame,
            text="⬅️ Retour",
            command=self.show_config_view,
            bg="#666666",
            fg="white",
            font=("Arial", 9, "bold"),
            relief=tk.RAISED,
            bd=1
        )
        btn_back_legend.pack(fill=tk.X, padx=5, pady=(20, 5))
        
        # === IMAGE ===
        self.image_label = tk.Label(
            left_frame,
            bg=config.BG_MAIN,
            fg=config.FG_TEXT,
            font=("Arial", 12)
        )
        self.image_label.pack(fill=tk.BOTH, expand=True)
        
        # === COMPTEUR ===
        self.counter_label = tk.Label(
            left_frame,
            text="",
            bg=config.BG_MAIN,
            fg=config.FG_TEXT,
            font=("Arial", 10)
        )
        self.counter_label.pack(fill=tk.X, padx=10, pady=5)
        
        # === BOUTONS BAS ===
        frame_bottom = tk.Frame(left_frame, bg=config.BG_MAIN)
        frame_bottom.pack(fill=tk.X, padx=10, pady=10)
        
        # Frame pour action buttons (Passer + Supprimer)
        actions_frame = tk.Frame(frame_bottom, bg=config.BG_MAIN)
        actions_frame.pack(fill=tk.X, pady=(0, 5))
        
        btn_skip = tk.Button(
            actions_frame,
            text="⏭️ Passer [Espace]",
            command=self.skip_image,
            bg="#888888",
            fg="white",
            font=("Arial", 9),
            relief=tk.RAISED,
            bd=1
        )
        btn_skip.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 2))
        
        btn_delete = tk.Button(
            actions_frame,
            text="🗑️ Supprimer [Del]",
            command=self.delete_image,
            bg="#CC3333",
            fg="white",
            font=("Arial", 9),
            relief=tk.RAISED,
            bd=1
        )
        btn_delete.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(2, 0))
        
        # Bouton Retour
        btn_back = tk.Button(
            frame_bottom,
            text="⬅️ Retour à la configuration",
            command=self.show_config_view,
            bg="#666666",
            fg="white",
            font=("Arial", 10),
            relief=tk.RAISED,
            bd=1
        )
        btn_back.pack(fill=tk.X)
        
        # Bind keyboard events
        self.root.bind("<KeyPress>", self.on_key_press)
        self.root.bind("<space>", lambda e: self.skip_image())
        self.root.bind("<Delete>", lambda e: self.delete_image())
        
        # Afficher la première image
        self.current_image_idx = 0
        self.display_current_image()
    
    def display_current_image(self):
        """Affiche l'image courante."""
        if self.current_image_idx >= len(self.images):
            messagebox.showinfo(
                "Tri terminé",
                f"✅ Vous avez trié toutes les {len(self.images)} images !"
            )
            self.show_config_view()
            return
        
        image_path = self.images[self.current_image_idx]
        
        try:
            # Ouvrir et redimensionner l'image
            img = Image.open(image_path)
            # Garder l'aspect ratio
            img.thumbnail((700, 600), Image.Resampling.LANCZOS)
            
            self.photo_image = ImageTk.PhotoImage(img)
            self.image_label.config(image=self.photo_image, text="")
            
            # Mettre à jour le compteur
            counter_text = f"Image {self.current_image_idx + 1}/{len(self.images)} : {os.path.basename(image_path)}"
            self.counter_label.config(text=counter_text)
            
        except Exception as e:
            self.image_label.config(
                image="",
                text=f"❌ Erreur lors du chargement :\\n{str(e)}",
                fg="#ff5555"
            )
    
    def on_key_press(self, event):
        """Gère les appuis de touches (1-9)."""
        key = event.char
        
        # Vérifier si c'est un chiffre
        if key in "123456789":
            idx = int(key)
            
            # Vérifier si cette destination est configurée
            if idx not in self.destinations:
                self.root.bell()  # Petit bip
                return
            
            # Récupérer l'image courante
            image_path = self.images[self.current_image_idx]
            dest_path = self.destinations[idx]
            
            try:
                # Copier ou déplacer l'image
                if self.mode == "move":
                    file_tools.move_image(image_path, dest_path)
                else:
                    file_tools.copy_image(image_path, dest_path)
                
                # Passer à l'image suivante
                self.current_image_idx += 1
                self.display_current_image()
                
            except Exception as e:
                messagebox.showerror(
                    "Erreur",
                    f"Impossible de traiter l'image :\\n{str(e)}"
                )
    
    def skip_image(self):
        """Passe à l'image suivante sans rien faire."""
        self.current_image_idx += 1
        self.display_current_image()
    
    def delete_image(self):
        """Supprime l'image courante et son .txt sidecar."""
        if self.current_image_idx >= len(self.images):
            return
        
        image_path = self.images[self.current_image_idx]
        
        try:
            # Supprimer l'image et son .txt
            file_tools.delete_file_pair(image_path)
            
            # Retirer de la liste
            self.images.pop(self.current_image_idx)
            
            # Ajuster l'index si nécessaire
            if self.current_image_idx >= len(self.images):
                self.current_image_idx = len(self.images) - 1
            
            # Afficher la prochaine image (ou terminer si plus d'images)
            self.display_current_image()
            
        except Exception as e:
            messagebox.showerror(
                "Erreur",
                f"Impossible de supprimer l'image :\\n{str(e)}"
            )
    
    def run(self):
        """Lance la boucle Tkinter (seulement si fenêtre principale)."""
        if not self.is_modal:
            self.root.mainloop()


def launch_sorting_app(source_dir: str = ""):
    """Démarre l'application de Tri."""
    app = SortingApp(source_dir=source_dir)
    app.run()


if __name__ == "__main__":
    launch_sorting_app()
