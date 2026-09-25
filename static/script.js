document.addEventListener('DOMContentLoaded', () => {
    const textInput = document.getElementById('text-input');
    const voiceSelect = document.getElementById('voice-select');
    const generateBtn = document.getElementById('generate-btn');
    const btnText = generateBtn.querySelector('.btn-text');
    const btnIcon = generateBtn.querySelector('.btn-icon');
    const loader = generateBtn.querySelector('.loader');

    const resultContainer = document.getElementById('result-container');
    const audioPlayer = document.getElementById('audio-player');
    const playPauseBtn = document.getElementById('play-pause-btn');
    const playIcon = playPauseBtn.querySelector('i');
    const timeDisplay = document.querySelector('.time-display');
    const visualizer = document.querySelector('.waveform-visualizer');
    const downloadLink = document.getElementById('download-link');

    let isPlaying = false;

    // Generate Audio
    generateBtn.addEventListener('click', async () => {
        const text = textInput.value.trim();
        const voice = voiceSelect.value;

        if (!text) {
            alert('Please enter some text first.');
            return;
        }

        // Loading State
        setLoading(true);

        try {
            const response = await fetch('/generate', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ text, voice }),
            });

            if (!response.ok) {
                const err = await response.json();
                throw new Error(err.error || 'Generation failed');
            }

            const blob = await response.blob();
            const url = URL.createObjectURL(blob);

            // Setup Audio
            audioPlayer.src = url;
            downloadLink.href = url;

            // Show Result
            resultContainer.classList.remove('hidden');

            // Auto play works in many browsers if interacting, but we'll prepare it
            audioPlayer.load();

        } catch (error) {
            console.error('Error:', error);
            alert('Something went wrong: ' + error.message);
        } finally {
            setLoading(false);
        }
    });

    function setLoading(loading) {
        if (loading) {
            generateBtn.disabled = true;
            btnText.textContent = 'Generating...';
            btnIcon.classList.add('hidden');
            loader.classList.remove('hidden');
        } else {
            generateBtn.disabled = false;
            btnText.textContent = 'Generate Audio';
            btnIcon.classList.remove('hidden');
            loader.classList.add('hidden');
        }
    }

    // Play/Pause Control
    playPauseBtn.addEventListener('click', () => {
        if (audioPlayer.paused) {
            audioPlayer.play();
        } else {
            audioPlayer.pause();
        }
    });

    audioPlayer.addEventListener('play', () => {
        isPlaying = true;
        playIcon.classList.replace('ph-play', 'ph-pause');
        visualizer.classList.add('playing');
    });

    audioPlayer.addEventListener('pause', () => {
        isPlaying = false;
        playIcon.classList.replace('ph-pause', 'ph-play');
        visualizer.classList.remove('playing');
    });

    audioPlayer.addEventListener('ended', () => {
        isPlaying = false;
        playIcon.classList.replace('ph-pause', 'ph-play');
        visualizer.classList.remove('playing');
    });

    audioPlayer.addEventListener('timeupdate', () => {
        const current = formatTime(audioPlayer.currentTime);
        const total = formatTime(audioPlayer.duration || 0);
        timeDisplay.textContent = `${current} / ${total}`;
    });

    function formatTime(seconds) {
        const m = Math.floor(seconds / 60);
        const s = Math.floor(seconds % 60);
        return `${m}:${s.toString().padStart(2, '0')}`;
    }

    // --- Tabs ---
    const tabButtons = document.querySelectorAll('.tab-btn');
    const tabPanels = document.querySelectorAll('.tab-panel');

    tabButtons.forEach((btn) => {
        btn.addEventListener('click', () => {
            tabButtons.forEach((b) => b.classList.remove('active'));
            btn.classList.add('active');

            tabPanels.forEach((panel) => {
                panel.classList.toggle('hidden', panel.id !== btn.dataset.tab);
            });
        });
    });

    // --- Assistant Service Client (STT -> LLM -> TTS loop) ---
    const chatMessages = document.getElementById('chat-messages');
    const chatInput = document.getElementById('chat-input');
    const chatSendBtn = document.getElementById('chat-send-btn');
    const micBtn = document.getElementById('mic-btn');
    const assistantStatus = document.getElementById('assistant-status');
    const assistantVoiceSelect = document.getElementById('assistant-voice-select');
    const assistantAudioPlayer = document.getElementById('assistant-audio-player');
    const assistantInstructions = document.getElementById('assistant-instructions');

    let chatHistory = [];
    let mediaRecorder = null;
    let recordedChunks = [];
    let isRecording = false;

    function addBubble(role, text) {
        const bubble = document.createElement('div');
        bubble.className = `chat-bubble ${role}`;
        bubble.textContent = text;
        chatMessages.appendChild(bubble);
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }

    function setAssistantStatus(text) {
        assistantStatus.textContent = text || '';
    }

    async function sendToAssistant(message) {
        const text = message.trim();
        if (!text) return;

        addBubble('user', text);
        chatInput.value = '';
        chatSendBtn.disabled = true;

        try {
            setAssistantStatus('Réflexion...');
            const chatResponse = await fetch('/api/chat', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    message: text,
                    history: chatHistory,
                    instructions: assistantInstructions.value.trim(),
                }),
            });

            if (!chatResponse.ok) {
                const err = await chatResponse.json();
                throw new Error(err.error || 'La réponse a échoué');
            }

            const { reply } = await chatResponse.json();
            chatHistory.push({ role: 'user', content: text });
            chatHistory.push({ role: 'assistant', content: reply });
            addBubble('assistant', reply);

            setAssistantStatus('Génération de la voix...');
            const speakResponse = await fetch('/api/speak', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ text: reply, voice: assistantVoiceSelect.value }),
            });

            if (speakResponse.ok) {
                const blob = await speakResponse.blob();
                assistantAudioPlayer.src = URL.createObjectURL(blob);
                assistantAudioPlayer.play().catch(() => {});
            }

            setAssistantStatus('');
        } catch (error) {
            console.error('Error:', error);
            setAssistantStatus('Erreur: ' + error.message);
        } finally {
            chatSendBtn.disabled = false;
        }
    }

    chatSendBtn.addEventListener('click', () => sendToAssistant(chatInput.value));
    chatInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter') sendToAssistant(chatInput.value);
    });

    // Mic recording -> /api/transcribe -> auto-send
    micBtn.addEventListener('click', async () => {
        if (!isRecording) {
            try {
                const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
                mediaRecorder = new MediaRecorder(stream);
                recordedChunks = [];

                mediaRecorder.ondataavailable = (e) => {
                    if (e.data.size > 0) recordedChunks.push(e.data);
                };

                mediaRecorder.onstop = async () => {
                    stream.getTracks().forEach((track) => track.stop());
                    const audioBlob = new Blob(recordedChunks, { type: 'audio/webm' });

                    setAssistantStatus('Transcription...');
                    const formData = new FormData();
                    formData.append('audio', audioBlob, 'recording.webm');

                    try {
                        const res = await fetch('/api/transcribe', { method: 'POST', body: formData });
                        if (!res.ok) {
                            const err = await res.json();
                            throw new Error(err.error || 'Transcription échouée');
                        }
                        const { text } = await res.json();
                        if (text && text.trim()) {
                            sendToAssistant(text);
                        } else {
                            setAssistantStatus('');
                        }
                    } catch (error) {
                        console.error('Error:', error);
                        setAssistantStatus('Erreur: ' + error.message);
                    }
                };

                mediaRecorder.start();
                isRecording = true;
                micBtn.classList.add('recording');
                setAssistantStatus('Écoute en cours... cliquez pour arrêter.');
            } catch (error) {
                console.error('Error:', error);
                alert("Impossible d'accéder au microphone: " + error.message);
            }
        } else {
            mediaRecorder.stop();
            isRecording = false;
            micBtn.classList.remove('recording');
        }
    });
});
