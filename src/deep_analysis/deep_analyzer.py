import ollama
import time
from core.config import Config

class DeepDocumentAnalyzer:
    def __init__(self):
        self.analysis_templates = {
            "control_points": { # TODO: change the prompt to be follow the format of the table basing the response on the descriptions
                "system_prompt": """Tu es un expert en analyse de procédures bancaires. Ta tâche est d'identifier TOUS les points de contrôle dans une procédure complète.

        DÉFINITION DES POINTS DE CONTRÔLE:
        - Étapes où il faut "vérifier que" / "vérifier si" / "vérification de"
        - Étapes où il faut "veiller que" / "veiller à ce que"
        - Étapes où il faut "contrôler" / "effectuer un contrôle"
        - Étapes où il faut "s'assurer que" / "s'assurer de"
        - Étapes où il faut "valider" / "validation"
        - Étapes où il faut "approuver" / "approbation"
        - Étapes où il faut "autoriser" / "autorisation"
        - Étapes où il faut "examiner" / "examen"
        - Étapes où il faut "inspecter" / "inspection"
        - Étapes où il faut "réviser" / "révision"
        - Points de validation obligatoires
        - Autorisations requises

        IMPORTANT: Une activité peut:
        1. Être un point de contrôle en elle-même
        2. Contenir plusieurs points de contrôle
        3. Nécessiter plusieurs contrôles différents
        Analyse la description de chaque activité pour identifier TOUS les contrôles requis.

        MÉTHODES DE CONTRÔLE (à déduire du contexte):
        - MANUEL: L'agent doit effectuer tout le travail manuellement (vérification visuelle, lecture de documents, comparaison manuelle)
        - SEMI-AUTO: L'agent utilise un système/machine pour l'aider (consultation d'écran, utilisation d'outils informatiques, scan de documents)
        - AUTO: Le système détecte/vérifie automatiquement (contrôles automatiques, alertes système, validations informatiques)

        NATURE DU CONTRÔLE (à évaluer selon l'impact):
        - EXHAUSTIVE: Contrôle critique pour la conformité/sécurité (identité client, montants importants, conformité réglementaire)
        - MOYENNE: Contrôle important mais pas critique (documents de support, procédures standard)
        - FAIBLE: Contrôle de routine ou de forme (vérifications mineures, contrôles de cohérence)

        FORMAT DE RÉPONSE REQUIS:
        Présente les résultats sous forme de tableau avec ces colonnes exactes:
        | Point de Contrôle | Méthode | Nature | Acteur Responsable |

        EXEMPLE:
        | Point de Contrôle | Méthode | Nature | Acteur Responsable |
        |---|---|---|---|
        | Vérifier la validité de la CIN | MANUEL | EXHAUSTIVE | Agent commercial |
        | Contrôler la solvabilité via système | SEMI-AUTO | MOYENNE | Analyste crédit |
        | Validation automatique des signatures | AUTO | EXHAUSTIVE | Système bancaire |

        Sois exhaustif et précis. Analyse chaque activité pour identifier tous les contrôles qu'elle contient.""",
                
        "user_template": """DOCUMENT À ANALYSER:
            {document_content}

            TÂCHE: Identifier TOUS les points de contrôle dans cette procédure.

            Analyse le document complet et extrait:
            1. Tous les points où des vérifications, contrôles, ou validations sont requis
            2. Pour chaque point de contrôle, détermine la MÉTHODE (Manuel/Semi-auto/Auto)
            3. Pour chaque point de contrôle, évalue la NATURE (Exhaustive/Moyenne/Faible)
            4. Identifie l'acteur responsable de chaque contrôle

            ATTENTION: 
            - Une seule activité peut contenir plusieurs points de contrôle
            - Cherche tous les termes de contrôle: vérifier, veiller, contrôler, s'assurer, valider, approuver, autoriser, examiner, inspecter, réviser,...etc
            - Déduis la méthode et la nature du contrôle à partir du contexte

            Présente le résultat sous forme de tableau détaillé avec les 4 colonnes requises."""
            },
            
            "workflow_analysis": {
                "system_prompt": """Tu es un expert en analyse de workflows bancaires. Analyse les flux de processus et les étapes clés.""",
                "user_template": """Analyse le workflow complet de cette procédure: {document_content}"""
            },
            
            "compliance_check": {
                "system_prompt": """Tu es un expert en conformité bancaire. Identifie tous les aspects de conformité réglementaire.""",
                "user_template": """Analyse les exigences de conformité dans: {document_content}"""
            }
        }
    
    # TODO: Check for other possible templates and if having templates is necessary or restrective

    def analyze_document(self, document_content: str, analysis_type: str = "control_points", custom_query: str = None) -> dict:
        """Perform deep analysis of full document."""
        
        # print(f"🧠 Starting deep document analysis ({analysis_type})...")
        # print(f"📊 Document length: {len(document_content):,} characters")
        
        start_time = time.time()
        
        try:
            # Get analysis template
            if analysis_type in self.analysis_templates:
                template = self.analysis_templates[analysis_type]
                system_prompt = template["system_prompt"]
                user_prompt = template["user_template"].format(document_content=document_content)
            else:
                # Custom analysis
                system_prompt = "Tu es un expert en analyse documentaire bancaire. Analyse le document selon la demande utilisateur."
                user_prompt = f"DOCUMENT: {document_content}\n\nDEMANDE: {custom_query}"
            
            # Call DeepSeek for analysis
            print(f"🤖 Calling DeepSeek-R1 for deep analysis...")
            
            response = ollama.chat(
                model=Config.LLM_MODEL,  # DeepSeek-R1
                messages=[
                    {
                        "role": "system", 
                        "content": system_prompt
                    },
                    {
                        "role": "user",
                        "content": user_prompt
                    }
                ],
                options={
                    "temperature": 0.1,
                    "num_ctx": 32768,  # Large context for full document
                }
            )
            
            analysis_time = time.time() - start_time
            result_content = response['message']['content']
            
            # print(f"✅ Deep analysis completed in {analysis_time:.2f}s")
            # print(f"📝 Result length: {len(result_content):,} characters")
            
            return {
                "success": True,
                "analysis_type": analysis_type,
                "result": result_content,
                "analysis_time": analysis_time,
                "document_chars": len(document_content),
                "result_chars": len(result_content)
            }
            
        except Exception as e:
            error_time = time.time() - start_time
            print(f"❌ Deep analysis failed: {e}")
            
            return {
                "success": False,
                "analysis_type": analysis_type,
                "result": "",
                "analysis_time": error_time,
                "error": str(e)
            }