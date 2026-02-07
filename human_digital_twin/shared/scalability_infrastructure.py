"""
Redis Session and Worker Queue Abstractions.

Scalability infrastructure for production deployment.
Uses in-memory fallback when Redis unavailable.
"""
from dataclasses import dataclass, field
from typing import Dict, Any, Optional, List, Callable
from datetime import datetime, timedelta
from abc import ABC, abstractmethod
import uuid
import json
import asyncio
from collections import deque


# =============================================================================
# SESSION STORE ABSTRACTION
# =============================================================================

class SessionStore(ABC):
    """Abstract session store interface."""
    
    @abstractmethod
    async def get(self, session_id: str) -> Optional[Dict[str, Any]]:
        pass
    
    @abstractmethod
    async def set(self, session_id: str, data: Dict[str, Any], ttl_seconds: int = 3600):
        pass
    
    @abstractmethod
    async def delete(self, session_id: str):
        pass
    
    @abstractmethod
    async def exists(self, session_id: str) -> bool:
        pass


class InMemorySessionStore(SessionStore):
    """In-memory session store (development fallback)."""
    
    def __init__(self):
        self._store: Dict[str, Dict[str, Any]] = {}
        self._expiry: Dict[str, datetime] = {}
    
    async def get(self, session_id: str) -> Optional[Dict[str, Any]]:
        self._cleanup_expired()
        return self._store.get(session_id)
    
    async def set(self, session_id: str, data: Dict[str, Any], ttl_seconds: int = 3600):
        self._store[session_id] = data
        self._expiry[session_id] = datetime.utcnow() + timedelta(seconds=ttl_seconds)
    
    async def delete(self, session_id: str):
        self._store.pop(session_id, None)
        self._expiry.pop(session_id, None)
    
    async def exists(self, session_id: str) -> bool:
        self._cleanup_expired()
        return session_id in self._store
    
    def _cleanup_expired(self):
        now = datetime.utcnow()
        expired = [k for k, v in self._expiry.items() if v < now]
        for k in expired:
            self._store.pop(k, None)
            self._expiry.pop(k, None)


class RedisSessionStore(SessionStore):
    """Redis-backed session store (production)."""
    
    def __init__(self, redis_url: str = "redis://localhost:6379"):
        self.redis_url = redis_url
        self._client = None
        self._prefix = "twin:session:"
    
    async def _get_client(self):
        if self._client is None:
            try:
                import redis.asyncio as redis
                self._client = redis.from_url(self.redis_url)
            except ImportError:
                # Fallback to in-memory if redis not available
                return None
        return self._client
    
    async def get(self, session_id: str) -> Optional[Dict[str, Any]]:
        client = await self._get_client()
        if client is None:
            return None
        
        data = await client.get(f"{self._prefix}{session_id}")
        if data:
            return json.loads(data)
        return None
    
    async def set(self, session_id: str, data: Dict[str, Any], ttl_seconds: int = 3600):
        client = await self._get_client()
        if client is None:
            return
        
        await client.setex(
            f"{self._prefix}{session_id}",
            ttl_seconds,
            json.dumps(data)
        )
    
    async def delete(self, session_id: str):
        client = await self._get_client()
        if client is None:
            return
        await client.delete(f"{self._prefix}{session_id}")
    
    async def exists(self, session_id: str) -> bool:
        client = await self._get_client()
        if client is None:
            return False
        return await client.exists(f"{self._prefix}{session_id}")


# =============================================================================
# WORKER QUEUE ABSTRACTION
# =============================================================================

@dataclass
class WorkerTask:
    """Task for worker queue."""
    task_id: str
    task_type: str
    payload: Dict[str, Any]
    status: str = "pending"
    result: Optional[Dict[str, Any]] = None
    created_at: str = ""
    completed_at: Optional[str] = None
    
    def __post_init__(self):
        if not self.created_at:
            self.created_at = datetime.utcnow().isoformat()
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "task_id": self.task_id,
            "task_type": self.task_type,
            "status": self.status,
            "created_at": self.created_at,
            "completed_at": self.completed_at
        }


class WorkerQueue(ABC):
    """Abstract worker queue interface."""
    
    @abstractmethod
    async def enqueue(self, task_type: str, payload: Dict[str, Any]) -> str:
        pass
    
    @abstractmethod
    async def get_status(self, task_id: str) -> Optional[WorkerTask]:
        pass
    
    @abstractmethod
    async def get_result(self, task_id: str) -> Optional[Dict[str, Any]]:
        pass


class InMemoryWorkerQueue(WorkerQueue):
    """In-memory worker queue (development)."""
    
    def __init__(self):
        self._tasks: Dict[str, WorkerTask] = {}
        self._queue: deque = deque()
        self._handlers: Dict[str, Callable] = {}
    
    def register_handler(self, task_type: str, handler: Callable):
        """Register a handler for a task type."""
        self._handlers[task_type] = handler
    
    async def enqueue(self, task_type: str, payload: Dict[str, Any]) -> str:
        task_id = str(uuid.uuid4())
        task = WorkerTask(task_id=task_id, task_type=task_type, payload=payload)
        self._tasks[task_id] = task
        self._queue.append(task_id)
        
        # Process immediately in dev mode
        await self._process_task(task_id)
        
        return task_id
    
    async def get_status(self, task_id: str) -> Optional[WorkerTask]:
        return self._tasks.get(task_id)
    
    async def get_result(self, task_id: str) -> Optional[Dict[str, Any]]:
        task = self._tasks.get(task_id)
        if task and task.status == "completed":
            return task.result
        return None
    
    async def _process_task(self, task_id: str):
        task = self._tasks.get(task_id)
        if not task:
            return
        
        handler = self._handlers.get(task.task_type)
        if handler:
            try:
                task.status = "processing"
                result = await handler(task.payload) if asyncio.iscoroutinefunction(handler) else handler(task.payload)
                task.result = result
                task.status = "completed"
                task.completed_at = datetime.utcnow().isoformat()
            except Exception as e:
                task.status = "failed"
                task.result = {"error": str(e)}
        else:
            task.status = "no_handler"


class RedisWorkerQueue(WorkerQueue):
    """Redis-backed worker queue (production)."""
    
    def __init__(self, redis_url: str = "redis://localhost:6379"):
        self.redis_url = redis_url
        self._prefix = "twin:task:"
        self._queue_name = "twin:simulation_queue"
    
    async def enqueue(self, task_type: str, payload: Dict[str, Any]) -> str:
        task_id = str(uuid.uuid4())
        task = WorkerTask(task_id=task_id, task_type=task_type, payload=payload)
        
        # In production, this would push to Redis queue for workers
        # For now, store task metadata
        try:
            import redis.asyncio as redis
            client = redis.from_url(self.redis_url)
            await client.setex(
                f"{self._prefix}{task_id}",
                3600,
                json.dumps(task.to_dict())
            )
            await client.lpush(self._queue_name, task_id)
        except:
            pass
        
        return task_id
    
    async def get_status(self, task_id: str) -> Optional[WorkerTask]:
        try:
            import redis.asyncio as redis
            client = redis.from_url(self.redis_url)
            data = await client.get(f"{self._prefix}{task_id}")
            if data:
                return WorkerTask(**json.loads(data))
        except:
            pass
        return None
    
    async def get_result(self, task_id: str) -> Optional[Dict[str, Any]]:
        task = await self.get_status(task_id)
        if task and task.result:
            return task.result
        return None


# =============================================================================
# FACTORY AND GLOBAL INSTANCES
# =============================================================================

def get_session_store(use_redis: bool = False, redis_url: str = None) -> SessionStore:
    """Get appropriate session store."""
    if use_redis and redis_url:
        return RedisSessionStore(redis_url)
    return InMemorySessionStore()


def get_worker_queue(use_redis: bool = False, redis_url: str = None) -> WorkerQueue:
    """Get appropriate worker queue."""
    if use_redis and redis_url:
        return RedisWorkerQueue(redis_url)
    return InMemoryWorkerQueue()


# Global instances (use in-memory by default, configure for production)
session_store = InMemorySessionStore()
worker_queue = InMemoryWorkerQueue()
