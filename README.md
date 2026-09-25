# VoiceGen - Coach Équestre TTS & Assistant Vocal

Un générateur de Text-to-Speech (TTS) conçu pour créer des séances d'équitation guidées (ou autre) avec des pauses intelligentes, ainsi qu'un assistant vocal type "service client" (écoute → compréhension → réponse parlée), le tout via l'API OpenAI.

## Fonctionnalités

- **Interface Moderne** : Design "Glassmorphism" soigné et responsive.
- **Voix Premium** : Accès aux 6 voix HD d'OpenAI (Alloy, Echo, Fable, Onyx, Nova, Shimmer).
- **Pauses Intelligentes** : Insérez `[PAUSE: 60]` dans votre texte pour ajouter 60 secondes de silence automatiquement.
- **Support Longs Textes** : Gère automatiquement les textes dépassant la limite de 4096 caractères d'OpenAI.
- **Sortie WAV** : Fichiers audio haute qualité prêts à l'emploi.
- **Assistant Service Client** : un onglet dédié qui reproduit le pipeline utilisé par les frameworks de bots vocaux de référence (Pipecat, LiveKit Agents) :
  1. **Écoute** — micro navigateur → transcription (`/api/transcribe`, Whisper).
  2. **Compréhension** — réponse contextualisée par un LLM (`/api/chat`, GPT-4o mini), avec des consignes/contexte métier personnalisables et un historique de conversation.
  3. **Réponse parlée** — la réponse est vocalisée automatiquement (`/api/speak`, TTS).

## Installation

1.  Clonez ce dépôt.
2.  Installez les dépendances :
    ```bash
    pip install -r requirements.txt
    ```
3.  Configurez votre clé API OpenAI dans vos variables d'environnement (ou créez un fichier `.env`).

## Utilisation

1.  Lancez l'application :
    ```bash
    python app.py
    ```
2.  Ouvrez votre navigateur sur `http://127.0.0.1:5000`.
3.  Entrez votre script (utilisez `[PAUSE: X]` pour les silences).
4.  Générez et téléchargez votre séance !

## Technologies

- Python (Flask)
- OpenAI API (TTS-1)
- HTML5 / CSS3 / Vanilla JS
