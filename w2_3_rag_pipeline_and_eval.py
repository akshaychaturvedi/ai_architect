from litellm import completion
from logger import logger
from pydantic import BaseModel, Field
from w2_1_chunker import Chunker, DataChunk
from w2_2_hybrid_search import HybridSearcher, SearchConfig
import time


class GroundedAnswer(BaseModel):
    answer: str = Field(
        description="Clear, concise answer derived strictly from the provided CONTEXT. If unanswerable, state 'Not found in provided SAP documentation.'"
    )
    citations: list[str] = Field(
        description="Exact sources used, e.g., ['sap_btp_rag_guide.md | Section 3']"
    )
    is_answerable_from_context: bool = Field(
        description="True ONLY if the provided CONTEXT explicitly contains the answer; False otherwise."
    )


class RAGPipeline:
    def __init__(self, filepath):
        self._chunks = Chunker(filepath).chunk_content()
        self._config = SearchConfig()
        self._searcher = HybridSearcher(chunks=self._chunks, config=self._config)

    def _ranked_chunks(self, query) -> list[DataChunk]:

        self._searcher.index()
        ranked_search = self._searcher.search(query=query)
        top_k_chunk_ids = [row[0] for row in ranked_search]

        top_k_chunks = [
            chunk for chunk in self._chunks if chunk.chunk_id in top_k_chunk_ids
        ]

        self._searcher._store.close_qdrant_db()

        return top_k_chunks

    def generate_grounded_answer(self, query: str):
        top_k_chunks = self._ranked_chunks(query)
        
        chunk_text = [ f'Source - {chunk.source} | Section - {chunk.section_title} | Text - {chunk.text}' for chunk in top_k_chunks]
        
        context = f'Question {query} | {chunk_text}'
        
        start_time = time.perf_counter()
        logger.info(f"..........Start time - {start_time}..........")
        
        response = completion(
            model=self._config.completion_model,
            messages=[
                {
                    "role": "system",
                    "content": "Answer ONLY using the provided CONTEXT. Cite the exact Source and Section. If the answer is not in the context, set is_answerable_from_context=False",
                },
                {"role": "user", "content": context},
            ],
            api_base=self._config.embed_api_base,
            response_format=GroundedAnswer,
            temperature=0.0,
        )
        latency = time.perf_counter() - start_time
        logger.info(f"..........Latency: {latency:.3f}s..........")
        
        prompt_tokens = response.usage.prompt_tokens
        completion_tokens = response.usage.completion_tokens
        total_tokens = response.usage.total_tokens
        
        logger.info(f"Tokens: {prompt_tokens} prompt + {completion_tokens} completion = {total_tokens} total")

        return response.choices[0].message.content


queries = [
    "How should an AI agent authenticate to S/4HANA instead of using SAP_ALL?",
    "When should I use SAP HANA Cloud Vector Engine instead of Qdrant?",
    "Why shouldn't we make synchronous REST calls inside MV45AFZZ?",
    "How do I configure SAP Payroll schema IN00 for Indian income tax?",
]


if __name__ == "__main__":
    logger.info("..........Processing started..........")

    pipeline = RAGPipeline(filepath="./sap_btp_rag_guide.md")
    print(pipeline.generate_grounded_answer(query=queries[3]))

