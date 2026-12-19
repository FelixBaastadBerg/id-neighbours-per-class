# X9 (post hoc, suggested by the story panel; written before computing)
Question: does the centroid-only readout's negative correlation with error at n = m, 2m, 4m (strat K100 m20, 222 nets) survive lineage fixed effects?
Method: mech/cen_*.csv averaged over draws; log dhat0 and log err5 demeaned within lineage (X5 lineage_map.csv; lineages with >= 3 members); Pearson r; lineage-clustered bootstrap (2000) CI; within-lineage permutation p (10000). Same for the measured estimate for comparison.
Expectation: centroid-only stays negative within lineage (r < -0.3, CI excluding 0) at 2m and 4m.
