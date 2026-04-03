import os
import sys
import argparse
import base64
import requests
import io
import tkinter as tk
from tkinter import messagebox
import threading
from PIL import Image, ImageTk
from tqdm import tqdm
import re
from spellchecker import SpellChecker
import time
import nltk

# ==========================================
# 🛠️ GESTION DES ARGUMENTS EN LIGNE DE COMMANDE
# ==========================================
parser = argparse.ArgumentParser(description="Dataset Studio")
parser.add_argument("--edit", action="store_true", help="Lance le script en mode édition pure (pas d'IA).")
parser.add_argument("--dir", type=str, default=r"", help="Force le chemin vers le dossier d'images.")
parser.add_argument("--prompt", type=str, default="", help="Chemin vers un fichier .txt contenant le prompt custom.")
args = parser.parse_args()

# ==========================================
# 🛠️ CONFIGURATION
# ==========================================
DOSSIER_IMAGES = args.dir
MODELE_OLLAMA = "huihui_ai/qwen3-vl-abliterated:32b-thinking-q4_K_M" 
MAX_PIXELS = 1_000_000
TAILLE_CONTEXTE = 4096
PROMPT = (
"""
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
)
URL_OLLAMA = "http://localhost:11434/api/generate"
# ==========================================

# Remplacement du prompt si un fichier externe est fourni
if args.prompt and os.path.exists(args.prompt):
    try:
        with open(args.prompt, "r", encoding="utf-8") as f:
            PROMPT = f.read()
        print(f"✅ Prompt custom chargé depuis : {args.prompt}")
    except Exception as e:
        print(f"⚠️ Erreur lors de la lecture du fichier prompt : {e}")

# Variables Globales (Logique)
historique = []
index_actuel = -1
auto_scroll = True
current_pil_image = None
MODE_EDITION = args.edit 
spell = SpellChecker(language='en')

# Variables Globales (Interface Tkinter)
root = None
label_img = None
frame_gauche = None
text_box = None
btn_prec = None
btn_suiv = None
ent_index = None
lbl_total = None
lbl_titre = None
lbl_nom_affichage = None
lbl_status = None
taille_police_texte = 14

# --- INITIALISATION DE L'IA LINGUISTIQUE ---
def setup_nltk():
    try:
        # Le force=True va réparer l'erreur "File is not a zip file"
        nltk.download('punkt', quiet=True, force=True)
        nltk.download('punkt_tab', quiet=True, force=True)
        
        # Les nouveaux dictionnaires grammaticaux
        nltk.download('averaged_perceptron_tagger', quiet=True)
        nltk.download('averaged_perceptron_tagger_eng', quiet=True) # <-- LE NOUVEAU
        
        print("✅ NLTK est prêt !")
    except Exception as e:
        print(f"⚠️ Erreur NLTK : {e}")

# Lance le setup en arrière-plan pour ne pas bloquer l'interface
threading.Thread(target=setup_nltk, daemon=True).start()
# -------------------------------------------

def encode_and_resize_image(filepath):
    with Image.open(filepath) as img:
        if img.mode != 'RGB':
            img = img.convert('RGB')
        largeur, hauteur = img.size
        total_pixels = largeur * hauteur
        if total_pixels > MAX_PIXELS:
            ratio = (MAX_PIXELS / total_pixels) ** 0.5
            img = img.resize((int(largeur * ratio), int(hauteur * ratio)), Image.Resampling.LANCZOS)
        buffer = io.BytesIO()
        img.save(buffer, format="JPEG", quality=85)
        return base64.b64encode(buffer.getvalue()).decode('utf-8')

def redimensionner_image(event=None):
    global current_pil_image, label_img, frame_gauche
    if current_pil_image is None: return
    largeur_dispo, hauteur_dispo = frame_gauche.winfo_width(), frame_gauche.winfo_height()
    if largeur_dispo < 50 or hauteur_dispo < 50: return
    img_copie = current_pil_image.copy()
    img_copie.thumbnail((largeur_dispo, hauteur_dispo), Image.Resampling.LANCZOS)
    photo = ImageTk.PhotoImage(img_copie)
    label_img.config(image=photo)
    label_img.image = photo 

def afficher_index(index):
    global index_actuel, auto_scroll, current_pil_image
    
    if not historique: 
        text_box.delete(1.0, tk.END)
        text_box.edit_reset() # Vide l'historique Ctrl+Z
        label_img.config(image="")
        lbl_nom_affichage.config(text="Dossier vide")
        ent_index.delete(0, tk.END)
        ent_index.insert(0, "0")
        lbl_total.config(text=" / 0")
        return

    if index < 0: index = 0
    if index >= len(historique): index = len(historique) - 1
    index_actuel = index
    donnees = historique[index_actuel]

    try:
        current_pil_image = Image.open(donnees["image"])
        redimensionner_image()
        
        nom_fich = os.path.basename(donnees["image"])
        lbl_nom_affichage.config(text=f"Fichier : {nom_fich}")

        text_box.delete(1.0, tk.END)
        text_box.insert(tk.END, donnees["texte"])
        text_box.edit_reset() # CRUCIAL : Vide l'historique Ctrl+Z pour la nouvelle image

        btn_prec.config(state=tk.NORMAL if index_actuel > 0 else tk.DISABLED)
        btn_suiv.config(state=tk.NORMAL if index_actuel < len(historique) - 1 else tk.DISABLED)
        
        ent_index.delete(0, tk.END)
        ent_index.insert(0, str(index_actuel + 1))
        lbl_total.config(text=f" / {len(historique)}")
        
        lbl_status.config(text="") 

        auto_scroll = (index_actuel == len(historique) - 1)
        
        surligner_fautes()
        surligner_recherche()
        surligner_grammaire()
    except tk.TclError:
        pass

def aller_a_index(event=None):
    valeur = ent_index.get().strip()
    try:
        nouveau_num = int(valeur)
        if 1 <= nouveau_num <= len(historique):
            afficher_index(nouveau_num - 1)
        else:
            ent_index.delete(0, tk.END)
            ent_index.insert(0, str(index_actuel + 1))
    except ValueError:
        ent_index.delete(0, tk.END)
        ent_index.insert(0, str(index_actuel + 1))
    
    root.focus()
    return "break"

def action_precedent(event=None): 
    afficher_index(index_actuel - 1)
    if event: return "break" 

def action_suivant(event=None): 
    afficher_index(index_actuel + 1)
    if event: return "break"

def sauvegarder_modification(event=None):
    if index_actuel < 0: return "break"
    nouveau_texte = text_box.get(1.0, tk.END).strip()
    chemin_image = historique[index_actuel]["image"]
    chemin_txt = os.path.splitext(chemin_image)[0] + ".txt"
    try:
        with open(chemin_txt, "w", encoding="utf-8") as f:
            f.write(nouveau_texte)
        historique[index_actuel]["texte"] = nouveau_texte
        lbl_status.config(text="✅ Sauvegardé !", fg="#4CAF50")
        root.after(2000, lambda: lbl_status.config(text=""))
    except Exception as e:
        lbl_status.config(text="❌ Erreur", fg="#f44336")
    
    if event: return "break" 

def action_supprimer():
    if index_actuel < 0: return
    
    chemin_image = historique[index_actuel]["image"]
    nom_fich = os.path.basename(chemin_image)
    chemin_txt = os.path.splitext(chemin_image)[0] + ".txt"

    if not messagebox.askyesno("Suppression", f"Supprimer définitivement l'image '{nom_fich}' et son texte ?"):
        return

    try:
        if os.path.exists(chemin_image): os.remove(chemin_image)
        if os.path.exists(chemin_txt): os.remove(chemin_txt)
        
        del historique[index_actuel]
        
        if len(historique) == 0:
            afficher_index(-1) 
        elif index_actuel >= len(historique):
            afficher_index(index_actuel - 1) 
        else:
            afficher_index(index_actuel) 
            
        lbl_status.config(text="🗑️ Fichier supprimé", fg="#f44336")
        root.after(2000, lambda: lbl_status.config(text=""))
        
    except Exception as e:
        messagebox.showerror("Erreur", f"Impossible de supprimer le fichier: {e}")

def maj_compteur_silencieux():
    ent_index.delete(0, tk.END)
    ent_index.insert(0, str(index_actuel + 1))
    lbl_total.config(text=f" / {len(historique)} (Génération...)")
    btn_suiv.config(state=tk.NORMAL)

def worker_generation(fichiers, root):
    if MODE_EDITION:
        root.after(0, lambda: lbl_titre.config(text="Mode Édition : Chargement des fichiers..."))
        for nom_fichier in fichiers:
            chemin_image = os.path.join(DOSSIER_IMAGES, nom_fichier)
            chemin_txt = os.path.splitext(chemin_image)[0] + ".txt"
            texte = ""
            if os.path.exists(chemin_txt):
                with open(chemin_txt, "r", encoding="utf-8") as f:
                    texte = f.read()
            historique.append({"image": chemin_image, "texte": texte})
        
        root.after(0, lambda: afficher_index(0))
        root.after(0, lambda: lbl_titre.config(text=f"Mode Édition ({len(fichiers)} images)", fg="#ff9800"))
        return

    total_fichiers = len(fichiers)
    for i, nom_fichier in enumerate(tqdm(fichiers, desc="Progression", unit="img")):
        chemin_image = os.path.join(DOSSIER_IMAGES, nom_fichier)
        chemin_txt = os.path.splitext(chemin_image)[0] + ".txt"
        
        root.after(0, lambda n=nom_fichier, idx=i+1, tot=total_fichiers: 
                   lbl_titre.config(text=f"Traitement {idx}/{tot} : {n}"))
        
        if os.path.exists(chemin_txt):
            with open(chemin_txt, "r", encoding="utf-8") as f:
                ancien_texte = f.read()
            historique.append({"image": chemin_image, "texte": ancien_texte})
            if auto_scroll: root.after(0, lambda: afficher_index(len(historique) - 1))
            else: root.after(0, maj_compteur_silencieux)
            continue 
        
        image_b64 = encode_and_resize_image(chemin_image)
        payload = {
            "model": MODELE_OLLAMA, 
            "prompt": PROMPT, 
            "images": [image_b64], 
            "stream": False, 
            "options": {"temperature": 0.2, "top_p": 0.9, "num_ctx": TAILLE_CONTEXTE}
        }
        
        try:
            # Lancement du chronomètre précis
            t_debut = time.time()
            
            response = requests.post(URL_OLLAMA, json=payload)
            response.raise_for_status()
            
            # Fin du chronomètre
            t_fin = time.time()
            duree = round(t_fin - t_debut, 1) # Arrondi à 1 décimale (ex: 4.2s)
            
            data = response.json()
            
            # --- DIAGNOSTIC CONTEXTE ET TEMPS ---
            p_tokens = data.get("prompt_eval_count", 0)
            g_tokens = data.get("eval_count", 0)
            t_tokens = p_tokens + g_tokens
            print(f"\n📊 [DEBUG] {nom_fichier}:")
            print(f"   Temps IA    : {duree} secondes")
            print(f"   Tokens      : {t_tokens} / {TAILLE_CONTEXTE} (Prompt:{p_tokens} + Rép:{g_tokens})")
            print(f"   Vitesse     : {round(g_tokens / duree, 1) if duree > 0 else 0} tokens/sec")
            # ---------------------------

            description = data.get("response", "").strip()
            with open(chemin_txt, "w", encoding="utf-8") as f:
                f.write(description)
            
            historique.append({"image": chemin_image, "texte": description})
            
            # Mise à jour de l'UI avec le vrai temps de génération !
            if auto_scroll: 
                root.after(0, lambda n=nom_fichier, d=duree: lbl_status.config(text=f"⚡ Généré en {d}s", fg="#4CAF50"))
                root.after(0, lambda: afficher_index(len(historique) - 1))
            else: 
                root.after(0, lambda n=nom_fichier, d=duree: lbl_status.config(text=f"⚡ Généré en {d}s", fg="#4CAF50"))
                root.after(0, maj_compteur_silencieux)
                
        except Exception as e:
            tqdm.write(f"❌ Erreur avec {nom_fichier}: {e}")
            root.after(0, lambda: lbl_status.config(text="❌ Erreur IA", fg="#f44336"))

    root.after(0, lambda: lbl_titre.config(text=f"🎉 Terminé ! {total_fichiers} images traitées.", fg="#4CAF50"))

def surligner_fautes(event=None):
    text_box.tag_remove("faute", "1.0", tk.END)
    texte = text_box.get("1.0", tk.END)
    
    mots_trouves = set(re.findall(r'\b[a-zA-Z]+\b', texte.lower()))
    fautes = spell.unknown(mots_trouves)
    
    if not fautes: return

    for faute in fautes:
        start_idx = "1.0"
        while True:
            pos = text_box.search(faute, start_idx, stopindex=tk.END, nocase=True)
            if not pos: break
            
            end_idx = f"{pos}+{len(faute)}c"
            char_avant = text_box.get(f"{pos}-1c") if text_box.compare(pos, ">", "1.0") else " "
            char_apres = text_box.get(end_idx)
            
            if not char_avant.isalpha() and not char_apres.isalpha():
                text_box.tag_add("faute", pos, end_idx)
            start_idx = end_idx

def corriger_mot(suggestion, debut, fin):
    text_box.delete(debut, fin)
    text_box.insert(debut, suggestion)
    surligner_fautes()

def delete_prev_word(event):
    texte = text_box.get("1.0", "insert")
    if not texte: return "break"
    match = re.search(r'(\w+\W*|\W+)$', texte)
    if match:
        chars_to_delete = len(match.group(0))
        text_box.delete(f"insert-{chars_to_delete}c", "insert")
        surligner_fautes()
    return "break"

def delete_next_word(event):
    texte = text_box.get("insert", tk.END)
    if not texte: return "break"
    match = re.search(r'^(\W*\w+|\W+)', texte)
    if match:
        chars_to_delete = len(match.group(0))
        text_box.delete("insert", f"insert+{chars_to_delete}c")
        surligner_fautes()
    return "break"

# === NOUVELLES FONCTIONS UNDO / REDO ===
def annuler_action(event=None):
    try:
        text_box.edit_undo()
        surligner_fautes()
    except tk.TclError:
        pass # Ignoré s'il n'y a plus rien à annuler
    return "break"

def refaire_action(event=None):
    try:
        text_box.edit_redo()
        surligner_fautes()
    except tk.TclError:
        pass # Ignoré s'il n'y a plus rien à refaire
    return "break"
# =======================================

def surligner_recherche(event=None):
    # 1. On efface les anciens surlignages
    text_box.tag_remove("search_match", "1.0", tk.END)
    
    mot_cle = entry_search.get().strip()
    if not mot_cle:
        return
    
    # 2. Nettoyage et création de la Regex
    # On sépare par "|", on enlève les espaces en trop, et on sécurise avec re.escape
    mots = [re.escape(m.strip()) for m in mot_cle.split('|') if m.strip()]
    if not mots:
        return
    
    pattern = "|".join(mots) # Devient "mot1|mot2|mot3"
    
    # 3. Recherche avec expressions régulières
    start_idx = "1.0"
    match_len = tk.IntVar() # Va stocker la longueur du mot trouvé (ex: 9 pour underboob)
    
    while True:
        # regexp=True active la recherche avancée
        # count=match_len permet de récupérer la taille exacte du mot qui a "matché"
        idx = text_box.search(pattern, start_idx, stopindex=tk.END, nocase=True, regexp=True, count=match_len)
        
        if not idx:
            break
            
        longueur = match_len.get()
        if longueur == 0:
            break # Sécurité anti-boucle infinie
            
        end_idx = f"{idx}+{longueur}c"
        text_box.tag_add("search_match", idx, end_idx)
        
        # On avance pour chercher le prochain mot
        start_idx = end_idx

def surligner_grammaire(event=None):
    # 1. On efface l'ancien surlignage
    text_box.tag_remove("mot_important", "1.0", tk.END)
    texte = text_box.get("1.0", tk.END).strip()
    
    if not texte:
        return

    try:
        # 2. Découpe la phrase en mots
        tokens = nltk.word_tokenize(texte)
        # 3. Analyse la grammaire de chaque mot
        mots_tags = nltk.pos_tag(tokens)
    except Exception as e:
        print(f"⚠️ Erreur NLTK pendant l'analyse : {e}")
        return 

    start_idx = "1.0"
    for mot, tag in mots_tags:
        # Si c'est un Nom (NN) ou un Adjectif (JJ)
        if (tag.startswith('NN') or tag.startswith('JJ')) and len(mot) > 1 and mot.isalnum():
            
            # RECHERCHE SANS REGEX Tcl
            while True:
                # nocase=False pour respecter la casse exacte trouvée par NLTK
                idx = text_box.search(mot, start_idx, stopindex=tk.END, nocase=False)
                if not idx:
                    break # Mot pas trouvé (ne devrait pas arriver)
                    
                end_idx = f"{idx}+{len(mot)}c"
                
                # Vérification manuelle des bords (pour ne pas colorier "art" dans "start")
                char_avant = text_box.get(f"{idx}-1c") if text_box.compare(idx, ">", "1.0") else " "
                char_apres = text_box.get(end_idx)
                
                # Si les caractères autour ne sont pas des lettres, c'est le bon mot !
                if not char_avant.isalpha() and not char_apres.isalpha():
                    text_box.tag_add("mot_important", idx, end_idx)
                    start_idx = end_idx # On avance pour le prochain mot
                    break
                else:
                    # C'était un morceau d'un autre mot, on continue de chercher plus loin
                    start_idx = end_idx

def menu_suggestions(event):
    try:
        index = text_box.index(f"@{event.x},{event.y}")
        tags = text_box.tag_names(index)
        if "faute" in tags:
            word_start = text_box.index(f"{index} wordstart")
            word_end = text_box.index(f"{index} wordend")
            mot = text_box.get(word_start, word_end)
            
            suggestions = spell.candidates(mot)
            if suggestions:
                menu = tk.Menu(root, tearoff=0, bg="#2d2d2d", fg="white", font=("Arial", 11))
                for sugg in list(suggestions)[:5]:
                    menu.add_command(label=sugg, command=lambda s=sugg, ws=word_start, we=word_end: corriger_mot(s, ws, we))
                menu.tk_popup(event.x_root, event.y_root)
    except Exception as e:
        pass

def on_text_change(event=None):
    surligner_fautes()
    surligner_recherche()
    surligner_grammaire()

def appliquer_zoom():
    global taille_police_texte
    nouvelle_police = ("Consolas", taille_police_texte)
    police_gras = ("Consolas", taille_police_texte, "bold")
    
    # Met à jour le texte normal
    text_box.configure(font=nouvelle_police)
    
    # Met à jour les mots surlignés pour qu'ils grossissent aussi !
    text_box.tag_configure("mot_important", font=police_gras)
    text_box.tag_configure("search_match", font=police_gras)

def zoom_in(event=None):
    global taille_police_texte
    if taille_police_texte < 40: # Limite max
        taille_police_texte += 2
        appliquer_zoom()
    return "break"

def zoom_out(event=None):
    global taille_police_texte
    if taille_police_texte > 8: # Limite min
        taille_police_texte -= 2
        appliquer_zoom()
    return "break"

def demarrer_app():
    global root, label_img, frame_gauche, text_box, btn_prec, btn_suiv, ent_index, lbl_total, lbl_titre, lbl_nom_affichage, lbl_status

    if not DOSSIER_IMAGES or not os.path.exists(DOSSIER_IMAGES):
        print("❌ Erreur : Dossier introuvable. Spécifiez un chemin valide avec --dir \"C:\\Mon\\Dossier\"")
        return

    extensions_valides = ('.png', '.jpg', '.jpeg', '.webp')
    fichiers = [f for f in os.listdir(DOSSIER_IMAGES) if f.lower().endswith(extensions_valides)]
    if not fichiers:
        print("❌ Aucune image trouvée dans le dossier cible.")
        return

    BG_MAIN, BG_TEXT, FG_TEXT, ACCENT = "#1e1e1e", "#2d2d2d", "#e0e0e0", "#4da6ff"

    root = tk.Tk()
    root.title("Dataset Studio - Mode " + ("Édition" if MODE_EDITION else "Génération"))
    root.geometry("1100x650")
    root.configure(bg=BG_MAIN) 
    
    frame_gauche = tk.Frame(root, width=500, height=500, bg="black")
    #frame_gauche.pack(side=tk.LEFT, padx=10, pady=10, fill=tk.BOTH, expand=True)
    frame_gauche.bind("<Configure>", redimensionner_image)
    
    frame_droite = tk.Frame(root, width=450, height=500, bg=BG_MAIN)
    #frame_droite.pack(side=tk.RIGHT, padx=10, pady=10, fill=tk.BOTH, expand=True)

    # Au lieu d'utiliser .pack(side=tk.LEFT...), on force un pourcentage d'écran !
    # Exemple pour un ratio 50% Image / 50% Texte
    frame_gauche.place(relx=0, rely=0, relwidth=0.6, relheight=1.0)
    frame_droite.place(relx=0.6, rely=0, relwidth=0.4, relheight=1.0)

    label_img = tk.Label(frame_gauche, bg="black")
    label_img.pack(expand=True, fill=tk.BOTH)

    lbl_titre = tk.Label(frame_droite, text="Initialisation...", font=("Arial", 14, "bold"), bg=BG_MAIN, fg=ACCENT)
    lbl_titre.pack(anchor="w", pady=(0, 5))

    lbl_nom_affichage = tk.Label(frame_droite, text="", font=("Arial", 11, "italic"), bg=BG_MAIN, fg="#bbbbbb")
    lbl_nom_affichage.pack(anchor="w", pady=(0, 10))
    
    # MODIF ICI : undo=True, maxundo=-1 pour activer le Ctrl+Z
    text_box = tk.Text(frame_droite, wrap=tk.WORD, font=("Consolas", 14), bg=BG_TEXT, fg=FG_TEXT, insertbackground="white", relief=tk.FLAT, undo=True, maxundo=-1)
    text_box.pack(fill=tk.BOTH, expand=True)

    text_box.tag_config("faute", underline=True, foreground="#ff5555")
    text_box.tag_config("search_match", background="#ffe600", foreground="black", font=("Consolas", 14, "bold"))
    # Un bleu moins saturé, plus reposant mais qui ressort bien
    text_box.tag_config("mot_important", foreground="#7fb3d5", font=("Consolas", 14, "bold"))
    # ASTUCE PRO : On dit à Tkinter que le surlignage de recherche (jaune) 
    # est TOUJOURS prioritaire par-dessus le surlignage NLTK (cyan)
    text_box.tag_raise("search_match")
    text_box.bind("<KeyRelease>", on_text_change)
    text_box.bind("<Button-3>", menu_suggestions)
    

    frame_recherche = tk.Frame(frame_droite, bg="#2b2b2b")
    frame_recherche.pack(side=tk.TOP, fill=tk.X, padx=10, pady=(5, 0))
    
    lbl_recherche = tk.Label(frame_recherche, text="🔍 Chercher :", bg="#2b2b2b", fg="white", font=("Arial", 10, "bold"))
    lbl_recherche.pack(side=tk.LEFT)
    
    # Le champ de texte où tu vas taper ton mot
    global entry_search # On la rend globale pour la lire dans les fonctions
    entry_search = tk.Entry(frame_recherche, font=("Consolas", 12), bg="#444444", fg="white", insertbackground="white")
    entry_search.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5) 

    entry_search.bind("<KeyRelease>", surligner_recherche)

    # === RACCOURCIS CLAVIER GLOBAUX ===
    root.bind_all("<Alt-Left>", action_precedent)
    root.bind_all("<Alt-Right>", action_suivant)
    root.bind_all("<Prior>", action_precedent) 
    root.bind_all("<Next>", action_suivant)    
    
    root.bind_all("<Control-s>", sauvegarder_modification)
    root.bind_all("<Control-S>", sauvegarder_modification) 

    text_box.bind("<Control-Left>", lambda e: text_box.event_generate("<<PrevWord>>") or "break")
    text_box.bind("<Control-Right>", lambda e: text_box.event_generate("<<NextWord>>") or "break")
    text_box.bind("<Control-Shift-Left>", lambda e: text_box.event_generate("<<SelectPrevWord>>") or "break")
    text_box.bind("<Control-Shift-Right>", lambda e: text_box.event_generate("<<SelectNextWord>>") or "break")

    text_box.bind("<Control-BackSpace>", delete_prev_word)
    text_box.bind("<Control-Delete>", delete_next_word)

    root.bind_all("<Control-plus>", zoom_in)
    root.bind_all("<Control-KP_Add>", zoom_in)
    root.bind_all("<Control-minus>", zoom_out)
    root.bind_all("<Control-KP_Subtract>", zoom_out)

    # === BINDING UNDO / REDO ===
    text_box.bind("<Control-z>", annuler_action)
    text_box.bind("<Control-y>", refaire_action)     # Classique Redo
    text_box.bind("<Control-Z>", refaire_action)     # Gère le Ctrl+Shift+Z (Z majuscule)
    # ===========================

    frame_actions = tk.Frame(frame_droite, bg=BG_MAIN)
    frame_actions.pack(fill=tk.X, pady=10)
    
    btn_save = tk.Button(frame_actions, text="💾 Sauvegarder", command=sauvegarder_modification, bg="#4CAF50", fg="white", font=("Arial", 11, "bold"), activebackground="#45a049")
    btn_save.pack(side=tk.LEFT, padx=(0, 10))

    btn_del = tk.Button(frame_actions, text="🗑️ Supprimer", command=action_supprimer, bg="#f44336", fg="white", font=("Arial", 11, "bold"), activebackground="#d32f2f")
    btn_del.pack(side=tk.LEFT)
    
    lbl_status = tk.Label(frame_actions, text="", font=("Arial", 11, "bold"), bg=BG_MAIN)
    lbl_status.pack(side=tk.LEFT, padx=10)

    btn_zoom_p = tk.Button(frame_actions, text="A+", command=zoom_in, bg="#555555", fg="white", font=("Arial", 11, "bold"), width=3)
    btn_zoom_p.pack(side=tk.RIGHT, padx=(5, 10))

    btn_zoom_m = tk.Button(frame_actions, text="A-", command=zoom_out, bg="#555555", fg="white", font=("Arial", 11, "bold"), width=3)
    btn_zoom_m.pack(side=tk.RIGHT, padx=(5, 0))

    frame_boutons = tk.Frame(frame_droite, bg=BG_MAIN)
    frame_boutons.pack(fill=tk.X, pady=5)
    style_btn = {"font": ("Arial", 12, "bold"), "bg": "#3c3c3c", "fg": "white", "activebackground": "#505050", "activeforeground": "white"}

    btn_prec = tk.Button(frame_boutons, text="◀ Précédent", command=action_precedent, state=tk.DISABLED, **style_btn)
    btn_prec.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=5)

    frame_compteur_interne = tk.Frame(frame_boutons, bg=BG_MAIN)
    frame_compteur_interne.pack(side=tk.LEFT, expand=True)

    ent_index = tk.Entry(frame_compteur_interne, width=5, font=("Arial", 12, "bold"), 
                         bg=BG_TEXT, fg=FG_TEXT, justify="center", insertbackground="white", relief=tk.FLAT)
    ent_index.pack(side=tk.LEFT, padx=2)
    ent_index.bind("<Return>", aller_a_index)

    lbl_total = tk.Label(frame_compteur_interne, text=" / 0", font=("Arial", 12, "bold"), 
                         bg=BG_MAIN, fg=FG_TEXT)
    lbl_total.pack(side=tk.LEFT)

    btn_suiv = tk.Button(frame_boutons, text="Suivant ▶", command=action_suivant, state=tk.DISABLED, **style_btn)
    btn_suiv.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=5)

    threading.Thread(target=worker_generation, args=(fichiers, root), daemon=True).start()
    root.mainloop()

if __name__ == "__main__":
    demarrer_app()