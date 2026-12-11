import re
import unicodedata
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.runnables import RunnableLambda
from rank_bm25 import BM25Okapi
from config import CHROMA_DIR, get_embeddings
from crag_graph import build_corrective_rag

MIN_SIMILARITY = 0.35
RRF_K = 60

PT_STOPWORDS = {
    "a", "as", "o", "os", "um", "uma", "uns", "umas", "de", "do", "da", "dos", "das",
    "em", "no", "na", "nos", "nas", "por", "para", "com", "sem", "sob", "sobre",
    "e", "ou", "mas", "que", "se", "ao", "aos", "como", "qual", "quais", "quando",
    "onde", "quem", "porque", "eu", "voce", "ele", "ela", "nos", "eles",
    "meu", "minha", "seu", "sua", "esse", "essa", "isso", "este", "esta", "isto",
    "tem", "ter", "eh", "sao", "ser", "estao", "foi", "vai",
}


def tokenize_pt(text: str) -> list[str]:
    normalized = unicodedata.normalize("NFKD", text.lower())
    no_accents = "".join(ch for ch in normalized if not unicodedata.combining(ch))
    tokens = re.findall(r"[a-z0-9]+", no_accents)
    return [tok for tok in tokens if tok not in PT_STOPWORDS and len(tok) > 1]


def doc_key(doc: Document) -> tuple[str, int, str]:
    """Chave única para casar o mesmo chunk entre Chroma e BM25."""
    return (
        str(doc.metadata.get("source", "")),
        int(doc.metadata.get("start_index", -1)),
        doc.page_content,
    )


class BM25Index:
    def __init__(self, docs: list[Document]) -> None:
        self.docs = docs
        tokenized_corpus = [tokenize_pt(doc.page_content) for doc in docs]
        self.bm25 = BM25Okapi(tokenized_corpus)

    @classmethod
    def from_chroma(cls, vector_store: Chroma) -> "BM25Index":
        raw = vector_store.get(include=["documents", "metadatas"])
        texts = raw.get("documents") or []
        metadatas = raw.get("metadatas") or [{} for _ in texts]

        if not texts:
            raise RuntimeError(
                "ChromaDB vazio. Rode 'python ingest.py' antes de iniciar o agente."
            )

        docs = [
            Document(page_content=text, metadata=meta or {})
            for text, meta in zip(texts, metadatas)
        ]
        return cls(docs)

    def search(self, query: str, k: int = 8) -> list[tuple[Document, float]]:
        query_tokens = tokenize_pt(query)
        if not query_tokens:
            return []

        scores = self.bm25.get_scores(query_tokens)
        ranked = sorted(enumerate(scores), key=lambda item: item[1], reverse=True)

        results: list[tuple[Document, float]] = []
        for idx, score in ranked[:k]:
            if score > 0:
                results.append((self.docs[idx], float(score)))
        return results


def format_docs(docs: list[Document]) -> str:
    blocks = []
    for idx, doc in enumerate(docs, start=1):
        source = doc.metadata.get("source", "desconhecido")
        blocks.append(f"[{source} | Trecho {idx}]\n{doc.page_content}")
    return "\n\n---\n\n".join(blocks)


def retrieve_cosine(
    vector_store: Chroma,
    question: str,
    k: int = 8,
    min_similarity: float = MIN_SIMILARITY,
) -> list[Document]:
    results = vector_store.similarity_search_with_score(question, k=k)
    approved: list[Document] = []

    print("\n--- [1] Busca Vetorial (Cosseno) ---")
    for idx, (doc, distance) in enumerate(results, start=1):
        similarity = 1.0 - distance
        passed = similarity >= min_similarity
        status = "APROVADO" if passed else "DESCARTADO"
        source = doc.metadata.get("source", "desconhecido")
        print(f"  [{idx}] sim={similarity:.3f} (dist={distance:.3f}) | {status} | {source}")
        if passed:
            approved.append(doc)

    return approved


def retrieve_bm25(bm25_index: BM25Index, question: str, k: int = 8) -> list[Document]:
    results = bm25_index.search(question, k=k)

    print("\n--- [2] Busca Lexical (BM25) ---")
    if not results:
        print("  (nenhum termo correspondente)")
    for idx, (doc, score) in enumerate(results, start=1):
        source = doc.metadata.get("source", "desconhecido")
        print(f"  [{idx}] bm25={score:.3f} | {source}")

    return [doc for doc, _ in results]


def reciprocal_rank_fusion(
    rankings: list[list[Document]],
    top_k: int = 4,
    k_const: int = RRF_K,
) -> list[Document]:
    fused_scores: dict[tuple[str, int, str], float] = {}
    docs_by_key: dict[tuple[str, int, str], Document] = {}

    for ranking in rankings:
        for rank, doc in enumerate(ranking, start=1):
            key = doc_key(doc)
            docs_by_key[key] = doc
            fused_scores[key] = fused_scores.get(key, 0.0) + 1.0 / (k_const + rank)

    ordered = sorted(fused_scores.items(), key=lambda item: item[1], reverse=True)

    print("\n--- [3] Ranking Final (RRF) ---")
    final_docs: list[Document] = []
    for idx, (key, rrf_score) in enumerate(ordered[:top_k], start=1):
        doc = docs_by_key[key]
        source = doc.metadata.get("source", "desconhecido")
        print(f"  [{idx}] rrf={rrf_score:.4f} | {source}")
        final_docs.append(doc)

    return final_docs


def build_rag_chain():
    vector_store = Chroma(
        persist_directory=CHROMA_DIR,
        embedding_function=get_embeddings(),
    )
    bm25_index = BM25Index.from_chroma(vector_store)

    def hybrid_search(query: str) -> list[Document]:
        cosine_docs = retrieve_cosine(vector_store, query, k=8)
        bm25_docs = retrieve_bm25(bm25_index, query, k=8)
        return reciprocal_rank_fusion([cosine_docs, bm25_docs], top_k=4)

    crag_graph = build_corrective_rag(hybrid_search, format_docs)

    def run_crag(question: str) -> str:
        result = crag_graph.invoke(
            {
                "original_question": question,
                "search_query": question,
                "tried_queries": [],
                "documents": [],
                "relevant_docs": [],
                "grade_feedback": "",
                "attempts": 0,
                "answer": "",
            },
            config={"recursion_limit": 12},
        )
        return result["answer"]

    return RunnableLambda(run_crag), vector_store


if __name__ == "__main__":
    rag_chain, _ = build_rag_chain()

    while True:
        question = input("\nPergunta (ou 'sair'): ").strip()
        if question.lower() == "sair":
            break

        answer = rag_chain.invoke(question)
        print(f"\nResposta:\n{answer}")