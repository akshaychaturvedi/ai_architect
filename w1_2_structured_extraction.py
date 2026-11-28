from pydantic import BaseModel, ConfigDict, Field
from typing import Literal

import os
from litellm import completion

class SAPIncidentAnalysis(BaseModel):
    
    model_config = ConfigDict(strict=True, extra='forbid')
    
    tcode: str | None = None
    module: Literal["SD", "MM", "FI", "CO", "UNKNOWN"] = Field(description="SAP functional module owning the root cause (e.g., SD for sales/pricing/outbound delivery VL01N, MM for purchasing/inventory/MIGO, FI for accounting)")
    root_cause_hypothesis: str
    requires_transport : bool = Field(default=True)
    

response = completion(
    model="ollama/llama3:latest",
    messages=[
        {
            "role": "system",
            "content": "You are a SAP incident support specialist"
        },
        {
            "role": "user",
            "content": """Hi Team,

                        Urgent issue from our Bengaluru warehouse dispatch desk! Since this morning's cutoff, logistics users are blocked from creating outbound deliveries via VL01N for rush orders. Every time they hit save, the system throws an ABAP dump or a red error saying 'Pricing procedure ZVAA01 could not be determined for sales area 1000/10/00' even though the sales order itself was created fine yesterday. 

                        Can someone check if a pricing condition table config was missed in yesterday's weekend release or if we need an emergency transport moved to PRD? Customer trucks are waiting at the gate.

                        Thanks,
                        Ramesh
                        Supply Chain Lead"""
        }
    ],
    api_base="http://localhost:11434",
    response_format = SAPIncidentAnalysis,
    temperature=0.0
)

parsed = SAPIncidentAnalysis.model_validate_json(response.choices[0].message.content)
print(parsed)