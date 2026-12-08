import time

from config.chunk_config import ChunkingConfig
from config.logger import logger
from f02_chunker.chunker import Chunker, DataChunk
from f04_search.searcher import HybridSearcher, SearchConfig
from litellm import completion
from pydantic import BaseModel, Field


class GroundedAnswer(BaseModel):
    answer: str = Field(
        description="Clear, concise answer derived strictly from the provided CONTEXT. If unanswerable, state 'Not found in provided SAP documentation. Do not deviate from the instructions.'"
    )
    citations: list[str] = Field(
        description="Exact sources used, e.g., ['sap_btp_rag_guide.md | Section 3']"
    )
    is_answerable_from_context: bool = Field(
        description="True ONLY if the provided CONTEXT explicitly contains the answer; False otherwise."
    )


class JudgeEvaluation(BaseModel):
    faithfulness_score: int = Field(
        ge=1,
        le=5,
        description="1 = completely hallucinated/unsupported by context; 5 = 100% of claims are directly supported by the retrieved context."
    )
    relevance_score: int = Field(
        ge=1,
        le=5,
        description="1 = fails to answer the user question; 5 = directly and completely answers the user question.",
    )
    unsupported_claims: list[str] = Field(
        description="List any specific claims in the answer that are NOT found in the retrieved context. Empty list if none."
    )
    reasoning: str = Field(description="One-sentence justification for the scores.")


class RAGPipeline:
    def __init__(self, folder_path: str, mode: str = "Hybrid"):
        self._chunks = Chunker(
            folder_path=folder_path, config=ChunkingConfig()
        ).generate_file_chunks()
        self._config = SearchConfig()
        self._searcher = HybridSearcher(
            chunks=self._chunks, config=self._config, mode=mode
        )
        self._searcher.index()

    def _ranked_chunks(self, query) -> list[DataChunk]:

        ranked_search = self._searcher.search(query=query)
        chunks_by_id = {chunk.chunk_id: chunk for chunk in self._chunks}
        
        return [
            chunks_by_id[point_id]
            for point_id, score in ranked_search
            if point_id in chunks_by_id
        ]

    def generate_grounded_answer(self, query: str, chunk_text):

        context = f"Question {query} | {chunk_text}"

        start_time = time.perf_counter()
        logger.info(f"Start time - {start_time}")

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
        logger.info(f"Latency: {latency:.3f}s")

        prompt_tokens = response.usage.prompt_tokens
        completion_tokens = response.usage.completion_tokens
        total_tokens = response.usage.total_tokens

        logger.info(
            f"Tokens: {prompt_tokens} prompt + {completion_tokens} completion = {total_tokens} total"
        )

        parsed_response = GroundedAnswer.model_validate_json(
            response.choices[0].message.content
        )
        return parsed_response

    def run_pipeline(self, queries: list) -> list:
        results = []
        for i, query in enumerate(queries):
            top_k_chunks = self._ranked_chunks(query)

            chunk_text = "\n\n".join(
                [
                    f"Source - {chunk.metadata.source} | Section - {chunk.metadata.section_title} | Text - {chunk.text}"
                    for chunk in top_k_chunks
                ]
            )
            grounded_answer = pipeline.generate_grounded_answer(
                query=query, chunk_text=chunk_text
            )
            eval = self.evaluate_with_ll_judge(
                query=query, grounded_answer=grounded_answer, chunk_text=chunk_text
            )

            results.append({"answer": grounded_answer, "eval": eval})
        return results

    def evaluate_with_ll_judge(self, query, grounded_answer, chunk_text):

        context = f"Query - {query} | Retrieved context - {chunk_text} | Grounded Answer - {grounded_answer} "
        start_time = time.perf_counter()
        logger.info(f"Start time - {start_time}")

        response = completion(
            model=self._config.completion_model,
            messages=[
                {
                    "role": "system",
                    "content": "You will work as a judge of the quality of the grounded answer. Determine faithfulness and relevance scores based on the correlation to the context. Give justification for the scores.",
                },
                {"role": "user", "content": context},
            ],
            api_base=self._config.embed_api_base,
            response_format=JudgeEvaluation,
            temperature=0.0,
        )
        latency = time.perf_counter() - start_time
        logger.info(f"Latency: {latency:.3f}s")

        prompt_tokens = response.usage.prompt_tokens
        completion_tokens = response.usage.completion_tokens
        total_tokens = response.usage.total_tokens

        logger.info(
            f"Tokens: {prompt_tokens} prompt + {completion_tokens} completion = {total_tokens} total"
        )

        return JudgeEvaluation.model_validate_json(response.choices[0].message.content)

    def __enter__(self) -> "RAGPipeline":
        return self

    def __exit__(self, *exc_info) -> None:
        self._searcher._store.close_qdrant_db()


queries = [
    
    "Which ATC check variant validates Clean Core readiness in S/4HANA, and what are the four Clean Core extensibility levels (A through D)?",
    
    "What are the exact SAP Plant Maintenance (PM) configuration steps in SPRO to set up preventive maintenance task lists in transaction IA05?",
]


if __name__ == "__main__":
    logger.info("Processing started")

    # pipeline = RAGPipeline(filepath="./sap_btp_rag_guide.md")
    # pipeline.run_pipeline(queries=queries)

    # Using context manager
    with RAGPipeline(folder_path="./sap_docs") as pipeline:
        print(pipeline.run_pipeline(queries=queries))
