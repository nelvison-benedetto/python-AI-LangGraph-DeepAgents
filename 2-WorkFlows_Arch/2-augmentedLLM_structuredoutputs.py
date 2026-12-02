
from typing import List, Annotated, TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages

from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field
import json


#setti che LLM deve restituire informazioni in una struttura precisa, anziché una risposta in testo libero

class ProductReview(BaseModel):  #struttura che voglio ottenere. con Pydantic definisci e validi la struttura dati
    product_name: str = Field(description="name of the product")  #la description è la descrizione del field, che serve anche per settare cosa deve estrarre l'llm 
    sentiment: str = Field(description="overall sentiment: positive, negative or neutral")
    rating: int = Field(description="rating from 1-5", ge=1, le=5 )  #min=1, max=5
    pros: list[str] = Field(description="list of positive aspects")
    cons: list[str] = Field(description="list of negative aspects")
    summary: str = Field(description="brief summary of the review")

llm = ChatOpenAI(model="gpt-4o")

structured_llm = llm.with_structured_output(ProductReview)  #dici a langgraph che l'output result deve rispettare struttura ProductReview (quindi no testo libero)

prompt = ChatPromptTemplate.from_messages([   #template x la conversation, system->definisce il comportamento che vuoi dall'LLM   user->contiene la recensione da analizzare.
    ("system", "you are a product review analyzer. Extract structured info from reviews"), 
    ("user", "{review_text}")
])

chain = prompt | structured_llm   #langchain, il risultato del primo componente diventa l'input del secondo

review_text = """"i bought this wireless mouse last month and it's been mostly great. however, the scroll wheel is a bit stiff and makes clicking sounds. also, it's quite expensive compared to similar models. overall, i'd give it 4 out of 5 stars."""

result = chain.invoke({  #esegui tutta la pipeline
    "review_text": review_text   #passa il param 
})

print(json.dumps(result.model_dump(), indent=2 ))   #model_dump() converte l'obj Pydantic in un normale dizionario python, json.dumps(data, indent=2) converte il dizionario python in una str JSON formattata (indent=2 x rendere il json piu leggebile)

