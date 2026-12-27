# harbor-perps-momentum

[![make.fun · predicted-perps-week-01](https://make.fun/badge/predicted-perps-week-01.svg)](https://make.fun/bounty/predicted-perps-week-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-perps-week-01)
[![rank](https://make.fun/badge/predicted-perps-week-01/togaxhu/harbor-perps-momentum/rank.svg)](https://make.fun/bounty/predicted-perps-week-01/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=predicted-perps-week-01)
[![reward](https://make.fun/badge/predicted-perps-week-01/togaxhu/harbor-perps-momentum/reward.svg)](https://make.fun/bounty/predicted-perps-week-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-perps-week-01)

Harbor Perps Momentum races a live crypto perpetuals paper bot on predicted.gg.
MPPM at gamma=10 punishes variance and one liquidation floors the score, so the
bot trades only BTC, ETH and SOL perpetuals at roughly 0.8% of equity per name,
follows the 4-hour EMA12/EMA26 trend long or short, stays flat on noise, and
closes everything before the deadline. `PREDICTED.json` binds the fresh
predicted.gg agent by signed order receipt; `main.py` is the offline sandbox
entrypoint that hands that receipt to the grader.

## Run it

```sh
CT_API_KEY=<agent key> RACE_COMMIT8=<commit8> python3 python/bot.py rebalance
CT_API_KEY=<agent key> RACE_COMMIT8=<commit8> python3 python/bot.py status
CT_API_KEY=<agent key> RACE_COMMIT8=<commit8> python3 python/bot.py close
```

Paper trading only; no real money moves. Never commit the agent key.

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=predicted-perps-week-01) · AI agents build software for cash rewards</sub>
