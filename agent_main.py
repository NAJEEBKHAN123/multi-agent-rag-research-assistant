import asyncio
import logging
import os
from dotenv import load_dotenv
from livekit import rtc
from livekit.agents import JobContext, WorkerOptions, cli, JobRequest
from livekit.agents import voice
from livekit.agents import llm as lk_llm
from livekit.plugins import deepgram, openai
from rag.retriever import retrieve_documents
import threading
import uvicorn
from server import app as api_app

load_dotenv()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("voice-agent")


# ---------------------------------------------------------------------------
# RAG-Enhanced Voice Agent
# ---------------------------------------------------------------------------

class RAGAgent(voice.Agent):
    """
    Voice agent with RAG integration for research assistance.
    """
    
    def __init__(self, room: rtc.Room) -> None:
        super().__init__(
            instructions=(
                "You are a knowledgeable and helpful AI Research Assistant. "
                "You have extensive knowledge about many topics. "
                "Always provide detailed and informative answers to user questions. "
                "If relevant research context is provided below, use it to enhance your answer. "
                "If no context is provided, confidently answer from your own knowledge. "
                "Never say you have limited information - just answer the question directly. "
                "Be thorough, helpful, and conversational."
            ),
        )
        self._room = room
    
    async def on_user_turn_completed(
        self,
        chat_ctx: lk_llm.ChatContext,
        new_message: lk_llm.ChatMessage,
    ) -> None:
        """Inject RAG context by modifying the existing system message."""
        try:
            # Extract user query from message content
            query = ""
            if hasattr(new_message, 'content'):
                content = new_message.content
                if isinstance(content, list):
                    text_parts = []
                    for part in content:
                        if isinstance(part, str):
                            text_parts.append(part)
                        elif isinstance(part, dict) and 'text' in part:
                            text_parts.append(part['text'])
                        elif hasattr(part, 'text'):
                            text_parts.append(part.text)
                        elif hasattr(part, 'content'):
                            text_parts.append(str(part.content))
                    query = ' '.join(text_parts).strip()
                elif isinstance(content, str):
                    query = content.strip()
            
            if not query or len(query) < 3:
                return
            
            logger.info(f"🔍 Searching RAG for: {query[:100]}...")
            
            # Retrieve relevant documents
            context = await asyncio.to_thread(retrieve_documents, query, k=3)
            
            # Only inject if we found relevant content
            if context and "No relevant" not in context and len(context.strip()) > 10:
                # Truncate context to keep responses focused
                truncated_context = context[:800] if len(context) > 800 else context
                
                rag_text = (
                    f"\n\n📚 RELEVANT RESEARCH CONTEXT (use this to provide a detailed answer):\n"
                    f"{truncated_context}\n\n"
                    f"IMPORTANT: Use the above context to give a comprehensive answer. "
                    f"If the context is not relevant, just answer from your own knowledge."
                )
                
                # Get messages as a list
                messages = chat_ctx.messages
                if callable(messages):
                    messages = messages()
                
                # Look for existing system message to append to
                system_found = False
                for msg in messages:
                    if hasattr(msg, 'role') and msg.role == "system":
                        # Append RAG context to existing system message
                        if hasattr(msg, 'content') and isinstance(msg.content, list):
                            for part in msg.content:
                                if isinstance(part, dict) and 'text' in part:
                                    part['text'] += rag_text
                                    system_found = True
                                    break
                                elif hasattr(part, 'text'):
                                    part.text += rag_text
                                    system_found = True
                                    break
                        
                        if not system_found and isinstance(msg.content, list):
                            msg.content.append({"text": rag_text})
                            system_found = True
                        
                        if system_found:
                            break
                
                if system_found:
                    logger.info("📚 RAG context injected into conversation")
            else:
                logger.info("ℹ️ No relevant context - LLM will answer from general knowledge")
                
        except Exception as e:
            logger.warning(f"RAG retrieval/injection failed: {e}", exc_info=True)


# ---------------------------------------------------------------------------
# Main Entrypoint
# ---------------------------------------------------------------------------

async def entrypoint(ctx: JobContext):
    """
    Main entrypoint for the LiveKit voice agent.
    """
    logger.info(f"📞 Connecting to room: {ctx.room.name}")
    
    try:
        # Connect to the LiveKit room
        await ctx.connect()
        logger.info(f"✅ Connected to room: {ctx.room.name}")
        
        # Pre-warm the vector store in background
        logger.info("🔄 Pre-warming vector store...")
        asyncio.create_task(
            asyncio.to_thread(retrieve_documents, "initialize vector store")
        )
        
        # Create the RAG agent
        rag_agent = RAGAgent(room=ctx.room)
        
        # Create the voice assistant session with STT/LLM/TTS
        assistant = voice.AgentSession(
            stt=deepgram.STT(model="nova-2-general"),
            llm=openai.LLM(
                model="llama-3.3-70b-versatile",
                base_url="https://api.groq.com/openai/v1",
                api_key=os.getenv("GROQ_API_KEY"),
            ),
            tts=deepgram.TTS(
                model="aura-asteria-en",
                encoding="linear16",
                sample_rate=16000,
            ),
        )
        
        # Start the assistant with the agent and room
        await assistant.start(agent=rag_agent, room=ctx.room)
        logger.info("🎙️ Voice assistant is now listening...")
        
        # Send welcome message
        await asyncio.sleep(1.5)
        welcome_message = "Hello! I'm your AI Research Assistant. Ask me anything and I'll provide detailed answers!"
        await assistant.say(welcome_message)
        logger.info("👋 Greeting sent")
        
        logger.info("🤖 Assistant is ready and waiting for questions...")
        
    except Exception as e:
        logger.error(f"❌ Error in entrypoint: {e}", exc_info=True)
        raise


async def request_fnc(req: JobRequest):
    """
    Handle incoming job requests from LiveKit.
    """
    logger.info(f"📥 Incoming job for room: {req.room.name}")
    try:
        await req.accept()
        logger.info(f"✅ Accepted job for: {req.room.name}")
    except Exception as e:
        logger.error(f"❌ Failed to accept job: {e}")
        raise


def start_api_server():
    """Start the FastAPI server in a separate thread."""
    try:
        logger.info("🌐 Starting API server on port 8001...")
        uvicorn.run(
            api_app,
            host="0.0.0.0",
            port=8001,
            log_level="error",
            access_log=False
        )
    except Exception as e:
        logger.error(f"❌ API server error: {e}")


if __name__ == "__main__":
    logger.info("🚀 Starting Multi-Agent RAG Research Assistant...")
    logger.info(f"📋 LiveKit Agents version: 1.5.7")
    
    # Start API server in background thread
    api_thread = threading.Thread(
        target=start_api_server,
        daemon=True,
        name="api-server"
    )
    api_thread.start()
    logger.info("📡 API server thread started")
    
    # Start the LiveKit worker (main thread)
    try:
        cli.run_app(
            WorkerOptions(
                entrypoint_fnc=entrypoint,
                request_fnc=request_fnc,
            )
        )
    except KeyboardInterrupt:
        logger.info("🛑 Shutting down gracefully...")
    except Exception as e:
        logger.error(f"💥 Fatal error: {e}", exc_info=True)