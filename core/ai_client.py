"""
Client d'interaction avec Ollama et gestion des images.

Responsabilités:
- Redimensionnement et encodage Base64 des images
- Communication avec l'API Ollama
- Génération de descriptions pour les images
- Gestion des erreurs HTTP et des timeouts

IMPORTANT: Ce module ne dépend pas de Tkinter.
Il communique via des callbacks ou des retours de valeur.
"""

import base64
import io
import os
import time
from pathlib import Path
from typing import Dict, Optional, Callable, Tuple

import requests
from PIL import Image
from tqdm import tqdm

import config


# ==========================================
# 🌐 API OLLAMA (Communication)
# ==========================================

def test_ollama_connection(timeout: int = 3) -> bool:
    """
    Teste la connexion avec Ollama sur le endpoint /api/tags.
    
    Args:
        timeout (int): Timeout en secondes (défaut 3s)
        
    Returns:
        bool: True si Ollama répond (status 200), False sinon
    """
    try:
        response = requests.get(
            "http://127.0.0.1:11434/api/tags",
            timeout=timeout
        )
        return response.status_code == 200
    except (requests.RequestException, Exception):
        return False


def get_available_models(url: str = config.URL_OLLAMA, timeout: int = 3) -> list:
    """
    Récupère la liste des modèles disponibles en local sur Ollama.
    
    Args:
        url (str): URL de l'API Ollama (ex: "http://127.0.0.1:11434")
        timeout (int): Timeout en secondes (défaut 3s)
        
    Returns:
        list: Liste des noms de modèles (ex: ["qwen3-vl:latest", "llama2:latest"])
        
    Raises:
        requests.RequestException: Si la connexion échoue
    """
    try:
        base_url = url.rstrip('/') if url else "http://127.0.0.1:11434"
        response = requests.get(
            f"{base_url}/api/tags",
            timeout=timeout
        )
        response.raise_for_status()
        
        data = response.json()
        models = data.get("models", [])
        
        # Extraire les noms de modèles
        model_names = [model.get("name", "") for model in models if "name" in model]
        return sorted(model_names)
    except requests.RequestException as e:
        raise RuntimeError(f"Impossible de récupérer les modèles : {e}")


def unload_model(model_name: str = "", url: str = config.URL_OLLAMA, timeout: int = 10) -> bool:
    """
    Décharge un modèle de la VRAM d'Ollama.
    
    Utile pour libérer la mémoire GPU après la génération de captions.
    Si model_name est vide, Ollama décharge tous les modèles.
    
    Args:
        model_name (str): Nom du modèle à décharger (ex: "qwen3-vl:latest")
                         Si vide, décharge tous les modèles
        url (str): URL de l'API Ollama (ex: "http://127.0.0.1:11434")
        timeout (int): Timeout en secondes (défaut 10s)
        
    Returns:
        bool: True si succès, False sinon
    """
    try:
        base_url = url.rstrip('/') if url else "http://127.0.0.1:11434"
        
        # Endpoint: POST /api/generate avec keep_alive: 0 décharge le modèle
        payload = {
            "model": model_name,
            "keep_alive": 0,  # 0 = unload immediately
        }
        
        response = requests.post(
            f"{base_url}/api/generate",
            json=payload,
            timeout=timeout
        )
        
        return response.status_code == 200
    except (requests.RequestException, Exception) as e:
        print(f"⚠️ Erreur lors du déchargement du modèle : {e}")
        return False


# ==========================================
# 🖼️ GESTION DES IMAGES
# ==========================================

def resize_image(image_path: str, max_pixels: int = config.MAX_PIXELS) -> Image.Image:
    """
    Redimensionne une image si elle dépasse le nombre de pixels max.
    
    Args:
        image_path (str): Chemin vers l'image
        max_pixels (int): Nombre maximum de pixels (largeur * hauteur)
        
    Returns:
        Image.Image: Image redimensionnée (ou originale si déjà petite)
        
    Raises:
        FileNotFoundError: Si l'image n'existe pas
        IOError: Si l'image ne peut pas être ouverte
    """
    if not os.path.exists(image_path):
        raise FileNotFoundError(f"Image introuvable : {image_path}")
    
    with Image.open(image_path) as img:
        # Convertir en RGB si nécessaire (pour éviter les problèmes avec les PNG transparents)
        if img.mode != 'RGB':
            img = img.convert('RGB')
        
        largeur, hauteur = img.size
        total_pixels = largeur * hauteur
        
        # Redimensionner si le nombre de pixels dépasse la limite
        if total_pixels > max_pixels:
            ratio = (max_pixels / total_pixels) ** 0.5
            nouvelle_largeur = int(largeur * ratio)
            nouvelle_hauteur = int(hauteur * ratio)
            img = img.resize((nouvelle_largeur, nouvelle_hauteur), Image.Resampling.LANCZOS)
        
        return img.copy()


def encode_image_to_base64(image_path: str, max_pixels: int = config.MAX_PIXELS) -> str:
    """
    Redimensionne et encode une image en Base64 (JPEG).
    
    Args:
        image_path (str): Chemin vers l'image
        max_pixels (int): Nombre maximum de pixels
        
    Returns:
        str: Image encodée en Base64
        
    Raises:
        FileNotFoundError: Si l'image n'existe pas
        IOError: Si l'image ne peut pas être encodée
    """
    img = resize_image(image_path, max_pixels)
    
    # Encoder en JPEG et compresser
    buffer = io.BytesIO()
    img.save(buffer, format="JPEG", quality=85)
    buffer.seek(0)
    
    # Retourner en Base64
    return base64.b64encode(buffer.getvalue()).decode('utf-8')


# ==========================================
# 🤖 CLIENT OLLAMA
# ==========================================

class OllamaClient:
    """Client pour communiquer avec l'API Ollama."""
    
    def __init__(
        self,
        model: str = config.MODELE_OLLAMA,
        url: str = config.URL_OLLAMA,
        timeout: int = 300
    ):
        """
        Initialise le client Ollama.
        
        Args:
            model (str): Nom du modèle Ollama
            url (str): URL de l'API Ollama
            timeout (int): Timeout pour les requêtes (en secondes)
        """
        self.model = model
        self.url = url
        self.timeout = timeout
        self.session = requests.Session()
    
    def generate_description(
        self,
        image_b64: str,
        prompt: str,
        temperature: float = 0.2,
        top_p: float = 0.9,
        num_ctx: int = config.TAILLE_CONTEXTE
    ) -> Tuple[str, Dict]:
        """
        Génère une description pour une image via Ollama.
        
        Args:
            image_b64 (str): Image encodée en Base64
            prompt (str): Prompt pour la génération
            temperature (float): Paramètre de créativité
            top_p (float): Paramètre nucleus sampling
            num_ctx (int): Taille du contexte
            
        Returns:
            tuple: (description, metadata) où metadata contient les stats
            
        Raises:
            requests.RequestException: Erreur de communication avec Ollama
            ValueError: Réponse invalide de Ollama
        """
        payload = {
            "model": self.model,
            "prompt": prompt,
            "images": [image_b64],
            "stream": False,
            "options": {
                "temperature": temperature,
                "top_p": top_p,
                "num_ctx": num_ctx
            }
        }
        
        try:
            # Chronomètre précis
            t_debut = time.time()
            
            response = self.session.post(
                self.url,
                json=payload,
                timeout=self.timeout
            )
            response.raise_for_status()
            
            # Fin du chronomètre
            t_fin = time.time()
            duree = round(t_fin - t_debut, 1)
            
            data = response.json()
            
            # Extraire les métadonnées
            metadata = {
                "duree": duree,
                "prompt_tokens": data.get("prompt_eval_count", 0),
                "completion_tokens": data.get("eval_count", 0),
                "total_tokens": data.get("prompt_eval_count", 0) + data.get("eval_count", 0),
            }
            
            # Calculer la vitesse de génération
            if duree > 0:
                metadata["tokens_per_sec"] = round(metadata["completion_tokens"] / duree, 1)
            else:
                metadata["tokens_per_sec"] = 0
            
            description = data.get("response", "").strip()
            
            return description, metadata
            
        except requests.Timeout:
            raise RuntimeError(f"Timeout lors de la génération (>{self.timeout}s)")
        except requests.RequestException as e:
            raise RuntimeError(f"Erreur de communication Ollama : {e}")
        except ValueError as e:
            raise RuntimeError(f"Réponse Ollama invalide : {e}")
    
    def evaluate_caption(
        self,
        image_b64: str,
        current_caption: str,
        eval_prompt: str,
        temperature: float = 0.1,
        top_p: float = 0.9,
        num_ctx: int = config.TAILLE_CONTEXTE
    ) -> Tuple[bool, str]:
        """
        Évalue si une description est correcte pour une image.
        
        Args:
            image_b64 (str): Image encodée en Base64
            current_caption (str): Description à évaluer
            eval_prompt (str): Prompt d'évaluation (doit contenir {caption})
            temperature (float): Paramètre de créativité (faible = déterministe)
            top_p (float): Paramètre nucleus sampling
            num_ctx (int): Taille du contexte
            
        Returns:
            tuple: (is_ok, explanation)
                - is_ok (bool): True si la description est bonne (réponse "OUI")
                - explanation (str): Explication si réponse "NON", empty string sinon
                
        Raises:
            requests.RequestException: Erreur de communication avec Ollama
            ValueError: Réponse invalide de Ollama
        """
        # Remplacer {caption} dans le prompt
        filled_prompt = eval_prompt.replace("{caption}", current_caption)
        
        # DEBUG: Afficher le prompt fillé (première image seulement pour ne pas flooder)
        if not hasattr(self, '_eval_prompt_logged'):
            print("\n" + "="*80)
            print("🤖 PROMPT D'ÉVALUATION REMPLI (PREMIÈRE IMAGE):")
            print("="*80)
            print(f"Caption: {current_caption[:100]}...")
            print(f"\nPrompt complét: {filled_prompt}")
            print("="*80 + "\n")
            self._eval_prompt_logged = True
        
        payload = {
            "model": self.model,
            "prompt": filled_prompt,
            "images": [image_b64],
            "stream": False,
            "options": {
                "temperature": temperature,
                "top_p": top_p,
                "num_ctx": num_ctx
            }
        }
        
        try:
            response = self.session.post(
                self.url,
                json=payload,
                timeout=self.timeout
            )
            response.raise_for_status()
            
            data = response.json()
            evaluation = data.get("response", "").strip().upper()
            
            # Parser la réponse
            # Si commence par OUI/YES (ignorer casse et espaces), c'est bon
            if evaluation.startswith("OUI") or evaluation.startswith("YES"):
                return True, ""
            
            # Sinon, c'est une erreur - retourner toute la réponse brute comme explication
            explanation = data.get("response", "").strip()  # Prendre la réponse brute non-uppercasée
            
            # Retirer juste le préfixe "NON - " ou "NO - " s'il est présent pour plus de clarté
            explanation_upper = explanation.upper()
            if explanation_upper.startswith("NON"):
                if " - " in explanation:
                    explanation = explanation.split(" - ", 1)[1]
                else:
                    explanation = explanation[3:].strip()
            elif explanation_upper.startswith("NO"):
                if " - " in explanation:
                    explanation = explanation.split(" - ", 1)[1]
                else:
                    explanation = explanation[2:].strip() if len(explanation) > 2 else explanation
            
            return False, explanation
            
        except requests.Timeout:
            raise RuntimeError(f"Timeout lors de l'évaluation (>{self.timeout}s)")
        except requests.RequestException as e:
            raise RuntimeError(f"Erreur de communication Ollama : {e}")
        except ValueError as e:
            raise RuntimeError(f"Réponse Ollama invalide : {e}")
    
    def close(self):
        """Ferme la session HTTP."""
        self.session.close()


# ==========================================
# 🔄 WORKER POUR GÉNÉRATION EN BATCH
# ==========================================

class BatchImageProcessor:
    """Processus des images en lot (batch) avec génération IA."""
    
    def __init__(
        self,
        dossier_images: str,
        mode_edition: bool = False,
        on_progress: Optional[Callable[[int, int, str, Dict], None]] = None,
        on_complete: Optional[Callable[[int, str], None]] = None
    ):
        """
        Initialise le processeur batch.
        
        Args:
            dossier_images (str): Chemin du dossier contenant les images
            mode_edition (bool): Si True, charger uniquement les fichiers existants
            on_progress (Callable): Callback pour la progression (index, total, nom_fichier, item_dict)
            on_complete (Callable): Callback final (total, message)
        """
        self.dossier_images = dossier_images
        self.mode_edition = mode_edition
        self.on_progress = on_progress or (lambda *args: None)
        self.on_complete = on_complete or (lambda *args: None)
        self.ollama_client = OllamaClient() if not mode_edition else None
        self.historique = []
    
    def get_image_files(self) -> list:
        """
        Récupère la liste des fichiers image dans le dossier.
        
        Returns:
            list: Liste des noms de fichiers image
        """
        if not os.path.exists(self.dossier_images):
            return []
        
        fichiers = [
            f for f in os.listdir(self.dossier_images)
            if f.lower().endswith(config.FORMATS_IMAGE)
        ]
        return sorted(fichiers)
    
    def process_images(self, prompt: str = config.PROMPT) -> list:
        """
        Traite tous les fichiers image du dossier.
        Crée les fichiers .txt associés avec les descriptions générées.
        
        Args:
            prompt (str): Prompt pour la génération IA
            
        Returns:
            list: Array of processed images with metadata
        """
        fichiers = self.get_image_files()
        total_fichiers = len(fichiers)
        
        if total_fichiers == 0:
            self.on_complete(0, "Aucune image trouvée dans le dossier")
            return []
        
        self.historique = []
        
        # Mode édition : charger les fichiers existants
        if self.mode_edition:
            return self._process_mode_edition(fichiers)
        
        # Mode génération : générer les descriptions
        return self._process_mode_generation(fichiers, prompt, total_fichiers)
    
    def _process_mode_edition(self, fichiers: list) -> list:
        """Charge les images/textes existants en mode édition."""
        self.historique = []  # Remplir en temps réel
        total = len(fichiers)
        
        for i, nom_fichier in enumerate(fichiers):
            chemin_image = os.path.join(self.dossier_images, nom_fichier)
            chemin_txt = os.path.splitext(chemin_image)[0] + ".txt"
            
            texte = ""
            if os.path.exists(chemin_txt):
                try:
                    with open(chemin_txt, "r", encoding="utf-8") as f:
                        texte = f.read()
                except Exception:
                    texte = ""
            
            # Ajouter à self.historique EN TEMPS RÉEL
            item = {
                "image": chemin_image,
                "texte": texte,
                "metadata": {}
            }
            self.historique.append(item)
            
            # Appeler le callback APRÈS avoir ajouté l'image, en passant l'item
            self.on_progress(i + 1, total, nom_fichier, item)
        
        self.on_complete(total, "✅ Mode édition : fichiers chargés")
        return self.historique
    
    def _process_mode_generation(self, fichiers: list, prompt: str, total: int) -> list:
        """Génère les descriptions via Ollama."""
        self.historique = []  # Remplir en temps réel
        
        for i, nom_fichier in enumerate(tqdm(fichiers, desc="Génération", unit="img")):
            chemin_image = os.path.join(self.dossier_images, nom_fichier)
            chemin_txt = os.path.splitext(chemin_image)[0] + ".txt"
            
            # Si le fichier .txt existe déjà, le charger
            if os.path.exists(chemin_txt):
                try:
                    with open(chemin_txt, "r", encoding="utf-8") as f:
                        ancien_texte = f.read()
                    item = {
                        "image": chemin_image,
                        "texte": ancien_texte,
                        "metadata": {"source": "existing"}
                    }
                    self.historique.append(item)
                    # Appeler le callback APRÈS avoir ajouté l'image, en passant l'item
                    self.on_progress(i + 1, total, nom_fichier, item)
                    continue
                except Exception:
                    pass
            
            # Générer via Ollama
            try:
                image_b64 = encode_image_to_base64(chemin_image)
                description, metadata = self.ollama_client.generate_description(
                    image_b64, prompt
                )
                
                # Sauvegarder le fichier .txt
                with open(chemin_txt, "w", encoding="utf-8") as f:
                    f.write(description)
                
                # Ajouter à self.historique EN TEMPS RÉEL
                item = {
                    "image": chemin_image,
                    "texte": description,
                    "metadata": metadata
                }
                self.historique.append(item)
                
                # Log diagnostique
                self._log_generation_stats(nom_fichier, metadata)
                
            except Exception as e:
                tqdm.write(f"❌ Erreur avec {nom_fichier}: {e}")
                item = {
                    "image": chemin_image,
                    "texte": "",
                    "metadata": {"error": str(e)}
                }
                self.historique.append(item)
            
            # Appeler le callback APRÈS avoir ajouté l'image, en passant l'item
            self.on_progress(i + 1, total, nom_fichier, item)
        
        self.on_complete(total, f"✅ Terminé ! {total} images traitées.")
        return self.historique
    
    @staticmethod
    def _log_generation_stats(filename: str, metadata: Dict):
        """Affiche les statistiques de génération."""
        print(f"\n📊 [DEBUG] {filename}:")
        print(f"   Temps IA    : {metadata.get('duree', 0)} secondes")
        p_tokens = metadata.get('prompt_tokens', 0)
        c_tokens = metadata.get('completion_tokens', 0)
        print(f"   Tokens      : {p_tokens + c_tokens} / {config.TAILLE_CONTEXTE} (Prompt:{p_tokens} + Rép:{c_tokens})")
        print(f"   Vitesse     : {metadata.get('tokens_per_sec', 0)} tokens/sec")
    
    def cleanup(self):
        """Ferme les ressources."""
        if self.ollama_client:
            self.ollama_client.close()
