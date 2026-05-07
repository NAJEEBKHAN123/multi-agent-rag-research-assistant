import asyncio
import os
from dotenv import load_dotenv
from livekit import api

load_dotenv()

async def main():
    url = os.getenv("LIVEKIT_URL")
    key = os.getenv("LIVEKIT_API_KEY")
    secret = os.getenv("LIVEKIT_API_SECRET")
    print(f"Connecting to {url}...")
    try:
        # Try to list rooms to check connection
        lkapi = api.LiveKitAPI(url, key, secret)
        rooms = await lkapi.room.list_rooms(api.ListRoomsRequest())
        print(f"Connected! Found {len(rooms.rooms)} rooms.")
        await lkapi.aclose()
    except Exception as e:
        print(f"Connection failed: {e}")

if __name__ == "__main__":
    asyncio.run(main())
