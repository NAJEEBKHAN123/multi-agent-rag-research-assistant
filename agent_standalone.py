import asyncio
import logging
import os
from dotenv import load_dotenv
from livekit.agents import JobContext, JobRequest
from livekit.agents.voice import Agent, AgentSession
from livekit.plugins import deepgram, openai
from rag.retriever import retrieve_documents

load_dotenv()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("voice-agent")


async def entrypoint(ctx: JobContext):
    logger.info(f"✅ Connected to: {ctx.room.name}")
    await ctx.connect()

    agent = Agent(
        instructions="You are a helpful voice assistant. Keep answers short.",
        stt=deepgram.STT(model="nova-3"),
        llm=openai.LLM(model="gpt-4o-mini"),
        tts=deepgram.TTS(model="aura-2-thalia-en"),
    )

    session = AgentSession()

    @session.on("user_input_transcribed")
    def on_speech(ev):
        query = ev.transcript
        logger.info(f"🎤 User: {query}")
        session.generate_reply()

    await session.start(agent=agent, room=ctx.room)
    logger.info("Agent ready!")
    
    await asyncio.sleep(2)
    session.generate_reply(user_input="Hello! How can I help you?")


async def main():
    from livekit.agents.worker import Worker
    from livekit.agents import WorkerOptions
    
    worker = Worker(WorkerOptions(
        entrypoint_fnc=entrypoint,
        agent_name="rag-voice-agent",
    ))
    
    await worker.run()


if __name__ == "__main__":
    asyncio.run(main())