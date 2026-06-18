import random
import json
import os
from typing import List, Tuple, Dict, Any

def shuffle_options(options: List[str]) -> Tuple[List[str], List[int]]:
    """Shuffle options and return shuffled list with original index mapping"""
    idxs = list(range(len(options)))
    random.shuffle(idxs)
    shuffled = [options[i] for i in idxs]
    return shuffled, idxs

def get_letter(index: int) -> str:
    """Convert index to letter (A, B, C, D...)"""
    return chr(65 + index)  # 65 = 'A'

def format_progress(current: int, total: int, width: int = 20) -> str:
    """Create a progress bar"""
    if total <= 0:
        return '░' * width
    filled = int(width * current / total)
    return '▓' * filled + '░' * (width - filled)

def load_json_files(directory: str) -> Dict[str, Any]:
    """Load all JSON files from a directory"""
    data = {}
    if not os.path.exists(directory):
        return data
    
    for filename in os.listdir(directory):
        if filename.endswith('.json'):
            try:
                with open(os.path.join(directory, filename), 'r', encoding='utf-8') as f:
                    content = json.load(f)
                    key = filename.replace('.json', '')
                    data[key] = content
                    print(f"✅ Loaded: {filename}")
            except json.JSONDecodeError as e:
                print(f"⚠️ Skipped {filename}: JSON Error - {e.msg}")
            except Exception as e:
                print(f"⚠️ Skipped {filename}: {e}")
    return data

def load_knowledge_base(filepath: str) -> Dict[str, Any]:
    """Load and format knowledge base from JSON"""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            kb = json.load(f)
        
        # Handle array format: [{"course_name": "...", "topics": {...}}]
        if isinstance(kb, list):
            new_kb = {}
            for item in kb:
                if isinstance(item, dict) and 'course_name' in item:
                    course = item['course_name']
                    topics = item.get('topics', {})
                    if isinstance(topics, dict):
                        new_kb[course] = topics
            kb = new_kb
        
        total = 0
        for course, topics in kb.items():
            if isinstance(topics, dict):
                total += len(topics)
        print(f"✅ Knowledge Base: {len(kb)} courses, {total} concepts")
        return kb if isinstance(kb, dict) else {}
    except FileNotFoundError:
        print("⚠️ knowledge_base.json not found - /study disabled")
        return {}
    except json.JSONDecodeError as e:
        print(f"❌ Invalid JSON in knowledge_base.json: {e}")
        return {}
