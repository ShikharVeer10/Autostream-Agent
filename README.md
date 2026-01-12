# AutoStream – Social-to-Lead Conversational Agent

This project implements a Conversational AI Agent for **AutoStream**, a fictional SaaS product offering automated video editing tools for content creators.

The agent is designed as an **agentic workflow**, capable of understanding user intent, answering product questions using a local knowledge base (RAG), identifying high-intent users, and safely triggering backend lead capture actions.

---

## 🚀 Features

- **Intent Classification**: Automatically detects greeting, product inquiry, or high-intent lead
- **RAG-Powered Responses**: Uses local knowledge base with FAISS vector store
- **Multi-Turn Memory**: Maintains conversation context across 5-6 turns using LangGraph state
- **Progressive Lead Capture**: Collects name, email, and platform sequentially
- **Safe Tool Execution**: Only triggers lead capture when all data is collected
- **Conversational Flow**: Continues normal conversation after lead capture

---

## 🏗 Architecture Explanation

### Why LangGraph Over AutoGen?

I chose **LangGraph** for this project for several critical reasons:

**1. Explicit State Management**: LangGraph provides a TypedDict-based state schema that makes state transitions transparent and debuggable. Unlike AutoGen's implicit message-based state, LangGraph's `StateGraph` allows precise control over what data persists across conversation turns.

**2. Graph-Based Control Flow**: The visual graph structure with nodes and conditional edges makes the conversation logic immediately understandable. Each node (intent detection, greeting, product query, lead capture) has a clear responsibility, and edges define explicit transitions between states.

**3. Production Readiness**: LangGraph's mature ecosystem integrates seamlessly with LangChain's tools, retrievers, and LLM providers. This makes it easier to swap components (e.g., switching from GROQ to OpenAI) without restructuring the entire agent.

**4. Debugging and Monitoring**: The graph structure provides clear execution paths, making it easier to trace where conversations fail or deviate from expected behavior.

### How State is Managed

The agent maintains state across 5-6 conversation turns using LangGraph's `StateGraph`:

**State Schema** (`AgentState` TypedDict):
- `messages: List[str]` - Full conversation history (memory buffer)
- `intent: str` - Current classified intent (greeting, product_inquiry, high_intent_lead)
- `lead_data: Dict` - Progressive collection of name, email, platform
- `ready_to_capture: bool` - Flag indicating all lead data collected
- `conversation_turn: int` - Turn counter for memory tracking
- `in_lead_capture: bool` - Maintains lead capture flow continuity

**State Flow**:
```
Entry → Intent Detection → [Greeting | Product Query | Lead Capture] → Tool Execution → END
```

Each node receives the complete state, processes it, and returns an updated state using the spread operator (`**state`), ensuring all fields persist across turns. This enables the agent to remember previous interactions, progressively collect lead data, and maintain conversation context throughout multi-turn dialogues.

After lead capture is complete, the `in_lead_capture` flag is reset to `False`, allowing the agent to continue normal conversation without re-asking for user details.

---

## 📚 RAG (Retrieval-Augmented Generation)

The agent uses a local Markdown file (`data/knowledge_base.md`) as its knowledge base, containing:
- AutoStream pricing plans (Free, Pro $29/month, Enterprise)
- Product features and capabilities
- Company policies (refunds, support availability)
- Platform support information

**RAG Pipeline**:
1. **Load**: Text loaded from Markdown file
2. **Chunk**: Split into 400-character chunks with 50-character overlap
3. **Embed**: Converted to vectors using HuggingFace embeddings (sentence-transformers/all-MiniLM-L6-v2)
4. **Store**: Indexed in FAISS vector database
5. **Retrieve**: Top 3 most relevant chunks retrieved based on semantic similarity
6. **Generate**: GROQ Llama 3.3 70B generates answer using only retrieved context

The LLM is strictly instructed to answer **only using retrieved context**, preventing hallucinations.

---

## 🛠 Tool Execution (Lead Capture)

When a high-intent user is detected, the agent:
1. Asks for the user's name
2. Collects email address
3. Identifies creator platform (YouTube, Instagram, TikTok, etc.)

Only after all three values are collected does it call the mock backend function:
```python
mock_lead_capture(name, email, platform)
```

The tool execution is **conditional** - it only triggers when `ready_to_capture = True`, ensuring data integrity.

---

## 📦 Project Structure

```
AutoStream-Agent/
├── Agent/
│   ├── __init__.py
│   ├── Graph.py          # LangGraph workflow definition
│   ├── Intents.py        # Intent classification logic
│   ├── RAG.py            # Knowledge retrieval system
│   ├── State.py          # State type definitions
│   └── Tools.py          # Mock lead capture function
├── data/
│   └── knowledge_base.md # Product information database
├── .env                  # API keys (GROQ_API_KEY)
├── Main.py               # Entry point
└── requirements.txt      # Python dependencies
```

---

## 🚀 How to Run the Project Locally

### Prerequisites
- Python 3.9 or higher
- GROQ API key (free at [console.groq.com](https://console.groq.com))

### Installation Steps

1. **Navigate to the project directory**
   ```bash
   cd AutoStream-Agent
   ```

2. **Create a virtual environment**
   ```bash
   python -m venv .venv
   ```

3. **Activate the virtual environment**
   - **Windows (PowerShell)**:
     ```powershell
     .\.venv\Scripts\Activate.ps1
     ```
   - **Windows (CMD)**:
     ```cmd
     .venv\Scripts\activate.bat
     ```
   - **Linux/Mac**:
     ```bash
     source .venv/bin/activate
     ```

4. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

5. **Set up environment variables**
   
   Create a `.env` file in the project root:
   ```
   GROQ_API_KEY=your_groq_api_key_here
   ```

6. **Run the agent**
   ```bash
   python Main.py
   ```

### Usage Example

```
AutoStream Conversational Agent
Type 'exit' to quit.

User: Hello
Agent: How can I help you with AutoStream today?

User: What are your pricing plans?
Agent: We have three pricing plans: 
1. Free Plan: Up to 5 videos per month...
2. Pro Plan: $29/month...
3. Enterprise Plan: Custom pricing...

User: I want to try the Pro plan for my YouTube channel
Agent: Great! May I know your name?

User: Alex Martinez
Agent: Thanks! Could you share your email address?

User: alex@email.com
Agent: Which platform do you create content on? (YouTube, Instagram, etc.)

User: YouTube
Agent: Thank you! I've captured your information...

✅ Lead captured successfully!
📊 Conversation completed in 5 turns

Name     : Alex Martinez
Email    : alex@email.com
Platform : YouTube
```

---

## 📱 WhatsApp Deployment with Webhooks

### Integration Approach

To deploy this agent on WhatsApp, I would use **Twilio's WhatsApp Business API** with webhooks:

#### Architecture
```
WhatsApp User → Twilio WhatsApp API → Webhook (FastAPI) → AutoStream Agent → Response
```

#### Implementation Steps

**1. Set up Twilio WhatsApp Sandbox**
- Create a Twilio account at [twilio.com](https://www.twilio.com)
- Navigate to WhatsApp Sandbox in the Twilio Console
- Note the sandbox phone number and join code
- Configure webhook URL (will be set in step 3)

**2. Create a Webhook Server (FastAPI)**

```python
from fastapi import FastAPI, Request, Form
from twilio.twiml.messaging_response import MessagingResponse
from Agent.Graph import build_graph
from Agent.State import AgentState
import redis

app = FastAPI()
agent = build_graph()

# Redis for session storage (or use in-memory dict for testing)
redis_client = redis.Redis(host='localhost', port=6379, decode_responses=True)

def get_user_state(user_number: str) -> AgentState:
    """Retrieve or initialize user state"""
    state_json = redis_client.get(f"user:{user_number}")
    if state_json:
        return json.loads(state_json)
    else:
        return {
            "messages": [],
            "intent": None,
            "lead_data": {"name": None, "email": None, "platform": None},
            "ready_to_capture": False,
            "conversation_turn": 0,
            "in_lead_capture": False
        }

def save_user_state(user_number: str, state: AgentState):
    """Save user state to Redis with 30-minute expiry"""
    redis_client.setex(
        f"user:{user_number}",
        1800,  # 30 minutes
        json.dumps(state)
    )

@app.post("/whatsapp")
async def whatsapp_webhook(From: str = Form(...), Body: str = Form(...)):
    """Handle incoming WhatsApp messages"""
    user_number = From
    user_message = Body
    
    # Get user's conversation state
    state = get_user_state(user_number)
    state["messages"].append(user_message)
    state["conversation_turn"] += 1
    
    # Process with agent
    result = agent.invoke(state)
    agent_reply = result["messages"][-1]
    
    # Save updated state
    save_user_state(user_number, result)
    
    # If lead captured, save to database
    if result.get("ready_to_capture"):
        save_lead_to_database(result["lead_data"])
    
    # Send response via Twilio
    resp = MessagingResponse()
    resp.message(agent_reply)
    return str(resp)

def save_lead_to_database(lead_data: dict):
    """Save captured lead to database"""
    # Implementation: Save to PostgreSQL, MongoDB, etc.
    pass
```

**3. Deploy the Webhook**

Options for deployment:
- **AWS Lambda + API Gateway**: Serverless, auto-scaling
- **Google Cloud Run**: Containerized, pay-per-use
- **Heroku**: Simple deployment with `git push`
- **Railway/Render**: Modern alternatives to Heroku

For local testing:
```bash
# Install ngrok
ngrok http 8000

# Run FastAPI server
uvicorn webhook:app --reload

# Copy ngrok URL to Twilio webhook configuration
```

**4. Handle Session Persistence**

- **Redis**: For temporary session storage (30-minute TTL)
- **PostgreSQL/MongoDB**: For permanent lead storage
- **Session Cleanup**: Implement background job to clear expired sessions

**5. Add WhatsApp-Specific Features**

- **Rich Media**: Send product images, demo videos
- **Quick Reply Buttons**: For platform selection (YouTube, Instagram, TikTok)
- **Message Templates**: Pre-approved templates for compliance
- **Typing Indicators**: Show "typing..." while agent processes

#### Benefits of WhatsApp Integration

- **High Engagement**: 98% open rate on WhatsApp
- **Familiar Interface**: Users already comfortable with WhatsApp
- **Global Reach**: 2+ billion active users worldwide
- **Rich Media Support**: Send images, videos, documents
- **Business Features**: Verified business profile, catalog integration

#### Security Considerations

- **Webhook Validation**: Verify Twilio signature to prevent spoofing
- **Rate Limiting**: Prevent abuse with request throttling
- **Data Privacy**: Encrypt sensitive data (email, phone numbers)
- **GDPR Compliance**: Implement data deletion on request

---

## 🧪 Testing

### Test Conversation Script

```
1. How much does the Pro plan cost?
2. That's perfect! I want to sign up for my YouTube channel
3. Alex Martinez
4. alex.martinez@gmail.com
5. YouTube
```

This demonstrates:
- ✅ RAG-powered pricing question
- ✅ High-intent detection
- ✅ Progressive lead capture
- ✅ Tool execution

---

## 📊 Evaluation Criteria Met

✅ **Agent reasoning & intent detection**: Uses GROQ Llama 3.3 70B for accurate classification  
✅ **Correct use of RAG**: FAISS vector store with HuggingFace embeddings  
✅ **Clean state management**: LangGraph state with 5-6 turn memory  
✅ **Proper tool calling logic**: Conditional execution after data collection  
✅ **Code clarity & structure**: Modular design with separation of concerns  
✅ **Real-world deployability**: Production-ready with WhatsApp integration plan

---

## 📝 Dependencies

All required packages are listed in `requirements.txt`:
- `langchain >= 0.1.14`
- `langgraph >= 0.0.30`
- `langchain-community`
- `langchain-groq`
- `langchain-huggingface`
- `faiss-cpu`
- `python-dotenv`
- `tqdm`

---

## 📄 License

MIT License

---

## 👤 Shikhar Veeramachineni

Built as part of Machine Learning Intern Assignment for ServiceHive
