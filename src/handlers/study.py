import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, ConversationHandler

# Conversation states
CHOOSING_COURSE, CHOOSING_TOPIC, STUDYING = range(6, 9)

logger = logging.getLogger(__name__)

class StudyHandler:
    """Handles study mode functionality"""
    
    def __init__(self, data_loader, session_db):
        self.data = data_loader
        self.db = session_db
    
    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Start study mode"""
        user_id = update.effective_user.id
        
        if not self.data.has_knowledge_base():
            await update.message.reply_text(
                "❌ No knowledge base found.\n"
                "Add a `knowledge_base.json` file to the data folder."
            )
            return ConversationHandler.END
        
        # Build course keyboard
        keyboard = []
        for course_name in self.data.knowledge_base.keys():
            topics = self.data.knowledge_base[course_name]
            if isinstance(topics, dict):
                count = len(topics)
                keyboard.append([
                    InlineKeyboardButton(
                        f"📚 {course_name} ({count} topics)",
                        callback_data=f"course_{course_name}"
                    )
                ])
        keyboard.append([InlineKeyboardButton("❌ Cancel", callback_data="cancel_study")])
        
        await update.message.reply_text(
            "📖 *Study Mode*\n\n"
            "Browse concepts, memorize, and learn!\n\n"
            "Choose a course:",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'
        )
        return CHOOSING_COURSE
    
    async def choose_course(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle course selection"""
        query = update.callback_query
        await query.answer()
        
        if query.data == "cancel_study":
            await query.edit_message_text("📖 Study mode cancelled. /quiz or /study anytime!")
            return ConversationHandler.END
        
        course = query.data.replace("course_", "")
        context.user_data['study_course'] = course
        topics = self.data.knowledge_base.get(course, {})
        
        if not isinstance(topics, dict):
            await query.edit_message_text(f"❌ No topics found for {course}")
            return ConversationHandler.END
        
        # Build topic keyboard
        keyboard = []
        for idx, topic_name in enumerate(topics.keys()):
            name_display = topic_name.replace('_', ' ').title()
            keyboard.append([
                InlineKeyboardButton(
                    f"📝 {idx+1}. {name_display}",
                    callback_data=f"topic_{idx}"
                )
            ])
        keyboard.append([InlineKeyboardButton("⬅️ Back to Courses", callback_data="back_to_courses")])
        
        await query.edit_message_text(
            f"📚 *{course}*\n"
            f"📖 {len(topics)} topics available\n\n"
            f"Select a topic to study:",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'
        )
        return CHOOSING_TOPIC
    
    async def choose_topic(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle topic selection"""
        query = update.callback_query
        await query.answer()
        
        if query.data == "back_to_courses":
            return await self.start(update, context)
        
        user_id = query.from_user.id
        course = context.user_data.get('study_course')
        
        if not course:
            await query.edit_message_text("❌ Error. Please start over with /study")
            return ConversationHandler.END
        
        topics = self.data.knowledge_base.get(course, {})
        if not isinstance(topics, dict):
            await query.edit_message_text(f"❌ No topics found for {course}")
            return ConversationHandler.END
        
        # Get topic data
        idx = int(query.data.replace("topic_", ""))
        topic_name = list(topics.keys())[idx]
        topic_data = topics[topic_name]
        name_display = topic_name.replace('_', ' ').title()
        total = len(topics)
        
        # Build content
        text = f"📚 *{course}*\n"
        text += f"📝 Topic {idx+1}/{total}\n\n"
        text += f"━━━━━━━━━━━━━━━━━━━━\n"
        text += f"📝 *{name_display}*\n"
        text += f"━━━━━━━━━━━━━━━━━━━━\n\n"
        
        if topic_data.get('concept'):
            text += f"💡 *Concept:*\n{topic_data['concept']}\n\n"
        if topic_data.get('details'):
            text += f"📖 *Detailed Explanation:*\n{topic_data['details']}\n\n"
        if topic_data.get('real_world'):
            text += f"🌍 *Real-World Examples:*\n{topic_data['real_world']}\n\n"
        if topic_data.get('memory_tricks'):
            text += f"🧠 *Memory Tricks:*\n{topic_data['memory_tricks']}\n\n"
        if topic_data.get('exam_tips'):
            text += f"⚠️ *Exam Tips & Traps:*\n{topic_data['exam_tips']}\n\n"
        if topic_data.get('related'):
            text += f"🔗 *Related Topics:*\n{topic_data['related']}"
        
        # Build navigation buttons
        keyboard = []
        nav_row = []
        if idx > 0:
            nav_row.append(InlineKeyboardButton("◀️ Previous", callback_data=f"topic_{idx-1}"))
        if idx < total - 1:
            nav_row.append(InlineKeyboardButton("Next ▶️", callback_data=f"topic_{idx+1}"))
        if nav_row:
            keyboard.append(nav_row)
        
        keyboard.append([InlineKeyboardButton("📋 Topic List", callback_data="back_to_topics")])
        keyboard.append([InlineKeyboardButton("📚 Change Course", callback_data="back_to_courses")])
        
        await query.edit_message_text(
            text,
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'
        )
        return STUDYING
    
    async def back_to_topics(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Go back to topic list"""
        query = update.callback_query
        await query.answer()
        
        # Get course from context
        course = context.user_data.get('study_course')
        if not course:
            await query.edit_message_text("❌ Error. Please start over with /study")
            return ConversationHandler.END
        
        # Rebuild topic list
        topics = self.data.knowledge_base.get(course, {})
        if not isinstance(topics, dict):
            await query.edit_message_text(f"❌ No topics found for {course}")
            return ConversationHandler.END
        
        keyboard = []
        for idx, topic_name in enumerate(topics.keys()):
            name_display = topic_name.replace('_', ' ').title()
            keyboard.append([
                InlineKeyboardButton(
                    f"📝 {idx+1}. {name_display}",
                    callback_data=f"topic_{idx}"
                )
            ])
        keyboard.append([InlineKeyboardButton("⬅️ Back to Courses", callback_data="back_to_courses")])
        
        await query.edit_message_text(
            f"📚 *{course}*\n"
            f"📖 {len(topics)} topics available\n\n"
            f"Select a topic to study:",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'
        )
        return CHOOSING_TOPIC
