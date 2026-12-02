from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from typing import TypedDict, List, Annotated

from operator import add
from langgraph.types import Send


class OverallState(TypedDict):
    topic: str
    subtopics: list[str]
    research_results: Annotated[list[str], add]
    final_report: str

class ResearchState(TypedDict):
    subtopic: str
    research_results: list[str]

def generate_subtopics(state:OverallState):
    topic=state['topic']
    subtopics= [
        f"{topic} - history",
        f"{topic} - current trends",
        f"{topic} - future outlook",
    ]
    return {
        "subtopics": subtopics
    }

def research_subtopic(state:ResearchState):
    subtopic= state['subtopic']
    result = f"research finding on '{subtopic}': [detailed analysis, data, insights, ...]"
    return {
        "research_results": [result]
    }

def compile_report(state:OverallState):
    results = state[research_results]
    report = "="*10
    report += "COMPRHENSIVE RESEARCH REPORT\n"
    report += "=" * 50 + "\n"
    for i, result in enumerate(results, 1):
        report += f"{i}. {result}\n\n"
    return {
        "final_report": report
    }    

def continue_to_research(state:OverallState):
    return [
        Send("research_subtopic", {"subtopic":s}) for s in state["subtopics"]   #Conditional Edge con Dynamic Parallelism. visto che ho 3 items in subtopics di OverallState, allora invia 3 istruzioni Send IN PARALLELO(o quasi, visto che sono nella stessa task) al nodo research_subtopic, che riceve l'input (NON AGGIORNA LO STATE IMMEDIATAMENTE, quello avviene con il return{} )
        #cre 3 obj Send
#     [
#     Send(
#         "research_subtopic",
#         {"subtopic": "AI - history"}
#     ),
#     Send(
#         "research_subtopic",
#         {"subtopic": "AI - current trends"}
#     ),
#     Send(
#         "research_subtopic",
#         {"subtopic": "AI - future outlook"}
#     )
#     ]
    #quindi il primo ad essere passato al node research_subtopic è '{"subtopic": "AI - history"}', quindi in quel nodo  subtopic= state['subtopic'] return 'AI - history'.
    ]


builder = StateGraph(OverallState)

builder.add_node(generate_subtopics)
builder.add_node(research_subtopic)
builder.add_node(compile_report)

builder.add_edge(START, "generate_subtopics")
builder.add_conditional_edges("generate_subtopics", continue_to_research)
builder.add_edge("research_subtopics", "compile_report")
builder.add_edge("compile_report", END)

graph = builder.compile()

initial_state = {
    "topic": "AI",
    "subtopics": [],
    "research_results":[],
    "final_report": ""
}

final_state = graph.invoke(initial_state)
print("Final State:")
print(final_state)
print(final_state['final_report'])












