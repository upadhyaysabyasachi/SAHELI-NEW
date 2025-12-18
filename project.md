saheli-laptop/
├── main.py                          # Updated with condition selection
├── diabetes_app_en.py               # English diabetes app
├── diabetes_app_ta.py               # Tamil diabetes app
├── diabetes_protocols.py            # Diabetes logic & protocols
├── diabetes_csv_reader.py           # CSV data reader
├── build_diabetes_chromadb.py       # ChromaDB builder for diabetes
│
├── english_app.py                   # Existing anemia app (English)
├── tamil_app.py                     # Existing anemia app (Tamil)
├── anemia_preg.py                   # Existing anemia protocols
├── anemia_non_preg.py              # Existing anemia protocols
├── app_helpers.py                   # Shared helper functions
├── prompts.py                       # Prompt templates
│
├── chroma_db_multimodal/           # Existing anemia vector DB
├── chroma_db_diabetes/             # New diabetes vector DB
│
├── diabetes_data/                   # New folder for diabetes PDF
│   └── diabetes_guidelines.pdf
│
└── models/
    └── biobert_git/                # BioBERT embedding model