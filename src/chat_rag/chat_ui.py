"""Complete chat interface component extracted from UI.py."""
import streamlit as st
import sys
from pathlib import Path

# Add parent directory to path for imports
src_path = Path(__file__).parent.parent
sys.path.insert(0, str(src_path))

from .rag_query import query_rag, get_cached_db
import time
import threading
import queue

class ChatInterface:
    """Complete Streamlit chat interface with all features from UI.py."""
    
    def __init__(self):
        self._initialize_session_state()
        self._initialize_response_processor()
    
    def _initialize_session_state(self):
        """Initialize chat session state."""
        if "messages" not in st.session_state:
            st.session_state.messages = [
                {
                    "role": "assistant", 
                    "content": "Bienvenue dans l'Assistant IA de Zitouna Bank. Je suis spécialisé dans la conformité bancaire et je peux vous aider avec nos politiques, procédures et réglementations. Comment puis-je vous assister aujourd'hui?"
                }
            ]
    
    def _initialize_response_processor(self):
        """Initialize the response processor."""
        if 'response_processor' not in st.session_state:
            st.session_state.response_processor = ResponseProcessor()
    

    def apply_styles(self):
        """Apply all the CSS styles from UI.py."""
        st.markdown("""
        <style>
            @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
            
            /* Color Palette - Islamic/Olive Theme */
            :root {
                --primary-green: #2D5016;
                --secondary-green: #4A7C59;
                --accent-gold: #C9A961;
                --background-cream: #FEFDF8;
                --light-olive: #F8F6F0;
                --text-dark: #1A1A1A;
                --text-muted: #6B7280;
                --white: #FFFFFF;
                --shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
                --border-radius: 12px;
            }
            
            /* Global Styles */
            .main .block-container {
                padding-top: 2rem;
                padding-bottom: 2rem;
                max-width: 1200px;
                background-color: var(--background-cream);
            }
            
            .stApp {
                background-color: var(--background-cream);
            }
            
            /* Hide Streamlit branding */
            #MainMenu, footer, header {visibility: hidden;}
            
            /* Fix text colors for better visibility */
            .stMarkdown, .stText, p, div, span {
                color: var(--text-dark) !important;
            }
            
            /* Chat Container */
            .chat-container {
                background: var(--white);
                border-radius: var(--border-radius);
                box-shadow: var(--shadow);
                padding: 1.5rem;
                margin-bottom: 1rem;
                min-height: 400px;
                max-height: 600px;
                overflow-y: auto;
                display: flex;
                flex-direction: column;
            }
            
            .chat-header {
                color: var(--primary-green) !important;
                font-family: 'Inter', sans-serif;
                font-size: 1.4rem;
                font-weight: 600;
                margin-bottom: 1rem;
                padding-bottom: 0.5rem;
                border-bottom: 2px solid var(--light-olive);
                flex-shrink: 0;
            }
            
            /* Chat Messages */
            .stChatMessage {
                background-color: transparent;
                border: none;
                margin: 0.5rem 0;
            }
            
            .stChatMessage[data-testid="chat-message-user"] {
                background: linear-gradient(135deg, var(--light-olive) 0%, var(--background-cream) 100%);
                border-radius: var(--border-radius);
                padding: 1rem;
                margin-left: 20%;
            }
            
            .stChatMessage[data-testid="chat-message-user"] * {
                color: var(--text-dark) !important;
            }
            
            .stChatMessage[data-testid="chat-message-assistant"] {
                background: var(--white);
                border: 1px solid var(--light-olive);
                border-radius: var(--border-radius);
                padding: 1rem;
                margin-right: 20%;
                box-shadow: 0 2px 4px rgba(0,0,0,0.05);
            }
            
            .stChatMessage[data-testid="chat-message-assistant"] * {
                color: var(--text-dark) !important;
            }
            
            /* Chat Input */
            .stChatInput {
                position: sticky;
                bottom: 0;
                background: var(--white);
                border: 2px solid var(--secondary-green);
                border-radius: var(--border-radius);
                font-family: 'Inter', sans-serif;
                color: var(--text-dark) !important;
                margin-top: 1rem;
                box-shadow: var(--shadow);
            }
            
            .stChatInput > div > div > div > div {
                background-color: var(--white) !important;
                border: 2px solid var(--secondary-green) !important;
                border-radius: var(--border-radius) !important;
                color: var(--text-dark) !important;
            }
            
            .stChatInput input, .stChatInput textarea {
                color: var(--text-dark) !important;
                background-color: var(--white) !important;
                caret-color: var(--text-dark) !important;
                font-family: 'Inter', sans-serif !important;
            }
            
            .stChatInput input::placeholder, .stChatInput textarea::placeholder {
                color: var(--text-muted) !important;
                opacity: 0.7 !important;
            }
            
            /* Sidebar */
            .sidebar-content {
                background: var(--white);
                border-radius: var(--border-radius);
                padding: 1.5rem;
                box-shadow: var(--shadow);
                margin-bottom: 1rem;
            }
            
            .sidebar-header {
                color: var(--primary-green) !important;
                font-family: 'Inter', sans-serif;
                font-size: 1.2rem;
                font-weight: 600;
                margin-bottom: 1rem;
                display: flex;
                align-items: center;
                gap: 0.5rem;
            }
            
            .tip-item {
                background: var(--light-olive);
                padding: 0.8rem;
                border-radius: 8px;
                margin: 0.5rem 0;
                border-left: 3px solid var(--accent-gold);
                font-family: 'Inter', sans-serif;
                font-size: 0.9rem;
                color: var(--text-dark) !important;
            }
            
            .tip-item strong {
                color: var(--primary-green) !important;
            }
            
            .support-item {
                display: flex;
                justify-content: space-between;
                align-items: center;
                padding: 0.6rem 0;
                border-bottom: 1px solid var(--light-olive);
                font-family: 'Inter', sans-serif;
                font-size: 0.9rem;
            }
            
            .support-item:last-child {
                border-bottom: none;
            }
            
            .support-label {
                color: var(--text-dark) !important;
                font-weight: 500;
            }
            
            .support-contact {
                color: var(--secondary-green) !important;
                font-weight: 600;
            }
            
            /* Progress Bar */
            .stProgress > div > div > div {
                background: linear-gradient(90deg, var(--secondary-green) 0%, var(--accent-gold) 100%);
            }
            
            /* Expander Styling */
            .streamlit-expanderHeader {
                background: var(--light-olive) !important;
                border-radius: var(--border-radius);
                color: var(--primary-green) !important;
                font-weight: 600;
            }
            
            .streamlit-expanderContent {
                background: var(--background-cream) !important;
                border: 1px solid var(--light-olive);
                border-radius: 0 0 var(--border-radius) var(--border-radius);
                color: var(--text-dark) !important;
            }
            
            .streamlit-expanderContent * {
                color: var(--text-dark) !important;
            }
            
            /* Bank Header */
            .bank-header {
                background: linear-gradient(135deg, var(--primary-green) 0%, var(--secondary-green) 100%);
                padding: 2rem;
                border-radius: var(--border-radius);
                margin-bottom: 2rem;
                box-shadow: var(--shadow);
                text-align: center;
            }
            
            .bank-title {
                color: var(--white) !important;
                font-family: 'Inter', sans-serif;
                font-size: 2.8rem;
                font-weight: 700;
                margin: 0;
                text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
            }
            
            .bank-subtitle {
                color: var(--light-olive) !important;
                font-family: 'Inter', sans-serif;
                font-size: 1.1rem;
                font-weight: 300;
                margin: 0;
                opacity: 0.9;
            }
            
            /* Footer */
            .bank-footer {
                background: linear-gradient(135deg, var(--primary-green) 0%, var(--secondary-green) 100%);
                color: var(--white) !important;
                padding: 2rem;
                border-radius: var(--border-radius);
                text-align: center;
                font-family: 'Inter', sans-serif;
                margin-top: 2rem;
            }
            
            .islamic-pattern {
                font-size: 1.2rem;
                color: var(--accent-gold) !important;
                margin: 0.5rem 0;
            }
            
            .footer-content * {
                color: var(--white) !important;
            }
        </style>
        """, unsafe_allow_html=True)


    def render(self):
        """Render the complete chat interface."""
        self.apply_styles()  # Apply styles first
        
        col1, col2 = st.columns([3, 1])
        
        with col1:
            self._render_chat_container()
        
        with col2:
            self._render_sidebar()
    
    def _render_chat_container(self):
        """Render the main chat container with all functionality."""
        st.markdown('<h3 class="chat-header">💬 Assistance Conformité</h3>', unsafe_allow_html=True)
        
        # Messages container
        messages_container = st.container()
        with messages_container:
            # Display all messages
            for message in st.session_state.messages:
                with st.chat_message(message["role"]):
                    if message["role"] == "assistant":
                        st.markdown(f"🕌 **Assistant Zitouna:** {message['content']}")
                        
                        # Show sources if they exist
                        if message.get("sources"):
                            with st.expander("📚 Documents consultés", expanded=False):
                                st.markdown("**Sources utilisées pour cette réponse:**")
                                for i, source in enumerate(message["sources"], 1):
                                    st.markdown(f"**{i}.** {source['display']}")
                                st.markdown("---")
                                st.caption("💡 Ces sources garantissent la conformité de la réponse")
                    else:
                        st.write(message["content"])
        
        # Handle user input
        if user_input := st.chat_input("🕌 Posez votre question sur la conformité bancaire..."):
            self._handle_user_input(user_input)
    
    def _handle_user_input(self, user_input: str):
        """Process user input with complete validation."""
        if len(user_input.strip()) == 0:
            st.warning("Veuillez saisir une question valide.")
            return
            
        if not st.session_state.get('rag_initialized', False):
            st.error("🔄 L'Assistant IA s'initialise encore. Veuillez patienter.")
            return
        
        # Add user message
        st.session_state.messages.append({"role": "user", "content": user_input})
        
        # Generate response if last message wasn't assistant
        if st.session_state.messages[-1]["role"] != "assistant":
            with st.chat_message("assistant"):
                response, sources = self._generate_response_with_threading(user_input)
                st.markdown(f" {response}")
                
                if sources:
                    with st.expander("📚 Documents consultés", expanded=False):
                        st.markdown("**Sources utilisées pour cette réponse:**")
                        for i, source in enumerate(sources, 1):
                            st.markdown(f"**{i}.** {source['display']}")
                        st.markdown("---")
                        st.caption("💡 Ces sources garantissent la conformité de la réponse")
                
                # Store assistant message
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": response,
                    "sources": sources if sources else []
                })
    
    def _generate_response_with_threading(self, input_text):
        """Generate response with threading and progress bar."""
        if not st.session_state.get('rag_initialized', False):
            return "❌ Assistant IA non disponible. Veuillez patienter pendant l'initialisation.", []
        
        processor = st.session_state.response_processor
        conversation_history = st.session_state.get('messages', [])
        
        # Start background processing
        thread = processor.process_in_background(input_text, conversation_history)
        
        # Show progress
        progress_placeholder = st.empty()

        with progress_placeholder.container():
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            stages = [
                (5, "🔍 Recherche dans la base documentaire..."),
                (15, "💭 Analyse de l'historique de conversation..."),
                (25, "📋 Analyse des politiques de conformité..."),
                (45, "⚖️ Vérification des réglementations islamiques..."),
                (60, "🤖 Traitement par l'IA DeepSeek..."),
                (75, "🔗 Intégration du contexte conversationnel..."),
                (90, "📝 Finalisation et vérification..."),
            ]
            
            # Show progress
            for percentage, message in stages:
                if not thread.is_alive():
                    break
                progress_bar.progress(percentage)
                status_text.text(message)
                time.sleep(4)
            
            # Wait for completion
            while thread.is_alive():
                progress_bar.progress(95)
                status_text.text("🕌 Finalisation selon les principes islamiques...")
                time.sleep(0.5)
            
            # Completion
            progress_bar.progress(100)
            status_text.text("✅ Réponse prête!")
            time.sleep(0.5)
            
        # Clean up
        progress_placeholder.empty()
        
        # Get result
        try:
            if not processor.error_queue.empty():
                error = processor.error_queue.get_nowait()
                return f"Je m'excuse, une erreur s'est produite: {error}", []
            
            result = processor.result_queue.get_nowait()
            
            if isinstance(result, dict):
                return result["response"], result["sources"]
            else:
                return result, []
                
        except queue.Empty:
            return "Délai d'attente dépassé. Veuillez réessayer.", []
        except Exception as e:
            return f"Erreur lors de la récupération: {str(e)}", []
    
    def _render_sidebar(self):
        """Render the complete sidebar from UI.py."""
        # Usage Tips
        st.markdown("""
        <div class="sidebar-content">
            <h4 class="sidebar-header">💡 Guide d'utilisation</h4>
            <div class="tip-item">
                <strong>Questions de Conformité:</strong><br>
                "Quelle est notre politique KYC?"<br>
                "Procédures de vérification PEP"
            </div>
            <div class="tip-item">
                <strong>Réglementations:</strong><br>
                "Critères d'évaluation des risques"<br>
                "Sanctions et mesures correctives"
            </div>
            <div class="tip-item">
                <strong>Procédures:</strong><br>
                "Étapes de due diligence"<br>
                "Processus d'audit interne"
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        # Support Section
        st.markdown("""
        <div class="sidebar-content">
            <h4 class="sidebar-header">📞 Support Technique</h4>
            <div class="support-item">
                <span class="support-label">Support IT:</span>
                <span class="support-contact">ext. 2847</span>
            </div>
            <div class="support-item">
                <span class="support-label">Équipe Conformité:</span>
                <span class="support-contact">ext. 3156</span>
            </div>
            <div class="support-item">
                <span class="support-label">Admin Système:</span>
                <span class="support-contact">ext. 1234</span>
            </div>
            <div class="support-item">
                <span class="support-label">Urgence 24/7:</span>
                <span class="support-contact">+216 XX XXX XXX</span>
            </div>
        </div>
        """, unsafe_allow_html=True)


class ResponseProcessor:
    """Thread-safe response processor."""
    
    def __init__(self):
        # Thread-safe queues for result passing
        self.result_queue = queue.Queue()
        self.error_queue = queue.Queue()
        self.is_processing = False
    
    def process_in_background(self, input_text, conversation_history=None):
        """Start model inference in background thread."""
        
        def _process():
            try:
                # Mark as processing for UI state management
                self.is_processing = True
                # Execute RAG query (this is the expensive operation)
                result = query_rag(input_text, conversation_history)
                # Put result in queue for main thread to retrieve
                self.result_queue.put(result)
            except Exception as e:
                # Capture any errors for graceful handling
                self.error_queue.put(str(e))
            finally:
                # Always reset processing state
                self.is_processing = False
        
        thread = threading.Thread(target=_process, daemon=True)
        thread.start()
        return thread