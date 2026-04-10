from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

plt.rcParams['font.family'] = 'DejaVu Sans'
plt.rcParams['axes.unicode_minus'] = False

OUTPUT_DIR = Path(__file__).resolve().parent

# ══════════════════════════════════════════════════════════
# Reuse penetration model numbers
# ══════════════════════════════════════════════════════════
years = np.linspace(2023, 2035, 500)

# Displaced labor value ($B) — from previous model
def displaced_value(t):
    """Approximate total displaced labor value trajectory."""
    # Fitted from previous model output
    L, k, t0 = 8500, 0.45, 2028.0
    return L / (1 + np.exp(-k * (t - t0))) + 200

displaced = displaced_value(years)

# ══════════════════════════════════════════════════════════
# Value redistribution model
# ══════════════════════════════════════════════════════════
# Where does displaced labor value GO?
#
# 1. Consumer surplus (lower prices for services) — largest piece
# 2. Corporate profit (employers keep the savings)
# 3. LLM provider revenue
# 4. Application/platform layer revenue
# 5. Worker redeployment (displaced workers find new productive roles)
# 6. Frictional loss (unemployment, retraining costs, transition waste)

def consumer_surplus_share(t):
    """Starts low (firms capture early), grows as competition forces pass-through."""
    return 0.25 + 0.30 * (1 / (1 + np.exp(-0.5 * (t - 2028))))

def corporate_profit_share(t):
    """High early (firms pocket savings), declines as competition erodes advantage."""
    return 0.35 - 0.12 * (1 / (1 + np.exp(-0.5 * (t - 2028))))

def provider_rev_share(t):
    """Take rate — declining."""
    base = 0.06
    return np.maximum(base * np.exp(-0.22 * (t - 2024)), 0.008)

def app_platform_share(t):
    """Application layer captures value — grows then plateaus."""
    return 0.06 + 0.06 * (1 / (1 + np.exp(-0.6 * (t - 2027))))

def redeployment_share(t):
    """Workers finding new productive roles — slow start, accelerates."""
    return 0.10 + 0.10 * (1 / (1 + np.exp(-0.4 * (t - 2029))))

def friction_share(t):
    """Residual: unemployment, retraining, deadweight loss."""
    total_other = (consumer_surplus_share(t) + corporate_profit_share(t) +
                   provider_rev_share(t) + app_platform_share(t) + redeployment_share(t))
    return np.maximum(1.0 - total_other, 0.02)

# Compute all shares
share_stack = np.vstack([
    consumer_surplus_share(years),
    corporate_profit_share(years),
    provider_rev_share(years),
    app_platform_share(years),
    redeployment_share(years),
])
other_total = share_stack.sum(axis=0)
fr_share = np.maximum(1.0 - other_total, 0.02)
# Keep the stack internally consistent when the 2% friction floor would push totals above 100%.
overflow = other_total + fr_share > 1.0
share_stack[:, overflow] *= (1.0 - fr_share[overflow]) / other_total[overflow]
fr_share = 1.0 - share_stack.sum(axis=0)

cs = share_stack[0] * displaced
cp = share_stack[1] * displaced
pr = share_stack[2] * displaced
ap = share_stack[3] * displaced
rd = share_stack[4] * displaced
fr = fr_share * displaced

# ══════════════════════════════════════════════════════════
# Labor market dynamics
# ══════════════════════════════════════════════════════════
total_knowledge_workers = 437  # M
global_labor_force = 3500  # M (total global labor force)

# Displacement doesn't mean all fired — it means labor value equivalent
# Actual job losses = displaced_value × "hard displacement ratio" / avg_comp
# Many workers are augmented (do more with AI), some are fully displaced

def hard_displacement_ratio(t):
    """Fraction of displaced value that is actual job elimination vs augmentation."""
    # Early: mostly augmentation; later: more hard displacement as capabilities grow
    return 0.20 + 0.25 * (1 / (1 + np.exp(-0.5 * (t - 2028))))

def new_jobs_created(t):
    """New jobs created by AI economy (AI ops, prompt eng, AI safety, new services)."""
    # Grows as ecosystem matures
    return 5 + 35 * (1 / (1 + np.exp(-0.6 * (t - 2028))))  # millions

hard_ratio = hard_displacement_ratio(years)
avg_comp_global = 50  # $k weighted avg for displaced roles
jobs_displaced = displaced * hard_ratio / avg_comp_global  # millions
jobs_new = new_jobs_created(years)
net_displacement = jobs_displaced - jobs_new

# ══════════════════════════════════════════════════════════
# GDP and macro effects
# ══════════════════════════════════════════════════════════
global_gdp_base = 105000  # $B in 2024
gdp_growth_base = 0.028   # baseline 2.8% real growth

# AI contribution to GDP growth:
# = productivity gain (displaced value × efficiency multiplier) - friction loss
def ai_gdp_contribution(t):
    """Additional GDP from AI productivity ($B/year)."""
    d = displaced_value(t)
    # Not all displacement is net GDP gain — some is just redistribution
    # Net productivity boost ≈ 40-60% of displaced value (rest is redistribution + friction)
    efficiency_mult = 0.45 + 0.10 * (1 / (1 + np.exp(-0.5 * (t - 2028))))
    friction_drag = 0.08 - 0.03 * (1 / (1 + np.exp(-0.5 * (t - 2029))))
    return d * (efficiency_mult - friction_drag)

ai_gdp = ai_gdp_contribution(years)
baseline_gdp = global_gdp_base * np.exp(gdp_growth_base * (years - 2024))
# GDP is already an annual flow, so add the year's AI increment directly
# instead of integrating it as if it were a stock.
augmented_gdp = baseline_gdp + ai_gdp

# GDP growth rate
dt = years[1] - years[0]
baseline_growth = np.gradient(baseline_gdp, dt) / baseline_gdp * 100
augmented_growth = np.gradient(augmented_gdp, dt) / augmented_gdp * 100

# ══════════════════════════════════════════════════════════
# Capital vs Labor income share
# ══════════════════════════════════════════════════════════
# Global labor share has been ~55-57% of GDP, declining since 1980s
labor_share_baseline = 0.565 - 0.001 * (years - 2024)  # slow baseline decline
# AI accelerates the shift: corporate profit + provider/platform rev goes to capital
capital_shift = (cp + pr + ap) / baseline_gdp
labor_share_ai = labor_share_baseline - capital_shift * 0.7  # 70% of shift is net capital gain

# ══════════════════════════════════════════════════════════
# BPO / Developing economy impact
# ══════════════════════════════════════════════════════════
india_it_services = 250  # $B baseline
philippines_bpo = 38
# These are heavily exposed to Tier 1-2 categories
bpo_penetration = 0.80 / (1 + np.exp(-0.7 * (years - 2027.5)))
india_it_impact = india_it_services * bpo_penetration * 0.6  # 60% of services vulnerable
phil_bpo_impact = philippines_bpo * bpo_penetration * 0.7

# ══════════════════════════════════════════════════════════
# Gini coefficient proxy
# ══════════════════════════════════════════════════════════
gini_baseline = 0.70  # global Gini ~0.70
# AI increases inequality through capital concentration but
# consumer surplus (cheaper services) partially offsets for consumers
gini_ai = gini_baseline + 0.025 * (1 / (1 + np.exp(-0.5 * (years - 2028)))) \
          - 0.008 * (1 / (1 + np.exp(-0.4 * (years - 2030))))  # partial offset from cheaper services

# ══════════════════════════════════════════════════════════
# VISUALIZATION
# ══════════════════════════════════════════════════════════
fig = plt.figure(figsize=(24, 36))
fig.patch.set_facecolor('#0d1117')
fig.suptitle('Macroeconomic Impact of LLM Labor Displacement (2023-2035)',
             fontsize=22, fontweight='bold', color='white', y=0.99)

# ── Panel 1: Value Redistribution Waterfall ──
ax1 = fig.add_subplot(6, 1, 1)
ax1.set_facecolor('#161b22')

stack_data = [cs, cp, rd, ap, pr, fr]
stack_labels = ['Consumer Surplus\n(lower service prices)',
                'Corporate Profit\n(employer savings)',
                'Worker Redeployment\n(new productive roles)',
                'App/Platform Layer\n(Cursor, SaaS, etc.)',
                'LLM Provider Revenue\n(OpenAI, Anthropic, etc.)',
                'Frictional Loss\n(unemployment, retraining)']
stack_colors = ['#58a6ff', '#3fb950', '#a371f7', '#f0883e', '#f97583', '#8b949e']

ax1.stackplot(years, *stack_data, labels=stack_labels, colors=stack_colors, alpha=0.85)
ax1.plot(years, displaced, color='white', linewidth=2.5, linestyle='--',
         label='Total Displaced Value', alpha=0.9)

ax1.set_ylabel('$B / year', color='white', fontsize=13)
ax1.set_title('Where Does Displaced Labor Value Go?',
              color='white', fontsize=16, pad=10)
ax1.set_xlim(2023, 2035)
ax1.legend(loc='upper left', ncol=3, fontsize=9.5, facecolor='#21262d',
           edgecolor='#30363d', labelcolor='white')
ax1.tick_params(colors='#8b949e')
ax1.grid(True, alpha=0.15, color='#8b949e')
for spine in ax1.spines.values():
    spine.set_color('#30363d')

# Annotate key year
idx_2030 = np.argmin(np.abs(years - 2030))
for i, (data, label_short) in enumerate(zip(
    [cs, cp, rd, ap, pr, fr],
    ['Consumer\n${:.0f}B', 'Corp\n${:.0f}B', 'Redeploy\n${:.0f}B',
     'App/Plat\n${:.0f}B', 'Provider\n${:.0f}B', 'Friction\n${:.0f}B'])):
    pass  # skip cluttered annotations

# ── Panel 2: Labor Market — Jobs Displaced vs Created ──
ax2 = fig.add_subplot(6, 1, 2)
ax2.set_facecolor('#161b22')

ax2.fill_between(years, 0, jobs_displaced, alpha=0.4, color='#f97583',
                 label='Jobs Displaced (hard displacement)')
ax2.fill_between(years, 0, jobs_new, alpha=0.4, color='#3fb950',
                 label='New Jobs Created (AI economy)')
ax2.plot(years, jobs_displaced, color='#f97583', linewidth=2.5)
ax2.plot(years, jobs_new, color='#3fb950', linewidth=2.5)
ax2.plot(years, net_displacement, color='#ffd33d', linewidth=2.5, linestyle='--',
         label='Net Displacement')

ax2.axhline(y=0, color='#8b949e', linewidth=0.8)
ax2.axvline(x=2026.3, color='#8b949e', linestyle='--', alpha=0.5)

# Annotate peak net displacement
peak_idx = np.argmax(net_displacement)
ax2.annotate(f'Peak net gap: {net_displacement[peak_idx]:.0f}M jobs\n({years[peak_idx]:.1f})',
             xy=(years[peak_idx], net_displacement[peak_idx]),
             xytext=(years[peak_idx]+1.5, net_displacement[peak_idx]+5),
             color='#ffd33d', fontsize=11, fontweight='bold',
             arrowprops=dict(arrowstyle='->', color='#ffd33d'))

ax2.set_ylabel('Million Jobs', color='white', fontsize=13)
ax2.set_title('Labor Market: Displacement vs Creation',
              color='white', fontsize=16, pad=10)
ax2.set_xlim(2023, 2035)
ax2.legend(loc='upper left', fontsize=11, facecolor='#21262d',
           edgecolor='#30363d', labelcolor='white')
ax2.tick_params(colors='#8b949e')
ax2.grid(True, alpha=0.15, color='#8b949e')
for spine in ax2.spines.values():
    spine.set_color('#30363d')

# ── Panel 3: GDP Impact ──
ax3 = fig.add_subplot(6, 1, 3)
ax3.set_facecolor('#161b22')

ax3.plot(years, baseline_growth, color='#8b949e', linewidth=2, linestyle='--',
         label='Baseline GDP Growth')
ax3.plot(years, augmented_growth, color='#58a6ff', linewidth=2.5,
         label='AI-Augmented GDP Growth')
ax3.fill_between(years, baseline_growth, augmented_growth,
                 where=augmented_growth > baseline_growth,
                 alpha=0.3, color='#58a6ff', label='AI Productivity Boost')
ax3.fill_between(years, baseline_growth, augmented_growth,
                 where=augmented_growth <= baseline_growth,
                 alpha=0.3, color='#f97583', label='Transition Drag')

ax3.axvline(x=2026.3, color='#8b949e', linestyle='--', alpha=0.5)
ax3.set_ylabel('GDP Growth Rate (%)', color='white', fontsize=13)
ax3.set_title('Global GDP Growth: Baseline vs AI-Augmented',
              color='white', fontsize=16, pad=10)
ax3.set_xlim(2023, 2035)
ax3.set_ylim(1.5, 6.0)
ax3.legend(loc='upper right', fontsize=11, facecolor='#21262d',
           edgecolor='#30363d', labelcolor='white')
ax3.tick_params(colors='#8b949e')
ax3.grid(True, alpha=0.15, color='#8b949e')
for spine in ax3.spines.values():
    spine.set_color('#30363d')

# ── Panel 4: Capital vs Labor Share ──
ax4 = fig.add_subplot(6, 1, 4)
ax4.set_facecolor('#161b22')

ax4.plot(years, labor_share_baseline * 100, color='#8b949e', linewidth=2,
         linestyle='--', label='Baseline Labor Share')
ax4.plot(years, labor_share_ai * 100, color='#f97583', linewidth=2.5,
         label='AI-Adjusted Labor Share')
ax4.fill_between(years, labor_share_ai * 100, labor_share_baseline * 100,
                 alpha=0.3, color='#f97583')

# Annotate the gap
idx_2030 = np.argmin(np.abs(years - 2030))
gap_2030 = (labor_share_baseline[idx_2030] - labor_share_ai[idx_2030]) * 100
ax4.annotate(f'2030 gap: -{gap_2030:.1f}pp\n(~${gap_2030/100 * baseline_gdp[idx_2030]:.0f}B shift\nfrom labor to capital)',
             xy=(2030, labor_share_ai[idx_2030] * 100),
             xytext=(2031.5, labor_share_ai[idx_2030] * 100 - 1.5),
             color='#f97583', fontsize=11, fontweight='bold',
             arrowprops=dict(arrowstyle='->', color='#f97583'))

ax4.set_ylabel('Labor Share of GDP (%)', color='white', fontsize=13)
ax4.set_title('Capital vs Labor: Income Share Shift',
              color='white', fontsize=16, pad=10)
ax4.set_xlim(2023, 2035)
ax4.legend(loc='lower left', fontsize=11, facecolor='#21262d',
           edgecolor='#30363d', labelcolor='white')
ax4.tick_params(colors='#8b949e')
ax4.grid(True, alpha=0.15, color='#8b949e')
for spine in ax4.spines.values():
    spine.set_color('#30363d')

# ── Panel 5: BPO / Developing Economy Impact ──
ax5 = fig.add_subplot(6, 1, 5)
ax5.set_facecolor('#161b22')

ax5.fill_between(years, india_it_impact, alpha=0.5, color='#f0883e',
                 label=f'India IT Services Impact (from ${india_it_services}B base)')
ax5.fill_between(years, phil_bpo_impact, alpha=0.5, color='#a371f7',
                 label=f'Philippines BPO Impact (from ${philippines_bpo}B base)')
ax5.plot(years, india_it_impact, color='#f0883e', linewidth=2.5)
ax5.plot(years, phil_bpo_impact, color='#a371f7', linewidth=2.5)

ax5.axvline(x=2026.3, color='#8b949e', linestyle='--', alpha=0.5)

idx_2028 = np.argmin(np.abs(years - 2028))
ax5.annotate(f'2028: India loses ~${india_it_impact[idx_2028]:.0f}B\n({india_it_impact[idx_2028]/india_it_services*100:.0f}% of IT services)',
             xy=(2028, india_it_impact[idx_2028]),
             xytext=(2029, india_it_impact[idx_2028] + 15),
             color='#f0883e', fontsize=11, fontweight='bold',
             arrowprops=dict(arrowstyle='->', color='#f0883e'))

ax5.set_ylabel('Revenue at Risk ($B/yr)', color='white', fontsize=13)
ax5.set_title('Developing Economy Exposure: BPO/IT Services Disruption',
              color='white', fontsize=16, pad=10)
ax5.set_xlim(2023, 2035)
ax5.legend(loc='upper left', fontsize=11, facecolor='#21262d',
           edgecolor='#30363d', labelcolor='white')
ax5.tick_params(colors='#8b949e')
ax5.grid(True, alpha=0.15, color='#8b949e')
for spine in ax5.spines.values():
    spine.set_color('#30363d')

# ── Panel 6: Inequality (Gini) ──
ax6 = fig.add_subplot(6, 1, 6)
ax6.set_facecolor('#161b22')

ax6.plot(years, gini_baseline * np.ones_like(years), color='#8b949e',
         linewidth=2, linestyle='--', label='Baseline Global Gini')
ax6.plot(years, gini_ai, color='#ffd33d', linewidth=2.5,
         label='AI-Adjusted Gini')
ax6.fill_between(years, gini_baseline, gini_ai,
                 where=gini_ai > gini_baseline,
                 alpha=0.3, color='#ffd33d')

ax6.set_ylabel('Gini Coefficient', color='white', fontsize=13)
ax6.set_xlabel('Year', color='white', fontsize=13)
ax6.set_title('Global Inequality Trajectory',
              color='white', fontsize=16, pad=10)
ax6.set_xlim(2023, 2035)
ax6.set_ylim(0.68, 0.73)
ax6.legend(loc='upper left', fontsize=11, facecolor='#21262d',
           edgecolor='#30363d', labelcolor='white')
ax6.tick_params(colors='#8b949e')
ax6.grid(True, alpha=0.15, color='#8b949e')
for spine in ax6.spines.values():
    spine.set_color('#30363d')

plt.tight_layout(rect=[0, 0, 1, 0.97])
plt.savefig(OUTPUT_DIR / 'economic_impact.png', dpi=140,
            facecolor='#0d1117', bbox_inches='tight')
print("Economic impact chart saved.")

# ══════════════════════════════════════════════════════════
# Print key numbers
# ══════════════════════════════════════════════════════════
print(f"\n{'='*80}")
print("KEY ECONOMIC INDICATORS")
print(f"{'='*80}")
for ky in [2024, 2026, 2028, 2030, 2032, 2035]:
    idx = np.argmin(np.abs(years - ky))
    print(f"\n── {ky} ──")
    print(f"  Displaced labor value:     ${displaced[idx]:,.0f}B")
    print(f"  Consumer surplus:          ${cs[idx]:,.0f}B  ({cs[idx]/displaced[idx]*100:.0f}%)")
    print(f"  Corporate profit gain:     ${cp[idx]:,.0f}B  ({cp[idx]/displaced[idx]*100:.0f}%)")
    print(f"  Worker redeployment:       ${rd[idx]:,.0f}B  ({rd[idx]/displaced[idx]*100:.0f}%)")
    print(f"  App/platform revenue:      ${ap[idx]:,.0f}B  ({ap[idx]/displaced[idx]*100:.0f}%)")
    print(f"  LLM provider revenue:      ${pr[idx]:,.0f}B  ({pr[idx]/displaced[idx]*100:.0f}%)")
    print(f"  Frictional loss:           ${fr[idx]:,.0f}B  ({fr[idx]/displaced[idx]*100:.0f}%)")
    print(f"  Jobs hard-displaced:       {jobs_displaced[idx]:,.0f}M")
    print(f"  New jobs created:          {jobs_new[idx]:,.0f}M")
    print(f"  Net displacement:          {net_displacement[idx]:,.0f}M")
    print(f"  AI GDP boost:              {(augmented_growth[idx]-baseline_growth[idx]):+.2f}pp")
    print(f"  Labor share shift:         {(labor_share_ai[idx]-labor_share_baseline[idx])*100:+.2f}pp")
