from typing import Annotated, List, TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langchain_openai import ChatOpenAI
from langgraph.types import Send
from operator import add
from pydantic import BaseModel, Field


#🔥pattern Orchestrator-Worker: Orchestrator(pianifica la ricerca e decide quali attività assegnare) + Worker(eseguono in parallelo le singole attività) + Synthesizer(raccoglie i risultati e genera il report finale). con Send runni in parallelo i nodes che decide il Orchestrator che devono partire

class OverallState(TypedDict):
    research_topic: str
    sources: list[str]
    worker_findings: Annotated[list[dict], add]
    final_report: str

class WorkerState(TypedDict):
    source: str
    worker_id: int
    reseach_topic: str


class ResearchPlan(BaseModel):  #template x output strutturato
    sources: List[str] = Field(   #pydantic x definire e validare la struttura dati
        description="List of specific research sources/aspects to investigate",
        max_length=5
    )
    reasoning: str = Field(
        description="brief explanation of why these sources where chosen"
    )

llm = ChatOpenAI(model="gpt-4o")


def plan_research(state=OverallState)->OverallState:
    print("\n"+"="*10)
    print("orchestrator: planning research strategy")
    print("="*10)
    print(f"topic: {state['research_topic']}\n")
    planner_llm = llm.with_structured_output(ResearchPlan)  #!template x output llm strutturato
    prompt=f"""
    you are a research strategist plannin a comprehensive investigation.
    research topi: {state['research_topic']}
    critical instruction: generate between 3-5 specific research sources or aspects to investigate.
    do not generate more than 5 sources.
    each source should be:
    - specific and focused on a distinct aspect
    - relevant to the overall topic
    - complementary to other sources (minimal overalap)
    - concrete enough to guide targeted research
    examples of good sources: 
    - "clinical trial results and efficacy data"
    - "economic impact and cost-benefit analysis"
    - "regulatory framework and compliance requirements"
    - "patient outcomes and quality of life metrics"
    - "industry adoption rates and market trends"
    generate sources that will provide comprehensive coverage of the topic.
    """
    research_plan = planner_llm.invoke(prompt)  #ora hai ottenuto in 3-5topics che ti servono in formato template ResearchPlan!!
    print(f"orchestrator generated { len(research_plan.sourcess) } research sources")
    for i, source in enumerate(research_plan.sources, 1):
        print(f"{i}. {source}")
    print(f"\n reasoning: {research_plan.reasoning}")
    print("preparing to dispatch to nodes...")
    return {
        "sources": research_plan.sources
    }

def research_worker(state: WorkerState) -> OverallState:    #worker node, quindi quando farai Send() ci saranni molti cloni di questo node che runnano in parallelo (ognuno lavora sul suo topic che gli è stato dato)
    worker_id = state["worker_id"]
    source = state["source"]
    print(f"🔍 WORKER {worker_id}: Researching '{source}'...")
    prompt = f"""You are a specialized researcher investigating: {state['research_topic']}
    Your specific focus area: {source}
    Conduct thorough research on this aspect and provide:
    1. KEY FINDINGS (3-5 specific points)
    - What are the most important discoveries or facts?
    2. DATA & STATISTICS
    - Relevant numbers, percentages, or quantitative information
    3. INSIGHTS & ANALYSIS
    - What does this information mean?
    - How does it relate to the broader topic?
    4. SOURCES & CREDIBILITY
    - Types of sources you would consult (academic, industry, government, etc.)
    5. IMPLICATIONS
    - Why does this matter for understanding the overall topic?
    Be specific, factual, and provide depth on this particular aspect."""
    response = llm.invoke(prompt).content
    findings = {
        "worker_id": worker_id,
        "source": source,
        "content": response
    }
    print(f"✅ WORKER {worker_id}: Research Complete\n")
    return {
        "worker_findings": [findings]
    }

def synthesize_report(state: OverallState) -> OverallState:   #ora che tutti i worker node hanno finito, con questo nodo finale faccio il riassunto di tutto quello che hanno generato i workers nodes
    print("="*70)
    print("📝 SYNTHESIZER: Combining insights from all workers")
    print("="*70)
    print(f"Processing findings from { len(state['worker_findings']) } research sources")
    all_findings = "\n\n" + "="* 70 + "\n\n"
    all_findings += "\n\n".join([
        f"RESEARCH AREA {f['worker_id']}: {f['source']}\n{'-'*70}\n{f['content']}" for f in state["worker_findings"]   #per ogni item in field worker_findings dello state, ogni item contiene worker_id-source-content (vedi row 90)
    ])
    prompt = f"""You are synthesizing a comprehensive research report on: {state['research_topic']}
    You have received detailed findings from { len(state['worker_findings']) } specialized researchers, 
    each investigating a different aspect of this topic.
    RESEARCH FINDINGS:
    {all_findings}
    Create a cohesive, well-structured research report (500-700 words) with the following sections:
    1. EXECUTIVE SUMMARY (2-3 sentences)
    - Provide a high-level overview of the key takeaways
    2. INTRODUCTION
    - Context and importance of this topic
    - Scope of this research
    3. KEY FINDINGS
    - Integrate insights from all research areas
    - Organize thematically rather than by source
    - Use specific data and examples
    4. ANALYSIS & SYNTHESIS
    - Identify patterns across different research areas
    - Highlight connections and relationships
    - Note any contradictions or tensions
    5. IMPLICATIONS
    - What do these findings mean?
    - Who is affected and how?
    6. CONCLUSIONS
    - Main takeaways
    - Areas for further research
    IMPORTANT: 
    - Write this as a unified, flowing report, NOT as separate sections from each researcher
    - Integrate findings naturally across themes
    - Use specific examples and data from the research
    - Make it professional and authoritative"""
    final_report = llm.invoke(prompt).content  #ovviamente non output llm strutturato
    print("✅ SYNTHESIZER: Final report Complete\n")
    return {
        "final_report": final_report
    }

def create_research_workers(state: OverallState):
    print("🚏 DISPATCHER: Creating research workers dynamically...")
    return [
        Send("research_worker", {  
            "source": source,
            "worker_id": i + 1,
            "research_topic": state["research_topic"]
        })
        for i, source in enumerate(state["sources"])   #crea i workers nodes, e per ciasuno fai partire il research_node  
    ]
    #se l'orchestrator genera e.g.
    #     sources = [
    #     "Clinical trial results",
    #     "Economic impact",
    #     "Regulatory framework",
    #     "Patient outcomes"
    #     ]
    #allora langgraph crea 4 esecuzioni del node research_worker (il field research_topic è differente x ciascuna esecuzione, quindi ogni worker non deve fare tutta la ricerca ma si concerntra sul suo focus!), e.g. il primo è 
    #     WorkerState(
    #     source="Clinical trial results",
    #     worker_id=1,
    #     research_topic="AI in healthcare"
    #     )



builder = StateGraph(OverallState)

builder.add_node("orchestrator", plan_research)
builder.add_node("research_worker", research_worker)  #worker node
builder.add_node("synthesizer", synthesize_report)

builder.add_edge(START, "orchestrator")

builder.add_conditional_edges(
    "orchestrator", create_research_workers, ["research_worker"]  #nodo da quale parte il routing | funct dynamica che decide quali worker nodes avviare | [tutti i nodi che sono i possibili targets della function(nel mio caso i Send() vanno tutti ai workers che sono node research_worker che devono lavorare in parallelo)]
)

builder.add_edge("research_worker", "synthesizer")
builder.add_edge("synthesizer", END)

graph = builder.compile()

healthcare_topic = "The impact of artificial intelligence on healthcare delivery and patient outcomes"
environmental_topic = "Renewable energy adoption barriers in developing countries"
topic = healthcare_topic

print("="*70)
print(f"Topic: {topic}")
print("="*70)

result = graph.invoke({
    "research_topic": topic,
    "sources": [],
    "worker_findings": []
})

print("="*70)
print(f"FINAL SYNTHESIZED RESULT")
print("="*70)
print(result["final_report"])

