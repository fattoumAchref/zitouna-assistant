#!/usr/bin/env python3
"""
Startup optimization script - pre-warm the system for better performance
Zitouna Bank AI Compliance Assistant
"""
import sys
import os
import time
from pathlib import Path

# Add the src directory to the path for imports
current_dir = Path(__file__).parent
src_path = current_dir.parent
sys.path.insert(0, str(src_path))

# Import current project components
from chat_rag.rag_query import get_cached_db, get_cached_embedding_function, query_rag
from deep_analysis.document_analyzer import DocumentAnalysisRouter
from deep_analysis.document_loader import FullDocumentLoader
from deep_analysis.deep_analyzer import DeepDocumentAnalyzer
from core.config import Config

def warm_up_rag_system():
    """Pre-warm RAG chat system components."""
    print("🗣️ Warming up RAG Chat System...")
    
    # Warm up embedding function
    print("📚 Loading embedding function...")
    start = time.time()
    try:
        embedding_func = get_cached_embedding_function()
        print(f"✅ Embedding function loaded in {time.time() - start:.2f}s")
    except Exception as e:
        print(f"❌ Embedding function failed: {str(e)}")
        return False
    
    # Warm up vector database
    print("🗄️ Loading vector database...")
    start = time.time()
    try:
        db = get_cached_db()
        print(f"✅ Vector database loaded in {time.time() - start:.2f}s")
    except Exception as e:
        print(f"❌ Vector database failed: {str(e)}")
        return False
    
    # Test query to warm up full pipeline
    print("🧪 Running test RAG query...")
    start = time.time()
    try:
        test_result = query_rag("Quelle est notre politique de conformité?")
        elapsed = time.time() - start
        print(f"✅ Test query completed in {elapsed:.2f}s")
        
        # Show what was retrieved
        if isinstance(test_result, dict):
            sources_count = len(test_result.get("sources", []))
            response_length = len(test_result.get("response", ""))
            print(f"   • Sources retrieved: {sources_count}")
            print(f"   • Response length: {response_length} characters")
        
        return True
        
    except Exception as e:
        print(f"⚠️ Test query failed: {str(e)}")
        print("🔧 RAG system loaded but may need first-query warmup")
        return False

def warm_up_deep_analysis():
    """Pre-warm deep analysis system components."""
    print("\n🧠 Warming up Deep Analysis System...")
    
    # Initialize components
    try:
        print("🎯 Loading document router...")
        start = time.time()
        router = DocumentAnalysisRouter()
        print(f"✅ Router loaded in {time.time() - start:.2f}s")
        
        print("📄 Loading document loader...")
        start = time.time()
        loader = FullDocumentLoader()
        print(f"✅ Loader initialized in {time.time() - start:.2f}s")
        
        print("🔍 Loading deep analyzer...")
        start = time.time()
        analyzer = DeepDocumentAnalyzer()
        print(f"✅ Analyzer initialized in {time.time() - start:.2f}s")
        
        # Test routing (quick operation)
        print("🧪 Testing document routing...")
        start = time.time()
        routing_result = router.route_for_analysis("Test de la procédure KYC")
        elapsed = time.time() - start
        print(f"✅ Routing test completed in {elapsed:.2f}s")
        
        if routing_result.get("selected_document"):
            print(f"   • Selected: {routing_result.get('document_name', 'Unknown')}")
            print(f"   • Confidence: {routing_result.get('confidence', 0):.2f}")
        
        return True
        
    except Exception as e:
        print(f"❌ Deep analysis warmup failed: {str(e)}")
        return False

def test_ollama_connectivity():
    """Test Ollama service connectivity."""
    print("\n🤖 Testing Ollama Connectivity...")
    
    try:
        import ollama
        
        # Test DeepSeek-R1 availability
        print(f"🔍 Testing {Config.LLM_MODEL} availability...")
        start = time.time()
        response = ollama.chat(
            model=Config.LLM_MODEL,
            messages=[{"role": "user", "content": "Test"}],
            options={"num_predict": 5}  # Very short response
        )
        elapsed = time.time() - start
        print(f"✅ {Config.LLM_MODEL} responded in {elapsed:.2f}s")
        
        # Test Llama3.2:3b (query rewriter)
        print(f"🔍 Testing {Config.REWRITER_MODEL} availability...")
        start = time.time()
        response = ollama.chat(
            model=Config.REWRITER_MODEL,
            messages=[{"role": "user", "content": "Test"}],
            options={"num_predict": 5}
        )
        elapsed = time.time() - start
        print(f"✅ {Config.REWRITER_MODEL} responded in {elapsed:.2f}s")
        
        return True
        
    except Exception as e:
        print(f"❌ Ollama connectivity failed: {str(e)}")
        print("💡 Make sure Ollama is running and models are available")
        return False

def warm_up_complete_system():
    """Comprehensive system warmup for optimal performance."""
    print("🏛️ Zitouna Bank AI Compliance Assistant - System Warmup")
    print("=" * 60)
    
    print(f"📋 Configuration:")
    print(f"   • LLM Model: {Config.LLM_MODEL}")
    print(f"   • Rewriter Model: {Config.REWRITER_MODEL}")
    print(f"   • Embedding Model: {Config.EMBEDDING_MODEL}")
    print(f"   • Vector Search K: {Config.VECTOR_SEARCH_K}")
    print(f"   • Chunk Size: {Config.CHUNK_SIZE}")
    
    overall_start = time.time()
    success_count = 0
    
    # Test Ollama connectivity first
    if test_ollama_connectivity():
        success_count += 1
    
    # Warm up RAG system
    if warm_up_rag_system():
        success_count += 1
    
    # Warm up deep analysis
    if warm_up_deep_analysis():
        success_count += 1
    
    total_time = time.time() - overall_start
    
    print(f"\n🎯 Warmup Summary:")
    print(f"   • Components warmed: {success_count}/3")
    print(f"   • Total warmup time: {total_time:.2f}s")
    
    if success_count == 3:
        print("🚀 System is fully warmed up and ready for optimal performance!")
        print("💡 First queries should now be significantly faster")
    elif success_count >= 2:
        print("⚡ System is mostly ready - some components may need first-use warmup")
    else:
        print("⚠️ System warmup incomplete - check error messages above")
    
    return success_count >= 2

def quick_warmup():
    """Quick warmup for development - just the essentials."""
    print("⚡ Quick System Warmup")
    print("=" * 25)
    
    try:
        # Just warm up the database and embeddings (most important)
        print("📚 Loading essentials...")
        start = time.time()
        
        embedding_func = get_cached_embedding_function()
        db = get_cached_db()
        
        elapsed = time.time() - start
        print(f"✅ Core components ready in {elapsed:.2f}s")
        print("🚀 System ready for basic operations!")
        return True
        
    except Exception as e:
        print(f"❌ Quick warmup failed: {str(e)}")
        return False

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Warm up Zitouna Bank AI Assistant")
    parser.add_argument("--quick", action="store_true", help="Quick warmup (essentials only)")
    parser.add_argument("--test-ollama", action="store_true", help="Test Ollama connectivity only")
    args = parser.parse_args()
    
    if args.quick:
        quick_warmup()
    elif args.test_ollama:
        test_ollama_connectivity()
    else:
        warm_up_complete_system()

# End of warmup.py

# Before starting your Streamlit app:
# python src/utils/warmup.py
# streamlit run ui.py

# Quick dev warmup:
# python src/utils/warmup.py --quick

# Check if Ollama models are working:
# python src/utils/warmup.py --test-ollama