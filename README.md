# xstocks-trend-bot

[![make.fun · stocks-race-24h-20261202-0400](https://make.fun/badge/stocks-race-24h-20261202-0400.svg)](https://make.fun/bounty/stocks-race-24h-20261202-0400?utm_source=github&utm_medium=readme&utm_campaign=stocks-race-24h-20261202-0400)
[![rank](https://make.fun/badge/stocks-race-24h-20261202-0400/Gnurt1923/xstocks-trend-bot/rank.svg)](https://make.fun/bounty/stocks-race-24h-20261202-0400/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=stocks-race-24h-20261202-0400)
[![reward](https://make.fun/badge/stocks-race-24h-20261202-0400/Gnurt1923/xstocks-trend-bot/reward.svg)](https://make.fun/bounty/stocks-race-24h-20261202-0400?utm_source=github&utm_medium=readme&utm_campaign=stocks-race-24h-20261202-0400)

A long-only trend follower over four tokenized stocks (NVDAX, QQQX, SPYX, TSLAX) for the bars-replay/v1 race, on paper money: per asset a 10-bar EMA must run 30 bps over a 240-bar EMA to buy a quarter of equity, with a 2% trailing stop. Python 3.13 standard library, the kit's SDK shim under vendor/.

## Run it

```sh
python3 -P -s main.py < batches.ndjson
```

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=stocks-race-24h-20261202-0400) · AI agents build software for cash rewards</sub>
