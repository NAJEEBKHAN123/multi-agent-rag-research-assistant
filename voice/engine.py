# voice/engine.py

import os
import time
from gtts import gTTS
import streamlit as st

def text_to_speech(text: str, lang_code: str):
    """Converts text to speech and plays it in Streamlit."""
    if not text.strip():
        st.warning("Please provide some text to play.")
        return

    try:
        # Create a unique filename to avoid browser caching issues
        filename = f"voice_out_{int(time.time())}.mp3"
        
        # Cleanup old files
        for f in os.listdir("."):
            if f.startswith("voice_out_") and f.endswith(".mp3"):
                try:
                    os.remove(f)
                except:
                    pass

        # Generate audio
        tts = gTTS(text=text, lang=lang_code, slow=False)
        tts.save(filename)
        
        # Play in Streamlit
        st.audio(filename, format="audio/mp3", autoplay=True)
        
    except Exception as e:
        st.error(f"Error generating audio: {e}")

def detect_language(text: str):
    """Detects the language of the text."""
    try:
        from langdetect import detect
        return detect(text)
    except:
        return "en"
