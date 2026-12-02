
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

llm_with_tools = llm.bind_tools({get_weather, calculate_tip}) #dice al llm quali strumenti ha a disposizione, li puo usare se capisce che ne ha bisogno

weather_prompts = "what's the weather in tokyo"
tip_prompt = "calculate a 20% tip on a $50 bill"

response = llm_with_tools.invoke(weather_prompts)  #🔥LLM decide quali tool utilizzare, return una richiesta di esecuzione del tool in response.tool_calls
#ora la risposta llm (che è un AIMessage, ma il field result.content potrebbe anche essere vuoto, cmnq in questo step non è importante response.content) dentro di se ha e.g. questi metadati
# response.tool_calls = [  #ovviamente contiene solo i tools che ha utilizzato l'llm, non tutti i tools a disposizione dell'llm
#     {
#         "name": "get_weather",
#         "args": {
#             "city": "tokyo"
#         },
#         "id": "call_123"
#     }
# ]
#ATTUALMENTE THE TOOL NON E' ANCORA ESEGUITO!! LLM HA SEMPLICEMENTE RICHIESTO DI ESEGUIRLO

tool_calls = response.tool_calls  #retrieve name of the tools of the llm
messages = weather_prompts + [response]

tools_map = {
    "get_weather": get_weather,
    "calculate_tip": calculate_tip
}

for tool_call in tool_calls:
    selected_tool = tools_map[tool_call["name"]]
    result = selected_tool.invoke(tool_call["args"])    #ESEGUE REALMENTE LA FUNCT TARGET @Tool e.g.get_weather(city="Tokyo")!. il result sara e.g."The weather in Tokyo is sunny."(llm generated)
    messages.append(  
        ToolMessage(  #creaimo un ToolMessage e mettiamolo nella list di messages
            content=str(result),
            tool_call_id=tool_call["id"]
        )
    )

final_response = llm_with_tools.invoke(messages)   #5. L'LLM legge tuttti risultati (HumanMessage(il weather_prompt)--response(quando hai chiesto a llm quali tools deve utilizzare)--ToolMessage) e genera la risposta finale

print(final_response.content)
