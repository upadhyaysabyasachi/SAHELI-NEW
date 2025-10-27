"""
PDF to Organized Text with ChromaDB Integration
Converts PDFs to topic-organized text files, then optionally creates vector embeddings.

Requirements:
    pip install chromadb langchain-community sentence-transformers torch PyMuPDF aiohttp python-dotenv

Usage:
    # Run with embedding part commented out (default)
    python pdf_to_organized_text_chromadb.py
    
    # To enable embedding: uncomment lines in main() function
"""

import os
import re
import base64
import asyncio
import aiohttp
import fitz  # PyMuPDF
import chromadb
from uuid import uuid4
from dotenv import load_dotenv
from langchain_community.embeddings import HuggingFaceEmbeddings
from typing import List, Dict, Optional, Tuple


# ============================================================================
# PART 1: PDF TO ORGANIZED TEXT (ACTIVE)
# ============================================================================

class PDFToOrganizedText:
    """Converts PDFs to organized text files with clear section markers."""
    
    def __init__(
        self,
        data_dir: str = "data_test",
        output_dir: str = "organized_texts",
        api_key: Optional[str] = None,
        llm_url: str = "https://cloud.olakrutrim.com/v1/chat/completions",
        model_name: str = "Gemma-3-27B-IT"
    ):
        """
        Initialize the PDF to Organized Text converter.
        
        Args:
            data_dir: Directory containing PDF files
            output_dir: Directory where organized text files will be saved
            api_key: Bearer token for LLM API (if None, loads from .env)
            llm_url: URL endpoint for the LLM API
            model_name: Name of the LLM model to use
        """
        self.data_dir = data_dir
        self.output_dir = output_dir
        self.llm_url = llm_url
        self.model_name = model_name
        
        # Load API key
        load_dotenv()
        self.api_key = api_key or os.getenv("BEARER_TOKEN")
        if not self.api_key:
            raise ValueError("API key not found. Provide api_key parameter or set BEARER_TOKEN in .env file.")
        
        self.headers = {
            'Content-Type': 'application/json',
            'Authorization': f'{self.api_key}'
        }
        
        # Create output directory
        os.makedirs(self.output_dir, exist_ok=True)
        print(f"✓ Output directory: {self.output_dir}")
    
    # ============ PDF to Images ============
    
    def pdf_to_images(self, pdf_path: str) -> List:
        """Convert each page of a PDF into PyMuPDF Pixmap objects."""
        try:
            doc = fitz.open(pdf_path)
            images = [page.get_pixmap() for page in doc]
            doc.close()
            print(f"  ✓ Converted {len(images)} pages from '{os.path.basename(pdf_path)}'")
            return images
        except Exception as e:
            print(f"  ✗ Error processing PDF '{pdf_path}': {e}")
            return []
    
    def image_to_base64(self, pixmap) -> str:
        """Convert PyMuPDF Pixmap to base64 string."""
        img_bytes = pixmap.tobytes("png")
        return base64.b64encode(img_bytes).decode('utf-8')
    
    # ============ LLM Section Extraction ============
    
    async def extract_sections_from_page(
        self,
        session: aiohttp.ClientSession,
        base64_image: str,
        page_num: int,
        pdf_name: str
    ) -> List[Dict]:
        """
        Extract organized sections from a PDF page using LLM.
        
        Returns:
            List of sections, each with metadata and content
        """
        payload = {
            "model": self.model_name,
            "messages": [{
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": f"""You are analyzing page {page_num} of a government health document: {pdf_name}

TASK: Extract and ORGANIZE the content into clear, logical sections.

RULES:
1. Identify distinct topics on this page (there may be 1-3 topics per page)
2. For EACH topic, create a section with this EXACT format:

===SECTION_START===
PDF_NAME: {pdf_name}
PAGE_NUMBERS: {page_num}
TOPIC: [Main topic - be specific and descriptive]
SUBTOPIC: [Optional - only if there's a clear subtopic]
CONTENT_TYPE: [Choose ONE: guideline/table/checklist/protocol]

[Extract ALL content for this topic here]
[Preserve bullet points, numbering, structure]
[For tables: describe structure clearly]
[Include ALL important details]

===SECTION_END===

3. CONTENT_TYPE definitions:
   - guideline: Instructions, advice, general information
   - table: Structured data, charts, schedules
   - checklist: Lists of items to check or tasks to do
   - protocol: Step-by-step procedures, treatment protocols

4. Extract content word-for-word when possible
5. Preserve all bullet points (use •), numbering, and structure
6. For tables: clearly describe headers, rows, columns, and all data
7. Do NOT add conversational elements or commentary
8. If page is blank or just headers/footers, return empty

EXAMPLE OUTPUT:

===SECTION_START===
PDF_NAME: {pdf_name}
PAGE_NUMBERS: {page_num}
TOPIC: Exclusive Breastfeeding Support
SUBTOPIC: Counseling Mothers
CONTENT_TYPE: guideline

Ask the mother: Do you breastfeed the child? How many times?

Exclusive breastfeeding means:
• Giving baby only breast milk
• No other liquids or solids
• Not even water up to 6 months

[rest of content]

===SECTION_END===

Now extract from this page image."""
                    },
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/png;base64,{base64_image}"}
                    }
                ]
            }]
        }
        
        try:
            async with session.post(
                self.llm_url,
                headers=self.headers,
                json=payload,
                timeout=300
            ) as response:
                if response.status == 200:
                    result = await response.json()
                    content = result.get('choices', [{}])[0].get('message', {}).get('content', '')
                    
                    # Parse sections from LLM response
                    sections = self._parse_sections(content, pdf_name, page_num)
                    
                    if sections:
                        print(f"    ✓ Extracted {len(sections)} section(s) from page {page_num}")
                    else:
                        print(f"    ⚠ No sections found on page {page_num}")
                    
                    return sections
                else:
                    print(f"    ✗ Error on page {page_num}: HTTP {response.status}")
                    return []
        except Exception as e:
            print(f"    ✗ Exception on page {page_num}: {e}")
            return []
    
    def _parse_sections(self, content: str, pdf_name: str, page_num: int) -> List[Dict]:
        """Parse sections from LLM response."""
        sections = []
        
        # Split by section markers
        section_blocks = re.split(r'===SECTION_START===', content)
        
        for block in section_blocks[1:]:  # Skip first empty split
            if '===SECTION_END===' not in block:
                continue
            
            # Extract section content
            section_content = block.split('===SECTION_END===')[0].strip()
            
            if not section_content:
                continue
            
            # Parse metadata and content
            lines = section_content.split('\n')
            metadata = {}
            content_start = 0
            
            for i, line in enumerate(lines):
                if ':' in line and i < 10:  # Metadata should be in first few lines
                    key_value = line.split(':', 1)
                    if len(key_value) == 2:
                        key = key_value[0].strip()
                        value = key_value[1].strip()
                        if key in ['PDF_NAME', 'PAGE_NUMBERS', 'TOPIC', 'SUBTOPIC', 'CONTENT_TYPE']:
                            metadata[key] = value
                else:
                    if not line.strip():
                        continue
                    content_start = i
                    break
            
            # Get actual content (after metadata)
            section_text = '\n'.join(lines[content_start:]).strip()
            
            if section_text and 'TOPIC' in metadata:
                sections.append({
                    'pdf_name': metadata.get('PDF_NAME', pdf_name),
                    'page_numbers': [page_num],  # Will be updated during merging
                    'topic': metadata.get('TOPIC', 'Unknown'),
                    'subtopic': metadata.get('SUBTOPIC', ''),
                    'content_type': metadata.get('CONTENT_TYPE', 'guideline'),
                    'content': section_text
                })
        
        return sections
    
    # ============ Smart Section Merging ============
    
    def merge_related_sections(self, all_sections: List[Dict]) -> List[Dict]:
        """
        Merge sections with the same TOPIC across different pages.
        Updates PAGE_NUMBERS to reflect all pages.
        """
        if not all_sections:
            return []
        
        print(f"\n  Merging related sections...")
        print(f"  Before merging: {len(all_sections)} sections")
        
        # Group by topic
        topic_groups = {}
        for section in all_sections:
            topic_key = section['topic'].lower().strip()
            if topic_key not in topic_groups:
                topic_groups[topic_key] = []
            topic_groups[topic_key].append(section)
        
        # Merge sections with same topic
        merged_sections = []
        merge_count = 0
        
        for topic_key, sections in topic_groups.items():
            if len(sections) == 1:
                # No merging needed
                merged_sections.append(sections[0])
            else:
                # Merge multiple sections
                merge_count += len(sections) - 1
                
                # Sort by page number
                sections.sort(key=lambda x: min(x['page_numbers']))
                
                # Merge
                merged = sections[0].copy()
                all_page_numbers = []
                all_content = []
                
                for section in sections:
                    all_page_numbers.extend(section['page_numbers'])
                    all_content.append(section['content'])
                
                # Update merged section
                merged['page_numbers'] = sorted(set(all_page_numbers))
                merged['content'] = '\n\n'.join(all_content)
                
                merged_sections.append(merged)
        
        print(f"  After merging: {len(merged_sections)} sections")
        print(f"  Merged {merge_count} related sections")
        
        return merged_sections
    
    # ============ Save Organized Text ============
    
    def save_organized_text(self, sections: List[Dict], pdf_name: str) -> str:
        """Save organized sections to a text file."""
        base_name = os.path.splitext(pdf_name)[0]
        output_path = os.path.join(self.output_dir, f"{base_name}_organized.txt")
        
        with open(output_path, 'w', encoding='utf-8') as f:
            for section in sections:
                f.write("===SECTION_START===\n")
                f.write(f"PDF_NAME: {section['pdf_name']}\n")
                
                # Format page numbers
                page_nums = section['page_numbers']
                if len(page_nums) == 1:
                    f.write(f"PAGE_NUMBERS: {page_nums[0]}\n")
                else:
                    f.write(f"PAGE_NUMBERS: {', '.join(map(str, page_nums))}\n")
                
                f.write(f"TOPIC: {section['topic']}\n")
                
                if section['subtopic']:
                    f.write(f"SUBTOPIC: {section['subtopic']}\n")
                
                f.write(f"CONTENT_TYPE: {section['content_type']}\n")
                f.write("\n")
                f.write(section['content'])
                f.write("\n\n")
                f.write("===SECTION_END===\n\n")
        
        print(f"  ✓ Saved organized text to: {output_path}")
        return output_path
    
    # ============ Process Single PDF ============
    
    async def process_pdf(self, pdf_path: str) -> Tuple[str, int]:
        """
        Process a single PDF file.
        
        Returns:
            Tuple of (output_file_path, number_of_sections)
        """
        pdf_name = os.path.basename(pdf_path)
        print(f"\n{'='*60}")
        print(f"📄 Processing: {pdf_name}")
        print(f"{'='*60}")
        
        # Convert to images
        images = self.pdf_to_images(pdf_path)
        if not images:
            return None, 0
        
        # Extract sections from each page
        all_sections = []
        
        async with aiohttp.ClientSession() as session:
            tasks = [
                self.extract_sections_from_page(
                    session,
                    self.image_to_base64(pix),
                    i + 1,
                    pdf_name
                )
                for i, pix in enumerate(images)
            ]
            page_sections = await asyncio.gather(*tasks)
        
        # Flatten list of sections
        for sections in page_sections:
            all_sections.extend(sections)
        
        if not all_sections:
            print(f"  ✗ No sections extracted from {pdf_name}")
            return None, 0
        
        # Merge related sections
        merged_sections = self.merge_related_sections(all_sections)
        
        # Save organized text
        output_path = self.save_organized_text(merged_sections, pdf_name)
        
        return output_path, len(merged_sections)
    
    # ============ Main Run Function ============
    
    async def run(self) -> List[str]:
        """
        Process all PDFs in data directory.
        
        Returns:
            List of output file paths
        """
        # Check data directory
        if not os.path.exists(self.data_dir):
            raise FileNotFoundError(f"Data directory '{self.data_dir}' not found")
        
        # Find PDF files
        pdf_files = [
            os.path.join(self.data_dir, f)
            for f in os.listdir(self.data_dir)
            if f.lower().endswith('.pdf')
        ]
        
        if not pdf_files:
            raise ValueError(f"No PDF files found in '{self.data_dir}'")
        
        print(f"\n{'='*60}")
        print(f"STARTING PDF TO ORGANIZED TEXT CONVERSION")
        print(f"{'='*60}")
        print(f"Data directory: {self.data_dir}")
        print(f"Found {len(pdf_files)} PDF file(s)")
        
        # Process all PDFs
        output_files = []
        total_sections = 0
        
        for pdf_path in pdf_files:
            output_path, num_sections = await self.process_pdf(pdf_path)
            if output_path:
                output_files.append(output_path)
                total_sections += num_sections
        
        # Summary
        print(f"\n{'='*60}")
        print(f"✓ CONVERSION COMPLETE!")
        print(f"{'='*60}")
        print(f"  Processed: {len(output_files)} PDF(s)")
        print(f"  Total sections created: {total_sections}")
        print(f"  Output directory: {self.output_dir}")
        print(f"{'='*60}\n")
        
        return output_files


# ============================================================================
# PART 2: ORGANIZED TEXT TO CHROMADB (COMMENTED OUT - UNCOMMENT TO USE)
# ============================================================================

# class OrganizedTextToChromaDB:
#     """Converts organized text files to ChromaDB vector database."""
#     
#     def __init__(
#         self,
#         organized_texts_dir: str = "organized_texts",
#         output_dir: str = "chroma_db",
#         collection_name: str = "health_docs_rag",
#         embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
#     ):
#         """
#         Initialize the Organized Text to ChromaDB converter.
#         
#         Args:
#             organized_texts_dir: Directory containing organized text files
#             output_dir: Directory where ChromaDB will be created
#             collection_name: Name for the ChromaDB collection
#             embedding_model: HuggingFace model name for embeddings
#         """
#         self.organized_texts_dir = organized_texts_dir
#         self.output_dir = output_dir
#         self.collection_name = collection_name
#         self.embedding_model = embedding_model
#         
#         # Initialize embedder
#         print(f"Loading embedding model: {self.embedding_model}")
#         self.embedder = HuggingFaceEmbeddings(
#             model_name=self.embedding_model,
#             model_kwargs={'device': 'cpu'},
#             encode_kwargs={'normalize_embeddings': False}
#         )
#         print("✓ Embedding model loaded")
#     
#     # ============ Parse Organized Text Files ============
#     
#     def parse_organized_text_file(self, file_path: str) -> List[Dict]:
#         """Parse an organized text file and extract all sections."""
#         print(f"\n  Parsing: {os.path.basename(file_path)}")
#         
#         with open(file_path, 'r', encoding='utf-8') as f:
#             content = f.read()
#         
#         sections = []
#         
#         # Split by section markers
#         section_blocks = content.split('===SECTION_START===')
#         
#         for block in section_blocks[1:]:  # Skip first empty split
#             if '===SECTION_END===' not in block:
#                 continue
#             
#             section_content = block.split('===SECTION_END===')[0].strip()
#             
#             # Parse metadata and content
#             lines = section_content.split('\n')
#             metadata = {}
#             content_lines = []
#             parsing_metadata = True
#             
#             for line in lines:
#                 if parsing_metadata and ':' in line:
#                     key_value = line.split(':', 1)
#                     if len(key_value) == 2:
#                         key = key_value[0].strip()
#                         value = key_value[1].strip()
#                         if key in ['PDF_NAME', 'PAGE_NUMBERS', 'TOPIC', 'SUBTOPIC', 'CONTENT_TYPE']:
#                             metadata[key] = value
#                             continue
#                 
#                 if line.strip():
#                     parsing_metadata = False
#                 
#                 if not parsing_metadata:
#                     content_lines.append(line)
#             
#             section_text = '\n'.join(content_lines).strip()
#             
#             if section_text and metadata.get('TOPIC'):
#                 sections.append({
#                     'text': section_text,
#                     'metadata': metadata
#                 })
#         
#         print(f"    ✓ Parsed {len(sections)} sections")
#         return sections
#     
#     # ============ Create ChromaDB ============
#     
#     def create_chromadb(self, all_sections: List[Dict]) -> chromadb.Collection:
#         """Create ChromaDB collection and add all sections."""
#         print(f"\n{'='*60}")
#         print(f"Creating ChromaDB")
#         print(f"{'='*60}")
#         
#         # Create ChromaDB client
#         chromadb_version = chromadb.__version__
#         if chromadb_version.startswith('0.4'):
#             client = chromadb.PersistentClient(path=self.output_dir)
#         else:
#             from chromadb.config import Settings
#             client = chromadb.PersistentClient(
#                 path=self.output_dir,
#                 settings=Settings(anonymized_telemetry=False)
#             )
#         
#         # Delete existing collection if exists
#         try:
#             client.delete_collection(name=self.collection_name)
#             print(f"  Deleted existing collection: {self.collection_name}")
#         except:
#             pass
#         
#         # Create new collection
#         collection = client.create_collection(name=self.collection_name)
#         print(f"  ✓ Created collection: {self.collection_name}")
#         
#         # Prepare data
#         documents = [section['text'] for section in all_sections]
#         metadatas = [section['metadata'] for section in all_sections]
#         ids = [str(uuid4()) for _ in all_sections]
#         
#         # Generate embeddings
#         print(f"\n  Generating embeddings for {len(documents)} sections...")
#         embeddings = self.embedder.embed_documents(documents)
#         print("  ✓ Embeddings generated")
#         
#         # Add to collection
#         print(f"  Adding to ChromaDB...")
#         collection.add(
#             embeddings=embeddings,
#             documents=documents,
#             metadatas=metadatas,
#             ids=ids
#         )
#         print(f"  ✓ Added {len(documents)} documents to collection")
#         
#         return collection
#     
#     # ============ Main Run Function ============
#     
#     async def run(self) -> chromadb.Collection:
#         """
#         Process all organized text files and create ChromaDB.
#         
#         Returns:
#             chromadb.Collection: The created collection
#         """
#         # Check directory
#         if not os.path.exists(self.organized_texts_dir):
#             raise FileNotFoundError(f"Directory '{self.organized_texts_dir}' not found")
#         
#         # Find organized text files
#         text_files = [
#             os.path.join(self.organized_texts_dir, f)
#             for f in os.listdir(self.organized_texts_dir)
#             if f.endswith('_organized.txt')
#         ]
#         
#         if not text_files:
#             raise ValueError(f"No organized text files found in '{self.organized_texts_dir}'")
#         
#         print(f"\n{'='*60}")
#         print(f"CREATING CHROMADB FROM ORGANIZED TEXT FILES")
#         print(f"{'='*60}")
#         print(f"Found {len(text_files)} organized text file(s)")
#         
#         # Parse all text files
#         all_sections = []
#         for text_file in text_files:
#             sections = self.parse_organized_text_file(text_file)
#             all_sections.extend(sections)
#         
#         print(f"\n  Total sections collected: {len(all_sections)}")
#         
#         # Create ChromaDB
#         collection = self.create_chromadb(all_sections)
#         
#         # Summary
#         print(f"\n{'='*60}")
#         print(f"✓ CHROMADB CREATION COMPLETE!")
#         print(f"{'='*60}")
#         print(f"  Database location: {self.output_dir}")
#         print(f"  Collection name: {self.collection_name}")
#         print(f"  Total documents: {collection.count()}")
#         print(f"{'='*60}\n")
#         
#         return collection


# ============================================================================
# MAIN EXECUTION
# ============================================================================

async def main():
    """Main function for execution."""
    
    # Configuration
    DATA_DIR = "data"  # Put your PDF files here
    ORGANIZED_TEXTS_DIR = "organized_texts"
    CHROMA_DB_DIR = "chroma_db"
    COLLECTION_NAME = "health_docs_rag"
    
    # Embedding model options:
    # - "sentence-transformers/all-MiniLM-L6-v2" (fast, general purpose)
    # - "sentence-transformers/all-mpnet-base-v2" (better quality)
    # - "path/to/local/model" (custom model)
    #EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
    
    # Or use local model (uncomment and adjust path):
    # SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
    # EMBEDDING_MODEL = os.path.join(SCRIPT_DIR, "models", "biobert_git")
    
    try:
        # ============================================================
        # PART 1: PDF TO ORGANIZED TEXT (ACTIVE)
        # ============================================================
        
        print("\n" + "="*60)
        print("PART 1: PDF TO ORGANIZED TEXT")
        print("="*60)
        
        organizer = PDFToOrganizedText(
            data_dir=DATA_DIR,
            output_dir=ORGANIZED_TEXTS_DIR
        )
        
        organized_files = await organizer.run()
        
        print(f"\n✅ Part 1 Complete!")
        print(f"   Organized text files saved in: {ORGANIZED_TEXTS_DIR}/")
        
        # ============================================================
        # PART 2: ORGANIZED TEXT TO CHROMADB (COMMENTED OUT)
        # 
        # To enable: Uncomment the lines below
        # ============================================================
        
        # print("\n" + "="*60)
        # print("PART 2: CREATING CHROMADB")
        # print("="*60)
        # 
        # embedder = OrganizedTextToChromaDB(
        #     organized_texts_dir=ORGANIZED_TEXTS_DIR,
        #     output_dir=CHROMA_DB_DIR,
        #     collection_name=COLLECTION_NAME,
        #     embedding_model=EMBEDDING_MODEL
        # )
        # 
        # collection = await embedder.run()
        # 
        # print(f"\n✅ Part 2 Complete!")
        # print(f"   ChromaDB created at: {CHROMA_DB_DIR}/")
        # print(f"\n   To use in your RAG application:")
        # print(f"   ")
        # print(f"   from langchain_chroma import Chroma")
        # print(f"   from langchain_community.embeddings import HuggingFaceEmbeddings")
        # print(f"   ")
        # print(f"   embeddings = HuggingFaceEmbeddings(model_name='{EMBEDDING_MODEL}')")
        # print(f"   vector_store = Chroma(")
        # print(f"       persist_directory='{CHROMA_DB_DIR}',")
        # print(f"       collection_name='{COLLECTION_NAME}',")
        # print(f"       embedding_function=embeddings")
        # print(f"   )")
        # print(f"   ")
        # print(f"   # Search")
        # print(f"   results = vector_store.similarity_search('your query', k=3)")
        
        print("\n" + "="*60)
        print("✅ ALL DONE!")
        print("="*60)
        print("\nNext steps:")
        print("1. Review organized text files in 'organized_texts/' folder")
        print("2. When ready, uncomment Part 2 in main() to create ChromaDB")
        print("="*60 + "\n")
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())