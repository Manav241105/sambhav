import os
import glob
from pathlib import Path
from typing import List

# Setup Langchain and HuggingFace warnings suppression
os.environ["TOKENIZERS_PARALLELISM"] = "false"

from langchain_community.document_loaders import DirectoryLoader, TextLoader, UnstructuredMarkdownLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings

class RAGService:
    def __init__(self, db_path: str = "./rag_db", data_path: str = "./rag_data"):
        self.db_path = db_path
        self.data_path = data_path
        
        # We use a fast, lightweight sentence transformer for local embeddings
        print("[RAG] Initialising Embedding Model (all-MiniLM-L6-v2)...")
        self.embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
        
        print(f"[RAG] Connecting to ChromaDB at {self.db_path}...")
        self.vector_store = Chroma(
            collection_name="autopredict_knowledge",
            embedding_function=self.embeddings,
            persist_directory=self.db_path
        )
        print("[RAG] Service Ready.")

    def ingest_documents(self):
        """
        Reads all markdown and text files from the rag_data directory,
        splits them into manageable chunks, and ingests them into ChromaDB.
        """
        if not os.path.exists(self.data_path):
            os.makedirs(self.data_path, exist_ok=True)
            print(f"[RAG] Created {self.data_path}. Please add your manuals here.")
            return 0

        # Find documents manually for simplicity (we'll support .md and .txt)
        files = glob.glob(os.path.join(self.data_path, "**", "*.md"), recursive=True) + \
                glob.glob(os.path.join(self.data_path, "**", "*.txt"), recursive=True)

        if not files:
            print("[RAG] No documents found to ingest.")
            return 0

        print(f"[RAG] Loading {len(files)} documents from {self.data_path}...")
        documents = []
        for file in files:
            try:
                if file.endswith('.md'):
                    loader = UnstructuredMarkdownLoader(file)
                else:
                    loader = TextLoader(file, encoding='utf-8')
                documents.extend(loader.load())
            except Exception as e:
                print(f"[RAG] Failed to load {file}: {e}")

        if not documents:
            return 0

        # Split text into chunks to fit within LLM context window effectively
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200,
            separators=["\n\n", "\n", ".", " ", ""]
        )
        
        chunks = text_splitter.split_documents(documents)
        print(f"[RAG] Split into {len(chunks)} chunks. Vectorising...")

        # Add to ChromaDB
        self.vector_store.add_documents(chunks)
        print("[RAG] Ingestion complete.")
        return len(chunks)

    def get_context(self, query: str, top_k: int = 3) -> str:
        """
        Searches the vector database for the top_k most relevant chunks.
        Returns a single string combining the context.
        """
        try:
            results = self.vector_store.similarity_search(query, k=top_k)
            if not results:
                return "No official manuals found for this query."

            context_texts = []
            for i, doc in enumerate(results):
                source = Path(doc.metadata.get("source", "Unknown")).name
                context_texts.append(f"--- Document: {source} ---\n{doc.page_content}\n")
            
            return "\n".join(context_texts)
        except Exception as e:
            print(f"[RAG] Query Error: {e}")
            return "Failed to retrieve context."

# Singleton instance
rag_service = RAGService()

# For running ingestion manually:
if __name__ == "__main__":
    rag_service.ingest_documents()
