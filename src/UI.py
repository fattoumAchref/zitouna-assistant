import streamlit as st
from rag_query import query_rag, get_cached_db
from deep_analysis_ui import render_deep_analysis_interface  # Add this import
import time
import threading
import queue

# MUST be the first Streamlit command
st.set_page_config(
    page_title="Zitouna Bank - AI Compliance Assistant",
    page_icon="🫒",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Custom CSS for Zitouna Bank branding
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
    
    /* Custom Header */
    .bank-header {
        background: linear-gradient(135deg, var(--primary-green) 0%, var(--secondary-green) 100%);
        padding: 2rem;
        border-radius: var(--border-radius);
        margin-bottom: 2rem;
        box-shadow: var(--shadow);
        text-align: center;
    }
    
    .logo-title-container {
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 1rem;
        margin-bottom: 0.5rem;
    }
    
    .bank-logo {
        width: 60px;
        height: 60px;
        background: var(--white);
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 2rem;
        box-shadow: 0 2px 8px rgba(0,0,0,0.15);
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
    
    /* Chat Container */
    .chat-container {
        background: var(--white);
        border-radius: var(--border-radius);
        box-shadow: var(--shadow);
        padding: 1.5rem;
        margin-bottom: 2rem;
        min-height: 500px;
    }
    
    .chat-header {
        color: var(--primary-green) !important;
        font-family: 'Inter', sans-serif;
        font-size: 1.4rem;
        font-weight: 600;
        margin-bottom: 1rem;
        padding-bottom: 0.5rem;
        border-bottom: 2px solid var(--light-olive);
    }
    
    /* Chat Messages - Fixed colors */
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
            
        color: var(--text-dark) !important;
        background: var(--white);
        border: 2px solid var(--secondary-green);
        border-radius: var(--border-radius);
        font-family: 'Inter', sans-serif;
    }
    
    .stChatInput input {
        color: var(--text-dark) !important;
        background: var(--white) !important;
    }
    
    .stChatInput:focus {
        border-color: var(--primary-green);
        box-shadow: 0 0 0 3px rgba(45, 80, 22, 0.1);
    }
            
    .stChatInput > div > div > div > div {
        background-color: var(--white) !important;
        border: 2px solid var(--secondary-green) !important;
        border-radius: var(--border-radius) !important;
        color: var(--text-dark) !important;
    }
    
    .stChatInput input {
        color: var(--text-dark) !important;
        background-color: var(--white) !important;
        caret-color: var(--text-dark) !important;
        font-family: 'Inter', sans-serif !important;
    }
    
    .stChatInput input::placeholder {
        color: var(--text-muted) !important;
        opacity: 0.7 !important;
    }
    
    .stChatInput textarea {
        color: var(--text-dark) !important;
        background-color: var(--white) !important;
        caret-color: var(--text-dark) !important;
        font-family: 'Inter', sans-serif !important;
    }
    
    .stChatInput textarea::placeholder {
        color: var(--text-muted) !important;
        opacity: 0.7 !important;
    }
    
    /* Focus states */
    .stChatInput input:focus,
    .stChatInput textarea:focus {
        border-color: var(--primary-green) !important;
        box-shadow: 0 0 0 3px rgba(45, 80, 22, 0.1) !important;
        outline: none !important;
    }
    
    /* Send button styling */
    .stChatInput button {
        background-color: var(--secondary-green) !important;
        border: none !important;
        color: var(--white) !important;
    }
    
    .stChatInput button:hover {
        background-color: var(--primary-green) !important;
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
            
    /* Enhanced Chat Container */
.chat-container {
    background: var(--white);
    border-radius: var(--border-radius);
    box-shadow: var(--shadow);
    padding: 1.5rem;
    margin-bottom: 1rem; /* Reduced margin */
    min-height: 400px;
    max-height: 600px; /* Add max height */
    overflow-y: auto; /* Make it scrollable */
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
    flex-shrink: 0; /* Header stays at top */
}

/* Chat messages container */
.chat-messages {
    flex-grow: 1;
    overflow-y: auto;
    padding-right: 0.5rem;
}

/* Chat Input positioning */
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
    
    /* Progress text */
    .stProgress + div {
        color: var(--text-dark) !important;
    }
    
    /* Success/Error Messages */
    .stSuccess {
        background: linear-gradient(135deg, #D1FAE5 0%, #A7F3D0 100%);
        color: var(--primary-green) !important;
        border: 1px solid #10B981;
        border-radius: var(--border-radius);
    }
    
    .stError {
        background: linear-gradient(135deg, #FEE2E2 0%, #FECACA 100%);
        color: #DC2626 !important;
        border: 1px solid #EF4444;
        border-radius: var(--border-radius);
    }
    
    .stWarning {
        background: linear-gradient(135deg, #FEF3C7 0%, #FDE68A 100%);
        color: #92400E !important;
        border: 1px solid #F59E0B;
        border-radius: var(--border-radius);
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
    
    .footer-content {
        font-size: 0.9rem;
        opacity: 0.9;
        color: var(--white) !important;
    }
    
    .footer-content * {
        color: var(--white) !important;
    }
    
    .islamic-pattern {
        font-size: 1.2rem;
        color: var(--accent-gold) !important;
        margin: 0.5rem 0;
    }
    
    /* Loading Spinner */
    .stSpinner {
        color: var(--secondary-green);
    }
    
    /* Specific text elements that need color fixes */
    .element-container * {
        color: var(--text-dark) !important;
    }
    
    /* Input labels */
    .stTextInput label, .stSelectbox label, .stTextArea label {
        color: var(--text-dark) !important;
    }
    
    /* Selectbox and Input Fixes */
    .stSelectbox label, .stTextArea label, .stTextInput label {
        color: var(--text-dark) !important;
        font-weight: 600 !important;
    }

    .stSelectbox > div > div {
        background-color: var(--white) !important;
        border: 1px solid var(--secondary-green) !important;
        border-radius: var(--border-radius) !important;
    }

    .stSelectbox > div > div > div {
        color: var(--text-dark) !important;
        background-color: var(--white) !important;
    }

    /* Selectbox dropdown options */
    .stSelectbox [data-baseweb="select"] {
        background-color: var(--white) !important;
    }

    .stSelectbox [data-baseweb="select"] > div {
        background-color: var(--white) !important;
        color: var(--text-dark) !important;
        border: 1px solid var(--secondary-green) !important;
    }

    /* Dropdown menu styling */
    [data-baseweb="popover"] {
        background-color: var(--white) !important;
    }

    [data-baseweb="popover"] [role="option"] {
        background-color: var(--white) !important;
        color: var(--text-dark) !important;
    }

    [data-baseweb="popover"] [role="option"]:hover {
        background-color: var(--light-olive) !important;
        color: var(--text-dark) !important;
    }

    /* Text area fixes */
    .stTextArea textarea {
        color: var(--text-dark) !important;
        background-color: var(--white) !important;
        border: 1px solid var(--secondary-green) !important;
    }

    .stTextArea textarea::placeholder {
        color: var(--text-muted) !important;
    }        

    /* Button text */
    .stButton button {
        color: var(--text-dark) !important;
        background-color: var(--light-olive) !important;
        border: 1px solid var(--secondary-green) !important;
    }
    
    .stButton button:hover {
        background-color: var(--secondary-green) !important;
        color: var(--white) !important;
    }
    
    /* Responsive Design */
    @media (max-width: 768px) {
        .bank-title {
            font-size: 2rem;
        }
        
        .logo-title-container {
            flex-direction: column;
            gap: 0.5rem;
        }
        
        .stChatMessage[data-testid="chat-message-user"] {
            margin-left: 10%;
        }
        
        .stChatMessage[data-testid="chat-message-assistant"] {
            margin-right: 10%;
        }
    }
</style>
""", unsafe_allow_html=True)

# Initialize cached components at startup
@st.cache_resource
def initialize_rag_system():
    """Initialize and cache the RAG system components."""
    db = get_cached_db()
    # model = get_cached_model()
    return db #, model

# Initialize the system
try:
    #db, model = initialize_rag_system()
    db = initialize_rag_system()
    st.session_state.rag_initialized = True
except Exception as e:
    st.error(f"Failed to initialize RAG system: {str(e)}")
    st.session_state.rag_initialized = False


# Main header with Zitouna Bank branding - Simple and Clean
st.markdown("""
<div style="background: linear-gradient(135deg, #2D5016 0%, #4A7C59 100%); 
           padding: 2rem; border-radius: 12px; margin-bottom: 2rem; 
           box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);"></div>
""", unsafe_allow_html=True)

# Header layout with logo and title
header_left, header_center, header_right = st.columns([1, 3, 1])

with header_center:
    # Logo and title in a row
    logo_col, title_col = st.columns([1, 4])
    
    with logo_col:
        try:
            st.image("data/ZITOUNA.png", width=150)
        except FileNotFoundError:
            st.markdown('<div style="font-size: 3rem; text-align: center;">🕌</div>', unsafe_allow_html=True)
            st.warning("Logo not found at data/ZITOUNA.png")
    
    with title_col:
        st.markdown("""
        <div style="text-align: center; color: white;">
            <h1 style="font-family: 'Inter', sans-serif; font-size: 2.8rem; 
                       font-weight: 700; margin: 0; text-shadow: 2px 2px 4px rgba(0,0,0,0.3);">
                Zitouna Bank
            </h1>
            <p style="font-family: 'Inter', sans-serif; font-size: 1.1rem; 
                      font-weight: 300; margin: 0; opacity: 0.9; color: #F8F6F0;">
                Assistant IA pour la Conformité Bancaire
            </p>
        </div>
        """, unsafe_allow_html=True)

st.markdown("""
<div style="background: linear-gradient(135deg, #2D5016 0%, #4A7C59 100%); 
           padding: 2rem; border-radius: 12px; margin-bottom: 2rem; 
           box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);"></div>
""", unsafe_allow_html=True)

# Thread-safe response processor
class ResponseProcessor:
    def __init__(self):
        self.result_queue = queue.Queue()
        self.error_queue = queue.Queue()
        self.is_processing = False
    
    def process_in_background(self, input_text, conversation_history=None):
        """Start model inference immediately in background thread with conversation history."""
        
        def _process():
            try:
                self.is_processing = True
                print(f"🔧 Processor: Received {len(conversation_history) if conversation_history else 0} messages")
                
                # MAKE SURE to pass conversation_history to query_rag
                result = query_rag(input_text, conversation_history)
                self.result_queue.put(result)
                
            except Exception as e:
                print(f"❌ Error in background processing: {e}")
                self.error_queue.put(str(e))
            finally:
                self.is_processing = False
        
        thread = threading.Thread(target=_process, daemon=True)
        thread.start()
        return thread

# Initialize processor
if 'response_processor' not in st.session_state:
    st.session_state.response_processor = ResponseProcessor()

def render_chat_interface():
    """Render the main chat interface - your existing chat code."""
    
    # Create main layout (MOVED FROM MAIN)
    col1, col2 = st.columns([3, 1])

    with col1:
        # Chat container (YOUR EXISTING CODE)
        st.markdown('<h3 class="chat-header">💬 Assistance Conformité</h3>', unsafe_allow_html=True)
        
        # In UI.py, replace the generate_response_with_threading function with this corrected version:
        def generate_response_with_threading(input_text):
            """Start model processing immediately, show progress while waiting."""
            
            if not st.session_state.get('rag_initialized', False):
                return "❌ Assistant IA non disponible. Veuillez patienter pendant l'initialisation.", []
            
            processor = st.session_state.response_processor
            
            # Get conversation history for context - FIXED VERSION
            conversation_history = st.session_state.get('messages', [])
            
            print(f"🔧 UI: Passing {len(conversation_history)} messages to processor")
            
            # START MODEL PROCESSING IMMEDIATELY WITH CONVERSATION HISTORY
            thread = processor.process_in_background(input_text, conversation_history)
            
            # Show progress bar while model is working
            progress_container = st.container()
            with progress_container:
                progress_bar = st.progress(0)
                status_text = st.empty()
                
                # Progress stages while model is processing in background
                stages = [
                    (5, "🔍 Recherche dans la base documentaire..."),
                    (15, "💭 Analyse de l'historique de conversation..."),
                    (25, "📋 Analyse des politiques de conformité..."),
                    (45, "⚖️ Vérification des réglementations islamiques..."),
                    (60, "🤖 Traitement par l'IA DeepSeek..."),
                    (75, "🔗 Intégration du contexte conversationnel..."),
                    (90, "📝 Finalisation et vérification..."),
                ]
                
                # Show realistic progress while model works
                for percentage, message in stages:
                    if not thread.is_alive():
                        break  # Model finished early
                    
                    progress_bar.progress(percentage)
                    status_text.text(message)
                    time.sleep(4)
                
                # Wait for remaining time if model is still processing
                while thread.is_alive():
                    progress_bar.progress(95)
                    status_text.text("🕌 Finalisation selon les principes islamiques...")
                    time.sleep(0.5)
                
                # Model is done, show completion
                progress_bar.progress(100)
                status_text.text("✅ Réponse prête!")
                time.sleep(0.5)
                
                # Clean up progress display
                progress_bar.empty()
                status_text.empty()
                progress_container.empty()
            
            # Get the result from the background thread
            try:
                # Check for errors first
                if not processor.error_queue.empty():
                    error = processor.error_queue.get_nowait()
                    st.error(f"Erreur lors du traitement: {error}")
                    return f"Je m'excuse, une erreur s'est produite: {error}", []
                
                # Get the result
                result = processor.result_queue.get_nowait()
                
                # Handle the result format
                if isinstance(result, dict):
                    return result["response"], result["sources"]
                else:
                    return result, []
                    
            except queue.Empty:
                return "Délai d'attente dépassé. Veuillez réessayer.", []
            except Exception as e:
                return f"Erreur lors de la récupération: {str(e)}", []

        # Store chat messages
        if "messages" not in st.session_state.keys():
            st.session_state.messages = [
                {"role": "assistant", "content": "Bienvenue dans l'Assistant IA de Zitouna Bank. Je suis spécialisé dans la conformité bancaire et je peux vous aider avec nos politiques, procédures et réglementations. Comment puis-je vous assister aujourd'hui?"}
            ]

        # Create a messages container INSIDE the chat container
        messages_container = st.container()
        with messages_container:
            # Display chat messages INSIDE the white container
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

        # Close the chat container here
        st.markdown('</div>', unsafe_allow_html=True)

        # User input OUTSIDE the chat container (stays at bottom)
        if input := st.chat_input("🕌 Posez votre question sur la conformité bancaire..."):
            if len(input.strip()) == 0:
                st.warning("Veuillez saisir une question valide.")
            elif not st.session_state.get('rag_initialized', False):
                st.error("🔄 L'Assistant IA s'initialise encore. Veuillez patienter.")
            else:
                st.session_state.messages.append({"role": "user", "content": input})
                with st.chat_message("user"):
                    st.write(input)

        # Generate response
        if st.session_state.messages[-1]["role"] != "assistant":
            with st.chat_message("assistant"):
                # DEBUG: Print conversation history
                print(f"🔍 Current conversation history: {len(st.session_state.messages)} messages")
                for i, msg in enumerate(st.session_state.messages):
                    print(f"  {i}: {msg['role']}: {msg['content'][:50]}...")
                
                response, sources = generate_response_with_threading(input)
                
                st.markdown(f"🕌 **Assistant Zitouna:** {response}")

                if sources:
                    with st.expander("📚 Documents consultés", expanded=False):
                        st.markdown("**Sources utilisées pour cette réponse:**")
                        
                        for i, source in enumerate(sources, 1):
                            st.markdown(f"**{i}.** {source['display']}")
                            
                        st.markdown("---")
                        st.caption("💡 Ces sources garantissent la conformité de la réponse")

            # Store message
            message = {
                "role": "assistant", 
                "content": response,
                "sources": sources if sources else []
            }
            st.session_state.messages.append(message)

    with col2:
        # Enhanced Usage Tips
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
        
        # Enhanced Support Section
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


# CREATE TABS FIRST
tab1, tab2 = st.tabs(["💬 Assistant Chat", "🔍 Analyse Documentaire Approfondie"])

with tab1:
    # MOVE ALL THE EXISTING CHAT CODE HERE
    render_chat_interface()

with tab2:
    # NEW DEEP ANALYSIS INTERFACE
    render_deep_analysis_interface()

# Enhanced Footer with Islamic design elements
st.markdown("""
<div class="bank-footer">
    <div class="islamic-pattern">☪ ✦ ☪ ✦ ☪</div>
    <div class="footer-content">
        <strong>Zitouna Bank</strong> - Assistant IA pour la Conformité Bancaire Islamique<br>
        Technologie RAG Avancée | Conforme aux Principes de la Charia<br>
        <em>Confidentiel - Usage Interne Uniquement</em>
    </div>
    <div class="islamic-pattern">☪ ✦ ☪ ✦ ☪</div>
</div>
""", unsafe_allow_html=True)