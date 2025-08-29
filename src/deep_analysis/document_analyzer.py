import ollama
import json
import re
from pathlib import Path
import os

class DocumentAnalysisRouter:
    def __init__(self, documents_config_path="config/documents.json"):
        self.documents_config = self.load_documents_config(documents_config_path)
    
    def load_documents_config(self, config_path):
        """Load document registry from config file for easy scaling."""
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            # Default config with CORRECT file paths
            print(f"⚠️ Config file not found at {config_path}, using defaults")
            return {
                "documents": {
                    "PR-CLT-P02-E01": {
                        "name": "Procédure Entrée en Relation Personne Physique",
                        "description": "Gestion complète de l'entrée en relation avec nouveaux clients personnes physiques",
                        "keywords": ["entrée en relation", "client", "identification", "kyc", "aml", "personne physique", "nouvelle relation"],
                        "file_path": "data/compliance/PR-CLT-P02-E01.pdf",  # FIXED PATH
                        "type": "procedure",
                        "department": "Client"
                    },
                    "PR-CPT-P04-E01": {
                        "name": "Procédure Ouverture Compte Dépôt PP",
                        "description": "Procédures complètes d'ouverture de comptes de dépôt pour personnes physiques",
                        "keywords": ["ouverture compte", "dépôt", "compte bancaire", "ouverture", "comptes", "personne physique"],
                        "file_path": "data/compliance/PR-CPT-P04-E01.pdf",  # FIXED PATH
                        "type": "procedure",
                        "department": "Comptes"
                    }
                }
            }
    
# TODO: still uses keyword fallback

    def route_for_analysis(self, user_query: str) -> dict:
        """Route query to appropriate document with LLM first, keywords as fallback."""
        
        # print(f"🎯 Routing query: {user_query}")
        
        # STEP 1: Try LLM routing FIRST with dynamic document info
        try:
            print(f"🤖 Calling LLM for routing...")
            
            # Build dynamic document list from config
            documents_info = []
            for doc_id, doc_data in self.documents_config["documents"].items():
                doc_info = f"""- {doc_id}: {doc_data["name"]}
    Description: {doc_data["description"]}
    Mots-clés: {", ".join(doc_data["keywords"])}
    Département: {doc_data["department"]}"""
                documents_info.append(doc_info)
            
            documents_text = "\n".join(documents_info)
            
            # Enhanced routing prompt with full document information
            routing_prompt = f"""Tu es un expert en routage de documents bancaires. Analyse cette requête et choisis le document le plus approprié.

    REQUÊTE: "{user_query}"

    DOCUMENTS DISPONIBLES:
    {documents_text}

    INSTRUCTIONS:
    1. Analyse la requête pour identifier les concepts clés
    2. Compare avec les descriptions et mots-clés de chaque document
    3. Choisis le document le plus pertinent
    4. Assigne un score de confiance basé sur la correspondance

    Réponds UNIQUEMENT avec un JSON valide dans ce format exact:
    {{"selected_document": "ID_DU_DOCUMENT", "confidence": 0.95, "reasoning": "Explication de ton choix"}}

    Si aucun document ne correspond:
    {{"selected_document": null, "confidence": 0.0, "reasoning": "Aucun document approprié trouvé"}}

    EXEMPLES:
    - Pour "ouverture de compte" → PR-CPT-P04-E01
    - Pour "identification client" → PR-CLT-P02-E01"""

            response = ollama.chat(
                model="llama3.2:3b",
                messages=[
                    {
                        "role": "system",
                        "content": "Tu es un assistant de routage bancaire expert. Tu analyses les requêtes et choisis le bon document. Réponds toujours avec du JSON valide uniquement."
                    },
                    {
                        "role": "user",
                        "content": routing_prompt
                    }
                ],
                options={
                    "temperature": 0.1, 
                    "num_ctx": 2048,  # Increased for longer document list
                    "top_p": 0.9
                }
            )
            
            response_text = response['message']['content'].strip()
            # print(f"🔍 LLM Response: {response_text}")
            
            # Try to extract JSON from response
            result = self.parse_json_response(response_text)
            
            if result and result.get("selected_document"):
                # Add file path to result
                doc_id = result["selected_document"]
                if doc_id in self.documents_config["documents"]:
                    doc_info = self.documents_config["documents"][doc_id]
                    result["file_path"] = doc_info["file_path"]
                    result["document_name"] = doc_info["name"]
                    result["analysis_type"] = "control_points"
                    
                    # Use LLM reasoning if provided, otherwise create one
                    if not result.get("reasoning"):
                        result["reasoning"] = f"Sélection LLM pour {doc_info['name']}"
                    
                    print(f"✅ LLM routing successful: {doc_id}")
                    print(f"💭 LLM reasoning: {result.get('reasoning', 'No reasoning provided')}")
                    return result
                else:
                    print(f"❌ LLM selected unknown document: {doc_id}")
            
            # If LLM didn't find a match, continue to fallbacks
            print("⚠️ LLM routing didn't find a match, trying fallbacks...")
            
        except Exception as e:
            print(f"❌ LLM routing error: {e}")
            print("🔄 Falling back to keyword matching...")
        
        # STEP 2: Enhanced keyword fallback using config keywords
        print(f"🔍 Using enhanced keyword fallback analysis...")
        query_lower = user_query.lower()
        
        # Score documents based on keyword matches from config
        doc_scores = {}
        
        for doc_id, doc_data in self.documents_config["documents"].items():
            score = 0
            matched_keywords = []
            
            # Check each keyword from the config
            for keyword in doc_data["keywords"]:
                if keyword.lower() in query_lower:
                    score += len(keyword.split())  # Multi-word keywords get higher score
                    matched_keywords.append(keyword)
            
            # Bonus for description matches
            if any(word in doc_data["description"].lower() for word in query_lower.split()):
                score += 0.5
            
            doc_scores[doc_id] = {
                "score": score,
                "matched_keywords": matched_keywords,
                "doc_data": doc_data
            }
        
        # Find best match
        best_doc_id = max(doc_scores.keys(), key=lambda x: doc_scores[x]["score"])
        best_score_data = doc_scores[best_doc_id]
        
        if best_score_data["score"] > 0:
            # print(f"🎯 Keyword fallback matched: {best_doc_id}")
            # print(f"📊 Score: {best_score_data['score']}")
            # print(f"🔑 Matched keywords: {best_score_data['matched_keywords']}")
            
            doc_data = best_score_data["doc_data"]
            file_path = doc_data["file_path"]
            
            # DEBUG: Check if file exists
            # print(f"🔍 Checking file existence: {file_path}")
            if os.path.exists(file_path):
                print(f"✅ File exists: {file_path}")
            else:
                print(f"❌ File NOT found: {file_path}")
                file_path = self.find_file_fallback(file_path)
            
            return {
                "selected_document": best_doc_id,
                "confidence": min(0.9, best_score_data["score"] / 3),  # Scale confidence
                "analysis_type": "control_points",
                "reasoning": f"Correspondance par mots-clés: {', '.join(best_score_data['matched_keywords'])}",
                "file_path": file_path,
                "document_name": doc_data["name"]
            }
        
        # STEP 3: Ultimate fallback - default to account opening procedure
        # print("🔄 No keyword matches, using ultimate fallback: PR-CPT-P04-E01")
        default_doc = self.documents_config["documents"]["PR-CPT-P04-E01"]
        
        return {
            "selected_document": "PR-CPT-P04-E01",
            "confidence": 0.5,
            "analysis_type": "control_points",
            "reasoning": "Fallback par défaut - aucune correspondance trouvée",
            "file_path": default_doc["file_path"],
            "document_name": default_doc["name"]
        }

    def find_file_fallback(self, original_path):
        """Try to find file in different locations."""
        filename = os.path.basename(original_path)
        possible_paths = [
            original_path,
            f"data/compliance/{filename}",
            f"data/{filename}",
            f"./data/compliance/{filename}",
            f"./data/{filename}"
        ]
        
        for path in possible_paths:
            if os.path.exists(path):
                print(f"✅ Found file at: {path}")
                return path
        
        print("❌ File not found in any expected location")
        # List what's actually in the directories
        for check_dir in ["data", "data/compliance"]:
            if os.path.exists(check_dir):
                files = os.listdir(check_dir)
                # print(f"📁 Contents of {check_dir}: {files}")
        
        return original_path  # Return original even if not found
    
    def parse_json_response(self, response_text: str) -> dict:
        """Robust JSON parsing with multiple fallback strategies."""
        
        # Strategy 1: Direct JSON parsing
        try:
            return json.loads(response_text)
        except json.JSONDecodeError:
            pass
        
        # Strategy 2: Extract JSON from markdown code blocks
        json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', response_text, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group(1))
            except json.JSONDecodeError:
                pass
        
        # Strategy 3: Find JSON-like patterns
        json_match = re.search(r'\{[^{}]*"selected_document"[^{}]*\}', response_text)
        if json_match:
            try:
                return json.loads(json_match.group(0))
            except json.JSONDecodeError:
                pass
        
        # Strategy 4: Extract document name manually
        if "PR-CPT-P04-E01" in response_text:
            return {
                "selected_document": "PR-CPT-P04-E01",
                "confidence": 0.8
            }
        elif "PR-CLT-P02-E01" in response_text:
            return {
                "selected_document": "PR-CLT-P02-E01", 
                "confidence": 0.8
            }
        
        print(f"❌ Could not parse JSON from: {response_text}")
        return None