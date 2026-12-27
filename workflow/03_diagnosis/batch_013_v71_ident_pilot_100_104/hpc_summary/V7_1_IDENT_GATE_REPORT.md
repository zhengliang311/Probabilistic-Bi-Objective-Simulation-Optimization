# FH-HetKG v7.1 identification

360 new runs across nine cells, eight arms and five seeds, paired with 270 frozen runs. G1 through G4 remain withheld and G5 is pending.

- ED-Staff-24 pooled strict HV 0.705091512 from 140 runs.
- Microgrid-BESS-24 pooled strict HV 0.0280024045 from 140 runs.

## Phase-1 targets

- ED-Staff-24 B=300 MISSED  HV ≥ .52786474, U > .20890349, CVR < .37777778, no fallbacks. Observed 0.31349077, 0.127579221, 0.234285714 and 0 fallbacks.
- ED-Staff-24 B=300 vs Hom MET  ΔHV +0.0067759975, ΔU +0.1028986.
- ED-Staff-24 B=300 vs Gauss MISSED  ΔHV -0.076185239, ΔCVR -0.11571429.
- ED-Staff-24 B=800 MISSED  HV > .61760256, U > .25832843, CVR < .15079365, no fallbacks. Observed 0.405327429, 0.146812037, 0.24 and 0 fallbacks.
- ED-Staff-24 B=800 vs Hom MISSED  ΔHV -0.10359104, ΔU -0.054187144.
- ED-Staff-24 B=800 vs Gauss MISSED  ΔHV -0.10543555, ΔCVR +0.086428571.
- Microgrid-BESS-24 B=300 MISSED  HV ≥ .018291594, U ≥ .01223518, CVR = 0, no fallbacks. Observed 0.0116566929, 0.00738619288, 0.4 and 2 fallbacks.
- Microgrid-BESS-24 B=300 vs Hom MET  ΔHV +0.0019667345, ΔU +0.010628979.
- Microgrid-BESS-24 B=300 vs Gauss MET  ΔHV +0.0033023028, ΔCVR -0.1.
- Microgrid-BESS-24 B=800 MISSED  HV ≥ .017840402, U > .011412998, CVR < .04, no fallbacks. Observed 0.0100444672, 0.00113432301, 0.44 and 2 fallbacks.
- Microgrid-BESS-24 B=800 vs Hom MISSED  ΔHV +0.00045225509, ΔU -0.0038812868.
- Microgrid-BESS-24 B=800 vs Gauss MET  ΔHV +0.0053472322, ΔCVR -0.16.
- Het-RZDT2 B=300 MISSED  HV 0.738586934 against > 0.93059084, ΔHV vs Hom -0.19547294, two islands on the feasible in-box front 2/5.
- Het-RZDT2 B=800 MISSED  HV 0.910480884 against > 0.92445765, ΔHV vs Hom -0.026578727, two islands on the feasible in-box front 4/5.
- Het-RZDT2 B=800 high coverage MISSED  HV target ≥ .99. Difference from historical Commit -0.080813376.
- HD-Spectral-30 B=500 MISSED  Physical log-variance RMSE 0.16272505 against ≤ .33, HV 0.95085231 against ≥ .95785. Seed 100 spectral, Seed 101 spectral, Seed 102 spectral, Seed 103 spectral, Seed 104 spectral.
- HD-Skewed-20 B=500 MISSED  HV 0.971789333 against > .9682, U 0.564331239 against > .56661. ΔHV vs Gauss +0.031019278, ΔCVR -0.038051948.
- Homo-Null-20 B=500 MISSED  Absolute normalized HV gap 0.00901634152, registered absolute paired gap 0.0090163415200693372 against < .01, CVR 0.01 against ≤ .01.

## Matched operational outcomes

Differences subtract each comparator from the flagship. Counts give wins, ties and losses in that order, with lower CVR preferred.

- ED-Staff-24 B=300 vs FH-HetKG-Hom hv +0.006776 (2/0/3), cvr -0.00571429 (1/2/2), u_beta +0.102899 (2/0/3).
- ED-Staff-24 B=800 vs FH-HetKG-Hom hv -0.103591 (2/0/3), cvr -0.0292308 (1/1/3), u_beta -0.0541871 (2/0/3).
- Microgrid-BESS-24 B=300 vs FH-HetKG-Hom hv +0.00196673 (1/3/1), cvr +0 (0/5/0), u_beta +0.010629 (3/1/1).
- Microgrid-BESS-24 B=800 vs FH-HetKG-Hom hv +0.000452255 (2/1/2), cvr +0.206667 (1/2/2), u_beta -0.00388129 (2/0/3).
- ED-Staff-24 B=300 vs FH-HetKG-Gauss hv -0.0761852 (1/1/3), cvr -0.115714 (2/2/1), u_beta -0.0195633 (1/1/3).
- ED-Staff-24 B=800 vs FH-HetKG-Gauss hv -0.105436 (1/1/3), cvr +0.0864286 (2/2/1), u_beta -0.0357694 (1/1/3).
- Microgrid-BESS-24 B=300 vs FH-HetKG-Gauss hv +0.0033023 (2/2/1), cvr -0.1 (1/4/0), u_beta +0.00250344 (2/2/1).
- Microgrid-BESS-24 B=800 vs FH-HetKG-Gauss hv +0.00534723 (3/2/0), cvr -0.16 (1/4/0), u_beta +0.00292368 (3/1/1).
- ED-Staff-24 B=300 vs FH-HetKG-Commit hv +0.146158 (4/0/1), cvr -0.165714 (2/2/1), u_beta +0.172055 (4/0/1).
- ED-Staff-24 B=800 vs FH-HetKG-Commit hv -0.0266797 (2/0/3), cvr +0.015 (1/2/2), u_beta -0.0350863 (2/0/3).
- Microgrid-BESS-24 B=300 vs FH-HetKG-Commit hv -0.00129318 (2/1/2), cvr -0.03 (2/2/1), u_beta -0.000544659 (3/0/2).
- Microgrid-BESS-24 B=800 vs FH-HetKG-Commit hv -0.00296499 (2/0/3), cvr +0.215 (1/2/2), u_beta -0.00244625 (2/0/3).
- ED-Staff-24 B=300 vs FH-HetKG-FirstSign hv -0.0194041 (2/0/3), cvr -0.0542857 (1/2/2), u_beta +0.0810372 (2/0/3).
- ED-Staff-24 B=800 vs FH-HetKG-FirstSign hv -0.116702 (2/0/3), cvr +0.19 (0/2/3), u_beta -0.0740629 (1/0/4).
- Microgrid-BESS-24 B=300 vs FH-HetKG-FirstSign hv -0.000585912 (2/2/1), cvr -0.17 (2/3/0), u_beta -0.000372299 (2/1/2).
- Microgrid-BESS-24 B=800 vs FH-HetKG-FirstSign hv -0.00568124 (1/0/4), cvr +0.44 (0/2/3), u_beta -0.00938455 (1/0/4).
- Commit wins both B=800 cells on HV and utility. Operational recourse value is rejected.
- FirstSign improves HV and utility without increasing CVR in both B=800 cells. Review the stopping information restriction.

## Development diagnostics

Each row averages five seeds. Certified utility assigns zero to fallback reports. Fit and admission counts are totals over the five runs.

| Cell | Method | HV | CVR | U | Certified U | Fallbacks | Selected LP gap | Global LP gap | Omission bound | Unqualified interior | Selected fit failure | Fixed fallback | Linear out of support | Unresolved admission | Deployed loss | Seconds |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| ED-Staff-24 B=300 | FH-HetKG | 0.31349077 | 0.23428571 | 0.12757922 | 0.12757922 | 0/5 | 9.78357e-05 | 9.99603e-05 | 0.453671 | 1 | 0 | 0 | 75 | 0 | 24.0911 | 29.268 |
| ED-Staff-24 B=300 | FH-HetKG-Commit | 0.16733261 | 0.4 | -0.044475922 | 0.034600495 | 2/5 | 0.00129964 | 0.00138949 | 0.489926 | 0 | 0 | 0 | 48 | 0 | 28.4715 | 14.185 |
| ED-Staff-24 B=300 | FH-HetKG-DoubleH | 0.21545173 | 0.49142857 | 0.027603975 | 0.087185642 | 1/5 | 9.68203e-05 | 9.83305e-05 | 0.612383 | 0 | 0 | 0 | 77 | 0 | 25.2351 | 31.027 |
| ED-Staff-24 B=300 | FH-HetKG-FirstSign | 0.33289487 | 0.28857143 | 0.046542029 | 0.13729038 | 1/5 | 7.64567e-05 | 7.76258e-05 | 2.83608 | 1 | 0 | 0 | 78 | 0 | 24.6315 | 40.065 |
| ED-Staff-24 B=300 | FH-HetKG-Gauss | 0.38967601 | 0.35 | 0.14714256 | 0.10584959 | 1/5 | 7.73042e-05 | 7.88079e-05 | 0.212113 | 0 | 0 | 0 | 74 | 0 | 23.054 | 31.38 |
| ED-Staff-24 B=300 | FH-HetKG-Hom | 0.30671477 | 0.24 | 0.024680618 | 0.10097764 | 2/5 | 7.97148e-05 | 8.00567e-05 | 0.531402 | 0 | 0 | 0 | 77 | 0 | 25.9909 | 33.645 |
| ED-Staff-24 B=300 | FH-HetKG-JointScreen | 0.49899785 | 0.18571429 | 0.18788257 | 0.18788257 | 0/5 | 7.16067e-05 | 7.30016e-05 | 0.337682 | 0 | 0 | 0 | 75 | 0 | 22.6912 | 48.604 |
| ED-Staff-24 B=300 | FH-HetKG-RawTilt | 0.43387321 | 0.12 | 0.18309404 | 0.18309404 | 0/5 | 9.32145e-05 | 9.43876e-05 | 0.544801 | 0 | 0 | 0 | 74 | 0 | 23.3882 | 26.415 |
| ED-Staff-24 B=800 | FH-HetKG | 0.40532743 | 0.24 | 0.14681204 | 0.14681204 | 0/5 | 3.28448e-05 | 3.37809e-05 | 0.283081 | 4 | 3 | 3 | 130 | 0 | 50.678 | 142.8 |
| ED-Staff-24 B=800 | FH-HetKG-Commit | 0.43200713 | 0.225 | 0.18189838 | 0.14573256 | 1/5 | 0.000622713 | 0.000708712 | 0.33653 | 3 | 0 | 0 | 101 | 0 | 60.6636 | 40.343 |
| ED-Staff-24 B=800 | FH-HetKG-DoubleH | 0.36322247 | 0.26944444 | 0.044300188 | 0.044300188 | 0/5 | 4.34785e-05 | 4.41622e-05 | 0.456425 | 1 | 0 | 0 | 131 | 0 | 57.2893 | 114.04 |
| ED-Staff-24 B=800 | FH-HetKG-FirstSign | 0.52202933 | 0.05 | 0.22087492 | 0.22087492 | 0/5 | 2.64879e-05 | 2.70051e-05 | 3.55416 | 8 | 5 | 5 | 133 | 0 | 52.0911 | 191.33 |
| ED-Staff-24 B=800 | FH-HetKG-Gauss | 0.51076298 | 0.15357143 | 0.18258145 | 0.18258145 | 0/5 | 3.18143e-05 | 3.27508e-05 | 0.227982 | 6 | 3 | 3 | 129 | 0 | 49.6583 | 133.62 |
| ED-Staff-24 B=800 | FH-HetKG-Hom | 0.50891847 | 0.26923077 | 0.20099918 | 0.20099918 | 0/5 | 4.01308e-05 | 4.04733e-05 | 0.419364 | 1 | 1 | 1 | 131 | 0 | 52.4696 | 123.67 |
| ED-Staff-24 B=800 | FH-HetKG-JointScreen | 0.58944941 | 0.18989899 | 0.23392389 | 0.23392389 | 0/5 | 1.80048e-05 | 1.8407e-05 | 0.193645 | 4 | 4 | 4 | 130 | 0 | 47.3377 | 253.45 |
| ED-Staff-24 B=800 | FH-HetKG-RawTilt | 0.49816628 | 0.17777778 | 0.2089766 | 0.2089766 | 0/5 | 3.13968e-05 | 3.21532e-05 | 0.320166 | 4 | 3 | 3 | 129 | 0 | 51.2222 | 134.29 |
| HD-Skewed-20 B=500 | FH-HetKG | 0.97178933 | 0.0090909091 | 0.56433124 | 0.56433124 | 0/5 | 2.46973e-06 | 2.51568e-06 | 0.0629426 | 1 | 0 | 0 | 0 | 0 | 16.8126 | 84.824 |
| HD-Skewed-20 B=500 | FH-HetKG-Commit | 0.92579225 | 0.077391304 | 0.54100344 | 0.54100344 | 0/5 | 7.12214e-05 | 0.00014295 | 0.0497181 | 0 | 0 | 0 | 0 | 0 | 18.5445 | 89.876 |
| HD-Skewed-20 B=500 | FH-HetKG-DoubleH | 0.93364975 | 0.025 | 0.55212189 | 0.55212189 | 0/5 | 2.17529e-06 | 2.21082e-06 | 0.0990068 | 0 | 0 | 0 | 0 | 0 | 19.0403 | 76.107 |
| HD-Skewed-20 B=500 | FH-HetKG-FirstSign | 0.92130166 | 0.057692308 | 0.53477236 | 0.53477236 | 0/5 | 2.44728e-06 | 2.47882e-06 | 2.84953 | 0 | 0 | 0 | 0 | 0 | 18.9583 | 125.49 |
| HD-Skewed-20 B=500 | FH-HetKG-Gauss | 0.94077005 | 0.047142857 | 0.54429377 | 0.54429377 | 0/5 | 2.54517e-06 | 2.61272e-06 | 0.0457431 | 1 | 0 | 0 | 0 | 0 | 19.318 | 79.632 |
| HD-Skewed-20 B=500 | FH-HetKG-Hom | 0.90367931 | 0.017933723 | 0.53439862 | 0.53439862 | 0/5 | 2.82026e-06 | 2.87133e-06 | 0.0851431 | 0 | 0 | 0 | 0 | 0 | 17.6185 | 83.488 |
| HD-Skewed-20 B=500 | FH-HetKG-JointScreen | 0.92559288 | 0.04 | 0.53376733 | 0.53376733 | 0/5 | 2.62298e-06 | 2.68921e-06 | 0.0690724 | 0 | 0 | 0 | 0 | 0 | 18.5116 | 102.04 |
| HD-Skewed-20 B=500 | FH-HetKG-RawTilt | 0.96742018 | 0.02 | 0.57193755 | 0.57193755 | 0/5 | 2.80673e-06 | 3.20825e-06 | 0.0571636 | 0 | 0 | 0 | 0 | 0 | 15.8211 | 185.02 |
| HD-Spectral-30 B=500 | FH-HetKG | 0.95085231 | 0.01978022 | 0.51093577 | 0.51093577 | 0/5 | 9.49555e-07 | 1.01566e-06 | 0.0206076 | 0 | 0 | 0 | 0 | 0 | 20.9224 | 129.5 |
| HD-Spectral-30 B=500 | FH-HetKG-Commit | 0.94665489 | 0.014676225 | 0.50631606 | 0.50631606 | 0/5 | 3.45379e-05 | 6.85826e-05 | 0.0208097 | 0 | 0 | 0 | 0 | 0 | 20.4097 | 141.97 |
| HD-Spectral-30 B=500 | FH-HetKG-DoubleH | 0.94505814 | 0.0046511628 | 0.51037267 | 0.51037267 | 0/5 | 1.13204e-06 | 1.22265e-06 | 0.030915 | 0 | 0 | 0 | 0 | 0 | 24.6643 | 115.31 |
| HD-Spectral-30 B=500 | FH-HetKG-FirstSign | 0.94951301 | 0.0047619048 | 0.5136396 | 0.5136396 | 0/5 | 6.61736e-07 | 7.16766e-07 | 2.27699 | 0 | 0 | 0 | 0 | 0 | 21.5404 | 162.23 |
| HD-Spectral-30 B=500 | FH-HetKG-Gauss | 0.95048142 | 0.014652015 | 0.51090703 | 0.51090703 | 0/5 | 5.50126e-07 | 5.62503e-07 | 0.0169687 | 0 | 0 | 0 | 0 | 0 | 21.3569 | 127.24 |
| HD-Spectral-30 B=500 | FH-HetKG-Hom | 0.92310301 | 0.023193277 | 0.49555912 | 0.49555912 | 0/5 | 1.75613e-06 | 1.80515e-06 | 0.0381467 | 0 | 0 | 0 | 0 | 0 | 31.2496 | 85.727 |
| HD-Spectral-30 B=500 | FH-HetKG-JointScreen | 0.95298099 | 0.018629853 | 0.50386401 | 0.50386401 | 0/5 | 1.50886e-06 | 1.63678e-06 | 0.0255361 | 0 | 0 | 0 | 0 | 0 | 25.478 | 138.92 |
| HD-Spectral-30 B=500 | FH-HetKG-RawTilt | 0.95782852 | 0 | 0.51920922 | 0.51920922 | 0/5 | 1.70248e-06 | 1.8097e-06 | 0.0220984 | 0 | 0 | 0 | 0 | 0 | 27.2934 | 210.22 |
| Het-RZDT2 B=300 | FH-HetKG | 0.73858693 | 0 | 0.39981885 | 0.39981885 | 0/5 | 5.50767e-05 | 5.76501e-05 | 0.587417 | 0 | 0 | 0 | 0 | 0 | 11.2134 | 9.9264 |
| Het-RZDT2 B=300 | FH-HetKG-Commit | 0.63286882 | 0 | 0.34259053 | 0.34259053 | 0/5 | 0.000324002 | 0.000408623 | 0.612963 | 0 | 0 | 0 | 0 | 0 | 10.7268 | 11.989 |
| Het-RZDT2 B=300 | FH-HetKG-DoubleH | 0.65517969 | 0 | 0.35466806 | 0.35466806 | 0/5 | 4.58725e-05 | 4.66675e-05 | 1.18666 | 0 | 0 | 0 | 0 | 0 | 10.242 | 14.182 |
| Het-RZDT2 B=300 | FH-HetKG-FirstSign | 0.82106791 | 0 | 0.44446823 | 0.44446823 | 0/5 | 4.68098e-05 | 4.75716e-05 | 2.05992 | 0 | 0 | 0 | 0 | 0 | 11.0886 | 18.66 |
| Het-RZDT2 B=300 | FH-HetKG-Gauss | 0.74095894 | 0 | 0.40110289 | 0.40110289 | 0/5 | 6.10403e-05 | 6.36056e-05 | 0.607079 | 0 | 0 | 0 | 0 | 0 | 12.1146 | 12.815 |
| Het-RZDT2 B=300 | FH-HetKG-Hom | 0.93405987 | 0.1812851 | 0.49681444 | 0.49681444 | 0/5 | 9.95733e-06 | 1.06029e-05 | 0.0785976 | 0 | 0 | 0 | 0 | 0 | 11.8918 | 8.5117 |
| Het-RZDT2 B=300 | FH-HetKG-JointScreen | 0.73694382 | 0 | 0.39892939 | 0.39892939 | 0/5 | 6.39113e-05 | 6.50409e-05 | 0.643133 | 0 | 0 | 0 | 0 | 0 | 11.121 | 13.226 |
| Het-RZDT2 B=300 | FH-HetKG-RawTilt | 0.7280633 | 0 | 0.3941221 | 0.3941221 | 0/5 | 7.73949e-05 | 7.95767e-05 | 0.662387 | 0 | 0 | 0 | 0 | 0 | 11.5342 | 12.837 |
| Het-RZDT2 B=800 | FH-HetKG | 0.91048088 | 0.01 | 0.49287011 | 0.49287011 | 0/5 | 2.17969e-05 | 2.26928e-05 | 0.373939 | 0 | 0 | 0 | 0 | 0 | 33.9664 | 53.718 |
| Het-RZDT2 B=800 | FH-HetKG-Commit | 0.99172536 | 0 | 0.53685014 | 0.53685014 | 0/5 | 0.000152619 | 0.000194896 | 0.319459 | 0 | 0 | 0 | 0 | 0 | 34.0022 | 30.501 |
| Het-RZDT2 B=800 | FH-HetKG-DoubleH | 0.90841402 | 0 | 0.49175126 | 0.49175126 | 0/5 | 3.04438e-05 | 3.09297e-05 | 0.941776 | 0 | 0 | 0 | 0 | 0 | 34.9291 | 47.014 |
| Het-RZDT2 B=800 | FH-HetKG-FirstSign | 0.74479101 | 0 | 0.4031773 | 0.4031773 | 0/5 | 2.44909e-05 | 2.47983e-05 | 2.2184 | 0 | 0 | 0 | 0 | 0 | 33.8465 | 73.805 |
| Het-RZDT2 B=800 | FH-HetKG-Gauss | 0.99256419 | 0.01 | 0.53730422 | 0.53730422 | 0/5 | 2.42269e-05 | 2.51209e-05 | 0.314677 | 1 | 0 | 0 | 0 | 0 | 36.4774 | 51.816 |
| Het-RZDT2 B=800 | FH-HetKG-Hom | 0.93705961 | 0.18104575 | 0.50005296 | 0.50005296 | 0/5 | 4.88061e-06 | 5.21352e-06 | 0.0550708 | 2 | 0 | 0 | 0 | 0 | 33.3528 | 36.518 |
| Het-RZDT2 B=800 | FH-HetKG-JointScreen | 0.96155176 | 0.0076923077 | 0.52051628 | 0.52051628 | 0/5 | 3.40602e-05 | 3.4643e-05 | 0.43965 | 0 | 0 | 0 | 0 | 0 | 35.9393 | 48.695 |
| Het-RZDT2 B=800 | FH-HetKG-RawTilt | 0.82753342 | 0.010526316 | 0.44796821 | 0.44796821 | 0/5 | 3.65729e-05 | 3.74669e-05 | 0.636918 | 0 | 0 | 0 | 0 | 0 | 32.7212 | 1258.6 |
| Homo-Null-20 B=500 | FH-HetKG | 0.9349686 | 0.01 | 0.51049434 | 0.51049434 | 0/5 | 1.7104e-06 | 1.77042e-06 | 0.0613562 | 0 | 0 | 0 | 0 | 0 | 18.2604 | 68.203 |
| Homo-Null-20 B=500 | FH-HetKG-Commit | 0.94589065 | 0 | 0.52276004 | 0.52276004 | 0/5 | 6.33234e-05 | 0.000131203 | 0.0592671 | 0 | 0 | 0 | 0 | 0 | 16.9705 | 74.659 |
| Homo-Null-20 B=500 | FH-HetKG-DoubleH | 0.95761709 | 0 | 0.52924083 | 0.52924083 | 0/5 | 1.07692e-06 | 1.09657e-06 | 0.0916325 | 0 | 0 | 0 | 0 | 0 | 19.2645 | 61.485 |
| Homo-Null-20 B=500 | FH-HetKG-FirstSign | 0.94365271 | 0 | 0.52152321 | 0.52152321 | 0/5 | 1.31812e-06 | 1.35126e-06 | 2.82018 | 0 | 0 | 0 | 0 | 0 | 19.572 | 86.642 |
| Homo-Null-20 B=500 | FH-HetKG-Gauss | 0.94132913 | 0.01 | 0.51400958 | 0.51400958 | 0/5 | 1.52792e-06 | 1.59047e-06 | 0.0519185 | 0 | 0 | 0 | 0 | 0 | 18.3146 | 61.321 |
| Homo-Null-20 B=500 | FH-HetKG-Hom | 0.94398495 | 0.029166667 | 0.52170682 | 0.52170682 | 0/5 | 1.36759e-06 | 1.40392e-06 | 0.0517038 | 0 | 0 | 0 | 0 | 0 | 18.3201 | 63.884 |
| Homo-Null-20 B=500 | FH-HetKG-JointScreen | 0.92411473 | 0 | 0.51072527 | 0.51072527 | 0/5 | 1.71553e-06 | 1.84242e-06 | 0.0670228 | 0 | 0 | 0 | 0 | 0 | 18.7686 | 67.672 |
| Homo-Null-20 B=500 | FH-HetKG-RawTilt | 0.94939599 | 0 | 0.52469732 | 0.52469732 | 0/5 | 1.5745e-06 | 1.59775e-06 | 0.0688261 | 0 | 0 | 0 | 0 | 0 | 18.9335 | 72.778 |
| Microgrid-BESS-24 B=300 | FH-HetKG | 0.011656693 | 0.4 | 0.0073861929 | 0.0045729189 | 2/5 | 4.73021e-06 | 4.74972e-06 | 0.0569048 | 0 | 0 | 0 | 0 | 0 | 29.8598 | 23.871 |
| Microgrid-BESS-24 B=300 | FH-HetKG-Commit | 0.012949877 | 0.43 | 0.0079308522 | 0.0079308522 | 0/5 | 1.29352e-05 | 1.97448e-05 | 0.0615936 | 0 | 0 | 0 | 0 | 0 | 26.0794 | 32.814 |
| Microgrid-BESS-24 B=300 | FH-HetKG-DoubleH | 0.0031530254 | 0.9 | -0.0019329657 | -0.00058265138 | 2/5 | 5.99157e-06 | 6.01271e-06 | 0.124568 | 0 | 0 | 0 | 0 | 0 | 27.7698 | 38.937 |
| Microgrid-BESS-24 B=300 | FH-HetKG-FirstSign | 0.012242604 | 0.57 | 0.0077584916 | 0.0077584916 | 1/5 | 3.92299e-06 | 3.99298e-06 | 0.302897 | 0 | 0 | 0 | 0 | 0 | 28.232 | 29.737 |
| Microgrid-BESS-24 B=300 | FH-HetKG-Gauss | 0.0083543901 | 0.5 | 0.0048827514 | 0.0038112643 | 2/5 | 4.81522e-06 | 4.83588e-06 | 0.0593788 | 0 | 0 | 0 | 0 | 0 | 29.7688 | 30.482 |
| Microgrid-BESS-24 B=300 | FH-HetKG-Hom | 0.0096899584 | 0.4 | -0.0032427862 | 0.0049907102 | 3/5 | 4.59815e-06 | 4.61628e-06 | 0.0598364 | 0 | 0 | 0 | 0 | 0 | 29.3756 | 23.284 |
| Microgrid-BESS-24 B=300 | FH-HetKG-JointScreen | 0.0051926112 | 0.62222222 | -0.0033512806 | -0.00071277343 | 1/5 | 6.87775e-06 | 6.90333e-06 | 0.0653994 | 0 | 0 | 0 | 0 | 0 | 27.5295 | 33.067 |
| Microgrid-BESS-24 B=300 | FH-HetKG-RawTilt | 0.0095654215 | 0.2 | 0.0030603289 | 0.0058288731 | 2/5 | 4.47102e-06 | 4.47549e-06 | 0.101236 | 0 | 0 | 0 | 0 | 0 | 30.6945 | 41.94 |
| Microgrid-BESS-24 B=800 | FH-HetKG | 0.010044467 | 0.44 | 0.001134323 | 0.0042950426 | 2/5 | 1.95572e-06 | 1.98029e-06 | 0.0281562 | 0 | 0 | 0 | 0 | 0 | 81.7832 | 104.85 |
| Microgrid-BESS-24 B=800 | FH-HetKG-Commit | 0.013009459 | 0.225 | 0.0035805743 | 0.008701979 | 1/5 | 9.73355e-06 | 1.57149e-05 | 0.03919 | 0 | 0 | 0 | 0 | 0 | 66.9847 | 104.01 |
| Microgrid-BESS-24 B=800 | FH-HetKG-DoubleH | 0.011604089 | 0.45 | 0.0051144967 | 0.0058074283 | 2/5 | 3.24964e-06 | 3.27711e-06 | 0.0751962 | 0 | 0 | 0 | 0 | 0 | 79.7257 | 115.95 |
| Microgrid-BESS-24 B=800 | FH-HetKG-FirstSign | 0.015725711 | 0 | 0.01051887 | 0.01051887 | 0/5 | 2.09231e-06 | 2.14355e-06 | 0.23063 | 0 | 0 | 0 | 0 | 0 | 71.7237 | 107.23 |
| Microgrid-BESS-24 B=800 | FH-HetKG-Gauss | 0.004697235 | 0.6 | -0.0017893539 | 0.0026126829 | 1/5 | 2.20961e-06 | 2.27233e-06 | 0.0293725 | 0 | 0 | 0 | 0 | 0 | 80.9985 | 86.308 |
| Microgrid-BESS-24 B=800 | FH-HetKG-Hom | 0.0095922122 | 0.23333333 | 0.0050156098 | 0.0062269733 | 2/5 | 1.49559e-06 | 1.50708e-06 | 0.024965 | 0 | 0 | 0 | 0 | 0 | 76.4522 | 89.445 |
| Microgrid-BESS-24 B=800 | FH-HetKG-JointScreen | 0.015332661 | 0.26666667 | 0.0096561915 | 0.0096561915 | 0/5 | 4.32695e-06 | 4.40198e-06 | 0.0368342 | 0 | 0 | 0 | 0 | 0 | 70.4346 | 118.49 |
| Microgrid-BESS-24 B=800 | FH-HetKG-RawTilt | 0.011737422 | 0.2 | 0.0043882762 | 0.0043882762 | 0/5 | 2.88761e-06 | 2.93521e-06 | 0.063364 | 0 | 0 | 0 | 0 | 0 | 68.4825 | 123.34 |

## Menu support

Counts sum candidate visits across reviews. A finite log gain can underflow in ordinary arithmetic.

| Method | Retained | Refined | Finite log gain | Physical zero | Atom support loss | Bin loss | Underflow | No increment | Dropped at prescreen | Dropped at retention |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| FH-HetKG | 349745 | 64658 | 349511 | 0 | 0 | 234 | 3567 | 0 | 11149706 | 2151840 |
| FH-HetKG-Commit | 301622 | 22692 | 301374 | 0 | 0 | 248 | 2154 | 0 | 8896647 | 1454437 |
| FH-HetKG-DoubleH | 293371 | 63862 | 293079 | 0 | 0 | 292 | 2800 | 0 | 10223068 | 1855409 |
| FH-HetKG-FirstSign | 369795 | 52814 | 369584 | 0 | 1 | 210 | 3189 | 0 | 11946562 | 2396086 |
| FH-HetKG-Gauss | 356277 | 57224 | 355996 | 0 | 0 | 281 | 3254 | 0 | 11413719 | 2220599 |
| FH-HetKG-Hom | 297824 | 61268 | 297709 | 0 | 0 | 115 | 2584 | 0 | 10941495 | 2122721 |
| FH-HetKG-JointScreen | 314025 | 36492 | 313907 | 0 | 0 | 118 | 2429 | 0 | 0 | 13275289 |
| FH-HetKG-RawTilt | 340560 | 54819 | 340329 | 0 | 0 | 231 | 2138 | 0 | 11247772 | 2131888 |

Across 360 new runs there were 0 support failures and 7 rebuild interruptions.

- ED-Staff-24|B800|FH-HetKG-Commit|s100 step 596, open site 151, delivered 2/8, support failure False, rebuild interruption True.
- ED-Staff-24|B800|FH-HetKG-DoubleH|s101 step 749, open site 342, delivered 3/8, support failure False, rebuild interruption True.
- HD-Spectral-30|B500|FH-HetKG-DoubleH|s104 step 89, open site 69, delivered 2/2, support failure False, rebuild interruption True.
- ED-Staff-24|B800|FH-HetKG-RawTilt|s104 step 64, open site 54, delivered 3/8, support failure False, rebuild interruption True.
- ED-Staff-24|B800|FH-HetKG-FirstSign|s104 step 481, open site 299, delivered 2/8, support failure False, rebuild interruption True.
- ED-Staff-24|B300|FH-HetKG-RawTilt|s104 step 64, open site 54, delivered 3/8, support failure False, rebuild interruption True.
- Microgrid-BESS-24|B800|FH-HetKG-Commit|s103 step 427, replicate site 189, delivered 1/1, support failure False, rebuild interruption True.

## B=800 optimizer times

Flagship mean 100.457 s over 15 runs, under 100 s target MISSED. Individual times follow in seed order 100 through 104.

- ED-Staff-24 FH-HetKG 149.28032, 146.96329, 116.83207, 130.61523, 170.32685 s.
- ED-Staff-24 FH-HetKG-Commit 51.42975, 36.05868, 26.89301, 44.17639, 43.15775 s.
- ED-Staff-24 FH-HetKG-DoubleH 118.12486, 94.35591, 127.99878, 109.24804, 120.48566 s.
- ED-Staff-24 FH-HetKG-FirstSign 213.09732, 189.21504, 162.79140, 226.22201, 165.30767 s.
- ED-Staff-24 FH-HetKG-Gauss 150.82825, 114.01243, 130.31329, 102.64147, 170.32409 s.
- ED-Staff-24 FH-HetKG-Hom 107.86048, 134.94259, 140.67957, 109.97562, 124.90402 s.
- ED-Staff-24 FH-HetKG-JointScreen 277.46871, 181.67556, 153.02899, 392.58770, 262.49031 s.
- ED-Staff-24 FH-HetKG-RawTilt 147.15552, 149.60047, 109.45252, 177.78794, 87.45121 s.
- Het-RZDT2 FH-HetKG 53.09771, 52.35496, 59.27930, 51.23758, 52.61943 s.
- Het-RZDT2 FH-HetKG-Commit 44.92524, 23.34584, 25.47925, 23.54212, 35.21187 s.
- Het-RZDT2 FH-HetKG-DoubleH 31.26112, 58.45889, 52.09702, 48.57343, 44.67955 s.
- Het-RZDT2 FH-HetKG-FirstSign 64.77016, 80.63127, 54.95044, 75.45953, 93.21523 s.
- Het-RZDT2 FH-HetKG-Gauss 46.85030, 46.88102, 51.96997, 65.46694, 47.91030 s.
- Het-RZDT2 FH-HetKG-Hom 41.57061, 39.46313, 31.00791, 37.03735, 33.51250 s.
- Het-RZDT2 FH-HetKG-JointScreen 42.85489, 54.13360, 45.41913, 48.03820, 53.03004 s.
- Het-RZDT2 FH-HetKG-RawTilt 48.73441, 489.13730, 5631.48759, 64.71906, 58.70923 s.
- Microgrid-BESS-24 FH-HetKG 100.37231, 114.79351, 93.42057, 128.19128, 87.46377 s.
- Microgrid-BESS-24 FH-HetKG-Commit 138.97926, 101.71686, 74.20677, 110.12041, 95.00528 s.
- Microgrid-BESS-24 FH-HetKG-DoubleH 91.14688, 164.92774, 132.33122, 73.26097, 118.10101 s.
- Microgrid-BESS-24 FH-HetKG-FirstSign 91.74517, 116.43708, 122.58289, 103.36510, 102.04264 s.
- Microgrid-BESS-24 FH-HetKG-Gauss 106.05461, 96.46417, 102.76605, 53.89109, 72.36389 s.
- Microgrid-BESS-24 FH-HetKG-Hom 106.57510, 108.28204, 77.74799, 60.48042, 94.14176 s.
- Microgrid-BESS-24 FH-HetKG-JointScreen 188.70166, 108.85059, 137.79264, 86.26778, 70.85088 s.
- Microgrid-BESS-24 FH-HetKG-RawTilt 172.33011, 125.19541, 107.10106, 113.24145, 98.81044 s.
