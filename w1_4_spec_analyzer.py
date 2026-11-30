import time
from pathlib import Path
from typing import Literal

from litellm import completion
from pydantic import BaseModel, Field


class RiskItem(BaseModel):
    category: Literal[
        "Missing Requirement", "Performance/Scale", "Security/Auth", "Integration"
    ]
    description: str
    severity: Literal["Low", "Medium", "High"]


class FunctionalSpecReview(BaseModel):
    spec_title: str
    executive_summary: str
    sap_modules_impacted: list[
        Literal["SD", "MM", "FI", "CO", "WM", "PP", "BASIS", "BTP"]
    ]
    standard_objects_referenced: list[str] = Field(
        description="List of standard objects like T-codes, BAPIs, DB tables, etc"
    )
    architectural_risks: list[RiskItem] = Field(
        min_length=1,
        description="List of concrete architectural risks identified in the spec",
    )
    estimated_complexity: Literal["Low", "Medium", "High"] = Field(
        description="Estimated complexity to achieve the outcome in the specification"
    )
    complexity_justification: str = Field(description="Justification of the complexity")


class SpecAnalyzer:
    def __init__(self, filename):
        self.filename = filename

    def llm_connection(self, content):
        start_time = time.perf_counter()
        print("Start time - ", start_time)
        
        response = completion(
            model="ollama/llama3:latest",
            messages=[
                {
                    "role": "system",
                    "content": "You are a Principal SAP Solution Architect. Critically review the functional spec for sync vs async bottlenecks, missing error/retry handling, SAP auth/SoD gaps and peak volume scalability. Extract all SAP tcodes, tables and BAPIs.",
                },
                {"role": "user", "content": content},
            ],
            api_base="http://localhost:11434",
            response_format=FunctionalSpecReview,
            temperature=0.0,
        )
        latency = time.perf_counter() - start_time
        print(f"Latency: {latency:.3f}s")
        
        prompt_tokens = response.usage.prompt_tokens
        completion_tokens = response.usage.completion_tokens
        total_tokens = response.usage.total_tokens
        
        print(f"Tokens: {prompt_tokens} prompt + {completion_tokens} completion = {total_tokens} total")

        return response.choices[0].message.content

    def process_document(self):
        filepath = Path(self.filename)
        if filepath.exists():
            print(filepath)

            content = filepath.read_text()

            parsed_response = FunctionalSpecReview.model_validate_json(
                self.llm_connection(content)
            )
            print(parsed_response)

        else:
            print("File does not exist")


if __name__ == "__main__":
    filepath = "./sample_fs.md"
    my_analyser = SpecAnalyzer(filepath)
    my_analyser.process_document()
