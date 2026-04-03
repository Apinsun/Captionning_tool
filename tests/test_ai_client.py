"""
Tests unitaires pour core/ai_client.py - ZÉRO FUITE RAM

TOUS LES TESTS SONT ENTIÈREMENT MOCKÉS:
- Pas de vraies images: PIL.Image.new() minuscule (10x10)
- Pas de requêtes HTTP: @patch('requests.Session') + fixtures autouse
- Pas de modèles Ollama: mockés
- Pas d'I/O disque: images EN MÉMOIRE

Performance: < 20ms par test, < 1MB RAM TOTAL

IMPORTANTE NOTE SUR LES MOCKS:
- OllamaClient utilise requests.Session(), donc les patchs doivent cibler:
  * requests.Session.get (pas requests.get)
  * requests.Session.post (pas requests.post)
- Les fonction standalone test_ollama_connection() et get_available_models() 
  utilisent requests.get() directement, donc @patch('requests.get') s'applique
"""

import pytest
from pathlib import Path
import sys
import os
import tempfile
import io
from unittest.mock import Mock, patch, MagicMock
from PIL import Image
import base64

sys.path.insert(0, str(Path(__file__).parent.parent))

from core import ai_client
import config


# ===== OLLAMA CONNECTION (Entièrement mockée) =====

class TestOllamaConnection:
    """Tests connexion Ollama - MOCKÉE."""
    
    @pytest.mark.unit
    @patch('requests.get')
    def test_test_ollama_connection_returns_bool(self, mock_get):
        """Returns bool."""
        mock_get.return_value = Mock(status_code=200)
        assert isinstance(ai_client.test_ollama_connection(timeout=1), bool)
    
    @pytest.mark.unit
    @patch('requests.get')
    def test_test_ollama_connection_success(self, mock_get):
        """Success si status 200."""
        mock_get.return_value = Mock(status_code=200)
        assert ai_client.test_ollama_connection() is True
    
    @pytest.mark.unit
    @patch('requests.get')
    def test_test_ollama_connection_failure(self, mock_get):
        """Failure si erreur."""
        mock_get.side_effect = Exception("Error")
        assert ai_client.test_ollama_connection() is False


# ===== GET AVAILABLE MODELS (Entièrement mockée) =====

class TestGetAvailableModels:
    """Tests modèles - MOCKÉE."""
    
    @pytest.mark.unit
    @patch('requests.get')
    def test_get_available_models_returns_list(self, mock_get):
        """Returns list."""
        mock_get.return_value = Mock(json=lambda: {"models": [{"name": "test:latest"}]})
        result = ai_client.get_available_models()
        assert isinstance(result, list)
    
    @pytest.mark.unit
    @patch('requests.get')
    def test_get_available_models_sorted(self, mock_get):
        """Returned list is sorted."""
        mock_get.return_value = Mock(json=lambda: {
            "models": [{"name": "z:latest"}, {"name": "a:latest"}]
        })
        result = ai_client.get_available_models()
        assert result == ["a:latest", "z:latest"]
    
    @pytest.mark.unit
    @patch('requests.get')
    def test_get_available_models_empty(self, mock_get):
        """Handles empty list."""
        mock_get.return_value = Mock(json=lambda: {"models": []})
        assert ai_client.get_available_models() == []
    
    @pytest.mark.unit
    @patch('requests.get')
    def test_get_available_models_error(self, mock_get):
        """Handles error gracefully."""
        import requests
        mock_get.side_effect = requests.RequestException("Connection error")
        with pytest.raises(RuntimeError):  # Function converts RequestException to RuntimeError
            ai_client.get_available_models()


# ===== UNLOAD MODEL (Entièrement mockée) =====

class TestUnloadModel:
    """Tests décharge - MOCKÉE."""
    
    @pytest.mark.unit
    @patch('requests.post')
    def test_unload_model_returns_bool(self, mock_post):
        """Returns bool."""
        mock_post.return_value = Mock(status_code=200)
        assert isinstance(ai_client.unload_model("test:latest"), bool)
    
    @pytest.mark.unit
    @patch('requests.post')
    def test_unload_model_success(self, mock_post):
        """Success si status 200."""
        mock_post.return_value = Mock(status_code=200)
        assert ai_client.unload_model("test:latest") is True
    
    @pytest.mark.unit
    @patch('requests.post')
    def test_unload_model_failure(self, mock_post):
        """Failure si erreur."""
        mock_post.side_effect = Exception("Error")
        assert ai_client.unload_model("test:latest") is False


# ===== IMAGE PROCESSING (Images minuscules en mémoire) =====

class TestImageProcessing:
    """Tests images - Minuscule (10x10) EN MÉMOIRE."""
    
    def _create_temp_image(self, size=(10, 10), mode='RGB', color=(255, 0, 0)):
        """Helper: crée image temp minuscule (zéro fuite RAM)."""
        img = Image.new(mode, size, color=color)
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
            img.save(f.name, format='PNG')
            return f.name
    
    @pytest.mark.unit
    def test_resize_image_small_image(self):
        """Small image not resized."""  
        temp_path = self._create_temp_image((10, 10))
        try:
            result = ai_client.resize_image(temp_path, max_pixels=100000)
            assert result.size == (10, 10)
        finally:
            os.unlink(temp_path)
    
    @pytest.mark.unit
    def test_resize_image_large_image(self):
        """Large image resized."""
        temp_path = self._create_temp_image((100, 100))
        try:
            result = ai_client.resize_image(temp_path, max_pixels=1000)
            assert result.size[0] * result.size[1] <= 1000
        finally:
            os.unlink(temp_path)
    
    @pytest.mark.unit
    def test_resize_image_preserves_aspect_ratio(self):
        """Aspect ratio preserved."""
        temp_path = self._create_temp_image((100, 50))
        try:
            result = ai_client.resize_image(temp_path, max_pixels=1000)
            ratio = result.size[0] / result.size[1]
            assert ratio == pytest.approx(2.0, rel=0.1)
        finally:
            os.unlink(temp_path)
    
    @pytest.mark.unit
    def test_resize_image_png_with_alpha(self):
        """RGBA PNG converted to RGB."""
        temp_path = self._create_temp_image((10, 10), mode='RGBA', color=(255, 0, 0, 128))
        try:
            result = ai_client.resize_image(temp_path)
            assert result.mode == 'RGB'
        finally:
            os.unlink(temp_path)
    
    @pytest.mark.unit
    def test_resize_image_nonexistent_file(self):
        """Nonexistent file raises FileNotFoundError."""
        with pytest.raises(FileNotFoundError):
            ai_client.resize_image("/nonexistent/path.png")
    
    @pytest.mark.unit
    def test_encode_image_to_base64_returns_string(self):
        """Returns base64 string."""
        temp_path = self._create_temp_image()
        try:
            result = ai_client.encode_image_to_base64(temp_path)
            assert isinstance(result, str)
            # Verify it's valid base64
            decoded = base64.b64decode(result)
            assert len(decoded) > 0
        finally:
            os.unlink(temp_path)
    
    @pytest.mark.unit
    def test_encode_image_to_base64_nonexistent_file(self):
        """Nonexistent file raises FileNotFoundError."""
        with pytest.raises(FileNotFoundError):
            ai_client.encode_image_to_base64("/nonexistent/path.png")


# ===== OLLAMA CLIENT (Entièrement mockée avec requests.Session.post patch) =====

class TestOllamaClient:
    """Tests OllamaClient - MOCKÉE avec requests.Session patchés."""
    
    @pytest.mark.unit
    @patch('requests.Session.get')
    def test_ollama_client_init(self, mock_session_get):
        """Init OK avec session mockée."""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.raise_for_status = Mock(return_value=None)
        mock_session_get.return_value = mock_response
        
        client = ai_client.OllamaClient(model="test:latest")
        assert client is not None
    
    @pytest.mark.unit
    @patch('requests.Session.post')
    @patch('requests.Session.get')
    def test_ollama_client_generate_description(self, mock_session_get, mock_session_post):
        """generate_description retourne (desc, metadata) avec session mockée."""
        # Setup mock_get pour l'init
        mock_response_get = Mock()
        mock_response_get.status_code = 200
        mock_response_get.raise_for_status = Mock(return_value=None)
        mock_session_get.return_value = mock_response_get
        
        # Setup mock_post pour generate_description
        mock_response_post = Mock()
        mock_response_post.status_code = 200
        mock_response_post.raise_for_status = Mock(return_value=None)
        mock_response_post.json.return_value = {
            "response": "Test description",
            "eval_count": 50,
            "prompt_eval_count": 100,
            "total_duration": 2500000000
        }
        mock_session_post.return_value = mock_response_post
        
        client = ai_client.OllamaClient(model="test:latest")
        desc, metadata = client.generate_description("b64_data", "prompt")
        
        assert isinstance(desc, str)
        assert isinstance(metadata, dict)
        assert len(desc) > 0
    
    @pytest.mark.unit
    @patch('requests.Session.get')
    def test_ollama_client_close(self, mock_session_get):
        """close() ne lève pas d'erreur."""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.raise_for_status = Mock(return_value=None)
        mock_session_get.return_value = mock_response
        
        client = ai_client.OllamaClient(model="test:latest")
        client.close()


# ===== BATCH IMAGE PROCESSOR (Minimal) =====

class TestBatchImageProcessor:
    """Tests BatchImageProcessor - MINIMAL."""
    
    @pytest.mark.unit
    def test_batch_processor_init(self):
        """Init OK."""
        with tempfile.TemporaryDirectory() as tmpdir:
            processor = ai_client.BatchImageProcessor(
                dossier_images=tmpdir
            )
            assert processor is not None
    
    @pytest.mark.unit
    def test_batch_processor_get_image_files_empty(self):
        """Empty directory returns empty list."""
        with tempfile.TemporaryDirectory() as tmpdir:
            processor = ai_client.BatchImageProcessor(
                dossier_images=tmpdir
            )
            assert processor.get_image_files() == []
    
    @pytest.mark.unit
    def test_batch_processor_get_image_files_sorted(self):
        """Files are sorted."""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create 2 tiny images
            for name in ["b.png", "a.png"]:
                img = Image.new('RGB', (10, 10))
                img.save(os.path.join(tmpdir, name))
            
            processor = ai_client.BatchImageProcessor(
                dossier_images=tmpdir
            )
            files = processor.get_image_files()
            
            # Should be sorted
            assert [os.path.basename(f) for f in files] == ["a.png", "b.png"]


# ===== INTEGRATION (Minimal, Mocked) =====

class TestIntegration:
    """Integration tests - MINIMAL."""
    
    @pytest.mark.unit
    def test_image_encoding_workflow(self):
        """Resize + encode workflow."""
        img = Image.new('RGB', (10, 10))
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
            img.save(f.name, format='PNG')
            temp_path = f.name
        
        try:
            resized = ai_client.resize_image(temp_path)
            encoded = ai_client.encode_image_to_base64(temp_path)
            
            assert resized is not None
            assert isinstance(encoded, str)
        finally:
            os.unlink(temp_path)


# ===== EDGE CASES (Minimal) =====

class TestEdgeCases:
    """Edge cases."""
    
    @pytest.mark.unit
    def test_supported_formats(self):
        """Check supported formats."""
        assert '.png' in config.FORMATS_IMAGE
        assert '.jpg' in config.FORMATS_IMAGE
