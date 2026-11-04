"""Refit sources/decay.csv independently of sources/log.md. Standard library only.

brief.md "원문 확인" quotes what this prints, and deck.py imports load() and loglin() so that the
values on the slides are the values computed here. Run from the talk folder:

    build/py build/fit_decay.py

Two weightings, because log.md does not say which one its fit used:
  loglin()  straight line through ln A: equal weight on relative error, so late peaks count fully
  nl()      A0 exp(-t/tau) in cm: equal weight on absolute error, so late peaks count for almost nothing
"""
import csv
import math
import os

CSV = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sources", "decay.csv")
F_HZ = 0.50            # log.md line 5
LOG_A0, LOG_TAU, LOG_DTAU = 10.0, 12.5, 0.4   # log.md line 6
CUT_S = 40.0           # log.md line 8: "the vane bends after about 40 s"


def load(path=CSV):
    """(t, a): peak times in s and amplitudes in cm, in file order."""
    with open(path, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    return [float(r["t_s"]) for r in rows], [float(r["amplitude_cm"]) for r in rows]


def loglin(t, a):
    """Least-squares line through ln A. dtau is the formal 1-sigma error from the scatter."""
    n = len(t)
    y = [math.log(v) for v in a]
    mx = sum(t) / n
    my = sum(y) / n
    sxx = sum((x - mx) ** 2 for x in t)
    b = sum((x - mx) * (v - my) for x, v in zip(t, y)) / sxx
    c = my - b * mx
    res = [v - (c + b * x) for x, v in zip(t, y)]
    s2 = sum(r * r for r in res) / (n - 2)
    return {"n": n, "A0": math.exp(c), "tau": -1 / b, "dtau": math.sqrt(s2 / sxx) / b ** 2,
            "rms_ln": math.sqrt(s2), "res": res}


def nl(t, a, A0=10.0, tau=12.5):
    """Gauss-Newton fit of A0 exp(-t/tau) in cm."""
    for _ in range(200):
        s00 = s01 = s11 = r0 = r1 = 0.0
        for x, v in zip(t, a):
            e = math.exp(-x / tau)
            j0, j1, r = e, A0 * e * x / tau ** 2, v - A0 * e
            s00 += j0 * j0
            s01 += j0 * j1
            s11 += j1 * j1
            r0 += j0 * r
            r1 += j1 * r
        det = s00 * s11 - s01 * s01
        d0, d1 = (s11 * r0 - s01 * r1) / det, (s00 * r1 - s01 * r0) / det
        A0 += d0
        tau += d1
        if abs(d0) + abs(d1) < 1e-12:
            break
    n = len(t)
    s2 = sum((v - A0 * math.exp(-x / tau)) ** 2 for x, v in zip(t, a)) / (n - 2)
    return {"n": n, "A0": A0, "dA0": math.sqrt(s2 * s11 / det), "tau": tau,
            "dtau": math.sqrt(s2 * s00 / det), "rms_cm": math.sqrt(s2)}


def split(t, a, lo, hi):
    keep = [(x, v) for x, v in zip(t, a) if lo <= x <= hi]
    return [k[0] for k in keep], [k[1] for k in keep]


def main():
    t, a = load()
    print(f"{len(t)} peaks, t {t[0]:g}-{t[-1]:g} s, steps {sorted({round(t[i + 1] - t[i], 6) for i in range(len(t) - 1)})},"
          f" A {a[0]} -> {a[-1]} cm, ratio {a[0] / a[-1]:.1f}")

    print("\nstraight line through ln A")
    for lo, hi, name in [(0, 60, "all 31"), (0, CUT_S, "t <= 40"), (0, 38, "t < 40"),
                         (CUT_S + 1, 60, "t > 40"), (CUT_S, 60, "t >= 40")]:
        r = loglin(*split(t, a, lo, hi))
        print(f"  {name:8s} n={r['n']:2d}  A0={r['A0']:.3f}  tau={r['tau']:.3f} +- {r['dtau']:.3f}"
              f"  rms(ln)={r['rms_ln']:.4f}  Q={math.pi * F_HZ * r['tau']:.2f}")

    print("\nA0 exp(-t/tau) in cm")
    for lo, hi, name in [(0, 60, "all 31"), (0, CUT_S, "t <= 40"), (0, 38, "t < 40")]:
        r = nl(*split(t, a, lo, hi))
        print(f"  {name:8s} n={r['n']:2d}  A0={r['A0']:.3f} +- {r['dA0']:.3f}  tau={r['tau']:.3f} +- {r['dtau']:.3f}"
              f"  rms={r['rms_cm']:.4f} cm  Q={math.pi * F_HZ * r['tau']:.2f}")

    print("\nscatter about one exponential")
    lres = [math.log(v / (LOG_A0 * math.exp(-x / LOG_TAU))) for x, v in zip(t, a)]
    worst = max(lres, key=abs)
    print(f"  log.md values (A0 10.0, tau 12.5): largest |ln(A/fit)| {abs(worst):.4f}"
          f" = {100 * (math.exp(abs(worst)) - 1):.1f} %")
    r = loglin(t, a)
    worst = max(r["res"], key=abs)
    print(f"  refit of all 31:                   largest |ln(A/fit)| {abs(worst):.4f}"
          f" = {100 * (math.exp(abs(worst)) - 1):.1f} %")

    print("\nlate peaks against the fit to the first 21, extended to 60 s")
    e = loglin(*split(t, a, 0, CUT_S))
    late = [(x, math.log(v) - (math.log(e["A0"]) - x / e["tau"])) for x, v in zip(t, a) if x > CUT_S]
    mean = sum(r for _, r in late) / len(late)
    sd = math.sqrt(sum((r - mean) ** 2 for _, r in late) / (len(late) - 1))
    se = sd / math.sqrt(len(late))
    te = split(t, a, 0, CUT_S)[0]
    xm = sum(te) / len(te)
    xl = sum(x for x, _ in late) / len(late)
    line = e["rms_ln"] * math.sqrt(1 / len(te) + (xl - xm) ** 2 / sum((x - xm) ** 2 for x in te))
    both = math.hypot(se, line)
    print(f"  mean ln(A/extrapolation) {mean:+.4f} = {100 * (math.exp(mean) - 1):+.1f} %, sd {sd:.4f},"
          f" standard error {se:.4f}, n={len(late)}; at 60 s the line gives"
          f" {e['A0'] * math.exp(-60 / e['tau']):.3f} cm, data {a[-1]} cm")
    print(f"  error of the extended line at t = {xl:g} s: {line:.4f}; with the peaks' own error {both:.4f},"
          f" so the offset is {abs(mean) / both:.1f} sigma")
    l = loglin(*split(t, a, CUT_S + 1, 60))
    d, s = l["tau"] - e["tau"], math.hypot(l["dtau"], e["dtau"])
    print(f"  tau(last 10) - tau(first 21) = {d:+.3f} +- {s:.3f} s ({abs(d) / s:.2f} sigma)")

    print("\nchecks on log.md")
    print(f"  Q = pi f tau = {math.pi * F_HZ * LOG_TAU:.3f}; +- {math.pi * F_HZ * LOG_DTAU:.2f} from tau alone")
    print(f"  ratio per period exp(-2/tau) = {math.exp(-2 / LOG_TAU):.3f}")
    print(f"  T = 2 pi sqrt(L/g), L = 1.0 m, g = 9.81: {2 * math.pi * math.sqrt(1 / 9.81):.3f} s;"
          f" release angle asin(0.10) = {math.degrees(math.asin(0.10)):.1f} deg")
    loc = [-(t[i + 1] - t[i]) / math.log(a[i + 1] / a[i]) for i in range(len(t) - 1)]
    m = sum(loc) / len(loc)
    sd = math.sqrt(sum((x - m) ** 2 for x in loc) / (len(loc) - 1))
    print(f"  tau from each neighbouring pair: mean {m:.2f}, sd {sd:.2f}, standard error {sd / math.sqrt(len(loc)):.2f} s,"
          f" n={len(loc)}")


if __name__ == "__main__":
    main()
