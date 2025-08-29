import ollama
from functools import lru_cache
from core.config import Config
import time
import json

def enhance_query_with_llm(query: str, conversation_history=None):
    """
    Use Llama3.2:3b to intelligently rewrite queries based on conversation context.
    Always processes the query - lets the LLM decide if enhancement is needed.
    """
    
    print(f"🔧 Query Rewriter: Processing '{query}'")
    start_time = time.time()

    try:
        # Build conversation context for the rewriter
        context_start = time.time()
        context_summary = build_context_summary(conversation_history)
        context_time = time.time() - context_start
        print(f"⏱️  Context building: {context_time:.2f}s")
        
        # If no meaningful context, just return original query
        if (context_summary == "Aucun contexte de conversation précédent." or 
            context_summary == "Aucun contexte de conversation significatif."):
            print(f"🔧 No context available, using original query: '{query}'")
            return query
        
        # Only enhance when we have meaningful context
        print(f"🔧 Context available, proceeding with enhancement...")
        
        # Create rewriter prompt
        rewriter_prompt = build_rewriter_prompt(query, context_summary)
        
        # Use Llama3.2:3b for fast query enhancement
        llm_start = time.time()
        print(f"🤖 Calling Llama3.2:3b for query rewriting...")
        
        response = ollama.chat(
            model="llama3.2:3b",  # Fast model for query rewriting
            messages=[
                {
                    "role": "system",
                    "content": "You are a strict **query rewriting assistant**. "
                    "Your job is to transform vague or ambiguous user queries into clear, explicit ones, "
                    "using only the provided conversation context. "
                    "Instructions:\n"
                    "1. If the query is already clear, return it as-is.\n"
                    "2. If it contains vague references (e.g. 'le premier', 'ses composants'), replace them with specific terms from the context.\n"
                    "3. If there's no context, return the original query without change.\n"
                    "**Never answer the query. Never invent information. Only rewrite. Return only the rewritten query.**"
                },
                {
                    "role": "user",
                    "content": rewriter_prompt
                }
            ],
            options={
                "temperature": 0.1,  # Low temperature for consistent rewriting
                "top_p": 0.8,
                "num_ctx": 2048,     # Smaller context for speed
            }
        )


        llm_time = time.time() - llm_start
        print(f"⏱️  Llama3.2:3b response time: {llm_time:.2f}s")
        
        raw_output = response['message']['content'].strip()
        print(f"🔧 Raw rewriter response: '{raw_output}'")

        try:
            # Handle markdown code blocks
            if "```json" in raw_output:
                start = raw_output.find("```json") + 7
                end = raw_output.find("```", start)
                json_str = raw_output[start:end].strip()
            else:
                json_str = raw_output
            
            parsed = json.loads(json_str)
            enhanced_query = parsed.get("rewritten_query", "").strip()
            
            if not enhanced_query:  # Empty or None
                print("⚠️ Empty rewritten_query in JSON, using original")
                enhanced_query = query
                
        except json.JSONDecodeError as e:
            print(f"⚠️ JSON parsing failed: {e}")
            print(f"⚠️ Raw response: {raw_output}")
            enhanced_query = query  # Don't try to clean raw output, just use original

        # enhanced_query = response['message']['content'].strip()
        # print(f"🔧 Raw rewriter response: '{enhanced_query}'")  # DEBUG
        
        # Clean up the response
        # enhanced_query = clean_enhanced_query(enhanced_query)
        # print(f"🔧 Cleaned rewriter response: '{enhanced_query}'")  # DEBUG
    
        # Safety check - make sure enhancement is reasonable
        if is_reasonable_enhancement(query, enhanced_query):
            # if enhanced_query.lower() != query.lower():
            #     print(f"🔧 Query enhanced: '{query}' → '{enhanced_query}'") # DEBUG
            # else:
            #     print(f"🔧 Query unchanged (already clear): '{query}'") # DEBUG

            total_time = time.time() - start_time
            print(f"⏱️  Total Query Rewriter time: {total_time:.2f}s")
            
            return enhanced_query
        else:
            print(f"🔧 Enhancement rejected, using original query")
            total_time = time.time() - start_time
            print(f"⏱️  Total Query Rewriter time: {total_time:.2f}s")
            
            return query
            
    except Exception as e:
        error_time = time.time() - start_time
        print(f"❌ Query rewriter error: {e}")
        print(f"🔧 Falling back to original query: '{query}'")
        print(f"⏱️  Query Rewriter error time: {error_time:.2f}s")
        return query

def build_context_summary(conversation_history):
    """Build context summary from conversation history."""
    
    if not conversation_history or len(conversation_history) <= 1:
        return "Aucun contexte de conversation précédent."
    
    # Get recent messages (last 6 messages, excluding current)
    recent_messages = conversation_history[:-1][-6:] if len(conversation_history) > 1 else []
    
    context_parts = []
    
    for msg in recent_messages:
        role = msg.get("role", "")
        content = msg.get("content", "").strip()
        
        # Skip welcome messages only
        if (not content or "Bienvenue" in content or "Je suis votre Assistant" in content):
            continue
        
        if role == "user":
            context_parts.append(f"Q: {content}")
        elif role == "assistant":
            # Clean formatting but keep ALL content
            cleaned = content.replace("🕌 **Assistant Zitouna:**", "").strip()
            context_parts.append(f"R: {cleaned}")
    
    if not context_parts:
        return "Aucun contexte de conversation significatif."
    
    return "\n".join(context_parts[-4:])  # Keep last 4 exchanges

def build_rewriter_prompt(query, context_summary):
    """Build the prompt for the query rewriter."""
    
     # Special handling for no context
    if (context_summary == "Aucun contexte de conversation précédent." or 
        context_summary == "Aucun contexte de conversation significatif."):
        return query  # Just skip enhancement entirely
    
    else:
        prompt = f"""CONTEXTE:
            {context_summary}

            Requête utilisateur: "{query}"

            Transforme cette requête si nécessaire pour la rendre plus explicite selon le contexte. 
            Ne réponds PAS à la requête. Ne donne AUCUNE explication. 
            Retourne UNIQUEMENT la requête réécrite dans ce format JSON :

            {{"rewritten_query": "..."}}"""

    return prompt

def clean_enhanced_query(enhanced_query):
    """Clean up the enhanced query response."""
    
    # Remove common response prefixes
    prefixes_to_remove = [
        "requête améliorée:",
        "requête améliorée :",
        "voici la requête améliorée:",
        "la requête améliorée est:",
        "requête:",
    ]
    
    cleaned = enhanced_query.lower()
    for prefix in prefixes_to_remove:
        if cleaned.startswith(prefix):
            enhanced_query = enhanced_query[len(prefix):].strip()
            break
    
    # Remove quotes if the entire query is quoted
    enhanced_query = enhanced_query.strip('"\'')
    
    # Remove trailing punctuation that might have been added
    enhanced_query = enhanced_query.rstrip('.!?')
    
    return enhanced_query.strip()

def is_reasonable_enhancement(original_query, enhanced_query):
    """Check if the enhancement is reasonable and not too different."""
    
    # Basic sanity checks
    if not enhanced_query or len(enhanced_query) < 3:
        return False
    
    # Enhanced query shouldn't be ridiculously long
    if len(enhanced_query) > len(original_query) * 6:  # Was 4, now 6
        return False
    
    original_words = set(original_query.lower().split())
    enhanced_words = set(enhanced_query.lower().split())
    
    # For referential queries (like "la premiere"), be very lenient
    referential_indicators = ["premiere", "première", "deuxieme", "deuxième", "ses", "comment", "qui", "quoi"]
    if any(indicator in original_query.lower() for indicator in referential_indicators):
        print(f"🔧 Referential query detected, accepting enhancement")
        return True  # Accept almost any enhancement for referential queries
    
    # If original query is very short, be more lenient
    if len(original_query.split()) <= 3:
        return True  # Short queries can be significantly enhanced
    
    # For longer queries, be more strict but still reasonable
    overlap_ratio = len(original_words & enhanced_words) / len(original_words)
    if overlap_ratio < 0.2:  # Was 0.3, now 0.2 (more lenient)
        print(f"🔧 Low overlap ({overlap_ratio:.2f}), but might be valid enhancement")
        return True  # Still accept it - let the model decide
    
    return True  # Default to accepting enhancements