# voice/live_converter.py

import streamlit.components.v1 as components

def render_realtime_converter():
    """
    Renders a premium, glassmorphic, real-time voice-to-text and text-to-speech
    converter using browser-native APIs for zero latency.
    """
    
    html_code = """
    <div id="converter-root" style="
        font-family: 'Inter', system-ui, -apple-system, sans-serif;
        background: rgba(255, 255, 255, 0.03);
        backdrop-filter: blur(10px);
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 24px;
        padding: 30px;
        color: #e2e8f0;
        max-width: 800px;
        margin: 20px auto;
        box-shadow: 0 20px 50px rgba(0,0,0,0.3);
    ">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px;">
            <h2 style="margin: 0; font-size: 1.5rem; background: linear-gradient(135deg, #818cf8, #f472b6); -webkit-background-clip: text; -webkit-text-fill-color: transparent;">
                Live Voice Lab
            </h2>
            <select id="lang-select" style="
                background: rgba(255,255,255,0.05);
                color: white;
                border: 1px solid rgba(255,255,255,0.2);
                padding: 8px 12px;
                border-radius: 12px;
                outline: none;
            ">
                <option value="en-US">English (US)</option>
                <option value="es-ES">Spanish</option>
                <option value="fr-FR">French</option>
                <option value="de-DE">German</option>
                <option value="it-IT">Italian</option>
                <option value="ur-PK">Urdu</option>
                <option value="hi-IN">Hindi</option>
                <option value="ar-SA">Arabic</option>
                <option value="zh-CN">Chinese</option>
            </select>
        </div>

        <div id="display-area" style="
            min-height: 150px;
            background: rgba(0,0,0,0.2);
            border-radius: 16px;
            padding: 20px;
            margin-bottom: 25px;
            font-size: 1.2rem;
            line-height: 1.6;
            border: 1px inset rgba(255,255,255,0.05);
            position: relative;
        ">
            <span id="final-text"></span>
            <span id="interim-text" style="color: #94a3b8; opacity: 0.7;"></span>
            <div id="placeholder" style="color: #475569; position: absolute; top: 20px; left: 20px;">Start speaking to see real-time conversion...</div>
        </div>

        <div style="display: flex; gap: 15px; justify-content: center;">
            <button id="mic-btn" style="
                width: 70px;
                height: 70px;
                border-radius: 50%;
                border: none;
                background: linear-gradient(135deg, #6366f1, #a855f7);
                color: white;
                font-size: 1.8rem;
                cursor: pointer;
                display: flex;
                align-items: center;
                justify-content: center;
                transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
                box-shadow: 0 10px 20px rgba(99, 102, 241, 0.3);
            ">
                🎤
            </button>
            <button id="play-btn" style="
                width: 70px;
                height: 70px;
                border-radius: 50%;
                border: none;
                background: linear-gradient(135deg, #10b981, #3b82f6);
                color: white;
                font-size: 1.8rem;
                cursor: pointer;
                display: flex;
                align-items: center;
                justify-content: center;
                transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
                box-shadow: 0 10px 20px rgba(16, 185, 129, 0.3);
            ">
                🔊
            </button>
            <button id="reset-btn" style="
                width: 70px;
                height: 70px;
                border-radius: 50%;
                border: none;
                background: rgba(255,255,255,0.1);
                color: white;
                font-size: 1.5rem;
                cursor: pointer;
                display: flex;
                align-items: center;
                justify-content: center;
                transition: all 0.3s;
            ">
                🔄
            </button>
        </div>
        
        <p id="status" style="text-align: center; color: #64748b; font-size: 0.9rem; margin-top: 20px;">
            Ready to convert.
        </p>
    </div>

    <style>
        #mic-btn.listening {
            animation: pulse 1.5s infinite;
            background: #ef4444;
            transform: scale(1.1);
        }
        @keyframes pulse {
            0% { box-shadow: 0 0 0 0 rgba(239, 68, 68, 0.7); }
            70% { box-shadow: 0 0 0 20px rgba(239, 68, 68, 0); }
            100% { box-shadow: 0 0 0 0 rgba(239, 68, 68, 0); }
        }
        button:hover { transform: translateY(-3px); }
        button:active { transform: scale(0.95); }
    </style>

    <script>
        const micBtn = document.getElementById('mic-btn');
        const playBtn = document.getElementById('play-btn');
        const resetBtn = document.getElementById('reset-btn');
        const finalText = document.getElementById('final-text');
        const interimText = document.getElementById('interim-text');
        const placeholder = document.getElementById('placeholder');
        const status = document.getElementById('status');
        const langSelect = document.getElementById('lang-select');

        let recognition;
        let isListening = false;

        if ('webkitSpeechRecognition' in window) {
            recognition = new webkitSpeechRecognition();
            recognition.continuous = true;
            recognition.interimResults = true;

            recognition.onstart = () => {
                isListening = true;
                micBtn.classList.add('listening');
                status.innerText = "Listening... Speak now.";
                placeholder.style.display = 'none';
            };

            recognition.onresult = (event) => {
                let interimTranscript = '';
                for (let i = event.resultIndex; i < event.results.length; ++i) {
                    if (event.results[i].isFinal) {
                        finalText.innerText += event.results[i][0].transcript + ' ';
                    } else {
                        interimTranscript += event.results[i][0].transcript;
                    }
                }
                interimText.innerText = interimTranscript;
            };

            recognition.onerror = (event) => {
                status.innerText = "Error: " + event.error;
                stopListening();
            };

            recognition.onend = () => {
                stopListening();
            };
        }

        function stopListening() {
            isListening = false;
            micBtn.classList.remove('listening');
            recognition.stop();
            status.innerText = "Stopped listening.";
        }

        micBtn.onclick = () => {
            if (isListening) {
                stopListening();
            } else {
                recognition.lang = langSelect.value;
                recognition.start();
            }
        };

        playBtn.onclick = () => {
            const text = finalText.innerText;
            if (!text) {
                status.innerText = "Nothing to play! Speak first.";
                return;
            }
            const utterance = new SpeechSynthesisUtterance(text);
            utterance.lang = langSelect.value;
            window.speechSynthesis.speak(utterance);
            status.innerText = "Playing back...";
        };

        resetBtn.onclick = () => {
            finalText.innerText = '';
            interimText.innerText = '';
            placeholder.style.display = 'block';
            status.innerText = "Cleared.";
        };
    </script>
    """
    components.html(html_code, height=450)
