# 5-minute demo video script (screen recording)

Command used for all parts: `python -m matching_engine --securities data/securities.csv --commands data/demo_edge_cases.txt`

| Time | Who | Show | Say |
|------|-----|------|-----|
| 0:00-0:30 | Alvin | README + folder tree | Problem, team, module ownership, Python, how to run/test. |
| 0:30-1:00 | Anjana | `python -m pytest` (69 passed) | One test group per business rule, plus invariant tests. |
| 1:00-2:00 | Alvin | Part 1 (INFY) trade log + DEPTH | Price-time priority; S1 modified to 200 so it lost priority and S2 traded first; trade at passive price 1500.50 although buyer offered 1502. |
| 2:00-2:45 | Alvin/Anjana | Part 2 (TCS) and Part 3 (HDFCBANK) | Market order filled 2 levels and stopped before 3880 (protection 3876); self-trade cancelled the incoming order, H2 untouched. Show rejections R1-R4 and reason codes. |
| 2:45-3:45 | Ann Liya | Part 4 (RELIANCE) trades T000004-T000007 | SL1 and SL2 triggered by one trade at 2501.00; entry order respected; SL3 triggered by the cascade and runs last. |
| 3:45-4:40 | Ann Liya | Part 5 (ITC): events + DEPTH 09:32 and 09:45:10 | Trade at 473.00 (upper band) halts, remainder rests (70), market order cancelled, resumption at 09:45:05 matches from the book, no call auction. |
| 4:40-5:00 | all | Decision log + design doc | Assumptions pending Week-2 samples; stretch goals not done. |
