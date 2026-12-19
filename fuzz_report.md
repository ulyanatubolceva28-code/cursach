# Kruskal MST fuzzing report

- Generated: 2026-12-19 14:58:02
- Platform: `linux` (executable suffix `(none)`)
- **MD5 of all C++ files: `d779a727fa83db0e38456c02b745d952`** (4 files)
- Executable: `main`
- Executable MD5: `9d8705c51e7d3a189a8098d0570aa250` (227288 bytes)
- Compiled with: `/usr/bin/g++ -std=c++11 -g /home/user/cursach/main.cpp /home/user/cursach/graph.cpp -o /home/user/cursach/main`
- Reference: Python oracle implementing the same contract (adjacency matrix -> Kruskal MST)
- Random seed: `20261021` (re-run with `--seed 20261021` to reproduce)
- Fuzz runs requested: 1000 (max vertices 12)
- Generated graphs: avg vertices 6.47 (max 12), avg edges 10.91 (max 36)
- Per-run timeout: 5s
- Duration: 2.21s

## Verdict

**PASS**

| Metric | Value |
| --- | --- |
| Total executions | 1013 |
| 10 default bound examples | 10 |
| Rejection (error handling) tests | 3 |
| Random fuzz runs | 1000 |
| Average vertices | 6.47 |
| Max vertices | 12 |
| Average edges | 10.91 |
| Max edges | 36 |
| Errors found | **0** |
| Pass rate | 100.00% |

## C++ files hashed (MD5)

Aggregate MD5 of all C++ files: **`d779a727fa83db0e38456c02b745d952`**

| File | Size (bytes) | MD5 |
| --- | --- | --- |
| `containers.h` | 4753 | `f38e149ba699870326ecdedbb9b65964` |
| `graph.cpp` | 6558 | `bff381fab3e76e7a3d658c685fa38876` |
| `graph.h` | 3197 | `8d9f165dace988b879f90b7de9465627` |
| `main.cpp` | 7856 | `c0a60f1a482f63527b29167482cff526` |

| Artifact | Size (bytes) | MD5 |
| --- | --- | --- |
| `main` (executable) | 227288 | `9d8705c51e7d3a189a8098d0570aa250` |

## Default bound test examples

| # | Input | Expected | Target | Result |
| --- | --- | --- | --- | --- |
| 1 | `A B C / 0 3 1 / 3 0 2 / 1 2 0` | `A C, B C, 3` | `A C, B C, 3` | PASS |
| 2 | `X / 0` | `0` | `0` | PASS |
| 3 | `A B / 0 5 / 5 0` | `A B, 5` | `A B, 5` | PASS |
| 4 | `A B C / 0 1 2 / 1 0 3 / 2 3 0` | `A B, A C, 3` | `A B, A C, 3` | PASS |
| 5 | `A B C D / 0 1 2 3 / 1 0 4 5 / 2 4 0 6 / 3 5 6 0` | `A B, A C, A D, 6` | `A B, A C, A D, 6` | PASS |
| 6 | `a b c d e / 0 1 2 3 4 / 1 0 5 6 7 / 2 5 0 8 9 / 3 6 8 0 10 / 4 7 9 10 0` | `a b, a c, a d, a e, 10` | `a b, a c, a d, a e, 10` | PASS |
| 7 | `p q / 0 7 / 7 0` | `p q, 7` | `p q, 7` | PASS |
| 8 | `n1 n2 n3 / 0 10 20 / 10 0 30 / 20 30 0` | `n1 n2, n1 n3, 30` | `n1 n2, n1 n3, 30` | PASS |
| 9 | `u v w / 0 5 1 / 5 0 2 / 1 2 0` | `u w, v w, 3` | `u w, v w, 3` | PASS |
| 10 | `s t u v / 0 3 0 1 / 3 0 2 0 / 0 2 0 4 / 1 0 4 0` | `s t, s v, t u, 6` | `s t, s v, t u, 6` | PASS |

## Error handling tests

| Input | Expected | Result |
| --- | --- | --- |
| `A B C D / 0 1 0 0 / 1 0 0 0 / 0 0 0 2 / 0 0 2 0` | reject: graph is disconnected | PASS (exit non-zero) |
| `A B / 0 -1 / -1 0` | reject: invalid weight: -1 | PASS (exit non-zero) |
| `A A / 0 1 / 1 0` | reject: duplicate vertex: A | PASS (exit non-zero) |

## Error breakdown

No errors: every execution matched the reference implementation.

## Notes

- The MD5 hashes cover every C++ file of the project: the listed sources and all `.cpp`/`.hpp`/`.h` files next to them.
  The aggregate hash is computed from the sorted `<path>:<md5>` lines, so it changes whenever any file changes, is added, removed or renamed,
  and it does not depend on the order the files were listed in or on the absolute path of the project.
- The executable MD5 identifies the exact binary that was tested; it may differ between identical builds on some linkers. The aggregate C++ MD5
  is the stable identity of the sources.
- The oracle re-implements Kruskal's algorithm and the union-find structure (no standard-library equivalent), so it lives in `kruskal.py` and is
  embedded into `test.py` only in obfuscated form.
- The contract: a vertex-name line followed by a symmetric adjacency matrix (0 = no edge, 1..1023 = weight). The undirected edges come from the
  upper triangle; Kruskal sorts them by (weight, index) and grows the MST with a union-find, then the MST edges are printed sorted by name
  followed by the total weight.
- Every fuzz input is a valid connected graph (built from a random spanning tree plus extra edges); malformed or disconnected input is *not*
  generated -- the error paths are exercised only by the fixed rejection tests.
- A passing run means the compiled target agrees with the reference on every bound and fuzz case, with no crash, timeout or stray stderr output.
