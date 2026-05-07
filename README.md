# Multi-Agent RAG Research Assistant

A 6-agent AI research assistant that uses **Retrieval-Augmented Generation (RAG)** to answer questions from your own documents — with hallucination checking built in.

## 🤖 Agent Pipeline

```
User Question
    ↓
[1] Planner Agent          → Breaks question into sub-tasks
    ↓
[2] Query Reformulator     → Optimises vector search queries
    ↓
[3] Researcher Agent       → Searches ChromaDB knowledge base
    ↓
[4] Writer Agent           → Drafts a structured answer
    ↓
[5] Fact-Checker Agent     → Verifies claims against sources
    ↓
[6] Critic Agent           → Approves or requests revision
    ↓
Final Answer
```

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| Multi-Agent Framework | LangGraph |
| LLM | Google Gemini 1.5 Flash |
| Vector Database | ChromaDB |
| Embeddings | HuggingFace `all-MiniLM-L6-v2` |
| Document Parsing | PyPDF, LangChain Loaders |
| Web Interface | Streamlit |

## 🚀 Quick Start

### 1. Create Virtual Environment
```bash
python -m venv venv
venv\Scripts\activate        # Windows
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Set Up API Key
```bash
copy .env.example .env
# Edit .env and add your Google Gemini API key
# Get a free key: https://aistudio.google.com/app/apikey
```

### 4. Add Documents
Place your `.pdf` or `.txt` files in the `data/` folder.

### 5. Ingest Documents
```bash
python ingest_docs.py
```

### 6. Launch the App
```bash
streamlit run app.py
```

## 📁 Project Structure

```
multi-agent-rag-research-assistant/
├── data/                    # ← Put your PDF/TXT documents here
├── vectorstore/             # ChromaDB storage (auto-created)
├── agents/
│   ├── llm.py               # Shared Gemini LLM factory
│   ├── planner.py           # Agent 1: Planner
│   ├── query_reformulator.py # Agent 2: Query Reformulator
│   ├── researcher.py        # Agent 3: Researcher
│   ├── writer.py            # Agent 4: Writer
│   ├── fact_checker.py      # Agent 5: Fact-Checker
│   └── critic.py            # Agent 6: Critic
├── rag/
│   ├── ingest.py            # Document loading & ChromaDB ingestion
│   └── retriever.py         # Vector similarity search
├── graph/
│   ├── state.py             # Shared AgentState TypedDict
│   └── workflow.py          # LangGraph workflow definition
├── app.py                   # Streamlit web interface
├── ingest_docs.py           # CLI ingestion script
├── requirements.txt
└── .env                     # Your API keys (not committed to git)
```
