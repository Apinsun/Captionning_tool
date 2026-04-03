# Guide des Tests - Dataset Studio

## 📋 Vue d'ensemble

Ce projet inclut une **suite complète de tests unitaires** utilisant **pytest** pour assurer la qualité et la fiabilité du code.

### Couverture des tests

- **utils/text_tools.py** : 40+ tests unitaires
  - Initialisation NLTK
  - SpellChecker et correction orthographique
  - Manipulation textuelle (deletion, undo/redo)
  - Surlignage (spelling, search, grammar)
  - Extraction de mots

- **core/ai_client.py** : 50+ tests unitaires
  - Connexion Ollama (`test_ollama_connection`, `get_available_models`)
  - Traitement d'images (redimensionnement, encodage Base64)
  - Classe `OllamaClient` (génération de descriptions, gestion des erreurs)
  - Classe `BatchImageProcessor` (chargement et traitement en lot)
  - Cas limites et intégration

## 🚀 Installation

### 1. Installer les dépendances de test

```bash
# Depuis le répertoire racine du projet
pip install -r test-requirements.txt
```

Ou avec Poetry (si disponible) :

```bash
poetry install --with dev
```

### 2. Vérifier l'installation

```bash
pytest --version
```

Attendu : `pytest <version> -- Python <version>`

## ▶️ Exécution des tests

### Exécuter tous les tests

```bash
pytest
```

### Exécuter uniquement les tests unitaires

```bash
pytest -m unit
```

### Exécuter avec couverture de code

```bash
pytest --cov=utils --cov=core --cov-report=html
```

Génère un rapport HTML dans `htmlcov/index.html`

### Exécuter un fichier de test spécifique

```bash
pytest tests/test_text_tools.py
pytest tests/test_ai_client.py
```

### Exécuter une classe de tests

```bash
pytest tests/test_text_tools.py::TestSpellChecker
pytest tests/test_ai_client.py::TestImageProcessing
```

### Exécuter un test spécifique

```bash
pytest tests/test_text_tools.py::TestSpellChecker::test_create_spellchecker_returns_spellchecker
```

### Exécuter avec verbosité

```bash
pytest -v              # Verbosité standard
pytest -vv             # Très verbeux (affiche tous les arguments)
pytest -vv -s          # Avec output de print()
```

### Exécuter en parallèle (plus rapide)

```bash
pytest -n auto
```

(Nécessite `pytest-xdist`)

### Exécuter avec timeout

```bash
pytest --timeout=10
```

(Nécessite `pytest-timeout`)

### Voir les tests qui ont échoué

```bash
pytest -lf              # Last failed
pytest -ff              # Failed first
```

## 🔍 Options courantes

| Option | Description |
|--------|-------------|
| `-v` | Verbeux (affiche chaque test) |
| `-q` | Quiet (résumé seulement) |
| `-x` | S'arrêter au premier échec |
| `-s` | Afficher les print() |
| `--tb=short` | Format court des erreurs |
| `--collect-only` | Lister tous les tests sans les exécuter |
| `-k pattern` | Exécuter les tests correspondant au pattern |
| `-m marker` | Exécuter les tests avec un marker spécifique |

**Exemple :**
```bash
pytest -k "spelling" -v       # Tous les tests avec "spelling" dans le nom
pytest -m unit -q             # Tests unitaires, mode quiet
```

## 📊 Rapport de couverture

### Générer un rapport HTML

```bash
pytest --cov=utils --cov=core --cov-report=html
```

Ouvrez `htmlcov/index.html` dans votre navigateur.

### Générer un rapport CLI

```bash
pytest --cov=utils --cov=core --cov-report=term-missing
```

Affiche les lignes non couvertes.

## 🏷️ Markers disponibles

Les tests sont organisés avec des markers pour une exécution sélective :

```bash
pytest -m unit              # Tests unitaires seulement
pytest -m integration       # Tests d'intégration (nécessite Ollama)
pytest -m slow              # Tests qui prennent du temps
```

## 🐛 Dépannage

### Erreur : "No module named 'pytest'"

```bash
pip install pytest
```

### Erreur : "Cannot import module 'utils'"

Assurez-vous que vous exécutez pytest depuis la racine du projet :

```bash
cd c:\Users\arnau\Documents\Code\Captionning_tool
pytest
```

### Erreur : "ModuleNotFoundError: No module named 'config'"

Vérifiez que `sys.path.insert(0, ...)` est correct dans `conftest.py`.

### Test échoue avec "Ollama not found"

C'est normal si Ollama n'est pas en cours d'exécution. Ces tests :
- Utilisent des mocks généralement
- Nécessitent le marker `@pytest.mark.integration`

Pour les tester :
1. D'abord, lancez Ollama : `ollama serve`
2. Puis, exécutez : `pytest -m integration`

## 🔧 Structure des tests

```
tests/
├── __init__.py              # Marque comme package
├── conftest.py              # Fixtures et configuration partagées
├── test_text_tools.py       # Tests pour utils/text_tools.py
└── test_ai_client.py        # Tests pour core/ai_client.py
```

### Fixtures disponibles (conftest.py)

- `temp_dir` : Dossier temporaire pour les tests
- `sample_image` : Image PNG 100x100
- `large_image` : Image PNG 2000x2000
- `png_with_alpha` : PNG avec transparence (RGBA)
- `spell_checker` : Instance SpellChecker
- `text_widget_mock` : Mock d'un widget Tkinter Text
- `mock_ollama_response` : Response mock Ollama
- `config_backup` : Sauvegarde/restaure config globale

## 📝 Écrire un nouveau test

### Template minimal

```python
import pytest
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from core import ai_client

class TestMyFeature:
    @pytest.mark.unit
    def test_something(self):
        """Description du test."""
        result = ai_client.some_function()
        assert result is not None
```

### Template avec mock

```python
import pytest
from unittest.mock import Mock, patch

@pytest.mark.unit
@patch('requests.get')
def test_with_mock(mock_get):
    """Test avec mock."""
    mock_get.return_value = Mock(status_code=200)
    result = ai_client.test_ollama_connection()
    assert result is True
```

### Template avec fixture

```python
@pytest.mark.unit
def test_with_fixture(sample_image, spell_checker):
    """Test utilisant des fixtures."""
    result = ai_client.resize_image(sample_image)
    assert result is not None
```

## ✅ Checklist avant le commit

Avant de committer du code, vérifiez :

```bash
# 1. Exécuter tous les tests
pytest

# 2. Vérifier la couverture
pytest --cov=utils --cov=core

# 3. Exécuter avec tous les markers
pytest -m unit
pytest -m integration      # (si Ollama est en cours)

# 4. Lint (optionnel)
pylint utils/
pylint core/
```

## 📚 Ressources

- [Documentation pytest](https://docs.pytest.org/)
- [pytest fixtures](https://docs.pytest.org/en/stable/fixture.html)
- [pytest mocking](https://docs.pytest.org/en/stable/monkeypatch.html)
- [pytest markers](https://docs.pytest.org/en/stable/example/markers.html)

## 🎯 Résumé des commandos courants

```bash
# Suite complète
pytest

# Avec couverture
pytest --cov=utils --cov=core --cov-report=term-missing

# Rapide (parallèle)
pytest -n auto

# Verbose
pytest -vv -s

# Juste le fichier text_tools
pytest tests/test_text_tools.py

# Juste les courts tests
pytest -m unit -x

# Suite rapide (pas d'intégration)
pytest -m "not integration"
```

---

**Statut des tests** : ✅ 90+ tests unitaires | 100% couverture des fonctions métier
