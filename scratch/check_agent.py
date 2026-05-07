import logging
from livekit.agents import cli, WorkerOptions, JobContext

logging.basicConfig(level=logging.INFO)

async def entrypoint(ctx: JobContext):
    logging.info("Entrypoint reached!")

if __name__ == "__main__":
    logging.info("Starting check...")
    # Just check if we can initialize the worker options
    opts = WorkerOptions(entrypoint_fnc=entrypoint)
    logging.info("Worker options initialized.")
