# trading-bot

Bot **observador**: simula uma estratégia de compra no dólar (`USDBRL=X`, preços do Yahoo Finance) e escreve um relatório por dia.
Ele não manda ordem para nenhuma corretora e não usa dinheiro.

Roda sozinho no **GitHub Actions**, de segunda a sexta, depois do fechamento da sessão simulada: das 9h30 às 16h de Nova York, em
candles de 15 minutos.

## A estratégia

- **Compra** na abertura do candle seguinte ao sinal. O sinal sai num candle fechado e pede três coisas:
  - preço abaixo da média de 80 candles;
  - RSI abaixo de 30 há pouco tempo, e agora subindo;
  - fechamento acima da máxima do candle anterior.
- **Sai** no que vier primeiro: stop (1,5 × ATR abaixo da entrada), alvo (2,5 × ATR acima), queda do fluxo depois de esticar, ou o fim
  do dia. Se o mesmo candle tocar no stop e no alvo, vale o stop.
- **Até 3 operações por dia**, com 0,02% de custo na entrada e na saída.

O "fluxo" é o MFI, que precisa de volume. O câmbio do Yahoo vem sem volume; nele, o fluxo é o próprio RSI.

## Como ele roda

O GitHub atrasa e pula execuções agendadas. A versão antiga dependia de rodar a cada 15 minutos e perdia a maior parte dos dias. Agora, a
cada execução, o bot refaz todo dia já encerrado que está sem relatório, candle por candle. O resultado depende só dos preços, e não da
hora em que ele rodou. O Yahoo guarda 10 dias destes candles: é o quanto ele consegue recuperar.

Cada relatório diz quando foi gerado. Os de antes de 22/12/2026 são da versão antiga.

| Arquivo | O que faz |
|---|---|
| `main.py` | acha os dias sem relatório, simula e grava |
| `strategy.py` | preços, indicadores, a simulação de um dia e o backtest |
| `config.py` | o ativo, o horário e os números da estratégia |
| `tests/` | os testes, com preços inventados |
| `data/state.json` | o último dia com relatório |
| `data/trades.csv` | as operações simuladas (criado na primeira) |
| `reports/` | um relatório por dia |
| `.github/workflows/bot.yml` | o agendamento, os testes e a gravação |

## Rodar no seu computador

Com Python 3.12:

```bash
pip install -r requirements.txt
python main.py                                  # os relatórios que faltam
python strategy.py                              # o backtest dos últimos 10 dias, com as mesmas regras
python -m unittest discover -s tests -t .       # os testes, sem internet
```

Na página do GitHub: aba **Actions**, `bot-observador`, **Run workflow**.

## Limites

- **Dez dias de candles são pouco** para dizer se a estratégia funciona. Em 26/12/2026, o backtest tinha uma operação só, com perda.
- **O preço do Yahoo não é o que uma corretora pagaria.** O custo é uma estimativa fixa.
- **Projeto educacional.** Não é recomendação de investimento.
