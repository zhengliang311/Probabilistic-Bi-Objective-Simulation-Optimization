# Coverage-DP access and learning in SCAP-C

**DP4 ranked first with 4/6 cells.** No candidate cleared Gate A. Hold Gate B. DP4 missed Nonlin and ED.

DP4 matched CombinedAdaptive’s pass count, gaining Microgrid and losing ED. Its cross-site and partition contrasts remained positive after deleting any one seed. The partition gain was small. The main remaining failures concern the feasible archive in Nonlin and the feasibility of the sole recommendation on ED seed 102.

## 1. Access, revelation and the next executable action

On 216 synthetic copy tests (1, 5 and 20 copies of each site), the largest error in shares, total mass or weighted risk was 3.33e-16. The maximum discrepancy between the selected report’s integrated density and the DP was 1.11e-16 in fixtures and 3.33e-16 in live plans. Minimum convex gaps were 0.0 (48 synthetic) and -6.505213034913027e-19 (54,497 live). The supporting bound uses nonnegative weights frozen before greedy allocation and applies before the KG exchange.

A site with p = 0.748 on the empty unit report has revelation density 0.748. Two tied sites each receive 0.374. A difference of 5e−13 still splits the cell, whereas 2e−12 selects one winner. Behind a selected site with p = 0.99 the dominated site’s density is 0.02992 before competition. Winning a cell still depends on the other sites.

All 12/12 archived first disagreements matched in step, slate size, designs and block sizes. The oracle priced 772 actions across 386 sites. Each state used 64 common Gaussian draws with the frozen correlated posterior and an exact strict-antichain solve per draw. KG₁ updates one block. KG₄ repeats that same block four times. Both gains divide by the original block cost. The maximum absolute discrepancy between the value-only recurrence and the original solver was 0 across 3,392 paired draws. All A and I were nonnegative. The calculation subtracts the current value from each conditional value before averaging. The JSON also retains the uncentered calculation, whose minimum was −1.39e−17 at an unchanged optimum.

S and P indicate singleton and pair at a zero-based slate index. The two oracle columns give winner and gain. The following four columns give A, I and the two allocated revelation masses at the KG₁ winner. The last four columns show executed actions and their KG₁ under each policy’s scheduled comparison. O2 uses unit scale. O2e uses the archived exact scale. An asterisk marks a DP1 selection probe.

| State | Calls | KG₁ | KG₄ | A | I | Ĩ(V) | Ĩ(P) | DP1 | O1 exact | O2 | O2e |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Microgrid 102 SCALE∗ | 56 | S13 0.01003812 | S13 0.01117134 | 0.004009635 | 0.01021966 | 0.01422929 | 0 | S13 0.01003812 | S2 0.002321596 | S2 0.002321596 | S13 0.01003812 |
| Microgrid 102 SCOPE∗ | 48 | P1 0.0194059 | P1 0.02173059 | 0.003462954 | 0.03822695 | 0.03874802 | 0 | P1 0.0194059 | P17 0.01845267 | P1 0.0194059 | P1 0.0194059 |
| RZDT2 102 SCALE | 41 | P16 0.00194684 | P14 0.006199922 | 0 | 0.0209877 | 0.01691854 | 0.01691854 | P11 0.0008299259 | P14 0.0008886847 | P10 0.0005745371 | P14 0.0008886847 |
| RZDT2 102 SCOPE∗ | 31 | P14 0.04419059 | P14 0.07560152 | 0 | 0.141702 | 0.0004626754 | 0 | P7 0.04214442 | P16 0.04236185 | P7 0.04214442 | P7 0.04214442 |
| Nonlin 102 SCOPE | 31 | S4 0.2037983 | S4 0.204445 | 0.06575896 | 0.1373168 | 0.08009095 | 0 | S8 0.07753026 | S5 0.1755639 | S4 0.2037983 | S4 0.2037983 |
| Nonlin 103 F2 | 179 | S32 0.000745351 | S32 0.001079673 | 0 | 0.002367233 | 0.001967217 | 0.001967217 | S32 0.000745351 | S5 0.0004626559 | S5 0.0004626559 | S5 0.0004626559 |
| Nonlin 103 SCALE | 33 | S14 0.07549815 | S14 0.07650219 | 0.04229092 | 0.03751154 | 0.01618053 | 0 | S10 0.05159985 | S5 0.07124096 | S5 0.07124096 | S4 0.07259086 |
| Nonlin 103 SCOPE∗ | 30 | S4 0.3219388 | S4 0.3224076 | 0 | 0.3413814 | 0.008209747 | 0 | S9 0.3161469 | S5 0.3145373 | S9 0.3161469 | S9 0.3161469 |
| Spectral 101 SCALE | 44 | S9 0.01179938 | S9 0.01199572 | 0.0115519 | 0.0001331774 | 0.01168487 | 0 | S9 0.01179938 | S18 -0.001854189 | S5 0.0006337987 | S18 -0.001854189 |
| Spectral 101 SCOPE | 31 | S5 0.1125774 | S5 0.1127641 | 0.09208519 | 0.02000652 | 0.009082733 | 0 | S14 0.07679093 | S5 0.1125774 | S3 0.06599631 | S3 0.06599631 |
| ED 102 SCALE | 34 | P16 0.0006794655 | P16 0.006426176 | 0 | 0.03946216 | 0.03946216 | 0.03946216 | P16 0.0006794655 | P16 0.0006794655 | S2 9.795751e-06 | P16 0.0006794655 |
| ED 102 SCOPE∗ | 30 | P1 0.009114653 | P17 0.01232129 | 0 | 0.02385158 | 0.02385158 | 0 | P1 0.009114653 | S1 0.005276985 | P1 0.009114653 | P1 0.009114653 |

At the RZDT2 scope disagreement both competing actions have zero access and substantial one-label information (0.171216 and 0.163735). Both oracles prefer a third action. At the ED scope disagreement the same design has identical A and I for the two block sizes. A pair raises KG₁ per call from 0.005277 to 0.009115. At the Nonlin F2 disagreement the singleton at site 5 beats the pair there under KG₁, the ordering reverses under KG₄, and both full-slate oracles select a singleton at site 32.

Mean regret is the sample maximum minus the policy’s executed gain per call on the same state.

| Policy | KG₁ matches /12 | KG₁ mean regret | KG₄ matches /12 | KG₄ mean regret |
| --- | --- | --- | --- | --- |
| DP1_union | 5 | 0.002363734 | 5 | 0.003236817 |
| DP1_access | 6 | 0.01624231 | 5 | 0.01635966 |
| O1_exact | 2 | 0.005768638 | 3 | 0.005716832 |
| O2_exact | 5 | 0.006026736 | 5 | 0.005875362 |
| O2_all_slate | 3 | 0.006656923 | 2 | 0.006537651 |

Before screening, DP1 selected **cell access** by higher mean KG₁ on the five marked states. Union discovery scored 0.0786024590457601 and cell access 0.07936999265405367. Cell access awards each uncovered density increment once among unpaid maximizers. Only ED changed the executed action among the five probes. Outside those probes, the Nonlin 102 scope decision alone cost cell access 0.126268 per call against the oracle. The JSON gives both alternatives and every site’s counterfactual DP values, probabilities, coordinates, integer designs and both gains for each block size.

| CombinedAdaptive | Pair to two singles | Second single next | Rate |
| --- | --- | --- | --- |
| Nonlin 103 | 11 | 0 | 0.00% |
| RZDT2 102 | 9 | 0 | 0.00% |
| ED 102 | 2 | 1 | 50.00% |
| Microgrid 102 | 1 | 0 | 0.00% |
| Total | 23 | 1 | 4.35% |

The next optional block had to match the second integer design and cost one. Mandatory blocks were skipped. F2 prices both singletons together and commits only the first. The observed rate measures follow-through, without assigning the value of the second singleton to the first.

## 2. Four-cell screen

Immediate SCAP-C retains p × added hypervolume for paid ranking, adaptive odds, the 0.75 cutoff and all three split channels. DP1 prices revelation over all sites. DP2–DP4 use paid revelation with the original union discovery. Each divides allocated mass by the site standard deviation. DP1 and DP2 compare equal block sizes every fourth optional step. DP3 uses F2 on that schedule. All omit initial reordering.

DP4 took 20.57 s on Microgrid 800, seed 100. It compared actions at every optional step. The timed run counts once in the screen. The first greedy gains nominate the best paid and unpaid singletons and affordable pairs, plus the leader if distinct. DP4 maximizes correlated KG per call over 32 common draws, breaking ties by (integer design, cost). The largest menu contained 5 actions. All scores were below 1e−12 in 928/19953 decisions, retaining the leader.

Each entry gives the unrounded decision statistics and outcome for five Full histories. Microgrid requires positive mean U, CVR ≤ 0.25 and ≥4 positive reports. RZDT2 requires reported HVr ≥ 0.96 and ≥4 dual-island reports. Nonlin requires archive HVr ≥ 0.98 and CVR ≤ 0.10. ED requires U ≥ 0.15 and five positive reports. Reference rows use Round 24 local records.

| Arm | Microgrid U / CVR / positive | RZDT2 HVr / dual | Nonlin archive / CVR | ED U / positive | Pass /4 | Mean U | Pass /6 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| DP4 | 0.01011974154428418 / 0.2 / 5 Pass | 0.961369150543675 / 5 Pass | 0.9790963404815467 / 0.021764705882352953 Fail | 0.04834399754954759 / 4 Fail | 2 | 0.2939115156144185 | 4 |
| DP2 | 0.005766580585272134 / 0.2 / 4 Pass | 0.8877511332314673 / 5 Fail | 0.9791332381339012 / 0.03986013986013985 Fail | 0.09883215165849076 / 4 Fail | 1 | 0.293416280688722 | 3 |
| DP3 | 0.00222199959035885 / 0.6 / 2 Fail | 0.8750497400305624 / 4 Fail | 0.9878297485389337 / 0.05210437710437712 Pass | 0.04247706510388931 / 4 Fail | 1 | 0.2795541192230004 | – |
| DP1 | 0.00874551740498056 / 0.4 / 3 Fail | 0.7679602148355369 / 3 Fail | 0.968025034005595 / 0.045500000000000006 Fail | 0.13163641436335688 / 5 Fail | 0 | 0.2858097172774927 | – |
| CombinedAdaptive | 0.005663389896451746 / 0.3 / 4 Fail | 0.9726838164708985 / 5 Pass | 0.9764226317973721 / 0.018526315789473703 Fail | 0.19769989944985247 / 5 Pass | 2 | 0.3264406601800246 | 4 |
| P4_O2_exact | 0.002852437355943139 / 0.2 / 4 Pass | 0.914298463228038 / 5 Fail | 0.9766664849328133 / 0.05670498084291189 Fail | 0.016993753286181735 / 3 Fail | 1 | 0.2791875163840954 | 3 |

Ranking used pass count then equal-cell mean U. The top two and all arms with at least three passes advanced. Six-cell ranking uses joint success, then cells passed, then screen rank.

DP4 was the only arm to pass both Microgrid and RZDT2. Relative to DP2 it visited fewer RZDT2 sites (93.6 versus 134.6) and found slightly less feasible archive area (0.98158 versus 0.98634 HVr). Its reported HVr rose by 0.07362. The improvement came from retaining more of the discovered frontier in the final report. Both methods served both islands on every seed.

DP3 passed Nonlin with F2, raising mean sites visited from DP2’s 315.2 to 343.8 and reducing repeat calls from 148 to 121.6. Microgrid positive reports fell from four to two. On ED, DP1 achieved five positive reports but missed the utility criterion. DP2 and DP4 each returned one infeasible design and no feasible design on seed 102, with utilities −0.340065 and −0.450911.

## 3. Six-cell comparison and matched controls

Spectral requires archive HVr ≥ 0.955 and CVR ≤ 0.10. Null requires CVR ≤ 0.10 and zero splits on all channels. G counts accepted constraint splits. Seconds are mean optimizer wall time per trajectory. HV is physical for Microgrid and ED, relative to the archived reference elsewhere.

| Arm | Full cell | B | U | HV or HVr | Archive | CVR | Pos /5 | Dual /5 | G | Null splits | s | Cell |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| DP4 | Microgrid | 800 | 0.01011974154428418 | 0.015129013608704852 | – | 0.2 | 5 | – | 1 | – | 39.14 | Pass |
| DP4 | RZDT2 | 300 | 0.5196297615031685 | 0.961369150543675 | 0.9815816926796779 | 0.021052631578947368 | 5 | 5 | 1 | – | 6.68 | Pass |
| DP4 | Nonlin | 500 | 0.5975525618606736 | 0.9655690098267771 | 0.9790963404815467 | 0.021764705882352953 | 5 | – | 1 | – | 41.76 | Fail |
| DP4 | Spectral | 500 | 0.5196341809816438 | 0.9586213462667031 | 0.966765713274238 | 0.00235294117647058 | 5 | – | 3 | – | 51.65 | Pass |
| DP4 | Null | 800 | 0.5278669089474143 | 0.9551311028493366 | 0.9810099046685805 | 0.0 | 5 | – | 0 | 0 | 57.63 | Pass |
| DP4 | ED | 300 | 0.04834399754954759 | 0.3729351385414167 | – | 0.2785714285714286 | 4 | – | 0 | – | 9.28 | Fail |
| DP2 | Microgrid | 800 | 0.005766580585272134 | 0.008621037974981843 | – | 0.2 | 4 | – | 0 | – | 40.81 | Pass |
| DP2 | RZDT2 | 300 | 0.4797678277571162 | 0.8877511332314673 | 0.9863366529472496 | 0.021052631578947368 | 5 | 5 | 0 | – | 10.13 | Fail |
| DP2 | Nonlin | 500 | 0.5892985627540088 | 0.9675711332703607 | 0.9791332381339012 | 0.03986013986013985 | 5 | – | 1 | – | 52.49 | Fail |
| DP2 | Spectral | 500 | 0.5171597471458576 | 0.9545003867975564 | 0.9687344961800999 | 0.01499999999999999 | 5 | – | 3 | – | 56.95 | Pass |
| DP2 | Null | 800 | 0.5183034047149765 | 0.9624349290855492 | 0.9807484533284566 | 0.006896551724137922 | 5 | – | 0 | 0 | 100.44 | Pass |
| DP2 | ED | 300 | 0.09883215165849076 | 0.38793755273726466 | – | 0.24615384615384614 | 4 | – | 0 | – | 11.76 | Fail |

Contrasts subtract the matched control from Full. Dₓ averages Microgrid, Nonlin and Spectral within seed. Dₚ averages the two HD cells. LOSO removes the same seed in each cell. Joint success requires six cells, positive pooled means and minima, at least one HD constraint split, clean isolation, valid slope-preserving controls and ≤1,100 physical core lines.

| Arm | Cells /6 | Dₓ | Min LOSO | Dₚ | Min LOSO | HD G | G runs /10 | Drifts | Pair checks | Fixed action | Full s | LOC | Joint |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| DP4 | 4 | 0.030173994279341143 | 0.02489394689096665 | 0.0006143386469481982 | 0.00022784001135742193 | 4 | 4 | 0 | 2243 | Pass | 34.36 | 1099 | Fail |
| DP2 | 3 | 0.040598201558507734 | 0.03478006259919671 | 0.007448560877621069 | -0.0005780147558245019 | 4 | 4 | 0 | 1999 | Pass | 45.43 | 1075 | Fail |


| Arm | Control | Cell | Control U | ΔU | Min LOSO | ΔU > 0 /5 | G | s |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| DP4 | NoCross | Microgrid | -0.017242078246548456 | 0.027361819790832635 | 0.021300767376525143 | 4 | 0 | 47.27 |
| DP4 | NoCross | Nonlin | 0.578096273016738 | 0.01945628884393562 | 0.009931141955429879 | 4 | 0 | 39.71 |
| DP4 | NoCross | Spectral | 0.47593030677838866 | 0.043703874203255166 | 0.021684898897566696 | 5 | 0 | 33.97 |
| DP4 | NoSplit | Nonlin | 0.5973902602671428 | 0.00016230159353085581 | 0.0 | 1 | 0 | 35.86 |
| DP4 | NoSplit | Spectral | 0.5185678052812783 | 0.0010663757003655406 | 0.0002528030308012741 | 3 | 0 | 47.15 |
| DP2 | NoCross | Microgrid | -0.016694563572058386 | 0.02246114415733052 | 0.01760403502879341 | 5 | 0 | 46.10 |
| DP2 | NoCross | Nonlin | 0.5446320959147019 | 0.044666466839306994 | 0.03614344317758439 | 5 | 0 | 46.45 |
| DP2 | NoCross | Spectral | 0.4624927534669719 | 0.05466699367888568 | 0.040600258108709375 | 5 | 0 | 46.10 |
| DP2 | NoSplit | Nonlin | 0.5734766173894474 | 0.01582194536456134 | 0.0 | 1 | 0 | 39.68 |
| DP2 | NoSplit | Spectral | 0.5180845707551768 | -0.000924823609319203 | -0.0015021457280636197 | 1 | 0 | 55.36 |

DP4 improved utility in all four HD histories with splits. The remaining six were unchanged. Its Nonlin gain came entirely from seed 101. The pooled minimum stayed positive because Spectral gains occurred on other seeds. DP2 had a larger mean Dₚ, driven by a gain of 0.0791097268228067 on Nonlin seed 100. Removing that seed made the pooled contrast negative.

The fixed-action NoCross intervention uses seed 100 and 46 calls. Pair spreads of 11 and 15 change the target sum of squares at fixed means and event bits. The check compares actions, forecasts, other sites’ probabilities, losses and adaptive odds exactly. NoSplit suppresses split nomination while retaining fitted slopes.

| Arm | Changed target sums | Reports compared | Zero NoSplit splits | All slopes fitted | HD histories with any split | Mean Dₚ when split | Mean Dₚ when unsplit |
| --- | --- | --- | --- | --- | --- | --- | --- |
| DP4 | [np.float64(244.0), np.float64(452.0)] | 15 | True | True | 4 | 0.0015358466173704954 | 0.0 |
| DP2 | [np.float64(244.0), np.float64(452.0)] | 15 | True | True | 4 | 0.018621402194052672 | 0.0 |

### DP4 by seed

Every Full and control history appears below. ΔU uses the same seed’s Full result as reference. Splits are listed in objective 1, objective 2 and constraint order.

| Seed | Pooled Dₓ | Dₓ omitting seed | Pooled Dₚ | Dₚ omitting seed |
| --- | --- | --- | --- | --- |
| 100 | 0.03566674360422985 | 0.028800806948118964 | 0.002160333189311303 | 0.00022784001135742193 |
| 101 | 0.03229256887256353 | 0.029644350631035543 | 0.00040575398382713956 | 0.0006664848127284628 |
| 102 | 0.002007115044887592 | 0.03721571408795453 | 0.0 | 0.0007679233086852477 |
| 103 | 0.051294183832839096 | 0.02489394689096665 | 0.0005049631209256278 | 0.0006416825284538408 |
| 104 | 0.02960936004218564 | 0.030315152838630018 | 6.429406769203894e-07 | 0.0007677625735160176 |


| Cell | Mode | Seed | U | ΔU | HV or HVr | Archive | CVR | Pos | Dual | Size | Splits | Pairs | Sites | Repeat calls | Cross | s |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Microgrid | Full | 100 | 0.01372902313323987 | – | 0.020524889584193625 | – | 0.5 | 1 | – | 2 | 0/0/0 | 246 | 320 | 347 | 223 | 20.572 |
| Microgrid | Full | 101 | 0.01289313140319933 | – | 0.019275231447782995 | – | 0.0 | 1 | – | 1 | 0/0/0 | 243 | 258 | 415 | 220 | 45.873 |
| Microgrid | Full | 102 | 0.004604539159045641 | – | 0.006883786042773227 | – | 0.0 | 1 | – | 1 | 0/0/0 | 238 | 241 | 457 | 215 | 40.196 |
| Microgrid | Full | 103 | 0.0072085046208532275 | – | 0.010776714408175582 | – | 0.0 | 1 | – | 1 | 0/0/0 | 241 | 319 | 341 | 218 | 45.396 |
| Microgrid | Full | 104 | 0.012163509405082831 | – | 0.01818444656059883 | – | 0.5 | 1 | – | 2 | 0/0/1 | 242 | 279 | 403 | 219 | 43.665 |
| Microgrid | NoCross | 100 | -0.028938912001736185 | 0.042667935134976055 | 0.0 | – | 1.0 | 0 | – | 1 | 0/0/0 | 269 | 225 | 510 | 0 | 44.493 |
| Microgrid | NoCross | 101 | -0.03871289804486327 | 0.0516060294480626 | 0.0 | – | 1.0 | 0 | – | 1 | 0/0/0 | 262 | 226 | 514 | 0 | 44.882 |
| Microgrid | NoCross | 102 | 0.013084085046453836 | -0.008479545887408195 | 0.01956070714444847 | – | 0.0 | 1 | – | 1 | 0/0/0 | 246 | 262 | 468 | 0 | 52.938 |
| Microgrid | NoCross | 103 | -0.01646513805336924 | 0.023673642674222468 | 0.0 | – | 1.0 | 0 | – | 1 | 0/0/0 | 298 | 227 | 476 | 0 | 42.132 |
| Microgrid | NoCross | 104 | -0.015177528179227415 | 0.027341037584310245 | 0.0 | – | 1.0 | 0 | – | 1 | 0/0/0 | 253 | 284 | 423 | 0 | 51.893 |
| RZDT2 | Full | 100 | 0.5269472222222222 | – | 0.9734316646363428 | 0.981512592968135 | 0.0 | 1 | True | 10 | 0/0/0 | 97 | 91 | 159 | 85 | 6.234 |
| RZDT2 | Full | 101 | 0.5126816603044422 | – | 0.9470788363093697 | 0.952460302338119 | 0.0 | 1 | True | 12 | 0/0/0 | 92 | 88 | 161 | 80 | 6.312 |
| RZDT2 | Full | 102 | 0.490675 | – | 0.9064258466553023 | 0.9868677217508748 | 0.0 | 1 | True | 10 | 0/0/0 | 100 | 95 | 143 | 88 | 6.697 |
| RZDT2 | Full | 103 | 0.5335266785553148 | – | 0.9928612186248936 | 0.9954032921008258 | 0.10526315789473684 | 1 | True | 19 | 0/0/0 | 95 | 94 | 158 | 83 | 7.633 |
| RZDT2 | Full | 104 | 0.5343182464338634 | – | 0.9870481864924665 | 0.9916645542404349 | 0.0 | 1 | True | 15 | 0/0/1 | 95 | 100 | 144 | 83 | 6.535 |
| Nonlin | Full | 100 | 0.610840779107662 | – | 0.9807737033766942 | 0.9829357506127183 | 0.0 | 1 | – | 34 | 0/0/0 | 99 | 286 | 162 | 82 | 43.887 |
| Nonlin | Full | 101 | 0.6164141486663779 | – | 0.9897223762376882 | 0.9928966668940283 | 0.0 | 1 | – | 19 | 0/0/1 | 91 | 306 | 136 | 74 | 43.277 |
| Nonlin | Full | 102 | 0.5717748727724132 | – | 0.9461343424648887 | 0.9957438283779099 | 0.05882352941176472 | 1 | – | 17 | 0/0/0 | 87 | 286 | 156 | 70 | 37.745 |
| Nonlin | Full | 103 | 0.5947559039070889 | – | 0.9575174529799697 | 0.9592761765700131 | 0.050000000000000044 | 1 | – | 20 | 0/0/0 | 90 | 305 | 136 | 73 | 39.073 |
| Nonlin | Full | 104 | 0.5939771048498264 | – | 0.9536971740746446 | 0.9646292799530639 | 0.0 | 1 | – | 16 | 0/0/0 | 83 | 308 | 138 | 66 | 44.820 |
| Nonlin | NoCross | 100 | 0.5532839027097034 | 0.05755687639795859 | 0.9472602897516659 | 0.9877291737306582 | 0.2272727272727273 | 1 | – | 22 | 0/0/0 | 100 | 300 | 162 | 0 | 43.002 |
| Nonlin | NoCross | 101 | 0.5876326728470196 | 0.028781475819358304 | 0.9461387551895675 | 0.9961264126829219 | 0.05882352941176472 | 1 | – | 17 | 0/0/0 | 73 | 352 | 106 | 0 | 45.125 |
| Nonlin | NoCross | 102 | 0.5713370081775575 | 0.00043786459485573026 | 0.9347264249360784 | 0.9771556888919402 | 0.0714285714285714 | 1 | – | 14 | 0/0/0 | 121 | 273 | 160 | 0 | 25.770 |
| Nonlin | NoCross | 103 | 0.5963267705088031 | -0.001570866601714238 | 0.9625226526790278 | 0.9668923464018564 | 0.04347826086956519 | 1 | – | 23 | 0/0/0 | 87 | 320 | 140 | 0 | 42.138 |
| Nonlin | NoCross | 104 | 0.5819010108406066 | 0.012076094009219718 | 0.9343076443496493 | 0.972662527565296 | 0.1428571428571429 | 1 | – | 21 | 0/0/0 | 82 | 318 | 142 | 0 | 42.531 |
| Nonlin | NoSplit | 100 | 0.610840779107662 | 0.0 | 0.9807737033766942 | 0.9829357506127183 | 0.0 | 1 | – | 34 | 0/0/0 | 99 | 286 | 162 | 82 | 38.628 |
| Nonlin | NoSplit | 101 | 0.6156026406987236 | 0.0008115079676542791 | 0.988419408750942 | 0.9922814333816472 | 0.0 | 1 | – | 27 | 0/0/0 | 86 | 315 | 124 | 69 | 37.754 |
| Nonlin | NoSplit | 102 | 0.5717748727724132 | 0.0 | 0.9461343424648887 | 0.9957438283779099 | 0.05882352941176472 | 1 | – | 17 | 0/0/0 | 87 | 286 | 156 | 70 | 32.173 |
| Nonlin | NoSplit | 103 | 0.5947559039070889 | 0.0 | 0.9575174529799697 | 0.9592761765700131 | 0.050000000000000044 | 1 | – | 20 | 0/0/0 | 90 | 305 | 136 | 73 | 32.740 |
| Nonlin | NoSplit | 104 | 0.5939771048498264 | 0.0 | 0.9536971740746446 | 0.9646292799530639 | 0.0 | 1 | – | 16 | 0/0/0 | 83 | 308 | 138 | 66 | 38.010 |
| Spectral | Full | 100 | 0.5236522326866289 | – | 0.9660249175977706 | 0.9707016621972864 | 0.0 | 1 | – | 79 | 0/0/1 | 96 | 317 | 112 | 79 | 54.517 |
| Spectral | Full | 101 | 0.5202264696441821 | – | 0.9597494446666014 | 0.965741940887095 | 0.0117647058823529 | 1 | – | 85 | 0/0/0 | 52 | 386 | 67 | 35 | 68.309 |
| Spectral | Full | 102 | 0.5144972174571403 | – | 0.9491358979762964 | 0.9653833309245675 | 0.0 | 1 | – | 38 | 0/0/0 | 116 | 255 | 178 | 99 | 35.346 |
| Spectral | Full | 103 | 0.5198533792910738 | – | 0.9590168561223541 | 0.9665745173904091 | 0.0 | 1 | – | 59 | 0/0/1 | 71 | 343 | 104 | 54 | 51.934 |
| Spectral | Full | 104 | 0.5199416058291941 | – | 0.9591796149704931 | 0.9654271149718321 | 0.0 | 1 | – | 75 | 0/1/1 | 91 | 321 | 106 | 74 | 48.137 |
| Spectral | NoCross | 100 | 0.516876813406874 | 0.006775419279754891 | 0.9535257369529467 | 0.9624382279511299 | 0.0357142857142857 | 1 | – | 28 | 0/0/0 | 197 | 136 | 309 | 0 | 21.855 |
| Spectral | NoCross | 101 | 0.5037362682939124 | 0.016490201350269684 | 0.9392645946705315 | 0.9624889136318256 | 0.040000000000000036 | 1 | – | 25 | 0/0/0 | 126 | 294 | 127 | 0 | 37.623 |
| Spectral | NoCross | 102 | 0.500434191029925 | 0.014063026427215242 | 0.9310477382584014 | 0.9551684218860327 | 0.09677419354838712 | 1 | – | 31 | 0/0/0 | 168 | 219 | 186 | 0 | 31.857 |
| Spectral | NoCross | 103 | 0.38807360386506473 | 0.13177977542600905 | 0.9048434830186257 | 0.9525060537712575 | 0.2777777777777778 | 1 | – | 18 | 0/0/0 | 140 | 232 | 206 | 0 | 33.768 |
| Spectral | NoCross | 104 | 0.47053065729616717 | 0.049410948533026966 | 0.922371815563382 | 0.9531871866942231 | 0.045454545454545414 | 1 | – | 44 | 0/0/0 | 106 | 295 | 150 | 0 | 44.762 |
| Spectral | NoSplit | 100 | 0.5193315663080063 | 0.004320666378622606 | 0.9586342128256378 | 0.969027907751926 | 0.021739130434782594 | 1 | – | 46 | 0/0/0 | 99 | 299 | 133 | 82 | 48.532 |
| Spectral | NoSplit | 101 | 0.5202264696441821 | 0.0 | 0.9597494446666014 | 0.965741940887095 | 0.0117647058823529 | 1 | – | 85 | 0/0/0 | 52 | 386 | 67 | 35 | 63.986 |
| Spectral | NoSplit | 102 | 0.5144972174571403 | 0.0 | 0.9491358979762964 | 0.9653833309245675 | 0.0 | 1 | – | 38 | 0/0/0 | 116 | 255 | 178 | 99 | 34.354 |
| Spectral | NoSplit | 103 | 0.5188434530492225 | 0.0010099262418512556 | 0.9571537610113896 | 0.9674347433348235 | 0.0 | 1 | – | 50 | 0/0/0 | 90 | 315 | 120 | 73 | 45.028 |
| Spectral | NoSplit | 104 | 0.5199403199478403 | 1.2858813538407787e-06 | 0.9591772427979877 | 0.9666040246070422 | 0.0 | 1 | – | 68 | 0/0/0 | 93 | 321 | 104 | 76 | 43.858 |
| Null | Full | 100 | 0.530734824440815 | – | 0.9603203565071432 | 0.9860454504561983 | 0.0 | 1 | – | 13 | 0/0/0 | 211 | 340 | 346 | 188 | 52.929 |
| Null | Full | 101 | 0.5245392795488706 | – | 0.9491100352593212 | 0.9741309150198902 | 0.0 | 1 | – | 22 | 0/0/0 | 207 | 349 | 333 | 184 | 64.985 |
| Null | Full | 102 | 0.5257088245939161 | – | 0.9512262293790354 | 0.9812071745919442 | 0.0 | 1 | – | 16 | 0/0/0 | 202 | 351 | 347 | 179 | 62.089 |
| Null | Full | 103 | 0.5314012745756478 | – | 0.9615262423876318 | 0.9832147049453656 | 0.0 | 1 | – | 11 | 0/0/0 | 208 | 315 | 376 | 185 | 51.956 |
| Null | Full | 104 | 0.5269503415778221 | – | 0.953472650713551 | 0.9804512783295041 | 0.0 | 1 | – | 15 | 0/0/0 | 209 | 338 | 346 | 186 | 56.195 |
| ED | Full | 100 | 0.08759029480622726 | – | 0.21910502340713814 | – | 0.1428571428571429 | 1 | – | 7 | 0/1/0 | 81 | 123 | 126 | 69 | 9.771 |
| ED | Full | 101 | 0.12003344331104238 | – | 0.5179284834152004 | – | 0.25 | 1 | – | 4 | 0/1/0 | 73 | 137 | 118 | 61 | 9.106 |
| ED | Full | 102 | -0.4509111421479166 | – | 0.0 | – | 1.0 | 0 | – | 1 | 0/1/0 | 87 | 123 | 114 | 75 | 9.627 |
| ED | Full | 103 | 0.2896279416749876 | – | 0.673384964394346 | – | 0.0 | 1 | – | 2 | 0/0/0 | 78 | 128 | 111 | 66 | 9.773 |
| ED | Full | 104 | 0.1953794501033973 | – | 0.45425722149039877 | – | 0.0 | 1 | – | 7 | 0/0/0 | 78 | 139 | 104 | 66 | 8.127 |

## Interpretation and limits

The DP quantity A is the value of access with the marginal held fixed. I is the expected additional value of revealing one label with reoptimization. Cellwise revelation instead uses the selected report and its backup. On an empty unit report with one unpaid p = 0.9, A = 0.6 and I = 0.3, while the cell score is 0.9. Cell access can also differ from A under the strict antichain restriction. There is no cutoff-induced dead zone below 0.75. Information can still vanish when revealing a site cannot improve an already certain report. The DP is exact conditional on each Gaussian draw. The reported KG means are Monte Carlo estimates.

Copy invariance holds for repeated records of one design. The slate generator already deduplicates integer designs. Synthetic copies share that identity before DP selection and divide its mass equally afterwards. Treating the copies as distinct labels changes the backup. For a paid p = 0.9 on a unit rectangle, the literal row rule increases total mass from 0.30 to 0.36 with five copies. Distinct tied designs retain separate labels.

Coordinates are clipped only above at the reference point. 27,549 plans had negative coordinates. The observed maximum of V + ΣĨ was 7.1643979280766965 with 5 violations of the unit bound beyond 1e−12. All five arose under DP1, four in Microgrid (100 twice, 103 and 104) and one in ED (100). The general bound on ΣĨ is rectangle union area minus V, which held on every plan. The development seeds were used for selection and evaluation. Later histories change with each decision. DP4 also changes the frequency of Gaussian draws on the proposal stream, so its performance reflects the complete allocation policy.

## Reproduction

Run `python -B run_exp_dp.py` from this folder. A new run starts when the JSON is absent. With the JSON present, completed identities are reused. The harness uses five local processes and one numerical thread each. The fixed-state and commitment audit took 25.50 s. The remaining screen and follow-up pools took 480.65 and 715.13 s. All 150 scored trajectories (79,000 budgeted calls) used seeds 100–104. Terminal engineering evaluation used 1,000 common out-of-sample draws per reported design. The harness reuses Round 24’s B and C evaluators and fork capture. Core counts include all five modules after removing extra blank lines in the three in-memory replacements. `git diff --stat s_hetmoo_2026/` returned empty output.

| Arm | Runner | Acquisition | Variance | Mean | Init | Total |
| --- | --- | --- | --- | --- | --- | --- |
| DP1 | 186 | 238 | 340 | 291 | 5 | 1060 |
| DP2 | 186 | 253 | 340 | 291 | 5 | 1075 |
| DP3 | 186 | 255 | 340 | 291 | 5 | 1077 |
| DP4 | 186 | 277 | 340 | 291 | 5 | 1099 |
