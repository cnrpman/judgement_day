# LLM Labor Displacement: Economic Impact Analysis

## 1. Take Rate Model: LLM Provider Revenue per $1k Human Labor Displaced

### Core Finding
When LLM agents displace $1k of human labor, LLM providers currently capture ~$30-100 in revenue (3-10% "take rate"), with a median estimate around $50/$1k.

### Take Rate Decomposition
```
take_rate = (price_per_token × tokens_per_task) / (human_wage × hours_per_task)
```

Take rate decline (~22%/yr observed) decomposes into:
- Hardware deflation: ~10%/yr (GPU improvements, custom chips) — structural, unavoidable
- Algorithmic deflation: ~6%/yr (distillation, better agents, longer context) — structural
- Competitive pricing: ~6%/yr (open source pressure, cloud subsidies, price wars) — market-driven

~70% of the decline is structural (hardware + algorithm), meaning even a monopolist would see falling take rates.

## 2. Penetration Model: 20 Job Categories, 437M Workers, $23T Labor Value

### Category Parameters

| Category | Workforce (M) | Avg Comp ($k) | Labor Value ($B) | L_max | t0 (midpoint) |
|----------|---------------|---------------|-----------------|-------|---------------|
| Content/Copy Writing | 15 | 35 | 525 | 72% | 2025.5 |
| Translation/Localization | 5 | 35 | 175 | 80% | 2025.0 |
| Customer Support | 25 | 28 | 700 | 65% | 2026.0 |
| Data Entry/Processing | 18 | 22 | 396 | 75% | 2025.5 |
| Software Engineering | 30 | 72 | 2,160 | 55% | 2026.5 |
| Data Analysis/BI | 12 | 55 | 660 | 50% | 2027.0 |
| Marketing/Advertising | 22 | 45 | 990 | 45% | 2027.0 |
| Graphic/UI Design | 12 | 45 | 540 | 40% | 2027.5 |
| Admin/Office Support | 55 | 30 | 1,650 | 50% | 2027.5 |
| Accounting/Bookkeeping | 22 | 38 | 836 | 45% | 2027.5 |
| Legal Professionals | 12 | 75 | 900 | 35% | 2028.5 |
| Financial Analysis | 15 | 80 | 1,200 | 40% | 2028.0 |
| HR/Recruiting | 18 | 42 | 756 | 40% | 2028.0 |
| Healthcare Admin | 22 | 35 | 770 | 35% | 2028.5 |
| Management/Executive | 35 | 95 | 3,325 | 20% | 2029.0 |
| Clinical Medicine | 32 | 110 | 3,520 | 15% | 2030.0 |
| Education/Teaching | 45 | 38 | 1,710 | 25% | 2029.5 |
| Research Scientists | 12 | 62 | 744 | 30% | 2029.0 |
| Regulatory/Compliance | 10 | 55 | 550 | 30% | 2029.0 |
| Skilled Trades Mgmt | 20 | 40 | 800 | 15% | 2030.0 |

Each category modeled as logistic S-curve: P(t) = L / (1 + exp(-k × (t - t0)))

### Penetration Trajectory (Labor-Value Weighted)

| Year | Agg Penetration | Displaced Value | Take Rate | Provider Revenue |
|------|----------------|----------------|-----------|-----------------|
| 2024 | 5.5% | $1.27T | 6.0% | $76B |
| 2025 | 8.6% | $1.96T | 4.8% | $94B |
| 2026 | 12.5% | $2.85T | 3.9% | $110B |
| 2027 | 16.6% | $3.80T | 3.1% | $118B |
| 2028 | 20.7% | $4.73T | 2.5% | $118B |
| 2030 | 27.0% | $6.19T | 1.6% | $99B |
| 2035 | 33.9% | $7.76T | 0.8% | $62B |

Provider revenue follows an inverted-U, peaking at ~$118B in 2027-2028 in the naive model (cost deflation outpaces penetration growth).

### Four Adoption Tiers
1. **2024-2025 detonation**: Translation, content, data entry (already 50-60%)
2. **2026-2027 mainforce**: Software engineering, customer support, data analysis, marketing
3. **2028-2029 diffusion**: Legal, financial, HR, accounting
4. **2030+ penetration**: Healthcare, education, research, management

Long-run weighted penetration converges to ~34% (high-value roles like management/medicine have low L_max but large labor value share, dragging down the weighted average).

## 3. Reliability Premium: The Missing Variable

### Key Insight
The naive model ignores that improving reliability (lower hallucination, higher agent completion rate) creates a "willingness-to-pay" premium that partially offsets cost deflation.

### Two Channels
1. **Reduced supervision cost**: Error rate 15% → 40% human review overhead; Error rate 2% → near zero
2. **Task tier unlocking** (dominant effect): Each reliability threshold unlocks exponentially higher-value tasks
   - 50% reliability → brainstorming ($30/task)
   - 90% reliability → autonomous coding ($200/task)
   - 98% reliability → legal/financial analysis ($800/task)

### Scenario Comparison at 2028

| Scenario | Effective Reliability | Take Rate | Provider Revenue |
|----------|----------------------|-----------|-----------------|
| Stalled (~90% ceiling) | 52% | 1.9% | $56B |
| Baseline | 75% | 4.1% | $184B |
| Accelerated | 87% | 6.4% | $407B |
| Breakthrough (near-human by 2028) | 96% | 7.2% | $598B |

### Implications
- Reliability premium can **temporarily reverse** take rate decline during the 2026-2030 window (when crossing 90%→95% threshold)
- But premium has a ceiling — past 98-99%, marginal gains are minimal while cost deflation is unbounded
- All scenarios converge to a floor take rate by 2035
- The **2026-2030 window** is the critical battleground: who reaches 95%+ reliability first captures maximum take rate premium
- This explains the massive R&D investment in reliability/safety — it's directly pricing power, not just ethics

### Corrected Provider Revenue (with reliability premium)
The naive model underestimates provider revenue by **2-3x** in the 2027-2030 window. Adjusted peak: $200-600B (vs naive $118B), occurring ~2028-2029.

## 4. Macroeconomic Impact

### Value Redistribution (2030 estimates)
$6.2T of displaced labor value redistributes to:

| Destination | Share | Amount | Meaning |
|------------|-------|--------|---------|
| Consumer surplus | 47% | $2.9T | Services become cheaper (deflationary but consumer-positive) |
| Corporate profit | 26% | $1.6T | Employers pocket savings (early winners) |
| Worker redeployment | 16% | $1.0T | Displaced workers find new productive roles |
| App/platform layer | 11% | $0.7T | Cursor, AI SaaS — real value capture layer |
| LLM provider revenue | 2% | $0.1T | Almost entirely eaten by deflation |
| Frictional loss | 2% | $0.1T | Unemployment transition, retraining costs |

### Labor Market
- 2026: ~14M jobs hard-displaced, ~13M new jobs created (near balance)
- 2030: ~48M displaced, ~32M created (net gap: 16M)
- 2035: ~74M displaced, ~39M created (net gap: 34M)
- The crisis is **skill mismatch**, not total job count — displaced translators can't become AI safety researchers

### GDP
- AI adds +0.5pp to global GDP growth in 2024, rising to +1.95pp by 2030
- Equivalent to global growth going from 2.8% to 4.7% — massive in aggregate
- But distributional effects are severely unequal

### Capital vs Labor
- Labor share of GDP drops an additional ~1.4pp by 2030 (on top of ongoing 40-year decline)
- ~$1.7T/yr shifts from labor to capital
- AI accelerates the capital-labor shift by 3-4x vs baseline trend

### Developing Economy Exposure
- India IT services ($250B): ~$55B at risk by 2028, ~$90B by 2030
- Philippines BPO ($38B): ~$10B by 2028
- These countries' development model (agriculture → manufacturing → services → knowledge economy) is disrupted at step 3

### Inequality
- Global Gini rises from 0.70 to ~0.72 before partial offset from cheaper services
- Key structural divides: AI-leading nations vs service-export nations; AI-complementary skills vs AI-substitutable skills; capital owners vs labor

## 5. Governance & Political Economy

### The Speed Problem
$6T labor value redistribution in 6 years has no historical precedent:
- Industrial Revolution: 80 years
- IT Revolution/Globalization: 30 years
- LLM displacement: 5-7 years

Institutional adaptation (retraining systems, tax base restructuring, social safety nets) operates on decade timescales. The mismatch is the core risk.

### The Tragedy of the Commons
Each company's AI adoption is individually rational, but collective outcome is an unmanaged $6T transition. Friction costs are socialized while productivity gains are privatized.

### Backlash Risk (Historical Parallel)
Unmanaged transition → populist politics → over-regulation. Precedent: globalization's backlash killed TPP, produced Brexit, Trump. Not because globalization was net-negative, but because losers' political voice eventually dominated.

### Engels Pause 2.0
Industrial Revolution's first 40 years (1790-1840): workers' real living standards declined despite GDP growth. All gains went to capital. Only reversed after institutional innovation (unions, minimum wage, compulsory education). Similar pattern possible with AI — but potentially faster to resolve IF managed.

### EA vs e/acc
- e/acc treats transition management as an externality ("government's problem"), but government response operates on decade timescales
- EA failed strategically: focused on x-risk (too distant) and alignment (too technical), neglected the most policy-tractable zone — distributional justice and transition management
- In practice, neither controls the outcome — capital logic (individual firm optimization) drives adoption speed, with no coordination mechanism for collective transition costs

### The Irony
Unmanaged acceleration risks triggering the very regulatory backlash that slows progress. India's BPO collapse would be a geopolitical event (nuclear power's middle class in freefall), not just an economic one.

## 6. Calibration & Methodology Evolution

### What went wrong in v1-v3
The original model assumed a declining take rate (22%/yr) based on token price deflation. Calibration against real April 2026 data revealed:
- Take rate is **rising** (revenue growing 136% vs displacement growing ~40-80%)
- But the displacement denominator is **unobservable** — BLS/Challenger data is unreliable (annual revisions, underreporting, most companies don't cite AI)
- The "augmentation" component (91% of displacement value) is essentially a guess from survey data (Fed: 5.4% hours saved)

### v4: Observable-only model (honest_model.py)
Final model abandons fake denominators. Revenue = Price × Volume + Subscription.
- **Price**: real API pricing data (frontier holds $10-25/Mtok, commodity crashes to $0.03)
- **Volume**: implied from token revenue / blended price (~11,500T tokens/yr in 2026)
- **Subscription**: consumer plans ($18B in 2026)

### Calibrated results

| Scenario | Assumption | Peak | 2030 | 2035 |
|----------|-----------|------|------|------|
| Bear | Price war -30%/yr, volume saturates early | $90B @2028 | $85B | $64B |
| Base | Tiered pricing -20%/yr, steady volume | $133B @2031 | $131B | $101B |
| Bull | Premium -10%/yr, agent-driven volume explosion | $312B @2034 | $218B | $307B |

OpenAI's own projection ($100B own revenue @2029 → $286B market) still sits far above the observable-only bull path at 2029 ($175B), implying a much steeper near-term ramp than this model.

## 7. Code Artifacts

All models live in this directory:
- **`honest_model.py`** — Final model, observables only (RECOMMENDED)
- `takerate_calibrated.py` — Take rate analysis with real token pricing
- `bottomup_displacement.py` — Bottom-up displacement from job data
- `calibrated_final.py` — Growth-rate calibrated scenarios
- `penetration_model.py` — 20-category logistic S-curve model
- `economic_impact.py` — Macro impact (redistribution, GDP, inequality)
- `reliability_premium_v2.py` — Reliability premium scenario analysis

See `README.md` for full file descriptions and run instructions.
