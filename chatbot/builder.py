import os
import json

# Python 3.14 + Pydantic V1 Patch
try:
    import pydantic.v1.fields
    import typing
    _old_set = pydantic.v1.fields.ModelField._set_default_and_type
    def _patched_set(self):
        try:
            _old_set(self)
        except Exception:
            self.type_ = typing.Any
            self.outer_type_ = typing.Any
            self.annotation = typing.Any
            self.required = False
            self.allow_none = True
    pydantic.v1.fields.ModelField._set_default_and_type = _patched_set
except ImportError:
    pass

from langchain_core.documents import Document
from langchain_core.documents import Document
from langchain_community.vectorstores import Chroma
from langchain_huggingface import HuggingFaceEmbeddings

# Configuration
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
KNOWLEDGE_DIR = os.path.join(BASE_DIR, 'knowledge')
DB_DIR = os.path.join(BASE_DIR, 'db')

def load_json_knowledge():
    """Reads all modular JSON files and converts them into text chunks."""
    documents = []
    
    if not os.path.exists(KNOWLEDGE_DIR):
        print(f"Knowledge directory not found: {KNOWLEDGE_DIR}")
        return documents

    for filename in os.listdir(KNOWLEDGE_DIR):
        if filename.endswith('.json'):
            filepath = os.path.join(KNOWLEDGE_DIR, filename)
            with open(filepath, 'r', encoding='utf-8') as f:
                try:
                    data = json.load(f)
                    
                    # Handle both list of dicts and single dict formats
                    if isinstance(data, list):
                        for item in data:
                            text_content = " | ".join([f"{k}: {v}" for k, v in item.items() if isinstance(v, str)])
                            doc = Document(page_content=text_content, metadata={"source": filename})
                            documents.append(doc)
                    elif isinstance(data, dict):
                        # Some dictionaries might have nested dicts or lists
                        for key, value in data.items():
                            if isinstance(value, str):
                                doc = Document(page_content=f"{key.replace('_', ' ').title()}: {value}", metadata={"source": filename})
                                documents.append(doc)
                            elif isinstance(value, list):
                                list_text = ", ".join(str(v) for v in value)
                                doc = Document(page_content=f"{key.replace('_', ' ').title()}: {list_text}", metadata={"source": filename})
                                documents.append(doc)
                            elif isinstance(value, dict):
                                dict_text = " | ".join(f"{k}: {v}" for k, v in value.items())
                                doc = Document(page_content=f"{key.replace('_', ' ').title()}: {dict_text}", metadata={"source": filename})
                                documents.append(doc)
                except Exception as e:
                    print(f"Error parsing {filename}: {e}")
                    
    return documents

def build_vector_db():
    """Initializes embeddings, creates ChromaDB, and persists data."""
    print("Initializing embedding model (all-MiniLM-L6-v2) - CPU optimized...")
    embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
    
    print("Loading knowledge documents...")
    docs = load_json_knowledge()
    
    if not docs:
        print("No documents found to parse.")
        return

    print(f"Loaded {len(docs)} knowledge chunks. Building ChromaDB...")
    
    # Create and persist the Chroma database
    vectorstore = Chroma.from_documents(
        documents=docs,
        embedding=embeddings,
        persist_directory=DB_DIR
    )
    vectorstore.persist()
    print(f"Success! Vector database stored locally at: {DB_DIR}")

if __name__ == "__main__":
    build_vector_db()
