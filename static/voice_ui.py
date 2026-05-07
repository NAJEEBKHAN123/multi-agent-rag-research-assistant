# static/voice_ui.py

import streamlit.components.v1 as components

def stt_button():
    """
    Renders a custom HTML/JS button for real-time Speech-to-Text.
    Note: This is a browser-side implementation using Web Speech API.
    """
    html_code = """
    <div style="display: flex; flex-direction: column; align-items: center; gap: 10px; font-family: sans-serif;">
        <button id="record-btn" style="
            background: linear-gradient(135deg, #f472b6, #fb7185);
            color: white;
            border: none;
            padding: 12px 24px;
            border-radius: 50px;
            cursor: pointer;
            font-weight: bold;
            display: flex;
            align-items: center;
            gap: 8px;
            transition: transform 0.2s;
        ">
            <span id="icon">🎤</span> <span id="text">Start Live Listen</span>
        </button>
        <p id="status" style="color: #64748b; font-size: 0.8rem; margin: 0;">Click to speak (Real-time)</p>
    </div>

    <script>
        const btn = document.getElementById('record-btn');
        const status = document.getElementById('status');
        const icon = document.getElementById('icon');
        const text = document.getElementById('text');

        let recognition;
        let isRecording = false;

        if ('webkitSpeechRecognition' in window) {
            recognition = new webkitSpeechRecognition();
            recognition.continuous = true;
            recognition.interimResults = true;

            recognition.onstart = () => {
                isRecording = true;
                btn.style.background = '#e11d48';
                icon.innerText = '🛑';
                text.innerText = 'Stop Listening';
                status.innerText = 'Listening...';
            };

            recognition.onresult = (event) => {
                let final_transcript = '';
                for (let i = event.resultIndex; i < event.results.length; ++i) {
                    if (event.results[i].isFinal) {
                        final_transcript += event.results[i][0].transcript;
                    }
                }
                if (final_transcript) {
                    // Send result back to Streamlit
                    window.parent.postMessage({
                        type: 'streamlit:stt_result',
                        text: final_transcript
                    }, '*');
                }
            };

            recognition.onerror = (event) => {
                console.error(event.error);
                status.innerText = 'Error: ' + event.error;
                stop();
            };

            recognition.onend = () => {
                isRecording = false;
                btn.style.background = 'linear-gradient(135deg, #f472b6, #fb7185)';
                icon.innerText = '🎤';
                text.innerText = 'Start Live Listen';
                status.innerText = 'Stopped.';
            };

            function stop() {
                recognition.stop();
            }

            btn.onclick = () => {
                if (isRecording) {
                    recognition.stop();
                } else {
                    recognition.start();
                }
            };
        } else {
            btn.disabled = true;
            status.innerText = 'Web Speech API not supported in this browser.';
        }
    </script>
    """
    components.html(html_code, height=100)
