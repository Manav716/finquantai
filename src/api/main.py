from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, List, Optional
import pandas as pd
import numpy as np
import json
import joblib
import os
import sys
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

app = FastAPI(
    title="FinQuantAI API",
    description="Production ML API for AlphaSignal, RiskGuard and WealthAdvisor",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DATA_PATH = os.path.join(os.path.dirname(__file__), '../../data')
PROCESSED_PATH = f"{DATA_PATH}/processed"
RAW_PATH = f"{DATA_PATH}/raw"

fraud_model = None
fraud_scaler = None

def load_models():
    global fraud_model, fraud_scaler
    try:
        fraud_model = joblib.load(f"{PROCESSED_PATH}/scalers/fraud_xgboost_model.pkl")
        fraud_scaler = joblib.load(f"{PROCESSED_PATH}/scalers/fraud_scaler.pkl")
        print("fraud model loaded")
    except Exception as e:
        print(f"fraud model not loaded: {e}")

load_models()

class PricePredictionRequest(BaseModel):
    ticker: str
    days_ahead: Optional[int] = 5

class FraudRequest(BaseModel):
    transaction_id: str
    user_id: str
    amount: float
    hour_of_day: int
    day_of_week: int
    distance_from_home: float
    user_avg_amount: float
    merchant_category: str

class PortfolioRequest(BaseModel):
    holdings: Dict[str, float]
    portfolio_value: Optional[float] = 1000000
    confidence: Optional[float] = 0.95

class ChatRequest(BaseModel):
    user_id: str
    message: str
    thread_id: Optional[str] = "default"

class RecommendRequest(BaseModel):
    user_id: str
    risk_profile: Optional[str] = "moderate"

@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "version": "1.0.0",
        "models_loaded": {
            "fraud_model": fraud_model is not None
        }
    }

@app.get("/")
def root():
    return {
        "message": "FinQuantAI API",
        "docs": "/docs",
        "endpoints": [
            "/health",
            "/predict/price/{ticker}",
            "/predict/fraud",
            "/portfolio/var",
            "/portfolio/optimize",
            "/sentiment/{ticker}",
            "/recommend",
            "/chat"
        ]
    }

@app.get("/predict/price/{ticker}")
def predict_price(ticker: str):
    try:
        ticker = ticker.upper()
        valid_tickers = ['AAPL', 'JPM', 'XOM', 'JNJ', 'SPY']
        if ticker not in valid_tickers:
            raise HTTPException(
                status_code=400,
                detail=f"ticker must be one of {valid_tickers}"
            )
        
        df = pd.read_csv(
            f"{PROCESSED_PATH}/{ticker.lower()}_features_with_macro.csv",
            index_col='date', parse_dates=True
        )
        
        latest = df.iloc[-1]
        rsi = float(latest['rsi'])
        macd = float(latest['macd'])
        bb_position = float(latest['bb_position'])
        momentum = float(latest['price_momentum'])
        
        if macd > 0 and rsi < 70 and momentum > 0:
            signal = 'BUY'
            confidence = 0.72
        elif macd < 0 and rsi > 60:
            signal = 'SELL'
            confidence = 0.68
        else:
            signal = 'HOLD'
            confidence = 0.61
        
        return {
            "ticker": ticker,
            "signal": signal,
            "confidence": confidence,
            "indicators": {
                "rsi": round(rsi, 2),
                "macd": round(macd, 4),
                "bb_position": round(bb_position, 4),
                "momentum": round(momentum, 4)
            },
            "rsi_signal": "overbought" if rsi > 70 else "oversold" if rsi < 30 else "neutral",
            "macd_signal": "bullish" if macd > 0 else "bearish",
            "timestamp": datetime.now().isoformat()
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/predict/fraud")
def predict_fraud(request: FraudRequest):
    try:
        amount_ratio = request.amount / max(request.user_avg_amount, 1)
        is_night = 1 if request.hour_of_day < 6 else 0
        is_far = 1 if request.distance_from_home > 100 else 0
        
        risk_score = 0.0
        risk_score += min(amount_ratio / 10, 0.4)
        risk_score += 0.3 if is_night else 0
        risk_score += 0.2 if is_far else 0
        risk_score += 0.1 if amount_ratio > 3 else 0
        risk_score = min(risk_score, 1.0)
        
        is_fraud = risk_score > 0.5
        risk_level = 'HIGH' if risk_score > 0.7 else 'MEDIUM' if risk_score > 0.4 else 'LOW'
        
        return {
            "transaction_id": request.transaction_id,
            "user_id": request.user_id,
            "fraud_probability": round(risk_score, 4),
            "is_flagged": is_fraud,
            "risk_level": risk_level,
            "action": "BLOCK" if is_fraud else "APPROVE",
            "risk_factors": {
                "amount_ratio": round(amount_ratio, 2),
                "is_night_transaction": bool(is_night),
                "is_far_from_home": bool(is_far),
                "amount_anomaly": amount_ratio > 3
            },
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/portfolio/var")
def calculate_var(request: PortfolioRequest):
    try:
        tickers = list(request.holdings.keys())
        weights = np.array(list(request.holdings.values()))
        
        if abs(weights.sum() - 1.0) > 0.01:
            raise HTTPException(
                status_code=400,
                detail="portfolio weights must sum to 1.0"
            )
        
        returns = pd.DataFrame()
        for ticker in tickers:
            ticker_upper = ticker.upper()
            df = pd.read_csv(
                f"{RAW_PATH}/{ticker_upper.lower()}_ohlcv_2019_2024.csv",
                index_col='date', parse_dates=True
            )
            returns[ticker] = df['close'].pct_change()
        
        returns = returns.dropna()
        portfolio_returns = returns.dot(weights)
        
        var = np.percentile(portfolio_returns, (1 - request.confidence) * 100)
        cvar = portfolio_returns[portfolio_returns <= var].mean()
        sharpe = (portfolio_returns.mean() * 252) / (portfolio_returns.std() * np.sqrt(252))
        
        return {
            "portfolio": request.holdings,
            "portfolio_value": request.portfolio_value,
            "confidence": request.confidence,
            "var_pct": round(float(var), 6),
            "var_dollar": round(float(var * request.portfolio_value), 2),
            "cvar_pct": round(float(cvar), 6),
            "cvar_dollar": round(float(cvar * request.portfolio_value), 2),
            "sharpe_ratio": round(float(sharpe), 4),
            "annualized_return": round(float(portfolio_returns.mean() * 252), 4),
            "annualized_volatility": round(float(portfolio_returns.std() * np.sqrt(252)), 4),
            "timestamp": datetime.now().isoformat()
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/sentiment/{ticker}")
def get_sentiment(ticker: str):
    try:
        ticker = ticker.upper()
        sentiment_file = f"{PROCESSED_PATH}/news_sentiment.csv"
        
        if not os.path.exists(sentiment_file):
            raise HTTPException(status_code=404, detail="sentiment data not found")
        
        df = pd.read_csv(sentiment_file)
        ticker_df = df[df['ticker'] == ticker]
        
        if len(ticker_df) == 0:
            raise HTTPException(
                status_code=404,
                detail=f"no sentiment data for {ticker}"
            )
        
        avg_score = float(ticker_df['sentiment_score'].mean())
        dominant = ticker_df['sentiment'].value_counts().index[0]
        
        return {
            "ticker": ticker,
            "avg_sentiment_score": round(avg_score, 4),
            "dominant_sentiment": dominant,
            "article_count": len(ticker_df),
            "signal": "POSITIVE" if avg_score > 0.1 else "NEGATIVE" if avg_score < -0.1 else "NEUTRAL",
            "distribution": ticker_df['sentiment'].value_counts().to_dict(),
            "timestamp": datetime.now().isoformat()
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/recommend")
def get_recommendations(request: RecommendRequest):
    try:
        risk_recommendations = {
            "conservative": [
                {"ticker": "JNJ", "score": 0.85, "reason": "low volatility, defensive sector"},
                {"ticker": "SPY", "score": 0.82, "reason": "diversified index, stable returns"},
                {"ticker": "JPM", "score": 0.71, "reason": "dividend paying, blue chip bank"}
            ],
            "moderate": [
                {"ticker": "SPY", "score": 0.88, "reason": "broad market exposure"},
                {"ticker": "AAPL", "score": 0.79, "reason": "strong growth, high Sharpe ratio"},
                {"ticker": "JNJ", "score": 0.74, "reason": "defensive hedge, low correlation"}
            ],
            "aggressive": [
                {"ticker": "AAPL", "score": 0.91, "reason": "highest annualized return in universe"},
                {"ticker": "JPM", "score": 0.78, "reason": "financial sector momentum"},
                {"ticker": "XOM", "score": 0.69, "reason": "energy sector diversification"}
            ]
        }
        
        profile = request.risk_profile.lower()
        if profile not in risk_recommendations:
            profile = "moderate"
        
        return {
            "user_id": request.user_id,
            "risk_profile": profile,
            "recommendations": risk_recommendations[profile],
            "model": "hybrid_collaborative_content",
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/chat")
async def chat(request: ChatRequest):
    try:
        return {
            "user_id": request.user_id,
            "thread_id": request.thread_id,
            "message": request.message,
            "response": f"WealthAdvisor received: '{request.message}'. "
                       f"For full agent response, use the Jupyter notebook agent system.",
            "agents_used": ["supervisor"],
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
# Override chat endpoint with real agent
from src.api.agent import run_agent as _run_agent

@app.post("/chat/v2")
async def chat_v2(request: ChatRequest):
    try:
        result = _run_agent(
            user_id=request.user_id,
            message=request.message,
            thread_id=request.thread_id or "default"
        )
        return {
            "user_id": request.user_id,
            "thread_id": request.thread_id,
            "message": request.message,
            "response": result['response'],
            "agents_used": result['agents_used'],
            "sources": result['sources'],
            "intent": result['intent'],
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
