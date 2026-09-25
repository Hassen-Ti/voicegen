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
- **Base de connaissances (glossaire, pas un RAG)** : `knowledge_base.py` définit une entreprise fictive de démo, **NordColis** (livraison de colis / points relais), avec ~12 questions/réponses types (suivi de colis, délais, point relais, colis perdu/endommagé, retour, remboursement, transfert vers un humain...). Le message de l'appelant est comparé par mots-clés (pas d'embeddings) aux entrées du glossaire ; les plus pertinentes sont injectées dans le prompt système pour ancrer la réponse. Facilement modifiable pour votre propre entreprise.
- **Répondeur téléphonique (Twilio)** : le même bot peut décrocher un vrai numéro de téléphone. Twilio s'occupe de la reconnaissance vocale de l'appelant ; le serveur gère la mémoire de conversation par appel (`CallSid`) et renvoie les réponses en audio généré.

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

## Recevoir de vrais appels téléphoniques

Le code des routes `/voice/incoming` et `/voice/handle` est prêt, mais un numéro de téléphone ne peut pas atteindre cette session de travail : il faut faire 3 choses de ton côté.

1.  **Compte Twilio** : crée un compte sur [twilio.com](https://www.twilio.com) (essai gratuit) et achète un numéro capable de recevoir des appels vocaux.
2.  **Rendre l'app joignable publiquement** :
    - pour tester vite en local : `ngrok http 5000` (donne une URL `https://xxxx.ngrok.io`) ;
    - pour un usage durable : déploie l'app (Render, Railway, Fly.io...) — elle est stateless côté process sauf la mémoire d'appel en RAM, donc une seule instance à la fois.
3.  **Configurer le webhook du numéro** dans la console Twilio, section *Voice & Fax* → *A call comes in* : méthode `HTTP POST`, URL `https://TON-URL-PUBLIQUE/voice/incoming`.

Ensuite, appelle le numéro : NordColis (le persona de démo) décroche, répond aux questions du glossaire, garde le contexte de l'appel, et raccroche proprement si tu dis "au revoir" ou si tu restes silencieux deux fois de suite. Aucune clé Twilio n'est nécessaire côté serveur pour ce flux entrant — seule `OPENAI_API_KEY` est utilisée.

## Technologies

- Python (Flask)
- OpenAI API (TTS-1, Whisper, GPT-4o mini)
- Twilio (téléphonie / TwiML)
- HTML5 / CSS3 / Vanilla JS
