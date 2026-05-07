import asyncio
import logging
import os
from dotenv import load_dotenv
from livekit.agents import JobContext, WorkerOptions, cli, JobRequest
from livekit.agents.voice import Agent, AgentSession
from livekit.plugins import deepgram, openai
from rag.retriever import retrieve_documents

load_dotenv()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("voice-agent")


async def entrypoint(ctx: JobContext):
    await ctx.connect()
    logger.info(f"Connected to room: {ctx.room.name}")

    agent = Agent(
        instructions=(
            "You are a helpful research assistant. "
            "Keep answers short, clear, and conversational. "
            "Speak naturally as a human would."
        ),
        stt=deepgram.STT(model="nova-3", smart_format=True),
        llm=openai.LLM(model="gpt-4o-mini"),
        tts=deepgram.TTS(model="aura-2-thalia-en"),
    )

    session = AgentSession()

    @session.on("agent_speech_started")
    def on_agent_started():
        logger.info("🔊 Agent is SPEAKING...")

    @session.on("agent_speech_finished")
    def on_agent_finished():
        logger.info("✅ Agent finished speaking")

    @session.on("user_input_transcribed")
    def on_user_speech(ev):
        query = ev.transcript
        logger.info(f"🎤 User said: '{query}'")

        # Retrieve relevant documents for context
        try:
            context = retrieve_documents(query, k=3)
            if context and "No relevant" not in context:
                session.history.append(
                    role="system",
                    text=f"Relevant document context:\n{context}"
                )
                logger.info("📚 Added document context to session")
        except Exception as e:
            logger.warning(f"RAG retrieval skipped: {e}")

        # Generate the agent's reply
        session.generate_reply()

    # Start the session - keep alive even if user disconnects temporarily
    await session.start(
        agent=agent,
        room=ctx.room,
        room_input_options={"close_on_disconnect": False}
    )

    await asyncio.sleep(1)
    logger.info("✅ Agent is ready and listening!")

    # Send a greeting
    session.generate_reply(
        user_input="Hello! I am your AI research assistant. How can I help you today?"
    )


async def request_fnc(req: JobRequest):
    logger.info(f"📥 Job request for room: {req.room.name}")
    await req.accept()


if __name__ == "__main__":
    cli.run_app(WorkerOptions(
        entrypoint_fnc=entrypoint,
        request_fnc=request_fnc,
        agent_name="rag-voice-agent",
    ))