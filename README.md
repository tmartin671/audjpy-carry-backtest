# AUD/JPY Carry Trade Backtest

## Thesis

A currency pair like AUD/JPY has two associated interest rates, a historically low rate on the yen (≈0%) while the Australian dollar has paid 1.5%-7% for the last 25 years. Therefore if one borrows in yen, converted into dollars, every day the position is open you are able to profit from the difference in interest rate.

Two economic theories try to address this supposed risk free profit:

**Uncovered interest parity (UIP)** - This theory says that on average, the exchange rate between two currencies should adjust by the interest rate differential, negative the profit made from taking advantage of the gap. This predicts the spot according to interest rate differentials, suggesting the higher rate currency declines.

**Covered interest parity (CIP)** - CIP sets a rate for a forwards contract, where the bank agrees to exchange at the rate predicted by UIP from today's rates. It designs the rate so that no risk free profit can be made, without predicting where the spot moves.

On paper, uncovered interest parity should adjust the spot rate by exactly the rate gap, wiping out any possible profit. In practice, markets are not this rational, so carry earns money on average. Therefore, the UIP says the forward rate predicts the spot, in reality the data doesn't and our carry collects the difference, betting on how far off UIP is.

This irrationality of markets also presents risk, that slow consistent gains are offset by large sudden losses. When markets panic, everyone exits the trade at once, fleeing to the safer currency whilst simultaneously plummeting AUD/JPY. This is how it's earned its reputation as "picking up pennies in front of a steamroller".

AUD/JPY is the textbook carry pair - the commodity linked, high yield dollar against the classic low yield currency. The pair has big well-known unwinds in 2008, 2020 and 2024 to test against, making it an obvious pair to test.

Therefore our strategy question is not whether the carry trade exists, but instead when is it worth holding, and whether or not you can step aside before the steamroller arrives.

## Method

The algorithm runs the same four steps every day from Jan 2000 to Nov 2026, testing two different strategies against our benchmark. These two strategies are the plain carry, testing only for the differential, and the filtered carry, which checks if the market is on our side.

Our three strategies are:

**A - Plain carry**
- Hold as long as the rate differential is at least 1% per year in favour of AUD.

**B - Filtered carry**
- Hold when both rule A and:
  - AUD/JPY is above its 100-day rolling average - this tests that the spot rate is in our favour and the market isn't panicking.
  - 20-day volatility is below 1.5x its one year average.

**C - Benchmark**
- Always hold the trade, shows us what profit is from the differential, not just the interest rate.

Every day the algorithm:

1. **Identify** - At the day's close, check if the trade is attractive using only the rates, spot and rolling averages from that day.
2. **Take** - If the trade is attractive (either rule A or B) and we are not currently in the trade, buy AUD/JPY; if the differential ever stops being attractive, sell at close.
3. **Hold** - While holding, we profit from two things: the price move in AUD/JPY, and the interest gap for every calendar day held.
4. **Record** - The algorithm records its daily profit, splitting it into price, carry and trading costs. This way we can identify which strategy is most effective and from what movement.

### Data (all free from FRED)

We take in two parameters:
- AUD/JPY daily close
- Australia and Japan's overnight call rate, which is obtained monthly. These act as proxies for the interest a dealer actually pays from an FX forward, as this data was not available for free.

### Assumptions

- **No hindsight** - The month's interest rate is used for the following month, and the current day's position cares only about the previous day's signal.
- **Trading costs** - Averaged 0.03% of the position on open and close.
- **Leverage** - None used, but easily adjusted. In reality traders often use 3x or 10x leverage.
- **Not modelled** - No modelling of the extra spread banks charge on borrowing, margin calls and taxes.

## Results

Carry made money over 27 years, ⅔ from the interest gap itself. The filtered strategy cut the worst losses, but gave up more return than it saved - risk adjusted performance did not improve.

| Jan 2000 to Nov 2026, unlevered | Always long | A. Plain carry | B. Filtered carry |
| :-- | :-: | :-: | :-: |
| Total return | +302% | +216% | +83% |
| Annual return | 5.3% | 4.4% | 2.3% |
| Annual volatility | 14.6% | 14.1% | 8.1% |
| Sharpe ratio | 0.43 | 0.38 | 0.32 |
| Worst peak-to-trough loss | -44.6% | -44.6% | -28.5% |
| Profit from carry / from price | n/a | 93 pts / 49 pts | 52 pts / 27 pts |
| Trading costs | n/a | 0.1 pts | 10 pts |
| Time in the trade | 100% | 90% | 49% |
| Number of trades | 1 | 2 | 166 |

How each rule handled carry unwinds:

| Episode | AUD/JPY move | A. Plain carry | B. Filtered carry |
| :-- | :-: | :-: | :-: |
| Global financial crisis, Aug to Oct 2008 | -44% | -43% | -4% |
| COVID crash, Jan to Mar 2020 | -15% | 0% (flat, carry below 1%) | 0% (flat) |
| Yen carry unwind, Jul to Aug 2024 | -14% | -14% | -7% |

### What this means

- **Carry is the main driver of profits** - The interest rate gap delivered steady gains year after year. Price moves added some profit but were mainly a source of volatility.
- **The steamroller is real** - Plain carry lost 43% in three months after 2008, which was 7 years of income.
- **Filters worked when they mattered** - Rule B skipped over 2008 and most of 2024. Despite this, they were too cautious - they missed out on a lot of rebounds and riskier holds, making half the return of A for a little over half the risk.

## Limitations

The results are a test, not a tradeable strategy:

- **Rates as a proxy** - A desk uses daily FX forward points the backtest didn't have access to, also including a funding basis.
- **One pair, one period** - Further testing on different periods and different pairs truly tests the theory of the carry.
- **Parameters were set up front** - We could tune them to history to make the backtest look more promising.
