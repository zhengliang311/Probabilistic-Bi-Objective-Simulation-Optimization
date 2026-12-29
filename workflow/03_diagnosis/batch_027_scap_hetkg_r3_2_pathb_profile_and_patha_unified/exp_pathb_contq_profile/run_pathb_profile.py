"""Round 27 B. Run locally with python -B run_pathb_profile.py."""
import round27 as R
from round27 import P, B_RESULTS, B_REPORT, B_SHA

WORK = R.controls_panel(P.ARM)


def run_one(task, unit):
    assert task in WORK
    r = P.configure(P.ARM, task[2] == "NoSplit")
    return R.measured(task, unit, r, B_SHA, {})


def main():
    meta = R.metadata(P.ARM, P.sources_contq, B_SHA)
    original, prior, ref = R.references()
    assert WORK == P.PART3 and len(set(WORK)) == 45
    print("Windows environment matched. Reusing 10 Full records, 45 incremental histories.", flush=True)
    data = R.resume(B_RESULTS, meta, WORK)
    if "reference_hv" not in data:
        data.update(reference_hv=R.reference_hv((2, 3, 4)), non_releasing=True,
                    prior_file=P.RESULTS.relative_to(R.ROOT).as_posix(), reused_rows=10,
                    platform_matched=True, part2_passed=False, part3_executed=False)
        R.save(B_RESULTS, data)
    R.execute(B_RESULTS, data, WORK, run_one)
    assert R.identities(data["runs"]) == set(WORK) and P.RESULTS.read_bytes() == original
    data["runs"].sort(key=R.C.identity)
    from profile_report import finish_b
    text = finish_b(data, prior, ref)
    B_REPORT.write_text(text, encoding="utf8")
    data["complete"] = True
    R.save(B_RESULTS, data)
    print("Protocol B complete. Descriptive only.", flush=True)


if __name__ == "__main__":
    main()
