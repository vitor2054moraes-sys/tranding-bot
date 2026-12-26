SYMBOL      = "USDBRL=X"          # dólar em reais, no Yahoo Finance
INTERVAL    = "15m"
MINUTES     = 15                  # quantos minutos dura um candle (o mesmo do INTERVAL)
PERIOD      = "10d"

TZ          = "America/New_York"
OPEN        = (9, 30)             # a sessão simulada, no horário de Nova York
CLOSE       = (16, 0)

# Entrada: compra depois de uma queda, quando o preço dá sinal de virar
EMA_SLOW    = 80
RSI_LEN     = 14
RSI_OVERSOLD = 30
MAX_TRADES  = 3                   # por dia

# Saída
ATR_LEN     = 14
SL_ATR      = 1.5                 # stop loss = entrada - 1.5 x ATR
TP_ATR      = 2.5                 # stop gain = entrada + 2.5 x ATR
MFI_LEN     = 14
MFI_HIGH    = 70
COST        = 0.0002              # custo por operação (spread + taxas), em fração do preço

# Só para a estratégia antiga (signals_ema)
EMA_FAST    = 8

STATE_FILE  = "data/state.json"
TRADES_FILE = "data/trades.csv"
REPORT_DIR  = "reports"
