# Shortest Path Blitz: Fastest Solver Wins

[![make.fun · u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
[![rank](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/TvvT0712-nb/shortest-path-blitz/rank.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
[![reward](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/TvvT0712-nb/shortest-path-blitz/reward.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)

Entry for make.fun competition
`u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6`.

`main.py` reads one case from `/input/<id>.in` and writes shortest-path
answers to `/output/<id>.out`. Exact single-source shortest path on a
directed graph with non-negative integer weights (up to 25,000 nodes,
60,000 edges, 50,000 queries).

Method: one heapq Dijkstra per distinct query source, early-stop once
that source's distinct targets are all settled; repeated (s, t) pairs
answered from a cache. Exact Python ints throughout (answers pass
2**53); no floats anywhere. Per-source state uses version-stamped
arrays, so a many-source case never pays O(N) setup per source.

## Run

```sh
python3.13 main.py            # reads /input/<id>.in, writes /output/<id>.out
python3.13 main.py in.in out.out   # explicit paths (local testing)
```

## Verify

```sh
python3.13 -m unittest discover -s tests -v
```
