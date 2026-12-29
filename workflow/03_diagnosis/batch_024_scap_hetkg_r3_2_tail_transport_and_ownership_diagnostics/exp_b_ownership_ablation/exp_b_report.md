# Frozen ownership and allocation in SCAP-C

**O1 exact** was selected on the three allocation cells. With paid-slate ranking and equal-cost KG it cleared **2/6** local cell criteria under the R3 event and **4/6** under adaptive odds. Base cleared 1/6 and Adaptive cleared 2/6.

The combined adaptive arm passed Spectral, RZDT2, Null, ED. Failed cells were Nonlin, Microgrid. **Hold Gate B.**

The six cells are HD-Nonlin-20 (B=500), HD-Spectral-30 (B=500), Het-RZDT2 (B=300), Homo-Null-20 (B=800), ED-Staff-24 (B=300), Microgrid-BESS-24 (B=800).

| Local arm | Nonlin | Spectral | RZDT2 | Null | ED | Microgrid | Pooled ΔU | Min LOSO |
|---|---|---|---|---|---|---|---|---|
| Base | FAIL | FAIL | FAIL | PASS | FAIL | FAIL | 0.02489664251876213 | 0.013064045175281853 |
| Adaptive | FAIL | FAIL | FAIL | PASS | PASS | FAIL | 0.012983912988417765 | 0.004523132726634702 |
| Combined R3 | FAIL | PASS | FAIL | PASS | FAIL | FAIL | 0.01097899465160775 | 0.005291625346854102 |
| Combined adaptive | FAIL | PASS | PASS | PASS | PASS | FAIL | 0.01888646018905641 | 0.01089436901390009 |

## Frozen geometry

The synthetic slates included ties at and around the tolerance, equal prediction rows, a dominated site, empty paid sets and 1, 5 and 20 copies of a frontier site. The largest absolute error across union sums, 1/k shares, weights and aggregate risk was 1.1102230246251565e-16. The exact two-way tie split 0.36 into 0.18 each. The minimum gap was 0.002667899149154763 over 60 synthetic plans and -3.469446951953614e-18 over 126536 live pre-exchange plans. The maximum finite-difference error at the origin was 1.1924744525160236e-10. The minimum supporting-plane slack was 0.009289091160638398.

Each elementary cell goes to the highest feasibility probability, shared within 1e-12. O1 uses paid sites, O2 the whole slate. O3 gives paid sites priority and divides the remaining area among unpaid sites. The unit coefficient is 1/(4β) at β = 0.25. The exact-scale arms use 1/(β√(2π)) = 1.5957691216057308, the local Gaussian chain-rule factor for a fixed active envelope. Frozen nonnegative weights preserve convexity and the planning subgradient, including the zero subgradient at a discovery hinge.

## Matched decisions on seed 100

The first optional decision at or after each target retains the original slate, draws, horizon, action set and KG schedule. Five copies of the first paid report site by deletion priority are collapsed onto its existing action ID after weighting. S and P denote a singleton and a pair at the zero-based slate index. An arrow indicates an executed-action change after duplication. Area ratios use the old sum over all rectangles. Asterisks mark replacements for RZDT2 targets 350 and 450 beyond its 300-call budget.

| Cell | Target | Actual | Old/O1 | Old/O2 | Base | O1 | O2 | O1 exact | O2 exact | O3 |
|---|---|---|---|---|---|---|---|---|---|---|
| Nonlin | 60 | 60 | 13.6080 | 12.6718 | S15 | S5 | S5 | S5 | S5 | S5 |
| Nonlin | 150 | 150 | 21.1457 | 21.0954 | S5 | S4 | S4 | S37 | S4 | S4 |
| Nonlin | 250 | 250 | 18.7436 | 18.7350 | S35→S16 | S16 | S16 | S16 | S16 | S16 |
| Nonlin | 350 | 350 | 19.4901 | 19.4900 | S36 | S23 | S23 | S23 | S23 | S23 |
| Nonlin | 450 | 451 | 18.1015 | 18.0773 | P30 | S4 | S4 | S4 | S4 | S4 |
| Spectral | 60 | 61 | 19.4152 | 18.6154 | S0 | S4 | S4 | S4 | S4 | S4 |
| Spectral | 150 | 150 | 22.7601 | 21.7212 | S32 | S4 | S4 | S4 | S4 | S4 |
| Spectral | 250 | 250 | 25.9838 | 25.7762 | P25 | S7 | S7 | S7 | S7 | S7 |
| Spectral | 350 | 350 | 25.1703 | 25.0672 | P42 | S12 | S12 | S12 | S12 | S12 |
| Spectral | 450 | 450 | 33.7601 | 33.5974 | P53 | S5 | S5 | S5 | S5 | S5 |
| RZDT2 | 60 | 61 | 11.7322 | 11.5375 | P6 | P22 | P22 | P22 | P22 | P22 |
| RZDT2 | 100* | 103 | 9.3828 | 8.8531 | P19→P7 | P4 | P4 | P4 | P4 | P4 |
| RZDT2 | 150 | 150 | 10.4968 | 10.2511 | P24 | P18 | P18 | P18 | P18 | P18 |
| RZDT2 | 200* | 200 | 9.9540 | 9.7377 | P28→P16 | P16 | P16 | P16 | P16 | P16 |
| RZDT2 | 250 | 250 | 11.8086 | 11.5232 | P31→P16 | S16 | S16 | S16 | S16 | S16 |

Of 13 in-budget targets, 10 were exact and 3 fell between discretionary decisions. Base flipped at 2/13 of these probes and 4/15 including the replacements. The ratios measure area duplication. Aggregate risk also depends on the Gaussian weights.

Mean cost-two gains below use exhaustive minimization of J over every pair and every two-single multiset, including repeats. The mean update is applied first, then the log-variance update. Discovery is the mass opened once. The three terms sum to J(∅) − J(prefix). The JSON records both prefixes and their common-draw KG at every state before and after duplication.

| Arm | Flips /15 | Max abs Δrisk | Pair wins /15 | P mean | P log-var | P discovery | SS mean | SS log-var | SS discovery |
|---|---|---|---|---|---|---|---|---|---|
| Base | 4 | 0.94771 | 10 | 0.06670704 | 0.0243146 | 0.0006161716 | 0.09206382 | 0 | 0.0009114447 |
| O1 | 0 | 4.7193e-15 | 7 | 0.002155055 | 0.0003420182 | 0.002791473 | 0.001997467 | 0 | 0.004612911 |
| O2 | 0 | 2.7756e-17 | 7 | 0.002214141 | 0.0003554724 | 0.002876176 | 0.002610361 | 0 | 0.004612911 |
| O1 exact | 0 | 7.5309e-15 | 7 | 0.00343897 | 0.0005457821 | 0.002791473 | 0.003395111 | 0 | 0.00447415 |
| O2 exact | 0 | 5.5511e-17 | 7 | 0.003635125 | 0.0005725875 | 0.002791473 | 0.004373213 | 0 | 0.00447415 |
| O3 | 0 | 4.7193e-15 | 7 | 0.00221742 | 0.0003599346 | 0.002876176 | 0.002613415 | 0 | 0.004612911 |

## One-factor allocation effects

Each row averages seeds 100–104. F1 changes only paid ranking after report priority to p·ΔHV. F2 uses the patch’s opposite-payment singleton and, against a funded pair, its best unrestricted second singleton. It compares the two prefixes with 32 common draws every fourth optional decision. O1–O3 change only the frozen risk weights. All use the original event in this table.

HV is physical for ED and Microgrid and a reference ratio elsewhere. Arch is synthetic feasible archive HVr. Positive HV and dual-island service count seeds out of five. G sums constraint splits. Pairs include mandatory pairs. Repeats count optional repeat calls, including both calls of a repeat pair. Seconds measure mean optimizer wall time. ΔU is paired Full minus NoCross. LOSO deletes one seed at a time. The outcome applies to Full.

| Cell | Arm | Mode | U_cov | HV or HVr | Arch | CVR | Pos | Dual | G | Pairs | Unique | Repeats | Seconds | ΔU | Min LOSO | Cell outcome |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Nonlin | Base | Full | 0.5666637907873381 | 0.9567606206022903 | 0.976645640590548 | 0.09213877909530084 | 5 | — | 1 | 62.6 | 328.4 | 127.4 | 55.00 | 0.000711473804438123 | -0.016810800219491384 | FAIL |
| Nonlin | Base | NoCross | 0.5659523169828999 | 0.9612225538629579 | 0.988051410033737 | 0.12703703703703703 | 5 | — | 0 | 45 | 398 | 60.2 | 62.63 | — | — | — |
| Nonlin | F1 | Full | 0.6002562933094346 | 0.9691735519410543 | 0.9842251193071343 | 0.007407407407407418 | 5 | — | 1 | 74 | 310.4 | 143.4 | 55.76 | 0.009528003255827634 | 0.0025088959382945086 | PASS |
| Nonlin | F1 | NoCross | 0.590728290053607 | 0.9644863421923553 | 0.9821672173485037 | 0.13122655122655125 | 5 | — | 0 | 56.8 | 364.8 | 96.4 | 73.75 | — | — | — |
| Nonlin | F2 | Full | 0.5455122613861259 | 0.9518085791409125 | 0.9798832108115887 | 0.07125470021122196 | 5 | — | 2 | 53.6 | 357 | 101 | 59.03 | -0.03190864873323442 | -0.05076391129325125 | FAIL |
| Nonlin | F2 | NoCross | 0.5774209101193603 | 0.9522877121320613 | 0.9777591550064719 | 0.09556433904259991 | 5 | — | 0 | 49.4 | 388.4 | 68.4 | 74.39 | — | — | — |
| Nonlin | O1 | Full | 0.5772842319238798 | 0.9579403890818285 | 0.9839522295088604 | 0.09485082020393314 | 5 | — | 1 | 56.4 | 348.6 | 118 | 69.01 | 0.003736551198542637 | -0.0022734047200460017 | PASS |
| Nonlin | O1 | NoCross | 0.5735476807253371 | 0.9379995872197919 | 0.970463046785278 | 0.06728778467908902 | 5 | — | 0 | 70.6 | 346 | 121.6 | 73.49 | — | — | — |
| Nonlin | O2 | Full | 0.5890705634657941 | 0.9607850130121943 | 0.9731592707670131 | 0.08810256410256409 | 5 | — | 0 | 43 | 381.2 | 85.8 | 66.42 | 0.03837834197302605 | 0.01897905776587494 | FAIL |
| Nonlin | O2 | NoCross | 0.5506922214927681 | 0.9459291489559656 | 0.9698920775777299 | 0.11615686274509804 | 5 | — | 0 | 62.8 | 352.2 | 116.4 | 69.35 | — | — | — |
| Nonlin | O1 exact | Full | 0.591431481556861 | 0.9682353779625312 | 0.9791995296442771 | 0.07368230694037144 | 5 | — | 1 | 64 | 332 | 132.2 | 62.89 | 0.036432514053261575 | 0.025408317198470143 | FAIL |
| Nonlin | O1 exact | NoCross | 0.5549989675035994 | 0.9519373640266141 | 0.9727620228108692 | 0.1979490646833446 | 5 | — | 0 | 96.6 | 293.4 | 173.2 | 53.67 | — | — | — |
| Nonlin | O2 exact | Full | 0.5895148393615455 | 0.9491771661307268 | 0.9885931915948996 | 0.026526315789473686 | 5 | — | 2 | 51 | 354.2 | 109.6 | 48.19 | 0.01130256062836823 | -0.004895801378975884 | PASS |
| Nonlin | O2 exact | NoCross | 0.5782122787331773 | 0.9620215599065338 | 0.9844566209691957 | 0.09453046953046951 | 5 | — | 0 | 73 | 338 | 128.2 | 56.09 | — | — | — |
| Nonlin | O3 | Full | 0.564119967286319 | 0.9527182466755126 | 0.9769165431994208 | 0.09632505175983438 | 5 | — | 2 | 43.2 | 372.4 | 93 | 53.28 | 0.012812216065487237 | -0.012937580197601939 | FAIL |
| Nonlin | O3 | NoCross | 0.5513077512208318 | 0.9427708140662671 | 0.9665555750115602 | 0.07704818607604987 | 5 | — | 0 | 60.8 | 355.8 | 113.6 | 55.15 | — | — | — |
| Spectral | Base | Full | 0.5136907143334211 | 0.9477031134268421 | 0.9546277333430473 | 0.020512820512820506 | 5 | — | 2 | 132 | 216.4 | 205.6 | 39.23 | 0.055614300350371605 | 0.03420534665157321 | FAIL |
| Spectral | Base | NoCross | 0.45807641398304944 | 0.9071478284844202 | 0.9385727926596746 | 0.11465201465201466 | 5 | — | 0 | 107 | 297 | 136.2 | 54.06 | — | — | — |
| Spectral | F1 | Full | 0.5172309615912963 | 0.9541790636253429 | 0.9601083253725707 | 0.011764705882352944 | 5 | — | 4 | 154.2 | 207 | 208.4 | 45.92 | 0.06706616756708836 | 0.049845609764256726 | PASS |
| Spectral | F1 | NoCross | 0.450164794024208 | 0.9082251133256765 | 0.9402213861047467 | 0.1428216374269006 | 5 | — | 0 | 134.2 | 239.8 | 199.2 | 50.03 | — | — | — |
| Spectral | F2 | Full | 0.5071481645701408 | 0.938465402934297 | 0.9559277738885171 | 0.030666666666666665 | 5 | — | 2 | 133 | 207.8 | 225.8 | 47.99 | 0.041534172846957686 | 0.014338226083882633 | PASS |
| Spectral | F2 | NoCross | 0.46561399172318313 | 0.9226294216691322 | 0.9317940613820643 | 0.1448859844271413 | 5 | — | 0 | 110.2 | 292.8 | 127.8 | 59.63 | — | — | — |
| Spectral | O1 | Full | 0.5187590883925957 | 0.9576700368051846 | 0.9675795593487231 | 0.018666860931011865 | 5 | — | 2 | 44.4 | 394.2 | 65 | 84.80 | 0.07081957087258091 | 0.0360612712327078 | PASS |
| Spectral | O1 | NoCross | 0.4479395175200148 | 0.9092813842897661 | 0.9539430098888825 | 0.09895052473763118 | 5 | — | 0 | 100.6 | 288.2 | 179 | 66.42 | — | — | — |
| Spectral | O2 | Full | 0.5181972445872387 | 0.9559855293063777 | 0.9668033952331792 | 0.0035087719298245723 | 5 | — | 1 | 45.2 | 389.2 | 70.8 | 68.05 | 0.07480553873797775 | 0.047742156666153335 | PASS |
| Spectral | O2 | NoCross | 0.443391705849261 | 0.9162202652298691 | 0.9586378524426223 | 0.12370370370370372 | 5 | — | 0 | 90 | 314.4 | 151.8 | 47.59 | — | — | — |
| Spectral | O1 exact | Full | 0.5152891444566162 | 0.9526884690921553 | 0.9632024231773019 | 0.04228872576698663 | 5 | — | 2 | 62.4 | 363.2 | 89.8 | 69.41 | 0.012757351519992532 | 0.006207076104651987 | PASS |
| Spectral | O1 exact | NoCross | 0.5025317929366238 | 0.9291968405134401 | 0.9609438931908677 | 0.057417145652439786 | 5 | — | 0 | 118.8 | 257.4 | 209 | 48.41 | — | — | — |
| Spectral | O2 exact | Full | 0.5133165665323516 | 0.9536641799197457 | 0.964567218454325 | 0.017540106951871647 | 5 | — | 2 | 45 | 406.2 | 47.8 | 59.60 | 0.015938572512764093 | 0.0037683697146091433 | PASS |
| Spectral | O2 exact | NoCross | 0.49737799401958754 | 0.9326088601299278 | 0.9593900155595388 | 0.03809190780079845 | 5 | — | 0 | 98 | 297.8 | 164.4 | 46.03 | — | — | — |
| Spectral | O3 | Full | 0.5169093894143715 | 0.953585832629035 | 0.9669424588903653 | 0.0 | 5 | — | 2 | 42.2 | 393.6 | 65.2 | 55.13 | 0.031667768657936565 | 0.017404955017766288 | PASS |
| Spectral | O3 | NoCross | 0.4852416207564349 | 0.9244906778710895 | 0.9556024154585002 | 0.05931468531468531 | 5 | — | 0 | 74.6 | 335.4 | 131.8 | 45.82 | — | — | — |
| RZDT2 | Base | Full | 0.44691350901393745 | 0.839193265577191 | 0.9594756940987876 | 0.08 | 5 | 4 | 3 | 129.6 | 73.8 | 165.2 | 9.22 | — | — | FAIL |
| RZDT2 | F1 | Full | 0.5163965168195719 | 0.9587593506932007 | 0.9700266014587844 | 0.06675324675324676 | 5 | 5 | 1 | 130.8 | 67.6 | 174.6 | 9.25 | — | — | FAIL |
| RZDT2 | F2 | Full | 0.467632559706632 | 0.8715996039302251 | 0.964050644863007 | 0.05818181818181818 | 5 | 4 | 3 | 123.6 | 79 | 162.8 | 8.20 | — | — | FAIL |
| RZDT2 | O1 | Full | 0.4130396601596169 | 0.763009779716511 | 0.9917961552489724 | 0.0 | 5 | 3 | 1 | 61.2 | 158.4 | 106.2 | 14.25 | — | — | FAIL |
| RZDT2 | O2 | Full | 0.40751189651932995 | 0.7532084217916117 | 0.9869017942452378 | 0.008000000000000007 | 5 | 3 | 0 | 59 | 171.2 | 87.2 | 10.42 | — | — | FAIL |
| RZDT2 | O1 exact | Full | 0.4795432360739001 | 0.8865813126048936 | 0.9922989865902956 | 0.011111111111111117 | 5 | 4 | 0 | 75.2 | 142.6 | 119.4 | 10.22 | — | — | FAIL |
| RZDT2 | O2 exact | Full | 0.45979804300279825 | 0.8493867232267032 | 0.9864750670417377 | 0.0 | 5 | 4 | 1 | 83.6 | 131.8 | 124.6 | 8.25 | — | — | FAIL |
| RZDT2 | O3 | Full | 0.4642404838266304 | 0.861331936307929 | 0.9849557622027252 | 0.02666666666666666 | 5 | 4 | 0 | 77.8 | 136 | 124.8 | 8.20 | — | — | FAIL |

### Nonlin search and reporting

Archived Base Full spent 127.4 calls on optional repeats against 59.8 in NoCross. Archive HVr was 0.976645640590548 versus 0.9859075375531737. In normalized area the discovery deficit (-0.005768450) was offset by less feasible area omitted from the report (+0.010855379) and a smaller failed-only penalty (+0.003490434). The archived ΔU was 0.008577361976279674. Locally, Full visited 328.4 sites versus 398 and ΔU was 0.000711473804438123. F1 alone reversed the archive ordering despite 143.4 Full repeat calls. This implicates the choice of sites as well as the number of repeats.

Ownership alone produced both a higher Full archive and positive ΔU for O1, O2, O1 exact, O2 exact, O3.
O1 exact raised Nonlin archive HVr over NoCross by 0.006437506833408002 and utility by 0.036432514053261575. Its minimum utility gain after deleting one seed was 0.025408317198470143. The decomposition below uses Full minus NoCross. Saved omission and saved charge enter with positive signs.

| Arm | ΔArch HVr | ΔDiscovery | Saved omission | Saved charge | ΔU |
|---|---|---|---|---|---|
| Base | -0.011405769443188895 | -0.007103686680233023 | 0.0043247267836851845 | 0.0034904337009859622 | 0.000711473804438123 |
| F1 | 0.0020579019586306037 | 0.0012816926385864845 | 0.0016375728809506552 | 0.006608737736290493 | 0.009528003255827634 |
| F2 | 0.0021240558051167867 | 0.0013228942603157768 | -0.0016213055743649508 | -0.03161023741918525 | -0.03190864873323442 |
| O1 | 0.01348918272358246 | 0.008401268158016695 | 0.004018166522482302 | -0.00868288348195636 | 0.003736551198542637 |
| O2 | 0.0032671931892832794 | 0.002034857609218044 | 0.007217600468707186 | 0.029125883895100825 | 0.03837834197302605 |
| O1 exact | 0.006437506833408002 | 0.004009377164264705 | 0.00614127379247229 | 0.026281863096524583 | 0.036432514053261575 |
| O2 exact | 0.004136570625703851 | 0.0025763190990331307 | -0.010576002893742475 | 0.019302244423077576 | 0.01130256062836823 |
| O3 | 0.010360968187860541 | 0.006452968567971107 | -0.00025755624784828957 | 0.006616803745364419 | 0.012812216065487237 |
| Adaptive | -0.006171104622887102 | -0.0038434578158254907 | 0.003317108941138636 | -0.007612133032105506 | -0.008138481906792361 |
| Combined R3 | -0.001088877414985223 | -0.0006781694148531248 | -0.0035665923316237523 | 0.013311587564241245 | 0.009066825817764367 |
| Combined adaptive | -0.0028697759954622094 | -0.001787340136564941 | 0.01601872637141455 | 0.0019700884173150745 | 0.016201474652164684 |

F1 alone had the highest three-cell mean Full utility (0.5446279239067676). F2 alone cut Nonlin pairs to 53.6 but reversed the utility gain to -0.03190864873323442. On RZDT2, O1 exact found archive HVr 0.9922989865902956 yet reported only 0.8865813126048936. The largest loss there occurred between discovery and reporting.

## Six-cell comparison

Selection first favored positive paired ΔU on both HD cells, then maximum equal-cell Full U_cov over Nonlin, Spectral and RZDT2. O1 exact averaged 0.5287546206957925. Adaptive combines F1 and F2 with R3.1 adaptive odds and the original rectangles. Both combined arms add O1 exact to F1 and F2. Their only difference is the event model.

Nonlin and Spectral require Arch ≥ 0.980 and 0.955 respectively, both with CVR ≤ 0.10. RZDT2 requires HVr ≥ 0.960 and dual ≥ 4. Null requires CVR ≤ 0.10. ED requires U ≥ 0.15 and five positive reports. Microgrid requires U > 0, CVR ≤ 0.25 and at least four positive reports. All comparisons use the unrounded means.

| Cell | Arm | Mode | U_cov | HV or HVr | Arch | CVR | Pos | Dual | G | Pairs | Unique | Repeats | Seconds | ΔU | Min LOSO | Cell outcome |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Nonlin | Base | Full | 0.5666637907873381 | 0.9567606206022903 | 0.976645640590548 | 0.09213877909530084 | 5 | — | 1 | 62.6 | 328.4 | 127.4 | 55.00 | 0.000711473804438123 | -0.016810800219491384 | FAIL |
| Nonlin | Base | NoCross | 0.5659523169828999 | 0.9612225538629579 | 0.988051410033737 | 0.12703703703703703 | 5 | — | 0 | 45 | 398 | 60.2 | 62.63 | — | — | — |
| Nonlin | Adaptive | Full | 0.5697145350359568 | 0.9525505949544056 | 0.9701879282267972 | 0.048922558922558944 | 5 | — | 1 | 62.6 | 341 | 120.6 | 42.57 | -0.008138481906792361 | -0.026241620482424843 | FAIL |
| Nonlin | Adaptive | NoCross | 0.5778530169427492 | 0.9533957073842747 | 0.9763590328496844 | 0.14842995169082127 | 5 | — | 0 | 67.6 | 347.4 | 114.2 | 45.64 | — | — | — |
| Nonlin | Combined R3 | Full | 0.5775427469275569 | 0.9495603833970163 | 0.9797000164795185 | 0.13251244052159386 | 5 | — | 1 | 65.6 | 302 | 167 | 42.44 | 0.009066825817764367 | -0.013012793854133453 | FAIL |
| Nonlin | Combined R3 | NoCross | 0.5684759211097925 | 0.9563758267014492 | 0.9807888938945037 | 0.07808484421756734 | 5 | — | 0 | 105 | 275.8 | 195.2 | 41.98 | — | — | — |
| Nonlin | Combined adaptive | Full | 0.5769544507452028 | 0.9629367210441098 | 0.9764226317973721 | 0.018526315789473703 | 5 | — | 1 | 79.4 | 281 | 186.4 | 37.75 | 0.016201474652164684 | -0.008167127374618721 | FAIL |
| Nonlin | Combined adaptive | NoCross | 0.5607529760930381 | 0.9400866267820215 | 0.9792924077928343 | 0.12118125225086178 | 5 | — | 0 | 109.4 | 272.8 | 198.2 | 40.87 | — | — | — |
| Spectral | Base | Full | 0.5136907143334211 | 0.9477031134268421 | 0.9546277333430473 | 0.020512820512820506 | 5 | — | 2 | 132 | 216.4 | 205.6 | 39.23 | 0.055614300350371605 | 0.03420534665157321 | FAIL |
| Spectral | Base | NoCross | 0.45807641398304944 | 0.9071478284844202 | 0.9385727926596746 | 0.11465201465201466 | 5 | — | 0 | 107 | 297 | 136.2 | 54.06 | — | — | — |
| Spectral | Adaptive | Full | 0.5132355928928777 | 0.9470746116866867 | 0.9549952895916197 | 0.01964285714285714 | 5 | — | 3 | 126.4 | 219.6 | 210.6 | 30.30 | 0.029485001855965053 | 0.01827364970831663 | FAIL |
| Spectral | Adaptive | NoCross | 0.4837505910369126 | 0.9108980038655821 | 0.9341391655239922 | 0.10761904761904764 | 5 | — | 0 | 111.6 | 294.4 | 129 | 36.48 | — | — | — |
| Spectral | Combined R3 | Full | 0.5169731855552091 | 0.9541116236726868 | 0.9685077964136924 | 0.0283266129032258 | 5 | — | 4 | 72.2 | 345.6 | 107 | 51.00 | 0.01723527694482696 | 0.011841416560379292 | PASS |
| Spectral | Combined R3 | NoCross | 0.4997379086103822 | 0.9247775645067418 | 0.9539222985428565 | 0.03703703703703705 | 5 | — | 0 | 138 | 218.4 | 252.6 | 33.66 | — | — | — |
| Spectral | Combined adaptive | Full | 0.5198557871743597 | 0.9595763055697223 | 0.9683245988258795 | 0.015762273901808798 | 5 | — | 4 | 56.2 | 363.4 | 96.4 | 52.94 | 0.026695910273247404 | 0.019392896748097355 | PASS |
| Spectral | Combined adaptive | NoCross | 0.4931598769011122 | 0.9343159754001984 | 0.9556031716651752 | 0.08418518518518518 | 5 | — | 0 | 126.6 | 237.6 | 233.4 | 37.11 | — | — | — |
| RZDT2 | Base | Full | 0.44691350901393745 | 0.839193265577191 | 0.9594756940987876 | 0.08 | 5 | 4 | 3 | 129.6 | 73.8 | 165.2 | 9.22 | — | — | FAIL |
| RZDT2 | Adaptive | Full | 0.5073479168355188 | 0.94361544366518 | 0.9731021803409802 | 0.08571428571428572 | 5 | 5 | 2 | 124 | 69.4 | 181.6 | 6.51 | — | — | FAIL |
| RZDT2 | Combined R3 | Full | 0.5151744884512862 | 0.9556667102585802 | 0.98372689458976 | 0.051764705882352935 | 5 | 5 | 0 | 100.4 | 90.6 | 176.6 | 7.13 | — | — | FAIL |
| RZDT2 | Combined adaptive | Full | 0.5254449006285913 | 0.9726838164708985 | 0.9893523319616069 | 0.009523809523809535 | 5 | 5 | 1 | 98.2 | 92.8 | 172.8 | 7.09 | — | — | PASS |
| Null | Base | Full | 0.5110072375311675 | 0.9579663387914876 | 0.9738792142125903 | 0.027884615384615376 | 5 | — | 0 | 223.6 | 345 | 309.6 | 61.32 | — | — | PASS |
| Null | Adaptive | Full | 0.5268324132714926 | 0.960658726985119 | 0.9777173951319054 | 0.06352941176470588 | 5 | — | 0 | 208.4 | 346.4 | 311.4 | 55.45 | — | — | PASS |
| Null | Combined R3 | Full | 0.5267047443235563 | 0.9530282629856077 | 0.9779046352093629 | 0.0 | 5 | — | 0 | 122.8 | 437.4 | 321.8 | 74.18 | — | — | PASS |
| Null | Combined adaptive | Full | 0.5256004228821329 | 0.9523461984265041 | 0.9742975054700804 | 0.008333333333333326 | 5 | — | 0 | 133.4 | 411.4 | 348.2 | 74.95 | — | — | PASS |
| ED | Base | Full | 0.17460320803054177 | 0.4059524586710096 | — | 0.2 | 4 | — | 0 | 87.8 | 150.2 | 79 | 10.17 | — | — | FAIL |
| ED | Adaptive | Full | 0.19364403652193946 | 0.4695023187892925 | — | 0.039999999999999994 | 5 | — | 0 | 91.2 | 148.4 | 78 | 8.85 | — | — | PASS |
| ED | Combined R3 | Full | -0.14666973389065213 | 0.32689188956566095 | — | 0.44 | 3 | — | 0 | 58.2 | 164.2 | 104.6 | 10.93 | — | — | FAIL |
| ED | Combined adaptive | Full | 0.19769989944985247 | 0.503062599819022 | — | 0.1 | 5 | — | 0 | 66.6 | 147.2 | 119.2 | 9.02 | — | — | PASS |
| Microgrid | Base | Full | 0.004771291185688791 | 0.007133080322604738 | — | 0.4 | 3 | — | 0 | 247.4 | 322.2 | 368.8 | 42.35 | 0.018364153401476672 | 0.008865226615635293 | FAIL |
| Microgrid | Base | NoCross | -0.013592862215787881 | 0.0061504615275153685 | — | 0.5928571428571429 | 3 | — | 0 | 210 | 399.6 | 318 | 61.48 | — | — | — |
| Microgrid | Adaptive | Full | 0.002300347429552395 | 0.007865757964968662 | — | 0.7166666666666667 | 2 | — | 0 | 178.2 | 366 | 354.8 | 52.78 | 0.0176052190160806 | 0.012770828131372557 | FAIL |
| Microgrid | Adaptive | NoCross | -0.015304871586528206 | 0.006027225656084363 | — | 0.7714285714285715 | 3 | — | 0 | 132.4 | 485 | 262.8 | 82.90 | — | — | — |
| Microgrid | Combined R3 | Full | 0.0054518427812647475 | 0.008150504957990792 | — | 0.6 | 2 | — | 0 | 260.2 | 194 | 553 | 33.27 | 0.0066348811922319175 | 0.0005374912839528055 | FAIL |
| Microgrid | Combined R3 | NoCross | -0.0011830384109671704 | 0.004002336240592706 | — | 0.9 | 1 | — | 0 | 296.6 | 192.2 | 572.8 | 36.87 | — | — | — |
| Microgrid | Combined adaptive | Full | 0.005663389896451746 | 0.010048934922172504 | — | 0.3 | 4 | — | 0 | 221 | 221.4 | 530 | 35.31 | 0.01376199564175714 | 0.007658160612375838 | FAIL |
| Microgrid | Combined adaptive | NoCross | -0.008098605745305394 | 0.0060595685814671 | — | 0.6666666666666666 | 2 | — | 0 | 282.4 | 207.4 | 557.6 | 39.98 | — | — | — |

The pooled gain averages the Nonlin, Spectral and Microgrid differences within each seed. The minimum LOSO removes the same seed in all three cells. The split requirement counts Full Gaussian HD histories with at least one constraint split.

| Arm | Cells | Pooled ΔU | Min LOSO | Positive /5 | ΔU > 0 | Clean controls | G histories /10 | G ≥ 1 | Joint local |
|---|---|---|---|---|---|---|---|---|---|
| Base | 1/6 | 0.02489664251876213 | 0.013064045175281853 | 3 | PASS | PASS | 3 | PASS | FAIL |
| Adaptive | 2/6 | 0.012983912988417765 | 0.004523132726634702 | 3 | PASS | PASS | 4 | PASS | FAIL |
| Combined R3 | 2/6 | 0.01097899465160775 | 0.005291625346854102 | 3 | PASS | PASS | 5 | PASS | FAIL |
| Combined adaptive | 4/6 | 0.01888646018905641 | 0.01089436901390009 | 3 | PASS | PASS | 3 | PASS | FAIL |

The review also specified stronger targets for preservation, assessed separately.

| Arm | Dual 5/5 | Nonlin Arch ≥ 0.985 | Spectral U ≥ 0.516544 | Spectral CVR ≤ 0.00625 | ΔU ≥ 0.029859 |
|---|---|---|---|---|---|
| Base | FAIL | FAIL | FAIL | FAIL | FAIL |
| Adaptive | PASS | FAIL | FAIL | FAIL | FAIL |
| Combined R3 | PASS | FAIL | PASS | FAIL | FAIL |
| Combined adaptive | PASS | FAIL | PASS | FAIL | FAIL |

With adaptive odds, adding ownership raised RZDT2 reported HVr from 0.94361544366518 to 0.9726838164708985 with both islands represented on all five seeds. It also reversed the Nonlin utility contrast from -0.008138481906792361 to 0.016201474652164684. The combined Nonlin archive contrast was -0.0028697759954622094 HVr. The Nonlin utility gain came mainly from reduced omission (+0.016018726), and its minimum LOSO was -0.008167127374618721. The two HD families recorded 5 constraint splits across 3/10 histories.

With combined allocation held fixed, adaptive odds changed ED service from 3/5 to 5/5. The original event returned only infeasible designs on ED seeds 100 (7 designs), 102 (1 designs). Under adaptive odds, the entire Microgrid CVR of 0.3 came from seeds 102 (0 designs, CVR 1.0), 103 (4 designs, CVR 0.5).

Two comparisons isolate the marginal effect of ownership given F1, F2 and adaptive odds, and the effect of adaptive odds given the combined allocation. Each entry is a paired change in utility.

| Cell | Add ownership, Full | Change event, Full | Add ownership, NoCross | Change event, NoCross |
|---|---|---|---|---|
| Nonlin | 0.007239915709245981 | -0.0005882961823540534 | -0.017100040849711062 | -0.007722945016754368 |
| Spectral | 0.00662019428148195 | 0.00288260161915046 | 0.0094092858641996 | -0.006578031709269983 |
| RZDT2 | 0.018096983793072362 | 0.010270412177305044 | — | — |
| Null | -0.0012319903893595273 | -0.0011043214414233394 | — | — |
| ED | 0.004055862927913001 | 0.3443696333405046 | — | — |
| Microgrid | 0.0033630424668993505 | 0.00021154711518699826 | 0.007206265841222812 | -0.006915567334338224 |

## Reproduction and limitations

The 355 local trajectories use the 042b1ef solver, route C, a fixed 0.75 threshold, five workers and one numerical thread per worker. All in-memory changes are in run_exp_b.py. Evaluation uses terminal reports only, with 1,000 common out-of-sample draws per reported engineering design. The synthetic HV divisor is the archived raw-to-displayed ratio. Operational archive HVr is undefined. All NoCross runs retained the original isolation logic. The maximum observed NoCross propagation count was 0.

Base reproduced 39/45 available reference histories within 1e-8. Maximum absolute metric difference was 0.375.
Adaptive reproduced 33/37 available reference histories within 1e-8. Maximum absolute metric difference was 1.0.

| Arm | Cell | Mode | Seed | Reference U | Local U | Max absolute error |
|---|---|---|---|---|---|---|
| Adaptive | Microgrid | Full | 104 | 0.004821890651250743 | -0.010297666124152144 | 1.0 |
| Adaptive | Microgrid | NoCross | 102 | -0.04011247209615404 | -0.03166215173889376 | 0.008450320357260281 |
| Adaptive | Nonlin | Full | 101 | 0.5856110340531226 | 0.5615714571713484 | 0.02403957688177427 |
| Adaptive | Nonlin | NoCross | 102 | 0.5925247015630435 | 0.5694146636343556 | 0.11111111111111116 |
| Base | Microgrid | NoCross | 101 | 0.00933768033435333 | -0.050049704031196914 | 0.375 |
| Base | Microgrid | NoCross | 104 | -0.039091985908164456 | 0.003149604656425428 | 0.2857142857142857 |
| Base | Nonlin | NoCross | 102 | 0.5594850176112636 | 0.5988144584704718 | 0.08180523698715314 |
| Base | Spectral | NoCross | 104 | 0.3980698618084646 | 0.4503263598478007 | 0.052256498039336075 |
| Base | Null | Full | 102 | 0.5217596342758304 | 0.5205454904206341 | 0.07692307692307687 |
| Base | ED | Full | 104 | 0.28762049119542166 | 0.2686309256181747 | 0.04415073996709906 |

The unmodified R3 runner and its own terminal evaluator reproduced 5/6 discrepant local Base runs within tolerance on all metrics. Local contrasts pair only locally replayed histories. The historical Base three-cell gain was 0.02985931885860109 with minimum LOSO 0.01926739060008055.
HD-Spectral-30 NoCross seed 104 had identical raw HV, U, CVR, pairs and unique sites. The regenerated reference HV was 1.463586708611923 against 1.463586500201018 in the archived scale. This explains the 1.2959612827323497e-07 difference in local HVr. The larger differences against historical trajectories remain unresolved.

The specified upper clip matches discovery. 41123 ownership slates contained negative predictions, 0 had union above one by more than 1e-12 and the maximum was 0.8822181942448237. The unit-square bound assumes nonnegative coordinates. Identical copies preserve total union. A tie with distinct predictions can redistribute ownership. The local scaling argument supplies neither a global derivative for the optimized antichain nor the original full-rectangle risk bound.

These five development seeds support paired policy comparisons. Changed actions also change later forecasts and archives. The selected variant was assessed on the same seeds. This local screen does not establish a partition effect or replace an independent unsplit replay.
