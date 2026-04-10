from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

plt.rcParams['font.family'] = 'DejaVu Sans'
plt.rcParams['axes.unicode_minus'] = False

OUTPUT_DIR = Path(__file__).resolve().parent
OUTPUT_PNG = OUTPUT_DIR / 'peak_revenue_explicit.png'

# The explicit decomposition below is intentionally NOT observables-only.
# It keeps hard anchors where we have them, then separates the guessy pieces:
# 1. Jevons multiplier: lower cost per task unlocks more tasks
# 2. Harness efficiency: better routing/caching/prompt compression lowers tokens/task
# 3. Frontier premium: some workflows keep paying for frontier models

NOW = 2026.3
HORIZON_END = 2038.0
years = np.sort(np.unique(np.concatenate([
    np.linspace(2023.0, HORIZON_END, 700),
    np.array([NOW]),
])))

# ── Evidence-backed anchors from the current model / disclosed pricing ──
revenue_anchors_t = np.array([2023.0, 2024.0, 2025.0, 2026.3])
revenue_anchors = np.array([4.8, 13.0, 34.6, 81.5])  # $B total provider revenue

current_consumer_sub = 18.0  # $B, anchored to the current consumer plan estimate
current_blended_price = 5.5  # $/M output token, enterprise blend
current_frontier_price = 15.0  # $/M output token, enterprise frontier tier
current_commodity_price = 0.42  # $/M output token, cheap GPT-4-equivalent tier

# Revenue decomposition anchor:
current_token_revenue = revenue_anchors[-1] - current_consumer_sub
current_output_tokens_T = current_token_revenue * 1e3 / current_blended_price
current_frontier_token_share = np.clip(
    (current_blended_price - current_commodity_price)
    / (current_frontier_price - current_commodity_price),
    0.0,
    1.0,
)

# ── Educated guesses where direct observables do not exist ──
# Current output tokens per completed AI task:
# enough to allow agent loops / code / document work, but below long-context worst cases.
current_net_tokens_per_task = 8_000.0
current_raw_tokens_per_task = 10_000.0
current_harness_factor = current_net_tokens_per_task / current_raw_tokens_per_task
current_tasks_bn = current_output_tokens_T * 1e12 / current_net_tokens_per_task / 1e9


def consumer_sub(t):
    """Consumer subscription revenue ($B), capped instead of compounding forever."""
    if t <= 2024:
        return 3.0
    if t <= NOW:
        return 3 + 15 * ((t - 2024) / (NOW - 2024)) ** 1.5

    cap = 42.0
    k = 0.55
    t0 = 2029.8
    raw = 1 / (1 + np.exp(-k * (t - t0)))
    raw_now = 1 / (1 + np.exp(-k * (NOW - t0)))
    # Anchor at the current observed run rate while preserving the stated long-run cap.
    return current_consumer_sub + (cap - current_consumer_sub) * (raw - raw_now) / (1 - raw_now)


SCENARIOS = {
    'bear': {
        'label': 'Bear: price war dominates',
        'color': '#f97583',
        'frontier_rate': 0.22,
        'frontier_floor': 4.5,
        'commodity_rate': 0.42,
        'commodity_floor': 0.05,
        'frontier_share_end': 0.18,
        'frontier_share_k': 0.50,
        'raw_token_growth': 0.01,
        'raw_token_ceiling': 11_000.0,
        'harness_yoy': 1.20,
        'harness_floor': 0.36,
        'task_ceiling_bn': 1_750.0,
        'task_k': 0.38,
        'task_t0': 2029.0,
        'jevons_ceiling': 1.15,
        'jevons_k': 0.45,
        'jevons_t0': 2028.2,
    },
    'base': {
        'label': 'Base: Jevons wins, but not infinitely',
        'color': '#58a6ff',
        'frontier_rate': 0.14,
        'frontier_floor': 7.0,
        'commodity_rate': 0.32,
        'commodity_floor': 0.08,
        'frontier_share_end': 0.36,
        'frontier_share_k': 0.45,
        'raw_token_growth': 0.03,
        'raw_token_ceiling': 12_000.0,
        'harness_yoy': 1.30,
        'harness_floor': 0.42,
        'task_ceiling_bn': 2_300.0,
        'task_k': 0.40,
        'task_t0': 2029.6,
        'jevons_ceiling': 1.35,
        'jevons_k': 0.48,
        'jevons_t0': 2028.8,
    },
    'bull': {
        'label': 'Bull: frontier demand stays expensive',
        'color': '#3fb950',
        'frontier_rate': 0.09,
        'frontier_floor': 8.0,
        'commodity_rate': 0.24,
        'commodity_floor': 0.10,
        'frontier_share_end': 0.45,
        'frontier_share_k': 0.50,
        'raw_token_growth': 0.05,
        'raw_token_ceiling': 15_000.0,
        'harness_yoy': 1.40,
        'harness_floor': 0.47,
        'task_ceiling_bn': 3_300.0,
        'task_k': 0.42,
        'task_t0': 2030.2,
        'jevons_ceiling': 1.65,
        'jevons_k': 0.52,
        'jevons_t0': 2029.2,
    },
}


def frontier_price(t, cfg):
    if t <= NOW:
        return current_frontier_price
    return max(
        current_frontier_price * np.exp(-cfg['frontier_rate'] * (t - NOW)),
        cfg['frontier_floor'],
    )


def commodity_price(t, cfg):
    if t <= NOW:
        return current_commodity_price
    return max(
        current_commodity_price * np.exp(-cfg['commodity_rate'] * (t - NOW)),
        cfg['commodity_floor'],
    )


def frontier_share(t, cfg):
    if t <= NOW:
        return current_frontier_token_share
    end = cfg['frontier_share_end']
    return end - (end - current_frontier_token_share) * np.exp(
        -cfg['frontier_share_k'] * (t - NOW)
    )


def raw_tokens_per_task(t, cfg):
    if t <= NOW:
        return current_raw_tokens_per_task
    ceiling = cfg['raw_token_ceiling']
    return ceiling - (ceiling - current_raw_tokens_per_task) * np.exp(
        -cfg['raw_token_growth'] * (t - NOW)
    )


def harness_factor(t, cfg):
    if t <= NOW:
        return current_harness_factor
    years_out = t - NOW
    improved = current_harness_factor / (cfg['harness_yoy'] ** years_out)
    return max(improved, cfg['harness_floor'])


def net_tokens_per_task(t, cfg):
    return raw_tokens_per_task(t, cfg) * harness_factor(t, cfg)


def baseline_tasks_bn(t, cfg):
    if t <= NOW:
        return current_tasks_bn

    ceiling = cfg['task_ceiling_bn']
    raw = 1 / (1 + np.exp(-cfg['task_k'] * (t - cfg['task_t0'])))
    raw_now = 1 / (1 + np.exp(-cfg['task_k'] * (NOW - cfg['task_t0'])))
    # `task_ceiling_bn` should mean the actual asymptotic ceiling, not a pre-scale helper.
    return current_tasks_bn + (ceiling - current_tasks_bn) * (raw - raw_now) / (1 - raw_now)


def jevons_multiplier(t, cfg):
    if t <= NOW:
        return 1.0
    ceiling = cfg['jevons_ceiling']
    raw = 1 / (1 + np.exp(-cfg['jevons_k'] * (t - cfg['jevons_t0'])))
    raw_now = 1 / (1 + np.exp(-cfg['jevons_k'] * (NOW - cfg['jevons_t0'])))
    # Anchor Jevons at 1.0 today instead of introducing an immediate post-NOW jump.
    return 1 + (ceiling - 1) * (raw - raw_now) / (1 - raw_now)


def task_count_bn(t, cfg):
    return baseline_tasks_bn(t, cfg) * jevons_multiplier(t, cfg)


def token_revenue(t, cfg):
    total_tokens_T = task_count_bn(t, cfg) * 1e9 * net_tokens_per_task(t, cfg) / 1e12
    share = frontier_share(t, cfg)
    frontier_rev = share * total_tokens_T * frontier_price(t, cfg) / 1e3
    commodity_rev = (1 - share) * total_tokens_T * commodity_price(t, cfg) / 1e3
    return frontier_rev + commodity_rev


def total_revenue(t, cfg):
    if t <= NOW:
        return np.interp(t, revenue_anchors_t, revenue_anchors)
    return token_revenue(t, cfg) + consumer_sub(t)


scenario_curves = {}
for name, cfg in SCENARIOS.items():
    total = np.array([total_revenue(t, cfg) for t in years])
    token = np.array([token_revenue(t, cfg) if t > NOW else np.nan for t in years])
    tasks = np.array([task_count_bn(t, cfg) for t in years])
    net_tpt = np.array([net_tokens_per_task(t, cfg) for t in years])
    frontier_sh = np.array([frontier_share(t, cfg) for t in years])
    scenario_curves[name] = {
        'total': total,
        'token': token,
        'tasks': tasks,
        'net_tpt': net_tpt,
        'frontier_share': frontier_sh,
    }

print("=" * 102)
print("EXPLICIT PEAK REVENUE MODEL: Jevons + Harness Efficiency + Frontier Premium (2023-2038)")
print("=" * 102)
print("\nEvidence-backed anchors")
print(f"  2026.3 revenue:             ${revenue_anchors[-1]:.1f}B")
print(f"  2026.3 consumer revenue:    ${current_consumer_sub:.1f}B")
print(f"  2026.3 blended price:       ${current_blended_price:.2f}/M output tok")
print(f"  2026.3 implied token volume: {current_output_tokens_T:,.0f}T output tok/year")
print(f"  2026.3 frontier token share: {current_frontier_token_share:.0%}")
print("\nEducated guesses")
print(f"  Current net tokens/task:    {current_net_tokens_per_task:,.0f}")
print(f"  Current task count:         {current_tasks_bn:,.0f}B tasks/year")
print("  Harness efficiency yoy:     bear 1.20x | base 1.30x | bull 1.40x")
print("  Forward horizon capped at 2038 because uncertainty rises sharply after that.")

print("\nScenario outputs")
print(f"  {'Year':<6}  {'bear':>10}  {'base':>10}  {'bull':>10}")
print(f"  {'-' * 46}")
for year in [2026.3, 2027, 2028, 2029, 2030, 2032, 2035, 2038]:
    bear_val = total_revenue(year, SCENARIOS['bear'])
    base_val = total_revenue(year, SCENARIOS['base'])
    bull_val = total_revenue(year, SCENARIOS['bull'])
    print(
        f"  {year:<6}"
        f"  ${bear_val:>9,.0f}B"
        f"  ${base_val:>9,.0f}B"
        f"  ${bull_val:>9,.0f}B"
    )

print("\nRevenue peaks within the 2023-2038 window")
for name, cfg in SCENARIOS.items():
    curve = scenario_curves[name]['total']
    peak_idx = np.argmax(curve)
    idx_35 = np.argmin(np.abs(years - 2035))
    if peak_idx == len(curve) - 1:
        print(
            f"  {name:<5}: Still rising through {HORIZON_END:.0f}"
            f" | {HORIZON_END:.0f} ${curve[-1]:,.0f}B"
            f" | 2035 ${scenario_curves[name]['total'][idx_35]:,.0f}B"
        )
    else:
        print(
            f"  {name:<5}: Peak ${curve[peak_idx]:,.0f}B at {years[peak_idx]:.1f}"
            f" | 2035 ${scenario_curves[name]['total'][idx_35]:,.0f}B"
        )

fig = plt.figure(figsize=(22, 28))
fig.patch.set_facecolor('#0d1117')
fig.suptitle(
    'LLM Peak Revenue Extension\n'
    'Explicit Jevons, Harness Efficiency, and Frontier Premium',
    fontsize=22,
    fontweight='bold',
    color='white',
    y=0.99,
)

# Panel 1: Price gap
ax1 = fig.add_subplot(4, 1, 1)
ax1.set_facecolor('#161b22')
for name, cfg in SCENARIOS.items():
    fp = np.array([frontier_price(t, cfg) for t in years])
    cp = np.array([commodity_price(t, cfg) for t in years])
    ax1.semilogy(years, fp, color=cfg['color'], linewidth=2.2, label=f'{cfg["label"]}: frontier')
    ax1.semilogy(years, cp, color=cfg['color'], linewidth=1.6, linestyle='--', alpha=0.8)
ax1.axvline(x=NOW, color='white', linestyle='--', alpha=0.5)
ax1.set_ylabel('$/M Output Tokens (log)', color='white', fontsize=13)
ax1.set_title('Frontier Premium Persists Above Commodity Pricing', color='white', fontsize=16, pad=10)
ax1.set_xlim(2023, HORIZON_END)
ax1.set_ylim(0.03, 30)
ax1.legend(loc='lower left', fontsize=9, facecolor='#21262d', edgecolor='#30363d', labelcolor='white')
ax1.tick_params(colors='#8b949e')
ax1.grid(True, alpha=0.15, color='#8b949e', which='both')
for spine in ax1.spines.values():
    spine.set_color('#30363d')

# Panel 2: Base-scenario token efficiency decomposition
ax2 = fig.add_subplot(4, 1, 2)
ax2.set_facecolor('#161b22')
base_cfg = SCENARIOS['base']
raw_tpt_series = np.array([raw_tokens_per_task(t, base_cfg) for t in years])
harness_series = np.array([harness_factor(t, base_cfg) for t in years]) * 100
net_tpt_series = scenario_curves['base']['net_tpt']
ax2.plot(years, raw_tpt_series, color='#f0883e', linewidth=2.2, label='Raw task complexity')
ax2.plot(years, net_tpt_series, color='#58a6ff', linewidth=2.8, label='Net tokens/task after harness')
ax2_twin = ax2.twinx()
ax2_twin.plot(years, harness_series, color='#3fb950', linewidth=2.0, linestyle='--', label='Harness efficiency factor')
ax2.axvline(x=NOW, color='white', linestyle='--', alpha=0.5)
ax2.set_ylabel('Output Tokens / Task', color='white', fontsize=13)
ax2_twin.set_ylabel('Harness Efficiency (%)', color='#3fb950', fontsize=13)
ax2.set_title('Harness Improvements Offset Part of Agent Token Bloat (Base)', color='white', fontsize=16, pad=10)
ax2.set_xlim(2023, HORIZON_END)
ax2.tick_params(colors='#8b949e')
ax2_twin.tick_params(colors='#3fb950')
ax2.grid(True, alpha=0.15, color='#8b949e')
for spine in ax2.spines.values():
    spine.set_color('#30363d')
for spine in ax2_twin.spines.values():
    spine.set_color('#30363d')
lines1, labels1 = ax2.get_legend_handles_labels()
lines2, labels2 = ax2_twin.get_legend_handles_labels()
ax2.legend(lines1 + lines2, labels1 + labels2, loc='upper left', fontsize=10, facecolor='#21262d', edgecolor='#30363d', labelcolor='white')

# Panel 3: Jevons and task count
ax3 = fig.add_subplot(4, 1, 3)
ax3.set_facecolor('#161b22')
for name, cfg in SCENARIOS.items():
    ax3.plot(years, scenario_curves[name]['tasks'], color=cfg['color'], linewidth=2.5, label=cfg['label'])
ax3.axvline(x=NOW, color='white', linestyle='--', alpha=0.5)
ax3.set_ylabel('Task Count (B/year)', color='white', fontsize=13)
ax3.set_title('Jevons Expands Task Count, But With a Bounded Ceiling', color='white', fontsize=16, pad=10)
ax3.set_xlim(2023, HORIZON_END)
ax3.legend(loc='upper left', fontsize=10, facecolor='#21262d', edgecolor='#30363d', labelcolor='white')
ax3.tick_params(colors='#8b949e')
ax3.grid(True, alpha=0.15, color='#8b949e')
for spine in ax3.spines.values():
    spine.set_color('#30363d')

# Panel 4: Revenue
ax4 = fig.add_subplot(4, 1, 4)
ax4.set_facecolor('#161b22')
ax4.scatter(revenue_anchors_t, revenue_anchors, color='#ffd33d', s=180, zorder=10, edgecolors='white', linewidth=2, label='Real revenue anchors')
for name, cfg in SCENARIOS.items():
    curve = scenario_curves[name]['total']
    fwd_mask = years >= NOW
    hist_mask = years <= NOW
    ax4.plot(years[hist_mask], curve[hist_mask], color='#ffd33d', linewidth=1.8, alpha=0.5)
    ax4.plot(years[fwd_mask], curve[fwd_mask], color=cfg['color'], linewidth=3, label=cfg['label'])
    ax4.fill_between(years[fwd_mask], curve[fwd_mask], alpha=0.06, color=cfg['color'])
    peak_idx = np.argmax(curve)
    if peak_idx == len(curve) - 1:
        ax4.plot(years[-1], curve[-1], 'o', color=cfg['color'], markersize=9)
        ax4.annotate(
            f'{HORIZON_END:.0f}: ${curve[-1]:.0f}B\n(still rising)',
            xy=(years[-1], curve[-1]),
            xytext=(years[-1] - 1.4, curve[-1] + {'bear': -12, 'base': 8, 'bull': 20}[name]),
            color=cfg['color'],
            fontsize=10,
            fontweight='bold',
            arrowprops=dict(arrowstyle='->', color=cfg['color'], lw=1.2),
        )
    else:
        ax4.plot(years[peak_idx], curve[peak_idx], 'o', color=cfg['color'], markersize=9)
        ax4.annotate(
            f'${curve[peak_idx]:.0f}B @ {years[peak_idx]:.0f}',
            xy=(years[peak_idx], curve[peak_idx]),
            xytext=(min(years[peak_idx] + 0.3, HORIZON_END - 1.0), curve[peak_idx] + {'bear': -20, 'base': 10, 'bull': 25}[name]),
            color=cfg['color'],
            fontsize=10,
            fontweight='bold',
            arrowprops=dict(arrowstyle='->', color=cfg['color'], lw=1.2),
        )
ax4.axvline(x=NOW, color='white', linestyle='--', alpha=0.5)
ax4.set_xlabel('Year', color='white', fontsize=13)
ax4.set_ylabel('Total Provider Revenue ($B/yr)', color='white', fontsize=13)
ax4.set_title('Peak Revenue Range with Explicit Mechanisms', color='white', fontsize=16, pad=10)
ax4.set_xlim(2023, HORIZON_END)
ax4.legend(loc='upper left', fontsize=10, facecolor='#21262d', edgecolor='#30363d', labelcolor='white')
ax4.tick_params(colors='#8b949e')
ax4.grid(True, alpha=0.15, color='#8b949e')
for spine in ax4.spines.values():
    spine.set_color('#30363d')

plt.tight_layout(rect=[0, 0, 1, 0.97])
plt.savefig(OUTPUT_PNG, dpi=140, facecolor='#0d1117', bbox_inches='tight')
print(f"\nChart saved to {OUTPUT_PNG.name}.")
