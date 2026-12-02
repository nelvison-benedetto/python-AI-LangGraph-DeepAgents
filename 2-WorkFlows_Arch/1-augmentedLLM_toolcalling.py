
from typing import list, TypedDict, Annotated
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages

from langchain_openai import ChatOpenAI
from langchain_core.tools import tool

@tool
def get_weather(city: str)->str:   #riceve e.g. 'tokyo'
    weather_data = {
        "new york": "sunny 72f",
        "london": "cloudy 15f",
        "tokyo": "rainy 20c"
    }  #tuo dic (ovviamente se è reale here dovresti fare retrieval di info vere online)
    return weather_data.get(city, "weather data not available")  #return il value match, altrimenti fallback text

@tool
def calculate_tip(bill_amount:float, tip_percentage:float)->float:
    return round(bill_amount*(tip_percentage/100), 2)  #in USA è il 20% della bill


llm = ChatOpenAI(
    model="gpt-4o"
)

llm_with_tools = llm.bind_tools({get_weather, calculate_tip})

weather_prompts = "what's the weather in tokyo"
tip_prompt = "calculate a 20% tip on a $50 bill"

response = llm_with_tools.invoke(weather_prompts)
tool_calls = response.tool_calls
print(tool_calls)

for tool_call in tool_calls:
    if tool_call['name'] == "get_weather":
        result = get_weather.invoke(tool_call['args'])
    elif tool_call['name'] == "calculate_tip":
        result = calculate_tip.invoke(tool_call['args'])

print(result)

