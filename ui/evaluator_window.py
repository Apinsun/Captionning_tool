"""
Interface d'Évaluation IA des Captions - Outil Dataset Studio.

Responsabilités:
- Configuration du prompt d'évaluation
- Évaluation batch des captions avec progression
- Affichage des captions problématiques
- Threading pour ne pas bloquer l'UI

Architecture:
- EvaluatorApp : classe principale (fenêtre modale)
- Utilise core.ai_client.OllamaClient pour l'évaluation
- Threading pour le scan asynchrone
"""

import tkinter as tk
from tkinter import filedialog, scrolledtext, ttk, messagebox
from pathlib import Path
import os
import sys
import threading
import base64
import time
from typing import List, Tuple

sys.path.insert(0, str(Path(__file__).parent.parent))

import config
from core.ai_client import OllamaClient
from utils import file_tools


class EvaluatorApp:
    """Application d'évaluation des captions avec IA."""
    
    def __init__(self, dataset_dir: str = "", model: str = config.MODELE_OLLAMA, parent=None):
        """
        Initialise l'application d'évaluation.
        
        Args:
            dataset_dir (str): Dossier du dataset à évaluer
            model (str): Modèle Ollama à utiliser
            parent: Fenêtre parent (tk.Tk) pour créer une fenêtre modale (tk.Toplevel)
        """
        # Créer une fenêtre modale si parent fourni, sinon fenêtre principale
        self.is_modal = parent is not None  # Tracker si c'est une fenêtre modale
        if parent:
            self.root = tk.Toplevel(parent)
            self.root.transient(parent)  # Fenêtre modale
            self.root.grab_set()  # Bloque les interactions avec la fenêtre parent
        else:
            self.root = tk.Tk()
        
        self.root.title("Dataset Studio - Évaluateur IA")
        self.root.geometry("1100x800")
        self.root.configure(bg=config.BG_MAIN)
        
        # Données
        self.dataset_dir = dataset_dir
        self.model = model
        self.eval_thread = None
        self.cancel_eval = False
        self._shutting_down = False
        
        # Tracking de vitesse d'évaluation
        self.last_eval_time = None  # Temps écoulé pour la dernière image évaluée
        self.total_eval_time = 0.0  # Temps total cumulé
        self.images_evaluated = 0   # Nombre d'images évaluées (sans les skipped)
        
        # Centrer la fenêtre
        self.center_window()
        
        # Créer l'UI
        self.setup_ui()
    
    def center_window(self):
        """Centre la fenêtre sur l'écran."""
        self.root.update_idletasks()
        x = (self.root.winfo_screenwidth() // 2) - (1100 // 2)
        y = (self.root.winfo_screenheight() // 2) - (800 // 2)
        self.root.geometry(f"+{x}+{y}")
    
    def setup_ui(self):
        """Crée l'interface."""
        # === HEADER ===
        header = tk.Frame(self.root, bg=config.BG_MAIN, height=50)
        header.pack(fill=tk.X, padx=0, pady=0)
        header.pack_propagate(False)
        
        title = tk.Label(
            header,
            text="🤖 Évaluateur IA des Captions",
            bg=config.BG_MAIN,
            fg=config.FG_TEXT,
            font=("Arial", 18, "bold")
        )
        title.pack(pady=10)
        
        # === ZONE CONFIGURATION (Prompt) ===
        frame_config = tk.Frame(self.root, bg=config.BG_TEXT)
        frame_config.pack(fill=tk.X, padx=10, pady=10)
        
        tk.Label(
            frame_config,
            text="📝 Prompt d'évaluation:",
            bg=config.BG_TEXT,
            fg=config.ACCENT,
            font=("Arial", 10, "bold")
        ).pack(anchor=tk.W, padx=10, pady=5)
        
        # Frame pour texte et bouton
        frame_prompt_input = tk.Frame(frame_config, bg=config.BG_TEXT)
        frame_prompt_input.pack(fill=tk.BOTH, expand=False, padx=10, pady=5)
        
        # Texte du prompt
        self.text_prompt = tk.Text(
            frame_prompt_input,
            bg=config.BG_MAIN,
            fg=config.FG_TEXT,
            insertbackground="white",
            font=("Courier", 9),
            height=4,
            relief=tk.FLAT,
            borderwidth=1
        )
        self.text_prompt.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))
        self.text_prompt.insert("1.0", config.DEFAULT_EVAL_PROMPT)
        
        # Bouton charger prompt
        btn_load_prompt = tk.Button(
            frame_prompt_input,
            text="📂 Charger\nprompt",
            command=self.load_eval_prompt,
            bg="#666666",
            fg="white",
            font=("Arial", 8),
            relief=tk.RAISED,
            bd=1,
            width=10,
            height=4
        )
        btn_load_prompt.pack(side=tk.LEFT, fill=tk.Y)
        
        # === ZONE CONTRÔLE ===
        frame_control = tk.Frame(self.root, bg=config.BG_MAIN)
        frame_control.pack(fill=tk.X, padx=10, pady=10)
        
        btn_evaluate = tk.Button(
            frame_control,
            text="🚀 Lancer l'évaluation",
            command=self.start_evaluation,
            bg="#2e7d32",
            fg="white",
            font=("Arial", 12, "bold"),
            height=2,
            relief=tk.RAISED,
            bd=1
        )
        btn_evaluate.pack(fill=tk.X)
        
        # Barre de progression
        self.progress = ttk.Progressbar(
            frame_control,
            orient=tk.HORIZONTAL,
            mode='determinate'
        )
        self.progress.pack(fill=tk.X, pady=(5, 0))
        
        # Label pour le statut
        self.status_label = tk.Label(
            frame_control,
            text="Prêt",
            bg=config.BG_MAIN,
            fg=config.FG_TEXT,
            font=("Arial", 9)
        )
        self.status_label.pack(anchor=tk.W, padx=5, pady=2)
        
        # === ZONE RÉSULTATS ===
        frame_results = tk.Frame(self.root, bg=config.BG_TEXT)
        frame_results.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        tk.Label(
            frame_results,
            text="📋 Captions problématiques:",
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
            state=tk.DISABLED,
            wrap=tk.WORD
        )
        self.text_results.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # === ZONE BOUTONS BAS ===
        frame_bottom = tk.Frame(self.root, bg=config.BG_MAIN)
        frame_bottom.pack(fill=tk.X, padx=10, pady=10)
        
        # Une seule rangée: Arrêter + Fermer
        frame_buttons = tk.Frame(frame_bottom, bg=config.BG_MAIN)
        frame_buttons.pack(fill=tk.X)
        
        btn_cancel = tk.Button(
            frame_buttons,
            text="⏹️ Arrêter",
            command=self.stop_evaluation,
            bg="#c62828",
            fg="white",
            font=("Arial", 10),
            relief=tk.RAISED,
            bd=1,
            height=1
        )
        btn_cancel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))
        
        btn_close = tk.Button(
            frame_buttons,
            text="❌ Fermer",
            command=self.root.destroy,
            bg="#424242",
            fg="white",
            font=("Arial", 10),
            relief=tk.RAISED,
            bd=1,
            height=1
        )
        btn_close.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    
    def load_eval_prompt(self):
        """Charger un prompt d'évaluation depuis un fichier."""
        filepath = filedialog.askopenfilename(
            title="Charger un prompt d'évaluation",
            filetypes=[("Fichiers texte", "*.txt"), ("Tous", "*")],
            initialdir=os.path.expanduser("~")
        )
        
        if filepath:
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    prompt_text = f.read()
                
                self.text_prompt.delete("1.0", tk.END)
                self.text_prompt.insert("1.0", prompt_text)
            except Exception as e:
                messagebox.showerror("Erreur", f"Impossible de charger le fichier:\n{str(e)}")
    
    def start_evaluation(self):
        """Lance l'évaluation dans un thread séparé."""
        if not self.dataset_dir or not os.path.isdir(self.dataset_dir):
            messagebox.showerror("Erreur", "Dossier dataset invalide")
            return
        
        # Récupérer le prompt
        eval_prompt = self.text_prompt.get("1.0", tk.END).strip()
        if not eval_prompt or "{caption}" not in eval_prompt:
            messagebox.showerror(
                "Erreur",
                "Le prompt doit contenir {caption}"
            )
            return
        
        # DEBUG: Afficher le prompt utilisé pour l'évaluation
        print("\n" + "="*80)
        print("🤖 PROMPT D'ÉVALUATION UTILISÉ:")
        print("="*80)
        print(eval_prompt)
        print("="*80 + "\n")
        
        # Lancer l'évaluation dans un thread
        self.cancel_eval = False
        self.eval_thread = threading.Thread(
            target=self._run_evaluation,
            args=(eval_prompt,),
            daemon=True
        )
        self.eval_thread.start()
    
    def stop_evaluation(self):
        """Arrête l'évaluation en cours."""
        self.cancel_eval = True
        self.status_label.config(text="Arrêt en cours...")
    
    def _run_evaluation(self, eval_prompt: str):
        """Effectue réellement l'évaluation (dans un thread)."""
        try:
            # Mettre à jour l'UI
            self._safe_after(0, self._update_ui_start)

            # Scanner les images
            images = file_tools.find_images_recursive(self.dataset_dir)
            total = len(images)

            if total == 0:
                self._safe_after(0, lambda: messagebox.showinfo(
                    "Info",
                    "Aucune image trouvée dans le dataset"
                ))
                self._safe_after(0, self._update_ui_end)
                return

            # Créer client Ollama
            client = OllamaClient(model=self.model)

            # Initialisation du comptage d'issues
            issues_count = 0

            # Initialiser l'affichage résultats en UI
            self._safe_after(0, lambda: self._init_results_display(total))

            # Traiter chaque image
            for idx, image_path in enumerate(images):
                if self.cancel_eval:
                    break

                # Mettre à jour le statut
                progress_val = ((idx + 1) / total) * 100
                self._safe_after(0, lambda p=progress_val, i=idx+1, t=total: self._update_progress(p, i, t))

                try:
                    # Vérifier si .txt existe
                    caption_path = file_tools.get_caption_file(image_path)
                    if not os.path.isfile(caption_path):
                        continue

                    # Lire la caption
                    with open(caption_path, 'r', encoding='utf-8') as f:
                        caption = f.read().strip()

                    if not caption:
                        continue

                    # Encoder l'image
                    with open(image_path, 'rb') as f:
                        image_b64 = base64.b64encode(f.read()).decode('utf-8')

                    # Évaluer avec mesure du temps
                    eval_start_time = time.time()
                    is_ok, explanation = client.evaluate_caption(
                        image_b64,
                        caption,
                        eval_prompt
                    )
                    eval_elapsed = time.time() - eval_start_time

                    # Mettre à jour les stats de vitesse
                    self.last_eval_time = eval_elapsed
                    self.total_eval_time += eval_elapsed
                    self.images_evaluated += 1

                    # Si pas OK, afficher immédiatement en temps réel
                    if not is_ok:
                        issues_count += 1
                        rel_path = os.path.relpath(image_path, self.dataset_dir)
                        # Utiliser root.after pour mise à jour thread-safe
                        self._safe_after(0, (lambda num, img, cap, exp: lambda: self._add_issue_to_results(num, img, cap, exp))(issues_count, rel_path, caption, explanation))

                except Exception as e:
                    print(f"Erreur évaluation {image_path}: {e}")
                    continue

            # Fermer le client
            client.close()

            # Afficher résumé final
            self._safe_after(0, lambda: self._finalize_results(issues_count, total))

        except Exception as e:
            self._safe_after(0, lambda: messagebox.showerror(
                "Erreur",
                f"Erreur lors de l'évaluation:\n{str(e)}"
            ))
        finally:
            self._safe_after(0, self._update_ui_end)
    
    def _update_ui_start(self):
        """Met à jour l'UI au démarrage de l'évaluation."""
        self.progress['value'] = 0
        self.status_label.config(text="Évaluation en cours...")
        self.text_results.config(state=tk.NORMAL)
        self.text_results.delete("1.0", tk.END)
        self.text_results.config(state=tk.DISABLED)
        
        # Réinitialiser les stats de vitesse
        self.last_eval_time = None
        self.total_eval_time = 0.0
        self.images_evaluated = 0
    
    def _update_ui_end(self):
        """Met à jour l'UI à la fin de l'évaluation."""
        if not self.cancel_eval:
            self.status_label.config(text="Évaluation terminée")
        else:
            self.status_label.config(text="Évaluation arrêtée")
    
    def _update_progress(self, progress_val: float, current: int, total: int):
        """Met à jour la barre de progression avec timing."""
        self.progress['value'] = progress_val
        
        # Construire le message de statut avec timing
        status_msg = f"Évaluation en cours... {current}/{total}"
        
        # Ajouter le temps de la dernière image si disponible
        if self.last_eval_time is not None:
            status_msg += f" (Dernière image: {self.last_eval_time:.2f}s)"
        
        # Calculer et afficher l'ETA si au moins 2 images ont été évaluées
        if self.images_evaluated >= 2 and current < total:
            avg_time = self.total_eval_time / self.images_evaluated
            remaining_images = total - current
            eta_seconds = avg_time * remaining_images
            eta_minutes = int(eta_seconds // 60)
            eta_secs = int(eta_seconds % 60)
            status_msg += f" | ETA: {eta_minutes}m{eta_secs:02d}s"
        
        self.status_label.config(text=status_msg)

    def _safe_after(self, delay: int, func):
        """Appel thread-safe à `root.after` qui ignore si la fenêtre est en cours de destruction.

        delay: délai en ms (généralement 0)
        func: callable (sans arguments) à exécuter via after
        """
        try:
            if getattr(self, "_shutting_down", False):
                return
            if self.root and self.root.winfo_exists():
                return self.root.after(delay, func)
        except Exception:
            # Si la fenêtre a été détruite entre-temps, ignorer silencieusement
            return

    def _init_results_display(self, total: int):
        """Initialise la zone de résultats au début de l'évaluation."""
        self.text_results.config(state=tk.NORMAL)
        self.text_results.delete("1.0", tk.END)
        self.text_results.insert(tk.END, f"🔍 Évaluation en cours — {total} images détectées.\n\n")
        self.text_results.config(state=tk.DISABLED)

    def _add_issue_to_results(self, num: int, image_rel: str, caption: str, explanation: str):
        """Ajoute une issue à la zone de résultats en thread-safe (appelé via root.after)."""
        self.text_results.config(state=tk.NORMAL)
        self.text_results.insert(tk.END, f"{num}. Image: {image_rel}\n")
        self.text_results.insert(tk.END, f"   Caption: {caption}\n")
        self.text_results.insert(tk.END, f"   Problème: {explanation}\n\n")
        self.text_results.see(tk.END)
        self.text_results.update_idletasks()  # Force redraw immédiat
        self.text_results.config(state=tk.DISABLED)

    def _finalize_results(self, issues_count: int, total: int):
        """Affiche un résumé final à la fin de l'évaluation."""
        self.text_results.config(state=tk.NORMAL)
        if issues_count == 0:
            success_msg = (
                f"✅ SUCCÈS !\n\n"
                f"Toutes les {total} captions évaluées sont correctes.\n"
                f"Aucun problème détecté !\n"
            )
            self.text_results.insert(tk.END, success_msg)
        else:
            self.text_results.insert(tk.END, f"\n🔴 Résumé: {issues_count} caption(s) problématique(s) sur {total}.\n")

        self.text_results.see(tk.END)
        self.text_results.config(state=tk.DISABLED)
        self.progress['value'] = 100
    
    def _display_results(self, issues: List[dict], total: int):
        """Affiche les résultats de l'évaluation."""
        self.text_results.config(state=tk.NORMAL)
        self.text_results.delete("1.0", tk.END)
        
        if not issues:
            # Pas de problèmes
            success_msg = (
                f"✅ SUCCÈS !\n\n"
                f"Toutes les {total} captions évaluées sont correctes.\n"
                f"Aucun problème détecté !"
            )
            self.text_results.insert(tk.END, success_msg)
        else:
            # Afficher les issues
            self.text_results.insert(
                tk.END,
                f"🔴 {len(issues)} caption(s) problématique(s) sur {total}:\n\n"
            )
            
            for i, issue in enumerate(issues, 1):
                self.text_results.insert(tk.END, f"{i}. Image: {issue['image']}\n")
                self.text_results.insert(tk.END, f"   Caption: {issue['caption'][:80]}...\n")
                self.text_results.insert(tk.END, f"   Problème: {issue['explanation']}\n\n")
        
        self.text_results.config(state=tk.DISABLED)
        self.progress['value'] = 100
    
    def run(self):
        """Lance la boucle Tkinter (seulement si fenêtre principale)."""
        # Les fenêtres modales (Toplevel) ne doivent pas appeler mainloop()
        # car le parent gère déjà la boucle principale
        if not self.is_modal:
            self.root.mainloop()


def launch_evaluator_app(dataset_dir: str = "", model: str = config.MODELE_OLLAMA):
    """Démarre l'application d'évaluation."""
    app = EvaluatorApp(dataset_dir=dataset_dir, model=model)
    app.run()


if __name__ == "__main__":
    launch_evaluator_app()
