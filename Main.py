from dotenv import load_dotenv
load_dotenv()
from Agent.Graph import build_graph
from Agent.State import AgentState

def main():
    app = build_graph()

    state: AgentState = {
        "messages": [],
        "intent": None,
        "lead_data": {
            "name": None,
            "email": None,
            "platform": None
        },
        "ready_to_capture": False,
        "conversation_turn": 0,  # Initialize turn counter
        "in_lead_capture": False  # Initialize lead capture flag
    }

    print("AutoStream Conversational Agent")
    print("Type 'exit' to quit.\n")

    while True:
        user_input = input("User: ")
        if user_input.lower() == "exit":
            print("Goodbye!")
            break

        # Increment conversation turn
        state["conversation_turn"] = state.get("conversation_turn", 0) + 1
        state["messages"].append(user_input)

        result = app.invoke(state)

        if isinstance(result, dict):
            state = result
            agent_reply = result["messages"][-1]
            print(f"Agent: {agent_reply}\n")
            turn_count = state.get("conversation_turn", 0)
            print(f"[Turn {turn_count} | Memory: {len(state['messages'])} messages retained]")
            if result.get("ready_to_capture"):
                print("\n Lead captured successfully!")
                print(f" Conversation completed in {turn_count} turns\n")

if __name__ == "__main__":
    main()

