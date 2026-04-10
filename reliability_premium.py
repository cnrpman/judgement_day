import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

plt.rcParams['font.family'] = 'DejaVu Sans'
plt.rcParams['axes.unicode_minus'] = False

years = np.linspace(2023, 2035, 500)

# ══════════════════════════════════════════════════════════
# 1. Decompose Take Rate Properly
# ══════════════════════════════════════════════════════════
#
# Original model:
#   take_rate = provider_rev / displaced_labor_value
#   Modeled as pure exponential decay (~22%/yr)
#
# Better decomposition:
#   take_rate = (price_per_token × tokens_per_task) / value_per_task
#
# Three forces:
#   F1: price_per_token  → declining (hardware + competition)
#   F2: tokens_per_task  → declining (better models, better agents)
#   F3: value_per_task   → INCREASING (reliability → higher-stakes tasks)
#
# Additionally, there's a "reliability premium":
#   When accuracy is 80%, employer still needs 20% human review
#   → effective value capture = task_value × (1 - review_overhead)
#   When accuracy is 99%, review overhead → 0
#   → employer willing to pay close to full value of displacement

# ── F1: Price per token deflation ──
def price_deflation(t):
    """Relative price per token (2024 = 1.0). ~40% annual decline."""
    return np.exp(-0.50 * (t - 2024))  # halves roughly every 1.4 years

# ── F2: Token efficiency improvement ──
def token_efficiency(t):
    """Relative tokens needed per task (2024 = 1.0). ~25% annual improvement."""
    return np.exp(-0.28 * (t - 2024))

# ── F3: Reliability trajectory ──
def hallucination_rate(t):
    """Effective hallucination/error rate. Asymptotically approaches a floor."""
    # 2023: ~20%, 2024: ~12%, 2026: ~5%, 2030: ~1.5%, floor ~0.5%
    return 0.005 + 0.20 * np.exp(-0.35 * (t - 2023))

def agent_completion_rate(t):
    """Fraction of tasks an agent can complete autonomously without human rescue."""
    # 2023: ~30%, 2024: ~50%, 2026: ~75%, 2030: ~92%, ceiling ~97%
    return 0.97 / (1 + np.exp(-0.7 * (t - 2026)))

# ── Reliability Premium ──
def reliability_premium(t):
    """
    Multiplier on willingness-to-pay driven by reliability.

    Two mechanisms:
    1. Lower hallucination → less human review overhead → higher net value
    2. Higher completion rate → can handle higher-stakes tasks → higher $/task

    Premium = (1 - review_overhead) × task_value_uplift
    """
    hallu = hallucination_rate(t)
    completion = agent_completion_rate(t)

    # Review overhead: proportional to error rate, but with supervision cost multiplier
    # If 10% error rate, you need ~30% of a human's time to review (3x multiplier)
    review_overhead = np.minimum(hallu * 3.0, 0.60)  # capped at 60%

    # Task value uplift: as completion rate increases, AI handles harder tasks
    # A completed $500/hr legal task is worth more than a completed $30/hr data entry
    # Model: average task value scales with completion^2 (higher reliability unlocks
    # exponentially more valuable tasks due to trust thresholds)
    task_value_uplift = 1.0 + 2.5 * (completion ** 2 - 0.30 ** 2)  # normalized to ~1.0 at 2023

    return (1 - review_overhead) * task_value_uplift

# ── Composite Take Rates ──
def take_rate_naive(t):
    """Original model: pure cost deflation."""
    base = 0.06
    return np.maximum(base * np.exp(-0.22 * (t - 2024)), 0.008)

def take_rate_adjusted(t):
    """Adjusted: cost deflation × reliability premium."""
    cost_factor = price_deflation(t) * token_efficiency(t)
    # Normalize so that at t=2024, cost_factor = 1.0
    cost_factor_2024 = price_deflation(2024) * token_efficiency(2024)
    cost_factor = cost_factor / cost_factor_2024

    rel_premium = reliability_premium(t)
    rel_premium_2024 = reliability_premium(2024)
    rel_premium = rel_premium / rel_premium_2024

    base = 0.06
    return np.maximum(base * cost_factor * rel_premium, 0.008)

# ── Displaced labor value (from previous model) ──
def displaced_value(t):
    L, k, t0 = 8500, 0.45, 2028.0
    return L / (1 + np.exp(-k * (t - t0))) + 200

displaced = displaced_value(years)

tr_naive = take_rate_naive(years)
tr_adjusted = take_rate_adjusted(years)
rp = reliability_premium(years) / reliability_premium(2024)

rev_naive = displaced * tr_naive
rev_adjusted = displaced * tr_adjusted

hallu = hallucination_rate(years)
completion = agent_completion_rate(years)

# ══════════════════════════════════════════════════════════
# VISUALIZATION
# ══════════════════════════════════════════════════════════
fig = plt.figure(figsize=(22, 30))
fig.patch.set_facecolor('#0d1117')
fig.suptitle('Reliability Premium Effect on LLM Provider Economics',
             fontsize=22, fontweight='bold', color='white', y=0.99)

# ── Panel 1: Reliability Trajectory ──
ax1 = fig.add_subplot(5, 1, 1)
ax1.set_facecolor('#161b22')

ax1_twin = ax1.twinx()
ax1.plot(years, hallu * 100, color='#f97583', linewidth=2.5,
         label='Hallucination Rate (%)')
ax1_twin.plot(years, completion * 100, color='#3fb950', linewidth=2.5,
              label='Agent Completion Rate (%)')

ax1.set_ylabel('Hallucination Rate (%)', color='#f97583', fontsize=13)
ax1_twin.set_ylabel('Agent Completion Rate (%)', color='#3fb950', fontsize=13)
ax1.set_ylim(0, 22)
ax1_twin.set_ylim(20, 100)

# Mark key thresholds
for thresh, label, y_off in [(0.05, '"Good enough" for routine work (5%)', 2),
                               (0.02, 'Enterprise-grade (2%)', 1),
                               (0.01, 'High-stakes viable (1%)', 0.5)]:
    t_cross = years[np.argmin(np.abs(hallu - thresh))]
    ax1.axhline(y=thresh*100, color='#8b949e', linestyle=':', alpha=0.4)
    ax1.plot(t_cross, thresh*100, 'o', color='#ffd33d', markersize=8, zorder=5)
    ax1.annotate(f'{label}\n→ {t_cross:.1f}', xy=(t_cross, thresh*100),
                xytext=(t_cross+0.5, thresh*100+y_off),
                color='#ffd33d', fontsize=9, fontweight='bold',
                arrowprops=dict(arrowstyle='->', color='#ffd33d', lw=1))

ax1.axvline(x=2026.3, color='#8b949e', linestyle='--', alpha=0.5)
ax1.set_title('Reliability Trajectory: Hallucination Rate & Agent Completion',
              color='white', fontsize=16, pad=10)
ax1.set_xlim(2023, 2035)

lines1, labels1 = ax1.get_legend_handles_labels()
lines2, labels2 = ax1_twin.get_legend_handles_labels()
ax1.legend(lines1+lines2, labels1+labels2, loc='center right', fontsize=11,
           facecolor='#21262d', edgecolor='#30363d', labelcolor='white')
ax1.tick_params(colors='#8b949e')
ax1_twin.tick_params(colors='#8b949e')
ax1.grid(True, alpha=0.15, color='#8b949e')
for spine in ax1.spines.values():
    spine.set_color('#30363d')
for spine in ax1_twin.spines.values():
    spine.set_color('#30363d')

# ── Panel 2: The Three Forces ──
ax2 = fig.add_subplot(5, 1, 2)
ax2.set_facecolor('#161b22')

cost_factor = price_deflation(years) * token_efficiency(years)
cost_factor = cost_factor / (price_deflation(2024) * token_efficiency(2024))
rp_norm = reliability_premium(years) / reliability_premium(2024)
composite = cost_factor * rp_norm

ax2.plot(years, cost_factor, color='#f97583', linewidth=2.5,
         label='Cost Deflation (price × efficiency)', linestyle='--')
ax2.plot(years, rp_norm, color='#3fb950', linewidth=2.5,
         label='Reliability Premium (↑ quality → ↑ WTP)')
ax2.plot(years, composite, color='#58a6ff', linewidth=3,
         label='Net Effect (cost × premium)')
ax2.axhline(y=1.0, color='#8b949e', linestyle=':', alpha=0.5)

ax2.fill_between(years, cost_factor, composite, alpha=0.2, color='#3fb950',
                 label='Premium uplift zone')

ax2.axvline(x=2026.3, color='#8b949e', linestyle='--', alpha=0.5)
ax2.set_ylabel('Multiplier (2024 = 1.0)', color='white', fontsize=13)
ax2.set_title('Three Forces Decomposition: Cost Deflation vs Reliability Premium',
              color='white', fontsize=16, pad=10)
ax2.set_xlim(2023, 2035)
ax2.set_ylim(0, 4.5)
ax2.set_yscale('linear')
ax2.legend(loc='upper right', fontsize=11, facecolor='#21262d',
           edgecolor='#30363d', labelcolor='white')
ax2.tick_params(colors='#8b949e')
ax2.grid(True, alpha=0.15, color='#8b949e')
for spine in ax2.spines.values():
    spine.set_color('#30363d')

# Add annotation explaining the gap
idx_2028 = np.argmin(np.abs(years - 2028))
ax2.annotate(f'2028: Cost drops to {cost_factor[idx_2028]:.2f}x\n'
             f'but premium lifts to {rp_norm[idx_2028]:.1f}x\n'
             f'Net: {composite[idx_2028]:.2f}x',
             xy=(2028, composite[idx_2028]),
             xytext=(2029.5, 3.0),
             color='#58a6ff', fontsize=11, fontweight='bold',
             arrowprops=dict(arrowstyle='->', color='#58a6ff'))

# ── Panel 3: Take Rate Comparison ──
ax3 = fig.add_subplot(5, 1, 3)
ax3.set_facecolor('#161b22')

ax3.plot(years, tr_naive * 100, color='#8b949e', linewidth=2.5, linestyle='--',
         label='Naive Model (pure cost deflation)')
ax3.plot(years, tr_adjusted * 100, color='#58a6ff', linewidth=3,
         label='Adjusted Model (+ reliability premium)')

ax3.fill_between(years, tr_naive*100, tr_adjusted*100,
                 where=tr_adjusted > tr_naive,
                 alpha=0.3, color='#3fb950', label='Premium uplift')

ax3.axvline(x=2026.3, color='#8b949e', linestyle='--', alpha=0.5)
ax3.set_ylabel('Take Rate (%)', color='white', fontsize=13)
ax3.set_title('Take Rate: Naive vs Reliability-Adjusted',
              color='white', fontsize=16, pad=10)
ax3.set_xlim(2023, 2035)
ax3.set_ylim(0, 10)
ax3.legend(loc='upper right', fontsize=12, facecolor='#21262d',
           edgecolor='#30363d', labelcolor='white')
ax3.tick_params(colors='#8b949e')
ax3.grid(True, alpha=0.15, color='#8b949e')
for spine in ax3.spines.values():
    spine.set_color('#30363d')

# ── Panel 4: Provider Revenue Comparison ──
ax4 = fig.add_subplot(5, 1, 4)
ax4.set_facecolor('#161b22')

ax4.fill_between(years, rev_naive, alpha=0.3, color='#8b949e')
ax4.plot(years, rev_naive, color='#8b949e', linewidth=2.5, linestyle='--',
         label='Naive: Provider Revenue')
ax4.fill_between(years, rev_adjusted, alpha=0.3, color='#58a6ff')
ax4.plot(years, rev_adjusted, color='#58a6ff', linewidth=3,
         label='Adjusted: Provider Revenue')

# Mark peaks
peak_naive_idx = np.argmax(rev_naive)
peak_adj_idx = np.argmax(rev_adjusted)
ax4.plot(years[peak_naive_idx], rev_naive[peak_naive_idx], 'o',
         color='#8b949e', markersize=10, zorder=5)
ax4.plot(years[peak_adj_idx], rev_adjusted[peak_adj_idx], 'o',
         color='#f0883e', markersize=10, zorder=5)
ax4.annotate(f'Naive peak: ${rev_naive[peak_naive_idx]:.0f}B\n({years[peak_naive_idx]:.1f})',
             xy=(years[peak_naive_idx], rev_naive[peak_naive_idx]),
             xytext=(years[peak_naive_idx]-2, rev_naive[peak_naive_idx]+30),
             color='#8b949e', fontsize=11, fontweight='bold',
             arrowprops=dict(arrowstyle='->', color='#8b949e'))
ax4.annotate(f'Adjusted peak: ${rev_adjusted[peak_adj_idx]:.0f}B\n({years[peak_adj_idx]:.1f})',
             xy=(years[peak_adj_idx], rev_adjusted[peak_adj_idx]),
             xytext=(years[peak_adj_idx]+0.5, rev_adjusted[peak_adj_idx]+30),
             color='#f0883e', fontsize=11, fontweight='bold',
             arrowprops=dict(arrowstyle='->', color='#f0883e'))

# Revenue at 2035
idx_2035 = np.argmin(np.abs(years - 2035))
ax4.annotate(f'2035 naive: ${rev_naive[idx_2035]:.0f}B\n2035 adjusted: ${rev_adjusted[idx_2035]:.0f}B\nDelta: +${rev_adjusted[idx_2035]-rev_naive[idx_2035]:.0f}B',
             xy=(2035, rev_adjusted[idx_2035]),
             xytext=(2032, rev_adjusted[idx_2035]+60),
             color='#58a6ff', fontsize=11, fontweight='bold',
             arrowprops=dict(arrowstyle='->', color='#58a6ff'))

ax4.axvline(x=2026.3, color='#8b949e', linestyle='--', alpha=0.5)
ax4.set_ylabel('Provider Revenue ($B/yr)', color='white', fontsize=13)
ax4.set_title('Provider Revenue: Impact of Reliability Premium',
              color='white', fontsize=16, pad=10)
ax4.set_xlim(2023, 2035)
ax4.legend(loc='upper left', fontsize=12, facecolor='#21262d',
           edgecolor='#30363d', labelcolor='white')
ax4.tick_params(colors='#8b949e')
ax4.grid(True, alpha=0.15, color='#8b949e')
for spine in ax4.spines.values():
    spine.set_color('#30363d')

# ── Panel 5: The "Task Frontier" — what reliability unlocks ──
ax5 = fig.add_subplot(5, 1, 5)
ax5.set_facecolor('#161b22')

# Model: at each reliability level, a certain value tier of tasks becomes viable
# x-axis: required reliability threshold, y-axis: cumulative addressable task value
reliability_thresholds = np.linspace(0.50, 0.995, 100)
# Tasks follow a distribution: many low-value tasks with low reliability requirements,
# fewer high-value tasks with high reliability requirements
# Model as exponential: addressable_value = total × (1 - exp(-alpha × reliability))
# But with a "cliff" structure — certain task categories have hard thresholds

task_tiers = [
    ("Drafting / brainstorming", 0.50, 800),
    ("Content generation", 0.70, 1200),
    ("Code assistance", 0.80, 1800),
    ("Data analysis", 0.85, 1500),
    ("Customer support (autonomous)", 0.88, 1400),
    ("Code generation (autonomous)", 0.92, 2500),
    ("Legal research", 0.95, 900),
    ("Financial analysis", 0.96, 1200),
    ("Medical admin", 0.97, 800),
    ("Regulatory/compliance", 0.98, 600),
    ("Clinical decision support", 0.99, 1500),
]

# For each year, compute what tasks are "unlocked" based on current reliability
cumulative_value = np.zeros_like(years)
tier_values_over_time = []

for tier_name, thresh, value in task_tiers:
    # A task tier is "unlocked" when completion_rate × (1-hallu_rate) > threshold
    effective_reliability = completion * (1 - hallu)
    unlock_fraction = np.clip((effective_reliability - thresh) / (1 - thresh) * 3, 0, 1)
    tier_val = value * unlock_fraction
    tier_values_over_time.append(tier_val)
    cumulative_value += tier_val

tier_labels = [t[0] for t in task_tiers]
tier_colors_list = plt.cm.Spectral(np.linspace(0.1, 0.9, len(task_tiers)))

ax5.stackplot(years, *tier_values_over_time, labels=tier_labels,
              colors=tier_colors_list, alpha=0.8)

# Mark current effective reliability
eff_rel_now = completion[np.argmin(np.abs(years-2026.3))] * (1 - hallu[np.argmin(np.abs(years-2026.3))])
ax5.axvline(x=2026.3, color='white', linestyle='--', alpha=0.7)
ax5.text(2026.5, cumulative_value.max() * 0.95,
         f'Now: eff. reliability = {eff_rel_now:.1%}',
         color='white', fontsize=11, fontweight='bold')

ax5.set_xlabel('Year', color='white', fontsize=13)
ax5.set_ylabel('Addressable Task Value ($B/yr)', color='white', fontsize=13)
ax5.set_title('Task Frontier: Reliability Unlocks Higher-Value Work',
              color='white', fontsize=16, pad=10)
ax5.set_xlim(2023, 2035)
ax5.legend(loc='upper left', ncol=3, fontsize=9, facecolor='#21262d',
           edgecolor='#30363d', labelcolor='white')
ax5.tick_params(colors='#8b949e')
ax5.grid(True, alpha=0.15, color='#8b949e')
for spine in ax5.spines.values():
    spine.set_color('#30363d')

plt.tight_layout(rect=[0, 0, 1, 0.97])
plt.savefig('/home/catagents/agent-workspace/reliability_premium.png', dpi=140,
            facecolor='#0d1117', bbox_inches='tight')
print("Reliability premium chart saved.")

# ══════════════════════════════════════════════════════════
# Summary numbers
# ══════════════════════════════════════════════════════════
print(f"\n{'='*85}")
print("RELIABILITY PREMIUM IMPACT SUMMARY")
print(f"{'='*85}")
print(f"\n{'Year':<6} {'Hallu%':>7} {'Compl%':>7} {'Rel.Prem':>9} {'TR naive':>9} {'TR adj':>9} {'Rev naive':>10} {'Rev adj':>10} {'Delta':>8}")
print(f"{'-'*82}")
for ky in [2024, 2025, 2026, 2027, 2028, 2029, 2030, 2032, 2035]:
    idx = np.argmin(np.abs(years - ky))
    print(f"{ky:<6} {hallu[idx]*100:>6.1f}% {completion[idx]*100:>6.1f}% "
          f"{rp_norm[idx]:>8.2f}x {tr_naive[idx]*100:>8.2f}% {tr_adjusted[idx]*100:>8.2f}% "
          f"${rev_naive[idx]:>8.0f}B ${rev_adjusted[idx]:>8.0f}B "
          f"+${rev_adjusted[idx]-rev_naive[idx]:>5.0f}B")

print(f"\n── KEY INSIGHT ──")
print(f"Naive model peak:    ${rev_naive.max():.0f}B at {years[np.argmax(rev_naive)]:.1f}")
print(f"Adjusted model peak: ${rev_adjusted.max():.0f}B at {years[np.argmax(rev_adjusted)]:.1f}")
print(f"Peak shift:          +${rev_adjusted.max()-rev_naive.max():.0f}B, "
      f"+{years[np.argmax(rev_adjusted)]-years[np.argmax(rev_naive)]:.1f} years later")
print(f"\nInverted-U still present? {rev_adjusted[-1] < rev_adjusted.max()}")
print(f"But decline is much softer: 2035 rev is ${rev_adjusted[idx_2035]:.0f}B vs naive ${rev_naive[idx_2035]:.0f}B")
