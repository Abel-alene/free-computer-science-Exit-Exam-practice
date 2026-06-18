import json
import logging
from pathlib import Path
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

class SessionDatabase:
    """Simple JSON-based session storage for user quiz/study sessions"""
    
    def __init__(self, data_dir: Path):
        self.data_dir = data_dir
        self.sessions_file = data_dir / 'sessions.json'
        self.sessions: Dict[int, Dict[str, Any]] = {}
        self._load()
    
    def _load(self):
        """Load sessions from file"""
        try:
            if self.sessions_file.exists():
                with open(self.sessions_file, 'r', encoding='utf-8') as f:
                    # Convert string keys back to int
                    data = json.load(f)
                    self.sessions = {int(k): v for k, v in data.items()}
                logger.info(f"Loaded {len(self.sessions)} user sessions")
            else:
                self.sessions = {}
        except Exception as e:
            logger.error(f"Error loading sessions: {e}")
            self.sessions = {}
    
    def _save(self):
        """Save sessions to file"""
        try:
            with open(self.sessions_file, 'w', encoding='utf-8') as f:
                json.dump(self.sessions, f, indent=2, default=str)
        except Exception as e:
            logger.error(f"Error saving sessions: {e}")
    
    def get(self, user_id: int) -> Optional[Dict[str, Any]]:
        """Get session for a user"""
        return self.sessions.get(user_id)
    
    def set(self, user_id: int, data: Dict[str, Any]):
        """Set session for a user"""
        self.sessions[user_id] = data
        self._save()
    
    def update(self, user_id: int, **kwargs):
        """Update specific fields in a user's session"""
        if user_id not in self.sessions:
            self.sessions[user_id] = {}
        self.sessions[user_id].update(kwargs)
        self._save()
    
    def delete(self, user_id: int):
        """Delete a user's session"""
        if user_id in self.sessions:
            del self.sessions[user_id]
            self._save()
    
    def exists(self, user_id: int) -> bool:
        """Check if a user has a session"""
        return user_id in self.sessions
    
    def clear_all(self):
        """Clear all sessions"""
        self.sessions = {}
        self._save()

# Global instance (will be initialized in bot.py)
db = None
