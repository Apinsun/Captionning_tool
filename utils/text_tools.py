"""
Outils de traitement et d'analyse textuelle.

Responsabilités:
- Initialisation NLTK
- Surlignage des fautes orthographiques
- Surlignage de la recherche (regex)
- Surlignage de la grammaire (NLTK)
- Corrections orthographiques
- Manipulation de texte avancée (suppr mot par mot)

IMPORTANT: Les fonctions ici sont PURES et découplées de Tkinter.
Les widgets Tkinter sont passés en argument quand nécessaire.
"""

import re
import threading
import nltk
from spellchecker import SpellChecker
import tkinter as tk


# ==========================================
# 🤓 INITIALISATION NLTK
# ==========================================

def setup_nltk():
    """
    Initialise les ressources NLTK en arrière-plan.
    Cette fonction sera lancée dans un thread pour ne pas bloquer l'UI.
    """
    try:
        # Les force=True va réparer l'erreur "File is not a zip file"
        nltk.download('punkt', quiet=True, force=True)
        nltk.download('punkt_tab', quiet=True, force=True)

        # Les nouveaux dictionnaires grammaticaux
        nltk.download('averaged_perceptron_tagger', quiet=True)
        nltk.download('averaged_perceptron_tagger_eng', quiet=True)

        print("✅ NLTK est prêt !")
        return True
    except Exception as e:
        print(f"⚠️ Erreur NLTK : {e}")
        return False


def init_nltk_async():
    """Lance l'initialisation NLTK en thread daemon (non-bloquant)."""
    thread = threading.Thread(target=setup_nltk, daemon=True)
    thread.start()


# ==========================================
# 🔤 INITIALISATION SPELLCHECKER
# ==========================================

def create_spellchecker(language='en'):
    """
    Crée une instance SpellChecker.
    
    Args:
        language (str): Code de langue (par défaut 'en' pour l'anglais)
        
    Returns:
        SpellChecker: Instance configurée du correcteur
    """
    return SpellChecker(language=language)


# ==========================================
# ❌ SURLIGNAGE DES FAUTES ORTHOGRAPHIQUES
# ==========================================

def highlight_spelling_errors(text_widget, spell_checker):
    """
    Surligne les fautes orthographiques dans le widget Text.
    
    Args:
        text_widget (tk.Text): Widget contenant le texte à analyser
        spell_checker (SpellChecker): Instance du correcteur orthographique
    """
    # 1. Effacer les anciens surlignages
    text_widget.tag_remove("faute", "1.0", tk.END)
    
    # 2. Extraire le texte et trouver les mots
    texte = text_widget.get("1.0", tk.END)
    mots_trouves = set(re.findall(r'\b[a-zA-Z]+\b', texte.lower()))
    
    # 3. Identifier les fautes
    fautes = spell_checker.unknown(mots_trouves)
    if not fautes:
        return

    # 4. Surligner chaque faute
    for faute in fautes:
        start_idx = "1.0"
        while True:
            pos = text_widget.search(faute, start_idx, stopindex=tk.END, nocase=True)
            if not pos:
                break

            end_idx = f"{pos}+{len(faute)}c"
            char_avant = text_widget.get(f"{pos}-1c") if text_widget.compare(pos, ">", "1.0") else " "
            char_apres = text_widget.get(end_idx)

            # Vérifier que c'est bien un mot isolé (pas une partie d'un mot plus grand)
            if not char_avant.isalpha() and not char_apres.isalpha():
                text_widget.tag_add("faute", pos, end_idx)
            start_idx = end_idx


def get_spelling_suggestions(spell_checker, mot, max_suggestions=5):
    """
    Retourne les suggestions orthographiques pour un mot.
    
    Args:
        spell_checker (SpellChecker): Instance du correcteur
        mot (str): Mot à corriger
        max_suggestions (int): Nombre max de suggestions
        
    Returns:
        list: Liste des suggestions (max max_suggestions items)
    """
    suggestions = spell_checker.candidates(mot)
    return list(suggestions)[:max_suggestions] if suggestions else []


def apply_spelling_correction(text_widget, word_start, word_end, suggestion):
    """
    Applique une correction orthographique au widget Text.
    
    Args:
        text_widget (tk.Text): Widget contenant le texte
        word_start (str): Index Tkinter du début du mot
        word_end (str): Index Tkinter de la fin du mot
        suggestion (str): Mot suggéré
    """
    text_widget.delete(word_start, word_end)
    text_widget.insert(word_start, suggestion)


# ==========================================
# 🔍 SURLIGNAGE DE LA RECHERCHE (REGEX)
# ==========================================

def highlight_search(text_widget, search_pattern):
    """
    Surligne les correspondances de recherche (supporte le pipe | pour OR).
    
    Args:
        text_widget (tk.Text): Widget contenant le texte
        search_pattern (str): Motif de recherche (ex: "mot1|mot2|mot3")
    """
    # 1. Effacer les anciens surlignages
    text_widget.tag_remove("search_match", "1.0", tk.END)

    # 2. Nettoyage du pattern
    if not search_pattern:
        return

    # Séparer par "|", enlever les espaces, sécuriser avec re.escape
    mots = [re.escape(m.strip()) for m in search_pattern.split('|') if m.strip()]
    if not mots:
        return

    pattern = "|".join(mots)

    # 3. Recherche avec expressions régulières
    start_idx = "1.0"
    match_len = tk.IntVar()

    while True:
        # regexp=True active la recherche avancée
        # count=match_len permet de récupérer la taille exacte du mot qui a matché
        idx = text_widget.search(
            pattern,
            start_idx,
            stopindex=tk.END,
            nocase=True,
            regexp=True,
            count=match_len
        )

        if not idx:
            break

        longueur = match_len.get()
        if longueur == 0:
            break  # Sécurité anti-boucle infinie

        end_idx = f"{idx}+{longueur}c"
        text_widget.tag_add("search_match", idx, end_idx)

        # Avancer pour chercher le prochain mot
        start_idx = end_idx


# ==========================================
# 🏷️ SURLIGNAGE DE LA GRAMMAIRE (NLTK)
# ==========================================

def highlight_grammar(text_widget):
    """
    Surligne les noms (NN) et adjectifs (JJ) en utilisant NLTK POS tagging.
    
    Args:
        text_widget (tk.Text): Widget contenant le texte
    """
    # 1. Effacer l'ancien surlignage
    text_widget.tag_remove("mot_important", "1.0", tk.END)
    texte = text_widget.get("1.0", tk.END).strip()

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

    # 4. Surligner les noms et adjectifs
    start_idx = "1.0"
    for mot, tag in mots_tags:
        # Si c'est un Nom (NN) ou un Adjectif (JJ)
        if (tag.startswith('NN') or tag.startswith('JJ')) and len(mot) > 1 and mot.isalnum():

            # RECHERCHE SANS REGEX Tcl
            while True:
                idx = text_widget.search(mot, start_idx, stopindex=tk.END, nocase=False)
                if not idx:
                    break  # Mot pas trouvé

                end_idx = f"{idx}+{len(mot)}c"

                # Vérification manuelle des bords (pour ne pas colorier "art" dans "start")
                char_avant = text_widget.get(f"{idx}-1c") if text_widget.compare(idx, ">", "1.0") else " "
                char_apres = text_widget.get(end_idx)

                # Si les caractères autour ne sont pas des lettres, c'est le bon mot !
                if not char_avant.isalpha() and not char_apres.isalpha():
                    text_widget.tag_add("mot_important", idx, end_idx)
                    start_idx = end_idx  # Avancer pour le prochain mot
                    break
                else:
                    # C'était un morceau d'un autre mot, on continue de chercher plus loin
                    start_idx = end_idx


# ==========================================
# ⌨️ MANIPULATION TEXTUELLE AVANCÉE
# ==========================================

def delete_previous_word(text_widget):
    """
    Supprime le mot précédent (avant le curseur).
    Gère correctement les espaces et la ponctuation.
    
    Args:
        text_widget (tk.Text): Widget contenant le texte
    """
    texte = text_widget.get("1.0", "insert")
    if not texte:
        return False

    match = re.search(r'(\w+\W*|\W+)$', texte)
    if match:
        chars_to_delete = len(match.group(0))
        text_widget.delete(f"insert-{chars_to_delete}c", "insert")
        return True
    return False


def delete_next_word(text_widget):
    """
    Supprime le mot suivant (après le curseur).
    Gère correctement les espaces et la ponctuation.
    
    Args:
        text_widget (tk.Text): Widget contenant le texte
    """
    texte = text_widget.get("insert", tk.END)
    if not texte:
        return False

    match = re.search(r'^(\W*\w+|\W+)', texte)
    if match:
        chars_to_delete = len(match.group(0))
        text_widget.delete("insert", f"insert+{chars_to_delete}c")
        return True
    return False


# ==========================================
# 🔄 UNDO / REDO
# ==========================================

def undo_action(text_widget):
    """
    Annule la dernière action dans le widget Text.
    
    Args:
        text_widget (tk.Text): Widget contenant le texte
        
    Returns:
        bool: True si undo a réussi, False sinon
    """
    try:
        text_widget.edit_undo()
        return True
    except tk.TclError:
        return False  # Rien à annuler


def redo_action(text_widget):
    """
    Refait la dernière action annulée dans le widget Text.
    
    Args:
        text_widget (tk.Text): Widget contenant le texte
        
    Returns:
        bool: True si redo a réussi, False sinon
    """
    try:
        text_widget.edit_redo()
        return True
    except tk.TclError:
        return False  # Rien à refaire


def clear_undo_stack(text_widget):
    """
    Vide l'historique Ctrl+Z/Ctrl+Y du widget Text.
    Utile lors du changement d'image pour ne pas pouvoir revenir à l'image précédente.
    
    Args:
        text_widget (tk.Text): Widget contenant le texte
    """
    try:
        text_widget.edit_reset()
    except tk.TclError:
        pass


# ==========================================
# 📋 FONTIONS UTILITAIRES
# ==========================================

def extract_words_at_index(text_widget, index):
    """
    Récupère le mot complet à une position donnée.
    
    Args:
        text_widget (tk.Text): Widget contenant le texte
        index (str): Index Tkinter (ex: "@100,50")
        
    Returns:
        tuple: (mot, index_début, index_fin) ou (None, None, None)
    """
    try:
        word_start = text_widget.index(f"{index} wordstart")
        word_end = text_widget.index(f"{index} wordend")
        mot = text_widget.get(word_start, word_end)
        return mot, word_start, word_end
    except Exception:
        return None, None, None


def is_word_misspelled(text_widget, index, spell_checker):
    """
    Vérifie si le mot à une position donnée est mal orthographié.
    
    Args:
        text_widget (tk.Text): Widget contenant le texte
        index (str): Index Tkinter du caractère
        spell_checker (SpellChecker): Instance du correcteur
        
    Returns:
        bool: True si mal orthographié, False sinon
    """
    mot, _, _ = extract_words_at_index(text_widget, index)
    if mot:
        return mot in spell_checker.unknown([mot])
    return False
