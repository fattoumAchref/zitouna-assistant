import argparse
from langchain_community.vectorstores import Chroma
from core.embedding import get_embedding_function
import re
import time
from functools import lru_cache
from core.config import Config
import ollama
from chat_rag.query_rewriter import enhance_query_with_llm

# Global variables for caching components
_db_cache = None

def main():
    # Create CLI.
    parser = argparse.ArgumentParser()
    parser.add_argument("query_text", type=str, help="The query text.")
    args = parser.parse_args()
    query_text = args.query_text
    query_rag(query_text)

@lru_cache(maxsize=1)
def get_cached_embedding_function():
    """Cache the embedding function to avoid recreating it."""
    print("📊 Loading embedding function...")
    embedding_start = time.time()
    embedding_func = get_embedding_function()
    embedding_time = time.time() - embedding_start
    print(f"⏱️  Embedding function loaded: {embedding_time:.2f}s")
    return embedding_func

def get_cached_db():
    """Cache the database connection to avoid recreating it."""
    global _db_cache
    if _db_cache is None:
        print("🗄️  Loading vector database...")
        db_start = time.time()
        embedding_function = get_cached_embedding_function()
        _db_cache = Chroma(persist_directory=Config.CHROMA_PATH, embedding_function=embedding_function)
        db_time = time.time() - db_start
        print(f"⏱️  Vector database loaded: {db_time:.2f}s")
    else:
        print("✅ Using cached vector database")
    return _db_cache

def remove_think_tags(response):
    """Enhanced removal of think tags with better handling of incomplete responses."""
    # Remove complete think tag pairs
    cleaned = re.sub(r'<think>.*?</think>', '', response, flags=re.DOTALL)
    
    # Remove unclosed think tags (when response is cut off)
    cleaned = re.sub(r'<think>.*$', '', cleaned, flags=re.DOTALL)
    
    # Clean up extra whitespace
    cleaned = cleaned.strip()
    
    return cleaned

def query_rag(query: str, conversation_history=None):
    """Enhanced RAG query using ollama.chat() for natural conversation."""
    
    print(f"🔍 RAG Query: {query}")
    print(f"📜 Conversation history: {len(conversation_history) if conversation_history else 0} messages")
    
    total_start = time.time()

    try:
        # Step 1: Load database
        db_load_start = time.time()
        db = get_cached_db()
        db_load_time = time.time() - db_load_start
        print(f"⏱️  Database access: {db_load_time:.2f}s")
        
        # Step 2: Enhance query with LLM-powered rewriter
        rewriter_start = time.time()
        print(f"🔧 Starting query enhancement...")
        enhanced_search_query = enhance_query_with_llm(query, conversation_history)
        rewriter_time = time.time() - rewriter_start
        print(f"⏱️  Query rewriter total: {rewriter_time:.2f}s")
        
        # Step 3: Search for relevant documents using enhanced query
        search_start = time.time()
        print(f"🔍 Searching vector database with enhanced query...")
        results = db.similarity_search_with_score(enhanced_search_query, k=5)
        search_time = time.time() - search_start
        print(f"⏱️  Vector search: {search_time:.2f}s")
        print(f"🔍 Found {len(results)} relevant documents")
        
        # Step 4: Build document context
        context_start = time.time()
        document_context = build_document_context(results)
        context_time = time.time() - context_start
        print(f"⏱️  Document context building: {context_time:.2f}s")
        
        # Step 5: Prepare messages for ollama.chat
        message_start = time.time()
        messages = build_chat_messages(query, conversation_history, document_context)
        message_time = time.time() - message_start
        print(f"⏱️  Message preparation: {message_time:.2f}s")
        print(f"🔍 Sending {len(messages)} messages to ollama.chat")
        
        # Step 6: Generate response using ollama.chat
        deepseek_start = time.time()
        print(f"🤖 Calling DeepSeek-R1 for response generation...")
        
        response = ollama.chat(
            model=Config.LLM_MODEL,
            messages=messages,
            options={
                "temperature": 0.3,
                "top_p": 0.9,
                "top_k": 40,
                "num_ctx": 4096,
            }
        )
        
        deepseek_time = time.time() - deepseek_start
        print(f"⏱️  DeepSeek-R1 response time: {deepseek_time:.2f}s")
        
        # Step 7: Process and clean response
        processing_start = time.time()
        response_content = response['message']['content']
        cleaned_response = remove_think_tags(response_content)
        
        if not cleaned_response.strip():
            cleaned_response = "Je ne peux pas fournir une réponse complète basée sur les documents disponibles."
        
        # Format sources and return
        formatted_sources = format_sources(results)
        raw_sources = [doc.metadata.get("id", None) for doc, _ in results]
        
        processing_time = time.time() - processing_start
        print(f"⏱️  Response processing: {processing_time:.2f}s")
        
        # Total time calculation
        total_time = time.time() - total_start
        
        print(f"✅ Response generated: {len(cleaned_response)} chars")
        print(f"⏱️  **TOTAL PROCESSING TIME: {total_time:.2f}s**")
        print(f"📊 Time breakdown:")
        print(f"   - Database: {db_load_time:.2f}s")
        print(f"   - Query Rewriter: {rewriter_time:.2f}s") 
        print(f"   - Vector Search: {search_time:.2f}s")
        print(f"   - Context Building: {context_time:.2f}s")
        print(f"   - Message Prep: {message_time:.2f}s")
        print(f"   - DeepSeek-R1: {deepseek_time:.2f}s")
        print(f"   - Processing: {processing_time:.2f}s")
        
        return {
            "response": cleaned_response,
            "sources": formatted_sources,
            "raw_sources": raw_sources,
            "timing": {
                "total": total_time,
                "database": db_load_time,
                "query_rewriter": rewriter_time,
                "vector_search": search_time,
                "context_building": context_time,
                "message_prep": message_time,
                "deepseek": deepseek_time,
                "processing": processing_time
            }
        }
        
    except Exception as e:
        error_time = time.time() - total_start
        print(f"❌ Error generating response: {e}")
        print(f"⏱️  Error occurred after: {error_time:.2f}s")
        return {
            "response": "Désolé, une erreur s'est produite lors de la génération de la réponse.",
            "sources": [],
            "raw_sources": [],
            "timing": {
                "total": error_time,
                "error": True
            }
        }

def build_document_context(results):
    """Build document context from search results."""
    
    context_parts = []
    total_chars = 0
    max_context_chars = 2500  # More space for ollama.chat

    # Process each retrieved document in order of relevance (highest score first)
    for doc, score in results:
        # Extract document content and metadata
        doc_content = doc.page_content
        doc_type = doc.metadata.get("type", "")
        page = doc.metadata.get("page", "")
        source = doc.metadata.get("source", "")

        # Extract clean filename from full Windows path
        filename = source.split("\\")[-1].replace(".pdf", "") if source else "Document"
        
        # Create type-specific headers for better LLM understanding
        if "table" in doc_type.lower():
            header = f"[Tableau - {filename} - Page {page}]"
        else:
            header = f"[Document - {filename} - Page {page}]"

        # Combine header with content for structured context
        formatted_content = f"{header}\n{doc_content}"
        
        # Smart context fitting - try to include complete documents when possible
        if total_chars + len(formatted_content) < max_context_chars:
            # Document fits completely - add it and update counter
            context_parts.append(formatted_content)
            total_chars += len(formatted_content)
        else:
            # Document would exceed limit - try intelligent truncation
            remaining_chars = max_context_chars - total_chars
            # Only truncate if we have meaningful space left (200+ chars)
            if remaining_chars > 200:
                truncated = f"{header}\n{doc_content[:remaining_chars-50]}..."
                context_parts.append(truncated)
            break
        
    # Join all document sections with clear visual separators
    # The "---" helps LLM distinguish between different documents
    return "\n\n---\n\n".join(context_parts)

def build_chat_messages(query, conversation_history, document_context):
    """Build messages array for ollama.chat."""
    
    messages = []
    
    # System message with document context
    system_message = f"""Vous êtes l'Assistant IA de Conformité Bancaire de Zitouna Bank.

DOCUMENTS DE RÉFÉRENCE:
{document_context}

INSTRUCTIONS:
- Répondez en français de manière professionnelle et précise
- Utilisez l'historique de conversation pour maintenir le contexte
- Si la question fait référence à un sujet précédent, faites le lien explicitement  
- Basez vos réponses sur les documents fournis
- Soyez cohérent avec les réponses précédentes
- Pour les questions de suivi, référez-vous au contexte précédent
- Si une question est vague ou nécessite des précisions, demandez des clarifications
- Commencez votre réponse par "🕌 **Assistant Zitouna:**"
"""
    
    messages.append({
        "role": "system",
        "content": system_message
    })
    
    # Add relevant conversation history
    if conversation_history:
        # Filter and add recent meaningful messages
        for msg in conversation_history[-8:]:  # Last 8 messages for context
            role = msg.get("role", "")
            content = msg.get("content", "").strip()
            
            # Skip welcome messages and very short content
            if (role in ["user", "assistant"] and 
                content and len(content) > 10 and 
                "Bienvenue" not in content and
                "Je suis votre Assistant" not in content):
                
                # Clean assistant responses for context (remove emoji prefix)
                if role == "assistant":
                    content = re.sub(r'^🕌\s*\*\*Assistant Zitouna:\*\*\s*', '', content)
                
                messages.append({
                    "role": role,
                    "content": content
                })
    
    # Add current user query
    messages.append({
        "role": "user",
        "content": query
    })
    
    return messages

def format_sources(results):
    """Format sources in a user-friendly way for the UI."""
    
    # Initialize containers for building source list
    sources = []
    seen_pages = set()
    
    # Process each search result document
    for doc, score in results:
         # Extract metadata from the document
        metadata = doc.metadata
        source_path = metadata.get("source", "")
        page = metadata.get("page", "Unknown")
        doc_type = metadata.get("type", "document")
        
        # Extract clean filename from full Windows path
        if source_path:
            filename = source_path.split("\\")[-1].replace(".pdf", "")
        else:
            filename = "Document inconnu"
        
        # Create unique identifier to prevent duplicate page entries
        page_key = f"{filename}_page_{page}"
        
        # Only add source if we haven't seen this exact page before
        if page_key not in seen_pages:
            seen_pages.add(page_key)
            
            type_fr = "Tableau" if "table" in doc_type.lower() else "Document"
            
            sources.append({
                "filename": filename,
                "page": page,
                "type": type_fr,
                "score": round(score, 3) if score else 0,
                "display": f"📄 {filename} - Page {page} ({type_fr})"
            })
    
    return sources

if __name__ == "__main__":
    main()