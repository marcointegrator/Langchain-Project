# LLM Chat
Applicazione web conversazionale costruita con **Flask** e **LangChain**, che mette a disposizione un assistente AI multi-tool con autenticazione utente, cronologia chat persistente e parametri del modello configurabili dall’interfaccia.
## Descrizione
LLM Chat permette di dialogare con un agente intelligente capace di rispondere in linguaggio naturale, cercare informazioni sul web, eseguire calcoli matematici e adattare il proprio comportamento al dominio della richiesta (coding, scienza, traduzione, scrittura, ecc.).
L’applicazione combina:
- un **backend Flask** per autenticazione, gestione sessioni e persistenza su SQLite;
- un **agente LangChain** basato su **Claude Haiku 4.5**;
- un **classificatore di dominio** locale tramite **Ollama** (`llama3.2:1b`);
- una **interfaccia chat** in italiano con rendering Markdown.
## Funzionalità principali
- **Registrazione e login** con password hashate (Werkzeug)
- **Chat interattiva** con cronologia in sessione
- **Salvataggio chat** su database SQLite
- **Caricamento ed eliminazione** delle conversazioni passate
- **Parametri configurabili** dall’UI:
  - `temperature` (0–1)
  - `top_k` (0–100)
  - `max_tokens`
- **Prompt dinamico** in base al dominio rilevato dalla query
- **Summarization middleware** per gestire conversazioni lunghe
- **Tool calling** integrato nell’agente
## Tool disponibili
| Tool | Descrizione |
|------|-------------|
| `basic_tavily_search` | Ricerca web rapida (Tavily, profondità basic) |
| `advanced_tavily_search` | Ricerca web approfondita (Tavily, profondità advanced) |
| `calculator` | Calcoli matematici con SymPy/NumPy (aritmetica, equazioni, derivate, integrali, matrici, statistiche) |
| `time` | Data e ora corrente |
## Architettura
Utente (browser) ↓ Flask (app.py) ├── Autenticazione / sessioni ├── SQLite (users, chats, messages) └── Agente LangChain (llm/agent.py) ├── Claude Haiku 4.5 (risposta principale) ├── Ollama llama3.2:1b (classificazione dominio) ├── Dynamic prompt middleware ├── Summarization middleware └── Tools (Tavily, calculator, time)

## Struttura del progetto
llm_app/ ├── app.py # Applicazione Flask e route HTTP ├── llm/ │ ├── agent.py # Costruzione agente, tool e middleware │ ├── llm.py # Versione CLI dell’agente (uso da terminale) │ ├── math_tools.py # Motore matematico SymPy/NumPy │ └── messages.py # Serializzazione messaggi LangChain ↔ session Flask ├── sql/ │ └── tables.sql # Schema database ├── templates/ │ ├── chat_interface.html │ ├── login.html │ └── register.html ├── static/ │ ├── style.css │ └── app.js └── .env # Variabili d’ambiente (non committare)


## Requisiti
- Python 3.12+
- [Ollama](https://ollama.com/) con modello `llama3.2:1b` installato localmente
- API key **Anthropic** (Claude)
- API key **Tavily** (ricerca web)
### Dipendenze principali
- Flask
- LangChain + LangChain Anthropic
- langchain-tavily
- python-dotenv
- SymPy, NumPy
- Werkzeug
## Installazione
```bash
cd llm_app
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install flask langchain langchain-anthropic langchain-tavily python-dotenv sympy numpy
