import random
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, ConversationHandler

from src.utils.helpers import shuffle_options, get_letter, format_progress

logger = logging.getLogger(__name__)

# Conversation states
CHOOSING_BANK, CHOOSING_CATEGORY, CHOOSING_COUNT, CUSTOM_COUNT, ANSWERING, REVIEWING = range(6)

class QuizHandler:
    """Handles quiz mode functionality"""
    
    def __init__(self, data_loader, session_db):
        self.data = data_loader
        self.db = session_db
    
    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Start quiz mode"""
        user_id = update.effective_user.id
        
        # Initialize session
        self.db.set(user_id, {
            'bank': None,
            'category': 'All',
            'question_count': 10,
            'questions': [],
            'index': 0,
            'score': 0,
            'correct': 0,
            'wrong': 0
        })
        
        # Build keyboard with question banks
        keyboard = []
        for key, bank in self.data.question_banks.items():
            keyboard.append([
                InlineKeyboardButton(
                    f"{bank['name']} ({bank['count']})",
                    callback_data=f"bank_{key}"
                )
            ])
        keyboard.append([InlineKeyboardButton("❌ Cancel", callback_data="cancel")])
        
        msg = update.message if update.message else update.callback_query.message
        await msg.reply_text(
            "📚 *Select Question Bank:*",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'
        )
        return CHOOSING_BANK
    
    async def choose_bank(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle bank selection"""
        query = update.callback_query
        await query.answer()
        
        if query.data == "cancel":
            await query.edit_message_text("❌ Cancelled. Use /quiz to start again.")
            return ConversationHandler.END
        
        user_id = query.from_user.id
        bank_key = query.data.replace("bank_", "")
        
        # Update session
        self.db.update(user_id, bank=bank_key)
        context.user_data['bank_key'] = bank_key
        
        # Get categories
        bank = self.data.question_banks[bank_key]
        categories = self.data.get_categories(bank['questions'])
        
        # Build category keyboard
        keyboard = [[InlineKeyboardButton("📚 All Categories", callback_data="cat_All")]]
        row = []
        for i, cat in enumerate(categories):
            row.append(InlineKeyboardButton(f"📂 {cat}", callback_data=f"cat_{i}"))
            if len(row) == 2:
                keyboard.append(row)
                row = []
        if row:
            keyboard.append(row)
        keyboard.append([InlineKeyboardButton("⬅️ Back", callback_data="back_to_banks")])
        
        await query.edit_message_text(
            f"📚 *{bank['name']}*\n\nSelect Category:",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'
        )
        return CHOOSING_CATEGORY
    
    async def choose_category(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle category selection"""
        query = update.callback_query
        await query.answer()
        
        if query.data == "back_to_banks":
            return await self.start(update, context)
        
        user_id = query.from_user.id
        bank_key = context.user_data.get('bank_key')
        bank = self.data.question_banks[bank_key]
        categories = self.data.get_categories(bank['questions'])
        
        # Get category
        if query.data == "cat_All":
            category = "All"
        else:
            idx = int(query.data.replace("cat_", ""))
            category = categories[idx]
        
        self.db.update(user_id, category=category)
        
        # Build count keyboard
        keyboard = [
            [InlineKeyboardButton("🔟 10", callback_data="cnt_10"),
             InlineKeyboardButton("💪 25", callback_data="cnt_25")],
            [InlineKeyboardButton("🎯 50", callback_data="cnt_50"),
             InlineKeyboardButton("🔥 100", callback_data="cnt_100")],
            [InlineKeyboardButton("✏️ Custom", callback_data="cnt_custom")],
            [InlineKeyboardButton("⬅️ Back", callback_data="back_to_cats")]
        ]
        
        await query.edit_message_text(
            f"📂 *{category}*\n\nHow many questions?",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'
        )
        return CHOOSING_COUNT
    
    async def set_count(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle question count selection"""
        query = update.callback_query
        await query.answer()
        
        if query.data == "back_to_cats":
            return await self.choose_bank(update, context)
        
        user_id = query.from_user.id
        
        if query.data == "cnt_custom":
            await query.edit_message_text("✏️ Enter number (1-100):")
            return CUSTOM_COUNT
        
        count = int(query.data.replace("cnt_", ""))
        self.db.update(user_id, question_count=count)
        
        return await self.start_quiz(update, context)
    
    async def custom_count(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle custom question count"""
        user_id = update.effective_user.id
        
        try:
            count = int(update.message.text)
            if count < 1 or count > 100:
                await update.message.reply_text("❌ Please enter a number between 1 and 100:")
                return CUSTOM_COUNT
            self.db.update(user_id, question_count=count)
            return await self.start_quiz_message(update, context)
        except ValueError:
            await update.message.reply_text("❌ Please enter a valid number:")
            return CUSTOM_COUNT
    
    async def start_quiz(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Start the quiz from callback"""
        query = update.callback_query
        user_id = query.from_user.id
        session = self.db.get(user_id)
        
        if not session or session.get('bank') is None:
            session = self.db.get(user_id)
            if session:
                session['bank'] = context.user_data.get('bank_key')
                self.db.set(user_id, session)
        
        bank_key = session.get('bank')
        if not bank_key:
            await query.edit_message_text("❌ Error. Use /quiz to restart.")
            return ConversationHandler.END
        
        bank = self.data.question_banks.get(bank_key)
        if not bank:
            await query.edit_message_text("❌ Bank not found. Use /quiz to restart.")
            return ConversationHandler.END
        
        # Filter questions
        filtered = self.data.filter_questions(
            bank['questions'],
            session.get('category', 'All'),
            session.get('question_count', 10)
        )
        
        if not filtered:
            await query.edit_message_text("❌ No questions found in this category.")
            return ConversationHandler.END
        
        # Update session
        self.db.update(user_id, questions=filtered, index=0)
        
        await query.delete_message()
        await query.message.reply_text(f"✅ {len(filtered)} questions ready!\n")
        
        return await self.send_question(query.message, user_id)
    
    async def start_quiz_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Start quiz from message (custom count)"""
        user_id = update.effective_user.id
        session = self.db.get(user_id)
        
        if not session or session.get('bank') is None:
            session = self.db.get(user_id)
            if session:
                session['bank'] = context.user_data.get('bank_key')
                self.db.set(user_id, session)
        
        bank_key = session.get('bank')
        if not bank_key:
            await update.message.reply_text("❌ Error. Use /quiz to restart.")
            return ConversationHandler.END
        
        bank = self.data.question_banks.get(bank_key)
        if not bank:
            await update.message.reply_text("❌ Bank not found. Use /quiz to restart.")
            return ConversationHandler.END
        
        filtered = self.data.filter_questions(
            bank['questions'],
            session.get('category', 'All'),
            session.get('question_count', 10)
        )
        
        if not filtered:
            await update.message.reply_text("❌ No questions found.")
            return ConversationHandler.END
        
        self.db.update(user_id, questions=filtered, index=0)
        await update.message.reply_text(f"✅ {len(filtered)} questions ready!\n")
        
        return await self.send_question(update.message, user_id)
    
    async def send_question(self, message, user_id: int):
        """Send current question to user"""
        session = self.db.get(user_id)
        if not session:
            return ConversationHandler.END
        
        questions = session.get('questions', [])
        index = session.get('index', 0)
        
        if index >= len(questions):
            return await self.show_results(message, user_id)
        
        question = questions[index]
        shuffled, idxs = shuffle_options(question['options'])
        correct_letter = get_letter(idxs.index(question['options'].index(question['correct'])))
        
        # Store shuffled options and correct answer
        self.db.update(user_id, 
                       shuffled=shuffled,
                       answer=question['correct'],
                       correct_letter=correct_letter,
                       qdata=question)
        
        # Build keyboard
        keyboard = []
        row = []
        for i in range(len(shuffled)):
            row.append(InlineKeyboardButton(get_letter(i), callback_data=f"ans_{i}"))
            if len(row) == 2:
                keyboard.append(row)
                row = []
        if row:
            keyboard.append(row)
        keyboard.append([InlineKeyboardButton("❌ Quit", callback_data="quit")])
        
        total = len(questions)
        progress = format_progress(index + 1, total)
        
        text = f"📝 Q{index+1}/{total}\n[{progress}]\n\n"
        text += f"❓ {question['question']}\n\n"
        for i, opt in enumerate(shuffled):
            text += f"{get_letter(i)}) {opt}\n"
        text += f"\n📂 {question.get('category', 'N/A')} | 📊 {question.get('difficulty', 'N/A').title()}"
        
        await message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard))
        return ANSWERING
    
    async def check_answer(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Check user's answer"""
        query = update.callback_query
        await query.answer()
        
        if query.data == "quit":
            return await self.quit_quiz(update, context)
        
        user_id = query.from_user.id
        session = self.db.get(user_id)
        if not session:
            return ConversationHandler.END
        
        # Get user's answer
        selected_idx = int(query.data.replace("ans_", ""))
        user_answer = session.get('shuffled', [])[selected_idx]
        correct = session.get('answer')
        is_correct = user_answer == correct
        qdata = session.get('qdata', {})
        
        # Update score
        if is_correct:
            self.db.update(user_id, 
                          score=session.get('score', 0) + 1,
                          correct=session.get('correct', 0) + 1)
        else:
            self.db.update(user_id, wrong=session.get('wrong', 0) + 1)
        
        session = self.db.get(user_id)  # Refresh
        total = len(session.get('questions', []))
        is_last = session.get('index', 0) + 1 >= total
        
        # Show result
        icon = "✅" if is_correct else "❌"
        status = "Correct!" if is_correct else "Incorrect."
        
        result = f"📝 Q{session['index']+1}/{total}\n\n"
        result += f"❓ {qdata.get('question', '')}\n\n"
        result += f"{icon} {status}\n"
        result += f"Answer: {session.get('correct_letter', '')}) {correct}\n\n"
        result += f"💡 Explanation:\n{qdata.get('explanation', 'No explanation available')}\n\n"
        result += f"📊 Score: {session.get('score', 0)}/{session.get('index', 0) + 1}"
        
        next_text = "🏁 See Results" if is_last else "➡️ Next Question"
        keyboard = [[InlineKeyboardButton(next_text, callback_data="next")]]
        
        await query.edit_message_text(result, reply_markup=InlineKeyboardMarkup(keyboard))
        return REVIEWING
    
    async def next_question(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Move to next question"""
        query = update.callback_query
        await query.answer()
        
        user_id = query.from_user.id
        session = self.db.get(user_id)
        if not session:
            return ConversationHandler.END
        
        self.db.update(user_id, index=session.get('index', 0) + 1)
        
        return await self.send_question(query.message, user_id)
    
    async def show_results(self, message, user_id: int):
        """Show quiz results"""
        session = self.db.get(user_id)
        if not session:
            return ConversationHandler.END
        
        total = len(session.get('questions', []))
        score = session.get('score', 0)
        correct = session.get('correct', 0)
        wrong = session.get('wrong', total - correct)
        
        percentage = (score / total * 100) if total > 0 else 0
        
        if percentage >= 90:
            grade = "🌟 Excellent!"
        elif percentage >= 75:
            grade = "👏 Very Good!"
        elif percentage >= 60:
            grade = "👍 Good!"
        elif percentage >= 40:
            grade = "📚 Needs Work"
        else:
            grade = "💡 Keep Practicing"
        
        progress = format_progress(score, total)
        bank_key = session.get('bank', 'N/A')
        bank = self.data.question_banks.get(bank_key, {})
        
        result = f"🎯 *Quiz Completed!*\n\n"
        result += f"📊 Results:\n"
        result += f"✅ Correct: {correct}\n"
        result += f"❌ Wrong: {wrong}\n"
        result += f"📈 Score: {score}/{total} ({percentage:.1f}%)\n"
        result += f"[{progress}]\n\n"
        result += f"🏆 Grade: {grade}\n\n"
        result += f"📚 Bank: {bank.get('name', 'N/A')}\n"
        result += f"📂 Category: {session.get('category', 'N/A')}\n\n"
        result += f"⬆️ Scroll up to review!\n"
        result += f"/quiz to try again | /study to learn"
        
        await message.reply_text(result, parse_mode='Markdown')
        return ConversationHandler.END
    
    async def quit_quiz(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Quit quiz early"""
        query = update.callback_query
        await query.answer()
        
        user_id = query.from_user.id
        session = self.db.get(user_id)
        if session:
            score = session.get('score', 0)
            answered = session.get('index', 0)
            await query.edit_message_text(f"👋 Quiz ended. Score: {score}/{answered}\n/quiz to restart")
        else:
            await query.edit_message_text("👋 Quiz ended. /quiz to start again")
        
        return ConversationHandler.END
