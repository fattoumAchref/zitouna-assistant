"""Main Zitouna Bank AI Compliance Assistant Application."""
import streamlit as st
import sys
from pathlib import Path

# Add the src directory to the path for imports
src_path = Path(__file__).parent
sys.path.insert(0, str(src_path))

# Import components
from chat_rag.chat_ui import ChatInterface
from deep_analysis.deep_analysis_ui import render_deep_analysis_interface
from chat_rag.rag_query import get_cached_db

# Configure Streamlit page
st.set_page_config(
    page_title="Zitouna Bank - AI Compliance Assistant",
    page_icon="🫒",
    layout="wide",
    initial_sidebar_state="collapsed"
)

@st.cache_resource
def initialize_rag_system():
    """Initialize and cache the RAG system components."""
    try:
        db = get_cached_db()
        return db
    except Exception as e:
        st.error(f"Failed to initialize RAG system: {str(e)}")
        return None

def render_header():
    """Render the main header with logo and title."""
    # Create the green background header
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
    
    # Close the header
    st.markdown("""
    <div style="background: linear-gradient(135deg, #2D5016 0%, #4A7C59 100%); 
               padding: 2rem; border-radius: 12px; margin-bottom: 2rem; 
               box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);"></div>
    """, unsafe_allow_html=True)

def render_footer():
    """Render the footer with Islamic design elements."""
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

def main():
    """Main application entry point."""
    
    # Initialize the RAG system
    try:
        db = initialize_rag_system()
        if db:
            st.session_state.rag_initialized = True
        else:
            st.session_state.rag_initialized = False
            st.error("❌ Failed to initialize RAG system. Please check system configuration.")
            return
    except Exception as e:
        st.error(f"❌ System initialization error: {str(e)}")
        st.session_state.rag_initialized = False
        return
    
    # Render header
    render_header()
    
    # Create tabs for different interfaces
    tab1, tab2 = st.tabs([
        "💬 Assistant Chat", 
        "🔍 Analyse Documentaire Approfondie"
    ])
    
    with tab1:
        # Initialize and render chat interface
        try:
            chat_interface = ChatInterface()
            chat_interface.render()
        except Exception as e:
            st.error(f"❌ Chat interface error: {str(e)}")
            st.code(f"Details: {str(e)}")
    
    with tab2:
        # Render deep analysis interface
        try:
            render_deep_analysis_interface()
        except Exception as e:
            st.error(f"❌ Deep analysis interface error: {str(e)}")
            st.code(f"Details: {str(e)}")
    
    # Render footer
    render_footer()

if __name__ == "__main__":
    main()