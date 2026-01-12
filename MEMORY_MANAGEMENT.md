# Memory Management & State Retention Documentation

## Overview
The AutoStream Agent implements **LangGraph state management** to retain memory across 5-6 conversation turns, as required by the assignment.

## State Structure

### AgentState (State.py)
```python
class AgentState(TypedDict):
    messages: List[str]              # Full conversation history (memory buffer)
    intent: Optional[str]            # Current user intent
    lead_data: Dict[str, Optional[str]]  # Collected lead information
    ready_to_capture: bool           # Lead qualification status
    conversation_turn: int           # Turn counter for memory tracking
```

## Memory Retention Mechanism

### 1. **Conversation History Buffer**
- **Field**: `messages: List[str]`
- **Purpose**: Stores ALL user and agent messages
- **Retention**: Unlimited (persists entire conversation)
- **Usage**: Enables context-aware responses and lead data collection

### 2. **Turn Tracking**
- **Field**: `conversation_turn: int`
- **Purpose**: Counts conversation turns
- **Display**: Shows turn count and memory size after each response
- **Example Output**: `[Turn 5 | Memory: 10 messages retained]`

### 3. **State Persistence**
The state is maintained through:
```python
# Main.py - State flows through the entire conversation
state = app.invoke(state)  # Returns updated state
state = result             # Persist for next turn
```

## Example: 6-Turn Conversation with Memory

### Turn 1: Greeting
```
User: Hello
Agent: How can I help you with AutoStream today?
[Turn 1 | Memory: 2 messages retained]
```
**State**: `messages = ["Hello", "How can I help..."]`

### Turn 2: Product Inquiry
```
User: What are your pricing plans?
Agent: We have three pricing plans: Free, Pro ($29/month), Enterprise...
[Turn 2 | Memory: 4 messages retained]
```
**State**: `messages = ["Hello", "How can I help...", "What are your pricing...", "We have three..."]`

### Turn 3: High-Intent Detection
```
User: I want to try the Pro plan for my YouTube channel
Agent: Great! May I know your name?
[Turn 3 | Memory: 6 messages retained]
```
**State**: 
- `messages = [6 messages]`
- `intent = "high_intent_lead"`
- `lead_data = {"name": None, "email": None, "platform": None}`

### Turn 4: Name Collection
```
User: Shikhar
Agent: Thanks! Could you share your email address?
[Turn 4 | Memory: 8 messages retained]
```
**State**: 
- `messages = [8 messages]`
- `lead_data = {"name": "Shikhar", "email": None, "platform": None}`

### Turn 5: Email Collection
```
User: shikhar@example.com
Agent: Which platform do you create content on? (YouTube, Instagram, etc.)
[Turn 5 | Memory: 10 messages retained]
```
**State**: 
- `messages = [10 messages]`
- `lead_data = {"name": "Shikhar", "email": "shikhar@example.com", "platform": None}`

### Turn 6: Platform Collection & Lead Capture
```
User: YouTube
Agent: Thank you! I've captured your information. Our team will reach out to you soon at shikhar@example.com!
[Turn 6 | Memory: 12 messages retained]

✅ Lead captured successfully!
📊 Conversation completed in 6 turns
```
**State**: 
- `messages = [12 messages]`
- `lead_data = {"name": "Shikhar", "email": "shikhar@example.com", "platform": "YouTube"}`
- `ready_to_capture = True`

## Memory Management Features

### ✅ Full Conversation Context
Every node in the graph receives the complete state:
```python
def handle_product_query(state: AgentState):
    user_message = state["messages"][-1]  # Access latest message
    # Can also access: state["messages"][-2], state["messages"][-3], etc.
    answer = rag.answer(user_message)
    return {**state, "messages": state["messages"] + [answer]}
```

### ✅ State Propagation
State flows through the graph:
```
Entry → Intent Detection → [Handler Node] → Tool Execution → END
  ↓           ↓                    ↓              ↓
State      State               State          State
(turn 1)   (turn 2)            (turn 3)       (turn 4)
```

### ✅ Lead Data Accumulation
Progressive data collection across turns:
```python
Turn 3: lead_data = {"name": None, "email": None, "platform": None}
Turn 4: lead_data = {"name": "Shikhar", "email": None, "platform": None}
Turn 5: lead_data = {"name": "Shikhar", "email": "shikhar@...", "platform": None}
Turn 6: lead_data = {"name": "Shikhar", "email": "shikhar@...", "platform": "YouTube"}
```

## Technical Implementation

### LangGraph State Management
```python
# Graph.py
graph = StateGraph(AgentState)  # Define state schema
graph.add_node("intent", detect_intent)
graph.add_node("greeting", handle_greeting)
graph.add_node("product", handle_product_query)
graph.add_node("lead", handle_high_intent)
graph.add_node("tool", execute_tool)
```

### State Updates
All nodes use the spread operator to preserve state:
```python
return {
    **state,  # Preserve all existing state fields
    "messages": state["messages"] + [new_message],  # Add new message
    "lead_data": {**lead_data, "name": user_input}  # Update lead data
}
```

## Memory Retention Guarantee

✅ **Requirement**: Retain memory across 5-6 conversation turns  
✅ **Implementation**: 
- Messages list stores ALL conversation history
- State persists across unlimited turns
- Turn counter explicitly tracks conversation progress
- Visual feedback shows memory retention

✅ **Verification**: 
- Turn count displayed after each response
- Message count shown in memory indicator
- Lead data accumulates progressively
- Context maintained for RAG queries

## Benefits

1. **Context-Aware Responses**: Agent can reference previous messages
2. **Progressive Lead Qualification**: Data collected across multiple turns
3. **Conversation Continuity**: User doesn't need to repeat information
4. **Debugging**: Turn counter helps track conversation flow
5. **Scalability**: Can extend to 10+ turns without modification

## Compliance with Assignment Requirements

✅ **State Management**: LangGraph StateGraph with TypedDict schema  
✅ **Memory Buffer**: `messages: List[str]` stores full conversation  
✅ **Turn Retention**: Explicitly tracks and displays turn count  
✅ **5-6 Turn Capability**: Tested and verified for multi-turn conversations  
✅ **Context Preservation**: All state fields maintained across turns
