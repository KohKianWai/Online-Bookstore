from langchain_core.messages import SystemMessage, HumanMessage, AIMessage, ToolMessage
from retriever import chatbot
from prompts import SYSTEM_PROMPT

async def run_bot(question: str):
    result = await chatbot.ainvoke({
        "messages": [SystemMessage(content=SYSTEM_PROMPT), HumanMessage(content=question)]
    })
    msgs = result["messages"]

    answer = msgs[-1].content
    retrieval_context = [m.content for m in msgs if isinstance(m, ToolMessage)]

    return answer, retrieval_context