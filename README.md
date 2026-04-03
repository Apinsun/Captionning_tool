# 🛠️ Dataset Studio (Vibecoded Edition)

Un petit outil fait maison pour faciliter la création de datasets d'images via de l'IA locale (Ollama). 

Pour être tout à fait honnête, c'est un projet étudiant "vibecodé" : tout tient pour l'instant dans un seul gros fichier Python. C'est pas l'architecture la plus pro du monde, mais ça fait le taf et ça m'a sauvé pas mal d'heures de lecture de captions !

## ✨ Ce que ça fait (plutôt bien)

- 🤖 **Génération locale :** Envoie un dossier d'images à un modèle Vision local via Ollama (prévu à la base pour `Qwen-VL`).
- ⚡ **Sauvetage de VRAM :** Redimensionne les images à la volée avant de les envoyer pour éviter que la carte graphique ne prenne feu.
- 👁️ **Aide à la lecture :** - Surligne automatiquement les Noms et Adjectifs en bleu (merci `NLTK`).
  - Barre de recherche multi-mots en temps réel (ex: `hand | 2.5d`) pour vérifier les concepts clés d'un coup d'œil.
- ✍️ **Édition rapide :** Interface Tkinter basique mais fluide. On navigue avec `Alt + Flèches`, on zoome avec `Ctrl +/-`, et il y a même un correcteur orthographique.

## 📦 Installation

Ce projet utilise [Poetry](https://python-poetry.org/) pour gérer les dépendances de manière propre et reproductible. Il vous faudra aussi Ollama installé sur votre machine.
Il vous faudra Python, Ollama installé sur votre machine, et quelques librairies :

1. Clonez le repo :

   git clone [https://github.com/Apinsun/Captionning_tool.git](https://github.com/Apinsun/Captionning_tool.git)
   cd dataset-studio

    Installez les dépendances :
    poetry install

    Téléchargez votre modèle Vision sur Ollama (ex: Qwen 32B) :

    ollama run huihui_ai/qwen3-vl-abliterated:32b-thinking-q4_K_M

🚀 Comment ça marche ?
1. Générer les captions (Lancer l'usine)

Le script va parcourir votre dossier, générer un .txt pour chaque image, et vous afficher le tout pour correction.

python captionV6.py --dir "C:\chemin\vers\les\images"

2. Utiliser un prompt custom

Si vous ne voulez pas utiliser mon prompt hardcodé, passez-lui un fichier .txt :

python captionV6.py --dir "C:\chemin\vers\les\images" --prompt "mon_prompt.txt"

3. Mode "Édition pure"

Si l'IA a déjà fait son travail et que vous voulez juste relire / corriger vos .txt existants sans charger le GPU :

python captionV6.py --dir "C:\chemin\vers\les\images" --edit

⚙️ Les trucs à bidouiller (Dans le code)

Comme tout est dans le même fichier, n'hésitez pas à ouvrir le .py et à modifier les variables globales tout en haut :

    MODELE_OLLAMA : Changez le nom si vous utilisez LLaVA ou un Qwen plus petit.

    MAX_PIXELS : Bridé à 1 million par défaut.

    TAILLE_CONTEXTE : Bridé à 4096.

🚧 Roadmap (Quand j'aurai le temps)

    [ ] Refactoriser ce fichier géant en vrais modules séparés.

    [ ] Ajouter des raccourcis pour trier/déplacer les images corrompues.

    [ ] Faire un vrai écran d'accueil.