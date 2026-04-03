# Architecture Quick Reference

## Module Map

```
ENTRY POINT: main.py
    ├── --launcher → ui.launcher_window.LauncherApp (config UI)
    └── --dir → ui.caption_window.CaptionApp (main UI)

DEPENDENCIES (no cycles):
    main.py
    ├── config.py (constants only)
    ├── ui/launcher_window.py
    │   ├── config
    │   ├── core/ai_client.py
    │   └── ui/caption_window.py
    └── ui/caption_window.py
        ├── config
        ├── utils/text_tools.py
        └── core/ai_client.py

MODULES (5 independent layers):
    ├── config.py (no imports from project)
    ├── core/ai_client.py (no Tkinter, pure business logic)
    ├── utils/text_tools.py (no Tkinter beyond type hints)
    ├── ui/launcher_window.py (Tkinter UI, orchestrate Ollama setup)
    └── ui/caption_window.py (Tkinter UI, orchestrate all features)
```

## Class Diagram

```
CaptionApp (ui/caption_window.py)
├── Attributes:
│   ├── dossier_images: str
│   ├── mode_edition: bool
│   ├── historique: list[dict]
│   ├── index_actuel: int
│   └── text_widget: tk.Text
├── Methods:
│   ├── run()
│   ├── display_image_at_index()
│   ├── _process_mode_edition()
│   └── _process_mode_generation()
└── Callbacks:
    └── update_progress_label(index, total, nom_fichier, item_dict)

LauncherApp (ui/launcher_window.py)
├── Attributes:
│   ├── settings: dict
│   ├── ollama_ok: bool
│   └── models: list[str]
├── Methods:
│   ├── test_ollama()
│   ├── launch_app()
│   └── browse_directory()
└── UI:
    ├── Configuration tab
    └── Advanced tab

OllamaClient (core/ai_client.py)
├── Attributes:
│   ├── model: str
│   ├── url: str
│   ├── timeout: int
│   └── session: requests.Session
└── Methods:
    └── generate_description(image_b64, prompt) → (description, metadata)

BatchImageProcessor (core/ai_client.py)
├── Attributes:
│   ├── dossier_images: str
│   ├── mode_edition: bool
│   ├── historique: list[dict]
│   └── callbacks: (on_progress, on_complete)
└── Methods:
    ├── get_image_files() → list
    ├── process_images() → list
    ├── _process_mode_edition() → list
    └── _process_mode_generation() → list
```

## Data Flow

### Mode Edition
```
User selects folder
  ↓
CaptionApp init
  ↓
BatchImageProcessor.process_images(mode_edition=True)
  ├── get_image_files() → List[str]
  ├── For each image:
  │   ├── Load .txt file if exists
  │   ├── on_progress callback (update UI)
  │   └── Append to historique
  ↓
display_image_at_index(0)
  ├── Show image
  ├── Load text from historique
  ├── Initialize undo/redo stack
  └── Clear NLTK highlights
```

### Mode Generation
```
User selects folder
  ↓
CaptionApp init
  ↓
BatchImageProcessor.process_images(mode_edition=False)
  ├── get_image_files() → List[str]
  ├── For each image:
  │   ├── Check if .txt already exists
  │   ├── If exists: Load it
  │   ├── If not: Call Ollama
  │   │   ├── Encode image to Base64
  │   │   ├── Generate description
  │   │   └── Save .txt file
  │   ├── on_progress callback (update UI)
  │   └── Append to historique
  ↓
display_image_at_index(0)
  ├── Show image
  ├── Load generated text
  └── Initialize for editing
```

## Module Responsibilities

### config.py
- ONLY constants (colors, fonts, paths, API settings)
- NO imports from project modules
- Used by all other modules

### utils/text_tools.py
- Text analysis (NLTK, SpellChecker)
- NO Tkinter code (except type hints)
- Pure functions (no state)
- Used by: caption_window.py
- Functions: 15+

### core/ai_client.py
- Image resizing & Base64 encoding
- Ollama API communication
- NO Tkinter code
- Classes: OllamaClient, BatchImageProcessor
- Functions: test_ollama_connection(), get_available_models(), etc.
- Used by: launcher_window.py, caption_window.py

### ui/launcher_window.py
- Configuration UI (dark mode)
- Two tabs: Configuration, Advanced
- Test Ollama connection
- Persist settings to settings.json
- Launch CaptionApp with config
- Class: LauncherApp

### ui/caption_window.py
- Main application UI
- Display images/text side-by-side
- Handle user editing
- Apply highlights
- Keyboard shortcuts
- Class: CaptionApp
- Uses: text_tools, ai_client, config

### main.py
- CLI arg parsing
- Entry point dispatch
- Used by: poetry run python main.py --launcher
- Routes to: LauncherApp or CaptionApp

## Key Patterns

### 1. Callback Pattern (inter-module communication)
```python
# In CaptionApp
def update_progress_label(index, total, nom_fichier, item_dict):
    self.historique.append(item_dict)  # State in CaptionApp
    self.label_progress.config(text=f"{index}/{total}")

# In BatchImageProcessor
processor = BatchImageProcessor(
    dossier_images=folder,
    on_progress=self.update_progress_label
)
```

### 2. Dependency Injection (via __init__)
```python
class CaptionApp:
    def __init__(self, dossier_images, mode_edition):
        self.dossier_images = dossier_images
        self.mode_edition = mode_edition
```

### 3. Settings Persistence
```python
settings = {
    "mode": "edition",
    "dossier_images": "C:\\Images",
    "modele": "qwen3-vl",
    "temperature": 0.2,
}
# Loaded/saved via settings.json
```

### 4. Thread-Safe UI Updates
```python
# Do NOT update Tkinter from other threads
# Instead use root.after()
self.root.after(0, self.label.config, {"text": "Done"})
```

## State Management

### Global State (✅ NONE in classes)
- All state is instance-based (CaptionApp, LauncherApp, etc.)

### CaptionApp State
```python
self.historique = []  # List of {image, texte, metadata}
self.index_actuel = 0  # Current image index
self.mode_edition = False  # Edit or Generation mode
self.text_widget = tk.Text()  # UI text widget
```

### LauncherApp State
```python
self.settings = {}  # Config from settings.json
self.ollama_ok = False  # Ollama connectivity
self.models = []  # Available Ollama models
```

## Error Handling

### Image Processing
```python
try:
    img = resize_image(path)
except FileNotFoundError:
    show_error("Image not found")
except Exception as e:
    show_error(f"Cannot process image: {e}")
```

### Ollama Communication
```python
if not test_ollama_connection():
    show_error("Ollama not found on http://127.0.0.1:11434")
    return

try:
    models = get_available_models(url)
except RuntimeError as e:
    show_error(f"Failed to fetch models: {e}")
```

## Testing Strategy

### Unit Tests (90+)
- Mock external dependencies (Ollama, file I/O, images)
- Test business logic in isolation
- Use fixtures for repeated setup

### Fixtures
- `sample_image`: 100x100 PNG
- `large_image`: 2000x2000 PNG
- `spell_checker`: SpellChecker instance
- `mock_ollama_response`: Mock API response

### Coverage
- **100% of business logic** (core/ai_client.py, utils/text_tools.py)
- Image processing: resize, encode
- Ollama client: generate_description, error handling
- Text tools: spelling, highlighting, manipulation
- Batch processor: mode switching, callbacks

## Performance Considerations

### Image Processing
- Max pixel limit: 1,000,000
- JPEG compression: quality=85
- Aspect ratio preserved during resize

### Ollama
- Default timeout: 300 seconds (generation is slow)
- Connection test timeout: 3 seconds
- Model list timeout: 3 seconds

### UI
- Tkinter thread-safe updates via `root.after()`
- NLTK data downloads in daemon thread
- Large batches use tqdm progress bar

## Security

### Settings Persistence
- Simple JSON format
- No secrets stored (could be improved)
- Auto-created at ./ root

### File Operations
- Validate directory exists before processing
- Use os.path functions (not shell commands)
- Handle file encoding explicitly (UTF-8)

### Image Processing
- Validate file before opening
- Convert RGBA → RGB to avoid issues
- Limit pixel count to prevent memory bombs

## Extension Points

### Adding new modes
1. Add mode enum to config.py
2. Extend CaptionApp.__init__()
3. Add _process_mode_* method
4. Update BatchImageProcessor

### Adding new AI backends
1. Create class like OllamaClient
2. Implement same interface (generate_description)
3. Update CaptionApp to use new client

### Adding new text tools
1. Add function to text_tools.py
2. Call from caption_window.py event handle
3. Add tests to test_text_tools.py

---

**QA Status**: ✅ Frozen | 90+ tests | 100% coverage
