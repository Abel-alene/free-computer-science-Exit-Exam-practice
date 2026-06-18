import logging
from telegram import Update
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ConversationHandler, ContextTypes

from src.config import config
from src.database import SessionDatabase
from src.data.loader import DataLoader
from src.handlers.quiz import QuizHandler, CHOOSING_BANK, CHOOSING_CATEGORY, CHOOSING_COUNT, CUSTOM_COUNT, ANSWERING, REVIEWING
from src.handlers.study import StudyHandler, CHOOSING_COURSE, CHOOSING_TOPIC, STUDYING

logger = logging.getLogger(__name__)

class CSExamBot:
    """Main bot class for CS Exam Bot"""
    
    def __init__(self):
        self.config = config
        self.config.setup_directories()
        
        # Initialize data loader
        self.data = DataLoader(str(self.config.DATA_DIR))
        
        # Initialize database
        self.db = SessionDatabase(self.config.DATA_DIR)
        
        # Initialize handlers
        self.quiz = QuizHandler(self.data, self.db)
        self.study = StudyHandler(self.data, self.db)
        
        self.app = None
    
    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /start command"""
        user_id = update.effective_user.id
        user_name = update.effective_user.first_name
        
        total_q = self.data.get_total_questions()
        bank_count = self.data.get_bank_count()
        
        kb_info = ""
        if self.data.has_knowledge_base():
            kb_count = sum(len(v) for v in self.data.knowledge_base.values() if isinstance(v, dict))
            kb_info = f"🧠 Study Mode: {kb_count} concepts available\n"
        
        msg = (
            f"🎓 *Welcome {user_name}!*\n\n"
            f"📚 {total_q} questions in {bank_count} banks\n"
            f"{kb_info}\n"
            f"*Commands:*\n"
            f"📝 /quiz - Test yourself\n"
            f"📖 /study - Browse concepts\n"
            f"❓ /help - Help"
        )
        await update.message.reply_text(msg, parse_mode='Markdown')
    
    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /help command"""
        help_text = (
            "📖 *Available Commands:*\n\n"
            "📝 */quiz* - Start a quiz\n"
            "• Choose bank → category → count\n"
            "• Answer A/B/C/D\n"
            "• Read explanation\n"
            "• ➡️ Next when ready\n\n"
            "📖 */study* - Browse concepts\n"
            "• Choose course\n"
            "• Select topic\n"
            "• Read & memorize\n"
            "• Navigate with ◀️ ▶️\n\n"
            "💡 All Q&As stay visible - scroll up!\n\n"
            "📚 *Data Files:*\n"
            "Place .json files in the `data/` folder.\n"
            "Each file becomes a question bank."
        )
        await update.message.reply_text(help_text, parse_mode='Markdown')
    
    async def cancel(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /cancel command"""
        user_id = update.effective_user.id
        if self.db.exists(user_id):
            self.db.delete(user_id)
        await update.message.reply_text("🔄 Cancelled! Use /quiz or /study to start again.")
        return ConversationHandler.END
    
    def run(self):
        """Start the bot"""
        # Create application - simpler without custom request
        self.app = Application.builder().token(self.config.BOT_TOKEN).build()
        
        # ============ QUIZ CONVERSATION ============
        quiz_conv = ConversationHandler(
            entry_points=[CommandHandler('quiz', self.quiz.start)],
            states={
                CHOOSING_BANK: [
                    CallbackQueryHandler(self.quiz.choose_bank, pattern='^bank_'),
                    CallbackQueryHandler(lambda u,c: ConversationHandler.END, pattern='^cancel$')
                ],
                CHOOSING_CATEGORY: [
                    CallbackQueryHandler(self.quiz.choose_category, pattern='^cat_'),
                    CallbackQueryHandler(self.quiz.start, pattern='^back_to_banks$')
                ],
                CHOOSING_COUNT: [
                    CallbackQueryHandler(self.quiz.set_count, pattern='^cnt_'),
                    CallbackQueryHandler(self.quiz.choose_bank, pattern='^back_to_cats$')
                ],
                CUSTOM_COUNT: [
                    MessageHandler(filters.TEXT & ~filters.COMMAND, self.quiz.custom_count)
                ],
                ANSWERING: [
                    CallbackQueryHandler(self.quiz.check_answer, pattern='^ans_'),
                    CallbackQueryHandler(self.quiz.quit_quiz, pattern='^quit$')
                ],
                REVIEWING: [
                    CallbackQueryHandler(self.quiz.next_question, pattern='^next$')
                ]
            },
            fallbacks=[CommandHandler('cancel', self.cancel)],
            per_message=False
        )
        
        # ============ STUDY CONVERSATION ============
        study_conv = ConversationHandler(
            entry_points=[CommandHandler('study', self.study.start)],
            states={
                CHOOSING_COURSE: [
                    CallbackQueryHandler(self.study.choose_course, pattern='^course_'),
                    CallbackQueryHandler(lambda u,c: ConversationHandler.END, pattern='^cancel_study$')
                ],
                CHOOSING_TOPIC: [
                    CallbackQueryHandler(self.study.choose_topic, pattern='^topic_'),
                    CallbackQueryHandler(self.study.start, pattern='^back_to_courses$')
                ],
                STUDYING: [
                    CallbackQueryHandler(self.study.choose_topic, pattern='^topic_'),
                    CallbackQueryHandler(self.study.back_to_topics, pattern='^back_to_topics$'),
                    CallbackQueryHandler(self.study.start, pattern='^back_to_courses$')
                ]
            },
            fallbacks=[CommandHandler('cancel', self.cancel)],
            per_message=False
        )
        
        # ============ ADD HANDLERS ============
        self.app.add_handler(quiz_conv)
        self.app.add_handler(study_conv)
        self.app.add_handler(CommandHandler('start', self.start))
        self.app.add_handler(CommandHandler('help', self.help_command))
        self.app.add_handler(CommandHandler('cancel', self.cancel))
        
        # ============ START BOT ============
        logger.info("=" * 50)
        logger.info("🎓 CS Exam Bot Started Successfully!")
        logger.info(f"📚 {self.data.get_total_questions()} questions in {self.data.get_bank_count()} banks")
        for key, bank in self.data.question_banks.items():
            logger.info(f"   • {bank['name']}: {bank['count']} questions")
        if self.data.has_knowledge_base():
            kb_count = sum(len(v) for v in self.data.knowledge_base.values() if isinstance(v, dict))
            logger.info(f"🧠 Study Mode: {len(self.data.knowledge_base)} courses, {kb_count} concepts")
        logger.info("📝 Commands: /quiz | /study | /help")
        logger.info("=" * 50)
        
        # Start polling
        self.app.run_polling()
