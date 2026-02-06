"""
Wearable Device Manager
Handles device connection sessions and coordinates sync workers.
"""
import asyncio
from typing import Dict, Optional
from .workers import SyncWorker

class DeviceManager:
    def __init__(self):
        self._active_worker: Optional[SyncWorker] = None
        self._device_info: Optional[Dict[str, str]] = None
        
    def connect_device(self, provider: str, connection_id: str) -> bool:
        """
        Connect a new device and start sync worker.
        Note: This is non-async in the singleton pattern for now to simplify router call,
        but internally it manages the worker state.
        The worker.start() is async, so we might need to handle it carefully.
        For Sandbox simulator, start() is synchronous enough (just setting flags).
        """
        if self._active_worker:
            # disconnect existing
            asyncio.create_task(self._active_worker.stop())

        self._active_worker = SyncWorker(provider, connection_id)
        self._device_info = {
            "provider": provider,
            "device_id": connection_id,
            "status": "connected"
        }
        
        # Fire and forget start (or await if we change signature)
        # Using create_task to run start() which might have async polling loops
        loop = asyncio.get_event_loop()
        if loop.is_running():
            loop.create_task(self._active_worker.start())
        else:
            # Should not happen in FastAPI app
            asyncio.run(self._active_worker.start())
            
        return True

    def disconnect_device(self) -> bool:
        """Disconnect the current device."""
        if self._active_worker:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                loop.create_task(self._active_worker.stop())
            self._active_worker = None
            
        self._device_info = None
        return True

    def get_device_status(self) -> Dict[str, str]:
        """Get connection status."""
        if not self._device_info:
            return {"status": "disconnected"}
        return self._device_info

    def get_live_data(self):
        """Get live data from the active worker."""
        if not self._active_worker:
            return None
        return self._active_worker.get_latest_data()

# Global singleton
device_manager = DeviceManager()
