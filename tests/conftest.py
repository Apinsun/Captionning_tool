"""
Configuration pytest et fixtures partagées.

IMPORTANT: Tous les mocks sont en mémoire pour UNE CONSOMMATION MINIMALE.
- Pas de vraies images: générées en RAM avec PIL.Image.new()
- Pas de SpellChecker réel: mocké
- Pas de requêtes HTTP: patché avec unittest.mock.patch
- Pas de NLTK chargé: mocké

Résultats:
- Temps par test: < 10ms
- RAM par test: < 1MB
"""

import pytest
import tempfile
import os
from pathlib import Path
from PIL import Image
import io
from unittest.mock import patch, MagicMock, Mock
import sys

# Ajouter le répertoire parent au path pour les imports
sys.path.insert(0, str(Path(__file__).parent.parent))

import config


@pytest.fixture(scope="function")
def temp_dir():
    """Crée un dossier temporaire pour les tests (minimal, scope=function)."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield tmpdir


@pytest.fixture(scope="function")
def sample_image_bytes():
    """Crée une image EN MÉMOIRE (10x10, minuscule) - PAS sur disque."""
    img = Image.new('RGB', (10, 10), color=(73, 109, 137))
    img_bytes = io.BytesIO()
    img.save(img_bytes, format='PNG')
    img_bytes.seek(0)
    return img_bytes.getvalue()


@pytest.fixture(scope="function")
def sample_image_path(temp_dir, sample_image_bytes):
    """Crée une image réelle SEULEMENT si le test en a VRAIMENT besoin."""
    image_path = os.path.join(temp_dir, "test_image.png")
    with open(image_path, "wb") as f:
        f.write(sample_image_bytes)
    yield image_path


@pytest.fixture(scope="function")
def large_image_bytes():
    """Image plus grande EN MÉMOIRE (100x100) - PAS 2000x2000!"""
    img = Image.new('RGB', (100, 100), color=(255, 0, 0))
    img_bytes = io.BytesIO()
    img.save(img_bytes, format='PNG')
    img_bytes.seek(0)
    return img_bytes.getvalue()


@pytest.fixture(scope="function")
def large_image_path(temp_dir, large_image_bytes):
    """Image sur disque SEULEMENT si nécessaire."""
    image_path = os.path.join(temp_dir, "large_image.png")
    with open(image_path, "wb") as f:
        f.write(large_image_bytes)
    yield image_path


@pytest.fixture(scope="function")
def png_with_alpha_bytes():
    """Image RGBA EN MÉMOIRE (10x10) - minuscule."""
    img = Image.new('RGBA', (10, 10), color=(255, 0, 0, 128))
    img_bytes = io.BytesIO()
    img.save(img_bytes, format='PNG')
    img_bytes.seek(0)
    return img_bytes.getvalue()


@pytest.fixture(scope="function")
def png_with_alpha_path(temp_dir, png_with_alpha_bytes):
    """Image RGBA sur disque si nécessaire."""
    image_path = os.path.join(temp_dir, "alpha_image.png")
    with open(image_path, "wb") as f:
        f.write(png_with_alpha_bytes)
    yield image_path


@pytest.fixture(scope="function")
def spell_checker():
    """
    Mock SpellChecker - retourne l'instance mockée du patch global.
    Le patch global prevent_nltk_downloads s'assure qu'aucune vrai SpellChecker ne se charge.
    """
    mock_checker = Mock()
    
    # Simuler les mots corrects/incorrects
    misspelled_words = {'speling', 'wrld', 'xyzqwerty', 'qwerty'}
    corrections_dict = {
        'speling': {'spelling', 'spieling'},
        'wrld': {'world', 'weld'},
    }
    
    # unknown() retourne les mots mal orthographiés
    def mock_unknown(words):
        return [w for w in words if w.lower() in misspelled_words]
    
    # get_corrections() retourne les suggestions
    def mock_get_corrections(word):
        return list(corrections_dict.get(word, []))
    
    # candidates() retourne set de suggestions pour un mot
    def mock_candidates(word):
        if word.lower() in misspelled_words:
            return corrections_dict.get(word, set())
        return set()
    
    mock_checker.unknown = mock_unknown
    mock_checker.get_corrections = mock_get_corrections
    mock_checker.candidates = mock_candidates
    
    return mock_checker


@pytest.fixture(scope="function")
def text_widget_mock():
    """Mock d'un widget Text Tkinter pour les tests sans UI (ultra-léger)."""
    class MockTextWidget:
        def __init__(self):
            self.content = ""
            self.tags = {}
        
        def get(self, start, end=None):
            return self.content
        
        def insert(self, index, text):
            self.content += text
        
        def delete(self, start, end):
            pass
        
        def tag_add(self, tag, start, end):
            if tag not in self.tags:
                self.tags[tag] = []
            self.tags[tag].append((start, end))
        
        def tag_remove(self, tag, start, end):
            if tag in self.tags:
                self.tags[tag] = []
        
        def search(self, pattern, start=None, stopindex=None, nocase=False, regexp=False, count=None):
            """Simule la recherche Tkinter - retourne la pos ou "" si pas trouvé."""
            if not pattern or pattern.lower() not in self.content.lower():
                return ""
            
            # Convertir start en position numérique (ex: "1.0" -> 0, "1.4+2c" -> 6)
            start_pos = 0
            if start:
                try:
                    # Format "line.column" ou "line.column+Xc"
                    parts = start.split('.')
                    if len(parts) >= 2:
                        col_part = parts[1]  # "0" ou "4+2c"
                        if '+' in col_part:
                            # "4+2c" → int("4") + int("2") = 6
                            col, offset = col_part.split('+')
                            offset_num = int(offset.rstrip('c'))
                            start_pos = int(col) + offset_num
                        else:
                            start_pos = int(col_part)
                except:
                    pass
            
            # Chercher après start_pos
            search_from = max(0, start_pos)
            idx = self.content.lower().find(pattern.lower(), search_from)
            
            if idx >= 0:
                # Retourner format Tkinter "1.column"
                return f"1.{idx}"
            return ""
        
        def edit_undo(self):
            pass
        
        def edit_redo(self):
            pass
        
        def edit_reset(self):
            pass
        
        def index(self, idx):
            return idx
        
        def compare(self, idx1, op, idx2):
            return True
    
    return MockTextWidget()


@pytest.fixture(scope="function")
def mock_ollama_response():
    """Mock d'une réponse Ollama - données synthétiques."""
    return {
        "response": "This is a test description.",
        "model": "qwen3-vl",
        "prompt_eval_count": 100,
        "eval_count": 50,
        "total_duration": 2500000000,
        "load_duration": 500000000,
        "prompt_eval_duration": 1000000000,
        "eval_duration": 1000000000,
    }


@pytest.fixture(scope="function")
def config_backup():
    """Sauvegarde et restaure la configuration."""
    backup = {
        'MODELE_OLLAMA': config.MODELE_OLLAMA,
        'URL_OLLAMA': config.URL_OLLAMA,
        'PROMPT': config.PROMPT,
        'MAX_PIXELS': config.MAX_PIXELS,
    }
    
    yield
    
    # Restaurer
    config.MODELE_OLLAMA = backup['MODELE_OLLAMA']
    config.URL_OLLAMA = backup['URL_OLLAMA']
    config.PROMPT = backup['PROMPT']
    config.MAX_PIXELS = backup['MAX_PIXELS']


@pytest.fixture(scope="function")
def nltk_mock():
    """Mock NLTK pour tests ultra-rapides."""
    def mock_word_tokenize(text):
        return text.split()
    
    def mock_pos_tag(tokens):
        tags = []
        for i, word in enumerate(tokens):
            tag = 'NN' if i % 2 == 0 else 'JJ'
            tags.append((word, tag))
        return tags
    
    with patch('nltk.word_tokenize', side_effect=mock_word_tokenize), \
         patch('nltk.pos_tag', side_effect=mock_pos_tag), \
         patch('nltk.download', return_value=True):
        yield


@pytest.fixture(autouse=True)
def patch_requests_globally():
    """
    PATCH GLOBAL: Empêcher TOUTE requête HTTP réelle dans les tests.
    Pache à la fois requests.get/post (fonctions) ET requests.Session.get/post (méthodes).
    
    IMPORTANT: OllamaClient utilise requests.Session(), donc on doit patcher les méthodes
    de session, pas juste les fonctions racine.
    """
    with patch('requests.get') as mock_get, \
         patch('requests.post') as mock_post, \
         patch('requests.Session.get') as mock_session_get, \
         patch('requests.Session.post') as mock_session_post:
        
        # Défaut: répondre avec succès, avec raise_for_status configurée
        def create_mock_response():
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.raise_for_status = Mock(return_value=None)  # Ne lève pas
            mock_response.json.return_value = {"models": []}
            return mock_response
        
        mock_get.return_value = create_mock_response()
        mock_post.return_value = create_mock_response()
        mock_session_get.return_value = create_mock_response()
        mock_session_post.return_value = create_mock_response()
        
        yield {"get": mock_get, "post": mock_post}


@pytest.fixture(autouse=True)
def prevent_nltk_downloads():
    """
    PATCH GLOBAL: Bloquer TOUT download NLTK pour éviter l'accès réseau.
    Utilisé automatiquement pour tous les tests.
    
    SpellChecker est déjà patché au niveau du module (voir top de conftest.py)
    """
    # Créer des mocks SpellChecker avec cleanup approprié
    def mock_spell_factory():
        mock_instance = Mock()
        misspelled = {'speling', 'wrld', 'xyzqwerty', 'qwerty'}
        corrections_dict = {
            'speling': {'spelling', 'spieling'},
            'wrld': {'world', 'weld'},
        }
        mock_instance.unknown = lambda words: [w for w in words if w.lower() in misspelled]
        mock_instance.get_corrections = lambda word: list(corrections_dict.get(word, []))
        mock_instance.candidates = lambda word: corrections_dict.get(word, set()) if word.lower() in misspelled else set()
        return mock_instance
    
    # Mock pour tk.IntVar() - utilisé par highlight_search
    def mock_intvar(*args, **kwargs):
        mock_var = Mock()
        mock_var.get.return_value = 0
        return mock_var
    
    with patch('nltk.download', return_value=True), \
         patch('nltk.data.find', return_value=True), \
         patch('spellchecker.SpellChecker', side_effect=mock_spell_factory), \
         patch('tkinter.IntVar', side_effect=mock_intvar):
        yield


# Configuration de pytest
def pytest_configure(config):
    """Enregistre les markers personnalisés."""
    config.addinivalue_line(
        "markers", "unit: tests unitaires ultra-rapides (< 10ms, < 1MB RAM)"
    )
    config.addinivalue_line(
        "markers", "slow: tests qui chargent des données (à éviter)"
    )
    config.addinivalue_line(
        "markers", "integration: tests d'intégration (nécessitent Ollama réel)"
    )
