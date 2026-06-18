import json
import os
import logging
from typing import Dict, List, Any

logger = logging.getLogger(__name__)

class DataLoader:
    """Load and manage question banks and knowledge base"""
    
    def __init__(self, data_dir: str):
        self.data_dir = data_dir
        self.question_banks = {}
        self.knowledge_base = {}
        self.load_all()
    
    def load_all(self):
        """Load all data from data directory"""
        self.load_question_banks()
        self.load_knowledge_base()
    
    def load_question_banks(self):
        """Load all JSON files as question banks"""
        if not os.path.exists(self.data_dir):
            os.makedirs(self.data_dir, exist_ok=True)
            return
        
        for filename in os.listdir(self.data_dir):
            if filename.endswith('.json') and filename != 'knowledge_base.json':
                filepath = os.path.join(self.data_dir, filename)
                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                    
                    if isinstance(data, list) and len(data) > 0 and isinstance(data[0], dict):
                        key = filename.replace('.json', '')
                        name = key.replace('_', ' ').title()
                        self.question_banks[key] = {
                            'name': f"📝 {name}",
                            'questions': data,
                            'count': len(data),
                            'file': filename
                        }
                        logger.info(f"Loaded {name}: {len(data)} questions")
                except json.JSONDecodeError as e:
                    logger.warning(f"Skipped {filename}: JSON Error - {e.msg}")
                except Exception as e:
                    logger.warning(f"Skipped {filename}: {e}")
    
    def load_knowledge_base(self):
        """Load knowledge base for study mode"""
        filepath = os.path.join(self.data_dir, 'knowledge_base.json')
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
            self.knowledge_base = kb if isinstance(kb, dict) else {}
            logger.info(f"Knowledge Base: {len(self.knowledge_base)} courses, {total} concepts")
        except FileNotFoundError:
            logger.warning("knowledge_base.json not found - /study disabled")
            self.knowledge_base = {}
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in knowledge_base.json: {e}")
            self.knowledge_base = {}
    
    def get_categories(self, questions: List[Dict]) -> List[str]:
        """Get unique categories from questions"""
        cats = set(q.get('category', 'General') for q in questions)
        return sorted(cats) if cats else ['General']
    
    def filter_questions(self, questions: List[Dict], category: str = 'All', count: int = 10) -> List[Dict]:
        """Filter questions by category and limit count"""
        import random
        filtered = questions.copy()
        if category and category != 'All':
            filtered = [q for q in filtered if q.get('category', '') == category]
        if not filtered:
            return []
        random.shuffle(filtered)
        return filtered[:min(count, len(filtered))]
    
    def get_total_questions(self) -> int:
        """Get total questions across all banks"""
        return sum(b['count'] for b in self.question_banks.values())
    
    def get_bank_count(self) -> int:
        """Get number of question banks"""
        return len(self.question_banks)
    
    def has_knowledge_base(self) -> bool:
        """Check if knowledge base exists"""
        return bool(self.knowledge_base)
