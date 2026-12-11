from typing import Literal, TypedDict
from langchain_core.documents import Document
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field

from config import get_llm
# Importe ou reutilize as funções que você já tem no ask.py
# (retrieve_cosine, retrieve_bm25, reciprocal_rank_fusion, format_docs)

MAX_ATTEMPTS = 3  # 1 busca inicial + até 2 reformulações


# --- 1. Estado compartilhado entre os nós ---
class CorrectiveRAGState(TypedDict):
    original_question: str
    search_query: str
    tried_queries: list[str]
    documents: list[Document]
    relevant_docs: list[Document]
    grade_feedback: str
    attempts: int
    answer: str


# --- 2. Schema Pydantic para o avaliador ---
class BatchGrade(BaseModel):
    relevant_indices: list[int] = Field(
        description="Lista dos números (1-based) dos trechos que realmente ajudam a responder à pergunta. Lista vazia se nenhum servir."
    )
    feedback: str = Field(
        description="Se nenhum trecho servir, explique brevemente o que faltou para orientar a nova busca."
    )


# --- 3. Prompts dos nós ---
GRADER_PROMPT = ChatPromptTemplate.from_messages([
    (
        "system",
        """Você é um avaliador rigoroso de recuperação (RAG).
Analise a pergunta do usuário e os trechos recuperados.
Marque um trecho como relevante APENAS se ele contiver informação concreta para responder à pergunta.
Se nenhum trecho servir, retorne relevant_indices vazio e diga exatamente o que faltou no campo feedback.""",
    ),
    ("human", "Pergunta: {question}\n\nTrechos recuperados:\n{docs}"),
])

REWRITER_PROMPT = ChatPromptTemplate.from_messages([
    (
        "system",
        """Você é um especialista em reformulação de consultas para busca híbrida (vetorial + BM25).
A busca anterior não trouxe documentos úteis. Reescreva a consulta para aumentar a chance de encontrar a resposta na base técnica.

Regras:
- Use sinônimos, termos técnicos mais precisos ou palavras-chave que costumam aparecer em documentação oficial.
- NÃO repita nenhuma consulta já tentada.
- Retorne APENAS a nova consulta de busca, sem explicações nem aspas.""",
    ),
    (
        "human",
        "Pergunta original: {original_question}\n"
        "Consultas já tentadas: {tried_queries}\n"
        "Motivo da falha anterior: {feedback}\n\n"
        "Nova consulta:",
    ),
])

GENERATION_PROMPT = ChatPromptTemplate.from_messages([
    (
        "system",
        """Você é um assistente de documentação técnica.
Responda usando APENAS os trechos fornecidos no CONTEXTO abaixo.
Cite a fonte exata no formato [arquivo | Trecho N] ao lado de cada afirmação.

CONTEXTO:
{context}""",
    ),
    ("human", "{question}"),
])


# --- 4. Construção do Grafo ---
def build_corrective_rag(hybrid_search_fn, format_docs_fn):
    llm = get_llm()
    grader_chain = GRADER_PROMPT | llm.with_structured_output(BatchGrade)
    rewriter_chain = REWRITER_PROMPT | llm | StrOutputParser()
    generation_chain = GENERATION_PROMPT | llm | StrOutputParser()

    def retrieve(state: CorrectiveRAGState) -> dict:
        query = state["search_query"]
        attempt = state["attempts"] + 1
        print(f"\n[Tentativa {attempt}/{MAX_ATTEMPTS}] Buscando por: '{query}'")

        docs = hybrid_search_fn(query)
        return {
            "documents": docs,
            "attempts": attempt,
            "tried_queries": state["tried_queries"] + [query],
        }

    def grade_documents(state: CorrectiveRAGState) -> dict:
        docs = state["documents"]
        if not docs:
            return {
                "relevant_docs": [],
                "grade_feedback": "A busca retornou zero documentos acima do threshold.",
            }

        formatted = format_docs_fn(docs)
        result: BatchGrade = grader_chain.invoke({
            "question": state["original_question"],
            "docs": formatted,
        })

        # Proteção contra índices fora do intervalo
        approved = [
            docs[i - 1]
            for i in dict.fromkeys(result.relevant_indices)
            if 1 <= i <= len(docs)
        ]

        print(f"[Grader] Aprovados: {len(approved)}/{len(docs)} | Feedback: {result.feedback}")
        return {
            "relevant_docs": approved,
            "grade_feedback": result.feedback,
        }

    def rewrite_query(state: CorrectiveRAGState) -> dict:
        new_query = rewriter_chain.invoke({
            "original_question": state["original_question"],
            "tried_queries": ", ".join(f"'{q}'" for q in state["tried_queries"]),
            "feedback": state["grade_feedback"],
        }).strip()

        print(f"[Rewriter] Nova query gerada: '{new_query}'")
        return {"search_query": new_query}

    def generate(state: CorrectiveRAGState) -> dict:
        answer = generation_chain.invoke({
            "context": format_docs_fn(state["relevant_docs"]),
            "question": state["original_question"],
        })
        return {"answer": answer}

    def fallback(state: CorrectiveRAGState) -> dict:
        return {
            "answer": "Não encontrei evidências sobre isso nos documentos indexados."
        }

    def route_after_grading(
        state: CorrectiveRAGState,
    ) -> Literal["generate", "rewrite_query", "fallback"]:
        if state["relevant_docs"]:
            return "generate"
        if state["attempts"] >= MAX_ATTEMPTS:
            return "fallback"
        return "rewrite_query"

    builder = StateGraph(CorrectiveRAGState)
    builder.add_node("retrieve", retrieve)
    builder.add_node("grade_documents", grade_documents)
    builder.add_node("rewrite_query", rewrite_query)
    builder.add_node("generate", generate)
    builder.add_node("fallback", fallback)

    builder.add_edge(START, "retrieve")
    builder.add_edge("retrieve", "grade_documents")
    builder.add_conditional_edges(
        "grade_documents",
        route_after_grading,
        {
            "generate": "generate",
            "rewrite_query": "rewrite_query",
            "fallback": "fallback",
        },
    )
    builder.add_edge("rewrite_query", "retrieve")
    builder.add_edge("generate", END)
    builder.add_edge("fallback", END)

    return builder.compile()