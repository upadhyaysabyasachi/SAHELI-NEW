"""
PDF-to-Text ChromaDB Builder
Converts PDFs (including images and flowcharts) to text using multimodal LLM,
then creates a ChromaDB vector database for semantic search.

Requirements:
    pip install chromadb langchain-community sentence-transformers torch PyMuPDF aiohttp python-dotenv

Usage:
    # Standalone
    python build_pdf_text_chromadb.py
    
    # As module
    from build_pdf_text_chromadb import PDFTextChromaBuilder
    builder = PDFTextChromaBuilder(data_dir="my_pdfs", output_dir="my_db")
    await builder.build()
"""

import os
import base64
import asyncio
import aiohttp
import fitz  # PyMuPDF
import chromadb
from uuid import uuid4
from dotenv import load_dotenv
from langchain_community.embeddings import HuggingFaceEmbeddings
from typing import List, Dict, Optional


class PDFTextChromaBuilder:
    """Converts PDFs to text using multimodal LLM, then builds ChromaDB for semantic search."""
    
    def __init__(
        self,
        data_dir: str = "data",
        output_dir: str = "chroma_db_pdf_text",
        collection_name: str = "pdf_text_rag",
        embedding_model: str = "C:/Users/shashwat.pandey/Desktop/saheli/laptop-excel/models/biobert_git",
        api_key: Optional[str] = None,
        llm_url: str = "https://cloud.olakrutrim.com/v1/chat/completions",
        chunk_pages: int = 1  # Number of pages to process as one chunk
    ):
        """
        Initialize the PDF-to-Text ChromaDB Builder.
        
        Args:
            data_dir: Directory containing PDF files to process
            output_dir: Directory where ChromaDB will be created
            collection_name: Name for the ChromaDB collection
            embedding_model: HuggingFace model name for embeddings
            api_key: Bearer token for LLM API (if None, loads from .env)
            llm_url: URL endpoint for the LLM API
            chunk_pages: Number of pages to combine into one text chunk (1 = one page per chunk)
        """
        self.data_dir = data_dir
        self.output_dir = output_dir
        self.collection_name = collection_name
        self.embedding_model = embedding_model
        self.llm_url = llm_url
        self.chunk_pages = chunk_pages
        
        # Load API key
        load_dotenv()
        self.api_key = api_key or os.getenv("BEARER_TOKEN")
        if not self.api_key:
            raise ValueError("API key not found. Provide api_key parameter or set BEARER_TOKEN in .env file.")
        
        self.headers = {
            'Content-Type': 'application/json',
            'Authorization': f'{self.api_key}'
        }
        
        # Initialize embedder
        print(f"Loading embedding model: {self.embedding_model}")
        self.embedder = HuggingFaceEmbeddings(
            model_name=self.embedding_model,
            model_kwargs={'device': 'cpu'},
            encode_kwargs={'normalize_embeddings': False}
        )
        print("✓ Embedding model loaded")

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

    # ============ LLM Text Extraction ============
    
    async def extract_text_from_page(
        self, 
        session: aiohttp.ClientSession, 
        base64_image: str, 
        page_num: int
    ) -> Optional[str]:
        """Extract comprehensive text description from a PDF page image using LLM."""
        payload = {
            "model": "Gemma-3-27B-IT",
            "messages": [{
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": """Convert this PDF page into a comprehensive text document. Extract ALL readable text 
                        and describe ALL visual elements in detail:
                        
                        1. Extract all text verbatim, maintaining original formatting, paragraphs, and bullet points
                        2. For tables: Describe structure, headers, and all data in a clear textual format
                        3. For flowcharts/diagrams: Describe each element, connections, flow direction, and relationships
                        4. For images/charts: Provide detailed descriptions of what they show
                        5. Maintain logical flow and context
                        
                        Output ONLY the converted text content without any conversational elements or metadata.
                        Make it detailed enough that someone reading only the text can understand everything on the page."""
                    },
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/png;base64,{base64_image}"}
                    }
                ]
            }]
        }
        
        try:
            async with session.post(self.llm_url, headers=self.headers, json=payload, timeout=300) as response:
                if response.status == 200:
                    result = await response.json()
                    text = result.get('choices', [{}])[0].get('message', {}).get('content', '')
                    print(f"    ✓ Extracted text from page {page_num}")
                    return text.strip()
                else:
                    print(f"    ✗ Error on page {page_num}: HTTP {response.status}")
                    return None
        except Exception as e:
            print(f"    ✗ Exception on page {page_num}: {e}")
            return None

    # ============ PDF Processing ============
    
    async def process_pdf_file(self, pdf_path: str) -> List[Dict]:
        """
        Process a single PDF file by converting pages to text.
        
        Returns:
            List of text chunks with metadata
        """
        print(f"\n📄 Processing PDF: {os.path.basename(pdf_path)}")
        images = self.pdf_to_images(pdf_path)
        if not images:
            return []
        
        filename = os.path.basename(pdf_path)
        
        # Extract text from each page
        async with aiohttp.ClientSession() as session:
            tasks = [
                self.extract_text_from_page(session, self.image_to_base64(pix), i + 1)
                for i, pix in enumerate(images)
            ]
            page_texts = await asyncio.gather(*tasks)
        
        # Filter out failed extractions
        page_texts = [text for text in page_texts if text]
        
        if not page_texts:
            print(f"  ✗ No text extracted from {filename}")
            return []
        
        # Create chunks (combine pages if chunk_pages > 1)
        chunks = []
        for i in range(0, len(page_texts), self.chunk_pages):
            chunk_pages = page_texts[i:i + self.chunk_pages]
            combined_text = "\n\n".join(chunk_pages)
            
            start_page = i + 1
            end_page = min(i + self.chunk_pages, len(page_texts))
            
            chunks.append({
                "text": combined_text,
                "file_name": filename,
                "start_page": start_page,
                "end_page": end_page,
                "page_range": f"{start_page}-{end_page}" if start_page != end_page else str(start_page)
            })
        
        print(f"  ✓ Created {len(chunks)} text chunk(s) from {len(page_texts)} page(s)")
        return chunks

    # ============ ChromaDB Setup ============
    
    def setup_chromadb(self, chunks: List[Dict]) -> chromadb.Collection:
        """Create and populate ChromaDB with text chunks."""
        print(f"\n🗄️  Setting up ChromaDB at: {self.output_dir}")
        
        # Check ChromaDB version
        chromadb_version = chromadb.__version__
        print(f"  Using ChromaDB version: {chromadb_version}")
        
        # Version compatibility
        if chromadb_version.startswith('0.4'):
            client = chromadb.PersistentClient(path=self.output_dir)
        else:
            from chromadb.config import Settings
            client = chromadb.PersistentClient(
                path=self.output_dir,
                settings=Settings(anonymized_telemetry=False)
            )
        
        collection = client.get_or_create_collection(name=self.collection_name)

        # Prepare data
        documents = [chunk['text'] for chunk in chunks]
        metadatas = [
            {
                "file_name": chunk["file_name"],
                "start_page": chunk["start_page"],
                "end_page": chunk["end_page"],
                "page_range": chunk["page_range"]
            }
            for chunk in chunks
        ]
        ids = [str(uuid4()) for _ in chunks]

        # Generate embeddings
        print(f"  Generating embeddings for {len(documents)} text chunks...")
        embeddings = self.embedder.embed_documents(documents)
        print("  ✓ Embeddings generated")

        # Add to collection
        collection.add(
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas,
            ids=ids
        )
        print(f"  ✓ Added {len(documents)} documents to collection '{self.collection_name}'")
        
        return collection

    # ============ Optional: Save Text Files ============
    
    def save_text_files(self, chunks: List[Dict], output_text_dir: str = "extracted_texts"):
        """
        Optional: Save extracted text to individual files for review.
        
        Args:
            chunks: List of text chunks
            output_text_dir: Directory to save text files
        """
        os.makedirs(output_text_dir, exist_ok=True)
        
        # Group chunks by file
        files_dict = {}
        for chunk in chunks:
            filename = chunk['file_name']
            if filename not in files_dict:
                files_dict[filename] = []
            files_dict[filename].append(chunk)
        
        # Save each file
        for filename, file_chunks in files_dict.items():
            base_name = os.path.splitext(filename)[0]
            text_path = os.path.join(output_text_dir, f"{base_name}_extracted.txt")
            
            with open(text_path, 'w', encoding='utf-8') as f:
                for chunk in file_chunks:
                    f.write(f"=== Pages {chunk['page_range']} ===\n\n")
                    f.write(chunk['text'])
                    f.write("\n\n" + "="*50 + "\n\n")
            
            print(f"  ✓ Saved text to: {text_path}")

    # ============ Main Build Process ============
    
    async def build(
        self, 
        force_rebuild: bool = False,
        save_texts: bool = True
    ) -> chromadb.Collection:
        """
        Main function to build the ChromaDB database from PDFs.
        
        Args:
            force_rebuild: If True, rebuild even if database exists
            save_texts: If True, save extracted text files for review
            
        Returns:
            chromadb.Collection: The created/loaded collection
        """
        # Check if database already exists
        if os.path.exists(self.output_dir) and not force_rebuild:
            print(f"✓ Database already exists at '{self.output_dir}'")
            print("  Use force_rebuild=True to recreate it")
            
            chromadb_version = chromadb.__version__
            if chromadb_version.startswith('0.4'):
                client = chromadb.PersistentClient(path=self.output_dir)
            else:
                from chromadb.config import Settings
                client = chromadb.PersistentClient(
                    path=self.output_dir,
                    settings=Settings(anonymized_telemetry=False)
                )
            
            collection = client.get_collection(name=self.collection_name)
            print(f"  Loaded collection with {collection.count()} documents")
            return collection
        
        # Check data directory
        if not os.path.exists(self.data_dir):
            raise FileNotFoundError(f"Data directory '{self.data_dir}' not found")
        
        print(f"\n{'='*60}")
        print(f"BUILDING PDF-TO-TEXT CHROMADB FROM: {self.data_dir}")
        print(f"{'='*60}")
        
        # Find PDF files
        pdf_files = [
            os.path.join(self.data_dir, f) 
            for f in os.listdir(self.data_dir) 
            if f.lower().endswith('.pdf')
        ]
        
        print(f"\nFound {len(pdf_files)} PDF file(s)")
        
        if not pdf_files:
            raise ValueError(f"No PDF files found in '{self.data_dir}'")
        
        # Process all PDFs
        all_chunks = []
        for pdf_path in pdf_files:
            pdf_chunks = await self.process_pdf_file(pdf_path)
            all_chunks.extend(pdf_chunks)
        
        if not all_chunks:
            raise ValueError("No valid text extracted from PDFs")
        
        print(f"\n✓ Total text chunks created: {len(all_chunks)}")
        
        # Optional: Save text files
        if save_texts:
            print(f"\n📝 Saving extracted text files...")
            self.save_text_files(all_chunks)
        
        # Create ChromaDB
        collection = self.setup_chromadb(all_chunks)
        
        print(f"\n{'='*60}")
        print(f"✓ DATABASE BUILD COMPLETE!")
        print(f"  Location: {self.output_dir}")
        print(f"  Collection: {self.collection_name}")
        print(f"  Documents: {collection.count()}")
        print(f"{'='*60}\n")
        
        return collection


# ============ Standalone Execution ============

async def main():
    """Main function for standalone execution."""
    
    # Configuration
    DATA_DIR = "data"  # Put your PDF files here
    OUTPUT_DIR = "chroma_db_pdf_text"
    COLLECTION_NAME = "pdf_text_rag"
    
    # Choose embedding model:
    # - "sentence-transformers/all-MiniLM-L6-v2" (general purpose, fast)
    # - "sentence-transformers/all-mpnet-base-v2" (better quality, slower)
    # - "path/to/local/model" (custom model)
    #EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
    SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
    EMBEDDING_MODEL = os.path.join(SCRIPT_DIR, "models", "biobert_git")
    print(f"Using model from: {EMBEDDING_MODEL}")
    # Pages per chunk (1 = one page per chunk, 2 = combine every 2 pages, etc.)
    CHUNK_PAGES = 1
    
    try:
        # Create builder
        builder = PDFTextChromaBuilder(
            data_dir=DATA_DIR,
            output_dir=OUTPUT_DIR,
            collection_name=COLLECTION_NAME,
            embedding_model=EMBEDDING_MODEL,
            chunk_pages=CHUNK_PAGES
        )
        
        # Build database (save_texts=True will create text files for review)
        collection = await builder.build(force_rebuild=True, save_texts=True)
        
        print("\n✅ Success! Your text-based ChromaDB is ready for semantic search.")
        print(f"\nExtracted text files saved in: extracted_texts/")
        print(f"\nTo use in your application:")
        print(f"  from langchain_chroma import Chroma")
        print(f"  from langchain_community.embeddings import HuggingFaceEmbeddings")
        print(f"  ")
        print(f"  embeddings = HuggingFaceEmbeddings(model_name='{EMBEDDING_MODEL}')")
        print(f"  vector_store = Chroma(")
        print(f"      persist_directory='{OUTPUT_DIR}',")
        print(f"      collection_name='{COLLECTION_NAME}',")
        print(f"      embedding_function=embeddings")
        print(f"  )")
        print(f"  ")
        print(f"  # Semantic search")
        print(f"  results = vector_store.similarity_search('your query', k=3)")
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())