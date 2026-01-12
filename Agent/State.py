from typing import List, Dict, Optional
from typing_extensions import TypedDict


class AgentState(TypedDict):
    messages: List[str]  
    intent: Optional[str]
    lead_data: Dict[str, Optional[str]]
    ready_to_capture: bool
    conversation_turn: int   
    in_lead_capture: bool  
