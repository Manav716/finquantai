# FinQuantAI — Intelligent Financial Intelligence Platform

A production-grade financial AI platform combining machine learning, deep learning, NLP, graph neural networks, RAG, and multi-agent systems. Built end-to-end from data collection to a live React dashboard.

## Architecture
Data Sources → Feature Engineering → ML Models → FastAPI → React Dashboard
↓                                    ↓
8 APIs                          LangGraph Agent
SEC Filings                     (GPT-4o + Tools)
Synthetic Data

## Three Sub-Projects

### AlphaSignal AI — Market Intelligence & Predictive Engine
- LSTM and Prophet time series forecasting (57% directional accuracy)
- FinBERT NLP sentiment analysis on financial news
- FAISS + BM25 hybrid RAG system over SEC 10-K filings
- Hybrid recommendation engine (SVD collaborative + content-based)

### RiskGuard — Real-time Risk & Fraud Detection Platform
- Two-stage fraud detection: XGBoost (precision 0.97) + GraphSAGE GNN (recall 0.94)
- Historical, parametric, and Monte Carlo VaR/CVaR calculations
- PSI-based data drift detection with automated retraining trigger
- Transaction network graph analysis with NetworkX and Neo4j-ready architecture

### WealthAdvisor — Agentic Portfolio Copilot
- LangGraph 7-node multi-agent system with supervisor-specialist pattern
- GPT-4o powered with 6 ML tools (live prices, technical analysis, VaR, RAG, sentiment)
- Persistent conversation memory with MemorySaver checkpointing
- Human-in-the-loop approval for portfolio rebalancing decisions

## Tech Stack

| Layer | Technologies |
|---|---|
| Data Collection | yfinance, Alpha Vantage API, FRED API, NewsAPI, feedparser, SEC EDGAR |
| Data Processing | pandas, numpy, PySpark-ready medallion architecture |
| ML / DL | PyTorch (LSTM), XGBoost, scikit-learn, Prophet, statsmodels |
| NLP / LLM | FinBERT, sentence-transformers, OpenAI GPT-4o, LangChain |
| Vector Search | FAISS (IndexFlatIP), BM25Okapi, cross-encoder reranking |
| Graph ML | PyTorch Geometric (GraphSAGE), NetworkX |
| Agents | LangGraph, LangChain tools, MemorySaver |
| API | FastAPI, uvicorn, Pydantic |
| Frontend | React, TypeScript, Recharts, React Router |
| MLOps | Custom experiment tracker, PSI drift detection, Evidently AI |
| Infrastructure | Docker, docker-compose |

## Data Sources

| Source | Data | Volume |
|---|---|---|
| Yahoo Finance | OHLCV prices 2019-2024 | 1,509 rows × 5 tickers |
| Alpha Vantage | RSI, SMA, EMA, Bollinger Bands | 1,510 rows × 5 tickers |
| FRED | Interest rates, CPI, unemployment, GDP | 72-316 rows per series |
| NewsAPI | Financial news headlines | 411 articles |
| RSS Feeds | Yahoo Finance, MarketWatch, Seeking Alpha | 86 articles |
| SEC EDGAR | Apple + JPMorgan 10-K filings 2025 | 816 chunks |
| Synthetic | Transaction fraud dataset | 10,000 transactions |

## Model Results

| Model | Task | Key Metric |
|---|---|---|
| ARIMA(2,1,2) | Price forecasting | DA: 45.2% (baseline) |
| Prophet | Price forecasting | DA: 61.4% |
| LSTM (PyTorch) | Return forecasting | DA: 57.1%, 42% cumulative return |
| XGBoost | Price direction | DA: 56.8% |
| XGBoost (fraud) | Fraud detection | Precision: 0.97, Recall: 0.80, AUC: 0.996 |
| GraphSAGE GNN | Fraud detection | Precision: 0.60, Recall: 0.94, F1: 0.73 |
| SVD + Hybrid | Stock recommendation | RMSE: 0.87 (5-fold CV) |
| RAG System | Document Q&A | FAISS + BM25 + cross-encoder reranking |

## Project Structure
finquantai/
├── notebooks/              # 29 Jupyter notebooks
│   ├── 01_data_collection/ # Data ingestion (7 notebooks)
│   ├── 02_eda_cleaning/    # Exploratory analysis (4 notebooks)
│   ├── 03_feature_engineering/ # Feature pipeline (3 notebooks)
│   ├── 04_time_series/     # Forecasting models (4 notebooks)
│   ├── 05_nlp_sentiment/   # NLP pipeline (2 notebooks)
│   ├── 06_rag/             # RAG system (1 notebook)
│   ├── 07_recommender/     # Recommendation engine (1 notebook)
│   ├── 08_fraud_detection/ # Fraud + GNN (3 notebooks)
│   ├── 09_risk/            # Risk management (3 notebooks)
│   └── 10_agents/          # LangGraph agent (1 notebook)
├── src/
│   ├── api/
│   │   ├── main.py         # FastAPI application
│   │   └── agent.py        # LangGraph agent module
│   ├── alphasignal/        # AlphaSignal production code
│   ├── riskguard/          # RiskGuard production code
│   └── wealthadvisor/      # WealthAdvisor production code
├── frontend/               # React TypeScript dashboard
├── data/
│   ├── raw/                # Collected data files
│   └── processed/          # Feature engineered data
├── infra/
│   └── docker/             # Dockerfiles
├── docker-compose.yml
└── README.md


## Quick Start

### Prerequisites
- Python 3.11
- Node.js 18+
- Docker (optional)
- OpenAI API key

### Local Setup

```bash
# Clone and setup
git clone https://github.com/yourusername/finquantai.git
cd finquantai

# Python environment
curl -LsSf https://astral.sh/uv/install.sh | sh
uv venv && source .venv/bin/activate
uv sync

# Environment variables
cp .env.example .env
# Add your API keys to .env

# Start API
uvicorn src.api.main:app --host 0.0.0.0 --port 8000 --reload

# Start frontend (new terminal)
cd frontend && npm install && npm start
```

### Docker

```bash
docker-compose up
```

Visit `http://localhost:3000` for the dashboard.
API docs at `http://localhost:8000/docs`.

## API Endpoints

| Endpoint | Method | Description |
|---|---|---|
| `/health` | GET | Health check |
| `/predict/price/{ticker}` | GET | ML price signal |
| `/predict/fraud` | POST | Fraud risk score |
| `/portfolio/var` | POST | VaR/CVaR calculation |
| `/sentiment/{ticker}` | GET | FinBERT sentiment |
| `/recommend` | POST | Stock recommendations |
| `/chat/v2` | POST | WealthAdvisor agent |

## Key Learnings

- **Why LSTM over ARIMA**: ACF/PACF analysis confirmed near-zero autocorrelation in returns, proving statistical models fail on financial data. LSTMs learn non-linear patterns across 60-day sequences.
- **Two-stage fraud detection**: XGBoost catches 80% of fraud with near-zero false alarms. GraphSAGE catches 94% by learning transaction network topology. Together they outperform either alone.
- **RAG over fine-tuning**: For financial document Q&A, RAG with FAISS + BM25 hybrid search outperforms fine-tuning because documents update frequently (new 10-K every year) and RAG provides cited, verifiable answers.
- **PSI drift detection**: Transaction amount distribution drift (PSI=0.22 > 0.20 threshold) triggers automated retraining — the same pattern real banks use for model governance.

## Author
Manav Agarwal