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
});
