from typing import List, Dict, Optional
from pydantic import BaseModel, Field
from .enums import ResourceType, IdeologyType

class ResourceCost(BaseModel):
    type: ResourceType
    amount: int

class DilemmaOption(BaseModel):
    text: str
    resources: List[ResourceCost]
    ideology: IdeologyType

class IdeologyCard(BaseModel):
    id: str
    question: str
    option_a: DilemmaOption
    option_b: DilemmaOption

class VoteBankCard(BaseModel):
    id: str
    yield_voters: int = Field(ge=1, le=3)
    cost: List[ResourceCost]
    marked_resource: Optional[ResourceType] = None  # One icon has a unique border

class ConspiracyCard(BaseModel):
    id: str
    name: str
    description: str
    cost_amount: int  # Usually 4 or 5 resources of any type
    ability_type: str  # Block, Reverse, etc.

class HeadlineCard(BaseModel):
    id: str
    title: str
    text: str
    is_positive: bool
