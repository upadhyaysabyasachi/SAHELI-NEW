"""
Build ChromaDB for Diabetes Guidelines
Extends the existing ChromaDB builder to process diabetes_guidelines.pdf
"""

import os
import sys
import asyncio

# Import the existing ChromaDB builder
from build_chromaDB import ChromaDBBuilder

async def build_diabetes_chromadb():
    """
    Build a separate ChromaDB for diabetes guidelines.
    """
    # Configuration
    DATA_DIR = "diabetes_data"  # Create this folder and put diabetes_guidelines.pdf in it
    OUTPUT_DIR = "chroma_db_diabetes"
    COLLECTION_NAME = "diabetes_rag"
    
    # Use the same local model
    SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
    EMBEDDING_MODEL = os.path.join(SCRIPT_DIR, "models", "biobert_git")
    
    print(f"\n{'='*70}")
    print(f"BUILDING DIABETES CHROMADB")
    print(f"{'='*70}")
    print(f"Data Directory: {DATA_DIR}")
    print(f"Output Directory: {OUTPUT_DIR}")
    print(f"Embedding Model: {EMBEDDING_MODEL}")
    print(f"{'='*70}\n")
    
    # Check if diabetes_data directory exists
    if not os.path.exists(DATA_DIR):
        print(f"Creating {DATA_DIR} directory...")
        os.makedirs(DATA_DIR, exist_ok=True)
        print(f"\n⚠️  IMPORTANT: Please place 'diabetes_guidelines.pdf' in the '{DATA_DIR}' folder")
        print(f"   Then run this script again.\n")
        return
    
    # Check if diabetes_guidelines.pdf exists
    pdf_path = os.path.join(DATA_DIR, "diabetes_guidelines.pdf")
    if not os.path.exists(pdf_path):
        print(f"\n⚠️  ERROR: 'diabetes_guidelines.pdf' not found in '{DATA_DIR}'")
        print(f"   Please place the PDF in this directory and run again.\n")
        return
    
    try:
        # Create builder instance
        builder = ChromaDBBuilder(
            data_dir=DATA_DIR,
            output_dir=OUTPUT_DIR,
            collection_name=COLLECTION_NAME,
            embedding_model=EMBEDDING_MODEL
        )
        
        # Build database
        print("\nStarting ChromaDB build process...")
        collection = await builder.build(force_rebuild=True)
        
        print(f"\n{'='*70}")
        print(f"✅ DIABETES CHROMADB BUILD COMPLETE!")
        print(f"{'='*70}")
        print(f"  Database Location: {OUTPUT_DIR}")
        print(f"  Collection Name: {COLLECTION_NAME}")
        print(f"  Total Documents: {collection.count()}")
        print(f"{'='*70}\n")
        
        print("Next steps:")
        print("1. The diabetes vector database is ready at:", OUTPUT_DIR)
        print("2. The main.py already uses this database when 'diabetes' condition is selected")
        print("3. Run the Streamlit app: streamlit run main.py")
        print(f"{'='*70}\n")
        
    except Exception as e:
        print(f"\n❌ Error building diabetes ChromaDB: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    print("\n" + "="*70)
    print("SAHELI - Diabetes ChromaDB Builder")
    print("="*70 + "\n")
    
    asyncio.run(build_diabetes_chromadb())