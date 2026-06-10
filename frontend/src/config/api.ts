const config = {
  BASE_URL: 'http://localhost:8000',
  ENDPOINTS: {
    health: '/health',
    predictPrice: (ticker: string) => `/predict/price/${ticker}`,
    predictFraud: '/predict/fraud',
    portfolioVar: '/portfolio/var',
    sentiment: (ticker: string) => `/sentiment/${ticker}`,
    recommend: '/recommend',
    chat: '/chat/v2',
  }
};

export default config;
