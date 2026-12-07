SDS 20261129

This subfolder holds the All of Us CDRv9 analysis of HbA1c.

Design: step 01 makes the eligible IDs, step 02 makes a filtered lab values
version (`LABS_NAME`), step 03 builds cohorts once per lab values version
(`COHORT_NAME`), and step 04 runs experiments that reuse those cohorts. Each
notebook sets these names by hand:

```
hba1c/
  ids.tsv, pcs.tsv, thresholds.tsv
  labs_<LABS_NAME>/            (02)
    lab_values.tsv
    cohort_<COHORT_NAME>/      (03)
      cohorts.tsv, cohort_distances.tsv
      run_<RUN_NAME>/          (04)
```

+ Plan:
  + Eligibility changes (like keeping HbA1c 3-12) should be a new `LABS_NAME`
    in 02, since changes who can be in a cohort
  + Method tests (like quantile-based shift) are added to the tool as new
    flags, with the current implementation as the default and the new method
    as an option.
    

*TODO: update once finalized.*
