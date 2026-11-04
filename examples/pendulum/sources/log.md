# Pendulum damping run, 2026-11-05 (synthetic test data for the talk-kit smoke test)

- Setup: steel bob 200 g on a 1.0 m string, released at 10 cm amplitude, swinging in air with a paper vane for drag.
- Camera at 60 fps; amplitude read at each turning point (decay.csv: time of the peak in s, amplitude in cm).
- Frequency: f = 0.50 Hz (period 2.0 s), constant within 0.5 % over the run.
- Exponential fit A(t) = A0 exp(-t/tau) to all 31 peaks: A0 = 10.0 cm, tau = 12.5 +- 0.4 s.
- Quality factor Q = pi f tau = 19.6 (presenter's calculation from the fit).
- Problem: the vane bends after about 40 s, so late peaks may be biased. Next: stiffer vane, repeat 3 runs.
