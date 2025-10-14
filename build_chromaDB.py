"""
ChromaDB Builder - Standalone Script
Creates a ChromaDB vector database from PDFs and CSVs using multimodal processing.
Can be used standalone or imported into other projects.

Compatible with ChromaDB 0.4.x and 1.x+

Requirements:
    pip install chromadb langchain-community sentence-transformers torch pandas PyMuPDF aiohttp python-dotenv
    
    Note: For ChromaDB, use either:
    - chromadb==0.4.22 (older, stable)
    - chromadb>=1.0.0 (latest)

Usage:
    # Standalone
    python build_chromadb.py
    
    # As module
    from build_chromadb import ChromaDBBuilder
    builder = ChromaDBBuilder(data_dir="my_data", output_dir="my_db")
    await builder.build()
"""

import os
import base64
import asyncio
import aiohttp
import fitz  # PyMuPDF
import pandas as pd
import chromadb
from uuid import uuid4
from dotenv import load_dotenv
from langchain_community.embeddings import HuggingFaceEmbeddings
from typing import List, Dict, Optional



class ChromaDBBuilder:
    """Builds a ChromaDB vector database from PDFs and CSVs with multimodal processing."""
    
    def __init__(
        self,
        data_dir: str = "data",
        output_dir: str = "chroma_db_multimodal",
        collection_name: str = "multimodal_rag",
        embedding_model: str = "C:/Users/shashwat.pandey/Desktop/saheli/laptop-excel/models/biobert_git",   
        api_key: Optional[str] = None,
        llm_url: str = "https://cloud.olakrutrim.com/v1/chat/completions"
    ):
        """
        Initialize the ChromaDB Builder.
        Args:
            data_dir: Directory containing PDF and CSV files to process
            output_dir: Directory where ChromaDB will be created
            collection_name: Name for the ChromaDB collection
            embedding_model: HuggingFace model name for embeddings
            api_key: Bearer token for LLM API (if None, loads from .env)
            llm_url: URL endpoint for the LLM API
        """
        self.data_dir = data_dir
        self.output_dir = output_dir
        self.collection_name = collection_name
        self.embedding_model = embedding_model
        self.llm_url = llm_url
        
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

    # ============ PDF Processing ============
    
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

    async def get_image_description(
        self, 
        session: aiohttp.ClientSession, 
        base64_image: str, 
        page_num: int, 
        filename: str
    ) -> Optional[Dict]:
        """Get text/description for a single PDF page image using LLM."""
        payload = {
            "model": "Gemma-3-27B-IT",
            "messages": [{
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": """Extract all readable text from the provided image. If no text is present or the text is illegible, 
                        describe the image. Pay special attention to flowcharts and tables, providing a detailed description 
                        of their content, structure, and relationships. Maintain the original formatting like paragraphs 
                        and lists in the output. Do not include any conversational text."""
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
                    description = result.get('choices', [{}])[0].get('message', {}).get('content', '')
                    print(f"    ✓ Processed page {page_num}")
                    return {
                        "page_num": page_num,
                        "description": description.strip(),
                        "image_base64": base64_image,
                        "file_name": filename
                    }
                else:
                    print(f"    ✗ Error on page {page_num}: HTTP {response.status}")
                    return None
        except Exception as e:
            print(f"    ✗ Exception on page {page_num}: {e}")
            return None

    async def process_pdf_file(self, pdf_path: str) -> List[Dict]:
        """Process a single PDF file into chunks (one per page)."""
        print(f"\n📄 Processing PDF: {os.path.basename(pdf_path)}")
        images = self.pdf_to_images(pdf_path)
        if not images:
            return []
        
        filename = os.path.basename(pdf_path)
        async with aiohttp.ClientSession() as session:
            tasks = [
                self.get_image_description(session, self.image_to_base64(pix), i + 1, filename)
                for i, pix in enumerate(images)
            ]
            results = await asyncio.gather(*tasks)
        
        return [res for res in results if res]

    # ============ CSV Processing ============
    
    def process_csv_file(self, csv_path: str) -> Optional[Dict]:
        """Process a single CSV file into one chunk."""
        try:
            df = pd.read_csv(csv_path)
            csv_content = df.to_string()
            filename = os.path.basename(csv_path)
            print(f"\n📊 Processed CSV: {filename}")
            return {
                "description": csv_content,
                "file_name": filename
            }
        except Exception as e:
            print(f"\n✗ Error processing CSV '{csv_path}': {e}")
            return None

    # ============ ChromaDB Setup ============
    
    def setup_chromadb(self, chunks: List[Dict]) -> chromadb.Collection:
        """Create and populate ChromaDB with processed chunks."""
        print(f"\n🗄️  Setting up ChromaDB at: {self.output_dir}")
        
        # Check ChromaDB version and use appropriate API
        import chromadb
        chromadb_version = chromadb.__version__
        print(f"  Using ChromaDB version: {chromadb_version}")
        
        # Version compatibility: 0.4.x vs 1.x+
        if chromadb_version.startswith('0.4'):
            client = chromadb.PersistentClient(path=self.output_dir)
        else:
            # ChromaDB 1.x uses Settings
            from chromadb.config import Settings
            client = chromadb.PersistentClient(
                path=self.output_dir,
                settings=Settings(anonymized_telemetry=False)
            )
        
        collection = client.get_or_create_collection(name=self.collection_name)

        # Prepare data
        documents = [chunk['description'] for chunk in chunks]
        metadatas = []
        for chunk in chunks:
            meta = {"file_name": chunk["file_name"]}
            if "page_num" in chunk:
                meta["page_num"] = chunk["page_num"]
            if "image_base64" in chunk:
                meta["image_base64"] = chunk["image_base64"]
            metadatas.append(meta)
        
        ids = [str(uuid4()) for _ in chunks]

        # Generate embeddings
        print(f"  Generating embeddings for {len(documents)} documents...")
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

    # ============ Main Build Process ============
    
    async def build(self, force_rebuild: bool = False) -> chromadb.Collection:
        """
        Main function to build the ChromaDB database.
        
        Args:
            force_rebuild: If True, rebuild even if database exists
            
        Returns:
            chromadb.Collection: The created/loaded collection
        """
        # Check if database already exists
        if os.path.exists(self.output_dir) and not force_rebuild:
            print(f"✓ Database already exists at '{self.output_dir}'")
            print("  Use force_rebuild=True to recreate it")
            
            # Version-compatible loading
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
        print(f"BUILDING CHROMADB FROM: {self.data_dir}")
        print(f"{'='*60}")
        
        # Find files
        pdf_files = [
            os.path.join(self.data_dir, f) 
            for f in os.listdir(self.data_dir) 
            if f.lower().endswith('.pdf')
        ]
        csv_files = [
            os.path.join(self.data_dir, f) 
            for f in os.listdir(self.data_dir) 
            if f.lower().endswith('.csv')
        ]
        
        print(f"\nFound {len(pdf_files)} PDF(s) and {len(csv_files)} CSV(s)")
        
        # Process all files
        all_chunks = []
        
        # Process PDFs
        for pdf_path in pdf_files:
            pdf_chunks = await self.process_pdf_file(pdf_path)
            all_chunks.extend(pdf_chunks)
        
        # Process CSVs
        for csv_path in csv_files:
            csv_chunk = self.process_csv_file(csv_path)
            if csv_chunk:
                all_chunks.append(csv_chunk)
        
        if not all_chunks:
            raise ValueError("No valid documents to process")
        
        print(f"\n✓ Total chunks created: {len(all_chunks)}")
        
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
    DATA_DIR = "data"
    OUTPUT_DIR = "chroma_db_multimodal"
    COLLECTION_NAME = "multimodal_rag"
    
    # You can change the embedding model here
    # EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"  # Smaller/faster
    #EMBEDDING_MODEL = "laptop-excel/models/biobert_git"  # Medical domain
    # Get absolute path to model directory relative to script location
    import os
    SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
    EMBEDDING_MODEL = os.path.join(SCRIPT_DIR, "models", "biobert_git")
    print(f"Using model from: {EMBEDDING_MODEL}")
    
    try:
        # Create builder
        builder = ChromaDBBuilder(
            data_dir=DATA_DIR,
            output_dir=OUTPUT_DIR,
            collection_name=COLLECTION_NAME,
            embedding_model=EMBEDDING_MODEL
        )
        
        # Build database
        collection = await builder.build(force_rebuild=True)
        
        print("\n✅ Success! Your ChromaDB is ready to use.")
        print(f"\nTo use in your application:")
        print(f"  from langchain_chroma import Chroma")
        print(f"  vector_store = Chroma(")
        print(f"      persist_directory='{OUTPUT_DIR}',")
        print(f"      collection_name='{COLLECTION_NAME}',")
        print(f"      embedding_function=your_embeddings")
        print(f"  )")
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())