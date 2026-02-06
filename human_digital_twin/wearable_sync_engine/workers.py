"""
Background workers for syncing wearable data.
Handles polling from real APIs or running the simulator for Sandbox.
"""
import asyncio
from typing import Dict, Optional
from .simulator import simulator

class SyncWorker:
    def __init__(self, provider: str, connection_id: str):
        self.provider = provider
        self.connection_id = connection_id
        self._running = False
        
    async def start(self):
        """Start the sync worker."""
        self._running = True
        if self.provider == "sandbox":
            # Start the simulator module
            simulator.start()
        else:
            # For real providers, we would start an asyncio task to poll their API
            # For this MVP, we might fallback to simulator or do nothing
            pass
            
    async def stop(self):
        """Stop the sync worker."""
        self._running = False
        if self.provider == "sandbox":
            simulator.stop()
            
    def get_latest_data(self):
        """Get the most recent fetched/simulated data."""
        if self.provider == "sandbox":
            return simulator.get_current_vitals()
        
        # Fallback for real providers if not implemented yet
        return None
