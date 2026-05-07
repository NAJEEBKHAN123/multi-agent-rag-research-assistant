import os
import io
import json
import asyncio
import re
import base64
from fastapi import FastAPI, Request, UploadFile, File, HTTPException
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from gtts import gTTS
import shutil
from livekit import api
import uuid
import httpx

from graph.workflow import build_workflow
from rag.ingest import ingest_documents, load_vectorstore
from agents.llm import get_llm
from langchain_core.messages import SystemMessage, HumanMessage
from voice.languages import SUPPORTED_LANGUAGES
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(title="Multi-Agent RAG API")

@app.get("/")
async def health_check():
    return {"status": "ok", "message": "Server is running"}

# Configure CORS so the React app can communicate with this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Allow all origins for local dev
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ResearchRequest(BaseModel):
    question: str
    target_language: str = "en"

@app.post("/api/research")
async def research(req: ResearchRequest):
    workflow_app = build_workflow()
    init_state = {
        "question": req.question,
        "plan": [],
        "search_queries": [],
        "research_notes": "",
        "draft_answer": "",
        "fact_check_result": "",
        "final_answer": "",
        "iteration": 0,
        "approved": False,
        "target_language": req.target_language,
    }

    async def generate():
        final_state = {}
        try:
            # We iterate over the stream
            for event in workflow_app.stream(init_state, {"recursion_limit": 30}):
                node_name = list(event.keys())[0]
                final_state.update(event[node_name])
                
                # Send the node update
                yield f"data: {json.dumps({'node': node_name, 'state': final_state})}\n\n"
                
                # Yield control to the event loop
                await asyncio.sleep(0.01)
                
            # Final output
            answer = final_state.get("final_answer") or final_state.get("draft_answer", "No answer generated.")
            yield f"data: {json.dumps({'done': True, 'final_answer': answer, 'state': final_state})}\n\n"
            
        except Exception as e:
            yield f"data: {json.dumps({'error': str(e)})}\n\n"

    return StreamingResponse(generate(), media_type="text/event-stream")

class TTSRequest(BaseModel):
    text: str
    lang: str = "en"

@app.post("/api/tts")
async def generate_tts(req: TTSRequest):
    print(f"[INFO] Generating TTS for {len(req.text)} chars in '{req.lang}'...")
    # Strip markdown symbols so the voice sounds natural
    clean_text = re.sub(r'[#*`_~\[\]()]', '', req.text)
    
    # Generate audio into memory instead of saving to disk
    fp = io.BytesIO()
    tts = gTTS(text=clean_text, lang=req.lang, slow=False)
    tts.write_to_fp(fp)
    fp.seek(0)
    
    return StreamingResponse(fp, media_type="audio/mpeg")

@app.get("/api/languages")
async def get_languages():
    return {"languages": SUPPORTED_LANGUAGES}

@app.get("/api/token")
async def get_token(participant_name: str = "User"):
    """Generates a token for the frontend to join a LiveKit room."""
    livekit_api_key = os.getenv("LIVEKIT_API_KEY")
    livekit_api_secret = os.getenv("LIVEKIT_API_SECRET")
    livekit_url = os.getenv("LIVEKIT_URL")
    if not livekit_api_key or not livekit_api_secret or not livekit_url:
        raise HTTPException(status_code=500, detail="LiveKit is not configured correctly.")

    room_name = "voice_research_room"
    token = api.AccessToken(
        livekit_api_key,
        livekit_api_secret
    ).with_identity(f"user-{uuid.uuid4().hex[:6]}") \
     .with_name(participant_name) \
     .with_grants(api.VideoGrants(
         room_join=True,
         room=room_name,
     ))
    return {"token": token.to_jwt(), "url": livekit_url}

@app.post("/api/upload")
async def upload_document(file: UploadFile = File(...)):
    try:
        # Save the file to data/ directory
        data_dir = os.path.join(os.getcwd(), "data")
        os.makedirs(data_dir, exist_ok=True)
        file_path = os.path.join(data_dir, file.filename)
        
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
            
        # Trigger ingestion
        print(f"[INFO] Ingesting {file.filename}...")
        ingest_documents()
        return {"message": f"Successfully uploaded and ingested {file.filename}"}
    except Exception as e:
        print(f"[ERROR] Upload failed: {str(e)}")
        return {"error": str(e)}, 500

@app.get("/api/proxy-image")
async def proxy_image(url: str):
    """Proxies an image to bypass browser blocking."""
    async with httpx.AsyncClient() as client:
        try:
            resp = await client.get(url, timeout=10.0)
            return StreamingResponse(io.BytesIO(resp.content), media_type=resp.headers.get("Content-Type", "image/jpeg"))
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Proxy error: {str(e)}")

class ChatRequest(BaseModel):
    question: str
    target_language: str = "en"

@app.post("/api/chat")
async def chat(req: ChatRequest):
    from rag.retriever import retrieve_documents
    print("\n--- NEW CHAT REQUEST ---")
    question = (req.question or "").strip()
    if not question:
        return {"answer": "Please enter a question."}

    try:
        q = question.lower()
        # 1. Image Generation Check
        if any(word in q for word in ["image", "draw", "create", "generate", "picture", "visualize"]):
            print("  > Mode: Image Generation")
            import urllib.parse
            # Clean prompt using word boundaries to avoid cutting words like 'sofa'
            prompt = re.sub(r'\b(image|draw|create|generate|picture|visualize|please|a|an|the)\b', '', q, flags=re.IGNORECASE).strip()
            # Strip trailing punctuation/slashes that break URLs
            prompt = re.sub(r'[^a-zA-Z0-9\s]', '', prompt).strip()
            
            encoded_prompt = urllib.parse.quote(prompt)
            raw_url = f"https://image.pollinations.ai/prompt/{encoded_prompt}?width=1024&height=1024&nologo=true"
            
            # Fetch and encode to Base64 to bypass all browser blocks
            try:
                async with httpx.AsyncClient() as client:
                    resp = await client.get(raw_url, timeout=15.0)
                    b64_data = base64.b64encode(resp.content).decode('utf-8')
                    image_url = f"data:image/jpeg;base64,{b64_data}"
            except Exception as e:
                print(f"  > Image Fetch Error: {e}")
                image_url = raw_url # Fallback to raw URL

            return {
                "answer": f"I have generated an image of '{prompt}' for you:",
                "image_url": image_url
            }

        # 2. RAG Retrieval
        print(f"  > Searching documents for: '{question}'")
        try:
            # Add a timeout to the search to prevent hanging
            context = await asyncio.wait_for(
                asyncio.to_thread(retrieve_documents, question, k=3),
                timeout=10.0
            )
            print("  > RAG Retrieval successful.")
        except Exception as e:
            print(f"  > RAG Warning: {e}")
            context = "No additional context available."

        # 3. LLM Generation
        print("  > Initializing Groq LLM...")
        llm = get_llm()
        
        language_lookup = {code: name for name, code in SUPPORTED_LANGUAGES.items()}
        language_name = language_lookup.get(req.target_language, "English")
        
        system_prompt = (
            "You are a helpful AI Assistant. "
            "Answer the question based on the provided context. "
            f"Respond in {language_name}.\n\n"
            f"Context:\n{context}"
        )
        
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=question)
        ]
        
        print("  > Invoking LLM (ainvoke)...")
        response = await llm.ainvoke(messages)
        answer = response.content.strip()
        print("  > Response generated successfully.")
        
        return {"answer": answer}

    except Exception as e:
        print(f"  !!! CHAT ERROR: {str(e)}")
        return {"answer": f"Sorry, I encountered an error: {str(e)}"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("server:app", host="0.0.0.0", port=8000, reload=False)
