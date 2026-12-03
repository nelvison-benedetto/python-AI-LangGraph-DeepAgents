
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver  #x salvare gli stati delle conversazioni in memoria RAM
from langchain_core.messages import HumanMessage
from langgraph.graph import MessagesState   #x state predefinito di LangGraph che contiene una lista di messaggi


llm = ChatOpenAI(model="gpt-4o")

def chatbot(state: MessagesState):   #state contiene lo stato attuale della conversazione
    response = llm.invoke(state["messages"])
    return {
        "messages": [response]  #visto che utilizziamo MessageState(di langgraph) , dobbiamo solo return il nuovo mex
    }

builder = StateGraph(MessagesState)
builder.add_node(chatbot)

builder.add_edge(START, "chatbot")
builder.add_edge("chatbot", END)
checkpointer = MemorySaver()   #creiamo obj che si occupa di salvare gli stati del graph

#graph = builder.compile(checkpointer=checkpointer)
graph = builder.compile()
config = {
    "configurable": {
        "thread_id": "chat_session_1"
    }
}

#Turn 1
message_1 = "Hi! My name is Fikayo, I am an AI Engineer"
input_1 = {
    "messages": [HumanMessage(content=message_1)]
}
result_1 = graph.invoke(input_1, config=config)

print(f"User: {message_1}")
print(f"AI: {result_1['messages'][-1].content}")  #con [-1] prendi l'ultimo mex in messages

#Turn 2
message_2 = "What's my name?"
input_2 = {
    "messages": [HumanMessage(content=message_2)]
}
result_2 = graph.invoke(input_2, config=config)
print(f"User: {message_2}")
print(f"AI: {result_2['messages'][-1].content}")
