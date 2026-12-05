import shutil
from pathlib import Path
from langchain_chroma import Chroma
from langchain_community.document_loaders import DirectoryLoader, TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from config import CHROMA_DIR, get_embeddings

def ingest() -> None:
    loader = DirectoryLoader(
        "docs",
        glob="**/*.md",
        loader_cls=TextLoader,
        loader_kwargs={"encoding": "utf-8"},
    )
    documents = loader.load()

    if not documents:
        raise ValueError("Nenhum arquivo .md encontrado na pasta docs/.")

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=800,
        chunk_overlap=150,
        add_start_index=True,
    )
    chunks = splitter.split_documents(documents)

    if Path(CHROMA_DIR).exists():
        shutil.rmtree(CHROMA_DIR)

    Chroma.from_documents(
        documents=chunks,
        embedding=get_embeddings(),
        persist_directory=CHROMA_DIR,
    )
    print(f"Indexação concluída: {len(documents)} arquivos -> {len(chunks)} chunks.")

if __name__ == "__main__":
    ingest()