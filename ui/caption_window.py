"""
Interface Tkinter principale pour Dataset Studio.

Responsabilités:
- Gestion de l'état applicatif (historique, index, image courante, etc.)
- Construction de l'interface complète (widgets Tkinter)
- Coordination des événements clavier/souris
- Intégration des outils textuels (text_tools)
- Intégration du traitement IA (ai_client)
- Orchestration de la barre de progression et callbacks
"""

import os
import threading
import tkinter as tk
from tkinter import messagebox
from pathlib import Path
from typing import Optional, List, Dict

from PIL import Image, ImageTk

import config
from utils import text_tools
from core.ai_client import BatchImageProcessor, unload_model


class CaptionApp:
    """
    Application principale Dataset Studio.
    Encapsule toute la logique UI et l'orchestration.
    """

    def __init__(self, dossier_images: str, mode_edition: bool = False, parent=None):
        """
        Initialise l'application.
        
        Args:
            dossier_images (str): Chemin du dossier contenant les images
            mode_edition (bool): True pour mode édition pur
            parent: Fenêtre parent (tk.Tk) pour créer une fenêtre modale (tk.Toplevel)
        """
        # ==========================================
        # 📊 STATE MANAGEMENT (Attributs instance)
        # ==========================================
        self.dossier_images = dossier_images
        self.mode_edition = mode_edition
        self.is_modal = parent is not None  # Tracker si c'est une fenêtre modale
        self.parent = parent
        
        self.historique: List[Dict] = []
        self.index_actuel = -1
        self.auto_scroll = True
        self.current_pil_image: Optional[Image.Image] = None
        self.taille_police_texte = config.TAILLE_POLICE_INITIALE
        
        # Correcteur orthographique
        self.spell_checker = text_tools.create_spellchecker('en')
        
        # ==========================================
        # 🎨 WIDGETS TKINTER (créés dans setup_ui)
        # ==========================================
        self.root: Optional[tk.Tk] = None
        self.label_img: Optional[tk.Label] = None
        self.frame_gauche: Optional[tk.Frame] = None
        self.frame_droite: Optional[tk.Frame] = None
        self.text_box: Optional[tk.Text] = None
        self.entry_search: Optional[tk.Entry] = None
        
        # Boutons
        self.btn_prec: Optional[tk.Button] = None
        self.btn_suiv: Optional[tk.Button] = None
        self.btn_save: Optional[tk.Button] = None
        self.btn_del: Optional[tk.Button] = None
        
        # Labels
        self.lbl_titre: Optional[tk.Label] = None
        self.lbl_nom_affichage: Optional[tk.Label] = None
        self.lbl_status: Optional[tk.Label] = None
        self.ent_index: Optional[tk.Entry] = None
        self.lbl_total: Optional[tk.Label] = None
        
        # ==========================================
        # 🤖 TRAITEMENT IA
        # ==========================================
        self.processor: Optional[BatchImageProcessor] = None
    
    def run(self):
        """Lance l'application (point d'entrée principal)."""
        self.setup_ui()
        self.setup_keybindings()
        self.setup_text_tags()
        
        # Initialiser NLTK en thread non-bloquant
        text_tools.init_nltk_async()
        
        # Lancer la génération/chargement des images en thread
        self.start_image_processing()
        
        # Démarrer la boucle Tkinter (seulement si fenêtre principale)
        if not self.is_modal:
            self.root.mainloop()

    # ==========================================
    # 🎨 CONSTRUCTION UI
    # ==========================================

    def setup_ui(self):
        """Construit l'interface Tkinter complète."""
        # Créer une fenêtre modale si parent fourni, sinon fenêtre principale
        if self.is_modal:
            self.root = tk.Toplevel(self.parent)
            self.root.transient(self.parent)
            self.root.grab_set()
        else:
            self.root = tk.Tk()
        
        mode_str = "Édition" if self.mode_edition else "Génération"
        self.root.title(f"Dataset Studio - Mode {mode_str}")
        # Configuration de la géométrie et maximisation
        if self.is_modal:
            self.root.geometry("1400x900")  # Taille de secours si la maximisation échoue
            
            # Forcer la maximisation selon le système d'exploitation
            try:
                self.root.state('zoomed')  # Commande pour Windows
            except tk.TclError:
                try:
                    self.root.attributes('-zoomed', True)  # Commande pour Linux (X11)
                except tk.TclError:
                    pass  # Fallback silencieux (ex: macOS)
        else:
            self.root.geometry(f"{config.WINDOW_WIDTH}x{config.WINDOW_HEIGHT}")
        self.root.configure(bg=config.BG_MAIN)
        
        # Frames principales (60% / 40%)
        self.frame_gauche = tk.Frame(self.root, bg="black")
        self.frame_gauche.place(relx=0, rely=0, relwidth=config.RATIO_IMAGE, relheight=1.0)
        self.frame_gauche.bind("<Configure>", self.on_frame_resize)
        
        self.frame_droite = tk.Frame(self.root, bg=config.BG_MAIN)
        self.frame_droite.place(relx=config.RATIO_IMAGE, rely=0, relwidth=config.RATIO_TEXT, relheight=1.0)
        
        # ════════════════════════════════════════
        # 📷 FRAME GAUCHE : Image
        # ════════════════════════════════════════
        self.label_img = tk.Label(self.frame_gauche, bg="black")
        self.label_img.pack(expand=True, fill=tk.BOTH)
        
        # ════════════════════════════════════════
        # ✍️ FRAME DROITE : Texte et contrôles
        # ════════════════════════════════════════
        
        # Titre
        self.lbl_titre = tk.Label(
            self.frame_droite,
            text="Initialisation...",
            font=config.FONT_TITLE,
            bg=config.BG_MAIN,
            fg=config.ACCENT
        )
        self.lbl_titre.pack(anchor="w", pady=(0, 5), padx=10)
        
        # Nom de fichier
        self.lbl_nom_affichage = tk.Label(
            self.frame_droite,
            text="",
            font=("Arial", 11, "italic"),
            bg=config.BG_MAIN,
            fg="#bbbbbb"
        )
        self.lbl_nom_affichage.pack(anchor="w", pady=(0, 10), padx=10)
        
        # ────────────────────────────────────────
        # 🔍 Barre de recherche (au-dessus du texte)
        # ────────────────────────────────────────
        frame_recherche = tk.Frame(self.frame_droite, bg="#2b2b2b")
        frame_recherche.pack(side=tk.TOP, fill=tk.X, padx=10, pady=(5, 0))
        
        lbl_recherche = tk.Label(
            frame_recherche,
            text="🔍 Chercher :",
            bg="#2b2b2b",
            fg="white",
            font=("Arial", 10, "bold")
        )
        lbl_recherche.pack(side=tk.LEFT)
        
        self.entry_search = tk.Entry(
            frame_recherche,
            font=("Consolas", 12),
            bg="#444444",
            fg="white",
            insertbackground="white"
        )
        self.entry_search.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        self.entry_search.bind("<KeyRelease>", self.on_search_change)
        
        # ────────────────────────────────────────
        # 📝 Text widget (éditable, avec undo/redo)
        # ────────────────────────────────────────
        self.text_box = tk.Text(
            self.frame_droite,
            wrap=tk.WORD,
            font=config.FONT_NORMAL,
            bg=config.BG_TEXT,
            fg=config.FG_TEXT,
            insertbackground="white",
            relief=tk.FLAT,
            undo=True,
            maxundo=-1
        )
        self.text_box.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Événements du text widget
        self.text_box.bind("<KeyRelease>", self.on_text_change)
        self.text_box.bind("<Button-3>", self.on_right_click)  # Clic droit
        self.text_box.bind("<Control-BackSpace>", self.on_delete_prev_word)
        self.text_box.bind("<Control-Delete>", self.on_delete_next_word)
        
        # ────────────────────────────────────────
        # 🎯 Frame d'actions (Save, Delete, Zoom)
        # ────────────────────────────────────────
        frame_actions = tk.Frame(self.frame_droite, bg=config.BG_MAIN)
        frame_actions.pack(fill=tk.X, pady=10, padx=5)
        
        self.btn_save = tk.Button(
            frame_actions,
            text="💾 Sauvegarder",
            command=self.on_save,
            bg=config.COLOR_SUCCESS,
            fg="white",
            font=("Arial", 11, "bold"),
            activebackground="#45a049"
        )
        self.btn_save.pack(side=tk.LEFT, padx=(0, 10))
        
        self.btn_del = tk.Button(
            frame_actions,
            text="🗑️ Supprimer",
            command=self.on_delete,
            bg=config.COLOR_ERROR,
            fg="white",
            font=("Arial", 11, "bold"),
            activebackground="#d32f2f"
        )
        self.btn_del.pack(side=tk.LEFT)
        
        # Label de statut
        self.lbl_status = tk.Label(
            frame_actions,
            text="",
            font=("Arial", 11, "bold"),
            bg=config.BG_MAIN
        )
        self.lbl_status.pack(side=tk.LEFT, padx=10)
        
        # Boutons de zoom (à droite)
        btn_zoom_p = tk.Button(
            frame_actions,
            text="A+",
            command=self.on_zoom_in,
            bg="#555555",
            fg="white",
            font=("Arial", 11, "bold"),
            width=3
        )
        btn_zoom_p.pack(side=tk.RIGHT, padx=(5, 10))
        
        btn_zoom_m = tk.Button(
            frame_actions,
            text="A-",
            command=self.on_zoom_out,
            bg="#555555",
            fg="white",
            font=("Arial", 11, "bold"),
            width=3
        )
        btn_zoom_m.pack(side=tk.RIGHT, padx=(5, 0))
        
        # ────────────────────────────────────────
        # ◀ ▶ Navigation (Précédent, Index, Suivant)
        # ────────────────────────────────────────
        frame_boutons = tk.Frame(self.frame_droite, bg=config.BG_MAIN)
        frame_boutons.pack(fill=tk.X, pady=5, padx=5)
        
        style_btn = {
            "font": ("Arial", 12, "bold"),
            "bg": "#3c3c3c",
            "fg": "white",
            "activebackground": "#505050",
            "activeforeground": "white"
        }
        
        self.btn_prec = tk.Button(
            frame_boutons,
            text="◀ Précédent",
            command=self.on_previous,
            state=tk.DISABLED,
            **style_btn
        )
        self.btn_prec.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=5)
        
        # Frame compteur
        frame_compteur = tk.Frame(frame_boutons, bg=config.BG_MAIN)
        frame_compteur.pack(side=tk.LEFT, expand=True)
        
        self.ent_index = tk.Entry(
            frame_compteur,
            width=5,
            font=("Arial", 12, "bold"),
            bg=config.BG_TEXT,
            fg=config.FG_TEXT,
            justify="center",
            insertbackground="white",
            relief=tk.FLAT
        )
        self.ent_index.pack(side=tk.LEFT, padx=2)
        self.ent_index.bind("<Return>", self.on_go_to_index)
        
        self.lbl_total = tk.Label(
            frame_compteur,
            text=" / 0",
            font=("Arial", 12, "bold"),
            bg=config.BG_MAIN,
            fg=config.FG_TEXT
        )
        self.lbl_total.pack(side=tk.LEFT)
        
        self.btn_suiv = tk.Button(
            frame_boutons,
            text="Suivant ▶",
            command=self.on_next,
            state=tk.DISABLED,
            **style_btn
        )
        self.btn_suiv.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=5)

    def setup_text_tags(self):
        """Configure les tags de surlignage pour le Text widget."""
        for tag_name, tag_config in config.TAGS_CONFIG.items():
            self.text_box.tag_config(tag_name, **tag_config)
        
        # Priorité : search_match > mot_important
        self.text_box.tag_raise("search_match")

    def setup_keybindings(self):
        """Configure les raccourcis clavier globaux."""
        self.root.bind_all("<Alt-Left>", lambda e: self.on_previous())
        self.root.bind_all("<Alt-Right>", lambda e: self.on_next())
        self.root.bind_all("<Prior>", lambda e: self.on_previous())  # Page Up
        self.root.bind_all("<Next>", lambda e: self.on_next())        # Page Down
        
        self.root.bind_all("<Control-s>", lambda e: self.on_save())
        self.root.bind_all("<Control-S>", lambda e: self.on_save())
        
        self.root.bind_all("<Control-plus>", lambda e: self.on_zoom_in())
        self.root.bind_all("<Control-KP_Add>", lambda e: self.on_zoom_in())
        self.root.bind_all("<Control-minus>", lambda e: self.on_zoom_out())
        self.root.bind_all("<Control-KP_Subtract>", lambda e: self.on_zoom_out())
        
        # Undo / Redo
        self.text_box.bind("<Control-z>", lambda e: self.on_undo())
        self.text_box.bind("<Control-y>", lambda e: self.on_redo())
        self.text_box.bind("<Control-Z>", lambda e: self.on_redo())

    # ==========================================
    # 🖼️ GESTION DE L'IMAGE
    # ==========================================

    def on_frame_resize(self, event=None):
        """Redimensionne l'image quand le frame change de taille."""
        if self.current_pil_image is None:
            return
        
        largeur_dispo = self.frame_gauche.winfo_width()
        hauteur_dispo = self.frame_gauche.winfo_height()
        
        if largeur_dispo < 50 or hauteur_dispo < 50:
            return
        
        img_copie = self.current_pil_image.copy()
        img_copie.thumbnail((largeur_dispo, hauteur_dispo), Image.Resampling.LANCZOS)
        photo = ImageTk.PhotoImage(img_copie)
        self.label_img.config(image=photo)
        self.label_img.image = photo

    # ==========================================
    # 📋 NAVIGATION
    # ==========================================

    def display_image_at_index(self, index: int):
        """
        Affiche l'image et le texte à un index donné.
        
        Args:
            index (int): Index dans l'historique
        """
        if not self.historique:
            self.text_box.delete(1.0, tk.END)
            text_tools.clear_undo_stack(self.text_box)
            self.label_img.config(image="")
            self.lbl_nom_affichage.config(text="Dossier vide")
            self.ent_index.delete(0, tk.END)
            self.ent_index.insert(0, "0")
            self.lbl_total.config(text=" / 0")
            return
        
        # Clamp index
        if index < 0:
            index = 0
        if index >= len(self.historique):
            index = len(self.historique) - 1
        
        self.index_actuel = index
        donnees = self.historique[index]
        
        try:
            # 📷 Charger et afficher l'image
            self.current_pil_image = Image.open(donnees["image"])
            self.on_frame_resize()
            
            # Afficher le nom du fichier
            nom_fich = os.path.basename(donnees["image"])
            self.lbl_nom_affichage.config(text=f"Fichier : {nom_fich}")
            
            # 📝 Afficher le texte (et vider l'historique Ctrl+Z)
            self.text_box.delete(1.0, tk.END)
            self.text_box.insert(tk.END, donnees["texte"])
            text_tools.clear_undo_stack(self.text_box)
            
            # 🔘 Mettre à jour les boutons de navigation
            self.btn_prec.config(state=tk.NORMAL if index > 0 else tk.DISABLED)
            self.btn_suiv.config(state=tk.NORMAL if index < len(self.historique) - 1 else tk.DISABLED)
            
            # Mettre à jour le compteur
            self.ent_index.delete(0, tk.END)
            self.ent_index.insert(0, str(index + 1))
            self.lbl_total.config(text=f" / {len(self.historique)}")
            
            # Effacer le statut
            self.lbl_status.config(text="")
            
            # Auto-scroll pour la dernière image
            self.auto_scroll = (index == len(self.historique) - 1)
            
            # Appliquer le surlignage
            self.refresh_highlighting()
            
        except tk.TclError:
            pass

    def refresh_highlighting(self):
        """Applique tous les surlignages (fautes, recherche, grammaire)."""
        text_tools.highlight_spelling_errors(self.text_box, self.spell_checker)
        text_tools.highlight_search(self.text_box, self.entry_search.get().strip())
        text_tools.highlight_grammar(self.text_box)

    def on_previous(self):
        """Navigation : image précédente."""
        self.display_image_at_index(self.index_actuel - 1)
        return "break"

    def on_next(self):
        """Navigation : image suivante."""
        self.display_image_at_index(self.index_actuel + 1)
        return "break"

    def on_go_to_index(self, event=None):
        """Navigation : aller à un index spécifique."""
        valeur = self.ent_index.get().strip()
        try:
            nouveau_num = int(valeur)
            if 1 <= nouveau_num <= len(self.historique):
                self.display_image_at_index(nouveau_num - 1)
            else:
                self.ent_index.delete(0, tk.END)
                self.ent_index.insert(0, str(self.index_actuel + 1))
        except ValueError:
            self.ent_index.delete(0, tk.END)
            self.ent_index.insert(0, str(self.index_actuel + 1))
        
        self.root.focus()
        return "break"

    # ==========================================
    # 💾 SAUVEGARDE ET SUPPRESSION
    # ==========================================

    def on_save(self, event=None):
        """Sauvegarde le texte modifié dans le fichier .txt associé."""
        if self.index_actuel < 0:
            return "break"
        
        nouveau_texte = self.text_box.get(1.0, tk.END).strip()
        chemin_image = self.historique[self.index_actuel]["image"]
        chemin_txt = os.path.splitext(chemin_image)[0] + ".txt"
        
        try:
            with open(chemin_txt, "w", encoding="utf-8") as f:
                f.write(nouveau_texte)
            
            # Mettre à jour l'historique en mémoire
            self.historique[self.index_actuel]["texte"] = nouveau_texte
            
            # Afficher confirmation
            self.lbl_status.config(text="✅ Sauvegardé !", fg=config.COLOR_SUCCESS)
            self.root.after(2000, lambda: self.lbl_status.config(text=""))
            
        except Exception as e:
            self.lbl_status.config(text="❌ Erreur", fg=config.COLOR_ERROR)
        
        if event:
            return "break"

    def on_delete(self):
        """Supprime l'image et son texte associé."""
        if self.index_actuel < 0:
            return
        
        chemin_image = self.historique[self.index_actuel]["image"]
        nom_fich = os.path.basename(chemin_image)
        chemin_txt = os.path.splitext(chemin_image)[0] + ".txt"
        
        if not messagebox.askyesno("Suppression", f"Supprimer définitivement l'image '{nom_fich}' et son texte ?"):
            return
        
        try:
            if os.path.exists(chemin_image):
                os.remove(chemin_image)
            if os.path.exists(chemin_txt):
                os.remove(chemin_txt)
            
            # Supprimer de l'historique
            del self.historique[self.index_actuel]
            
            # Réafficher
            if len(self.historique) == 0:
                self.display_image_at_index(-1)
            elif self.index_actuel >= len(self.historique):
                self.display_image_at_index(self.index_actuel - 1)
            else:
                self.display_image_at_index(self.index_actuel)
            
            self.lbl_status.config(text="🗑️ Fichier supprimé", fg=config.COLOR_ERROR)
            self.root.after(2000, lambda: self.lbl_status.config(text=""))
            
        except Exception as e:
            messagebox.showerror("Erreur", f"Impossible de supprimer le fichier: {e}")

    # ==========================================
    # ✍️ ÉVÉNEMENTS TEXT WIDGET
    # ==========================================

    def on_text_change(self, event=None):
        """Événement qui se déclenche à chaque modification du texte."""
        self.refresh_highlighting()

    def on_search_change(self, event=None):
        """Événement de changement dans la barre de recherche."""
        text_tools.highlight_search(self.text_box, self.entry_search.get().strip())

    def on_right_click(self, event):
        """Menu contextuel au clic droit pour les suggestions orthographiques."""
        try:
            index = self.text_box.index(f"@{event.x},{event.y}")
            tags = self.text_box.tag_names(index)
            
            if "faute" in tags:
                mot, word_start, word_end = text_tools.extract_words_at_index(self.text_box, index)
                
                if mot:
                    suggestions = text_tools.get_spelling_suggestions(self.spell_checker, mot)
                    
                    if suggestions:
                        menu = tk.Menu(
                            self.root,
                            tearoff=0,
                            bg="#2d2d2d",
                            fg="white",
                            font=("Arial", 11)
                        )
                        for sugg in suggestions:
                            menu.add_command(
                                label=sugg,
                                command=lambda s=sugg, ws=word_start, we=word_end: self.apply_correction(s, ws, we)
                            )
                        menu.tk_popup(event.x_root, event.y_root)
        except Exception:
            pass

    def apply_correction(self, suggestion: str, word_start: str, word_end: str):
        """Applique une correction orthographique."""
        text_tools.apply_spelling_correction(self.text_box, word_start, word_end, suggestion)
        self.refresh_highlighting()

    def on_delete_prev_word(self, event):
        """Supprime le mot précédent (Ctrl+Backspace)."""
        text_tools.delete_previous_word(self.text_box)
        self.refresh_highlighting()
        return "break"

    def on_delete_next_word(self, event):
        """Supprime le mot suivant (Ctrl+Delete)."""
        text_tools.delete_next_word(self.text_box)
        self.refresh_highlighting()
        return "break"

    def on_undo(self, event=None):
        """Annule la dernière action."""
        text_tools.undo_action(self.text_box)
        self.refresh_highlighting()
        return "break"

    def on_redo(self, event=None):
        """Refait la dernière action annulée."""
        text_tools.redo_action(self.text_box)
        self.refresh_highlighting()
        return "break"

    # ==========================================
    # 🔍 ZOOM
    # ==========================================

    def on_zoom_in(self, event=None):
        """Augmente la taille de la police."""
        if self.taille_police_texte < 40:
            self.taille_police_texte += 2
            self.apply_zoom()
        return "break"

    def on_zoom_out(self, event=None):
        """Diminue la taille de la police."""
        if self.taille_police_texte > 8:
            self.taille_police_texte -= 2
            self.apply_zoom()
        return "break"

    def apply_zoom(self):
        """Applique la nouvelle taille de police."""
        nouvelle_font = ("Consolas", self.taille_police_texte)
        police_gras = ("Consolas", self.taille_police_texte, "bold")
        
        self.text_box.configure(font=nouvelle_font)
        self.text_box.tag_configure("mot_important", font=police_gras)
        self.text_box.tag_configure("search_match", font=police_gras)

    # ==========================================
    # 🤖 TRAITEMENT IMAGES (Callbacks)
    # ==========================================

    def start_image_processing(self):
        """Lance le traitement des images en thread."""
        thread = threading.Thread(target=self._process_images_thread, daemon=True)
        thread.start()

    def _process_images_thread(self):
        """Worker thread pour le traitement des images."""
        self.processor = BatchImageProcessor(
            dossier_images=self.dossier_images,
            mode_edition=self.mode_edition,
            on_progress=self.update_progress_label,
            on_complete=self.on_generation_complete
        )
        
        self.historique = self.processor.process_images(config.PROMPT)

    def update_progress_label(self, index: int, total: int, nom_fichier: str, item_dict: Dict):
        """
        Callback pour mettre à jour la progression.
        Appelé depuis le thread worker APRÈS que l'image soit ajoutée à ai_client.historique.
        
        Args:
            index (int): Position actuelle (1-based)
            total (int): Nombre total d'images
            nom_fichier (str): Nom du fichier traité
            item_dict (Dict): Dictionnaire complet de l'image {"image", "texte", "metadata"}
        """
        mode_str = "Mode Édition" if self.mode_edition else "Traitement"
        texte = f"{mode_str} {index}/{total} : {nom_fichier}"
        
        # Ajouter l'item à self.historique de l'UI (pont de données)
        self.historique.append(item_dict)
        
        # root.after() est thread-safe
        self.root.after(0, lambda: self.lbl_titre.config(text=texte))
        
        # Afficher l'image qui vient d'être ajoutée à l'historique
        if self.auto_scroll:
            self.root.after(0, lambda: self.display_image_at_index(len(self.historique) - 1))
        else:
            # En mode non-auto_scroll, mettre à jour silencieusement le compteur
            self.root.after(0, self.update_counter_silent)

    def on_generation_complete(self, total: int, message: str):
        """
        Callback final après le traitement de toutes les images.
        Appelé depuis le thread worker.
        """
        def finish():
            self.lbl_titre.config(text=message, fg=config.COLOR_SUCCESS)
            
            # Afficher la première image
            if self.historique:
                self.display_image_at_index(0)
            else:
                self.display_image_at_index(-1)
            
            # Cleanup
            if self.processor:
                self.processor.cleanup()
            
            # Option: Décharger le modèle de la VRAM si configuré
            if config.UNLOAD_AFTER_CAPTION:
                def unload_in_thread():
                    """Lance le déchargement en background thread."""
                    model_to_unload = config.MODELE_OLLAMA
                    print(f"💾 Déchargement du modèle {model_to_unload} de la VRAM...")
                    success = unload_model(model_to_unload, url=config.URL_OLLAMA)
                    if success:
                        print("✅ Modèle déchargé avec succès")
                    else:
                        print("⚠️ Erreur lors du déchargement du modèle")
                
                thread = threading.Thread(target=unload_in_thread, daemon=True)
                thread.start()
        
        # root.after() est thread-safe
        self.root.after(0, finish)

    def update_counter_silent(self):
        """
        Met à jour le compteur silencieusement (sans afficher l'image).
        Utilisé quand auto_scroll est désactivé.
        """
        self.ent_index.delete(0, tk.END)
        self.ent_index.insert(0, str(self.index_actuel + 1))
        self.lbl_total.config(text=f" / {len(self.historique)} (Génération...)")
        self.btn_suiv.config(state=tk.NORMAL)
