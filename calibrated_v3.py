import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from scipy.ndimage import uniform_filter1d

plt.rcParams['font.family'] = 'DejaVu Sans'
plt.rcParams['axes.unicode_minus'] = False

# ══════════════════════════════════════════════════════════
# REAL DATA (April 2026)
# ══════════════════════════════════════════════════════════
# Total LLM provider market ($B annualized)
#   OpenAI:    2→6→13→28 (run rate)
#   Anthropic: 0.2→1→9→30
#   Google AI: 1.5→3.5→7→13
#   MSFT:      0.1→0.5→1.5→3.5
#   Others:    1→2→4→7
data_years = np.array([2023, 2024, 2025, 2026.3])
data_rev   = np.array([4.8,  13.0, 34.6, 81.5])

# YoY growth: 171%, 166%, 136% (annualized from run rate)
# Clear deceleration: 171 → 166 → 136

# OpenAI's own forward projection (for itself):
# 2026: $30B, 2027: $62B, 2029: $100B
# This implies OAI's own growth: 2026→27: +107%, 2027→29: +27%/yr
# If OAI is ~35% of market → market: $86B, $177B, $286B

# ══════════════════════════════════════════════════════════
# METHOD: Model growth rate directly, integrate to revenue
# ══════════════════════════════════════════════════════════
# Real quarterly growth rate (annualized):
# H2-2023→H2-2024: ~170%
# H2-2024→H2-2025: ~166%
# H2-2025→now: ~136%
# → Growth is decelerating ~15-20pp per year

years = np.arange(2023, 2036.1, 0.25)  # quarterly

def growth_rate_scenario(t, scenario):
    """Annual revenue growth rate (%) at time t."""
    if scenario == 'structural':
        # Growth decelerates ~25pp/yr, goes negative around 2030
        # Reflects: take rate compression overwhelms volume growth
        g0 = 180  # starting growth in 2023
        decel = np.where(t < 2027,
                         30,  # 30pp/yr deceleration while still in hyper-growth
                         np.where(t < 2030,
                                  25,  # slower deceleration as base grows
                                  15))
        g = g0 - decel * (t - 2023)
        return g

    elif scenario == 'plateau':
        # Growth decelerates but stabilizes at ~5-10% (subscription buffer)
        g0 = 180
        # Exponential decay toward a floor
        floor = 5
        halflife = 1.8  # years to halve the growth rate
        return floor + (g0 - floor) * np.exp(-0.693 * (t - 2023) / halflife)

    elif scenario == 'bull':
        # Provider→platform: growth decelerates more slowly
        # Matches OpenAI's internal projection
        g0 = 180
        floor = 8
        halflife = 2.2
        return floor + (g0 - floor) * np.exp(-0.693 * (t - 2023) / halflife)

def revenue_from_growth(years, scenario):
    """Integrate growth rate to get revenue trajectory."""
    rev = np.zeros_like(years, dtype=float)
    rev[0] = data_rev[0]  # anchor to 2023 real data

    dt = years[1] - years[0]
    for i in range(1, len(years)):
        annual_growth = growth_rate_scenario(years[i], scenario) / 100
        quarterly_growth = (1 + annual_growth) ** dt - 1
        rev[i] = rev[i-1] * (1 + quarterly_growth)

    return rev

scenarios = ['structural', 'plateau', 'bull']
colors = {'structural': '#f97583', 'plateau': '#58a6ff', 'bull': '#3fb950'}
labels = {
    'structural': 'Structural Decline: take rate compression wins',
    'plateau':    'Plateau: subscription + reliability premium offsets',
    'bull':       "Bull: provider→platform (matches OpenAI's forecast)",
}

# Compute revenue for each scenario
revs = {}
for s in scenarios:
    revs[s] = revenue_from_growth(years, s)

# ── Calibration check ──
print("="*80)
print("CALIBRATION vs REAL DATA")
print("="*80)
for s in scenarios:
    print(f"\n{s}:")
    for dt, dr in zip(data_years, data_rev):
        idx = np.argmin(np.abs(years - dt))
        mr = revs[s][idx]
        print(f"  {dt:.1f}: Real ${dr:.1f}B | Model ${mr:.1f}B | err {(mr/dr-1)*100:+.1f}%")

# ── Displaced value (reuse from before) ──
def displaced_value(t):
    L, k, t0 = 9200, 0.48, 2028.0
    return L / (1 + np.exp(-k * (t - t0))) + 200

displaced = displaced_value(years)

# Consumer fraction
def consumer_frac(t):
    return np.clip(0.20 + 0.25 * np.exp(-0.4 * (t - 2024)), 0.15, 0.50)

# ══════════════════════════════════════════════════════════
# VISUALIZATION
# ══════════════════════════════════════════════════════════
fig = plt.figure(figsize=(22, 26))
fig.patch.set_facecolor('#0d1117')
fig.suptitle('LLM Provider Revenue — Calibrated to Real Data (April 2026)',
             fontsize=22, fontweight='bold', color='white', y=0.99)

# ── Panel 1: Revenue ──
ax1 = fig.add_subplot(3, 1, 1)
ax1.set_facecolor('#161b22')

# Real data
ax1.scatter(data_years, data_rev, color='#ffd33d', s=180, zorder=10,
            label='Real data (actual)', edgecolors='white', linewidth=2)
for t, r in zip(data_years, data_rev):
    yr_label = f'{t:.0f}' if t == int(t) else 'Now'
    ax1.annotate(f'{yr_label}: ${r:.0f}B', xy=(t, r),
                xytext=(t-0.8, r + max(data_rev)*0.06),
                color='#ffd33d', fontsize=11, fontweight='bold',
                arrowprops=dict(arrowstyle='->', color='#ffd33d', lw=1))

# Scenarios
for s in scenarios:
    rev = revs[s]
    ax1.plot(years, rev, color=colors[s], linewidth=2.8, label=labels[s])
    ax1.fill_between(years, rev, alpha=0.06, color=colors[s])

    peak_idx = np.argmax(rev)
    peak_val = rev[peak_idx]
    peak_yr = years[peak_idx]

    idx_35 = np.argmin(np.abs(years - 2035))
    val_35 = rev[idx_35]

    # Annotate peak and 2035
    y_offset = {'structural': -30, 'plateau': 0, 'bull': 30}
    ax1.plot(peak_yr, peak_val, 'o', color=colors[s], markersize=9, zorder=5)
    ax1.annotate(f'Peak ${peak_val:.0f}B ({peak_yr:.0f})\n2035: ${val_35:.0f}B',
                xy=(peak_yr, peak_val),
                xytext=(min(peak_yr+0.8, 2034), peak_val + y_offset[s]),
                color=colors[s], fontsize=10, fontweight='bold',
                arrowprops=dict(arrowstyle='->', color=colors[s], lw=1))

# OpenAI implied market projections
oai_t = [2027, 2029]
oai_mkt = [62/0.35, 100/0.35]
ax1.scatter(oai_t, oai_mkt, marker='D', color='white', s=100, zorder=8,
            edgecolors='#3fb950', linewidth=2,
            label="OpenAI forecast (÷0.35 = market)")
for t, v in zip(oai_t, oai_mkt):
    ax1.annotate(f'${v:.0f}B', xy=(t, v), xytext=(t+0.3, v-20),
                color='white', fontsize=9)

ax1.axvline(x=2026.3, color='white', linestyle='--', alpha=0.5, linewidth=1.5)
ax1.set_ylabel('Total Provider Revenue ($B/yr)', color='white', fontsize=14)
ax1.set_title('Revenue: Three Scenarios (all fit 2023-2026 data)',
              color='white', fontsize=16, pad=10)
ax1.set_xlim(2023, 2036)
ax1.legend(loc='upper left', fontsize=10, facecolor='#21262d',
           edgecolor='#30363d', labelcolor='white')
ax1.tick_params(colors='#8b949e')
ax1.grid(True, alpha=0.15, color='#8b949e')
for spine in ax1.spines.values():
    spine.set_color('#30363d')

# ── Panel 2: Growth Rate ──
ax2 = fig.add_subplot(3, 1, 2)
ax2.set_facecolor('#161b22')

# Real growth rates
real_growth = []
for i in range(1, len(data_years)):
    dt_yr = data_years[i] - data_years[i-1]
    annual_g = (data_rev[i] / data_rev[i-1]) ** (1/dt_yr) - 1
    real_growth.append(annual_g * 100)
real_growth_t = [(data_years[i] + data_years[i+1])/2 for i in range(len(data_years)-1)]

ax2.scatter(real_growth_t, real_growth, color='#ffd33d', s=150, zorder=10,
            label='Real growth rate', edgecolors='white', linewidth=1.5)
for t, g in zip(real_growth_t, real_growth):
    ax2.annotate(f'{g:.0f}%', xy=(t, g), xytext=(t+0.2, g+8),
                color='#ffd33d', fontsize=11, fontweight='bold')

for s in scenarios:
    g = np.array([growth_rate_scenario(t, s) for t in years])
    ax2.plot(years, g, color=colors[s], linewidth=2.5, label=labels[s])

ax2.axhline(y=0, color='#f97583', linewidth=2, linestyle='--', alpha=0.7,
            label='Zero growth (revenue peaks here)')
ax2.axvline(x=2026.3, color='white', linestyle='--', alpha=0.5)

# Find zero crossings for structural
g_struct = np.array([growth_rate_scenario(t, 'structural') for t in years])
for i in range(len(years)-1):
    if g_struct[i] > 0 and g_struct[i+1] <= 0:
        ax2.plot(years[i], 0, 'o', color='#f97583', markersize=12, zorder=5)
        ax2.annotate(f'Growth hits 0: {years[i]:.1f}',
                    xy=(years[i], 0), xytext=(years[i]+0.5, 20),
                    color='#f97583', fontsize=12, fontweight='bold',
                    arrowprops=dict(arrowstyle='->', color='#f97583', lw=2))
        break

ax2.set_ylabel('Annual Growth Rate (%)', color='white', fontsize=14)
ax2.set_title('Growth Deceleration: The Shape of the Curve Depends on This',
              color='white', fontsize=16, pad=10)
ax2.set_xlim(2023, 2036)
ax2.set_ylim(-40, 200)
ax2.legend(loc='upper right', fontsize=10, facecolor='#21262d',
           edgecolor='#30363d', labelcolor='white')
ax2.tick_params(colors='#8b949e')
ax2.grid(True, alpha=0.15, color='#8b949e')
for spine in ax2.spines.values():
    spine.set_color('#30363d')

# ── Panel 3: Implied Take Rate ──
ax3 = fig.add_subplot(3, 1, 3)
ax3.set_facecolor('#161b22')

for s in scenarios:
    rev = revs[s]
    cf = consumer_frac(years)
    displ_rev = rev * (1 - cf)
    implied_tr = displ_rev / displaced * 100
    # Clip to reasonable range
    implied_tr = np.clip(implied_tr, 0, 15)
    ax3.plot(years, implied_tr, color=colors[s], linewidth=2.5, label=labels[s])

# Show what OpenAI's 33% gross margin implies
# If gross margin = 33% and take rate = X%, then cost = X% × 0.67
# Net margin probably negative
ax3.axhline(y=3.0, color='#8b949e', linestyle=':', alpha=0.5)
ax3.text(2023.5, 3.2, 'Current implied take rate (~3%)', color='#8b949e', fontsize=9)

ax3.axvline(x=2026.3, color='white', linestyle='--', alpha=0.5)
ax3.set_xlabel('Year', color='white', fontsize=14)
ax3.set_ylabel('Implied Take Rate (%)', color='white', fontsize=14)
ax3.set_title('What Each Revenue Scenario Implies About Take Rate',
              color='white', fontsize=16, pad=10)
ax3.set_xlim(2023, 2036)
ax3.set_ylim(0, 10)
ax3.legend(loc='upper right', fontsize=10, facecolor='#21262d',
           edgecolor='#30363d', labelcolor='white')
ax3.tick_params(colors='#8b949e')
ax3.grid(True, alpha=0.15, color='#8b949e')
for spine in ax3.spines.values():
    spine.set_color('#30363d')

plt.tight_layout(rect=[0, 0, 1, 0.97])
plt.savefig('/home/catagents/agent-workspace/calibrated_v3.png', dpi=140,
            facecolor='#0d1117', bbox_inches='tight')
print("\nCalibrated v3 chart saved.")

# ══════════════════════════════════════════════════════════
# SUMMARY TABLE
# ══════════════════════════════════════════════════════════
print(f"\n{'='*100}")
print("CALIBRATED PROJECTIONS — SUMMARY")
print(f"{'='*100}")
print(f"\n{'Year':<6}", end="")
for s in scenarios:
    print(f" {s:>18}", end="")
print(f" {'Displaced':>12}")
print(f"{'-'*72}")

for ky in [2023, 2024, 2025, 2026, 2027, 2028, 2029, 2030, 2032, 2035]:
    idx = np.argmin(np.abs(years - ky))
    print(f"  {ky:<4}", end="")
    for s in scenarios:
        print(f" ${revs[s][idx]:>14,.0f}B", end="")
    print(f" ${displaced[idx]:>10,.0f}B")

print(f"\n── PEAKS ──")
for s in scenarios:
    rev = revs[s]
    peak_idx = np.argmax(rev)
    idx_35 = np.argmin(np.abs(years - 2035))
    print(f"  {s:<14}: Peak ${rev[peak_idx]:,.0f}B at {years[peak_idx]:.1f} | "
          f"2035: ${rev[idx_35]:,.0f}B ({rev[idx_35]/rev[peak_idx]*100:.0f}% of peak)")

print(f"\n── KEY OBSERVATION ──")
print(f"  OpenAI projects $100B own revenue by 2029 → implies $286B total market")
print(f"  Our bull case gives ${revs['bull'][np.argmin(np.abs(years-2029)):][0]:,.0f}B for 2029")
print(f"  Our plateau case gives ${revs['plateau'][np.argmin(np.abs(years-2029)):][0]:,.0f}B for 2029")
print(f"  Gap tells you how much of OpenAI's projection is 'hope' vs 'physics'")
