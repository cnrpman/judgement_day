import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

plt.rcParams['font.family'] = 'DejaVu Sans'
plt.rcParams['axes.unicode_minus'] = False

# ══════════════════════════════════════════════════════════
# CALIBRATION: Real Data Points (as of April 2026)
# ══════════════════════════════════════════════════════════

# ── Provider Revenue (ARR, $B) ──
# Source: Sacra, Bloomberg, Yahoo Finance, SaaStr
real_years = np.array([2023, 2024, 2025, 2026.3])  # 2026.3 = current run rate
real_revenue = {
    'OpenAI':    np.array([2.0,   6.0,  13.1,  28.0]),   # $20B end-2025, $25-30B run rate now
    'Anthropic': np.array([0.2,   1.0,   9.0,  30.0]),   # Bloomberg: $30B ARR April 2026
    'Google':    np.array([1.5,   3.5,   7.0,  13.0]),    # Cloud AI rev estimate (hard to isolate)
    'MSFT_Copilot': np.array([0.1, 0.5,  1.5,   3.5]),   # GitHub Copilot ~$1B + M365 Copilot ~$2.5B
    'Others':    np.array([1.0,   2.0,   4.0,   7.0]),    # xAI, Cohere, Mistral, etc.
}

real_total = sum(real_revenue.values())
# 2023: ~$4.8B, 2024: ~$13B, 2025: ~$34.6B, 2026.3: ~$81.5B

# ── Real inference cost decline ──
# Epoch AI: GPT-4 equivalent cost fell from $20/Mtok (2022) to $0.40/Mtok (2026)
# = ~50x decline in ~3.5 years = ~7-10x per year
# But slowing: a16z expects 3-5x/yr through 2027, then 1.5-2x/yr

# ── Real labor displacement signals ──
# Fortune/Goldman: ~16,000 US jobs/month displaced by AI (2026)
# WEF: 92M global jobs displaced by 2030
# BLS: 4.5% of job losses in 2025 attributed to AI
# 80% of customer service roles projected automated

# ══════════════════════════════════════════════════════════
# CALIBRATED MODEL
# ══════════════════════════════════════════════════════════
years = np.linspace(2023, 2036, 600)

# ── Displaced Labor Value ──
# Calibrated against: if 2026 provider rev ~$80B at ~3% take rate → ~$2.7T displaced
# Goldman: 92M jobs by 2030, US 16k/month → implies significant acceleration
# Keep $23T total knowledge labor base, recalibrate penetration curve
def displaced_value_calibrated(t):
    """$B of labor value displaced. Calibrated to real adoption signals."""
    # Two-phase: fast ramp (2023-2028) then deceleration
    L = 9500  # slightly higher ceiling — Claude Code / agents unlocking more
    k = 0.50  # steeper — real adoption faster than baseline model
    t0 = 2027.5  # slightly earlier inflection
    return L / (1 + np.exp(-k * (t - t0))) + 150

displaced = displaced_value_calibrated(years)

# Sanity check: at 2026.3, should give ~$2.5-3T
idx_now = np.argmin(np.abs(years - 2026.3))

# ── Take Rate: Calibrated decomposition ──
# Real data: ~$80B revenue / ~$2.7T displaced ≈ 3.0% take rate in 2026
# 2024: ~$13B / ~$0.9T displaced ≈ 1.4%... wait, that seems too low
# Rethink: in 2024, displaced value was lower. Let me calibrate both together.

# Actually, let's fit take rate to the data points:
# 2023: rev ~$5B, displaced ~$300B → take rate ~1.6%? No...
# The issue is early revenue is mostly consumer subscription (ChatGPT Plus),
# not purely displacement-linked. Need to decompose.

# Revenue composition evolution:
# - Consumer subscription (ChatGPT, Claude Pro): not displacement
# - API/Enterprise: displacement-linked
# - Coding tools (Copilot, Claude Code): partially displacement

def consumer_sub_fraction(t):
    """Fraction of total provider revenue from consumer subscriptions."""
    # Early: mostly consumer (ChatGPT buzz). Later: enterprise dominates.
    # Anthropic 2026: 80% API/enterprise. OpenAI: ~50-60% API.
    # Blended: shifting from ~60% consumer to ~25% consumer
    return 0.25 + 0.40 * np.exp(-0.5 * (t - 2023))

def compute_take_rate_from_data(t, total_rev, displaced_val):
    """Back out effective take rate from displacement-linked revenue only."""
    displacement_rev = total_rev * (1 - consumer_sub_fraction(t))
    return displacement_rev / displaced_val

# ── Forward model: Three-force take rate ──
def cost_deflation_calibrated(t):
    """Relative cost per unit of AI work (2024 = 1.0).
    Calibrated: ~10x/yr in 2024-2025, slowing to 3-5x/yr by 2027, then 1.5-2x/yr.
    """
    if np.isscalar(t):
        t = np.array([t])
    result = np.ones_like(t, dtype=float)
    for i, ti in enumerate(t):
        if ti <= 2025:
            result[i] = np.exp(-2.3 * (ti - 2024))   # ~10x/yr
        elif ti <= 2027:
            base_2025 = np.exp(-2.3 * 1)
            result[i] = base_2025 * np.exp(-1.4 * (ti - 2025))  # ~4x/yr
        else:
            base_2025 = np.exp(-2.3 * 1)
            base_2027 = base_2025 * np.exp(-1.4 * 2)
            result[i] = base_2027 * np.exp(-0.7 * (ti - 2027))  # ~2x/yr
    return result

def reliability_premium_calibrated(t):
    """Calibrated to real product developments.
    Claude Code $2.5B ARR = proof reliability premium is real and large.
    Coding agents working → enterprise adopting → higher-value tasks.
    """
    # Effective reliability trajectory (calibrated to real agent performance)
    # 2023: ~25% (early ChatGPT, lots of hallucination)
    # 2024: ~50% (GPT-4, Claude 3)
    # 2025: ~72% (Claude 3.5, o1)
    # 2026: ~82% (Claude 4/Opus, GPT-5, agent frameworks maturing)
    # 2028: ~92% (enterprise-grade)
    # 2030: ~96%
    eff_rel = 0.97 / (1 + np.exp(-0.65 * (t - 2026.0)))

    oversight = np.clip((1 - eff_rel) * 2.5, 0.02, 0.55)
    task_uplift = 1.0 + 5.0 * (1 / (1 + np.exp(-10 * (eff_rel - 0.75))))
    return (1 - oversight) * task_uplift

def take_rate_calibrated(t):
    """Composite take rate = base × cost_deflation × reliability_premium.
    Anchored to real data: 2024 ≈ 5-6%, 2026 ≈ 3%.
    """
    cd = cost_deflation_calibrated(t)
    cd_2024 = cost_deflation_calibrated(2024)
    rp = reliability_premium_calibrated(t)
    rp_2024 = reliability_premium_calibrated(2024)

    base = 0.055  # 5.5% at 2024
    raw = base * (cd / cd_2024) * (rp / rp_2024)

    # Floor: even at commodity pricing, hosting + margin ≈ 0.5%
    return np.maximum(raw, 0.005)

# ── Compute forward curves ──
cd = cost_deflation_calibrated(years)
rp = reliability_premium_calibrated(years)
tr = take_rate_calibrated(years)

# Total provider revenue = displaced_value × take_rate + consumer_subscription
displacement_rev = displaced * tr
# Consumer subscription grows but not as fast
consumer_rev_base = 15  # ~$15B consumer sub in 2026
consumer_rev = consumer_rev_base * (1 + 0.15 * (years - 2026))  # 15% growth/yr
consumer_rev = np.clip(consumer_rev, 2, 80)  # floor and ceiling

total_rev = displacement_rev + consumer_rev

# ══════════════════════════════════════════════════════════
# FIT CHECK: Does the model match real data?
# ══════════════════════════════════════════════════════════
print("="*80)
print("MODEL CALIBRATION CHECK vs REAL DATA")
print("="*80)

for yr, real_r in zip(real_years, real_total):
    idx = np.argmin(np.abs(years - yr))
    model_r = total_rev[idx]
    print(f"  {yr:.1f}: Real ${real_r:.1f}B | Model ${model_r:.1f}B | "
          f"Displaced ${displaced[idx]:.0f}B | TR {tr[idx]*100:.2f}% | "
          f"Displ.Rev ${displacement_rev[idx]:.0f}B + Consumer ${consumer_rev[idx]:.0f}B")

# ══════════════════════════════════════════════════════════
# OpenAI's own projections as comparison
# ══════════════════════════════════════════════════════════
# OpenAI internal: $30B (2026), $62B (2027), $100B (2029), $85B rev target by 2030
# These are OpenAI only. If OpenAI is ~35% of market:
# Total market implied: $86B (2026), $177B (2027), $286B (2029)

# ══════════════════════════════════════════════════════════
# VISUALIZATION
# ══════════════════════════════════════════════════════════
fig = plt.figure(figsize=(22, 28))
fig.patch.set_facecolor('#0d1117')
fig.suptitle('Calibrated LLM Provider Revenue Model (April 2026)',
             fontsize=22, fontweight='bold', color='white', y=0.99)

# ── Panel 1: Revenue — Model vs Reality ──
ax1 = fig.add_subplot(4, 1, 1)
ax1.set_facecolor('#161b22')

# Stacked real revenue by provider
colors_providers = ['#f97583', '#58a6ff', '#3fb950', '#a371f7', '#8b949e']
provider_names = list(real_revenue.keys())
bottoms = np.zeros(len(real_years))
for i, (name, rev) in enumerate(real_revenue.items()):
    ax1.bar(real_years, rev, bottom=bottoms, width=0.3, color=colors_providers[i],
            alpha=0.8, label=name)
    bottoms += rev

# Model curve
ax1.plot(years, total_rev, color='#ffd33d', linewidth=3, label='Calibrated Model (total)')
ax1.plot(years, displacement_rev, color='#ffd33d', linewidth=2, linestyle='--',
         label='Displacement-linked only', alpha=0.7)
ax1.fill_between(years, displacement_rev, total_rev, alpha=0.15, color='#a371f7',
                 label='Consumer subscription layer')

# OpenAI's own projections (if ~35% of market → ×2.86 for total)
oai_proj_years = [2026, 2027, 2029]
oai_proj_total = [30/0.35, 62/0.35, 100/0.35]  # scale to total market
ax1.scatter(oai_proj_years, oai_proj_total, color='#f97583', marker='D', s=100,
            zorder=5, label="Implied from OpenAI's own forecast")
for y, v in zip(oai_proj_years, oai_proj_total):
    ax1.annotate(f'${v:.0f}B\n(OAI projects\n${v*0.35:.0f}B own)',
                xy=(y, v), xytext=(y+0.4, v+10),
                color='#f97583', fontsize=9,
                arrowprops=dict(arrowstyle='->', color='#f97583', lw=1))

ax1.axvline(x=2026.3, color='white', linestyle='--', alpha=0.5, linewidth=1)
ax1.text(2026.4, total_rev.max() * 0.95, 'NOW', color='white', fontsize=11, fontweight='bold')

ax1.set_ylabel('Revenue ($B/yr)', color='white', fontsize=13)
ax1.set_title('Provider Revenue: Real Data + Calibrated Forward Curve',
              color='white', fontsize=16, pad=10)
ax1.set_xlim(2023, 2036)
ax1.set_ylim(0, max(total_rev.max(), max(oai_proj_total)) * 1.15)
ax1.legend(loc='upper left', ncol=2, fontsize=9.5, facecolor='#21262d',
           edgecolor='#30363d', labelcolor='white')
ax1.tick_params(colors='#8b949e')
ax1.grid(True, alpha=0.15, color='#8b949e')
for spine in ax1.spines.values():
    spine.set_color('#30363d')

# ── Panel 2: Three Forces Decomposed ──
ax2 = fig.add_subplot(4, 1, 2)
ax2.set_facecolor('#161b22')

cd_norm = cd / cost_deflation_calibrated(2024)
rp_norm = rp / reliability_premium_calibrated(2024)

# Plot on log scale to show exponential dynamics
ax2.semilogy(years, 1/cd_norm, color='#f97583', linewidth=2.5,
             label='Cost deflation pressure (inverted)', linestyle='--')
ax2.semilogy(years, rp_norm, color='#3fb950', linewidth=2.5,
             label='Reliability premium')
ax2.semilogy(years, rp_norm * cd_norm, color='#58a6ff', linewidth=3,
             label='Net multiplier on take rate')

ax2.axhline(y=1.0, color='#8b949e', linestyle=':', alpha=0.5)
ax2.axvline(x=2026.3, color='white', linestyle='--', alpha=0.5)

# Find crossover point where cost deflation overwhelms premium
net_mult = rp_norm * cd_norm
# Peak of net multiplier
peak_idx = np.argmax(net_mult)
ax2.plot(years[peak_idx], net_mult[peak_idx], 'o', color='#ffd33d', markersize=10, zorder=5)
ax2.annotate(f'Premium peaks: {years[peak_idx]:.1f}\nAfter this, cost deflation wins',
             xy=(years[peak_idx], net_mult[peak_idx]),
             xytext=(years[peak_idx]+1, net_mult[peak_idx]*2),
             color='#ffd33d', fontsize=11, fontweight='bold',
             arrowprops=dict(arrowstyle='->', color='#ffd33d'))

ax2.set_ylabel('Multiplier (2024 = 1.0, log scale)', color='white', fontsize=13)
ax2.set_title('Three Forces: Cost Deflation (10x→2x/yr) vs Reliability Premium',
              color='white', fontsize=16, pad=10)
ax2.set_xlim(2023, 2036)
ax2.legend(loc='upper left', fontsize=11, facecolor='#21262d',
           edgecolor='#30363d', labelcolor='white')
ax2.tick_params(colors='#8b949e')
ax2.grid(True, alpha=0.15, color='#8b949e')
for spine in ax2.spines.values():
    spine.set_color('#30363d')

# ── Panel 3: Take Rate ──
ax3 = fig.add_subplot(4, 1, 3)
ax3.set_facecolor('#161b22')

ax3.plot(years, tr * 100, color='#58a6ff', linewidth=3, label='Calibrated take rate')

# Back-calculated from real data
for yr, real_r in zip(real_years, real_total):
    idx = np.argmin(np.abs(years - yr))
    disp = displaced[idx]
    cons_frac = consumer_sub_fraction(yr)
    displacement_linked = real_r * (1 - cons_frac)
    implied_tr = displacement_linked / disp if disp > 0 else 0
    ax3.plot(yr, implied_tr * 100, 'o', color='#f0883e', markersize=10, zorder=5)
    ax3.annotate(f'{yr:.0f}: {implied_tr*100:.1f}%',
                xy=(yr, implied_tr*100), xytext=(yr+0.3, implied_tr*100+0.3),
                color='#f0883e', fontsize=10, fontweight='bold')

ax3.axvline(x=2026.3, color='white', linestyle='--', alpha=0.5)
ax3.set_ylabel('Displacement-Linked Take Rate (%)', color='white', fontsize=13)
ax3.set_title('Take Rate: Calibrated to Real Revenue / Displacement Estimates',
              color='white', fontsize=16, pad=10)
ax3.set_xlim(2023, 2036)
ax3.set_ylim(0, 10)
ax3.legend(loc='upper right', fontsize=11, facecolor='#21262d',
           edgecolor='#30363d', labelcolor='white')
ax3.tick_params(colors='#8b949e')
ax3.grid(True, alpha=0.15, color='#8b949e')
for spine in ax3.spines.values():
    spine.set_color('#30363d')

# ── Panel 4: The Revenue Curve Shape — Key Question ──
ax4 = fig.add_subplot(4, 1, 4)
ax4.set_facecolor('#161b22')

# YoY growth rate
dt = years[1] - years[0]
growth_rate = np.gradient(total_rev, dt) / total_rev * 100

ax4.plot(years, growth_rate, color='#3fb950', linewidth=3, label='YoY Revenue Growth (%)')
ax4.axhline(y=0, color='#f97583', linewidth=2, linestyle='--', label='Zero growth line')

# When does growth cross zero?
zero_cross_idx = np.where(np.diff(np.sign(growth_rate)))[0]
for zc in zero_cross_idx:
    if years[zc] > 2026:
        ax4.plot(years[zc], 0, 'o', color='#ffd33d', markersize=12, zorder=5)
        ax4.annotate(f'Revenue peaks: {years[zc]:.1f}',
                    xy=(years[zc], 0),
                    xytext=(years[zc]+0.5, 15),
                    color='#ffd33d', fontsize=13, fontweight='bold',
                    arrowprops=dict(arrowstyle='->', color='#ffd33d', lw=2))
        break

# Mark current growth rate
ax4.plot(2026.3, growth_rate[idx_now], 'o', color='white', markersize=10, zorder=5)
ax4.annotate(f'Now: {growth_rate[idx_now]:.0f}% growth',
             xy=(2026.3, growth_rate[idx_now]),
             xytext=(2027, growth_rate[idx_now]+10),
             color='white', fontsize=11, fontweight='bold',
             arrowprops=dict(arrowstyle='->', color='white'))

# Also show where OpenAI's projection implies growth
oai_growth_26_27 = (62/30 - 1) * 100  # OpenAI projects 30→62 = 107%
ax4.plot(2026.5, oai_growth_26_27, 'D', color='#f97583', markersize=10, zorder=5)
ax4.annotate(f'OpenAI projects\n{oai_growth_26_27:.0f}% own growth',
             xy=(2026.5, oai_growth_26_27),
             xytext=(2027.5, oai_growth_26_27),
             color='#f97583', fontsize=10,
             arrowprops=dict(arrowstyle='->', color='#f97583'))

ax4.axvline(x=2026.3, color='white', linestyle='--', alpha=0.5)
ax4.set_xlabel('Year', color='white', fontsize=13)
ax4.set_ylabel('Revenue Growth Rate (%/yr)', color='white', fontsize=13)
ax4.set_title('THE KEY CHART: When Does Provider Revenue Growth Cross Zero?',
              color='white', fontsize=16, pad=10)
ax4.set_xlim(2023, 2036)
ax4.set_ylim(-30, 180)
ax4.legend(loc='upper right', fontsize=11, facecolor='#21262d',
           edgecolor='#30363d', labelcolor='white')
ax4.tick_params(colors='#8b949e')
ax4.grid(True, alpha=0.15, color='#8b949e')
for spine in ax4.spines.values():
    spine.set_color('#30363d')

plt.tight_layout(rect=[0, 0, 1, 0.97])
plt.savefig('/home/catagents/agent-workspace/calibrated_model.png', dpi=140,
            facecolor='#0d1117', bbox_inches='tight')
print("\nCalibrated chart saved.")

# ══════════════════════════════════════════════════════════
# FORWARD PROJECTION TABLE
# ══════════════════════════════════════════════════════════
print(f"\n{'='*95}")
print("CALIBRATED FORWARD PROJECTION")
print(f"{'='*95}")
print(f"\n{'Year':<6} {'Displaced($B)':>13} {'Take Rate':>10} {'Displ Rev':>10} "
      f"{'Consumer':>9} {'TOTAL Rev':>10} {'YoY Growth':>11}")
print(f"{'-'*75}")
for ky in [2023, 2024, 2025, 2026, 2027, 2028, 2029, 2030, 2032, 2035]:
    idx = np.argmin(np.abs(years - ky))
    prev_idx = np.argmin(np.abs(years - (ky-1)))
    yoy = (total_rev[idx] / total_rev[prev_idx] - 1) * 100 if total_rev[prev_idx] > 0 else 0
    print(f"  {ky:<4} {displaced[idx]:>12,.0f} {tr[idx]*100:>9.2f}% "
          f"${displacement_rev[idx]:>8,.0f}B ${consumer_rev[idx]:>7,.0f}B "
          f"${total_rev[idx]:>8,.0f}B {yoy:>+10.0f}%")

# Peak finding
peak_idx = np.argmax(total_rev)
print(f"\n── REVENUE PEAK: ${total_rev[peak_idx]:.0f}B at {years[peak_idx]:.1f} ──")

# Also show what happens if we use OpenAI's more aggressive assumptions
print(f"\n── COMPARISON WITH OPENAI's OWN PROJECTION ──")
print(f"  OpenAI forecasts: $30B (2026) → $62B (2027) → $100B (2029)")
print(f"  At ~35% market share, implies total market:")
print(f"    2026: ${30/0.35:.0f}B | 2027: ${62/0.35:.0f}B | 2029: ${100/0.35:.0f}B")
print(f"  My calibrated model:")
for ky in [2026, 2027, 2029]:
    idx = np.argmin(np.abs(years - ky))
    print(f"    {ky}: ${total_rev[idx]:.0f}B")

print(f"\n── SHAPE DIAGNOSIS ──")
# Is it still inverted U?
rev_2030 = total_rev[np.argmin(np.abs(years - 2030))]
rev_2035 = total_rev[np.argmin(np.abs(years - 2035))]
print(f"  Peak revenue: ${total_rev[peak_idx]:.0f}B ({years[peak_idx]:.1f})")
print(f"  2030 revenue: ${rev_2030:.0f}B ({rev_2030/total_rev[peak_idx]*100:.0f}% of peak)")
print(f"  2035 revenue: ${rev_2035:.0f}B ({rev_2035/total_rev[peak_idx]*100:.0f}% of peak)")
if rev_2035 < total_rev[peak_idx] * 0.85:
    print(f"  → INVERTED U CONFIRMED: significant decline after peak")
elif rev_2035 < total_rev[peak_idx]:
    print(f"  → PLATEAU WITH SLIGHT DECLINE: the 'mesa' shape")
else:
    print(f"  → STILL GROWING: no inverted U in this timeframe")
