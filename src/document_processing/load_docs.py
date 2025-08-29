from langchain_community.document_loaders import PyPDFLoader
import argparse
import os
import shutil
import sys
from pathlib import Path

from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain.schema.document import Document

# Add the project root to Python path
project_root = Path(__file__).parent.parent.parent  # Go up to RAG_Ollama_Deepseek_Streamlit/
src_path = project_root / "src"
sys.path.insert(0, str(src_path))
sys.path.insert(0, str(project_root))

print(f"Added to path: {src_path}")
print(f"Core exists: {(src_path / 'core').exists()}")

from core.embedding import get_embedding_function
from core.config import Config

from langchain_community.vectorstores import Chroma
from langchain_community.document_loaders import (
    PyPDFLoader, 
    UnstructuredPDFLoader,
    PyMuPDFLoader
)

# Import PyMuPDF globally so ALL functions can use it
try:
    import fitz  # PyMuPDF
    PYMUPDF_AVAILABLE = True
    print("✅ PyMuPDF (fitz) available for advanced table processing")
except ImportError:
    PYMUPDF_AVAILABLE = False
    print("⚠️ PyMuPDF not available. Install with: pip install PyMuPDF")
    fitz = None

# Use configuration settings
CHROMA_PATH = Config.CHROMA_PATH
DATA_PATH = Config.DATA_PATH

print(f"Using data path: {DATA_PATH}")
print(f"Using chroma path: {CHROMA_PATH}")

def process_scanned_compliance_document(file_path: Path):
    """Advanced processing for complex compliance documents with multi-page tables."""
    
    print(f"🔍 Processing complex compliance document: {file_path.name}")
    
    # Check if PyMuPDF is available
    if not PYMUPDF_AVAILABLE or fitz is None:
        print("⚠️ PyMuPDF not available, using fallback processing")
        return _fallback_basic_processing(file_path)
    
    try:
        # Open document with PyMuPDF for advanced analysis
        doc = fitz.open(str(file_path))
        documents = []
        
        # Step 1: Analyze entire document structure
        document_structure = _analyze_document_structure(doc)
        
        # Step 2: Extract tables with advanced detection
        table_data = _extract_complex_tables(doc, document_structure)
        
        # Step 3: Process each page with context awareness
        for page_num in range(len(doc)):
            page = doc[page_num]
            page_content = page.get_text()
            
            # Get table information for this page
            page_tables = [t for t in table_data if t['page'] == page_num + 1]
            
            if page_tables:
                # Process tables on this page
                for table_idx, table_info in enumerate(page_tables):
                    table_doc = _create_table_document(
                        table_info, file_path, page_num + 1, table_idx
                    )
                    documents.append(table_doc)
                
                # Extract non-table text
                non_table_text = _extract_non_table_text(page_content, page_tables)
                if non_table_text.strip():
                    text_doc = _create_text_document(
                        non_table_text, file_path, page_num + 1
                    )
                    documents.append(text_doc)
            else:
                # Regular text page
                if page_content.strip():
                    text_doc = _create_text_document(
                        page_content, file_path, page_num + 1
                    )
                    documents.append(text_doc)
        
        doc.close()
        
        # Step 4: Link multi-page tables
        documents = _link_multipage_tables(documents)
        
        print(f"✅ Extracted {len(documents)} elements from {file_path.name}")
        return documents
        
    except Exception as e:
        print(f"⚠️ Advanced processing failed: {e}")
        return _fallback_basic_processing(file_path)

def _analyze_document_structure(doc):
    """Enhanced document structure analysis with multiple detection methods."""
    
    structure = {
        'pages': [],
        'table_regions': [],
        'column_layouts': [],
        'orientation': 'portrait'
    }
    
    for page_num in range(len(doc)):
        page = doc[page_num]
        
        print(f"  🔍 Analyzing page {page_num + 1}...")
        
        # Analyze page layout
        page_info = {
            'page_num': page_num + 1,
            'rect': page.rect,
            'has_tables': False,
            'table_count': 0,
            'orientation': 'landscape' if page.rect.width > page.rect.height else 'portrait',
            'column_count': _detect_column_count(page)
        }
        
        # Detect table regions using MULTIPLE methods
        table_regions = []
        
        # Method 1: Native table detection (if available)
        try:
            table_finder = page.find_tables()
            tables = list(table_finder)
            for i, table in enumerate(tables):
                bbox = table.bbox
                table_regions.append({
                    'bbox': bbox,
                    'method': 'native',
                    'confidence': 0.95,
                    'native_index': i
                })
                print(f"    📊 Found native table {i+1}")
        except Exception as e:
            print(f"    ⚠️ Native table detection failed: {e}")
        
        # Method 2: Enhanced visual line detection
        visual_tables = _detect_visual_tables(page)
        table_regions.extend(visual_tables)
        if visual_tables:
            print(f"    📊 Found {len(visual_tables)} visual tables")
        
        # Method 3: Enhanced pattern analysis
        pattern_tables = _detect_pattern_tables(page)
        table_regions.extend(pattern_tables)
        if pattern_tables:
            print(f"    📊 Found {len(pattern_tables)} pattern tables")
        
        # Method 4: Whitespace analysis
        whitespace_tables = _detect_whitespace_tables(page)
        table_regions.extend(whitespace_tables)
        if whitespace_tables:
            print(f"    📊 Found {len(whitespace_tables)} whitespace tables")
        
        # Remove duplicate/overlapping regions
        table_regions = _deduplicate_table_regions(table_regions)
        
        page_info['table_regions'] = table_regions
        page_info['has_tables'] = len(table_regions) > 0
        page_info['table_count'] = len(table_regions)
        
        print(f"    ✅ Total tables detected: {len(table_regions)}")
        
        structure['pages'].append(page_info)
    
    return structure

def _detect_column_count(page):
    """Detect number of columns on a page."""
    
    text_blocks = page.get_text("blocks")
    if not text_blocks:
        return 1
    
    # Analyze x-coordinates to detect column boundaries
    x_positions = []
    for block in text_blocks:
        if len(block) >= 4:  # block has coordinates
            x_positions.append(block[0])  # left x-coordinate
    
    if not x_positions:
        return 1
    
    # Simple clustering to detect columns
    x_positions.sort()
    clusters = []
    current_cluster = [x_positions[0]]
    
    for x in x_positions[1:]:
        if x - current_cluster[-1] < 50:  # Same column
            current_cluster.append(x)
        else:  # New column
            clusters.append(current_cluster)
            current_cluster = [x]
    
    clusters.append(current_cluster)
    return len(clusters)

def _detect_visual_tables(page):
    """Enhanced visual table detection with better line analysis."""
    
    drawings = page.get_drawings()
    table_regions = []
    
    horizontal_lines = []
    vertical_lines = []
    rectangles = []
    
    for drawing in drawings:
        for item in drawing.get("items", []):
            if item[0] == "l":  # Line
                x1, y1, x2, y2 = item[1:5]
                
                # Horizontal line
                if abs(y1 - y2) < 5 and abs(x2 - x1) > 20:  # Relaxed constraints
                    horizontal_lines.append((x1, y1, x2, y2))
                
                # Vertical line
                elif abs(x1 - x2) < 5 and abs(y2 - y1) > 10:  # Relaxed constraints
                    vertical_lines.append((x1, y1, x2, y2))
            
            elif item[0] == "re":  # Rectangle
                x1, y1, x2, y2 = item[1:5]
                rectangles.append((x1, y1, x2, y2))
    
    # Method 1: Line-based table detection
    if len(horizontal_lines) >= 1 and len(vertical_lines) >= 1:  # More lenient
        # Calculate potential table boundaries
        all_x = [coord for line in horizontal_lines + vertical_lines 
                for coord in [line[0], line[2]]]
        all_y = [coord for line in horizontal_lines + vertical_lines 
                for coord in [line[1], line[3]]]
        
        if all_x and all_y:
            min_x, max_x = min(all_x), max(all_x)
            min_y, max_y = min(all_y), max(all_y)
            
            # Only add if reasonable size
            if (max_x - min_x) > 50 and (max_y - min_y) > 30:
                table_regions.append({
                    'bbox': fitz.Rect(min_x, min_y, max_x, max_y),
                    'method': 'visual_lines',
                    'confidence': 0.85,
                    'h_lines': len(horizontal_lines),
                    'v_lines': len(vertical_lines)
                })
    
    # Method 2: Rectangle-based detection
    for rect in rectangles:
        x1, y1, x2, y2 = rect
        width = abs(x2 - x1)
        height = abs(y2 - y1)
        
        # Skip very small or very large rectangles
        if 30 < width < 500 and 20 < height < 200:
            table_regions.append({
                'bbox': fitz.Rect(x1, y1, x2, y2),
                'method': 'visual_rectangle',
                'confidence': 0.7
            })
    
    return table_regions

def _detect_pattern_tables(page):
    """Enhanced table detection with multiple heuristics and organigramme filtering."""
    
    text_dict = page.get_text("dict")
    table_regions = [] # Will store detected table areas
    
    # Look for text patterns that suggest tables
    blocks = text_dict.get("blocks", [])
    
    for block in blocks:
        if "lines" not in block:
            continue # Skip non-text blocks (images, drawings)
        
        lines = block["lines"]
        table_indicators = 0
        organigramme_indicators = 0
        bbox = block.get("bbox", [0, 0, 0, 0])
        
        # Collect all text for analysis
        all_text = ""
        for line in lines:
            spans = line.get("spans", [])
            line_text = "".join(span.get("text", "") for span in spans)
            all_text += line_text + " "
        
        # Check if this is an organigramme (skip these)
        organigramme_keywords = [
            'organigramme', 'structure', 'adjoint', 'Légende', 'Cartographie', 'Logigramme'
        ]
        
        for keyword in organigramme_keywords:
            if keyword.lower() in all_text.lower():
                organigramme_indicators += 1
        
        # Skip if likely organigramme
        if organigramme_indicators >= 2:
            print(f"  📊 Skipping organigramme on page {page.number + 1}")
            continue
        
        # Enhanced table detection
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
                    'conformité', 'audit', 'risque', 'évaluation', 'mesure',
                    # English equivalents
                    'reference', 'amount', 'account', 'number', 'status', 'name',
                    'balance', 'credit', 'debit', 'rate', 'fee', 'control'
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
        
        # Enhanced threshold - more sensitive detection
        if table_indicators >= 3:  # Lowered from 5 to 3
            confidence = min(0.95, table_indicators / 8)  # Cap at 95%
            table_regions.append({
                'bbox': fitz.Rect(bbox),
                'method': 'enhanced_pattern',
                'confidence': confidence,
                'indicators': table_indicators
            })
    
    return table_regions

def _detect_whitespace_tables(page):
    """Detect tables by analyzing whitespace patterns."""
    
    text_dict = page.get_text("dict")
    table_regions = []
    
    blocks = text_dict.get("blocks", [])
    
    for block in blocks:
        if "lines" not in block:
            continue
        
        lines = block["lines"]
        if len(lines) < 3:  # Need at least 3 lines for table
            continue
        
        # Analyze line structure
        line_patterns = []
        for line in lines:
            spans = line.get("spans", [])
            if not spans:
                continue
            
            # Get x-positions of text elements
            x_positions = [span.get("bbox", [0, 0, 0, 0])[0] for span in spans]
            text_elements = [span.get("text", "").strip() for span in spans]
            text_elements = [t for t in text_elements if t]  # Remove empty
            
            if len(text_elements) >= 2:  # At least 2 columns
                line_patterns.append({
                    'x_positions': x_positions,
                    'element_count': len(text_elements),
                    'text': text_elements
                })
        
        # Check for consistent column structure
        if len(line_patterns) >= 3:
            # Check if lines have similar number of elements
            element_counts = [p['element_count'] for p in line_patterns]
            avg_elements = sum(element_counts) / len(element_counts)
            
            # If most lines have similar element count, likely a table
            consistent_lines = sum(1 for count in element_counts 
                                 if abs(count - avg_elements) <= 1)
            
            if consistent_lines >= len(line_patterns) * 0.6:  # 60% consistency
                bbox = block.get("bbox", [0, 0, 0, 0])
                table_regions.append({
                    'bbox': fitz.Rect(bbox),
                    'method': 'whitespace_pattern',
                    'confidence': 0.8,
                    'avg_columns': int(avg_elements),
                    'consistency': consistent_lines / len(line_patterns)
                })
    
    return table_regions

def _deduplicate_table_regions(table_regions):
    """Remove overlapping or duplicate table regions."""
    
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
            
            # Calculate overlap
            overlap_area = _calculate_bbox_overlap(bbox1, bbox2)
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

def _calculate_bbox_overlap(bbox1, bbox2):
    """Calculate overlap area between two bounding boxes."""
    
    # Calculate intersection
    left = max(bbox1.x0, bbox2.x0)
    top = max(bbox1.y0, bbox2.y0)
    right = min(bbox1.x1, bbox2.x1)
    bottom = min(bbox1.y1, bbox2.y1)
    
    if left < right and top < bottom:
        return (right - left) * (bottom - top)
    else:
        return 0

def _extract_complex_tables(doc, structure):
    """Extract tables with advanced formatting and multi-page support."""
    
    all_tables = []
    
    for page_info in structure['pages']:
        page_num = page_info['page_num']
        page = doc[page_num - 1]
        
        for region_idx, region in enumerate(page_info['table_regions']):
            table_data = _extract_table_from_region(page, region, page_num, region_idx)
            if table_data:
                all_tables.append(table_data)
    
    # Link multi-page tables
    linked_tables = _identify_multipage_tables(all_tables)
    
    return linked_tables

def _extract_table_from_region(page, region, page_num, region_idx):
    """Enhanced table extraction with better text processing."""
    
    bbox = region['bbox']
    method = region['method']
    
    try:
        # Method 1: Native extraction (best quality)
        if method == 'native' and 'native_index' in region:
            tables = page.find_tables()
            native_idx = region['native_index']
            if tables and len(tables) > native_idx:
                table = tables[native_idx]
                extracted_data = table.extract()
                if extracted_data:
                    return {
                        'page': page_num,
                        'region_id': region_idx,
                        'method': 'native',
                        'data': extracted_data,
                        'bbox': bbox,
                        'formatted_text': _format_table_data(extracted_data)
                    }
        
        # Method 2: Enhanced text extraction from region
        clip_rect = fitz.Rect(bbox)
        text = page.get_text(clip=clip_rect)
        
        if text.strip():
            # Enhanced text processing
            formatted_text = _format_region_text_as_table(text, page_num, region_idx, method)
            
            return {
                'page': page_num,
                'region_id': region_idx,
                'method': method,
                'raw_text': text,
                'bbox': bbox,
                'formatted_text': formatted_text
            }
    
    except Exception as e:
        print(f"    ⚠️ Failed to extract table from region: {e}")
    
    return None

def _format_table_data(table_data):
    """Format extracted table data into readable markdown."""
    
    if not table_data or len(table_data) == 0:
        return "No table data extracted"
    
    # Clean the data
    cleaned_data = []
    for row in table_data:
        cleaned_row = [str(cell).strip() if cell else "" for cell in row]
        if any(cleaned_row):  # Skip empty rows
            cleaned_data.append(cleaned_row)
    
    if not cleaned_data:
        return "No valid table data"
    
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
    
    formatted_table = "\n".join(markdown_lines)
    
    # DEBUG OUTPUT
    # print("\n" + "="*60)
    # print("🔍 FORMATTED TABLE DEBUG OUTPUT:")
    # print("="*60)
    # print("📊 Raw table data:")
    # for i, row in enumerate(table_data[:3]):  # Show first 3 rows
    #     print(f"  Row {i}: {row}")
    # if len(table_data) > 3:
    #     print(f"  ... and {len(table_data) - 3} more rows")
    
    # print("\n📋 Cleaned data:")
    # for i, row in enumerate(cleaned_data[:3]):  # Show first 3 rows
    #     print(f"  Row {i}: {row}")
    # if len(cleaned_data) > 3:
    #     print(f"  ... and {len(cleaned_data) - 3} more rows")
    #
    # print("\n✨ Final formatted markdown:")
    # print("-" * 40)
    # print(formatted_table)
    # print("-" * 40)
    # print("="*60)

    return formatted_table

def _format_region_text_as_table(text, page_num, region_idx, method):
    """Enhanced text formatting for table regions."""
    
    lines = text.split('\n')
    processed_lines = []
    
    for line in lines:
        line = line.strip()
        if line and len(line) > 2:
            # Clean up text formatting issues
            line = line.replace('|', ' | ')  # Separate pipe characters
            line = ' '.join(line.split())    # Normalize whitespace
            processed_lines.append(line)
    
    # Try to detect if this is structured tabular data
    if method in ['enhanced_pattern', 'whitespace_pattern']:
        # Format as structured table
        formatted_text = f"""## Tableau de Conformité (Page {page_num}, Région {region_idx + 1})

**Méthode d'extraction**: {method}

{chr(10).join(processed_lines)}

---
*Données tabulaires extraites du document de conformité*
"""
    else:
        # Format as detected content
        formatted_text = f"""## Contenu Structuré (Page {page_num}, Région {region_idx + 1})

{chr(10).join(processed_lines)}

---
*Contenu structuré détecté par analyse {method}*
"""
    
    return formatted_text

def _identify_multipage_tables(tables):
    """Identify and link tables that span multiple pages."""
    
    # Simple heuristic: tables on consecutive pages with similar structure
    linked_tables = []
    
    for i, table in enumerate(tables):
        table['is_continuation'] = False
        table['continuation_of'] = None
        
        # Check if this table continues from previous page
        if i > 0:
            prev_table = tables[i-1]
            if (table['page'] == prev_table['page'] + 1 and
                _tables_are_similar(table, prev_table)):
                table['is_continuation'] = True
                table['continuation_of'] = i-1
        
        linked_tables.append(table)
    
    return linked_tables

def _tables_are_similar(table1, table2):
    """Check if two tables have similar structure (simple heuristic)."""
    
    # Compare methods and basic structure
    if table1['method'] != table2['method']:
        return False
    
    # Compare bounding box sizes (similar width suggests same table)
    bbox1 = table1['bbox']
    bbox2 = table2['bbox']
    
    width_diff = abs(bbox1.width - bbox2.width) / max(bbox1.width, bbox2.width)
    
    return width_diff < 0.2  # Within 20% width difference

def _create_table_document(table_info, file_path, page_num, table_idx):
    """Create a Document object for table data."""
    
    content = table_info.get('formatted_text', table_info.get('raw_text', ''))
    
    metadata = {
        "source": str(file_path),
        "type": "compliance_table",
        "page": page_num,
        "table_id": f"{page_num}_{table_idx}",
        "extraction_method": table_info['method'],
        "document_type": classify_document_type(file_path.name),
        "is_continuation": table_info.get('is_continuation', False),
        "continuation_of": table_info.get('continuation_of'),
        "bbox": str([table_info['bbox'].x0, table_info['bbox'].y0, 
                    table_info['bbox'].x1, table_info['bbox'].y1])
    }
    
    return Document(page_content=content, metadata=metadata)

def _create_text_document(content, file_path, page_num):
    """Create a Document object for text content."""
    
    metadata = {
        "source": str(file_path),
        "type": "compliance_text",
        "page": page_num,
        "document_type": classify_document_type(file_path.name),
        "extraction_method": "advanced_text"
    }
    
    return Document(page_content=content, metadata=metadata)

def _extract_non_table_text(page_content, page_tables):
    """Extract text that is not part of tables."""
    
    # Simple approach: return page content
    # In a more sophisticated version, you would exclude table regions
    return page_content

def _link_multipage_tables(documents):
    """Post-process to better link multi-page tables."""
    
    # Group table documents by continuation chains
    table_docs = [doc for doc in documents if doc.metadata.get("type") == "compliance_table"]
    
    # Update metadata for better querying
    for doc in table_docs:
        if doc.metadata.get("is_continuation"):
            doc.metadata["table_type"] = "continuation"
        else:
            doc.metadata["table_type"] = "standalone"
    
    return documents

def _fallback_basic_processing(file_path: Path):
    """Fallback to basic PDF processing if advanced methods fail."""
    
    print(f"📄 Using fallback basic processing for {file_path.name}")
    
    try:
        # Try PyMuPDFLoader first (better table preservation)
        loader = PyMuPDFLoader(str(file_path))
        docs = loader.load()
        
        # Add metadata
        for doc in docs:
            doc.metadata.update({
                "document_type": classify_document_type(file_path.name),
                "extraction_method": "fallback_pymupdf",
                "has_tables": True  # Assume compliance docs have tables
            })
        
        return docs
        
    except Exception as e:
        print(f"⚠️ PyMuPDF fallback failed: {e}")
        
        # Final fallback to basic PyPDFLoader
        loader = PyPDFLoader(str(file_path))
        docs = loader.load()
        
        for doc in docs:
            doc.metadata.update({
                "document_type": classify_document_type(file_path.name),
                "extraction_method": "fallback_basic",
                "has_tables": True
            })
        
        return docs

def load_documents():
    """Main document loading function - processes all PDFs in data directory."""
    all_documents = []
    data_path = Path(Config.DATA_PATH)
    
    print("🔍 Loading compliance documents with OCR + Table extraction...")
    
    pdf_files = list(data_path.rglob("*.pdf"))
    
    if not pdf_files:
        print(f"❌ No PDF files found in {data_path}")
        return []
    
    for file_path in pdf_files:
        print(f"\n📋 Processing compliance document: {file_path.name}")
        
        # Process each document with enhanced OCR + table extraction
        docs = process_scanned_compliance_document(file_path)
        
        all_documents.extend(docs)
        print(f"  ✅ Added {len(docs)} document chunks")
    
    print(f"\n🎯 Total documents loaded: {len(all_documents)}")
    
    # Show breakdown by type
    doc_types = {}
    for doc in all_documents:
        doc_type = doc.metadata.get("type", "unknown")
        doc_types[doc_type] = doc_types.get(doc_type, 0) + 1
    
    print("📊 Document breakdown:")
    for doc_type, count in doc_types.items():
        print(f"  • {doc_type}: {count} chunks")
    
    return all_documents

def classify_document_type(filename: str) -> str:
    """Classify compliance document type based on filename."""
    filename_lower = filename.lower()
    
    # Enhanced classification for compliance documents
    if any(word in filename_lower for word in ['policy', 'procedure', 'manual', 'guideline']):
        return 'compliance_policy'
    elif any(word in filename_lower for word in ['regulation', 'circular', 'directive', 'law']):
        return 'regulatory'
    elif any(word in filename_lower for word in ['contract', 'agreement', 'legal', 'terms']):
        return 'legal'
    elif any(word in filename_lower for word in ['audit', 'assessment', 'review', 'evaluation']):
        return 'audit'
    elif any(word in filename_lower for word in ['risk', 'control', 'framework']):
        return 'risk_management'
    elif any(word in filename_lower for word in ['report', 'analysis', 'findings']):
        return 'report'
    else:
        return 'general_compliance'

def split_documents(documents: list[Document]):
    """Intelligent chunking that separates tables from text content."""
    
    # Separate document types for specialized handling
    table_documents = [doc for doc in documents if doc.metadata.get("type") == "compliance_table"]
    text_documents = [doc for doc in documents if doc.metadata.get("type") != "compliance_table"]
    
    all_chunks = []
    
    print(f"📊 Processing {len(table_documents)} tables and {len(text_documents)} text documents")
    
    # PHASE 1: Handle tables with context preservation
    table_chunks = _process_tables_with_context(table_documents, text_documents)
    all_chunks.extend(table_chunks)
    
    # PHASE 2: Process remaining text with intelligent chunking
    remaining_text = _get_non_table_text_documents(text_documents, table_documents)
    if remaining_text:
        text_chunks = _intelligent_compliance_chunking(remaining_text)
        all_chunks.extend(text_chunks)
    
    # PHASE 3: Post-process for cross-references and relationships
    linked_chunks = _link_related_chunks(all_chunks)
    
    print(f"📝 Created {len(linked_chunks)} intelligent chunks")
    _print_chunking_summary(linked_chunks)
    
    return linked_chunks

def _process_tables_with_context(table_documents, text_documents):
    """Enhance table chunks by adding surrounding text context."""
    
    enhanced_tables = []
    
    for table_doc in table_documents:
        # Get table metadata
        table_page = table_doc.metadata.get("page")
        table_source = table_doc.metadata.get("source")
        
        # Find context from same page
        context_before = ""
        context_after = ""
        
        for text_doc in text_documents:
            if (text_doc.metadata.get("page") == table_page and 
                text_doc.metadata.get("source") == table_source):
                
                # Add contextual information
                text_content = text_doc.page_content
                
                # Extract potential table title/description (look for keywords before table)
                context_lines = text_content.split('\n')
                for i, line in enumerate(context_lines):
                    if any(keyword in line.lower() for keyword in 
                          ['tableau', 'table', 'liste', 'procédure', 'contrôle', 'vérification']):
                        # Take this line and maybe 1-2 before as context
                        start_idx = max(0, i-2)
                        context_before = '\n'.join(context_lines[start_idx:i+1])
                        break
        
        # Enhanced table content with context
        enhanced_content = ""
        if context_before:
            enhanced_content += f"**Contexte:**\n{context_before}\n\n"
        
        enhanced_content += table_doc.page_content
        
        # Create enhanced table document
        enhanced_table = Document(
            page_content=enhanced_content,
            metadata={
                **table_doc.metadata,
                "chunking_strategy": "table_with_context",
                "has_context": bool(context_before),
                "enhancement_level": "contextual"
            }
        )
        
        enhanced_tables.append(enhanced_table)
    
    return enhanced_tables

def _get_non_table_text_documents(text_documents, table_documents):
    """Get text documents that aren't already used for table context."""
    
    # For now, return all text documents
    # In a more sophisticated version, we'd exclude text already used as table context
    return text_documents

def _intelligent_compliance_chunking(text_documents):
    """Smart text chunking based on document structure patterns."""
    
    all_chunks = []
    
    for doc in text_documents:
        doc_type = doc.metadata.get("document_type", "general_compliance")
        content = doc.page_content
        
        # Analyze document content to determine optimal strategy
        content_analysis = _analyze_document_content(content)
        
        # Choose chunking strategy based on analysis
        if content_analysis['has_procedures']:
            chunks = _chunk_procedural_content(doc, content_analysis)
        elif content_analysis['has_regulations']:
            chunks = _chunk_regulatory_content(doc, content_analysis)
        elif content_analysis['has_definitions']:
            chunks = _chunk_definitional_content(doc, content_analysis)
        else:
            chunks = _chunk_general_compliance_content(doc, content_analysis)
        
        all_chunks.extend(chunks)
    
    return all_chunks

def _analyze_document_content(content):
    """Analyze document content to determine optimal chunking strategy."""
    
    content_lower = content.lower()
    
    analysis = {
        'has_procedures': False,
        'has_regulations': False,
        'has_definitions': False,
        'has_numbered_sections': False,
        'has_cross_references': False,
        'complexity_score': 0,
        'dominant_patterns': [],
        'suggested_chunk_size': Config.CHUNK_SIZE
    }
    
    # Detect content patterns
    procedure_indicators = ['procédure', 'étape', 'processus', 'méthode', 'instruction']
    regulation_indicators = ['article', 'alinéa', 'paragraphe', 'section', 'chapitre', 'titre']
    definition_indicators = ['définition', 'signifie', 'désigne', 'entend par', 'comprend']
    
    # Count pattern occurrences
    procedure_count = sum(content_lower.count(indicator) for indicator in procedure_indicators)
    regulation_count = sum(content_lower.count(indicator) for indicator in regulation_indicators)
    definition_count = sum(content_lower.count(indicator) for indicator in definition_indicators)
    
    analysis['has_procedures'] = procedure_count >= 3
    analysis['has_regulations'] = regulation_count >= 5
    analysis['has_definitions'] = definition_count >= 2
    
    # Detect numbered sections
    import re
    numbered_pattern = r'\n\d+\.\s'
    numbered_matches = len(re.findall(numbered_pattern, content))
    analysis['has_numbered_sections'] = numbered_matches >= 3
    
    # Detect cross-references
    ref_patterns = [r'voir\s+article', r'cf\.\s+\d+', r'référence', r'annexe\s+\d+']
    cross_refs = sum(len(re.findall(pattern, content_lower)) for pattern in ref_patterns)
    analysis['has_cross_references'] = cross_refs >= 2
    
    # Calculate complexity score
    complexity_factors = [
        procedure_count * 2,
        regulation_count * 1.5,
        definition_count * 3,
        numbered_matches * 2,
        cross_refs * 1.5
    ]
    analysis['complexity_score'] = sum(complexity_factors)
    
    # Determine dominant patterns
    pattern_scores = {
        'procedural': procedure_count,
        'regulatory': regulation_count,
        'definitional': definition_count
    }
    analysis['dominant_patterns'] = sorted(pattern_scores.items(), key=lambda x: x[1], reverse=True)
    
    # Suggest optimal chunk size based on complexity
    if analysis['complexity_score'] > 20:
        analysis['suggested_chunk_size'] = Config.CHUNK_SIZE + 500  # Larger chunks for complex content
    elif analysis['complexity_score'] < 5:
        analysis['suggested_chunk_size'] = Config.CHUNK_SIZE - 200  # Smaller chunks for simple content
    
    return analysis

def _chunk_procedural_content(doc, analysis):
    """Specialized chunking for procedural documents."""
    
    content = doc.page_content
    
    # Procedural documents should be split at procedure boundaries
    procedure_separators = [
        # French procedure indicators
        "\nPROCÉDURE ",
        "\nÉTAPE ",
        "\nPHASE ",
        "\nMÉTHODE ",
        "\nINSTRUCTION ",
        
        # Numbered procedures
        "\n1. ",
        "\n2. ",
        "\n3. ",
        "\n4. ",
        "\n5. ",
        "\n6. ",
        "\n7. ",
        "\n8. ",
        "\n9. ",
        "\n10. ",
        
        # Lettered sub-procedures
        "\na) ",
        "\nb) ",
        "\nc) ",
        "\nd) ",
        "\ne) ",
        "\nf) ",
        
        # Process flow indicators
        "\nDÉBUT ",
        "\nFIN ",
        "\nRÉSULTAT ",
        "\nVALIDATION ",
        "\nCONTRÔLE ",
        
        # Generic separators
        "\n\n",
        "\n",
        ". ",
        " "
    ]
    
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=analysis['suggested_chunk_size'],
        chunk_overlap=Config.CHUNK_OVERLAP + 50,  # More overlap for procedures
        separators=procedure_separators
    )
    
    chunks = splitter.split_documents([doc])
    
    # Add procedural metadata
    for i, chunk in enumerate(chunks):
        chunk.metadata.update({
            "chunking_strategy": "procedural",
            "content_type": "procedure",
            "chunk_index": i,
            "total_chunks": len(chunks),
            "complexity_score": analysis['complexity_score']
        })
    
    return chunks

def _chunk_regulatory_content(doc, analysis):
    """Specialized chunking for regulatory documents."""
    
    regulatory_separators = [
        # French legal structure
        "\nTITRE ",
        "\nCHAPITRE ",
        "\nSECTION ",
        "\nSOUS-SECTION ",
        "\nARTICLE ",
        "\nALINÉA ",
        "\nPARAGRAPHE ",
        
        # Legal numbering
        "\nArt. ",
        "\nArt ",
        "\n§ ",
        
        # Banking specific regulations
        "\nCIRCULAIRE ",
        "\nDIRECTIVE ",
        "\nRÈGLEMENT ",
        "\nINSTRUCTION ",
        "\nNOTE ",
        
        # Generic legal separators
        "\n\n",
        "\n",
        "; ",
        ". ",
        " "
    ]
    
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=analysis['suggested_chunk_size'],
        chunk_overlap=Config.CHUNK_OVERLAP + 100,  # More overlap for legal references
        separators=regulatory_separators
    )
    
    chunks = splitter.split_documents([doc])
    
    # Add regulatory metadata
    for i, chunk in enumerate(chunks):
        chunk.metadata.update({
            "chunking_strategy": "regulatory",
            "content_type": "regulation",
            "chunk_index": i,
            "has_cross_references": analysis['has_cross_references']
        })
    
    return chunks

def _chunk_definitional_content(doc, analysis):
    """Specialized chunking for documents with many definitions."""
    
    definition_separators = [
        # Definition indicators
        "\nDÉFINITION ",
        "\nDÉFINITIONS ",
        "\nTERME ",
        "\nTERMES ",
        "\nGLOSSAIRE ",
        
        # Definition patterns
        "\n« ",  # French quote style
        "\n\" ",   # Alternative quote
        "\n- ",   # Dash definitions
        "\n• ",   # Bullet definitions
        
        # Specific banking terms (these should stay together)
        "\nPEP ",
        "\nKYC ",
        "\nAML ",
        "\nCFT ",
        "\nSIRON ",
        "\nBCT ",
        
        # Generic separators
        "\n\n",
        "\n",
        ": ",
        ". ",
        " "
    ]
    
    # Smaller chunks for definitions to keep them focused
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=min(analysis['suggested_chunk_size'], 800),  # Cap at 800 for definitions
        chunk_overlap=Config.CHUNK_OVERLAP + 75,
        separators=definition_separators
    )
    
    chunks = splitter.split_documents([doc])
    
    # Add definitional metadata
    for i, chunk in enumerate(chunks):
        chunk.metadata.update({
            "chunking_strategy": "definitional",
            "content_type": "definitions",
            "chunk_index": i
        })
    
    return chunks

def _chunk_general_compliance_content(doc, analysis):
    """Fallback chunking for general compliance content."""
    
    general_separators = [
        # Generic compliance structure
        "\nOBJECTIF ",
        "\nOBJECTIFS ",
        "\nPRINCIPE ",
        "\nPRINCIPES ",
        "\nRESPONSABILITÉ ",
        "\nRESPONSABILITÉS ",
        "\nCONTRÔLE ",
        "\nCONTRÔLES ",
        "\nMESURE ",
        "\nMESURES ",
        "\nSANCTION ",
        "\nSANCTIONS ",
        "\nSUIVI ",
        "\nRAPPORTAGE ",
        "\nDOCUMENTATION ",
        
        # Document flow
        "\n\n\n",
        "\n\n",
        "\n",
        ": ",
        ". ",
        " ",
        ""
    ]
    
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=analysis['suggested_chunk_size'],
        chunk_overlap=Config.CHUNK_OVERLAP,
        separators=general_separators
    )
    
    chunks = splitter.split_documents([doc])
    
    # Add general metadata
    for i, chunk in enumerate(chunks):
        chunk.metadata.update({
            "chunking_strategy": "general_compliance",
            "content_type": "general",
            "chunk_index": i
        })
    
    return chunks

def _link_related_chunks(chunks):
    """Post-process chunks to identify and link related content."""
    
    # Group chunks by source and page for relationship analysis
    page_groups = {}
    for chunk in chunks:
        source = chunk.metadata.get("source", "unknown")
        page = chunk.metadata.get("page", 0)
        key = f"{source}:{page}"
        
        if key not in page_groups:
            page_groups[key] = []
        page_groups[key].append(chunk)
    
    # Add relationship metadata
    for group_key, group_chunks in page_groups.items():
        for i, chunk in enumerate(group_chunks):
            chunk.metadata.update({
                "page_chunk_index": i,
                "page_total_chunks": len(group_chunks),
                "has_related_chunks": len(group_chunks) > 1
            })
            
            # Add references to adjacent chunks
            if i > 0:
                chunk.metadata["previous_chunk_id"] = group_chunks[i-1].metadata.get("id")
            if i < len(group_chunks) - 1:
                chunk.metadata["next_chunk_id"] = group_chunks[i+1].metadata.get("id")
    
    return chunks

def _print_chunking_summary(chunks):
    """Print detailed summary of chunking results."""
    
    # Strategy breakdown
    strategies = {}
    content_types = {}
    
    for chunk in chunks:
        strategy = chunk.metadata.get("chunking_strategy", "unknown")
        content_type = chunk.metadata.get("content_type", "unknown")
        
        strategies[strategy] = strategies.get(strategy, 0) + 1
        content_types[content_type] = content_types.get(content_type, 0) + 1
    
    print("\n📊 Intelligent Chunking Summary:")
    print("=" * 40)
    
    print("🔧 Strategies used:")
    for strategy, count in strategies.items():
        print(f"  • {strategy}: {count} chunks")
    
    print("\n📋 Content types:")
    for content_type, count in content_types.items():
        print(f"  • {content_type}: {count} chunks")
    
    # Quality metrics
    total_chars = sum(len(chunk.page_content) for chunk in chunks)
    avg_chars = total_chars / len(chunks) if chunks else 0
    
    print(f"\n📏 Quality metrics:")
    print(f"  • Average chunk size: {avg_chars:.0f} characters")
    print(f"  • Total content: {total_chars:,} characters")
    
    # Enhanced chunks (tables with context)
    enhanced_count = sum(1 for chunk in chunks if chunk.metadata.get("has_context"))
    print(f"  • Enhanced chunks (with context): {enhanced_count}")



def add_to_db(chunks: list[Document]):
    """Add processed chunks to ChromaDB vector database."""
    
    db = Chroma(
        persist_directory=CHROMA_PATH, 
        embedding_function=get_embedding_function()
    )
    
    chunks_with_ids = calculate_chunk_ids(chunks)
    
    # Add or Update the documents.
    existing_items = db.get(include=[])
    existing_ids = set(existing_items["ids"])
    print(f"📚 Number of existing documents in DB: {len(existing_ids)}")

    # Only add documents that don't exist in the DB.
    new_chunks = []
    for chunk in chunks_with_ids:
        if chunk.metadata["id"] not in existing_ids:
            new_chunks.append(chunk)

    if len(new_chunks):
        print(f"👉 Adding new compliance documents: {len(new_chunks)}")
        new_chunk_ids = [chunk.metadata["id"] for chunk in new_chunks]
        
        # Process in batches for better performance
        batch_size = Config.BATCH_SIZE
        for i in range(0, len(new_chunks), batch_size):
            batch_chunks = new_chunks[i:i + batch_size]
            batch_ids = new_chunk_ids[i:i + batch_size]
            db.add_documents(batch_chunks, ids=batch_ids)
            print(f"  📦 Added batch {i//batch_size + 1}/{(len(new_chunks) + batch_size - 1)//batch_size}")
        
        db.persist()
        print("💾 Database saved successfully")
    else:
        print("✅ All compliance documents are already in the database")

def calculate_chunk_ids(chunks):
    """Calculate unique IDs for document chunks with clean metadata."""
    
    last_page_id = None
    current_chunk_index = 0

    for chunk in chunks:
        source = chunk.metadata.get("source")
        page = chunk.metadata.get("page", 1)
        doc_type = chunk.metadata.get("type", "text")
        
        current_page_id = f"{source}:{page}:{doc_type}"

        # If the page ID is the same as the last one, increment the index.
        if current_page_id == last_page_id:
            current_chunk_index += 1
        else:
            current_chunk_index = 0

        # Calculate the chunk ID.
        chunk_id = f"{current_page_id}:{current_chunk_index}"
        last_page_id = current_page_id

        # Add it to the page meta-data.
        chunk.metadata["id"] = chunk_id
        
        # CLEAN METADATA - Remove None values and convert lists to strings
        cleaned_metadata = {}
        for key, value in chunk.metadata.items():
            if value is not None:
                if isinstance(value, list):
                    # Convert lists to strings
                    cleaned_metadata[key] = str(value)
                elif isinstance(value, (str, int, float, bool)):
                    cleaned_metadata[key] = value
                else:
                    # Convert other types to string
                    cleaned_metadata[key] = str(value)
        
        chunk.metadata = cleaned_metadata

    return chunks

def clear_database():
    """Clear the vector database."""
    if os.path.exists(CHROMA_PATH):
        shutil.rmtree(CHROMA_PATH)
        print("🗑️ Database cleared successfully")

def test_table_extraction():
    """Test function to inspect extracted table content."""
    
    from embedding import get_embedding_function
    
    # Load the database
    db = Chroma(
        persist_directory=CHROMA_PATH, 
        embedding_function=get_embedding_function()
    )
    
    # Get all documents
    all_docs = db.get(include=["documents", "metadatas"])
    
    print("🔍 TESTING TABLE EXTRACTION")
    print("=" * 50)
    
    # Filter table documents
    table_docs = []
    for i, metadata in enumerate(all_docs["metadatas"]):
        if metadata.get("type") == "compliance_table":
            table_docs.append({
                "content": all_docs["documents"][i],
                "metadata": metadata
            })
    
    print(f"📊 Found {len(table_docs)} table chunks")
    
    # Show extraction methods breakdown
    methods = {}
    for table_doc in table_docs:
        method = table_doc['metadata'].get('extraction_method', 'unknown')
        methods[method] = methods.get(method, 0) + 1
    
    print("\n📋 Extraction methods used:")
    for method, count in methods.items():
        print(f"  • {method}: {count} tables")
    
    # Show first 5 table chunks
    for i, table_doc in enumerate(table_docs[:5]):
        print(f"\n🔍 TABLE CHUNK {i+1}:")
        print(f"📄 Page: {table_doc['metadata'].get('page', 'Unknown')}")
        print(f"🔧 Method: {table_doc['metadata'].get('extraction_method', 'Unknown')}")
        print(f"📋 Content Preview:")
        print("-" * 40)
        content = table_doc["content"]
        # Show first 500 characters
        preview = content[:500] + "..." if len(content) > 500 else content
        print(preview)
        print("-" * 40)

def debug_retrieval(query: str):
    """Debug what documents are being retrieved for a query."""
    
    from embedding import get_embedding_function
    
    # Load the database
    db = Chroma(
        persist_directory=CHROMA_PATH, 
        embedding_function=get_embedding_function()
    )
    
    print(f"🔍 DEBUGGING RETRIEVAL FOR: '{query}'")
    print("=" * 60)
    
    # Search for relevant documents
    results = db.similarity_search_with_score(query, k=5)
    
    print(f"📊 Found {len(results)} documents")
    
    for i, (doc, score) in enumerate(results):
        print(f"\n📄 DOCUMENT {i+1} (Score: {score:.3f}):")
        print(f"Type: {doc.metadata.get('type', 'unknown')}")
        print(f"Page: {doc.metadata.get('page', 'unknown')}")
        print(f"Method: {doc.metadata.get('extraction_method', 'unknown')}")
        print(f"Source: {doc.metadata.get('source', 'unknown')}")
        print("-" * 40)
        print(doc.page_content[:300] + "...")
        print("-" * 40)
    
    return results

def main():
    """Main execution function."""
    parser = argparse.ArgumentParser(description="Load compliance documents into RAG system")
    parser.add_argument("--reset", action="store_true", help="Reset the database.")
    parser.add_argument("--debug", type=str, help="Debug retrieval for a query.")
    parser.add_argument("--test", action="store_true", help="Test table extraction.")
    args = parser.parse_args()
    
    # Handle test argument FIRST
    if args.test:
        print("🔍 Running table extraction test...")
        test_table_extraction()
        return

    # Handle debug argument
    if args.debug:
        debug_retrieval(args.debug)
        return
    
    # Handle reset argument
    if args.reset:
        print("✨ Clearing Database")
        clear_database()

    print("🏛️ Zitouna Bank - Compliance Document Loader")
    print("=" * 50)
    
    # Create (or update) the data store.
    documents = load_documents()
    
    if documents:
        chunks = split_documents(documents)
        add_to_db(chunks)
        print("\n🎉 Compliance documents successfully loaded into RAG system!")
    else:
        print("\n❌ No documents were processed.")

if __name__ == "__main__":
    main()