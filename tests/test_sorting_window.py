"""
Tests pour l'application de Tri (SortingApp).

Note: SortingApp est une application Tkinter complexe. Les tests unitaires
sont limités. Des tests manuels et d'intégration sont recommandés.
"""

import pytest
import tempfile
import os
from pathlib import Path
from PIL import Image

from utils import file_tools


@pytest.fixture
def temp_image_dir():
    """Crée un répertoire temporaire avec des images de test."""
    with tempfile.TemporaryDirectory() as tmpdir:
        # Créer 3 images de test
        for i in range(1, 4):
            img = Image.new('RGB', (100, 100), color=(i*50, i*50, i*50))
            img.save(os.path.join(tmpdir, f"test_{i}.jpg"))
        
        yield tmpdir


@pytest.fixture
def temp_dest_dirs():
    """Crée des répertoires de destination temporaires."""
    with tempfile.TemporaryDirectory() as tmpdir:
        dest_dirs = {}
        for i in range(1, 4):
            dest_path = os.path.join(tmpdir, f"dest_{i}")
            os.makedirs(dest_path)
            dest_dirs[i] = dest_path
        
        yield dest_dirs


def test_sorting_workflow_move(temp_image_dir, temp_dest_dirs):
    """Test le workflow complet de tri avec déplacement."""
    # Vérifier que les images existent
    images = file_tools.get_images_in_directory(temp_image_dir)
    assert len(images) == 3
    
    # Vérifier que les dossiers de destination existent
    assert all(os.path.isdir(path) for path in temp_dest_dirs.values())
    
    # Déplacer une image
    image_to_move = images[0]
    dest_1 = temp_dest_dirs[1]
    
    file_tools.move_image(image_to_move, dest_1)
    
    # Vérifier que l'image a été déplacée
    assert not os.path.exists(image_to_move)
    assert len(os.listdir(dest_1)) == 1
    
    # Vérifier qu'il y a maintenant 2 images dans la source
    remaining_images = file_tools.get_images_in_directory(temp_image_dir)
    assert len(remaining_images) == 2


def test_sorting_workflow_copy(temp_image_dir, temp_dest_dirs):
    """Test le workflow complet de tri avec copie."""
    # Vérifier que les images existent
    images = file_tools.get_images_in_directory(temp_image_dir)
    assert len(images) == 3
    
    # Copier une image
    image_to_copy = images[0]
    dest_2 = temp_dest_dirs[2]
    
    file_tools.copy_image(image_to_copy, dest_2)
    
    # Vérifier que l'image est toujours dans la source
    assert os.path.exists(image_to_copy)
    
    # Vérifier qu'il y a une copie dans la destination
    assert len(os.listdir(dest_2)) == 1
    
    # Vérifier qu'il y a toujours 3 images dans la source
    remaining_images = file_tools.get_images_in_directory(temp_image_dir)
    assert len(remaining_images) == 3


def test_sorting_batch_move(temp_image_dir, temp_dest_dirs):
    """Test le déplacement en masse."""
    images = file_tools.get_images_in_directory(temp_image_dir)
    assert len(images) == 3
    
    # Déplacer les 2 premières images
    count, errors = file_tools.batch_move_images(images[:2], temp_dest_dirs[1])
    
    assert count == 2
    assert len(errors) == 0
    assert len(os.listdir(temp_dest_dirs[1])) == 2
    
    remaining_images = file_tools.get_images_in_directory(temp_image_dir)
    assert len(remaining_images) == 1


def test_sorting_batch_copy(temp_image_dir, temp_dest_dirs):
    """Test la copie en masse."""
    images = file_tools.get_images_in_directory(temp_image_dir)
    assert len(images) == 3
    
    # Copier les 2 premières images
    count, errors = file_tools.batch_copy_images(images[:2], temp_dest_dirs[1])
    
    assert count == 2
    assert len(errors) == 0
    assert len(os.listdir(temp_dest_dirs[1])) == 2
    
    # Vérifier que la source n'a pas changé
    remaining_images = file_tools.get_images_in_directory(temp_image_dir)
    assert len(remaining_images) == 3


# ==========================================
# Tests pour la gestion des collisions
# ==========================================

def test_collision_identical_files(temp_image_dir, temp_dest_dirs):
    """Test copie de fichier identique (pas de duplication)."""
    images = file_tools.get_images_in_directory(temp_image_dir)
    image_src = images[0]
    dest = temp_dest_dirs[1]
    
    # Copier l'image
    result1 = file_tools.copy_image(image_src, dest)
    assert os.path.exists(result1)
    files_in_dest_1 = len(os.listdir(dest))
    assert files_in_dest_1 == 1
    
    # Copier la même image à nouveau (ne doit pas la dupliquer)
    result2 = file_tools.copy_image(image_src, dest)
    files_in_dest_2 = len(os.listdir(dest))
    assert files_in_dest_2 == 1  # Toujours 1
    assert result1 == result2  # Même chemin retourné


def test_collision_different_files_get_renamed(temp_image_dir, temp_dest_dirs):
    """Test copie de fichiers différents avec même nom (renommage)."""
    # Créer 2 images différentes avec le même nom dans des dossiers différents
    dest = temp_dest_dirs[1]
    other_temp_dir = tempfile.mkdtemp()
    
    try:
        # Créer une première image
        img1_path = os.path.join(temp_image_dir, "same_name.jpg")
        img1 = Image.new('RGB', (100, 100), color=(50, 50, 50))
        img1.save(img1_path)
        
        # Copier la première image
        result1 = file_tools.copy_image(img1_path, dest)
        assert os.path.exists(result1)
        
        # Créer une deuxième image différente avec le même nom
        img2_path = os.path.join(other_temp_dir, "same_name.jpg")
        img2 = Image.new('RGB', (100, 100), color=(150, 150, 150))
        img2.save(img2_path)
        
        # Copier la deuxième image (doit être renommée)
        result2 = file_tools.copy_image(img2_path, dest)
        assert os.path.exists(result2)
        
        # Les deux fichiers doivent être différents
        assert result1 != result2
        
        # Les deux fichiers doivent exister
        assert len(os.listdir(dest)) == 2
        
    finally:
        import shutil
        shutil.rmtree(other_temp_dir)


def test_delete_file_pair(temp_image_dir):
    """Test suppression d'une image et son .txt."""
    images = file_tools.get_images_in_directory(temp_image_dir)
    image_path = images[0]
    
    # Créer un fichier .txt
    caption_path = file_tools.get_caption_file(image_path)
    with open(caption_path, 'w') as f:
        f.write("Test caption")
    
    # Vérifier que les deux fichiers existent
    assert os.path.isfile(image_path)
    assert os.path.isfile(caption_path)
    
    # Supprimer la paire
    result = file_tools.delete_file_pair(image_path)
    assert result is True
    
    # Vérifier que les deux sont supprimés
    assert not os.path.isfile(image_path)
    assert not os.path.isfile(caption_path)


def test_move_with_collision_and_sidecar(temp_image_dir, temp_dest_dirs):
    """Test déplacement avec collision et sidecar .txt."""
    images = file_tools.get_images_in_directory(temp_image_dir)
    image_src = images[0]
    dest = temp_dest_dirs[1]
    
    # Créer un sidecar .txt
    caption_src = file_tools.get_caption_file(image_src)
    with open(caption_src, 'w') as f:
        f.write("Original caption")
    
    # Déplacer l'image
    result1 = file_tools.move_image(image_src, dest)
    
    # Vérifier que l'image est déplacée
    assert not os.path.exists(image_src)
    assert os.path.exists(result1)
    
    # Vérifier que le .txt est déplacé aussi
    caption_dest = file_tools.get_caption_file(result1)
    assert os.path.isfile(caption_dest)
    with open(caption_dest) as f:
        assert f.read() == "Original caption"


# ==========================================
# Tests pour le scanner de dataset
# ==========================================

def test_scan_dataset_no_errors(temp_image_dir):
    """Test scan d'un dataset sans erreurs."""
    images = file_tools.get_images_in_directory(temp_image_dir)
    
    # Créer des captions pour toutes les images
    for image_path in images:
        caption_path = file_tools.get_caption_file(image_path)
        with open(caption_path, 'w') as f:
            f.write("Valid caption for image")
    
    # Lancer le scan
    errors = file_tools.scan_dataset_errors(temp_image_dir)
    
    # Devrait trouver 0 erreurs
    assert len(errors) == 0


def test_scan_dataset_missing_captions(temp_image_dir):
    """Test scan détecte captions manquantes."""
    images = file_tools.get_images_in_directory(temp_image_dir)
    
    # Ne créer que des captions pour la première image
    caption_path_1 = file_tools.get_caption_file(images[0])
    with open(caption_path_1, 'w') as f:
        f.write("Valid caption")
    
    # Les autres sont sans captions
    
    # Lancer le scan
    errors = file_tools.scan_dataset_errors(temp_image_dir)
    
    # Devrait trouver 2 erreurs "Manquant"
    assert len(errors) == 2
    assert all(e["erreur"] == "Manquant" for e in errors)


def test_scan_dataset_empty_captions(temp_image_dir):
    """Test scan détecte captions vides."""
    images = file_tools.get_images_in_directory(temp_image_dir)
    
    # Créer des captions vides pour toutes les images
    for image_path in images:
        caption_path = file_tools.get_caption_file(image_path)
        with open(caption_path, 'w') as f:
            f.write("   \n\n  ")  # Que des espaces
    
    # Lancer le scan
    errors = file_tools.scan_dataset_errors(temp_image_dir)
    
    # Devrait trouver 3 erreurs "Vide"
    assert len(errors) == 3
    assert all(e["erreur"] == "Vide" for e in errors)


def test_scan_dataset_mixed_errors(temp_image_dir):
    """Test scan détecte mélange d'erreurs manquants et vides."""
    images = file_tools.get_images_in_directory(temp_image_dir)
    
    # Image 1: Caption valide
    caption_1 = file_tools.get_caption_file(images[0])
    with open(caption_1, 'w') as f:
        f.write("Valid caption")
    
    # Image 2: Caption vide
    caption_2 = file_tools.get_caption_file(images[1])
    with open(caption_2, 'w') as f:
        f.write("")
    
    # Image 3: Pas de caption (manquant)
    
    # Lancer le scan
    errors = file_tools.scan_dataset_errors(temp_image_dir)
    
    # Devrait trouver 2 erreurs (1 vide + 1 manquant)
    assert len(errors) == 2
    
    # Vérifier les types
    error_types = [e["erreur"] for e in errors]
    assert "Vide" in error_types
    assert "Manquant" in error_types


def test_scan_dataset_recursive(tmpdir):
    """Test scan fonctionne récursivement."""
    # Créer une structure de dossiers
    root = tmpdir.mkdir("dataset")
    subfolder1 = root.mkdir("subfolder1")
    subfolder2 = root.mkdir("subfolder2")
    
    # Créer des images dans chaque dossier
    for folder, name in [(root, "root"), (subfolder1, "sub1"), (subfolder2, "sub2")]:
        img = Image.new('RGB', (50, 50), color=(100, 100, 100))
        img_path = str(folder.join(f"image_{name}.jpg"))
        img.save(img_path)
    
    # Créer un caption valide uniquement dans la racine
    root_caption = root.join("image_root.txt")
    root_caption.write("Valid caption")
    
    # Lancer le scan
    errors = file_tools.scan_dataset_errors(str(root))
    
    # Devrait trouver 2 erreurs (images dans subfolders sans captions)
    assert len(errors) == 2
    assert all(e["erreur"] == "Manquant" for e in errors)
