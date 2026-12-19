# Pre-registration: band additivity, free check on stored runs (dream_derivations.md §1)

Frozen: Fri Sep 25 17:12:03 BST 2026 — written before the band cells of these runs were read.

Prediction (band additivity, separated limit): in the crossover band n <= m-1 < 2n the log gap is
L_n = log(1/eps) + (1/K) sum_a log Delta_a - (1/N) sum_i log a_i(n) + O(eps). Along the fixed-energy path of the class
means to a regular simplex (t: 0 -> 0.99), the smallest class-mean distances Delta_a rise, so L_n rises and the
estimate kappa_n / L_n falls.

Data: paper_iclr/oral_v78/roadmap/interv_dev*.csv, experiment E1 (24 development networks; stratified probe K = 100,
m = 20; t in {0, 0.5, 0.9, 0.99}; residual scale eps in {0.1, 0.3, 1.0}; column L = measured log gap). Crossover band:
n = 10 and n = 15.

Statistic: per network, dL_n = L_n(t = 0.99) - L_n(t = 0) at fixed eps.
Criterion (primary, eps = 0.1): PASS if at both n = 10 and n = 15 the median over networks of dL_n is > 0 and dL_n > 0 in
at least 18 of 24 networks. eps = 0.3 and 1.0 are reported as secondary (the separated limit is approached as eps -> 0).
Reported either way.
