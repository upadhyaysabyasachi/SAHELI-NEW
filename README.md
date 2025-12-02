# System Workflow

## Overview
This system implements a multi-stage RAG (Retrieval Augmented Generation) pipeline with semantic search and multimodal analysis.
1. main-api: It contains clean working code without any loggers
2. laptop-api-logger: It's the same code but with logging on almost each step to track progess of project as well as its output.

## Architecture Flowchart
```mermaid
flowchart TD
    A[Language Selection]
    A --> B[Initial Assessment]
    B --> C[Excel Database Lookup]
    
    C --> D[Query Augmentation]
    D --> |Combine: Assessment + Excel Data| E[Generate Initial RAG Query]
    
    E --> F[LLM Call: Query Optimization]
    F --> |Rewrite for Better Semantics| G[Optimized Search Query]
    
    G --> H[Similarity Search in Vector DB]
    H --> I{Results Found?}
    
    I --> |No| J[Return Default Response]
    I --> |Yes| K[Retrieve Similar Images]
    
    K --> L[Multimodal LLM Analysis]
    L --> |Process Each Image| M[Extract Information from Images]
    
    M --> N[Aggregate All Responses]
    N --> O[Concatenate: Assessment + Excel + RAG + Image Analysis]
    
    O --> P[Final LLM Call]
    P --> |Generate Response| Q[Structured Output]
    
    Q --> End([Return to User])
    J --> End
```

## Detailed Process Steps

### 1. **Language Selection**
- User selects preferred language
- Sets context for entire conversation

### 2. **Initial Assessment**
- Collect user information and requirements
- Extract key data points for processing

### 3. **Excel Database Lookup**
- Query structured data from Excel sheets
- Retrieve relevant baseline information

### 4. **Query Augmentation**
- Combine initial assessment data with Excel lookup results
- Create enriched context for RAG query

### 5. **LLM Query Optimization**
- **Input:** Raw augmented query
- **Process:** LLM rewrites query for better semantic search
- **Output:** Optimized search query with improved relevance

### 6. **Similarity Search**
- Perform vector similarity search in database
- Retrieve top-k most relevant document chunks
- Each PDF page stored as image to preserve visual elements

### 7. **Multimodal Image Analysis**
- **For each similar image found:**
  - LLM analyzes visual content (flowcharts, diagrams, tables)
  - Extracts textual and structural information
  - Preserves context from pictorial representations

### 8. **Response Aggregation**
- Concatenate all information sources:
  - Initial assessment data
  - Excel lookup results
  - RAG search results
  - Multimodal image analysis outputs
- Apply predefined prompt template

### 9. **Final Response Generation**
- **Input:** Complete augmented query with all context
- **Process:** Final LLM call with comprehensive data
- **Output:** Coherent, contextual response to user

## Data Flow
```
User Input 
    ↓
[Language + Assessment + Excel Data]
    ↓
Query Augmentation
    ↓
LLM Optimization
    ↓
Vector Search → Images
    ↓
Multimodal Analysis (Parallel LLM Calls)
    ↓
Aggregation
    ↓
Final LLM → Response
```

Added new line
