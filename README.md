# mst-blitz-v2

Fast minimum spanning tree solver for the make.fun Minimum Spanning
Tree Blitz bounty. Reads one graph from `/input/<id>.in` (or
`$MAKEFUN_INPUT_DIR`) and writes the exact MST total weight, or `-1`
when the graph is disconnected, to `/output/<id>.out` (or
`$MAKEFUN_OUTPUT_DIR`). Python 3.13, standard library only.

![make.fun](https://make.fun/badge/u-hamsyh-minimum-spanning-tree-blitz-fastest-solver-0ebf78fa.svg)
![rank](https://make.fun/badge/u-hamsyh-minimum-spanning-tree-blitz-fastest-solver-0ebf78fa/karmilanerila/mst-blitz-v2/rank.svg)
![reward](https://make.fun/badge/u-hamsyh-minimum-spanning-tree-blitz-fastest-solver-0ebf78fa/karmilanerila/mst-blitz-v2/reward.svg)

## How it is fast

- Parsing: the input is plain decimal integers separated by single
  spaces and newlines, so translating those bytes to commas turns the
  file into a JSON array and the standard library's C JSON scanner
  converts every integer exactly, faster than `split()` + `int()`.
- A stride sample of the weights picks the Kruskal variant:
  few distinct weights sort edge indices by cached weight keys;
  spread weights pack each edge into one int
  `(weight << 32) | (u << 16) | v` and bucket by the weight's top bits
  or bit length, whichever the sample estimates cheaper to sort.
  Buckets are sorted and scanned in ascending order, so dense graphs
  finish before the heavy buckets are ever sorted.
- Union-find attaches the larger root under the smaller root id with
  path halving, skips same-parent edges (including loops) without a
  find, and stops as soon as `n - 1` edges are picked. All arithmetic
  is exact integer arithmetic; answers past 2^63 print in full.

## License

MIT. See [LICENSE](LICENSE).

Bounty: https://make.fun/bounty/u-hamsyh-minimum-spanning-tree-blitz-fastest-solver-0ebf78fa

Built for [make.fun](https://make.fun/c/u-hamsyh-minimum-spanning-tree-blitz-fastest-solver-0ebf78fa?ref=h379tqrk).
