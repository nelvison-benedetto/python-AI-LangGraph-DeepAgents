
from typing import List, TypedDict, Annotated, Literal
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langchain_openai import ChatOpenAI
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel, Field


#🔥pattern Evaluator-Optimizer Pattern: un agente genera un risultato, un altro agente lo valuta e, se non è abbastanza buono riparte il cycle

class OptimizationState(TypedDict):
    product_name: str
    product_features: list[str]
    target_audience: str
    current_description: str
    evaluation_result: dict
    feedback: str
    iteration_count: int
    max_iterations: int
    is_approved: bool
    iteration_history: list[dict] 

class ProductDescription(BaseModel):  #template x output llm strutturato, usando pydantic
    headline: str = Field(description="Catchy headline (max 10 words)")
    description: str = Field(description="Main product description (100-150 words)")
    key_benefits: list[str] = Field(description= "3-5 key benefits as bullet points")
    call_to_action: str = Field(description="Compelling call-to-action")

class Evaluation(BaseModel):    #template x output llm strutturato, usando pydantic
    overall_score: int = Field(description="Overall quality score 1-10", ge=1, le=10)
    clarity_score: int = Field(description="Clarity score 1-10", ge=1, le=10)
    persuasiveness_score: int = Field(description="Persuasiveness score 1-10", ge=1, le=10)
    audience_fit_score: int = Field(description="Target audience fit 1-10", ge=1, le=10)
    is_approved: bool = Field(description="Whether description meets standards (score >= 8)")
    strengths: list[str] = Field(description="What works well")
    weaknesses: list[str] = Field(description="What needs improvement")
    specific_feedback: str = Field(description="Detailed, actionable feedback for revision")

llm = ChatOpenAI(model="gpt-4o-mini")

gemini_llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash-lite")


def generate_description(state: OptimizationState) -> OptimizationState:   #Optimizer/Generator node
    iteration = state['iteration_count']
    print(f"\n{'='*70}")
    print(f"✍️ OPTIMIZER: Iteration {iteration}")
    print(f"{'='*70}")
    optimizer_llm = llm.with_structured_output(ProductDescription)  #template x output llm strutturato 
    if iteration == 1:   #Generator mode (first cycle)
        print("Creating initial product description...")
        prompt = f"""Create a compelling product description for:
        Product: {state['product_name']}
        Features: {', '.join( state['product_features'] )}
        Target Audience: { state['target_audience'] }
        Requirements:
        - Headline: Catchy and concise (max 10 words)
        - Description: Engaging and informative (100-150 words)
        - Key Benefits: 3-5 clear, compelling benefits
        - Call-to-Action: Strong, action-oriented CTA
        Make it persuasive and tailored to the target audience."""
    else:
        print("Refining description based on evaluation feedback...\n")  #Optimizer node (2/2+ cycle)
        prompt = f"""Improve this product description based on feedback:
        Product: { state['product_name'] }
        Target Audience: {state['target_audience']}
        CURRENT DESCRIPTION:
        {state['current_description']}
        EVALUATION SCORES:
        - Overall: {state['evaluation_result'].get('overall_score', 0)}/10
        - Clarity: {state['evaluation_result'].get('clarity_score', 0)}/10
        - Persuasiveness: {state['evaluation_result'].get('persuasiveness_score', 0)}/10
        - Audience Fit: {state['evaluation_result'].get('audience_fit_score', 0)}/10
        FEEDBACK TO ADDRESS:
        {state['feedback']}
        CRITICAL: Focus on the specific weaknesses mentioned. Make targeted improvements to:
        1. Address each point in the feedback
        2. Maintain the strengths that were working
        3. Increase scores in weak areas
        Generate an improved version that addresses all feedback."""
    description = optimizer_llm.invoke(prompt)   #result in format ProductDescription
    formatted_description = f"""
        HEADLINE: {description.headline}  
        DESCRIPTION:
        {description.description}
        KEY BENEFITS:
        {chr(10).join([f"* {benefit}" for benefit in description.key_benefits])}   
        CALL TO ACTION:
        {description.call_to_action}
    """  #chr(10) corrisponde a '/n', cosi semplicemnete da mettere ogni item 'benefit' su una nuova riga
    print("Generation Description:")
    print("-"*70)
    print(formatted_description + "\n")
    return {
        "current_description": formatted_description,
        "iteration_count": iteration + 1
    }


def evaluate_description(state: OptimizationState) -> OptimizationState:   #Evaluator node
    print(f"\n{'='*70}")
    print(f"🔍 EVALUATOR: Reviewing Description....")
    print(f"{'='*70}")
    evaluator_llm = gemini_llm.with_structured_output(Evaluation)  #template x output llm strutturato
    prompt = f"""Evaluate this product description objectively:
        Product: {state['product_name']}
        Target Audience: {state['target_audience']}
        DESCRIPTION TO EVALUATE:
        {state['current_description']}
        Evaluate on these criteria (1-10 scale):
        1. CLARITY: Is it clear and easy to understand?
        2. PERSUASIVENESS: Does it effectively sell the product?
        3. AUDIENCE FIT: Does it resonate with the target audience?
        APPROVAL CRITERIA: Overall score must be 8 or higher to approve.
        Provide:
        - Scores for each criterion
        - Overall score (average of criteria)
        - Whether it's approved (score >= 8)
        - Specific strengths (what's working well)
        - Specific weaknesses (what needs improvement)
        - Actionable feedback for the next iteration
        Be objective and constructive."""
    evaluation = evaluator_llm.invoke(prompt)  #output in llm strutturato
    print(f"Evaluation Results")
    print("-" * 70)
    print(f"Overall Score: {evaluation.overall_score}/10")
    print(f"Clarity: {evaluation.clarity_score}/10")
    print(f"Persuasiveness: {evaluation.persuasiveness_score}/10")
    print(f"Audience Fit: {evaluation.audience_fit_score}/10")
    print(f"STATUS: {'✅ APPROVED' if evaluation.is_approved else '❌ NEEDS REVISION'}")
    print(f"\nStrengths:")
    for strength in evaluation.strengths:
        print(f"- {strength}")
    print(f"\nWeaknesses:")
    for weakness in evaluation.weaknesses:
        print(f"- {weakness}")
    print(f"\nFeedback: {evaluation.specific_feedback}")
    iteration_record = {
        "iteration": state["iteration_count"],
        "description": state["current_description"],
        "scores": {
            "overall": evaluation.overall_score,
            "clarity": evaluation.clarity_score,
            "persuasiveness": evaluation.persuasiveness_score,
            "audience_fit": evaluation.audience_fit_score
        },
        "approved": evaluation.is_approved,
        "feedback": evaluation.specific_feedback
    }
    history = state.get("iteration_history", [])  #[] è fallback
    history.append(iteration_record)
    return {
        "evaluation_result": evaluation.model_dump(),  #model_dump() fa obj pydantic -> dict normale
        "feedback": evaluation.specific_feedback,
        "is_approved": evaluation.is_approved,
        "iteration_history": history
    }


def should_continue(state: OptimizationState) -> Literal["optimizer", "end"]:   #rounting to node "optimizer" or "end"
    if state["is_approved"]:
        print("\n✅ SUCCESS: Description Approved!")
        return "end"
    if state["iteration_count"] > state["max_iterations"]:
        print(f"\n⚠️ MAX ITERATIONS REACHED: Stopping at iteration {state['iteration_count'] - 1}")
        return "end"
    print(f"\n CONTINUING: Routing back to optimizer for iteration {state['iteration_count']}")
    return "optimizer"


builder = StateGraph(OptimizationState)
builder.add_node("optimizer", generate_description)
builder.add_node("evaluator", evaluate_description)

builder.add_edge(START, "optimizer")
builder.add_edge("optimizer", "evaluator")
builder.add_conditional_edges(
    "evaluator",   #routing from where
    should_continue,   #funct condition
    {
        "optimizer": "optimizer",
        "end": END
    }   #lista possibili node ending after the function
)
graph = builder.compile()
print("="*70)
print("EVALUATOR-OPTIMIZER PATTERN: PRODUCT DESCRIPTION")
print("="*70)
print("Example: Fitness Tracker")
print("="*70)

result = graph.invoke({
    "product_name": "Fitpulse Pro Smart watch",
    "product_features": [
        "Heart rate monitoring",
        "GPS tracking",
        "Sleep analysis",
        "Waterproof to 50m",
        "7-day battery life",
        "Smartphone notifications"
    ],
    "target_audience": "Health-concious professionals aged 25-45",
    "current_description": "",
    "evaluation_result": {},
    "feedback": "",
    "iteration_count": 1,
    "max_iterations": 5,
    "is_approved": False,
    "iteration_history": []
})

print(f"\n {'='*70}")
print("FINAL APPROVED DESCRIPTION")
print(f"{'='*70}")
print(result['current_description'])
