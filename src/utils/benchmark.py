#!/usr/bin/env python3
"""
Performance benchmark script for Zitouna Bank AI Compliance Assistant
Tests both RAG chat and Deep Analysis components
"""
import time
import sys
import os
from pathlib import Path

# Add the src directory to the path for imports
current_dir = Path(__file__).parent
src_path = current_dir.parent
sys.path.insert(0, str(src_path))

# Import updated components
from chat_rag.rag_query import query_rag, get_cached_db
from deep_analysis.document_analyzer import DocumentAnalysisRouter
from deep_analysis.document_loader import FullDocumentLoader
from deep_analysis.deep_analyzer import DeepDocumentAnalyzer
from core.config import Config

def benchmark_rag_query(query: str, iterations: int = 3):
    """Benchmark a RAG chat query with multiple iterations."""
    print(f"\n🔍 Benchmarking RAG Query: '{query}'")
    print(f"Running {iterations} iterations...\n")
    
    times = []
    
    for i in range(iterations):
        start_time = time.time()
        try:
            # Test with conversation history (realistic scenario)
            conversation_history = [
                {"role": "user", "content": "Bonjour"},
                {"role": "assistant", "content": "Bonjour! Comment puis-je vous aider avec la conformité?"}
            ]
            
            result = query_rag(query, conversation_history)
            end_time = time.time()
            elapsed = end_time - start_time
            times.append(elapsed)
            
            # Show response info
            if isinstance(result, dict):
                response_length = len(result.get("response", ""))
                sources_count = len(result.get("sources", []))
                print(f"Iteration {i+1}: {elapsed:.2f}s | Response: {response_length} chars | Sources: {sources_count}")
            else:
                print(f"Iteration {i+1}: {elapsed:.2f}s | Response: {len(str(result))} chars")
                
        except Exception as e:
            print(f"Iteration {i+1}: ERROR - {str(e)}")
    
    if times:
        avg_time = sum(times) / len(times)
        min_time = min(times)
        max_time = max(times)
        
        print(f"\n📊 RAG Results:")
        print(f"Average time: {avg_time:.2f}s")
        print(f"Fastest time: {min_time:.2f}s")
        print(f"Slowest time: {max_time:.2f}s")
        
        if len(times) > 1:
            speedup = times[0] / avg_time if avg_time > 0 else 0
            print(f"Speedup after caching: {speedup:.2f}x")
    
    return times

def benchmark_deep_analysis(query: str, iterations: int = 2):
    """Benchmark deep document analysis with multiple iterations."""
    print(f"\n🧠 Benchmarking Deep Analysis: '{query}'")
    print(f"Running {iterations} iterations...\n")
    
    times = []
    
    try:
        # Initialize components once
        router = DocumentAnalysisRouter()
        loader = FullDocumentLoader()
        analyzer = DeepDocumentAnalyzer()
        
        for i in range(iterations):
            start_time = time.time()
            try:
                # Step 1: Route to document
                routing_result = router.route_for_analysis(query)
                
                if not routing_result["selected_document"]:
                    print(f"Iteration {i+1}: ERROR - No document found")
                    continue
                
                # Step 2: Load document
                doc_result = loader.load_full_document(routing_result["file_path"])
                
                if not doc_result["success"]:
                    print(f"Iteration {i+1}: ERROR - Document loading failed")
                    continue
                
                # Step 3: Analyze
                analysis_result = analyzer.analyze_document(
                    doc_result["content"],
                    routing_result.get("analysis_type", "control_points"),
                    query
                )
                
                end_time = time.time()
                elapsed = end_time - start_time
                times.append(elapsed)
                
                # Show analysis info
                if analysis_result["success"]:
                    result_length = len(analysis_result["result"])
                    analysis_time = analysis_result.get("analysis_time", 0)
                    print(f"Iteration {i+1}: {elapsed:.2f}s total | Analysis: {analysis_time:.2f}s | Result: {result_length} chars")
                else:
                    print(f"Iteration {i+1}: {elapsed:.2f}s | ERROR - {analysis_result.get('error')}")
                    
            except Exception as e:
                end_time = time.time()
                elapsed = end_time - start_time
                print(f"Iteration {i+1}: {elapsed:.2f}s | ERROR - {str(e)}")
        
    except Exception as e:
        print(f"❌ Deep analysis benchmark failed to initialize: {str(e)}")
        return []
    
    if times:
        avg_time = sum(times) / len(times)
        min_time = min(times)
        max_time = max(times)
        
        print(f"\n📊 Deep Analysis Results:")
        print(f"Average time: {avg_time:.2f}s")
        print(f"Fastest time: {min_time:.2f}s")
        print(f"Slowest time: {max_time:.2f}s")
    
    return times

def test_system_health():
    """Test basic system health and component availability."""
    print("\n🏥 System Health Check")
    print("=" * 40)
    
    health_status = {}
    
    # Test 1: Database connectivity
    try:
        db = get_cached_db()
        health_status["database"] = "✅ OK"
        print("✅ ChromaDB: Connected")
    except Exception as e:
        health_status["database"] = f"❌ Error: {str(e)}"
        print(f"❌ ChromaDB: {str(e)}")
    
    # Test 2: Document routing
    try:
        router = DocumentAnalysisRouter()
        test_result = router.route_for_analysis("test query")
        health_status["routing"] = "✅ OK"
        print("✅ Document Router: Working")
    except Exception as e:
        health_status["routing"] = f"❌ Error: {str(e)}"
        print(f"❌ Document Router: {str(e)}")
    
    # Test 3: Document loader
    try:
        loader = FullDocumentLoader()
        health_status["loader"] = "✅ OK"
        print("✅ Document Loader: Ready")
    except Exception as e:
        health_status["loader"] = f"❌ Error: {str(e)}"
        print(f"❌ Document Loader: {str(e)}")
    
    # Test 4: Deep analyzer
    try:
        analyzer = DeepDocumentAnalyzer()
        health_status["analyzer"] = "✅ OK"
        print("✅ Deep Analyzer: Ready")
    except Exception as e:
        health_status["analyzer"] = f"❌ Error: {str(e)}"
        print(f"❌ Deep Analyzer: {str(e)}")
    
    return health_status

def run_comprehensive_benchmark():
    """Run comprehensive performance tests for the banking compliance system."""
    print("🏛️ Zitouna Bank AI Compliance Assistant - Performance Benchmark")
    print("=" * 70)
    
    # System health check first
    health_status = test_system_health()
    
    # Only proceed if basic components are healthy
    if "❌" in str(health_status):
        print("\n⚠️ System health issues detected. Fix errors before benchmarking.")
        return
    
    print(f"\n🔧 Configuration:")
    print(f"   • LLM Model: {Config.LLM_MODEL}")
    print(f"   • Rewriter Model: {Config.REWRITER_MODEL}")
    print(f"   • Embedding Model: {Config.EMBEDDING_MODEL}")
    print(f"   • Vector Search K: {Config.VECTOR_SEARCH_K}")
    print(f"   • Chunk Size: {Config.CHUNK_SIZE}")
    
    # Initialize system (this will create caches)
    print("\n🔧 Initializing system components...")
    start_init = time.time()
    try:
        db = get_cached_db()
        end_init = time.time()
        print(f"✅ System initialized in {end_init - start_init:.2f}s")
    except Exception as e:
        print(f"❌ Failed to initialize system: {str(e)}")
        return
    
    # RAG Chat Tests
    print("\n" + "="*50)
    print("🗣️ RAG CHAT PERFORMANCE TESTS")
    print("="*50)
    
    rag_queries = [
        "Quelle est notre politique KYC pour les entreprises?",
        "Comment effectuer une vérification PEP?",  
        "Quelles sont les procédures d'ouverture de compte?",
        "Quels sont les contrôles obligatoires en conformité?"
    ]
    
    rag_times = []
    for query in rag_queries:
        times = benchmark_rag_query(query, iterations=2)
        if times:
            rag_times.extend(times)
    
    # Deep Analysis Tests
    print("\n" + "="*50)
    print("🔍 DEEP ANALYSIS PERFORMANCE TESTS")
    print("="*50)
    
    analysis_queries = [
        "Identifier tous les points de contrôle dans la procédure",
        "Analyser le workflow complet de cette procédure"
    ]
    
    analysis_times = []
    for query in analysis_queries:
        times = benchmark_deep_analysis(query, iterations=1)  # Only 1 iteration due to time
        if times:
            analysis_times.extend(times)
    
    # Overall Performance Summary
    print("\n" + "="*50)
    print("🎯 OVERALL PERFORMANCE SUMMARY")
    print("="*50)
    
    if rag_times:
        avg_rag = sum(rag_times) / len(rag_times)
        print(f"📊 RAG Chat Performance:")
        print(f"   • Queries tested: {len(rag_times)}")
        print(f"   • Average response time: {avg_rag:.2f}s")
        print(f"   • Best response time: {min(rag_times):.2f}s")
        print(f"   • Rating: {'🚀 Excellent' if avg_rag < 10 else '⚡ Good' if avg_rag < 20 else '🐌 Needs improvement'}")
    
    if analysis_times:
        avg_analysis = sum(analysis_times) / len(analysis_times)
        print(f"\n🧠 Deep Analysis Performance:")
        print(f"   • Analyses tested: {len(analysis_times)}")
        print(f"   • Average analysis time: {avg_analysis:.2f}s")
        print(f"   • Best analysis time: {min(analysis_times):.2f}s")
        print(f"   • Rating: {'🚀 Excellent' if avg_analysis < 60 else '⚡ Good' if avg_analysis < 120 else '🐌 Needs improvement'}")
    
    # Performance recommendations
    print(f"\n💡 Performance Recommendations:")
    if rag_times and sum(rag_times) / len(rag_times) > 15:
        print("   • Consider using SSD storage for vector database")
        print("   • Increase RAM allocation if possible")
        print("   • Check Ollama model loading times")
    
    if analysis_times and sum(analysis_times) / len(analysis_times) > 90:
        print("   • Document filtering is reducing processing time effectively")
        print("   • Consider batch processing for multiple analyses")
    
    print("\n🎉 Benchmark completed!")

def quick_test():
    """Quick single-query test for development."""
    print("⚡ Quick Performance Test")
    print("=" * 30)
    
    # Quick RAG test
    start = time.time()
    try:
        result = query_rag("Quelle est notre politique KYC?")
        end = time.time()
        print(f"✅ RAG Query: {end - start:.2f}s")
        
        if isinstance(result, dict):
            print(f"   • Response length: {len(result.get('response', ''))} chars")
            print(f"   • Sources found: {len(result.get('sources', []))}")
        
    except Exception as e:
        print(f"❌ RAG Query failed: {str(e)}")

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Benchmark Zitouna Bank AI Assistant")
    parser.add_argument("--quick", action="store_true", help="Run quick test only")
    parser.add_argument("--health", action="store_true", help="Run health check only")
    args = parser.parse_args()
    
    if args.quick:
        quick_test()
    elif args.health:
        test_system_health()
    else:
        run_comprehensive_benchmark()

# End of benchmark.py
# Full comprehensive benchmark
# python src/utils/benchmark.py

# Quick test for development
# python src/utils/benchmark.py --quick

# System health check only  
# python src/utils/benchmark.py --health