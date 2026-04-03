# 🧪 Tests - Dataset Studio

Ce dossier contient la suite complète de tests unitaires pour Dataset Studio.

## 📂 Structure

```
tests/
├── __init__.py           # Marque comme package Python
├── conftest.py           # Fixtures pytest + configuration
├── test_text_tools.py    # 40+ tests pour utils/text_tools.py
└── test_ai_client.py     # 50+ tests pour core/ai_client.py
```

## 🚀 Quick Start

### Installation

```bash
pip install -r ../test-requirements.txt
```

### Exécuter les tests

```bash
pytest                    # Suite complète
pytest -v                 # Verbose
pytest --cov             # Avec couverture
```

## 📊 Coverage

- **utils/text_tools.py** : 40+ tests
  - NLTK initialization
  - SpellChecker operations
  - Text manipulation
  - Undo/Redo
  - Highlighting functions

- **core/ai_client.py** : 50+ tests
  - Ollama connectivity
  - Image processing
  - Base64 encoding
  - OllamaClient class
  - BatchImageProcessor class

## 🏷️ Test Markers

```bash
pytest -m unit           # Tests unitaires
pytest -m integration    # Tests d'intégration (require Ollama)
pytest -m slow           # Tests lents
```

## 📚 Fixtures disponibles

Voir `conftest.py` pour :
- `temp_dir` : Dossier temporaire
- `sample_image` : Image 100x100
- `large_image` : Image 2000x2000
- `spell_checker` : SpellChecker instance
- `mock_ollama_response` : Mock Ollama response

## ✅ Test Classes

### test_text_tools.py

- `TestNLTKSetup` : NLTK initialization
- `TestSpellChecker` : Spelling operations
- `TestTextManipulation` : delete_previous_word, delete_next_word
- `TestUndoRedo` : Undo/Redo functionality
- `TestWordExtraction` : extract_words_at_index
- `TestSpellingDetection` : Misspelling detection
- `TestHighlighting` : Highlight functions
- `TestIntegration` : End-to-end workflows

### test_ai_client.py

- `TestOllamaConnection` : Connection testing with mocks
- `TestGetAvailableModels` : Model retrieval
- `TestImageProcessing` : Image resizing and encoding
- `TestOllamaClient` : OllamaClient class
- `TestBatchImageProcessor` : Batch processing
- `TestImageFormats` : Different image formats
- `TestIntegration` : Full workflows
- `TestEdgeCases` : Boundary conditions

## 🔍 Examples

### Run a specific test class

```bash
pytest tests/test_text_tools.py::TestSpellChecker -v
```

### Run with output

```bash
pytest tests/test_ai_client.py -v -s
```

### Run and stop on first failure

```bash
pytest -x
```

### Run with timeout

```bash
pytest --timeout=10
```

### Run in parallel

```bash
pytest -n auto
```

## 📈 Coverage Report

```bash
pytest --cov=utils --cov=core --cov-report=html
```

Open `htmlcov/index.html` in your browser.

## ✨ Adding New Tests

### Template

```python
import pytest
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from module_to_test import function

class TestMyFeature:
    @pytest.mark.unit
    def test_something(self):
        """Test description."""
        result = function()
        assert result is not None
```

### With Mock

```python
from unittest.mock import patch, Mock

@pytest.mark.unit
@patch('module.function_to_mock')
def test_with_mock(mock_func):
    mock_func.return_value = "mocked value"
    # test code
```

### With Fixture

```python
def test_with_fixture(sample_image, spell_checker):
    """Uses fixtures from conftest.py"""
    result = process_image(sample_image)
    assert result is not None
```

## 🐛 Troubleshooting

### Tests can't find modules

Make sure you're in the project root:
```bash
cd /path/to/dataset-studio
pytest
```

### Mock not working

Ensure the patch path matches the import location in the module being tested.

### Timeout errors

Increase timeout:
```bash
pytest --timeout=30
```

## 📖 Further Reading

- [conftest.py](conftest.py) - Fixtures and configuration
- [test_text_tools.py](test_text_tools.py) - Text processing tests
- [test_ai_client.py](test_ai_client.py) - AI client tests
- [TESTING.md](../TESTING.md) - Complete testing guide

---

**Test Status**: ✅ 90+ tests passing | 100% coverage of business logic
