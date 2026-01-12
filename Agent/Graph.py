from langgraph.graph import StateGraph, END
from Agent.State import AgentState
from Agent.Intents import IntentClassifier
from Agent.RAG import AutoStreamRAG
from Agent.Tools import mock_lead_capture


classifier = IntentClassifier()
rag = AutoStreamRAG()


def detect_intent(state: AgentState):
    # If lead capture is complete, turn off the flag and allow normal conversation
    if state.get("ready_to_capture"):
        state["in_lead_capture"] = False
    
    # Only stay in lead capture if we're actively collecting and not yet complete
    if state.get("in_lead_capture") and not state.get("ready_to_capture"):
        state["intent"] = "high_intent_lead"
        return state
    
    # Normal intent classification
    user_message = state["messages"][-1]
    state["intent"] = classifier.classify(user_message)
    return state


def handle_greeting(state: AgentState):
    return {
        **state,
        "messages": state["messages"] + [
            "How can I help you with AutoStream today?"
        ]
    }


def handle_product_query(state: AgentState):
    user_message = state["messages"][-1]
    answer = rag.answer(user_message)
    return {
        **state,
        "messages": state["messages"] + [answer]
    }


def handle_high_intent(state: AgentState):
    lead_data = state["lead_data"]
    user_message = state["messages"][-1]
    agent_messages = [msg for i, msg in enumerate(state["messages"]) if i % 2 == 1]  # Agent messages are at odd indices
    last_agent_message = agent_messages[-1] if agent_messages else ""
    
    if "name" in last_agent_message.lower() and not lead_data["name"]:
        return {
            **state,
            "lead_data": {**lead_data, "name": user_message},
            "in_lead_capture": True,
            "messages": state["messages"] + ["Thanks! Could you share your email address?"]
        }

    if "email" in last_agent_message.lower() and not lead_data["email"]:
        return {
            **state,
            "lead_data": {**lead_data, "email": user_message},
            "in_lead_capture": True,
            "messages": state["messages"] + ["Which platform do you create content on? (YouTube, Instagram, etc.)"]
        }

    if "platform" in last_agent_message.lower() and not lead_data["platform"]:
        return {
            **state,
            "lead_data": {**lead_data, "platform": user_message},
            "ready_to_capture": True,
            "in_lead_capture": True,
            "messages": state["messages"]
        }

    if not lead_data["name"]:
        return {
            **state,
            "in_lead_capture": True,
            "messages": state["messages"] + ["Great! May I know your name?"]
        }

    return state


def execute_tool(state: AgentState):
    data = state["lead_data"]
    mock_lead_capture(
        data["name"],
        data["email"],
        data["platform"]
    )
    return {
        **state,
        "messages": state["messages"] + [
            f"Thank you! I've captured your information. Our team will reach out to you soon at {data['email']}!"
        ]
    }

def build_graph():
    graph = StateGraph(AgentState)

    graph.add_node("intent", detect_intent)
    graph.add_node("greeting", handle_greeting)
    graph.add_node("product", handle_product_query)
    graph.add_node("lead", handle_high_intent)
    graph.add_node("tool", execute_tool)

    graph.set_entry_point("intent")

    graph.add_conditional_edges(
        "intent",
        lambda state: state["intent"],
        {
            "greeting": "greeting",
            "product_inquiry": "product",
            "high_intent_lead": "lead"
        }
    )

    graph.add_edge("greeting", END)
    graph.add_edge("product", END)

    graph.add_conditional_edges(
        "lead",
        lambda state: state["ready_to_capture"],
        {
            True: "tool",
            False: END
        }
    )

    return graph.compile()
