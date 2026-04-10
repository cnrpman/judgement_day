from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

plt.rcParams['font.family'] = 'DejaVu Sans'
plt.rcParams['axes.unicode_minus'] = False

OUTPUT_DIR = Path(__file__).resolve().parent

years = np.linspace(2023, 2035, 500)

# ══════════════════════════════════════════════════════════
# Core Insight:
#
# The naive 22%/yr take rate decline IMPLICITLY bakes in a "baseline"
# reliability improvement trajectory. The user's question is:
#
#   What if reliability improves FASTER than the baseline assumption?
#   Does that create a reliability premium that offsets cost deflation?
#
# Framework:
#   take_rate = gross_cost_deflation × reliability_multiplier
#
# Where:
#   - gross_cost_deflation: hardware + competition + efficiency (~35%/yr decline)
#   - reliability_multiplier: how much willingness-to-pay increases with quality
#   - In the naive model, reliability_multiplier grows at ~13%/yr baseline
#     (so net: -35% + 13% ≈ -22%/yr observed decline)
#
# Scenarios:
#   A) Baseline reliability: net 22%/yr decline (as before)
#   B) Accelerated reliability: net 12%/yr decline (reliability grows faster)
#   C) Breakthrough reliability: net 5%/yr decline (near-human reliability achieved fast)
#   D) Stalled reliability: net 30%/yr decline (reliability plateaus early)
# ══════════════════════════════════════════════════════════

# ── Reliability trajectory for each scenario ──
def hallucination_rate(t, scenario='baseline'):
    """Effective error rate by scenario."""
    if scenario == 'baseline':
        return 0.005 + 0.20 * np.exp(-0.35 * (t - 2023))
    elif scenario == 'accelerated':
        return 0.003 + 0.20 * np.exp(-0.50 * (t - 2023))
    elif scenario == 'breakthrough':
        return 0.002 + 0.20 * np.exp(-0.70 * (t - 2023))
    elif scenario == 'stalled':
        return 0.015 + 0.20 * np.exp(-0.25 * (t - 2023))

def agent_completion(t, scenario='baseline'):
    """Agent autonomous completion rate by scenario."""
    params = {
        'baseline':     (0.97, 0.70, 2026.0),
        'accelerated':  (0.98, 0.90, 2025.5),
        'breakthrough': (0.99, 1.20, 2025.0),
        'stalled':      (0.90, 0.50, 2027.0),
    }
    L, k, t0 = params[scenario]
    return L / (1 + np.exp(-k * (t - t0)))

# ── Reliability Premium Model ──
def reliability_premium(t, scenario='baseline'):
    """
    Multiplier capturing two effects:
    1. Lower error → less human oversight → net value capture higher
    2. Higher reliability → unlocks higher-value task tiers → avg $/task increases

    Modeled as: premium = (1 - oversight_cost) × task_tier_uplift
    """
    hallu = hallucination_rate(t, scenario)
    compl = agent_completion(t, scenario)

    # Oversight cost: if error rate is 15%, need ~40% human time to supervise
    # Diminishing: at 1%, oversight drops to ~5%
    oversight = np.clip(hallu * 2.8, 0.02, 0.55)

    # Task tier uplift: S-curve based on effective reliability
    # At 50% reliability → only simple tasks → multiplier ~1.0
    # At 90% reliability → mid-value tasks → multiplier ~2.5
    # At 99% reliability → high-value tasks → multiplier ~5.0
    eff_reliability = compl * (1 - hallu)
    task_uplift = 1.0 + 4.5 * (1 / (1 + np.exp(-12 * (eff_reliability - 0.80))))

    return (1 - oversight) * task_uplift

# ── Gross cost deflation (hardware + competition + token efficiency) ──
def gross_cost_deflation(t):
    """~35%/yr decline in cost per unit of AI work. Same across all scenarios."""
    return np.exp(-0.43 * (t - 2024))

# ── Take rate for each scenario ──
def compute_take_rate(t, scenario):
    """take_rate = base × cost_deflation × (reliability_premium / premium_at_2024)"""
    cost = gross_cost_deflation(t)
    cost_2024 = gross_cost_deflation(2024)

    prem = reliability_premium(t, scenario)
    prem_2024 = reliability_premium(2024, scenario)

    # Normalize: at 2024, take_rate = 6% for all scenarios
    raw = 0.06 * (cost / cost_2024) * (prem / prem_2024)
    return np.maximum(raw, 0.006)  # floor

# ── Displaced labor value (from previous model) ──
def displaced_value(t, scenario='baseline'):
    """Displaced value ALSO depends on reliability — higher reliability → faster penetration."""
    base_L = 8500
    if scenario == 'accelerated':
        L = base_L * 1.15  # faster adoption
    elif scenario == 'breakthrough':
        L = base_L * 1.35
    elif scenario == 'stalled':
        L = base_L * 0.80
    else:
        L = base_L

    k_map = {'baseline': 0.45, 'accelerated': 0.52, 'breakthrough': 0.60, 'stalled': 0.38}
    t0_map = {'baseline': 2028.0, 'accelerated': 2027.0, 'breakthrough': 2026.5, 'stalled': 2029.0}

    return L / (1 + np.exp(-k_map[scenario] * (t - t0_map[scenario]))) + 200

scenarios = ['stalled', 'baseline', 'accelerated', 'breakthrough']
scenario_labels = {
    'stalled':      'Stalled: reliability plateaus (~90% ceiling)',
    'baseline':     'Baseline: steady improvement',
    'accelerated':  'Accelerated: fast improvement',
    'breakthrough': 'Breakthrough: near-human reliability by 2028',
}
scenario_colors = {
    'stalled':      '#f97583',
    'baseline':     '#8b949e',
    'accelerated':  '#58a6ff',
    'breakthrough': '#3fb950',
}

# Compute everything
results = {}
for s in scenarios:
    tr = compute_take_rate(years, s)
    dv = displaced_value(years, s)
    rv = dv * tr
    h = hallucination_rate(years, s)
    c = agent_completion(years, s)
    rp = reliability_premium(years, s) / reliability_premium(2024, s)
    results[s] = {'tr': tr, 'dv': dv, 'rv': rv, 'hallu': h, 'compl': c, 'rp': rp}

# ══════════════════════════════════════════════════════════
# VISUALIZATION
# ══════════════════════════════════════════════════════════
fig = plt.figure(figsize=(22, 32))
fig.patch.set_facecolor('#0d1117')
fig.suptitle('Does Reliability Improvement Offset Take Rate Decline?',
             fontsize=22, fontweight='bold', color='white', y=0.99)

# ── Panel 1: Effective Reliability by Scenario ──
ax1 = fig.add_subplot(5, 1, 1)
ax1.set_facecolor('#161b22')

for s in scenarios:
    eff_rel = results[s]['compl'] * (1 - results[s]['hallu'])
    ax1.plot(years, eff_rel * 100, color=scenario_colors[s], linewidth=2.5,
             label=scenario_labels[s])

# Threshold lines
for thresh, label in [(80, 'Mid-value tasks viable'), (93, 'Enterprise-grade'),
                       (97, 'High-stakes viable')]:
    ax1.axhline(y=thresh, color='#ffd33d', linestyle=':', alpha=0.4)
    ax1.text(2023.2, thresh + 0.5, label, color='#ffd33d', fontsize=9)

ax1.axvline(x=2026.3, color='#8b949e', linestyle='--', alpha=0.5)
ax1.set_ylabel('Effective Reliability (%)', color='white', fontsize=13)
ax1.set_title('Effective Reliability = Completion Rate × (1 - Hallucination Rate)',
              color='white', fontsize=16, pad=10)
ax1.set_xlim(2023, 2035)
ax1.set_ylim(10, 100)
ax1.legend(loc='lower right', fontsize=10.5, facecolor='#21262d',
           edgecolor='#30363d', labelcolor='white')
ax1.tick_params(colors='#8b949e')
ax1.grid(True, alpha=0.15, color='#8b949e')
for spine in ax1.spines.values():
    spine.set_color('#30363d')

# ── Panel 2: Reliability Premium Multiplier ──
ax2 = fig.add_subplot(5, 1, 2)
ax2.set_facecolor('#161b22')

for s in scenarios:
    ax2.plot(years, results[s]['rp'], color=scenario_colors[s], linewidth=2.5,
             label=scenario_labels[s])

# Also show gross cost deflation
cd = gross_cost_deflation(years) / gross_cost_deflation(2024)
ax2.plot(years, 1/cd, color='#ffd33d', linewidth=2, linestyle=':',
         label='Gross cost deflation (inverted = what premium must beat)', alpha=0.7)

ax2.axhline(y=1.0, color='#8b949e', linestyle=':', alpha=0.3)
ax2.axvline(x=2026.3, color='#8b949e', linestyle='--', alpha=0.5)

# Where premium > cost deflation → take rate INCREASES
for s in ['breakthrough']:
    crossover = years[results[s]['rp'] > 1/cd]
    if len(crossover) > 0:
        ax2.axvspan(crossover[0], crossover[-1], alpha=0.08, color='#3fb950')
        ax2.text(crossover[0] + 0.2, 1/cd[np.argmin(np.abs(years - crossover[0]))] + 0.3,
                 'Premium > Cost deflation\n→ Take rate RISES',
                 color='#3fb950', fontsize=10, fontweight='bold')

ax2.set_ylabel('Multiplier (2024 = 1.0)', color='white', fontsize=13)
ax2.set_title('Reliability Premium vs Cost Deflation',
              color='white', fontsize=16, pad=10)
ax2.set_xlim(2023, 2035)
ax2.set_ylim(0, 30)
ax2.legend(loc='upper left', fontsize=10, facecolor='#21262d',
           edgecolor='#30363d', labelcolor='white')
ax2.tick_params(colors='#8b949e')
ax2.grid(True, alpha=0.15, color='#8b949e')
for spine in ax2.spines.values():
    spine.set_color('#30363d')

# ── Panel 3: Take Rate by Scenario ──
ax3 = fig.add_subplot(5, 1, 3)
ax3.set_facecolor('#161b22')

for s in scenarios:
    ax3.plot(years, results[s]['tr'] * 100, color=scenario_colors[s], linewidth=2.5,
             label=scenario_labels[s])

ax3.axvline(x=2026.3, color='#8b949e', linestyle='--', alpha=0.5)
ax3.set_ylabel('Take Rate (%)', color='white', fontsize=13)
ax3.set_title('Take Rate by Reliability Scenario',
              color='white', fontsize=16, pad=10)
ax3.set_xlim(2023, 2035)
ax3.set_ylim(0, 8)
ax3.legend(loc='upper right', fontsize=11, facecolor='#21262d',
           edgecolor='#30363d', labelcolor='white')
ax3.tick_params(colors='#8b949e')
ax3.grid(True, alpha=0.15, color='#8b949e')
for spine in ax3.spines.values():
    spine.set_color('#30363d')

# ── Panel 4: Provider Revenue by Scenario ──
ax4 = fig.add_subplot(5, 1, 4)
ax4.set_facecolor('#161b22')

for s in scenarios:
    ax4.fill_between(years, results[s]['rv'], alpha=0.15, color=scenario_colors[s])
    ax4.plot(years, results[s]['rv'], color=scenario_colors[s], linewidth=2.5,
             label=scenario_labels[s])

    # Mark peak
    peak_idx = np.argmax(results[s]['rv'])
    ax4.plot(years[peak_idx], results[s]['rv'][peak_idx], 'o',
             color=scenario_colors[s], markersize=8, zorder=5)
    peak_val = results[s]['rv'][peak_idx]
    peak_yr = years[peak_idx]
    # Stagger labels
    y_offsets = {'stalled': -15, 'baseline': 5, 'accelerated': 15, 'breakthrough': 25}
    ax4.annotate(f'${peak_val:.0f}B @ {peak_yr:.0f}',
                xy=(peak_yr, peak_val),
                xytext=(peak_yr + 1, peak_val + y_offsets[s]),
                color=scenario_colors[s], fontsize=10, fontweight='bold',
                arrowprops=dict(arrowstyle='->', color=scenario_colors[s], lw=1))

ax4.axvline(x=2026.3, color='#8b949e', linestyle='--', alpha=0.5)
ax4.set_ylabel('Provider Revenue ($B/yr)', color='white', fontsize=13)
ax4.set_title('LLM Provider Revenue by Reliability Scenario',
              color='white', fontsize=16, pad=10)
ax4.set_xlim(2023, 2035)
ax4.legend(loc='upper left', fontsize=11, facecolor='#21262d',
           edgecolor='#30363d', labelcolor='white')
ax4.tick_params(colors='#8b949e')
ax4.grid(True, alpha=0.15, color='#8b949e')
for spine in ax4.spines.values():
    spine.set_color('#30363d')

# ── Panel 5: Cumulative Provider Revenue (total pie size) ──
ax5 = fig.add_subplot(5, 1, 5)
ax5.set_facecolor('#161b22')

for s in scenarios:
    cumrev = np.cumsum(results[s]['rv']) * (years[1] - years[0])
    ax5.plot(years, cumrev, color=scenario_colors[s], linewidth=2.5,
             label=scenario_labels[s])

    # End value
    ax5.annotate(f'${cumrev[-1]:.0f}B total',
                xy=(years[-1], cumrev[-1]),
                xytext=(years[-1]-2, cumrev[-1]),
                color=scenario_colors[s], fontsize=10, fontweight='bold')

ax5.axvline(x=2026.3, color='#8b949e', linestyle='--', alpha=0.5)
ax5.set_xlabel('Year', color='white', fontsize=13)
ax5.set_ylabel('Cumulative Revenue ($B)', color='white', fontsize=13)
ax5.set_title('Cumulative LLM Provider Revenue (2023-2035)',
              color='white', fontsize=16, pad=10)
ax5.set_xlim(2023, 2035)
ax5.legend(loc='upper left', fontsize=11, facecolor='#21262d',
           edgecolor='#30363d', labelcolor='white')
ax5.tick_params(colors='#8b949e')
ax5.grid(True, alpha=0.15, color='#8b949e')
for spine in ax5.spines.values():
    spine.set_color('#30363d')

plt.tight_layout(rect=[0, 0, 1, 0.97])
plt.savefig(OUTPUT_DIR / 'reliability_premium_v2.png', dpi=140,
            facecolor='#0d1117', bbox_inches='tight')
print("Chart saved.")

# ══════════════════════════════════════════════════════════
# Summary table
# ══════════════════════════════════════════════════════════
print(f"\n{'='*100}")
print("SCENARIO COMPARISON")
print(f"{'='*100}")

for ky in [2026, 2028, 2030, 2035]:
    idx = np.argmin(np.abs(years - ky))
    print(f"\n── {ky} ──")
    print(f"  {'Scenario':<35} {'Eff.Rel%':>8} {'Premium':>8} {'TakeRate':>9} {'Displaced':>10} {'Revenue':>9}")
    print(f"  {'-'*85}")
    for s in scenarios:
        eff_rel = results[s]['compl'][idx] * (1 - results[s]['hallu'][idx])
        print(f"  {scenario_labels[s][:35]:<35} {eff_rel*100:>7.1f}% "
              f"{results[s]['rp'][idx]:>7.1f}x {results[s]['tr'][idx]*100:>8.2f}% "
              f"${results[s]['dv'][idx]:>8.0f}B ${results[s]['rv'][idx]:>7.0f}B")

# Net annual take rate decline for each scenario
print(f"\n── Effective Annual Take Rate Decline (2024→2030) ──")
for s in scenarios:
    idx_24 = np.argmin(np.abs(years - 2024))
    idx_30 = np.argmin(np.abs(years - 2030))
    tr_24 = results[s]['tr'][idx_24]
    tr_30 = results[s]['tr'][idx_30]
    annual_decline = 1 - (tr_30 / tr_24) ** (1/6)
    print(f"  {scenario_labels[s][:45]:<45} {annual_decline*100:>5.1f}%/yr")
