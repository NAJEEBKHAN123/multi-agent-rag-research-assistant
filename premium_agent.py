import asyncio
import logging
from dotenv import load_dotenv
from livekit.agents import JobContext, WorkerOptions, cli, llm, JobRequest
from livekit.agents import voice
from livekit.plugins import deepgram, openai, google
from rag.retriever import retrieve_documents

load_dotenv()

# Set up logging to see exactly what is happening
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("voice-agent")

async def entrypoint(ctx: JobContext):
    logger.info(f"Connecting to room {ctx.room.name}...")
    await ctx.connect()
    logger.info("Connected successfully!")

    # 1. Define the Agent
    agent = voice.Agent(
        instructions=(
            "You are a premium AI Research Assistant. "
            "You have access to the user's uploaded documents. "
            "Use the provided context to answer questions concisely. "
            "If you don't know something, say so."
        ),
        stt=deepgram.STT(),
        llm=google.LLM(model="gemini-1.5-flash"),
        tts=deepgram.TTS(),
    )

    # 2. Create the Session
    session = voice.AgentSession()

    @session.on("agent_speech_started")
    def on_speech_started():
        logger.info("AGENT STARTED SPEAKING")

    @session.on("agent_speech_finished")
    def on_speech_finished():
        logger.info("AGENT FINISHED SPEAKING")

    # 3. Handle RAG context with 6-Agent Pipeline
    @session.on("user_input_transcribed")
    async def on_user_speech(ev: voice.UserInputTranscribedEvent):
        query = ev.transcript
        if not query.strip():
            return
            
        logger.info(f"USER SPOKE: {query}") 
        
        # Give immediate verbal feedback
        session.generate_reply(user_input="Let me research that for you using my agent team...")
        
        try:
            from graph.workflow import build_workflow
            workflow_app = build_workflow()
            
            init_state = {
                "question": query,
                "plan": [],
                "search_queries": [],
                "research_notes": "",
                "draft_answer": "",
                "fact_check_result": "",
                "final_answer": "",
                "iteration": 0,
                "approved": False,
                "target_language": "English",
            }
            
            # Run the full pipeline
            result = await workflow_app.ainvoke(init_state)
            answer = result.get("final_answer") or result.get("draft_answer", "I'm sorry, I couldn't find a definitive answer.")
            
            # Add to history and speak
            session.history.append(role="assistant", text=answer)
            session.generate_reply()
            
        except Exception as e:
            logger.error(f"Error in agent pipeline: {e}")
            session.generate_reply(user_input="I encountered an error while researching. Please try again.")

    # 4. Start the Session
    await session.start(agent, room=ctx.room)
    await asyncio.sleep(2)
    
    logger.info("Sending Greeting...")
    session.generate_reply(user_input="Hello! I am your premium research assistant. How can I help you today?")

async def request_fnc(req: JobRequest):
    logger.info(f"Received job request for room {req.room.name}")
    await req.accept()

async def main():
    # Use AgentServer directly to bypass the CLI interactive hang
    from livekit.agents import AgentServer
    server = AgentServer.from_server_options(
        WorkerOptions(
            entrypoint_fnc=entrypoint,
            request_fnc=request_fnc # Explicitly accept jobs
        )
    )
    logger.info("Starting Agent Server manually...")
    await server.run()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
