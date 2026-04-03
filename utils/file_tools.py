"""
Outils de gestion de fichiers pour Dataset Studio.

Responsabilités:
- Copie/déplacement d'images entre dossiers
- Scan récursif de dossiers pour trouver des images
- Vérification de fichiers .txt associés
- Gestion des formats d'image supportés
- Gestion intelligente des collisions de noms
- Suppression de fichiers et sidecars

IMPORTANT: Aucune dépendance Tkinter - fonctions pures
"""

import os
import shutil
import hashlib
from pathlib import Path
from typing import List, Tuple, Optional


# ==========================================
# 🖼️ GESTION DES IMAGES
# ==========================================

def get_supported_formats() -> List[str]:
    """Retourne les extensions d'image supportées."""
    return ['.png', '.jpg', '.jpeg', '.bmp', '.gif', '.webp']


def is_image_file(filepath: str) -> bool:
    """Vérifie si un fichier est une image supportée."""
    return Path(filepath).suffix.lower() in get_supported_formats()


def find_images_recursive(root_dir: str) -> List[str]:
    """
    Scanne récursivement un dossier et retourne toutes les images.
    
    Args:
        root_dir (str): Chemin du dossier racine
        
    Returns:
        List[str]: Liste de chemins absolus vers les images (triés)
    """
    images = []
    
    if not os.path.isdir(root_dir):
        return images
    
    for dirpath, dirnames, filenames in os.walk(root_dir):
        for filename in filenames:
            if is_image_file(filename):
                filepath = os.path.join(dirpath, filename)
                images.append(filepath)
    
    return sorted(images)


def get_images_in_directory(directory: str) -> List[str]:
    """
    Retourne les images d'un dossier (NON récursif).
    
    Args:
        directory (str): Chemin du dossier
        
    Returns:
        List[str]: Liste de chemins absolus hacia les images (triés)
    """
    images = []
    
    if not os.path.isdir(directory):
        return images
    
    for filename in os.listdir(directory):
        if is_image_file(filename):
            filepath = os.path.join(directory, filename)
            if os.path.isfile(filepath):
                images.append(filepath)
    
    return sorted(images)


# ==========================================
# 📋 VÉRIFICATION DES CAPTIONS
# ==========================================

def get_caption_file(image_path: str) -> str:
    """
    Retourne le chemin du fichier .txt correspondant à une image.
    
    Args:
        image_path (str): Chemin de l'image
        
    Returns:
        str: Chemin du fichier .txt (peut ne pas exister)
    """
    base = os.path.splitext(image_path)[0]
    return f"{base}.txt"


def caption_exists(image_path: str) -> bool:
    """
    Vérifie si un fichier .txt existe pour une image.
    
    Args:
        image_path (str): Chemin de l'image
        
    Returns:
        bool: True si le fichier .txt existe
    """
    caption_file = get_caption_file(image_path)
    return os.path.isfile(caption_file) and os.path.getsize(caption_file) > 0


def check_dataset_integrity(root_dir: str) -> Tuple[List[str], List[str]]:
    """
    Vérifie qu'toutes les images ont un fichier .txt non-vide.
    
    Args:
        root_dir (str): Chemin du dossier racine à scanner
        
    Returns:
        Tuple[List[str], List[str]]: 
            - images_ok: images avec .txt valide
            - images_missing: images sans .txt ou .txt vide
    """
    images = find_images_recursive(root_dir)
    
    images_ok = []
    images_missing = []
    
    for image_path in images:
        if caption_exists(image_path):
            images_ok.append(image_path)
        else:
            images_missing.append(image_path)
    
    return images_ok, images_missing


# ==========================================
# 🔍 GESTION DES COLLISIONS
# ==========================================

def compute_file_hash(filepath: str, chunk_size: int = 65536) -> str:
    """
    Calcule le hash MD5 d'un fichier (rapide pour les gros fichiers).
    
    Args:
        filepath (str): Chemin du fichier
        chunk_size (int): Taille des chunks à lire (défaut: 64KB)
        
    Returns:
        str: Hash hexadécimal du fichier
    """
    hasher = hashlib.md5()
    with open(filepath, 'rb') as f:
        while chunk := f.read(chunk_size):
            hasher.update(chunk)
    return hasher.hexdigest()


def files_are_identical(file1: str, file2: str) -> bool:
    """
    Vérifie si deux fichiers sont identiques (compare taille puis hash).
    
    Args:
        file1 (str): Chemin du premier fichier
        file2 (str): Chemin du deuxième fichier
        
    Returns:
        bool: True si les fichiers sont identiques
    """
    # Comparer d'abord la taille pour optimiser
    if os.path.getsize(file1) != os.path.getsize(file2):
        return False
    
    # Puis comparer les hash MD5
    return compute_file_hash(file1) == compute_file_hash(file2)


def find_available_filename(dest_dir: str, filename: str) -> str:
    """
    Trouve un nom de fichier disponible en ajoutant des suffixes si nécessaire.
    
    Exemple:
        - Si "image.png" existe : "image_1.png", "image_2.png", etc.
    
    Args:
        dest_dir (str): Dossier de destination
        filename (str): Nom de fichier souhaité
        
    Returns:
        str: Chemin complet disponible
    """
    base_path = os.path.join(dest_dir, filename)
    
    # Si le fichier n'existe pas, le retourner tel quel
    if not os.path.exists(base_path):
        return base_path
    
    # Sinon, générer des variantes avec suffixe
    name, ext = os.path.splitext(filename)
    counter = 1
    
    while True:
        new_filename = f"{name}_{counter}{ext}"
        new_path = os.path.join(dest_dir, new_filename)
        
        if not os.path.exists(new_path):
            return new_path
        
        counter += 1


def delete_file_pair(image_path: str) -> bool:
    """
    Supprime une image ET son fichier .txt associé (s'il existe).
    
    Args:
        image_path (str): Chemin de l'image
        
    Returns:
        bool: True si suppression réussie
        
    Raises:
        FileNotFoundError: Si l'image n'existe pas
        PermissionError: Si pas de permission
    """
    if not os.path.isfile(image_path):
        raise FileNotFoundError(f"Image non trouvée: {image_path}")
    
    # Supprimer l'image
    os.remove(image_path)
    
    # Supprimer le .txt s'il existe
    caption_file = get_caption_file(image_path)
    if os.path.isfile(caption_file):
        os.remove(caption_file)
    
    return True


# ==========================================
# 🚚 COPIE/DÉPLACEMENT D'IMAGES
# ==========================================

def copy_image(source: str, destination_dir: str, handle_collision: bool = True) -> str:
    """
    Copie une image vers un dossier de destination.
    
    Gère intelligemment les collisions de noms :
    - Si le fichier destination existe et est identique -> pas de copie
    - Si le fichier destination existe mais est différent -> renomme avec suffixe
    
    Args:
        source (str): Chemin de l'image source
        destination_dir (str): Dossier de destination
        handle_collision (bool): Si False, ne pas gérer les collisions (écraser)
        
    Returns:
        str: Chemin du fichier copié (peut être différent si collision)
        
    Raises:
        FileNotFoundError: Si source n'existe pas
        PermissionError: Si pas de permission
    """
    if not os.path.isfile(source):
        raise FileNotFoundError(f"Image non trouvée: {source}")
    
    if not os.path.isdir(destination_dir):
        os.makedirs(destination_dir, exist_ok=True)
    
    filename = os.path.basename(source)
    dest_path = os.path.join(destination_dir, filename)
    
    # Vérifier si fichier existant est identique
    if os.path.exists(dest_path):
        if files_are_identical(source, dest_path):
            # Déjà la même image, pas besoin de copier
            return dest_path
        # Fichiers différents avec même nom : chercher un nom disponible
        if handle_collision:
            dest_path = find_available_filename(destination_dir, filename)
    
    # Copier l'image
    shutil.copy2(source, dest_path)
    
    # Copier le .txt s'il existe (avec le même renommage)
    caption_src = get_caption_file(source)
    if os.path.isfile(caption_src):
        caption_dest = get_caption_file(dest_path)
        shutil.copy2(caption_src, caption_dest)
    
    return dest_path


def move_image(source: str, destination_dir: str, handle_collision: bool = True) -> str:
    """
    Déplace une image vers un dossier de destination.
    
    Gère intelligemment les collisions de noms :
    - Si le fichier destination existe et est identique -> supprime la source
    - Si le fichier destination existe mais est différent -> renomme avec suffixe
    
    Args:
        source (str): Chemin de l'image source
        destination_dir (str): Dossier de destination
        handle_collision (bool): Si False, ne pas gérer les collisions (écraser)
        
    Returns:
        str: Chemin du fichier déplacé (peut être différent si collision)
        
    Raises:
        FileNotFoundError: Si source n'existe pas
        PermissionError: Si pas de permission
    """
    if not os.path.isfile(source):
        raise FileNotFoundError(f"Image non trouvée: {source}")
    
    if not os.path.isdir(destination_dir):
        os.makedirs(destination_dir, exist_ok=True)
    
    filename = os.path.basename(source)
    dest_path = os.path.join(destination_dir, filename)
    
    # Vérifier si fichier existant est identique
    if os.path.exists(dest_path):
        if files_are_identical(source, dest_path):
            # Déjà la même image, supprimer la source
            delete_file_pair(source)
            return dest_path
        # Fichiers différents avec même nom : chercher un nom disponible
        if handle_collision:
            dest_path = find_available_filename(destination_dir, filename)
    
    # Déplacer l'image
    shutil.move(source, dest_path)
    
    # Déplacer le .txt s'il existe (avec le même renommage)
    caption_src = get_caption_file(source)
    if os.path.isfile(caption_src):
        caption_dest = get_caption_file(dest_path)
        shutil.move(caption_src, caption_dest)
    
    return dest_path


def batch_copy_images(image_paths: List[str], destination_dir: str) -> Tuple[int, List[str]]:
    """
    Copie plusieurs images.
    
    Args:
        image_paths (List[str]): Chemins des images
        destination_dir (str): Dossier de destination
        
    Returns:
        Tuple[int, List[str]]:
            - nombre d'images copiées
            - liste d'erreurs (chemins des fichiers qui ont échoué)
    """
    success_count = 0
    errors = []
    
    for image_path in image_paths:
        try:
            copy_image(image_path, destination_dir)
            success_count += 1
        except Exception as e:
            errors.append(f"{image_path}: {str(e)}")
    
    return success_count, errors


def batch_move_images(image_paths: List[str], destination_dir: str) -> Tuple[int, List[str]]:
    """
    Déplace plusieurs images.
    
    Args:
        image_paths (List[str]): Chemins des images
        destination_dir (str): Dossier de destination
        
    Returns:
        Tuple[int, List[str]]:
            - nombre d'images déplacées
            - liste d'erreurs (chemins des fichiers qui ont échoué)
    """
    success_count = 0
    errors = []
    
    for image_path in image_paths:
        try:
            move_image(image_path, destination_dir)
            success_count += 1
        except Exception as e:
            errors.append(f"{image_path}: {str(e)}")
    
    return success_count, errors


# ==========================================
# ✅ VÉRIFICATION D'INTÉGRITÉ DATASET
# ==========================================

def scan_dataset_errors(root_dir: str) -> List[dict]:
    """
    Scanne un dataset (récursivement) et détecte les erreurs de captions.
    
    Erreurs détectées:
    - "Manquant": Image sans fichier .txt correspondant
    - "Vide": Fichier .txt vide ou ne contenant que des espaces
    
    Args:
        root_dir (str): Dossier racine du dataset à scanner
        
    Returns:
        List[dict]: Liste d'erreurs détectées
            Format: [{"image": "chemin/relatif", "erreur": "Manquant|Vide"}, ...]
    """
    errors = []
    
    if not os.path.isdir(root_dir):
        return errors
    
    # Parcourir récursivement tous les fichiers
    for dirpath, dirnames, filenames in os.walk(root_dir):
        for filename in filenames:
            # Vérifier si c'est une image
            if not is_image_file(filename):
                continue
            
            image_path = os.path.join(dirpath, filename)
            
            # Chemin relatif pour l'affichage
            try:
                rel_image_path = os.path.relpath(image_path, root_dir)
            except ValueError:
                # Sur Windows, peut échouer si les chemins sont sur des disques différents
                rel_image_path = image_path
            
            # Chercher le fichier .txt
            caption_path = get_caption_file(image_path)
            
            # Vérifier son existence et son contenu
            if not os.path.isfile(caption_path):
                errors.append({
                    "image": rel_image_path,
                    "erreur": "Manquant"
                })
            else:
                # Vérifier si le fichier n'est pas vide
                try:
                    with open(caption_path, 'r', encoding='utf-8') as f:
                        content = f.read().strip()
                    
                    if not content:
                        errors.append({
                            "image": rel_image_path,
                            "erreur": "Vide"
                        })
                except Exception as e:
                    # Erreur de lecture du fichier
                    errors.append({
                        "image": rel_image_path,
                        "erreur": f"Erreur de lecture: {str(e)}"
                    })
    
    return errors
