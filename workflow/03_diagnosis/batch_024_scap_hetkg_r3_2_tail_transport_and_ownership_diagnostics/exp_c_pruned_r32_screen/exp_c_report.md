# Round 24C · Pruned SCAP-C

**P4_O2_exact cleared 3/6 cells. Gate A FAIL.** Pooled Full − NoCross was +0.02773365790818153 (minimum LOSO +0.023134065488486677). Full − NoSplit across the two HD cells was +0.01095029279197921 (minimum LOSO +0.0018232183120136525).

Nonlin failed on Arch 0.9766664849328133 < 0.98. RZDT2 failed on HVr 0.914298463228038 < 0.96. ED failed on U 0.016993753286181735 < 0.15, Pos 3/5 < 5/5.

Relative to CombinedAdaptive (4/6), P4_O2_exact gained Microgrid and lost RZDT2 and ED. The pooled utility gain was positive on 4/5 seed averages. The pruned screen failed to improve the six-cell score.

## Gate A scorecard

| Arm | Stage 1 | Nonlin | Microgrid | RZDT2 | Spectral | Null | ED | Cells | Pooled ΔU | Min LOSO | HD G-splits | Gate A |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Base | 0/3 | FAIL | FAIL | FAIL | FAIL | PASS | FAIL | 1/6 | 0.02489664251876213 | 0.013064045175281853 | 3 | FAIL |
| R3.1 Adaptive | 0/3 | FAIL | FAIL | FAIL | FAIL | PASS | PASS | 2/6 | 0.012983912988417765 | 0.004523132726634702 | 4 | FAIL |
| CombinedAdaptive (+F2) | 1/3 | FAIL | FAIL | PASS | PASS | PASS | PASS | 4/6 | 0.01888646018905641 | 0.01089436901390009 | 5 | FAIL |
| P1_O1 | 0/3 | FAIL | FAIL | FAIL | — | — | — | — | — | — | — | Eliminated |
| P2_O1_exact | 0/3 | FAIL | FAIL | FAIL | — | — | — | — | — | — | — | Eliminated |
| P3_O2 | 1/3 | PASS | FAIL | FAIL | PASS | PASS | FAIL | 3/6 | 0.01942106923758354 | 0.015045837338783927 | 3 | FAIL |
| P4_O2_exact | 1/3 | FAIL | PASS | FAIL | PASS | PASS | FAIL | 3/6 | 0.02773365790818153 | 0.023134065488486677 | 3 | FAIL |

The first three rows use the local Experiment B histories. Dashes mark unrun cells or inapplicable metrics. Joint passage requires six cells, positive pooled ΔU and minimum LOSO, zero NoCross updates and at least one HD constraint split. Pooling averages Nonlin, Spectral and Microgrid within seed. Each deletion removes one seed from all three cells.

Stage 1 ranked candidates by cells passed, then equal-cell mean Full U_cov, then the count of positive paired cell means. The top two and all candidates passing at least two cells advanced. Final selection used joint passage, then six-cell count, then Stage 1 rank.

| Rank | Candidate | Ownership | Scale | Passes | Mean U_cov | Positive ΔU | Advance |
|---|---|---|---|---|---|---|---|
| 1 | P4_O2_exact | all | 1.5957691216057308 | 1/3 | 0.3665854374167333 | 2/2 | Yes |
| 2 | P3_O2 | all | 1.0 | 1/3 | 0.3444416491085386 | 1/2 | Yes |
| 3 | P1_O1 | paid | 1.0 | 0/3 | 0.3682651294898391 | 2/2 | No |
| 4 | P2_O1_exact | paid | 1.5957691216057308 | 0/3 | 0.3410122760066665 | 1/2 | No |

All candidates use the paid p × added HV ranking, frozen elementary-cell weights and adaptive odds at the original 0.75 threshold. R3 compares opening and repeating at the same block size. Its exchanges still count as KG flips. The greedy plan omits the initial reordering.

## Effect of removing the two-single challenger

Only P2 has the same ownership and scale as CombinedAdaptive. Entries below are P2 Full minus CombinedAdaptive Full on the same five seeds.

| Cell | ΔU_cov | ΔHV or HVr | ΔArch | ΔCVR | ΔUnique | ΔKG flips |
|---|---|---|---|---|---|---|
| Nonlin | 0.012735389980053479 | -0.002337629777961636 | 0.0034521774958135463 | 0.022807017543859654 | 10.8 | 0.8 |
| Microgrid | -0.007874281992822803 | -0.0015081052014027558 | — | 0.1 | 8 | 2.6 |
| RZDT2 | -0.08988702123747697 | -0.16502722345741522 | -0.005949085920425978 | 0.007867494824016562 | 32.6 | 6 |

P2 visited more distinct sites on both Nonlin and Microgrid while making more KG exchanges. The increase in exploration therefore cannot be attributed to a reduction in the number of exchanges.

Microgrid served 3/5, with CVR 0.4. Failures occurred on 100 (zero feasible HV), 101 (empty). RZDT2 archive HVr was 0.9834032460411809, yet report HVr was 0.8076565930134832. Dual service failed on seeds 101, 104.

## Stage 1 · Decisive cells

Each row averages seeds 100–104 except for positive HV reports, dual-island reports and constraint splits, which are totals. HV is physical for engineering cases. Synthetic report and feasible archive HVr use Experiment B's divisors. Pairs include mandatory pairs. Repeats count discretionary repeat calls. Seconds are mean optimizer wall time. ΔU is paired Full − NoCross. Decisions use unrounded Full values.

The six cells are HD-Nonlin-20 (B=500), Microgrid-BESS-24 (B=800), Het-RZDT2 (B=300), HD-Spectral-30 (B=500), Homo-Null-20 (B=800), ED-Staff-24 (B=300).

| Cell | Arm | Mode | U_cov | HV or HVr | Arch | CVR | Pos | Dual | G-splits | Pairs | Unique | Repeats | KG_flips | Seconds | Full − NoCross | Min LOSO | Cell |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Nonlin | P1_O1 | Full | 0.5943845857469896 | 0.9724449516018286 | 0.9795549535216425 | 0.08611751152073732 | 5 | — | 1 | 80 | 298.4 | 162 | 23.2 | 42.24 | 0.007288520344140403 | -0.0015705739559318532 | FAIL |
| Nonlin | P1_O1 | NoCross | 0.5870960654028492 | 0.9608485745916658 | 0.9837091915738054 | 0.0441733746130031 | 5 | — | 0 | 92.4 | 307.8 | 156.8 | 17 | 47.04 | — | — | — |
| Nonlin | P2_O1_exact | Full | 0.5896898407252563 | 0.9605990912661482 | 0.9798748092931856 | 0.041333333333333354 | 5 | — | 2 | 71.2 | 291.8 | 167.6 | 27.2 | 40.99 | 0.012316762776308377 | -0.0036962149310932335 | FAIL |
| Nonlin | P2_O1_exact | NoCross | 0.5773730779489479 | 0.9531146155671933 | 0.9760738648649585 | 0.09765024247782869 | 5 | — | 0 | 115.4 | 270 | 190.8 | 17 | 38.75 | — | — | — |
| Nonlin | P3_O2 | Full | 0.5759597871953888 | 0.9494289095109915 | 0.9830226088814277 | 0.03880952380952381 | 5 | — | 1 | 74.4 | 325.4 | 134.8 | 20.6 | 46.14 | -0.0016093777950622278 | -0.01427503997591889 | PASS |
| Nonlin | P3_O2 | NoCross | 0.577569164990451 | 0.9615502895781942 | 0.9844087789170787 | 0.08270200387847446 | 5 | — | 0 | 92.2 | 311 | 152 | 16.4 | 46.78 | — | — | — |
| Nonlin | P4_O2_exact | Full | 0.6019671957386135 | 0.9708146870658131 | 0.9766664849328133 | 0.05670498084291189 | 5 | — | 2 | 86.6 | 292.6 | 166 | 23 | 48.54 | 0.020204530803527333 | 0.01246177514691088 | FAIL |
| Nonlin | P4_O2_exact | NoCross | 0.5817626649350861 | 0.9568556267314406 | 0.9782950457248653 | 0.04092997198879551 | 5 | — | 0 | 101.4 | 289 | 174.2 | 17.2 | 44.76 | — | — | — |
| Microgrid | P1_O1 | Full | 0.0016306620698828776 | 0.008596763194699767 | — | 0.26666666666666666 | 4 | — | 0 | 234.6 | 261.6 | 474.8 | 42.2 | 40.87 | 0.018375029243856734 | 0.011831699214604984 | FAIL |
| Microgrid | P1_O1 | NoCross | -0.01674436717397386 | 0.0028353746450641842 | — | 0.6 | 2 | — | 0 | 283.8 | 223.6 | 517.6 | 34 | 43.57 | — | — | — |
| Microgrid | P2_O1_exact | Full | -0.0022108920963710586 | 0.008540829720769747 | — | 0.4 | 3 | — | 0 | 240.4 | 229.4 | 507.2 | 39.6 | 35.54 | -0.00964512664842909 | -0.015608402356584339 | FAIL |
| Microgrid | P2_O1_exact | NoCross | 0.007434234552058031 | 0.015969640276899358 | — | 0.36 | 5 | — | 0 | 304.4 | 186.2 | 555.2 | 31.2 | 42.03 | — | — | — |
| Microgrid | P3_O2 | Full | -0.006170049408376203 | 0.002850010271421565 | — | 0.8 | 1 | — | 0 | 235.4 | 230.8 | 507 | 31.8 | 41.07 | 0.011834705969783756 | 0.004255064154849355 | FAIL |
| Microgrid | P3_O2 | NoCross | -0.01800475537815996 | 0.0007562338801031584 | — | 0.8 | 1 | — | 0 | 296.8 | 210.8 | 527.4 | 28.2 | 48.24 | — | — | — |
| Microgrid | P4_O2_exact | Full | 0.002852437355943139 | 0.013006020687056787 | — | 0.2 | 4 | — | 1 | 257.6 | 229.8 | 489.4 | 40.6 | 34.26 | 0.007663007386925142 | -0.002598420159509003 | PASS |
| Microgrid | P4_O2_exact | NoCross | -0.0048105700309820035 | 0.008578562625749572 | — | 0.7 | 2 | — | 0 | 283.2 | 242 | 488.6 | 35.2 | 47.23 | — | — | — |
| RZDT2 | P1_O1 | Full | 0.5087801406526448 | 0.9442281774647333 | 0.9778540007969403 | 0.025 | 5 | 5 | 1 | 88.8 | 114.2 | 147.4 | 16 | 8.65 | — | — | FAIL |
| RZDT2 | P2_O1_exact | Full | 0.4355578793911143 | 0.8076565930134832 | 0.9834032460411809 | 0.017391304347826098 | 5 | 3 | 2 | 85.2 | 125.4 | 134.8 | 21.4 | 9.68 | — | — | FAIL |
| RZDT2 | P3_O2 | Full | 0.46353520953860317 | 0.8575000841874791 | 0.9833876064380594 | 0.015384615384615375 | 5 | 4 | 1 | 87.8 | 122.6 | 134.8 | 20 | 8.78 | — | — | FAIL |
| RZDT2 | P4_O2_exact | Full | 0.49493667915564316 | 0.914298463228038 | 0.9799185332952955 | 0.0 | 5 | 5 | 1 | 113.6 | 82.8 | 172 | 16.4 | 7.29 | — | — | FAIL |

## Stage 2 · Remaining cells

| Cell | Arm | Mode | U_cov | HV or HVr | Arch | CVR | Pos | Dual | G-splits | Pairs | Unique | Repeats | KG_flips | Seconds | Full − NoCross | Min LOSO | Cell |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Spectral | P4_O2_exact | Full | 0.5233428879018353 | 0.9654986522095655 | 0.9698558768249467 | 0.008455640744797367 | 5 | — | 1 | 52.6 | 378.8 | 79.2 | 25 | 59.46 | 0.05533343553409211 | 0.0426782964405637 | PASS |
| Spectral | P4_O2_exact | NoCross | 0.4680094523677431 | 0.9288403525652603 | 0.9574222896900539 | 0.11917606606896107 | 5 | — | 0 | 127.8 | 255.2 | 200.4 | 13 | 38.32 | — | — | — |
| Spectral | P3_O2 | Full | 0.5180059506689829 | 0.9587095693362055 | 0.9678792209499403 | 0.011974800654262952 | 5 | — | 2 | 58.8 | 366.8 | 89.2 | 22.8 | 53.98 | 0.04803787953802909 | 0.03745121079348368 | PASS |
| Spectral | P3_O2 | NoCross | 0.46996807113095385 | 0.9240045861334029 | 0.9539041816453924 | 0.11609194205915518 | 5 | — | 0 | 109.6 | 280.8 | 178 | 13.8 | 44.03 | — | — | — |
| Null | P4_O2_exact | Full | 0.5255443097349153 | 0.9567006783920777 | 0.9809915379163383 | 0.009090909090909084 | 5 | — | 0 | 136.2 | 455.2 | 280.6 | 64.8 | 84.61 | — | — | PASS |
| Null | P3_O2 | Full | 0.5288361623572582 | 0.9568848859764714 | 0.9820927728984822 | 0.0 | 5 | — | 0 | 128.2 | 476.6 | 263 | 71.2 | 82.15 | — | — | PASS |
| ED | P4_O2_exact | Full | 0.016993753286181735 | 0.324475645001582 | — | 0.4365079365079365 | 3 | — | 0 | 61.6 | 167.8 | 90.2 | 15.8 | 10.38 | — | — | FAIL |
| ED | P3_O2 | Full | 0.0842653951492033 | 0.2538142339848565 | — | 0.43333333333333335 | 3 | — | 0 | 69.8 | 163.2 | 95.4 | 10 | 9.34 | — | — | FAIL |

The largest RZDT2 gap for P4_O2_exact occurred on seed 102. Feasible archive HVr reached 0.9936996673826679, while the final report captured 0.7034215147276303. The report covered both islands on 5/5 seeds.

## P4_O2_exact by seed

These are Full runs. The last column flags individual values outside the cell targets. Passage depends on the five-seed means and service counts.

| Cell | Seed | Size | U_cov | HV or HVr | Arch | CVR | Pos | Dual | G-splits | Pairs | Unique | Repeats | KG_flips | Seconds | Full − NoCross | Below target or adverse |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Nonlin | 100 | 27 | 0.6009607273882418 | 0.9649410625587962 | 0.9667038438000451 | 0.11111111111111116 | 1 | — | 0 | 77 | 314 | 140 | 26 | 52.72 | 0.05117555342999314 | Arch 0.9667038438000451 < 0.98, CVR 0.11111111111111116 > 0.1 |
| Nonlin | 101 | 30 | 0.6146562730292116 | 0.9868999088162138 | 0.9938399744231838 | 0.0 | 1 | — | 1 | 89 | 304 | 156 | 21 | 54.19 | 0.01845484828641264 | — |
| Nonlin | 102 | 27 | 0.6107005775603194 | 0.9805485939938418 | 0.9844234523972107 | 0.0 | 1 | — | 1 | 82 | 291 | 165 | 20 | 46.02 | 0.03193023423224428 | — |
| Nonlin | 103 | 29 | 0.5742146334570848 | 0.9433780123058096 | 0.9569939690647737 | 0.1724137931034483 | 1 | — | 0 | 66 | 309 | 155 | 25 | 47.05 | -0.0010090528301280877 | Arch 0.9569939690647737 < 0.98, CVR 0.1724137931034483 > 0.1 |
| Nonlin | 104 | 19 | 0.6093037672582096 | 0.978305857654404 | 0.9813711849788531 | 0.0 | 1 | — | 0 | 119 | 245 | 214 | 23 | 42.71 | 0.00047107089911468947 | — |
| Microgrid | 100 | 1 | 0.01843613441876374 | 0.027562020956051786 | — | 0.0 | 1 | — | 0 | 258 | 200 | 508 | 51 | 33.29 | 0.04870871757266172 | — |
| Microgrid | 101 | 1 | -0.02923621016696252 | 0.0 | — | 1.0 | 0 | — | 1 | 269 | 234 | 484 | 35 | 34.41 | -0.0462746636642808 | CVR 1.0 > 0.25, U -0.02923621016696252 ≤ 0, zero HV |
| Microgrid | 102 | 1 | 0.007368030915040433 | 0.011015206217985447 | — | 0.0 | 1 | — | 0 | 230 | 265 | 455 | 39 | 39.17 | 0.029839142818224956 | — |
| Microgrid | 103 | 1 | 0.010047953456939936 | 0.015021690418125207 | — | 0.0 | 1 | — | 0 | 274 | 241 | 475 | 39 | 33.28 | 0.010047953456939936 | — |
| Microgrid | 104 | 1 | 0.007646278155934105 | 0.011431185843121494 | — | 0.0 | 1 | — | 0 | 257 | 209 | 525 | 39 | 31.15 | -0.004006113248920105 | — |
| RZDT2 | 100 | 13 | 0.523495 | 0.9670543610227087 | 0.967290405411369 | 0.0 | 1 | True | 0 | 109 | 88 | 163 | 22 | 8.47 | — | — |
| RZDT2 | 101 | 12 | 0.5059077777777778 | 0.9345654166234774 | 0.953274500124693 | 0.0 | 1 | True | 0 | 118 | 75 | 182 | 16 | 7.22 | — | HVr 0.9345654166234774 < 0.96 |
| RZDT2 | 102 | 8 | 0.3807827777777777 | 0.7034215147276303 | 0.9936996673826679 | 0.0 | 1 | True | 0 | 120 | 70 | 188 | 11 | 7.37 | — | HVr 0.7034215147276303 < 0.96 |
| RZDT2 | 103 | 14 | 0.5284623974082074 | 0.9762306536836504 | 0.9938782400940892 | 0.0 | 1 | True | 0 | 119 | 75 | 178 | 15 | 6.80 | — | — |
| RZDT2 | 104 | 13 | 0.5360354428144527 | 0.990220370082723 | 0.9914498534636587 | 0.0 | 1 | True | 1 | 102 | 106 | 149 | 18 | 6.58 | — | — |
| Spectral | 100 | 47 | 0.5211072540642279 | 0.9613299834209804 | 0.9645960789643074 | 0.0 | 1 | — | 0 | 52 | 360 | 98 | 25 | 48.32 | 0.03851181175822793 | — |
| Spectral | 101 | 68 | 0.527023755886425 | 0.9722446474451012 | 0.9785593500149965 | 0.0 | 1 | — | 0 | 56 | 388 | 70 | 18 | 62.61 | 0.019322147738074502 | — |
| Spectral | 102 | 83 | 0.5209137832508366 | 0.9611951152803428 | 0.9642127995789893 | 0.02409638554216864 | 1 | — | 0 | 63 | 380 | 75 | 17 | 68.78 | 0.020577496185627986 | — |
| Spectral | 103 | 55 | 0.521078124534009 | 0.9612762457487759 | 0.9676539955765584 | 0.018181818181818188 | 1 | — | 0 | 43 | 391 | 70 | 36 | 59.89 | 0.10595399190820576 | — |
| Spectral | 104 | 77 | 0.5265915217736776 | 0.9714472691526271 | 0.9742571599898815 | 0.0 | 1 | — | 1 | 49 | 375 | 83 | 29 | 57.73 | 0.09230173008032438 | — |
| Null | 100 | 28 | 0.5395026499547799 | 0.976185004794044 | 0.9869225064702694 | 0.0 | 1 | — | 0 | 127 | 490 | 250 | 66 | 85.40 | — | — |
| Null | 101 | 22 | 0.5022402392652996 | 0.9376224080778134 | 0.9642716416506918 | 0.045454545454545414 | 1 | — | 0 | 154 | 389 | 340 | 67 | 74.34 | — | — |
| Null | 102 | 23 | 0.5354954744822475 | 0.9689343553149493 | 0.989776144385156 | 0.0 | 1 | — | 0 | 157 | 425 | 304 | 65 | 79.07 | — | — |
| Null | 103 | 19 | 0.5229050914482678 | 0.9461531083212329 | 0.984096067691576 | 0.0 | 1 | — | 0 | 103 | 507 | 236 | 68 | 81.41 | — | — |
| Null | 104 | 16 | 0.5275780935239818 | 0.9546085154523488 | 0.9798913293839983 | 0.0 | 1 | — | 0 | 140 | 465 | 273 | 58 | 102.82 | — | — |
| ED | 100 | 9 | 0.1929887271596079 | 0.568271204422681 | — | 0.11111111111111116 | 1 | — | 0 | 57 | 191 | 71 | 13 | 12.06 | — | — |
| ED | 101 | 14 | 0.21589718043211859 | 0.5019609445046757 | — | 0.0714285714285714 | 1 | — | 0 | 62 | 167 | 91 | 18 | 11.03 | — | — |
| ED | 102 | 0 | 0.0 | 0.0 | — | 1.0 | 0 | — | 0 | 64 | 150 | 101 | 4 | 8.34 | — | U 0.0 < 0.15, empty report |
| ED | 103 | 3 | -0.5613993244212709 | 0.0 | — | 1.0 | 0 | — | 0 | 56 | 169 | 91 | 23 | 10.68 | — | U -0.5613993244212709 < 0.15, zero HV |
| ED | 104 | 9 | 0.23748218326045312 | 0.5521460760805534 | — | 0.0 | 1 | — | 0 | 69 | 162 | 97 | 21 | 9.81 | — | — |

## Matched partition effect

NoSplit disables only Variance._screen. Axis nomination and global linear slopes remain active. Split and slope counts are ordered by objective 1, objective 2 and constraint. D_P equals Full U_cov minus NoSplit U_cov.

| NoSplit | U_cov | HV or HVr | Arch | CVR | Pos | Dual | G-splits | Pairs | Unique | Repeats | KG_flips | Seconds |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Nonlin | 0.5809666221952663 | 0.9605646143293051 | 0.9763315401632814 | 0.07100893997445723 | 5 | — | 0 | 83.2 | 298 | 161 | 21.6 | 40.59 |
| Spectral | 0.5224428758612238 | 0.963904854539009 | 0.9693091844071215 | 0.011734329269387533 | 5 | — | 0 | 55.2 | 376.8 | 79.4 | 24.8 | 53.24 |


| Cell | Seed | Full splits | NoSplit slopes | Full | NoSplit | D_P |
|---|---|---|---|---|---|---|
| Nonlin | 100 | 0/0/0 | 4/4/4 | 0.6009607273882418 | 0.6009607273882418 | 0.0 |
| Nonlin | 101 | 0/0/1 | 4/4/4 | 0.6146562730292116 | 0.5197390916055287 | 0.09491718142368288 |
| Nonlin | 102 | 0/1/1 | 4/4/4 | 0.6107005775603194 | 0.6006148912672669 | 0.01008568629305251 |
| Nonlin | 103 | 0/0/0 | 4/4/4 | 0.5742146334570848 | 0.5742146334570848 | 0.0 |
| Nonlin | 104 | 0/0/0 | 4/4/4 | 0.6093037672582096 | 0.6093037672582096 | 0.0 |
| Spectral | 100 | 0/0/0 | 4/4/4 | 0.5211072540642279 | 0.5211072540642279 | 0.0 |
| Spectral | 101 | 0/0/0 | 4/4/4 | 0.527023755886425 | 0.527023755886425 | 0.0 |
| Spectral | 102 | 0/0/0 | 4/4/4 | 0.5209137832508366 | 0.5209137832508366 | 0.0 |
| Spectral | 103 | 0/0/0 | 4/4/4 | 0.521078124534009 | 0.521078124534009 | 0.0 |
| Spectral | 104 | 0/0/1 | 4/4/4 | 0.5265915217736776 | 0.5220914615706209 | 0.0045000602030567105 |


| HD cell | Mean D_P | Minimum LOSO | Positive seeds |
|---|---|---|---|
| Nonlin | 0.021000573543347077 | 0.0025214215732631273 | 2 |
| Spectral | 0.0009000120406113421 | 0.0 | 1 |
| Equal-cell mean | 0.01095029279197921 | 0.0018232183120136525 | 3 |


| Full histories | Runs | Nonzero D_P | Mean D_P |
|---|---|---|---|
| any split | 3 | 3 | 0.03650097597326404 |
| no split | 7 | 0 | 0.0 |
| G split | 3 | 3 | 0.03650097597326404 |
| no G split | 7 | 0 | 0.0 |

The largest absolute change was on Nonlin seed 101 (+0.09491718142368288). Utility changed on 0/7 histories without a Full split. Zero splits in all NoSplit runs **PASS**. Slopes fitted in every channel **PASS**.

## Control invariance and implementation

The maximum cross count was 0 over 50 NoCross runs. The off-site L1 variance change before rescreening was nonzero in 0/8,065 discretionary pairs (maximum 0.0).

Fixed-action intervention **PASS**. On the separate seed-100 46-call control, pair spread changed from 11 to 15 with a fixed mean and bits [1, 0]. Target S changed from 244.0 to 452.0. Exact comparisons covered 15 post-pair off-site probability vectors, 13 subsequent forecasts, archive means and counts, event odds, critical value and losses.

**Projected core 1097/1,100 physical lines.** runner.py 190, acquisition_report.py 253, variance_event.py 358, mean_proposals.py 291, __init__.py 5. The in-memory sources include the complete ownership function and collapse doubled blank lines in the three modified modules (1110 lines before formatting).

Run `python -B run_exp_c.py` here. The 150 optimization histories comprise 100 Stage 1, 40 Stage 2 and 10 matched NoSplit runs with five local workers and one numerical thread each. Engineering reports use the same 1,000-draw terminal evaluation banks as Experiment B.

## Limitations

Selection and evaluation share five development seeds. The two-cell partition estimate includes zero-split histories. Split subgroups are descriptive because split acceptance depends on the trajectory. Comparisons use Experiment B's local reruns throughout. Some historical server trajectories differed from those reruns.
