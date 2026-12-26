"""Sem internet: preços inventados. Rode com `python -m unittest discover -s tests -t .`"""
import os
import tempfile
import unittest
from datetime import date, datetime
from unittest import mock

import pandas as pd

import main as bot
from config import COST, MAX_TRADES
from strategy import signals, simulate

DAY = date(2026, 12, 22)                      # uma terça-feira


def bars(changes=None, days=("2026-12-22",), price=5.0, atr=0.01):
    """Um dia parado em 5,00, das 9h às 17h. `changes`: hora -> o que muda naquele candle."""
    rows = {}
    for d in days:
        for ts in pd.date_range(f"{d} 09:00", f"{d} 17:00", freq="15min", tz="America/New_York"):
            rows[ts] = dict(open=price, high=price, low=price, close=price, atr=atr, entry=False, flow_exit=False, rsi=50.0, flow=50.0)
            rows[ts].update((changes or {}).get(f"{ts:%H:%M}", {}))
    return pd.DataFrame.from_dict(rows, orient="index")


class Simulation(unittest.TestCase):
    def test_no_signal_no_trade(self):
        self.assertEqual(simulate(bars(), DAY), ([], None))

    def test_buys_on_the_open_after_the_signal(self):
        trades, _ = simulate(bars({"10:00": dict(entry=True), "10:15": dict(open=5.02, high=5.02, low=5.02, close=5.02)}), DAY)
        self.assertEqual((trades[0]["entry_ts"][11:16], trades[0]["entry"]), ("10:15", 5.02))

    def test_stop_and_target(self):
        t = simulate(bars({"10:00": dict(entry=True), "11:00": dict(low=4.98)}), DAY)[0][0]
        self.assertEqual((t["result"], t["exit"]), ("STOP_LOSS", 4.985))
        self.assertAlmostEqual(t["pnl_pct"], (4.985 / 5 - 1 - 2 * COST) * 100, places=4)
        t = simulate(bars({"10:00": dict(entry=True), "11:00": dict(high=5.03)}), DAY)[0][0]
        self.assertEqual((t["result"], t["exit"]), ("STOP_GAIN", 5.025))

    def test_the_entry_candle_counts_and_the_worst_wins(self):
        t = simulate(bars({"10:00": dict(entry=True), "10:15": dict(low=4.9, high=5.1)}), DAY)[0][0]
        self.assertEqual((t["result"], t["exit_ts"][11:16]), ("STOP_LOSS", "10:15"))

    def test_flow_exit_and_end_of_day(self):
        t = simulate(bars({"10:00": dict(entry=True), "12:00": dict(flow_exit=True, close=5.01)}), DAY)[0][0]
        self.assertEqual((t["result"], t["exit"]), ("FLUXO", 5.01))
        t = simulate(bars({"10:00": dict(entry=True)}), DAY)[0][0]
        self.assertEqual((t["result"], t["exit_ts"][11:16]), ("FECHAMENTO", "15:45"))
        trades, pos = simulate(bars({"10:00": dict(entry=True)}), DAY, finished=False)
        self.assertEqual((trades, pos["entry_ts"][11:16]), ([], "10:15"))

    def test_only_in_the_session_and_up_to_the_limit(self):
        self.assertEqual(simulate(bars({"15:45": dict(entry=True), "16:15": dict(entry=True)}), DAY)[0], [])
        many = {f"{h}:{m:02d}": dict(entry=True, low=4.9) for h in range(10, 15) for m in (0, 15, 30, 45)}
        self.assertEqual(len(simulate(bars(many), DAY)[0]), MAX_TRADES)


class Reports(unittest.TestCase):
    def setUp(self):
        self.before = os.getcwd()
        self.folder = tempfile.TemporaryDirectory()
        os.chdir(self.folder.name)
        self.addCleanup(self.folder.cleanup)
        self.addCleanup(os.chdir, self.before)

    def prices(self):
        """Dez dias úteis que sobem e descem, com candles de 15 minutos."""
        i = pd.date_range("2026-12-14", "2026-12-25 23:45", freq="15min", tz="America/New_York")
        i = i[i.day_of_week < 5]
        c = pd.Series([5 + 0.05 * ((n % 97) / 97) - 0.04 * ((n % 41) / 41) for n in range(len(i))], index=i)
        return pd.DataFrame(dict(open=c.shift(fill_value=c.iloc[0]), high=c + 0.004, low=c - 0.004, close=c, volume=0))

    def run_at(self, *when):
        """Uma compra por dia, às 10h15, que só sai no fim da sessão."""
        days = ("2026-12-21", "2026-12-22", "2026-12-23", "2026-12-24", "2026-12-25")
        with mock.patch.object(bot, "signals", lambda df: df):
            bot.main(datetime(*when, tzinfo=bot.NY), bars({"10:00": dict(entry=True)}, days))
        return sorted(os.listdir("reports")) if os.path.isdir("reports") else []

    def trades(self):
        with open("data/trades.csv", encoding="utf-8") as f:
            return f.read().splitlines()

    def test_catches_up_on_every_missed_day_once(self):
        bot.save_state({"report_day": "2026-12-21", "position": None, "day": "2026-12-25", "count": 0})      # o arquivo de antes
        self.assertEqual(self.run_at(2026, 12, 24, 14, 0), ["2026-12-22.md", "2026-12-23.md"])              # o dia 24 ainda não acabou
        self.assertEqual(len(self.trades()), 3)                                                              # o cabeçalho e dois dias
        self.assertEqual(self.run_at(2026, 12, 26, 3, 0), ["2026-12-22.md", "2026-12-23.md", "2026-12-24.md", "2026-12-25.md"])
        self.assertEqual(len(self.trades()), 5)
        self.run_at(2026, 12, 26, 9, 0)
        self.assertEqual(len(self.trades()), 5, "rodar de novo não repete nada")

    def test_the_first_run_ever_starts_today(self):
        self.assertEqual(self.run_at(2026, 12, 23, 14, 0), [])
        self.assertEqual(self.run_at(2026, 12, 23, 18, 0), ["2026-12-23.md"])

    def test_the_hour_of_the_run_does_not_change_the_day(self):
        late, soon = (simulate(signals(bot.closed_bars(self.prices(), datetime(*w, tzinfo=bot.NY))), DAY) for w in ((2026, 12, 25, 20, 0), (2026, 12, 22, 16, 0)))
        self.assertEqual(late, soon)


if __name__ == "__main__":
    unittest.main()
