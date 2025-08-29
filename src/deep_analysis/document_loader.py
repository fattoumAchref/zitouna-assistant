import PyPDF2
from pathlib import Path
import fitz  # PyMuPDF - better for text extraction

class FullDocumentLoader:
    def __init__(self):
        self.max_chars = 200000  # Roughly 50k tokens for DeepSeek
        self.enable_page_filtering = True  # Enable intelligent page filtering
        self.min_table_confidence = 0.6   # Minimum confidence to consider a table
        
    def load_full_document(self, file_path: str, filter_table_pages_only: bool = None) -> dict:
        """Load complete document content for analysis with enhanced table extraction."""
        
        print(f"🔍 Attempting to load document: {file_path}")
        
        # Auto-enable filtering for large documents if not specified
        if filter_table_pages_only is None:
            filter_table_pages_only = self.enable_page_filtering
        
        try:
            file_path = Path(file_path)
            
            # DEBUG: Current working directory and file path resolution
            import os
            # current_dir = os.getcwd()
            # print(f"📁 Current working directory: {current_dir}")
            # print(f"🎯 Resolved file path: {file_path.resolve()}")
            # print(f"📄 File exists check: {file_path.exists()}")
            
            if not file_path.exists():
                # Try different path variations
                alternative_paths = [
                    Path(file_path.name),  # Just filename
                    Path("data") / file_path.name,  # data/filename
                    Path("data/compliance") / file_path.name,  # data/compliance/filename
                    Path("./data/compliance") / file_path.name,  # ./data/compliance/filename
                ]
                
                print(f"❌ File not found at: {file_path}")
                print(f"🔍 Trying alternative paths...")
                
                for alt_path in alternative_paths:
                    print(f"  📁 Checking: {alt_path}")
                    if alt_path.exists():
                        print(f"  ✅ Found at: {alt_path}")
                        file_path = alt_path
                        break
                else:
                    # List directory contents for debugging
                    for check_dir in [".", "data", "data/compliance"]:
                        check_path = Path(check_dir)
                        if check_path.exists() and check_path.is_dir():
                            contents = list(check_path.iterdir())
                            print(f"📁 Contents of {check_dir}: {[f.name for f in contents]}")
                    
                    raise FileNotFoundError(f"Document not found: {file_path}")
            
            print(f"✅ Successfully located file: {file_path}")
            
            if file_path.suffix.lower() == '.pdf':
                content, metadata = self.extract_pdf_content_with_intelligent_filtering(
                    file_path, filter_table_pages_only
                )
            else:
                raise ValueError(f"Unsupported file type: {file_path.suffix}")
 
            # Check if content is too long (after filtering)
            if len(content) > self.max_chars:
                content = self.smart_truncate(content)
                truncated = True
            else:
                truncated = False
            
            return {
                "content": content,
                "file_path": str(file_path),
                "file_name": file_path.name,
                "character_count": len(content),
                "truncated": truncated,
                "success": True,
                **metadata  # Include filtering metadata
            }
            
        except Exception as e:
            return {
                "content": "",
                "file_path": str(file_path) if 'file_path' in locals() else "unknown",
                "file_name": "unknown",
                "character_count": 0,
                "truncated": False,
                "success": False,
                "error": str(e)
            }
    
    def extract_pdf_content_with_intelligent_filtering(self, pdf_path: Path, filter_table_pages: bool = True) -> tuple:
        """Extract PDF content with intelligent page filtering based on table presence."""
        
        try:
            doc = fitz.open(pdf_path)
            total_pages = doc.page_count
            
            print(f"📊 Analyzing {total_pages} pages for content filtering...")
            
            # Phase 1: Analyze all pages to identify content types
            page_analysis = []
            
            for page_num in range(total_pages):
                page = doc[page_num]
                analysis = self.analyze_page_content(page, page_num)
                page_analysis.append(analysis)
                
                print(f"  📄 Page {page_num + 1}: {analysis['summary']}")
            
            # Phase 2: Decide which pages to include
            if filter_table_pages:
                selected_pages = self.select_important_pages(page_analysis)
                print(f"🎯 Selected {len(selected_pages)}/{total_pages} pages with important content")
            else:
                selected_pages = list(range(total_pages))
                print(f"📑 Processing all {total_pages} pages (filtering disabled)")
            
            # Phase 3: Extract content from selected pages
            full_text = ""
            tables_found = 0
            
            for page_num in selected_pages:
                page = doc[page_num]
                page_analysis_data = page_analysis[page_num]
                
                print(f"  🔍 Processing page {page_num + 1}...")
                
                # Extract content based on what we found
                page_content = self.extract_page_content_enhanced(page, page_num, page_analysis_data)
                
                if page_content:
                    full_text += page_content + "\n"
                    tables_found += len(page_analysis_data.get('tables', []))
            
            doc.close()
            
            # Metadata about the filtering process
            metadata = {
                "total_pages": total_pages,
                "pages_processed": len(selected_pages),
                "pages_filtered_out": total_pages - len(selected_pages),
                "filtering_enabled": filter_table_pages,
                "tables_found": tables_found,
                "selected_pages": selected_pages
            }
            
            print(f"✅ Content extraction completed:")
            print(f"  📊 Tables found: {tables_found}")
            print(f"  📄 Pages processed: {len(selected_pages)}/{total_pages}")
            print(f"  📝 Total characters: {len(full_text):,}")
            
            return full_text.strip(), metadata
            
        except Exception as e:
            print(f"⚠️ Enhanced content extraction failed: {e}")
            # Fallback to basic extraction
            content = self.extract_pdf_pypdf2(pdf_path)
            metadata = {
                "total_pages": "unknown",
                "pages_processed": "all",
                "filtering_enabled": False,
                "fallback_used": True
            }
            return content, metadata
    
    def analyze_page_content(self, page, page_num: int) -> dict:
        """Analyze a single page to determine its content type and importance."""
        
        analysis = {
            "page_num": page_num,
            "has_tables": False,
            "table_count": 0,
            "tables": [],
            "has_organigramme": False,
            "has_substantial_text": False,
            "text_length": 0,
            "importance_score": 0,
            "content_types": [],
            "summary": ""
        }
        
        try:
            # Detect tables using the same methods as load_docs.py
            table_regions = self.detect_tables_on_page(page)
            
            # Filter high-confidence tables
            good_tables = [t for t in table_regions if t.get('confidence', 0) >= self.min_table_confidence]
            
            analysis["has_tables"] = len(good_tables) > 0
            analysis["table_count"] = len(good_tables)
            analysis["tables"] = good_tables
            
            # Analyze text content
            page_text = page.get_text()
            analysis["text_length"] = len(page_text.strip())
            analysis["has_substantial_text"] = analysis["text_length"] > 200
            
            # USE THE PROVEN ORGANIGRAMME DETECTION FROM load_docs.py
            analysis["has_organigramme"] = self.detect_organigramme_like_load_docs(page_text)
            
            # Calculate importance score - SIMPLIFIED LOGIC
            score = 0
            
            # SIMPLIFIED: Tables are equally important regardless of count
            if analysis["has_tables"]:
                score += 20  # Flat score for ANY table presence
                analysis["content_types"].append("tables")
            
            # Substantial text content (bonus, not primary factor)
            if analysis["has_substantial_text"]:
                score += 3
                analysis["content_types"].append("text")
            
            # Organigrammes are less important for control points
            if analysis["has_organigramme"]:
                score -= 2  # Reduce importance
                analysis["content_types"].append("organigramme")
            
            # Control point keywords boost importance
            control_keywords = [
                'contrôle', 'vérifier', 'veiller', 's\'assurer', 'validation',
                'approuver', 'autoriser', 'examiner', 'procédure'
            ]
            
            text_lower = page_text.lower()
            keyword_count = sum(1 for keyword in control_keywords if keyword in text_lower)
            if keyword_count > 0:
                score += keyword_count * 2
                analysis["content_types"].append("control_points")
            
            analysis["importance_score"] = score
            
            # Generate summary - UPDATED to reflect flat scoring
            if analysis["has_tables"] and analysis["has_substantial_text"]:
                analysis["summary"] = f"{analysis['table_count']} tables + text content (score: {score})"
            elif analysis["has_tables"]:
                analysis["summary"] = f"{analysis['table_count']} tables (score: {score})"
            elif analysis["has_organigramme"]:
                analysis["summary"] = f"Organigramme detected (score: {score})"
            elif analysis["has_substantial_text"]:
                analysis["summary"] = f"Text content only (score: {score})"
            else:
                analysis["summary"] = f"Minimal content (score: {score})"
            
        except Exception as e:
            print(f"    ⚠️ Page analysis failed for page {page_num + 1}: {e}")
            
            # ENHANCED: Even if analysis fails, try to detect tables directly
            try:
                table_finder = page.find_tables()
                tables = list(table_finder)
                if tables:
                    analysis["has_tables"] = True
                    analysis["table_count"] = len(tables)
                    analysis["importance_score"] = 20  # Flat score in rescue mode too
                    analysis["summary"] = f"{len(tables)} tables detected (rescue mode)"
                    print(f"    🚑 RESCUE: Found {len(tables)} tables despite analysis failure")
                else:
                    analysis["summary"] = "Analysis failed - no tables found"
            except:
                analysis["summary"] = "Analysis failed completely"
        
        return analysis
    
    def detect_organigramme_like_load_docs(self, text: str) -> bool:
        """Use the same organigramme detection method as load_docs.py"""
        
        all_text = text.lower()
        organigramme_indicators = 0
        
        # Enhanced organigramme keywords - FROM load_docs.py
        organigramme_keywords = [
            'organigramme', 'organisation', 'directeur', 'chef', 'responsable',
            'département', 'service', 'division', 'équipe', 'hiérarchie',
            'structure', 'poste', 'fonction', 'manager', 'adjoint', 
            'légende', 'cartographie', 'logigramme'  # Added these from load_docs.py
        ]
        
        for keyword in organigramme_keywords:
            if keyword in all_text:
                organigramme_indicators += 1
        
        # Skip if likely organigramme - SAME LOGIC as load_docs.py
        return organigramme_indicators >= 2
    
    def detect_tables_on_page(self, page):
        """Detect table regions using the same multi-method approach as load_docs.py"""
        
        table_regions = []
        
        # Method 1: Native table detection (try first, stop if successful)
        # print(f"    🔍 DEBUG: Trying native table detection on page {page.number + 1}")
        try:
            table_finder = page.find_tables()
            tables = list(table_finder)  # Convert TableFinder to list
            # print(f"    📊 DEBUG: Native detection found {len(tables)} tables")
            
            if tables:  # If native detection found tables, use them and stop
                for i, table in enumerate(tables):
                    # print(f"      📋 Table {i+1}: bbox={table.bbox}, confidence=0.95")
                    table_regions.append({
                        'bbox': table.bbox,
                        'method': 'native',
                        'native_table': table,
                        'confidence': 0.95
                    })
                
                # print(f"    ✅ DEBUG: Native detection successful, skipping other methods")
                return table_regions  # RETURN EARLY - don't try other methods
                
        except Exception as e:
            print(f"    ❌ DEBUG: Native table detection failed: {e}")
        
        # Method 2: Only try visual detection if native failed
        # print(f"    🔍 DEBUG: Trying visual line detection...")
        try:
            visual_tables = self.detect_visual_tables_like_load_docs(page)
            # print(f"    📊 DEBUG: Visual detection found {len(visual_tables)} tables")
            table_regions.extend(visual_tables)
        except Exception as e:
            print(f"    ❌ DEBUG: Visual detection failed: {e}")
        
        # Method 3: Only try pattern detection if both native and visual failed
        # print(f"    🔍 DEBUG: Trying pattern detection...")
        try:
            pattern_tables = self.detect_pattern_tables_like_load_docs(page)
            # print(f"    📊 DEBUG: Pattern detection found {len(pattern_tables)} tables")
            table_regions.extend(pattern_tables)
        except Exception as e:
            print(f"    ❌ DEBUG: Pattern detection failed: {e}")
        
        # Remove duplicate/overlapping regions (same logic as load_docs.py)
        deduplicated = self.deduplicate_table_regions(table_regions)
        # print(f"    ✅ DEBUG: Final result: {len(deduplicated)} tables after deduplication")
        
        return deduplicated
    
    def detect_visual_tables_like_load_docs(self, page):
        """Enhanced visual table detection - SAME logic as load_docs.py"""
        
        try:
            drawings = page.get_drawings()
            table_regions = []
            
            horizontal_lines = []
            vertical_lines = []
            rectangles = []
            
            for drawing in drawings:
                for item in drawing.get("items", []):
                    if item[0] == "l":  # Line
                        # FIX: Ensure we have enough values to unpack
                        if len(item) < 5:
                            print(f"    ⚠️ Skipping line item with insufficient data: {item}")
                            continue
                            
                        x1, y1, x2, y2 = item[1:5]
                        
                        # Horizontal line (relaxed constraints like load_docs.py)
                        if abs(y1 - y2) < 5 and abs(x2 - x1) > 20:
                            horizontal_lines.append((x1, y1, x2, y2))
                        
                        # Vertical line (relaxed constraints like load_docs.py)
                        elif abs(x1 - x2) < 5 and abs(y2 - y1) > 10:
                            vertical_lines.append((x1, y1, x2, y2))
                    
                    elif item[0] == "re":  # Rectangle
                        # FIX: Ensure we have enough values to unpack
                        if len(item) < 5:
                            print(f"    ⚠️ Skipping rectangle item with insufficient data: {item}")
                            continue
                            
                        x1, y1, x2, y2 = item[1:5]
                        rectangles.append((x1, y1, x2, y2))
            
            # Method 1: Line-based table detection (same as load_docs.py)
            if len(horizontal_lines) >= 1 and len(vertical_lines) >= 1:  # More lenient
                all_x = [coord for line in horizontal_lines + vertical_lines 
                        for coord in [line[0], line[2]]]
                all_y = [coord for line in horizontal_lines + vertical_lines 
                        for coord in [line[1], line[3]]]
                
                if all_x and all_y:
                    min_x, max_x = min(all_x), max(all_x)
                    min_y, max_y = min(all_y), max(all_y)
                    
                    # Only add if reasonable size (same logic as load_docs.py)
                    if (max_x - min_x) > 50 and (max_y - min_y) > 30:
                        table_regions.append({
                            'bbox': fitz.Rect(min_x, min_y, max_x, max_y),
                            'method': 'visual_lines',
                            'confidence': 0.85,
                            'h_lines': len(horizontal_lines),
                            'v_lines': len(vertical_lines)
                        })
            
            return table_regions
            
        except Exception as e:
            print(f"    ❌ Visual table detection failed: {e}")
            return []
    
    def detect_pattern_tables_like_load_docs(self, page):
        """Enhanced table detection with organigramme filtering - SAME as load_docs.py"""
        
        text_dict = page.get_text("dict")
        table_regions = []
        
        blocks = text_dict.get("blocks", [])
        
        for block in blocks:
            if "lines" not in block:
                continue
            
            lines = block["lines"]
            table_indicators = 0
            organigramme_indicators = 0
            
            # FIX: Handle bbox properly like load_docs.py
            bbox = block.get("bbox", [0, 0, 0, 0])
            
            # Ensure bbox has 4 values
            if not bbox or len(bbox) < 4:
                print(f"    ⚠️ Skipping block with invalid bbox: {bbox}")
                continue
            
            # Collect all text for analysis
            all_text = ""
            for line in lines:
                spans = line.get("spans", [])
                line_text = "".join(span.get("text", "") for span in spans)
                all_text += line_text + " "
            
            # Check if this is an organigramme (EXACT SAME LOGIC as load_docs.py)
            organigramme_keywords = [
                'organigramme', 'organisation', 'directeur', 'chef', 'responsable',
                'département', 'service', 'division', 'équipe', 'hiérarchie',
                'structure', 'poste', 'fonction', 'manager', 'adjoint', 
                'légende', 'cartographie', 'logigramme'
            ]
            
            for keyword in organigramme_keywords:
                if keyword.lower() in all_text.lower():
                    organigramme_indicators += 1
            
            # Skip if likely organigramme (SAME as load_docs.py)
            if organigramme_indicators >= 2:
                print(f"  📊 Skipping organigramme on page {page.number + 1}")
                continue
            
            # Enhanced table detection (SAME logic as load_docs.py)
            for line in lines:
                spans = line.get("spans", [])
                line_text = "".join(span.get("text", "") for span in spans)
                
                words = line_text.split()
                if len(words) >= 2:  # Lowered threshold
                    
                    # 1. Numbers/dates pattern (stronger indicator)
                    numbers = sum(1 for word in words if any(c.isdigit() for c in word))
                    if numbers >= 1:  # Even one number can indicate table
                        table_indicators += 1
                    
                    # 2. Table structure keywords (French banking/compliance)
                    table_keywords = [
                        # French banking terms
                        'référence', 'montant', 'date', 'compte', 'client', 'type',
                        'code', 'description', 'statut', 'numéro', 'nom', 'adresse',
                        'solde', 'crédit', 'débit', 'transaction', 'opération',
                        'identifiant', 'libellé', 'devise', 'taux', 'commission',
                        # Compliance terms
                        'procédure', 'contrôle', 'vérification', 'validation',
                        'conformité', 'audit', 'risque', 'évaluation', 'mesure'
                    ]
                    
                    keyword_matches = sum(1 for keyword in table_keywords 
                                        if keyword.lower() in line_text.lower())
                    table_indicators += keyword_matches
                    
                    # 3. Currency and percentage patterns
                    currency_symbols = ['€', '$', 'DT', '%', 'TND', 'USD', 'EUR']
                    if any(symbol in line_text for symbol in currency_symbols):
                        table_indicators += 2  # Strong indicator
                    
                    # 4. Structured codes and IDs
                    codes = sum(1 for word in words if len(word) > 2 and 
                            (word.isupper() or '-' in word or '_' in word or 
                                any(c.isdigit() for c in word)))
                    if codes >= 1:
                        table_indicators += 1
                    
                    # 5. Colon patterns (common in tables)
                    if ':' in line_text and len(words) >= 2:
                        table_indicators += 1
                    
                    # 6. Multiple spaces (table alignment)
                    if '  ' in line_text or '\t' in line_text:
                        table_indicators += 1
            
            # Enhanced threshold (SAME as load_docs.py)
            if table_indicators >= 3:  # Lowered from 5 to 3
                confidence = min(0.95, table_indicators / 8)  # Cap at 95%
                
                # DEBUG: Print when table is detected
                # print(f"    📊 Table detected on page {page.number + 1}: indicators={table_indicators}, confidence={confidence:.2f}")
                
                table_regions.append({
                    'bbox': fitz.Rect(bbox),
                    'method': 'enhanced_pattern',
                    'confidence': confidence,
                    'indicators': table_indicators
                })
        
        return table_regions
    
    def deduplicate_table_regions(self, table_regions):
        """Remove overlapping or duplicate table regions - SAME as load_docs.py"""
        
        if len(table_regions) <= 1:
            return table_regions
        
        # Sort by confidence (highest first)
        sorted_regions = sorted(table_regions, key=lambda x: x['confidence'], reverse=True)
        
        deduplicated = []
        
        for region in sorted_regions:
            bbox1 = region['bbox']
            is_duplicate = False
            
            for existing in deduplicated:
                bbox2 = existing['bbox']
                
                # Calculate overlap (same logic as load_docs.py)
                overlap_area = self.calculate_bbox_overlap(bbox1, bbox2)
                area1 = bbox1.get_area()
                area2 = bbox2.get_area()
                
                # If significant overlap (>50%), consider duplicate
                if area1 > 0 and area2 > 0:
                    overlap_ratio = overlap_area / min(area1, area2)
                    if overlap_ratio > 0.5:
                        is_duplicate = True
                        break
            
            if not is_duplicate:
                deduplicated.append(region)
        
        return deduplicated
    
    def calculate_bbox_overlap(self, bbox1, bbox2):
        """Calculate overlap area between two bounding boxes - SAME as load_docs.py"""
        
        # Calculate intersection
        left = max(bbox1.x0, bbox2.x0)
        top = max(bbox1.y0, bbox2.y0)
        right = min(bbox1.x1, bbox2.x1)
        bottom = min(bbox1.y1, bbox2.y1)
        
        if left < right and top < bottom:
            return (right - left) * (bottom - top)
        else:
            return 0
    
    def select_important_pages(self, page_analysis: list) -> list:
        """Select which pages to include based on importance analysis."""
        
        # Sort pages by importance score
        sorted_pages = sorted(page_analysis, key=lambda x: x['importance_score'], reverse=True)
        
        selected_pages = []
        
        # Strategy 1: Always include pages with tables
        for analysis in page_analysis:
            if analysis['has_tables']:
                selected_pages.append(analysis['page_num'])
                print(f"  ✅ Page {analysis['page_num'] + 1}: Selected (has tables)")
        
        # Strategy 2: Include high-importance text pages (if we don't have too many pages yet)
        print(f"  🔍 Strategy 2: Current selected pages: {len(selected_pages)}, limit: 20")
        
        if len(selected_pages) < 20:  # Reasonable limit
            for analysis in sorted_pages:
                if (analysis['page_num'] not in selected_pages and 
                    analysis['importance_score'] >= 5 and 
                    not analysis['has_organigramme']):
                    selected_pages.append(analysis['page_num'])
                    print(f"  ✅ Page {analysis['page_num'] + 1}: Selected (high importance: {analysis['importance_score']})")
                    
                    if len(selected_pages) >= 25:  # Hard limit
                        print(f"  🛑 Reached hard limit of 25 pages")
                        break
        else:
            print(f"  ⏩ Skipping Strategy 2: Already have {len(selected_pages)} pages (≥20)")
        
        # Strategy 3: If no pages selected, fall back to top-scoring pages
        if not selected_pages:
            print("  ⚠️ No pages with tables found, selecting top-scoring pages...")
            top_pages = sorted_pages[:10]  # Take top 10 pages
            selected_pages = [p['page_num'] for p in top_pages]
            for p in top_pages:
                print(f"  ✅ Page {p['page_num'] + 1}: Selected (fallback, score: {p['importance_score']})")
        
        # Sort selected pages by page number for logical reading order
        selected_pages.sort()
        
        # Print filtering summary
        total_pages = len(page_analysis)
        filtered_out = total_pages - len(selected_pages)
        
        print(f"📊 Page filtering summary:")
        print(f"  📄 Total pages: {total_pages}")
        print(f"  ✅ Selected: {len(selected_pages)}")
        print(f"  🚫 Filtered out: {filtered_out}")
        print(f"  📉 Reduction: {filtered_out/total_pages*100:.1f}%")
        
        return selected_pages
    
    def extract_page_content_enhanced(self, page, page_num: int, analysis: dict) -> str:
        """Extract content from a page based on its analysis."""
        
        page_content = f"\n=== PAGE {page_num + 1} ===\n"
        
        try:
            # If page has tables, prioritize them
            if analysis['has_tables']:
                print(f"    📊 Extracting {len(analysis['tables'])} tables from page {page_num + 1}")
                
                for i, table_region in enumerate(analysis['tables']):
                    table_content = self.extract_table_content(page, table_region, i)
                    if table_content:
                        page_content += f"\n## TABLEAU {i + 1} (Page {page_num + 1})\n{table_content}\n"
                
                # Also get surrounding text context for tables
                surrounding_text = self.extract_table_context_text(page, analysis['tables'])
                if surrounding_text.strip():
                    page_content += f"\n## CONTEXTE TEXTUEL (Page {page_num + 1})\n{surrounding_text}\n"
            
            else:
                # Extract regular text content
                text = page.get_text()
                cleaned_text = self.clean_text(text)
                
                # Filter out organigramme content if detected
                if analysis['has_organigramme']:
                    cleaned_text = self.filter_organigramme_text(cleaned_text)
                
                if cleaned_text.strip():
                    page_content += cleaned_text
            
            return page_content
            
        except Exception as e:
            print(f"    ⚠️ Failed to extract content from page {page_num + 1}: {e}")
            return f"\n=== PAGE {page_num + 1} ===\n[EXTRACTION FAILED]\n"
    
    def extract_table_context_text(self, page, table_regions) -> str:
        """Extract text that provides context for tables (headers, explanations)."""
        
        try:
            all_text = page.get_text("dict")
            context_text = []
            
            # Look for text blocks near tables
            for block in all_text.get("blocks", []):
                if "lines" not in block:
                    continue
                
                # FIX: Handle bbox properly
                block_bbox = block.get("bbox", [0, 0, 0, 0])
                if not block_bbox or len(block_bbox) < 4:
                    continue
                    
                block_text = ""
                
                for line in block["lines"]:
                    for span in line.get("spans", []):
                        block_text += span.get("text", "")
                
                block_text = block_text.strip()
                if len(block_text) < 10:  # Skip very short text
                    continue
                
                # Check if this text block is near a table
                is_table_context = False
                for table_region in table_regions:
                    table_bbox = table_region['bbox']
                    
                    # Calculate distance between text block and table
                    if self.is_text_near_table(block_bbox, table_bbox):
                        is_table_context = True
                        break
                
                # Include context keywords
                context_keywords = [
                    'tableau', 'liste', 'procédure', 'contrôle', 'étape',
                    'suivant', 'ci-dessous', 'ci-dessus', 'présente'
                ]
                
                if (is_table_context or 
                    any(keyword in block_text.lower() for keyword in context_keywords)):
                    context_text.append(block_text)
            
            return "\n".join(context_text)
            
        except Exception as e:
            print(f"    ⚠️ Failed to extract table context: {e}")
            return ""
    
    def is_text_near_table(self, text_bbox, table_bbox) -> bool:
        """Check if text block is near a table (likely context)."""
        
        try:
            # Convert to consistent format
            if hasattr(table_bbox, 'x0'):
                table_coords = [table_bbox.x0, table_bbox.y0, table_bbox.x1, table_bbox.y1]
            else:
                table_coords = list(table_bbox)
            
            text_coords = list(text_bbox)
            
            # Check if text is above or below table (within reasonable distance)
            vertical_distance = min(
                abs(text_coords[1] - table_coords[3]),  # text top to table bottom
                abs(text_coords[3] - table_coords[1])   # text bottom to table top
            )
            
            # Text should be close vertically and overlap horizontally
            return (vertical_distance < 50 and 
                    not (text_coords[2] < table_coords[0] or text_coords[0] > table_coords[2]))
            
        except Exception:
            return False
    
    def filter_organigramme_text(self, text: str) -> str:
        """Remove or minimize organigramme-related text that's not useful for control point analysis."""
        
        lines = text.split('\n')
        filtered_lines = []
        
        # Patterns to remove (same as load_docs.py organigramme detection)
        remove_patterns = [
            'directeur général', 'chef de département', 'organigramme',
            'légende', 'cartographie', 'logigramme'
        ]
        
        for line in lines:
            line_lower = line.lower().strip()
            
            # Skip lines that are primarily organigramme content
            if (len(line_lower) < 100 and  # Short lines that might be org chart labels
                any(pattern in line_lower for pattern in remove_patterns)):
                continue
            
            filtered_lines.append(line)
        
        return '\n'.join(filtered_lines)

    # Keep all your existing table extraction methods unchanged
    def extract_table_content(self, page, table_region, table_index):
        """Extract and format table content."""
        
        try:
            # Method 1: Native extraction if available
            if table_region['method'] == 'native' and 'native_table' in table_region:
                table = table_region['native_table']
                table_data = table.extract()
                
                if table_data:
                    return self.format_table_as_markdown(table_data)
            
            # Method 2: Text extraction from region
            bbox = table_region.get('bbox')
            if bbox:
                # Ensure bbox is a fitz.Rect
                if not hasattr(bbox, 'x0'):
                    if isinstance(bbox, (list, tuple)) and len(bbox) >= 4:
                        bbox = fitz.Rect(bbox[0], bbox[1], bbox[2], bbox[3])
                    else:
                        print(f"    ⚠️ Invalid bbox format: {bbox}")
                        return None
                
                clip_rect = fitz.Rect(bbox)
                text = page.get_text(clip=clip_rect)
                
                if text.strip():
                    return self.format_text_as_table(text, table_index)
        
        except Exception as e:
            print(f"    ⚠️ Failed to extract table {table_index}: {e}")
        
        return None

    # Keep all other existing methods unchanged
    def format_table_as_markdown(self, table_data):
        """Format extracted table data as markdown."""
        
        if not table_data or len(table_data) == 0:
            return "Tableau vide"
        
        # Clean the data
        cleaned_data = []
        for row in table_data:
            cleaned_row = [str(cell).strip() if cell else "" for cell in row]
            if any(cleaned_row):  # Skip empty rows
                cleaned_data.append(cleaned_row)
        
        if not cleaned_data:
            return "Aucune donnée de tableau valide"
        
        # Create markdown table
        markdown_lines = []
        
        # Header row
        if len(cleaned_data) > 0:
            headers = cleaned_data[0]
            markdown_lines.append("| " + " | ".join(headers) + " |")
            markdown_lines.append("| " + " | ".join(["---"] * len(headers)) + " |")
            
            # Data rows
            for row in cleaned_data[1:]:
                # Pad row to match header length
                padded_row = row + [""] * (len(headers) - len(row))
                markdown_lines.append("| " + " | ".join(padded_row[:len(headers)]) + " |")
        
        return "\n".join(markdown_lines)
    
    def format_text_as_table(self, text, table_index):
        """Format text content as structured table."""
        
        lines = text.split('\n')
        formatted_lines = []
        
        for line in lines:
            line = line.strip()
            if line and len(line) > 2:
                # Clean up formatting
                line = ' '.join(line.split())
                formatted_lines.append(line)
        
        if formatted_lines:
            return f"""**Tableau structuré {table_index + 1}:**

{chr(10).join(formatted_lines)}

---"""
        
        return None
    
    def extract_pdf_pypdf2(self, pdf_path: Path) -> str:
        """Fallback PDF extraction using PyPDF2."""
        
        full_text = ""
        with open(pdf_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            
            for page_num, page in enumerate(pdf_reader.pages):
                text = page.extract_text()
                cleaned_text = self.clean_text(text)
                full_text += f"\n--- PAGE {page_num + 1} ---\n{cleaned_text}\n"
        
        return full_text.strip()
    
    def clean_text(self, text: str) -> str:
        """Clean extracted text."""
        
        # Remove excessive whitespace
        lines = text.split('\n')
        cleaned_lines = []
        
        for line in lines:
            line = line.strip()
            if line:  # Skip empty lines
                cleaned_lines.append(line)
        
        return '\n'.join(cleaned_lines)
    
    def smart_truncate(self, content: str) -> str:
        """Intelligently truncate document while preserving structure."""
        
        # Try to keep complete sections
        lines = content.split('\n')
        truncated_lines = []
        current_chars = 0
        
        for line in lines:
            if current_chars + len(line) + 1 > self.max_chars:
                break
            truncated_lines.append(line)
            current_chars += len(line) + 1
        
        truncated_content = '\n'.join(truncated_lines)
        truncated_content += "\n\n[DOCUMENT TRONQUÉ - CONTENU PARTIEL ANALYSÉ]"
        
        return truncated_content