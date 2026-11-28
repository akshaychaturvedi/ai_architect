from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


# Model definition
class SAPTransportRequest(BaseModel):
    """
    Model for transport request in SAP
    """
    model_config = ConfigDict(strict=True) # Prevents silent type conversions and returns errors
    
    transport_id: str = Field(description='Transport Request ID', max_length=10)
    system_id: str
    module: Literal["SD", "MM", "FI", "CO"]
    objects_count : int
    is_critical: bool = Field(default=True)

print(SAPTransportRequest(transport_id="TR12345678", system_id="SYSTEM1", module="SD", objects_count=8, is_critical=1).model_dump_json(indent=2))   
    