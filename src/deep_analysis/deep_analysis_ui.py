import sys
from pathlib import Path
import re

# Add the src directory to the path
src_path = Path(__file__).parent.parent
sys.path.insert(0, str(src_path))

from deep_analysis.document_analyzer import DocumentAnalysisRouter
from deep_analysis.document_loader import FullDocumentLoader  
from deep_analysis.deep_analyzer import DeepDocumentAnalyzer
import traceback
from datetime import datetime
import streamlit as st

def extract_reasoning_and_result(analysis_text):
    """Extract reasoning (think tags) and clean result from analysis text."""
    
    # Pattern to match <think>...</think> tags (including multiline)
    think_pattern = r'<think>(.*?)</think>'
    
    # Find all reasoning sections
    reasoning_matches = re.findall(think_pattern, analysis_text, re.DOTALL)
    
    # Remove all <think>...</think> sections from the main result
    clean_result = re.sub(think_pattern, '', analysis_text, flags=re.DOTALL)
    
    # Clean up extra whitespace
    clean_result = re.sub(r'\n\s*\n\s*\n', '\n\n', clean_result.strip())
    
    # Combine all reasoning sections
    reasoning = ""
    if reasoning_matches:
        reasoning = "\n\n---\n\n".join(match.strip() for match in reasoning_matches)
    
    return clean_result, reasoning

def render_deep_analysis_interface():
    """Simple deep document analysis interface with reasoning panel."""
    
    st.header("🔍 Analyse Documentaire Approfondie")
    st.write("*Analyse complète de documents entiers avec l'IA*")
    
    try:
        # Initialize components
        router = DocumentAnalysisRouter()
        loader = FullDocumentLoader()
        analyzer = DeepDocumentAnalyzer()
        
    except Exception as e:
        st.error(f"❌ Erreur d'initialisation: {str(e)}")
        st.code(traceback.format_exc())
        return
    
    # Simple user input
    user_query = st.text_area(
        "Que voulez-vous analyser ?",
        placeholder="Ex: Identifier tous les points de contrôle dans la procédure d'ouverture de compte",
        height=100
    )
    
    # Simple analysis button
    if st.button("🚀 Analyser", type="primary"):
        if not user_query.strip():
            st.warning("⚠️ Veuillez saisir votre demande")
            return
        
        # Clear previous results immediately
        if 'analysis_result' in st.session_state:
            del st.session_state.analysis_result
        if 'analysis_reasoning' in st.session_state:
            del st.session_state.analysis_reasoning
        if 'analysis_metadata' in st.session_state:
            del st.session_state.analysis_metadata
        
        # Create single status placeholder for clean updates
        status_placeholder = st.empty()
        results_placeholder = st.empty()

        try:
            # Step 1: Find document
            with status_placeholder.container():
                st.info("🎯 Recherche du document...")
            routing_result = router.route_for_analysis(user_query)
            
            if not routing_result["selected_document"]:
                status_placeholder.error("❌ Aucun document trouvé pour cette requête")
                return
            
            with status_placeholder.container():
                st.success(f"📄 Document trouvé: {routing_result.get('document_name', 'Document')}")
                st.info("📚 Chargement du document...")
            
            # Step 2: Load document
            doc_result = loader.load_full_document(routing_result["file_path"])
            
            if not doc_result["success"]:
                status_placeholder.error(f"❌ Erreur de chargement: {doc_result.get('error')}")
                return
            
            # Show document loading details in results area
            with results_placeholder.container():
                st.success(f"✅ Document chargé: {routing_result.get('document_name', 'Document')}")
                
                # Document stats
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("📄 Caractères", f"{doc_result['character_count']:,}")
                with col2:
                    if 'pages_processed' in doc_result:
                        st.metric("📊 Pages", f"{doc_result['pages_processed']}/{doc_result.get('total_pages', '?')}")
                with col3:
                    if 'tables_found' in doc_result:
                        st.metric("📋 Tableaux", doc_result['tables_found'])
            
            # Step 3: Analyze
            with status_placeholder.container():
                st.info("🧠 Analyse en cours... (cela peut prendre 10-30 secondes)")
            
            # Use spinner for the long analysis step
            with st.spinner("Analyse approfondie du document..."):
                analysis_result = analyzer.analyze_document(
                    doc_result["content"],
                    routing_result.get("analysis_type", "control_points"),
                    user_query
                )
            
            # Clear status and show final result
            status_placeholder.empty()
            
            if analysis_result["success"]:
                # Extract reasoning and clean result
                clean_result, reasoning = extract_reasoning_and_result(analysis_result["result"])
                
                # Store results in session state
                st.session_state.analysis_result = clean_result
                st.session_state.analysis_reasoning = reasoning
                st.session_state.analysis_metadata = {
                    "query": user_query,
                    "document": routing_result.get('document_name', 'Document'),
                    "analysis_time": analysis_result['analysis_time'],
                    "document_stats": {
                        "character_count": doc_result['character_count'],
                        "pages_processed": doc_result.get('pages_processed', 'N/A'),
                        "total_pages": doc_result.get('total_pages', 'N/A'),
                        "tables_found": doc_result.get('tables_found', 'N/A'),
                        "filtering_enabled": doc_result.get('filtering_enabled', False)
                    }
                }
                
                # Show success message briefly then trigger rerun to show results
                st.success(f"🎉 Analyse terminée en {analysis_result['analysis_time']:.1f}s")
                st.rerun()
                
            else:
                st.error(f"❌ Erreur d'analyse: {analysis_result.get('error')}")
                
        except Exception as e:
            status_placeholder.error(f"❌ Erreur: {str(e)}")
            with st.expander("Détails de l'erreur"):
                st.code(traceback.format_exc())
    
    # Show results section (separated from processing)
    if hasattr(st.session_state, 'analysis_result') and st.session_state.analysis_result:
        st.markdown("---")  # Visual separator
        st.subheader("📊 Résultats de l'Analyse")
        
        # Reasoning panel (expandable)
        if hasattr(st.session_state, 'analysis_reasoning') and st.session_state.analysis_reasoning:
            with st.expander("🧠 Voir le raisonnement du modèle", expanded=False):
                st.markdown("*Voici comment l'IA a analysé le document :*")
                st.markdown(st.session_state.analysis_reasoning)

        # Main results
        st.markdown(st.session_state.analysis_result)
        
        # Document processing details (expandable)
        metadata = st.session_state.get('analysis_metadata', {})
        doc_stats = metadata.get('document_stats', {})
        
        with st.expander("📋 Détails du traitement", expanded=False):
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("**Document analysé:**")
                st.write(f"• Nom: {metadata.get('document', 'N/A')}")
                st.write(f"• Caractères: {doc_stats.get('character_count', 'N/A'):,}")
                st.write(f"• Pages traitées: {doc_stats.get('pages_processed', 'N/A')}/{doc_stats.get('total_pages', 'N/A')}")
                st.write(f"• Tableaux détectés: {doc_stats.get('tables_found', 'N/A')}")
            
            with col2:
                st.markdown("**Performance:**")
                st.write(f"• Temps d'analyse: {metadata.get('analysis_time', 0):.1f}s")
                st.write(f"• Filtrage intelligent: {'✅ Activé' if doc_stats.get('filtering_enabled') else '❌ Désactivé'}")
                if doc_stats.get('filtering_enabled'):
                    reduction = ((doc_stats.get('total_pages', 1) - doc_stats.get('pages_processed', 1)) / doc_stats.get('total_pages', 1)) * 100
                    st.write(f"• Réduction: {reduction:.1f}% des pages")
        
        # Action buttons
        col1, col2 = st.columns(2)
        
        with col1:
            # Create formatted content for download
            download_content = f"""# Analyse Documentaire - {metadata.get('document', 'Document')}

## Requête
{metadata.get('query', 'Non spécifiée')}

## Informations du document
- Caractères analysés: {doc_stats.get('character_count', 'N/A'):,}
- Pages traitées: {doc_stats.get('pages_processed', 'N/A')}/{doc_stats.get('total_pages', 'N/A')}
- Tableaux détectés: {doc_stats.get('tables_found', 'N/A')}
- Temps d'analyse: {metadata.get('analysis_time', 0):.1f} secondes

## Résultats

{st.session_state.analysis_result}

## Raisonnement du modèle

{st.session_state.get('analysis_reasoning', 'Aucun raisonnement disponible')}

---
Généré par l'Assistant IA Zitouna Bank
Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
"""
            
            # Download button with TXT format
            st.download_button(
                "📥 Télécharger l'analyse complète",
                data=download_content,
                file_name=f"analyse_complete_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
                mime="text/plain"
            )
        
        with col2:
            # Clear button to reset results
            if st.button("🗑️ Nouvelle analyse"):
                if 'analysis_result' in st.session_state:
                    del st.session_state.analysis_result
                if 'analysis_reasoning' in st.session_state:
                    del st.session_state.analysis_reasoning
                if 'analysis_metadata' in st.session_state:
                    del st.session_state.analysis_metadata
                st.rerun()