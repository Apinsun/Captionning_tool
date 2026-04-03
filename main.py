"""
Point d'entrée principal pour Dataset Studio.

Responsabilités :
1. Parser les arguments CLI (--edit, --dir, --prompt)
2. Charger le prompt custom depuis un fichier si fourni
3. Initialiser la configuration
4. Instancier et lancer l'application Tkinter
"""

import argparse
import os
import sys

# Ajouter le répertoire courant (dataset-studio/) au sys.path pour les imports relatifs
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Import de la configuration
import config
from ui.caption_window import CaptionApp
from ui.launcher_window import LauncherApp


def parse_arguments():
    """
    Parse les arguments en ligne de commande.
    
    Returns:
        argparse.Namespace: Arguments parsés
    """
    parser = argparse.ArgumentParser(
        description="Dataset Studio - Outil d'édition et de génération de descriptions d'images",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Exemples:
  python main.py --launcher
  python main.py --dir "C:\\Mes\\Images"
  python main.py --dir "C:\\Mes\\Images" --prompt custom.txt
  python main.py --edit --dir "C:\\Mes\\Images"
        """
    )
    
    parser.add_argument(
        "--launcher",
        action="store_true",
        help="Lance l'interface de configuration avancée (launcher)"
    )
    
    parser.add_argument(
        "--edit",
        action="store_true",
        help="Lance l'app en mode édition pur (pas de génération IA, juste édition des fichiers .txt existants)"
    )
    
    parser.add_argument(
        "--dir",
        type=str,
        default="",
        help="Chemin vers le dossier contenant les images à traiter (obligatoire)"
    )
    
    parser.add_argument(
        "--prompt",
        type=str,
        default="",
        help="Chemin vers un fichier .txt contenant un prompt custom (optionnel)"
    )
    
    return parser.parse_args()


def load_custom_prompt(prompt_filepath):
    """
    Charge un prompt custom depuis un fichier.
    
    Args:
        prompt_filepath (str): Chemin vers le fichier .txt contenant le prompt
        
    Returns:
        str: Contenu du fichier ou DEFAULT_PROMPT en cas d'erreur
    """
    if not prompt_filepath or not os.path.exists(prompt_filepath):
        print(f"⚠️ Fichier prompt introuvable : {prompt_filepath}")
        return config.DEFAULT_PROMPT
    
    try:
        with open(prompt_filepath, "r", encoding="utf-8") as f:
            custom_prompt = f.read()
        print(f"✅ Prompt custom chargé depuis : {prompt_filepath}")
        return custom_prompt
    except Exception as e:
        print(f"⚠️ Erreur lors de la lecture du fichier prompt : {e}")
        return config.DEFAULT_PROMPT


def validate_image_directory(directory):
    """
    Valide que le dossier d'images existe et contient des images.
    
    Args:
        directory (str): Chemin du dossier
        
    Returns:
        bool: True si valide, False sinon
    """
    if not directory or not os.path.exists(directory):
        print("❌ Erreur : Dossier introuvable. Spécifiez un chemin valide avec --dir \"C:\\Mon\\Dossier\"")
        return False
    
    fichiers = [
        f for f in os.listdir(directory)
        if f.lower().endswith(config.FORMATS_IMAGE)
    ]
    
    if not fichiers:
        print("❌ Aucune image trouvée dans le dossier cible.")
        return False
    
    return True


def main():
    """Point d'entrée principal de l'application."""
    
    # 1. Parser les arguments CLI
    args = parse_arguments()
    
    # 2. Si launcher, lancer le launcher et quitter
    if args.launcher:
        try:
            launcher = LauncherApp()
            launcher.run()
        except Exception as e:
            print(f"❌ Erreur critique lors du démarrage du launcher : {e}")
            sys.exit(1)
        return
    
    # 3. Valider le dossier d'images (requis si pas de launcher)
    if not validate_image_directory(args.dir):
        sys.exit(1)
    
    # 4. Charger le prompt custom si fourni
    if args.prompt:
        custom_prompt = load_custom_prompt(args.prompt)
        config.PROMPT = custom_prompt
    
    # 5. Afficher le mode au démarrage
    mode_str = "ÉDITION" if args.edit else "GÉNÉRATION"
    print(f"🚀 Démarrage en mode {mode_str}")
    print(f"📁 Dossier images : {args.dir}")
    print(f"🤖 Modèle : {config.MODELE_OLLAMA if not args.edit else '(N/A en mode édition)'}")
    
    # 6. Instancier et lancer l'application Tkinter
    try:
        app = CaptionApp(
            dossier_images=args.dir,
            mode_edition=args.edit
        )
        app.run()
    except Exception as e:
        print(f"❌ Erreur critique lors du démarrage de l'application : {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
