
from typing import list, Annotated, TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.graph.messages import add_messages

from langgraph.types import RetryPolicy
import random

class WeatherState(TypedDict):
    city: str
    temperature: float
    condition: str

class APIError(Exception):
    pass

def fetch_weather(state: WeatherState):
    city= state['city']
    if random.random() < 0.7:
        print(f"🔴 - API call failed for {city}")
        raise APIError(f"weather API timeout or {city}")  #raise manuale di EXCEPTION! quindi grazie alla retry_policy langgraph proverà ancora altre 4 volte!
    print(f"🟢 successfully fetched weather for {city}")
    temp = round(random.uniform(15,30),1)
    conditions = random.choice(["sunny","cloudy","rainy","partially cloudy"])
    return {
        "temperature": temp,
        "conditions": conditions
    }

def format_result(state:WeatherState):
    print(f"\n weather report for {state['city']}")
    print(f"tmperature: {state['temperature']} degrees")
    print(f"conditions: {state['conditions']}")
    return state

builder = StateGraph(WeatherState)

builder.add_node(
    "fetch_weather", fetch_weather,   #setti nome x langgraph, e la funct, e la retrypolicy
    retry_policy=RetryPolicy(
        max_attempts=5,      #max 5 tentativi
        initial_interval=1,  #attesa iniziale di 1sec
        backoff_factor=2.0,  #moltiplica progressivamente l'intervallo per 2
        max_interval=10.0,   #limite max dell'intervallo di attesa
        jitter=True,         #introduce una variazione casuale nei tempi di attesa
        retry_on=APIError    #🔥riprova soltanto quando viene sollevata questa eccezione (la mia custom)
    )
)
builder.add_node(format_result)

builder.add_edge(START, "fetch_weather")
builder.add_edge("fetch_weather", "format_result")
builder.add_edge("format_result", END)

graph = builder.compile()

try:
    result=graph.invoke({
        "city": "san francisco",
        "temperature": 0.0,
        "conditions": ""
        #stato iniziale passato a mano
    })
    print(f"\n final result: {result}")
except Exception as e:
    print(f"\n all retry attempts exhausted!: {e}")
