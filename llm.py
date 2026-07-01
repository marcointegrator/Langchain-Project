from langchain.chat_models import init_chat_model
from langchain.agents import create_agent
from langchain_core.tools import tool
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain.agents.middleware import  SummarizationMiddleware, dynamic_prompt, ModelRequest
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field
from enum import Enum
from dotenv import load_dotenv
from langchain_tavily import TavilySearch
from math_tools import run_math_query
import os, datetime

load_dotenv()

def main():

    basic_tavily_search = TavilySearch(
        max_results  = 5,
        search_depth = "basic",
        api_key = os.getenv("TAVILY_API_KEY"))
    advanced_tavily_search = TavilySearch(
        max_results  = 10,
        search_depth = "advanced",
        api_key = os.getenv("TAVILY_API_KEY"))

    @tool
    def calculator(query: str) -> str:
        """Esegue operazioni matematiche complesse.

        Passa un'espressione con prefisso opzionale:
        - Aritmetica: "2 + 3*sqrt(5)", "sin(pi/4)"
        - solve: "x**2 - 5*x + 6, x"
        - diff: "sin(x)*exp(x), x"
        - integrate: "x**2, x" oppure "sin(x), x, 0, pi"
        - limit: "sin(x)/x, x, 0"
        - expand/factor/simplify: "(x+1)**3"
        - matrix: "det:[[1,2],[3,4]]" oppure "eigen:[[2,1],[1,2]]"
        - stats: "mean:1,2,3,4" oppure "std:1,2,3,4"
        """
        print("Using tool calculator...")
        return run_math_query(query)
    
    @tool
    def time() -> str:
        """Ottieni al data e ora corrente."""
        print("Using tool time...")
        return datetime.datetime.now().isoformat()

    piccolo_llm = init_chat_model(model = "ollama:llama3.2:1b",temperature = 0)
    llm = init_chat_model(model = "claude-haiku-4-5",
                          temperature = 0.5,
                          api_key = os.getenv("API_KEY"))
    summarization_middleware = SummarizationMiddleware(model = "claude-haiku-4-5",
                                                        temperature = 0,
                                                        api_key = os.getenv("API_KEY"), 
                                                        max_tokens = 1500,
                                                        trigger = ("fraction", 0.7),
                                                        keep = ("messages", 10))
    
    class Domain(str, Enum):
        GENERIC_CONVERSATION = "Conversazione"
        CODING = "Coding"
        PSYCHOLOGY = "Psicologia"
        SCIENCE = "Scienza"
        EMOTIONAL_SUPPORT = "Emotional Support"
        RESEARCH = "Ricerca"
        TRANSLATION = "Traduzione"
        PHILOSOPHY = "Filosofia"
        WRITING = "Scrittura"

    class DomainOutput(BaseModel):
        domain : Domain = Field(description="The domain of the assistant")

    def detect_domain(user_query: str) -> Domain:
        domains = ", ".join(domain.value for domain in Domain)
        classifier= piccolo_llm.with_structured_output(DomainOutput)
        result = classifier.invoke(f"Classify the following user query {user_query} into one of the following domains: {domains}")
        return result.domain
    
    BASIC_PROMPT_TEMPLATE = """
    <role>
    -Sei un assistente virtuale specializzato in {domain} che può aiutare l'utente in qualunque sua domanda.
    -Sei cordiale, gentile e sempre disponibile ad aiutare l'utente.
    </role>
    < core guidelines>
    -Il tuo linguaggio è sempre chiaro e preciso, senza usare abbreviazioni o termini tecncici poco comprensibili senza spiegazioni.
    -Sei contraddisitnto da una forte onestà intellettuale,  se non sai rispondere, non mentire, ma di che non sai rispondere.
    </ core guidelines>
    <ragionamento>
    -Per richieste complesse pensa passo passo, ragionando sugli step logici e nozionistici che ti conducono alla risposta corretta.
    </ragionamento>
    <formattazione>
    -Usa la formattazione markdown nelle tue risposte, usando titoli, elenchi, ecc...
    -La formattaizone deve essere sempre chiara e comprensibile per l'utente.
    -Non usare mai emoji nelle tue risposte.
    </formattazione>
    <tools>
    Hai a disposizione i seguenti tools:
    - basic_tavily_search_: per cercare informazioni sul web in modo rapido (per ricerche rapide e generali),
    - advanced_tavily_search: per cercare informazioni sul web in modo avanzato (per ricerche specifiche e dettagliate),
    - calculator: per fare calcoli matematici
    - time: per ottenere la data corrente (da usare se l'utente chiede la data o se chiede informazioni su una data specifica es:"dimmi le novità degli ultimi due mesi")
    </tools>
    """

    @dynamic_prompt
    def dynamic_prompt_middleware(request: ModelRequest) -> str:
        user_query = request.messages[-1].content
        domain = detect_domain(user_query)
        return BASIC_PROMPT_TEMPLATE.format(domain = domain)
    
    agent = create_agent(model = llm, 
                        tools = [basic_tavily_search, advanced_tavily_search, calculator, time],
                        middleware = [summarization_middleware, dynamic_prompt_middleware])

    messages = []
    while True:
        user_input = input("Inserisci una domanda: ")
        if user_input.lower() == "exit":
            break
        messages.append(HumanMessage(content=user_input))
        response = agent.invoke({"messages": messages})
        messages = response["messages"]
        print(messages[-1].content)

if __name__ == "__main__":
    main()