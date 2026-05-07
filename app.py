"""
app.py — Streamlit UI for the Multi-Agent RAG Research Assistant.

Run with: streamlit run app.py
"""

from pathlib import Path
import streamlit as st
from streamlit_mic_recorder import mic_recorder, speech_to_text
from dotenv import load_dotenv

# Voice Lab Imports
from voice.languages import SUPPORTED_LANGUAGES
from voice.engine import text_to_speech
from voice.live_converter import render_realtime_converter

load_dotenv()

# ── Page config ──────────────────────────────────────────────
st.set_page_config(
    page_title="Multi-Agent RAG Research Assistant",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

.stApp {
    background: linear-gradient(135deg, #0d0d14 0%, #0f1117 60%, #0d0d14 100%);
    color: #e2e8f0;
}

/* Hero */
.hero-title {
    font-size: 2.6rem;
    font-weight: 700;
    background: linear-gradient(135deg, #818cf8, #a78bfa, #f472b6);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    text-align: center;
    margin-bottom: 0.3rem;
}
.hero-sub {
    text-align: center;
    color: #64748b;
    font-size: 1rem;
    margin-bottom: 1.8rem;
}

/* Cards */
.answer-card {
    background: rgba(255,255,255,0.03);
    border: 1px solid rgba(129,140,248,0.25);
    border-radius: 16px;
    padding: 1.5rem 2rem;
    margin-top: 1rem;
}
.status-chip {
    display: inline-block;
    padding: 0.3rem 0.9rem;
    border-radius: 999px;
    font-size: 0.82rem;
    font-weight: 600;
}
.chip-green { background: rgba(52,211,153,0.12); color: #34d399; border: 1px solid rgba(52,211,153,0.3); }
.chip-yellow { background: rgba(251,191,36,0.12); color: #fbbf24; border: 1px solid rgba(251,191,36,0.3); }

/* Input */
div[data-testid="stTextInput"] input {
    background: rgba(255,255,255,0.05) !important;
    border: 1px solid rgba(129,140,248,0.3) !important;
    border-radius: 12px !important;
    color: #e2e8f0 !important;
    font-size: 1rem !important;
    padding: 0.8rem 1rem !important;
}

/* Buttons */
div[data-testid="stButton"] > button {
    background: linear-gradient(135deg, #818cf8, #a78bfa) !important;
    color: white !important;
    border: none !important;
    border-radius: 12px !important;
    padding: 0.7rem 1.5rem !important;
    font-weight: 600 !important;
    font-size: 0.95rem !important;
    transition: all 0.25s ease !important;
    width: 100% !important;
}
div[data-testid="stButton"] > button:hover {
    transform: translateY(-2px) !important;
    box-shadow: 0 8px 24px rgba(129,140,248,0.4) !important;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background: rgba(13,13,20,0.95) !important;
    border-right: 1px solid rgba(255,255,255,0.06) !important;
}

/* Expanders */
details { border: 1px solid rgba(255,255,255,0.08) !important; border-radius: 10px !important; }
</style>
""", unsafe_allow_html=True)

# ── Helpers ───────────────────────────────────────────────────
def _vectorstore_ready() -> bool:
    vs = Path("vectorstore")
    return vs.exists() and any(vs.iterdir())

def _doc_count() -> int:
    d = Path("data")
    return len(list(d.glob("**/*.pdf"))) + len(list(d.glob("**/*.txt")))

# ── Sidebar ───────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## ⚙️ System Status")
    if _vectorstore_ready():
        st.success("✅ Knowledge base ready")
    else:
        st.error("❌ Knowledge base empty")
        st.info("Add files to `data/` then run:\n```\npython ingest_docs.py\n```")

    count = _doc_count()
    if count:
        st.success(f"✅ {count} document file(s) found")
    else:
        st.warning("⚠️ No documents in `data/`")

    st.markdown("---")
    st.markdown("### 🌍 Output Settings")
    target_lang_name = st.selectbox("Response Language", list(SUPPORTED_LANGUAGES.keys()), index=0)
    target_lang_code = SUPPORTED_LANGUAGES[target_lang_name]
    
    st.markdown("---")
    st.markdown("### 🤖 Agent Pipeline")
    agents_info = [
        ("1️⃣", "Planner",             "Breaks question into tasks"),
        ("2️⃣", "Query Reformulator",  "Optimises search queries"),
        ("3️⃣", "Researcher",          "Searches knowledge base"),
        ("4️⃣", "Writer",              "Drafts the answer"),
        ("5️⃣", "Fact-Checker",        "Verifies accuracy"),
        ("6️⃣", "Critic",              "Approves or requests revision"),
    ]
    for icon, name, desc in agents_info:
        st.markdown(
            f"**{icon} {name}**  \n<small style='color:#64748b'>{desc}</small>",
            unsafe_allow_html=True,
        )
    st.markdown("---")
    st.caption("Built with LangGraph · ChromaDB · Gemini · Streamlit")

# ── Header ────────────────────────────────────────────────────
st.markdown('<h1 class="hero-title">🔬 Multi-Agent RAG Assistant</h1>', unsafe_allow_html=True)
st.markdown('<p class="hero-sub">6 specialised AI agents collaborate to research your documents and deliver verified answers.</p>', unsafe_allow_html=True)

# ── Chatbot Interface ─────────────────────────────────────────
# (We remove tabs and use a unified research area)

# ── Question Input ────────────────────────────────────────────
# ── Question Input ────────────────────────────────────────────
col_q, col_btn = st.columns([5, 1])
with col_q:
    # Check if voice lab sent a question here
    default_q = st.session_state.get("research_question", "")
    question = st.text_input(
        "question",
        value=default_q,
        placeholder="Ask anything about your documents…",
        label_visibility="collapsed",
        key="main_question",
    )
with col_btn:
    run_btn = st.button("🔬 Research", use_container_width=True)

# Example quick-questions
st.markdown("**💡 Quick examples:**")
ex_cols = st.columns(3)
examples = [
    "What are the key concepts discussed?",
    "Summarise the main findings.",
    "What recommendations are made?",
]
for i, (col, ex) in enumerate(zip(ex_cols, examples)):
    with col:
        if st.button(ex, key=f"ex_{i}", use_container_width=True):
            question = ex
            run_btn = True

# Check if voice input triggered an automatic run
auto_run = st.session_state.pop("trigger_research", False)

# ── Run Pipeline ──────────────────────────────────────────────
if (run_btn or auto_run) and question:
    if not _vectorstore_ready():
        st.error("⚠️ Knowledge base is empty. Add documents to `data/` and run `python ingest_docs.py` first.")
    else:
        st.markdown("---")
        st.markdown("### 🤖 Running Agent Pipeline…")

        progress = st.progress(0, text="Starting…")
        log_area = st.empty()

        steps = [
            "🧠 Planner — breaking down your question…",
            "🔄 Query Reformulator — optimising search queries…",
            "🔍 Researcher — searching knowledge base…",
            "✍️  Writer — drafting answer…",
            "✅ Fact-Checker — verifying accuracy…",
            "🎯 Critic — reviewing quality…",
        ]

        try:
            from graph.workflow import build_workflow

            app = build_workflow()
            init_state = {
                "question": question,
                "plan": [],
                "search_queries": [],
                "research_notes": "",
                "draft_answer": "",
                "fact_check_result": "",
                "final_answer": "",
                "iteration": 0,
                "approved": False,
                "target_language": target_lang_name,
            }

            final_state = {}
            step_idx = 0

            for event in app.stream(init_state, {"recursion_limit": 30}):
                node_name = list(event.keys())[0]
                final_state.update(event[node_name])

                step_idx = min(step_idx + 1, len(steps))
                progress.progress(step_idx / len(steps), text=steps[min(step_idx - 1, len(steps) - 1)])

                # Live log
                log_lines = []
                if final_state.get("plan"):
                    log_lines.append(f"**Plan:** {len(final_state['plan'])} tasks")
                if final_state.get("search_queries"):
                    log_lines.append(f"**Queries:** {len(final_state['search_queries'])} search queries")
                if final_state.get("research_notes"):
                    log_lines.append(f"**Research:** {len(final_state['research_notes'])} chars retrieved")
                if final_state.get("draft_answer"):
                    log_lines.append("**Draft:** answer written ✓")
                if final_state.get("fact_check_result"):
                    log_lines.append("**Fact-Check:** complete ✓")
                log_area.markdown("  \n".join(log_lines))

            progress.progress(1.0, text="✅ Pipeline complete!")
            log_area.empty()

            # ── Results ───────────────────────────────────────
            st.markdown("---")
            st.markdown("## 📋 Research Results")

            c1, c2, c3 = st.columns(3)
            with c1:
                with st.expander("📋 Research Plan"):
                    for i, t in enumerate(final_state.get("plan", []), 1):
                        st.markdown(f"**{i}.** {t}")
            with c2:
                with st.expander("🔍 Search Queries"):
                    for q in final_state.get("search_queries", []):
                        st.markdown(f"• `{q}`")
            with c3:
                with st.expander("✅ Fact-Check Report"):
                    st.markdown(final_state.get("fact_check_result", "—"))

            # Final answer
            answer = final_state.get("final_answer") or final_state.get("draft_answer", "No answer generated.")
            approved = final_state.get("approved", False)

            st.markdown("### 💡 Final Answer")
            c_header_1, c_header_2 = st.columns([4, 1])
            with c_header_1:
                chip = ('<span class="status-chip chip-green">✅ Approved by Critic</span>'
                        if approved else
                        '<span class="status-chip chip-yellow">⚠️ Max revisions reached</span>')
                st.markdown(chip, unsafe_allow_html=True)

            st.markdown(f'<div class="answer-card">{answer}</div>', unsafe_allow_html=True)
            
            # 🔊 Automatically play the answer out loud!
            with st.spinner("🎙️ Generating voice audio..."):
                import re
                from voice.engine import text_to_speech
                # Strip markdown symbols so the voice sounds natural
                clean_voice_text = re.sub(r'[#*`_~\[\]()]', '', answer)
                text_to_speech(clean_voice_text, target_lang_code)

        except Exception as e:
            st.error(f"Pipeline error: {e}")
            st.exception(e)

elif run_btn and not question:
    st.warning("Please enter a question first.")

# ── Voice Input Helper ─────────────────────────────────────────
st.markdown("---")
with st.sidebar:
    st.markdown("### 🎤 Voice Input")
    voice_input = speech_to_text(
        language='en', 
        start_prompt="🎤 Ask by Voice",
        stop_prompt="🛑 Stop",
        just_once=False,
        key='main_stt'
    )
    if voice_input:
        st.session_state["research_question"] = voice_input
        st.session_state["trigger_research"] = True
        st.rerun()

st.sidebar.markdown("---")
st.sidebar.info("💡 **Tip:** Just speak your question using the microphone! The assistant will automatically research and read the answer out loud to you.")
