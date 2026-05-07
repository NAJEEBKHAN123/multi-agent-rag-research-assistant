import os
from pathlib import Path
from dotenv import load_dotenv
from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_chroma import Chroma

load_dotenv()

VECTORSTORE_PATH = "vectorstore"
DATA_PATH = "data"


def get_embeddings():
    return GoogleGenerativeAIEmbeddings(
        model="models/gemini-embedding-2",
        google_api_key=os.getenv("GOOGLE_API_KEY"),
    )


def ingest_documents():
    print("[INFO] Loading documents from data/ folder...")
    documents = []
    data_path = Path(DATA_PATH)

    for pdf_file in data_path.glob("**/*.pdf"):
        loader = PyPDFLoader(str(pdf_file))
        documents.extend(loader.load())
        print(f"  [OK] Loaded PDF: {pdf_file.name}")

    for txt_file in data_path.glob("**/*.txt"):
        loader = TextLoader(str(txt_file), encoding="utf-8")
        documents.extend(loader.load())
        print(f"  [OK] Loaded TXT: {txt_file.name}")

    if not documents:
        print("[WARN] No documents found in data/ folder!")
        return None

    print(f"\n[INFO] Loaded {len(documents)} page(s).")

    splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
    chunks = splitter.split_documents(documents)
    print(f"[INFO] Split into {len(chunks)} chunks.")

    print("\n[INFO] Generating embeddings (first run may take a minute)...")
    embeddings = get_embeddings()

    vectorstore = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        persist_directory=VECTORSTORE_PATH,
    )
    print(f"[OK] Stored {len(chunks)} chunks in ChromaDB at '{VECTORSTORE_PATH}/'")
    return vectorstore


def load_vectorstore():
    embeddings = get_embeddings()
    return Chroma(persist_directory=VECTORSTORE_PATH, embedding_function=embeddings)
