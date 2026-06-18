# 🎓 CS Exam Bot

A Telegram bot for computer science students to practice quizzes and study concepts. Created by **Abel Alene** [@xoiam](https://t.me/xoiam).

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://python.org)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

---

## ✨ Features

- 📝 **Quiz Mode** - Test yourself with multiple choice questions
- 📖 **Study Mode** - Browse and learn concepts with explanations
- 📚 **Multiple Question Banks** - Load any .json file as a question bank
- 🎯 **Category Filtering** - Focus on specific topics
- 📊 **Progress Tracking** - See your score and progress
- 💡 **Detailed Explanations** - Learn from your mistakes
- 🧠 **Memory Tricks** - Study mode includes memory aids

---

## 📸 Demo

```

User: /quiz

Bot: 📚 Select Question Bank:
[📝 Exam Questions (50)]
[📝 Practice Questions (30)]

User selects bank

Bot: 📂 Select Category:
[All] [Algorithms] [Data Structures]

User selects category

Bot: How many questions?
[10] [25] [50] [100] [Custom]

User: 25

Bot: ✅ 25 questions ready!
📝 Q1/25
❓ What is a linked list?
A) Linear data structure
B) Tree structure
C) Array-based
D) Graph structure

User: A

Bot: ✅ Correct!
Explanation: A linked list is a linear data structure...

```

---

## 📦 Quick Setup

### 1. Clone the repository

```bash
git clone https://github.com/Abel-alene/free-computer-science-Exit-Exam-practice.git
cd free-computer-science-Exit-Exam-practice
```

2. Install dependencies

```bash
pip install -r requirements.txt
```

3. Run setup

```bash
python setup.py
```

4. Start the bot

```bash
python run.py
```

---

🔧 What You Need

· Python 3.8+ installed
· Bot Token from @BotFather on Telegram

---

📁 Project Structure

```
csexit/
├── src/
│   ├── bot.py              # Main bot logic
│   ├── config.py           # Configuration loader
│   ├── database.py         # User sessions
│   ├── data/
│   │   └── loader.py       # Load JSON data
│   ├── handlers/
│   │   ├── quiz.py         # Quiz mode
│   │   └── study.py        # Study mode
│   └── utils/
│       └── helpers.py      # Helper functions
├── data/                   # Your JSON files go here
├── logs/                   # Auto-created
├── .env                    # Your bot token (created by setup)
├── requirements.txt
├── setup.py                # Interactive setup
├── run.py                  # Entry point
└── README.md
```

---

📚 Adding Your Own Questions

Question Bank Format (.json)

```json
[
  {
    "question": "What is a linked list?",
    "options": ["Linear data structure", "Tree structure", "Array-based", "Graph structure"],
    "correct": "Linear data structure",
    "category": "Data Structures",
    "difficulty": "easy",
    "explanation": "A linked list is a linear data structure..."
  }
]
```

Knowledge Base Format (for /study)

```json
[
  {
    "course_name": "Data Structures",
    "topics": {
      "arrays": {
        "concept": "Arrays store elements in contiguous memory.",
        "details": "O(1) access time, fixed size.",
        "real_world": "Shopping cart items, playlist tracks.",
        "memory_tricks": "Think of parking spots in a row.",
        "exam_tips": "Commonly asked about time complexity.",
        "related": "Linked Lists, Dynamic Arrays"
      }
    }
  }
]
```

Place any .json file in the data/ folder and it becomes a question bank!

---

📱 Commands

Command Description
/start Welcome message
/help Show help
/quiz Start a quiz
/study Study concepts
/cancel Cancel current session

---

🎯 Quiz Flow

1. /quiz → Choose question bank
2. Choose category (or "All")
3. Choose number of questions (10/25/50/100/custom)
4. Answer questions A/B/C/D
5. See explanation after each answer
6. Get final results with grade

---

🎯 Study Flow

1. /study → Choose a course
2. Choose a topic
3. Read concept, details, examples, memory tricks
4. Navigate with ◀️ ▶️ buttons
5. Browse all topics in the course

---

📄 License

MIT License - Free to use and modify.

---

👤 Credits

Built by Abel Alene
Telegram: @xoiam
GitHub: xoiam

---

⭐ Star this repo if you find it useful!

```
# free-computer-science-Exit-Exam-practice
