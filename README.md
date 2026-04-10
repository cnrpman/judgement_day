# LLM Labor Displacement & Provider Revenue Analysis

Standalone Python models and rendered charts for exploring LLM provider revenue trajectories, labor displacement dynamics, and take-rate mechanics. The repo preserves the modeling path from early penetration-based estimates to the final observables-only revenue model.

## Repository Layout

### Core outputs

| File | Role |
|------|------|
| `honest_model.py` | Final observables-only model: `Revenue = Price x Volume + Subscription` |
| `honest_model.png` | Rendered output from the final model |
| `peak_revenue_explicit.py` | Explicit peak-revenue decomposition that intentionally reintroduces non-observable assumptions |
| `peak_revenue_explicit.png` | Rendered output for the explicit decomposition model |
| `llm_labor_displacement_analysis.md` | Long-form writeup of the argument, assumptions, and conclusions |

### Iterative model history

| File | Purpose | Status |
|------|---------|--------|
| `penetration_model.py` | 20-category logistic S-curve penetration model | v1, uncalibrated |
| `economic_impact.py` | Macro impact: redistribution, GDP, inequality | v1, built on the original penetration model |
| `reliability_premium.py` | First reliability-premium framing | legacy exploratory pass |
| `reliability_premium_v2.py` | Refined 4-scenario reliability premium analysis | theoretical scenario layer |
| `calibrated_model.py` | First calibration pass against real provider revenue anchors | legacy calibration pass |
| `calibrated_v2.py` | Calibration with curve fitting | legacy calibration pass |
| `calibrated_v3.py` | Smoothed calibrated scenarios | legacy calibration pass |
| `calibrated_final.py` | Revenue scenarios calibrated to real data, still using a synthetic displacement denominator | v2, superseded |
| `takerate_calibrated.py` | Take-rate calibration with real token pricing | v3, key transitional model |
| `bottomup_displacement.py` | Bottom-up displacement estimate from Challenger/BLS job data | v3.5, honest but data-limited |

### Generated charts

The `*.png` files are checked into the repository intentionally so the results are browsable directly on GitHub. Each script writes its output PNG beside itself in the repo root.

## Quick Start

```bash
cd /path/to/llm_analysis
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python3 honest_model.py
python3 peak_revenue_explicit.py
```

Dependencies are listed in `requirements.txt`. `scipy` is only needed for some archived calibration scripts, but keeping it in the shared environment makes all historical models runnable.

## Recommended Entry Points

```bash
python3 honest_model.py            # Final model (recommended)
python3 peak_revenue_explicit.py   # Explicit decomposition variant
python3 takerate_calibrated.py     # Take-rate analysis
python3 bottomup_displacement.py   # Bottom-up displacement
python3 calibrated_final.py        # Growth-rate calibrated scenarios
python3 penetration_model.py       # Original penetration model
python3 economic_impact.py         # Macro impact
python3 reliability_premium_v2.py  # Reliability premium
```

## Evolution of the Model

1. **v1**: Naive model assumed take rate declines 22% per year monotonically, producing an inverted-U revenue curve peaking near $118B in 2028.
2. **v2**: Added a reliability premium, lifting the peak to roughly $200-600B and pushing it later.
3. **v3**: Calibrated against real provider revenue and pricing data, revealing that take rate was rising, but still relied on a fabricated displacement denominator.
4. **v3.5**: Tried to replace that denominator with bottom-up job-displacement data, then hit data quality limits in Challenger/BLS-style signals.
5. **v4**: Dropped unobservable displacement denominators entirely. The final model uses only observables: pricing, implied token volume, and subscription revenue.

## Final Model Results (`honest_model.py`)

| Scenario | Peak Revenue | Peak Year | 2035 Revenue |
|----------|-------------|-----------|--------------|
| Bear (price war + saturation) | $90B | 2028 | $64B |
| Base (tiered pricing + steady growth) | $133B | 2031 | $101B |
| Bull (premium + agent explosion) | $312B | 2034 | $307B |

## Notes

- No external dataset files are required; assumptions and anchors live directly in the scripts.
- The repository stays flat on purpose so each script and its exported chart remain paired by filename.
- If you rerun a script, it will overwrite the corresponding PNG in place.
