# agent.py - Create this file in your root directory
import asyncio
import logging
import os
from dotenv import load_dotenv
from livekit.agents import JobContext, WorkerOptions, JobRequest
from livekit.agents import voice
from livekit.plugins import deepgram, google
from rag.retriever import retrieve_documents

load_dotenv()

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("voice-agent")

import urllib.parse
import json
from livekit.agents import llm



class AssistantFnc(llm.FncCtx):
    def __init__(self, session: voice.AgentSession):
        super().__init__()
        self.session = session

    @llm.ai_callable(description="Generate an image based on a user's prompt. Call this whenever the user asks to create, draw, or visualize something.")
    async def generate_image(self, prompt: str):
        logger.info(f"Generating image for: {prompt}")
        encoded_prompt = urllib.parse.quote(prompt)
        image_url = f"https://image.pollinations.ai/prompt/{encoded_prompt}?width=1024&height=1024&nologo=true"
        
        # Send image URL to frontend via Data Channel
        if self.session.room:
            await self.session.room.local_participant.publish_data(
                json.dumps({"type": "image", "url": image_url}).encode('utf-8'),
                topic="assistant_data"
            )
        return f"Image generated: {image_url}. I have sent it to the user's screen."

async def entrypoint(ctx: JobContext):
    logger.info(f"Connecting to room {ctx.room.name}...")
    await ctx.connect()
    logger.info("Connected successfully!")

    # Create the Session first so we can use it in FncCtx
    session = voice.AgentSession()

    # Define the Agent
    agent = voice.Agent(
        instructions=(
            "You are a premium AI Research Assistant. "
            "You have access to the user's uploaded documents. "
            "Use the provided context to answer questions concisely. "
            "If the user asks to generate or draw an image, call the 'generate_image' tool. "
            "When calling the tool, just say 'I am generating that image for you now.' "
            "Do NOT read out the image URL. "
            "You also handle text messages sent by the user."
        ),
        stt=deepgram.STT(),
        llm=google.LLM(model="gemini-flash-latest"),
        tts=deepgram.TTS(),
        fnc_ctx=AssistantFnc(session)
    )

    @session.on("agent_speech_started")
    def on_speech_started():
        logger.info("AGENT STARTED SPEAKING")

    @session.on("agent_speech_finished")
    def on_speech_finished():
        logger.info("AGENT FINISHED SPEAKING")

    # Handle RAG context for voice input
    @session.on("user_input_transcribed")
    async def on_user_speech(ev: voice.UserInputTranscribedEvent):
        query = ev.transcript.strip()
        if not query:
            return
            
        logger.info(f"USER SPOKE: {query}") 
        
        # Immediate feedback can be added here if desired
        # session.generate_reply(user_input="Let me look into that...")

        try:
            context = retrieve_documents(query, k=3)
            if context and "No relevant documents found" not in context:
                session.history.append(
                    role="system",
                    text=f"Relevant context from documents:\n{context}"
                )
            session.generate_reply()
        except Exception as e:
            logger.error(f"Error in on_user_speech: {e}")
            session.generate_reply(user_input="I encountered an error processing your request.")

    # Handle incoming text messages from frontend (Text-to-Voice)
    @ctx.room.on("data_received")
    async def on_data_received(data: bytes, participant, kind, topic):
        if topic == "user_text":
            try:
                payload = json.loads(data.decode('utf-8'))
                text = payload.get("text", "")
                if text:
                    logger.info(f"USER TEXT: {text}")
                    # Process as if the user spoke it
                    context = retrieve_documents(text, k=3)
                    if context and "No relevant documents found" not in context:
                        session.history.append(
                            role="system",
                            text=f"Relevant context from documents:\n{context}"
                        )
                    session.generate_reply(user_input=text)
            except Exception as e:
                logger.error(f"Error processing text data: {e}")

    # Start the Session
    await session.start(agent, room=ctx.room)
    await asyncio.sleep(2)
    
    logger.info("Sending Greeting...")
    session.generate_reply(
        user_input="Hello! I am your premium research assistant. How can I help you today?"
    )

async def request_fnc(req: JobRequest):
    logger.info(f"Received job request for room {req.room.name}")
    await req.accept()

if __name__ == "__main__":
    # Set the room name to match what server.py creates
    os.environ["LIVEKIT_ROOM_NAME"] = "voice_research_room"
    
    # Use CLI to run the worker
    from livekit.agents import cli
    cli.run_app(
        WorkerOptions(
            entrypoint_fnc=entrypoint,
            request_fnc=request_fnc,
        )
    )