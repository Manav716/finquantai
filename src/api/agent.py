import os
import json
from datetime import datetime
from typing import TypedDict, Annotated, Optional, List, Dict
from dotenv import load_dotenv
import pandas as pd
import numpy as np
import yfinance as yf

load_dotenv()

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.tools import tool
from langgraph.graph import StateGraph, END, START
from langgraph.checkpoint.memory import MemorySaver

OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')

DATA_PATH = os.path.join(os.path.dirname(__file__), '../../data')
PROCESSED_PATH = f"{DATA_PATH}/processed"
RAW_PATH = f"{DATA_PATH}/raw"

llm = ChatOpenAI(model='gpt-4o', temperature=0, api_key=OPENAI_API_KEY)

def get_live_price(ticker: str):
    try:
        stock = yf.Ticker(ticker)
        hist = stock.history(period='1d')
        if len(hist) > 0:
            return round(float(hist['Close'].iloc[-1]), 2)
        return None
    except:
        return None

def get_technical_features(ticker: str):
    try:
        df = pd.read_csv(
            f"{PROCESSED_PATH}/{ticker.lower()}_features_with_macro.csv",
            index_col='date', parse_dates=True
        )
        latest = df.iloc[-1]
        return {
            'rsi': round(float(latest['rsi']), 2),
            'macd': round(float(latest['macd']), 4),
            'bb_position': round(float(latest['bb_position']), 4),
            'volatility_20d': round(float(latest['volatility_20d']), 6)
        }
    except:
        return {}

def calculate_portfolio_var(weights_dict, portfolio_value=1000000, confidence=0.95):
    try:
        returns = pd.DataFrame()
        for ticker in weights_dict.keys():
            df = pd.read_csv(
                f"{RAW_PATH}/{ticker.lower()}_ohlcv_2019_2024.csv",
                index_col='date', parse_dates=True
            )
            returns[ticker] = df['close'].pct_change()
        returns = returns.dropna()
        weights = np.array(list(weights_dict.values()))
        portfolio_returns = returns.dot(weights)
        var = np.percentile(portfolio_returns, (1-confidence)*100)
        cvar = portfolio_returns[portfolio_returns <= var].mean()
        sharpe = (portfolio_returns.mean()*252) / (portfolio_returns.std()*np.sqrt(252))
        return {
            'var_dollar': round(var * portfolio_value, 2),
            'cvar_dollar': round(cvar * portfolio_value, 2),
            'sharpe_ratio': round(sharpe, 4)
        }
    except Exception as e:
        return {'error': str(e)}

def simple_rag_search(query: str, company=None, k=3):
    try:
        with open(f"{PROCESSED_PATH}/rag_chunks.json", 'r') as f:
            chunks = json.load(f)
        if company:
            chunks = [c for c in chunks if c['metadata']['company'] == company.lower()]
        query_lower = query.lower()
        scored = []
        for chunk in chunks:
            text = chunk['text'].lower()
            score = sum(1 for word in query_lower.split() if word in text)
            scored.append((score, chunk))
        scored.sort(key=lambda x: x[0], reverse=True)
        return '\n\n---\n\n'.join([c['text'] for _, c in scored[:k]])
    except Exception as e:
        return f"search error: {e}"

@tool
def get_stock_price(ticker: str) -> str:
    """Get current live stock price for a ticker."""
    price = get_live_price(ticker.upper())
    return f"{ticker.upper()} current price: ${price}" if price else f"Could not fetch {ticker}"

@tool
def get_technical_analysis(ticker: str) -> str:
    """Get technical indicators for a stock including RSI, MACD, Bollinger Bands."""
    features = get_technical_features(ticker.upper())
    if not features:
        return f"No technical data for {ticker}"
    rsi = features.get('rsi', 0)
    macd = features.get('macd', 0)
    rsi_signal = 'overbought' if rsi > 70 else ('oversold' if rsi < 30 else 'neutral')
    macd_signal = 'bullish' if macd > 0 else 'bearish'
    return f"""Technical Analysis for {ticker.upper()}:
- RSI: {rsi} ({rsi_signal})
- MACD: {macd} ({macd_signal})
- BB Position: {features.get('bb_position')}
- Volatility: {features.get('volatility_20d')}
Signal: {'BULLISH' if macd > 0 and rsi < 70 else 'BEARISH' if macd < 0 else 'NEUTRAL'}"""

@tool
def calculate_var_tool(portfolio_json: str) -> str:
    """Calculate Value at Risk. Input: JSON with ticker weights summing to 1.0"""
    try:
        portfolio = json.loads(portfolio_json)
        result = calculate_portfolio_var(portfolio)
        if 'error' in result:
            return f"Error: {result['error']}"
        return f"""Portfolio Risk:
- VaR 95%: ${abs(result['var_dollar']):,.0f}
- CVaR 95%: ${abs(result['cvar_dollar']):,.0f}
- Sharpe Ratio: {result['sharpe_ratio']}"""
    except Exception as e:
        return f"Error: {str(e)}"

@tool
def search_financial_documents(query: str) -> str:
    """Search Apple and JPMorgan 10-K filings for relevant information."""
    company = None
    if 'apple' in query.lower() or 'aapl' in query.lower():
        company = 'apple'
    elif 'jpmorgan' in query.lower() or 'jpm' in query.lower():
        company = 'jpmorgan'
    context = simple_rag_search(query, company=company)
    return f"From financial documents:\n\n{context}"

tools = [get_stock_price, get_technical_analysis, 
         calculate_var_tool, search_financial_documents]
llm_with_tools = llm.bind_tools(tools)

class AgentState(TypedDict):
    user_id: str
    user_message: str
    conversation_history: Annotated[List[Dict], "history"]
    intent: str
    active_agents: List[str]
    market_analysis: Optional[Dict]
    risk_assessment: Optional[Dict]
    rag_context: Optional[str]
    final_response: str
    sources_used: List[str]
    error: Optional[str]

def safe_get(state, key, subkey=None, default='Not available'):
    val = state.get(key)
    if val is None:
        return default
    if subkey:
        return str(val.get(subkey, default))
    return val

SUPERVISOR_PROMPT = """You are WealthAdvisor, an expert financial AI assistant.

Classify the user's intent and respond with JSON:
{{
    "intent": "market_research|risk_assessment|document_research|general",
    "active_agents": ["market_agent"|"risk_agent"|"rag_agent"],
    "reasoning": "brief explanation"
}}

Rules:
- stock prices/technical analysis → market_agent
- portfolio risk/VaR → risk_agent  
- 10-K/filings/fundamentals → rag_agent
- multiple topics → multiple agents

User: {message}"""

def supervisor_node(state: AgentState) -> AgentState:
    prompt = SUPERVISOR_PROMPT.format(message=state['user_message'])
    response = llm.invoke([SystemMessage(content=prompt)])
    try:
        text = response.content
        parsed = json.loads(text[text.find('{'):text.rfind('}')+1])
        return {
            **state,
            'intent': parsed.get('intent', 'general'),
            'active_agents': parsed.get('active_agents', ['market_agent'])
        }
    except:
        return {**state, 'intent': 'general', 'active_agents': ['market_agent']}

def market_agent_node(state: AgentState) -> AgentState:
    if 'market_agent' not in (state.get('active_agents') or []):
        return state
    
    response = llm_with_tools.invoke([
        SystemMessage(content="You are a market analyst. Use tools to get real data and provide analysis."),
        HumanMessage(content=state['user_message'])
    ])
    
    tool_results = []
    sources = list(state.get('sources_used') or [])
    
    if hasattr(response, 'tool_calls') and response.tool_calls:
        for tc in response.tool_calls:
            for t in tools:
                if t.name == tc['name']:
                    try:
                        result = t.invoke(tc['args'])
                        tool_results.append(f"[{t.name}]: {result}")
                        sources.append(t.name)
                    except Exception as e:
                        tool_results.append(f"[{t.name}]: Error - {e}")
    
    final = llm.invoke([
        SystemMessage(content="You are a market analyst. Synthesize tool results into clear analysis."),
        HumanMessage(content=f"Tool results:\n{chr(10).join(tool_results) if tool_results else 'No tools called'}\n\nQuestion: {state['user_message']}")
    ])
    
    return {
        **state,
        'market_analysis': {'analysis': final.content, 'tool_results': tool_results},
        'sources_used': list(set(sources))
    }

def risk_agent_node(state: AgentState) -> AgentState:
    if 'risk_agent' not in (state.get('active_agents') or []):
        return state
    
    response = llm_with_tools.invoke([
        SystemMessage(content="You are a risk analyst. Calculate portfolio risk metrics using tools."),
        HumanMessage(content=state['user_message'])
    ])
    
    tool_results = []
    sources = list(state.get('sources_used') or [])
    
    if hasattr(response, 'tool_calls') and response.tool_calls:
        for tc in response.tool_calls:
            for t in tools:
                if t.name == tc['name']:
                    try:
                        result = t.invoke(tc['args'])
                        tool_results.append(f"[{t.name}]: {result}")
                        sources.append(t.name)
                    except Exception as e:
                        tool_results.append(f"[{t.name}]: Error - {e}")
    
    if not tool_results:
        result = calculate_var_tool.invoke(
            {'portfolio_json': '{"AAPL": 0.3, "JPM": 0.2, "XOM": 0.15, "JNJ": 0.2, "SPY": 0.15}'}
        )
        tool_results.append(f"[calculate_var_tool]: {result}")
        sources.append('calculate_var_tool')
    
    final = llm.invoke([
        SystemMessage(content="You are a risk analyst. Provide clear risk assessment."),
        HumanMessage(content=f"Risk data:\n{chr(10).join(tool_results)}\n\nQuestion: {state['user_message']}")
    ])
    
    return {
        **state,
        'risk_assessment': {'assessment': final.content, 'tool_results': tool_results},
        'sources_used': list(set(sources))
    }

def rag_agent_node(state: AgentState) -> AgentState:
    if 'rag_agent' not in (state.get('active_agents') or []):
        return state
    
    context = search_financial_documents.invoke({'query': state['user_message']})
    
    response = llm.invoke([
        SystemMessage(content="You are a financial document analyst. Answer based on the provided document excerpts. Always cite sources."),
        HumanMessage(content=f"Documents:\n{context}\n\nQuestion: {state['user_message']}")
    ])
    
    sources = list(state.get('sources_used') or [])
    sources.append('financial_documents_rag')
    
    return {**state, 'rag_context': response.content, 'sources_used': list(set(sources))}

def synthesizer_node(state: AgentState) -> AgentState:
    market = safe_get(state, 'market_analysis', 'analysis')
    risk = safe_get(state, 'risk_assessment', 'assessment')
    rag = state.get('rag_context') or 'Not requested'
    
    prompt = f"""You are WealthAdvisor, a professional financial AI assistant.

Synthesize the following analysis into a clear, actionable response.
Be specific with numbers. Cite sources. End with a clear recommendation.

User question: {state['user_message']}
Market analysis: {market}
Risk assessment: {risk}
Document research: {str(rag)[:500]}
Sources: {state.get('sources_used', [])}

Provide a comprehensive, professional response under 300 words."""

    response = llm.invoke([
        SystemMessage(content=prompt),
        HumanMessage(content="Provide the final response.")
    ])
    
    history = list(state.get('conversation_history') or [])
    history.append({'role': 'user', 'content': state['user_message'],
                    'timestamp': datetime.now().isoformat()})
    history.append({'role': 'assistant', 'content': response.content,
                    'timestamp': datetime.now().isoformat()})
    
    return {
        **state,
        'final_response': response.content,
        'conversation_history': history
    }

def route_after_supervisor(state: AgentState) -> str:
    active = state.get('active_agents') or []
    if 'market_agent' in active:
        return 'market_agent'
    elif 'risk_agent' in active:
        return 'risk_agent'
    elif 'rag_agent' in active:
        return 'rag_agent'
    return 'synthesizer'

def route_after_market(state: AgentState) -> str:
    active = state.get('active_agents') or []
    if 'risk_agent' in active:
        return 'risk_agent'
    elif 'rag_agent' in active:
        return 'rag_agent'
    return 'synthesizer'

def route_after_risk(state: AgentState) -> str:
    active = state.get('active_agents') or []
    if 'rag_agent' in active:
        return 'rag_agent'
    return 'synthesizer'

builder = StateGraph(AgentState)
builder.add_node('supervisor', supervisor_node)
builder.add_node('market_agent', market_agent_node)
builder.add_node('risk_agent', risk_agent_node)
builder.add_node('rag_agent', rag_agent_node)
builder.add_node('synthesizer', synthesizer_node)

builder.add_edge(START, 'supervisor')
builder.add_conditional_edges('supervisor', route_after_supervisor, {
    'market_agent': 'market_agent',
    'risk_agent': 'risk_agent',
    'rag_agent': 'rag_agent',
    'synthesizer': 'synthesizer'
})
builder.add_conditional_edges('market_agent', route_after_market, {
    'risk_agent': 'risk_agent',
    'rag_agent': 'rag_agent',
    'synthesizer': 'synthesizer'
})
builder.add_conditional_edges('risk_agent', route_after_risk, {
    'rag_agent': 'rag_agent',
    'synthesizer': 'synthesizer'
})
builder.add_edge('rag_agent', 'synthesizer')
builder.add_edge('synthesizer', END)

memory = MemorySaver()
wealth_advisor_graph = builder.compile(checkpointer=memory)

conversation_states: dict = {}

def run_agent(user_id: str, message: str, thread_id: str = "default") -> dict:
    config = {"configurable": {"thread_id": f"{user_id}_{thread_id}"}}
    
    history = conversation_states.get(f"{user_id}_{thread_id}", [])
    
    initial_state = {
        'user_id': user_id,
        'user_message': message,
        'conversation_history': history,
        'intent': '',
        'active_agents': [],
        'market_analysis': None,
        'risk_assessment': None,
        'rag_context': None,
        'final_response': '',
        'sources_used': [],
        'error': None
    }
    
    result = wealth_advisor_graph.invoke(initial_state, config=config)
    
    conversation_states[f"{user_id}_{thread_id}"] = result.get('conversation_history', [])
    
    return {
        'response': result.get('final_response', 'Sorry, I could not process that.'),
        'intent': result.get('intent', ''),
        'agents_used': result.get('active_agents', []),
        'sources': result.get('sources_used', [])
    }
