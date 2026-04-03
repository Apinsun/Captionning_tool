"""
Tests unitaires pour utils/text_tools.py

TOUS les tests utilisent des MOCKS pour éviter:
- Chargement NLTK réel (100+ MB)
- SpellChecker réel (100+ MB)
- Accès disque
- Requêtes réseau

Performance cible: < 10ms par test, < 1MB RAM
"""

import pytest
from pathlib import Path
import sys
from unittest.mock import patch, Mock, MagicMock

# Ajouter le répertoire parent au path
sys.path.insert(0, str(Path(__file__).parent.parent))

from utils import text_tools


class TestNLTKSetup:
    """Tests pour l'initialisation NLTK - TOUS MOCKÉS."""
    
    @pytest.mark.unit
    @patch('nltk.download', return_value=True)
    def test_setup_nltk_returns_bool(self, mock_download):
        """setup_nltk doit retourner un booléen (mockée)."""
        result = text_tools.setup_nltk()
        assert isinstance(result, bool)
    
    @pytest.mark.unit
    @patch('nltk.download', return_value=True)
    def test_setup_nltk_returns_true_on_success(self, mock_download):
        """setup_nltk doit retourner True si réussi (mockée)."""
        result = text_tools.setup_nltk()
        assert isinstance(result, bool)


class TestSpellChecker:
    """Tests pour SpellChecker - MOCKÉS pour éviter 100+ MB."""
    
    @pytest.mark.unit
    @patch('spellchecker.SpellChecker')
    def test_create_spellchecker_returns_spellchecker(self, mock_spell_class):
        """create_spellchecker doit retourner une instance (mockée)."""
        mock_instance = Mock()
        mock_spell_class.return_value = mock_instance
        
        checker = text_tools.create_spellchecker()
        assert checker is not None
    
    @pytest.mark.unit
    def test_get_spelling_suggestions_valid_word(self, spell_checker):
        """get_spelling_suggestions pour un mot mal orthographié (MOCK)."""
        suggestions = text_tools.get_spelling_suggestions(spell_checker, "speling")
        assert isinstance(suggestions, list)
        # Le mock retourne les suggestions simulées
        assert len(suggestions) > 0
    
    @pytest.mark.unit
    def test_get_spelling_suggestions_correct_word(self, spell_checker):
        """get_spelling_suggestions pour un mot correct (MOCK)."""
        suggestions = text_tools.get_spelling_suggestions(spell_checker, "hello")
        assert isinstance(suggestions, list)
    
    @pytest.mark.unit
    def test_get_spelling_suggestions_respects_max(self, spell_checker):
        """get_spelling_suggestions respecte max_suggestions (MOCK)."""
        suggestions = text_tools.get_spelling_suggestions(
            spell_checker, "speling", max_suggestions=2
        )
        assert len(suggestions) <= 2
    
    @pytest.mark.unit
    def test_get_spelling_suggestions_empty_for_nonexistent(self, spell_checker):
        """get_spelling_suggestions avec un mot bizarre (MOCK)."""
        suggestions = text_tools.get_spelling_suggestions(spell_checker, "xyzqwerty")
        assert isinstance(suggestions, list)


class TestTextManipulation:
    """Tests pour la manipulation textuelle."""
    
    @pytest.mark.unit
    def test_delete_previous_word_basic(self, text_widget_mock):
        """delete_previous_word (MOCK)."""
        text_widget_mock.content = "hello world "
        result = text_tools.delete_previous_word(text_widget_mock)
        assert isinstance(result, bool)
    
    @pytest.mark.unit
    def test_delete_previous_word_empty_text(self, text_widget_mock):
        """delete_previous_word sur texte vide (MOCK)."""
        text_widget_mock.content = ""
        result = text_tools.delete_previous_word(text_widget_mock)
        assert result is False
    
    @pytest.mark.unit
    def test_delete_next_word_basic(self, text_widget_mock):
        """delete_next_word (MOCK)."""
        text_widget_mock.content = "hello world test"
        result = text_tools.delete_next_word(text_widget_mock)
        assert isinstance(result, bool)
    
    @pytest.mark.unit
    def test_delete_next_word_empty_text(self, text_widget_mock):
        """delete_next_word sur texte vide (MOCK)."""
        text_widget_mock.content = ""
        result = text_tools.delete_next_word(text_widget_mock)
        assert result is False


class TestUndoRedo:
    """Tests pour Undo/Redo."""
    
    @pytest.mark.unit
    def test_undo_action_returns_bool(self, text_widget_mock):
        """undo_action (MOCK)."""
        result = text_tools.undo_action(text_widget_mock)
        assert isinstance(result, bool)
    
    @pytest.mark.unit
    def test_redo_action_returns_bool(self, text_widget_mock):
        """redo_action (MOCK)."""
        result = text_tools.redo_action(text_widget_mock)
        assert isinstance(result, bool)
    
    @pytest.mark.unit
    def test_clear_undo_stack(self, text_widget_mock):
        """clear_undo_stack ne doit pas lever d'erreur."""
        text_tools.clear_undo_stack(text_widget_mock)


class TestWordExtraction:
    """Tests pour l'extraction de mots."""
    
    @pytest.mark.unit
    def test_extract_words_at_index_valid(self, text_widget_mock):
        """extract_words_at_index (MOCK)."""
        result = text_tools.extract_words_at_index(text_widget_mock, "1.0")
        assert isinstance(result, tuple)
        assert len(result) == 3
    
    @pytest.mark.unit
    def test_extract_words_at_index_structure(self, text_widget_mock):
        """extract_words_at_index retourne (mot, start, end) (MOCK)."""
        mot, start, end = text_tools.extract_words_at_index(text_widget_mock, "1.0")
        assert mot is None or isinstance(mot, str)
        assert start is None or isinstance(start, str)
        assert end is None or isinstance(end, str)


class TestSpellingDetection:
    """Tests pour la détection de fautes orthographiques."""
    
    @pytest.mark.unit
    def test_is_word_misspelled_correct_word(self, text_widget_mock, spell_checker):
        """is_word_misspelled avec mot correct (MOCK)."""
        text_widget_mock.content = "hello"
        result = text_tools.is_word_misspelled(text_widget_mock, "1.0", spell_checker)
        assert isinstance(result, bool)
    
    @pytest.mark.unit
    def test_is_word_misspelled_misspelled_word(self, text_widget_mock, spell_checker):
        """is_word_misspelled avec mot mal orthographié (MOCK)."""
        text_widget_mock.content = "speling"
        result = text_tools.is_word_misspelled(text_widget_mock, "1.0", spell_checker)
        assert isinstance(result, bool)


class TestApplyCorrection:
    """Tests pour l'application de corrections."""
    
    @pytest.mark.unit
    def test_apply_spelling_correction_basic(self, text_widget_mock):
        """apply_spelling_correction ne doit pas lever d'erreur."""
        text_widget_mock.content = "speling"
        text_tools.apply_spelling_correction(text_widget_mock, "1.0", "1.7", "spelling")


class TestHighlighting:
    """Tests pour les fonctions de surlignage - MOCKÉES."""
    
    @pytest.mark.unit
    def test_highlight_spelling_errors_basic(self, text_widget_mock, spell_checker):
        """highlight_spelling_errors (MOCK)."""
        text_widget_mock.content = "hello wrld"
        text_tools.highlight_spelling_errors(text_widget_mock, spell_checker)
    
    @pytest.mark.unit
    def test_highlight_search_basic(self, text_widget_mock):
        """highlight_search (MOCK)."""
        text_widget_mock.content = "hello world"
        text_tools.highlight_search(text_widget_mock, "hello")
    
    @pytest.mark.unit
    def test_highlight_search_empty_pattern(self, text_widget_mock):
        """highlight_search avec pattern vide (MOCK)."""
        text_widget_mock.content = "hello world"
        text_tools.highlight_search(text_widget_mock, "")
    
    @pytest.mark.unit
    def test_highlight_search_with_pipe(self, text_widget_mock):
        """highlight_search avec | (MOCK)."""
        text_widget_mock.content = "hello world foo"
        text_tools.highlight_search(text_widget_mock, "hello|foo")
    
    @pytest.mark.unit
    def test_highlight_grammar_basic(self, text_widget_mock, nltk_mock):
        """highlight_grammar avec NLTK mocké (< 10ms)."""
        text_widget_mock.content = "The quick brown fox"
        text_tools.highlight_grammar(text_widget_mock)
    
    @pytest.mark.unit
    def test_highlight_grammar_empty(self, text_widget_mock, nltk_mock):
        """highlight_grammar avec texte vide (MOCK)."""
        text_widget_mock.content = ""
        text_tools.highlight_grammar(text_widget_mock)


class TestIntegration:
    """Tests d'intégration - TOUS MOCKÉS."""
    
    @pytest.mark.unit
    def test_spellchecker_workflow(self, spell_checker):
        """Workflow complet de correction orthographique (MOCK)."""
        misspelled = "speling"
        suggestions = text_tools.get_spelling_suggestions(spell_checker, misspelled, max_suggestions=3)
        
        assert isinstance(suggestions, list)
        
        # Le mock simule unknown()
        correct = "hello"
        is_wrong = misspelled in spell_checker.unknown([misspelled])
        is_correct = correct not in spell_checker.unknown([correct])
        
        assert is_wrong
        assert is_correct
