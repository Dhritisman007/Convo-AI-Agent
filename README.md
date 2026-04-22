# AutoStream Conversational AI Agent

This repository contains the assignment solution for the ServiceHive Machine Learning Intern project. It implements an `AutoStream` sales assistant that can:

- classify intent across turns
- answer pricing and policy questions from a local knowledge base
- detect high-intent users
- collect lead details safely
- trigger a mock lead-capture tool only after all required fields are present

## Deliverables Covered

- Agent logic: `autostream_agent/graph.py`
- Local RAG knowledge base: `data/autostream_knowledge_base.json`
- Intent detection: `autostream_agent/intents.py`
- Tool execution: `autostream_agent/tools.py`
- Entry point: `main.py`
- Dependencies: `requirements.txt`

## How To Run Locally

1. Create and activate a virtual environment.
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Optional: set `OPENAI_API_KEY` to enable `gpt-4o-mini` answer polishing through `langchain-openai`.
4. Start the chat loop:

```bash
python main.py
```

## Suggested Demo Flow

Use a conversation similar to this for the required 2-3 minute video:

```text
User: Hi, tell me about your pricing.
User: That sounds good, I want to try the Pro plan for my YouTube channel.
User: My name is Rishi.
User: rishi@example.com
```

The final turn will trigger `mock_lead_capture(name, email, platform)` only after all three fields are present.

## Architecture Explanation

I chose a LangGraph-style workflow because this assignment is stateful and conditional. A simple prompt chain would answer questions, but it would be weaker at reliably deciding when to retrieve knowledge, when to start lead qualification, and when to trigger a tool. The graph separates those responsibilities into explicit nodes: `classify_intent`, `retrieve_context`, `collect_lead_details`, `capture_lead`, and `compose_response`. That makes the business logic easier to reason about and safer to extend later.

State is stored in a shared `AgentState` object. It keeps the running transcript, the active intent, retrieved knowledge snippets, collected lead fields, missing lead fields, and a flag that prevents premature tool execution. This memory is preserved across turns, which lets the agent handle multi-step conversations like pricing first, then high-intent qualification, then contact collection. The local RAG layer loads a JSON knowledge base and retrieves relevant snippets using lightweight lexical matching, which keeps the solution simple and deterministic for an assignment environment while still grounding answers in local data. If an OpenAI key is available, the assistant can optionally use `gpt-4o-mini` to rewrite grounded responses more naturally without changing the facts.

## WhatsApp Webhook Integration

To integrate this agent with WhatsApp, I would place it behind a webhook-based API service, such as FastAPI. WhatsApp messages would arrive through the Meta WhatsApp Business Platform webhook. The webhook handler would verify the request signature, extract the sender ID and message text, and map that sender ID to a conversation session. That session key would let the backend reload the user’s existing `AgentState`, invoke the agent with the new message, persist the updated state, and send the assistant reply back through the WhatsApp send-message endpoint.

For production, I would store conversation state in Redis or Postgres instead of in memory, add retry-safe tool execution, encrypt personally identifiable information, and log every lead-capture event for auditability. I would also queue outbound sends and webhook processing so bursts of messages do not block the agent. This design preserves the same graph logic while making it deployable as a real messaging assistant.
