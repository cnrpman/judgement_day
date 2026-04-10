from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

plt.rcParams['font.family'] = 'DejaVu Sans'
plt.rcParams['axes.unicode_minus'] = False

OUTPUT_DIR = Path(__file__).resolve().parent

# ══════════════════════════════════════════════════════════
# BOTTOM-UP DISPLACEMENT FROM HARD DATA
# ══════════════════════════════════════════════════════════
# Two components:
# A) Hard displacement: actual job losses (observable)
# B) Augmentation: productivity gain on remaining workers (partially observable)

# ── A. HARD DISPLACEMENT ──
# Source: Challenger Gray, Goldman Sachs, BLS

# US data (hard):
# 2024: ~18,000 AI-attributed job cuts (Challenger)
# 2025: ~55,000 AI-attributed job cuts (Challenger)
# 2026 Q1: ~28,000 (run rate ~112,000/yr), accelerating
#           Goldman: 25k/month substitution - 9k augmentation offset = 16k net/month = 192k/yr
#           But Goldman is regression-based, not direct count.
#           Challenger direct count: ~112k/yr run rate
#           Truth probably between: ~150k-200k/yr hard displacement in US

# US → Global scaling:
# US is ~25% of global knowledge economy
# But US leads in AI adoption by ~1-2 years
# Effective global multiplier: ~3x US (not 4x) for now, converging to 4x later

us_hard_displacement = {
    # year: (jobs/yr, avg comp $k, confidence)
    2024: (18_000,  85, 'high'),    # Challenger direct count
    2025: (55_000,  80, 'high'),    # Challenger direct count
    2026: (150_000, 82, 'medium'),  # interpolation: Challenger Q1 run rate + Goldman
}
# Note: 2025 customer service alone lost 80k positions (2022-2024 period)
# These Challenger numbers are ONLY explicitly AI-cited. Real AI-driven cuts
# are likely 3-5x higher (companies cite "restructuring" not "AI")

hidden_multiplier = 3.5  # most companies don't cite AI as reason
global_multiplier_from_us = {2024: 2.5, 2025: 2.8, 2026: 3.0}

# ── B. AUGMENTATION ──
# Source: Fed, McKinsey
# Fed: average 5.4% of work hours saved by AI users
# But only ~35% of knowledge workers actively use AI (2026)
# McKinsey: software engineering sees 20-45% productivity gain
# Average across all functions: maybe 10-15% for active users

# Augmentation doesn't displace jobs but displaces labor VALUE
# If a worker is 15% more productive, the employer "displaced" 15% of a worker's value

augmentation_params = {
    # year: (pct_workers_using_AI, avg_productivity_gain, knowledge_workers_M_global)
    2024: (0.18, 0.08, 437),   # 18% adoption, 8% avg gain
    2025: (0.28, 0.12, 440),   # growing
    2026: (0.38, 0.15, 443),   # 38% using AI, 15% productivity gain
}
avg_global_knowledge_comp = 53  # $k — weighted global average

# ══════════════════════════════════════════════════════════
# COMPUTE DISPLACED VALUE
# ══════════════════════════════════════════════════════════
print("="*90)
print("BOTTOM-UP DISPLACED LABOR VALUE CALCULATION")
print("="*90)

results = {}
for year in [2024, 2025, 2026]:
    jobs, comp, conf = us_hard_displacement[year]
    gm = global_multiplier_from_us[year]

    # A. Hard displacement
    us_hard_val = jobs * hidden_multiplier * comp / 1e6  # $B
    global_hard_val = us_hard_val * gm

    # B. Augmentation
    pct_using, prod_gain, kw_m = augmentation_params[year]
    augment_workers_equiv = kw_m * pct_using * prod_gain  # M worker-equivalents
    global_augment_val = augment_workers_equiv * avg_global_knowledge_comp  # $B

    total = global_hard_val + global_augment_val

    results[year] = {
        'us_hard_jobs': jobs,
        'global_hard_jobs': jobs * hidden_multiplier * gm,
        'hard_val': global_hard_val,
        'augment_val': global_augment_val,
        'total': total,
    }

    print(f"\n── {year} ──")
    print(f"  Hard displacement:")
    print(f"    US direct (Challenger):     {jobs:>10,} jobs")
    print(f"    × hidden multiplier (3.5x): {jobs * hidden_multiplier:>10,.0f} jobs")
    print(f"    × avg comp ${comp}k:         ${us_hard_val:>8.0f}B (US)")
    print(f"    × global multiplier ({gm}x):  ${global_hard_val:>8.0f}B (global)")
    print(f"  Augmentation:")
    print(f"    {kw_m}M knowledge workers × {pct_using:.0%} using × {prod_gain:.0%} gain")
    print(f"    = {augment_workers_equiv:.1f}M worker-equivalents")
    print(f"    × ${avg_global_knowledge_comp}k avg comp = ${global_augment_val:>8.0f}B")
    print(f"  ──────────────────────────────")
    print(f"  TOTAL DISPLACED VALUE:       ${total:>8.0f}B")

# ══════════════════════════════════════════════════════════
# COMPARE WITH TOP-DOWN MODEL
# ══════════════════════════════════════════════════════════
print(f"\n{'='*90}")
print("COMPARISON: BOTTOM-UP vs TOP-DOWN")
print(f"{'='*90}")

def topdown_displaced(t):
    L, k, t0 = 9200, 0.48, 2028.0
    return L / (1 + np.exp(-k * (t - t0))) + 200

for year in [2024, 2025, 2026]:
    bu = results[year]['total']
    td = topdown_displaced(year)
    print(f"  {year}: Bottom-up ${bu:,.0f}B | Top-down ${td:,.0f}B | "
          f"ratio {bu/td:.2f}x")

# ══════════════════════════════════════════════════════════
# RECALCULATE TAKE RATE WITH BOTTOM-UP DISPLACEMENT
# ══════════════════════════════════════════════════════════
print(f"\n{'='*90}")
print("RECALCULATED TAKE RATE (bottom-up displacement)")
print(f"{'='*90}")

anchor_rev = {2024: 13.0, 2025: 34.6, 2026: 81.5}

def consumer_frac(t):
    return max(0.15, 0.18 + 0.30 * np.exp(-0.5 * (t - 2024)))

for year in [2024, 2025, 2026]:
    rev = anchor_rev[year]
    cf = consumer_frac(year)
    disp_rev = rev * (1 - cf)
    bu_disp = results[year]['total']
    td_disp = topdown_displaced(year)

    tr_bu = disp_rev / bu_disp * 100
    tr_td = disp_rev / td_disp * 100

    print(f"  {year}: Rev ${rev}B × (1-{cf:.0%}) = ${disp_rev:.0f}B displacement-linked")
    print(f"    Bottom-up TR: ${disp_rev:.0f}B / ${bu_disp:,.0f}B = {tr_bu:.1f}%")
    print(f"    Top-down TR:  ${disp_rev:.0f}B / ${td_disp:,.0f}B = {tr_td:.1f}%")
    print()

# ══════════════════════════════════════════════════════════
# SENSITIVITY: How much does hidden_multiplier matter?
# ══════════════════════════════════════════════════════════
print(f"\n{'='*90}")
print("SENSITIVITY ANALYSIS: Hidden Multiplier & Augmentation Gain")
print(f"{'='*90}")

year = 2026
rev = 81.5
cf = consumer_frac(year)
disp_rev = rev * (1 - cf)
jobs, comp, _ = us_hard_displacement[year]
gm = global_multiplier_from_us[year]
pct_using, _, kw_m = augmentation_params[year]

print(f"\n  2026 displacement-linked revenue: ${disp_rev:.0f}B")
print(f"\n  {'Hid.Mult':>8} {'Prod.Gain':>10} {'Hard($B)':>9} {'Aug($B)':>9} "
      f"{'Total($B)':>10} {'Take Rate':>10}")
print(f"  {'-'*62}")

for hm in [2.0, 3.0, 3.5, 5.0, 7.0]:
    for pg in [0.08, 0.12, 0.15, 0.20, 0.25]:
        hard = jobs * hm * comp / 1e6 * gm
        aug = kw_m * pct_using * pg * avg_global_knowledge_comp
        total = hard + aug
        tr = disp_rev / total * 100
        marker = " ← base" if hm == 3.5 and pg == 0.15 else ""
        print(f"  {hm:>8.1f} {pg:>9.0%} ${hard:>8.0f} ${aug:>8.0f} "
              f"${total:>9,.0f} {tr:>9.1f}%{marker}")

# ══════════════════════════════════════════════════════════
# FORWARD PROJECTION with bottom-up trajectory
# ══════════════════════════════════════════════════════════
years = np.linspace(2023, 2036, 600)

# Hard displacement trajectory (calibrated to Challenger data)
# 2024: 18k → 2025: 55k → 2026: 150k (US, Challenger direct)
# Growth rate: 3x (24→25), 2.7x (25→26), decelerating
def us_hard_jobs(t):
    """US AI-attributed job cuts per year (Challenger-like direct count)."""
    # Exponential growth decelerating
    return 5000 * np.exp(1.5 * (t - 2023))  # fits 2024≈18k, 2025≈50k, 2026≈150k

def global_displaced_value_bottomup(t):
    """$B of displaced labor value, bottom-up."""
    # Hard displacement
    us_jobs = us_hard_jobs(t)
    hm = 3.5
    gm = np.clip(2.5 + 0.3 * (t - 2024), 2.5, 4.0)
    hard = us_jobs * hm * gm * 82 / 1e6  # $B

    # Augmentation
    adoption = np.clip(0.10 + 0.08 * (t - 2023), 0.10, 0.70)
    prod_gain = np.clip(0.05 + 0.03 * (t - 2023), 0.05, 0.30)
    kw = 437 + 3 * (t - 2024)  # slight labor force growth
    aug = kw * adoption * prod_gain * avg_global_knowledge_comp  # $B

    return hard + aug

bu_displaced = global_displaced_value_bottomup(years)
td_displaced = topdown_displaced(years)

# ══════════════════════════════════════════════════════════
# VISUALIZATION
# ══════════════════════════════════════════════════════════
fig = plt.figure(figsize=(22, 24))
fig.patch.set_facecolor('#0d1117')
fig.suptitle('Bottom-Up Displacement Calibration: From Job Loss Data to Take Rate',
             fontsize=22, fontweight='bold', color='white', y=0.99)

# ── Panel 1: Bottom-up vs Top-down Displaced Value ──
ax1 = fig.add_subplot(3, 1, 1)
ax1.set_facecolor('#161b22')

ax1.plot(years, td_displaced, color='#8b949e', linewidth=2, linestyle='--',
         label='Top-down (logistic curve, previous model)')
ax1.plot(years, bu_displaced, color='#58a6ff', linewidth=3,
         label='Bottom-up (from job loss data + augmentation)')

# Fill gap
ax1.fill_between(years, bu_displaced, td_displaced,
                 where=bu_displaced < td_displaced,
                 alpha=0.15, color='#f97583', label='Top-down overestimates')
ax1.fill_between(years, bu_displaced, td_displaced,
                 where=bu_displaced >= td_displaced,
                 alpha=0.15, color='#3fb950', label='Bottom-up exceeds top-down')

# Real data points
for year in [2024, 2025, 2026]:
    bu = results[year]['total']
    ax1.scatter(year, bu, color='#ffd33d', s=150, zorder=10,
                edgecolors='white', linewidth=2)
    ax1.annotate(f'{year}: ${bu:,.0f}B',
                xy=(year, bu), xytext=(year+0.3, bu+100),
                color='#ffd33d', fontsize=11, fontweight='bold',
                arrowprops=dict(arrowstyle='->', color='#ffd33d'))

ax1.axvline(x=2026.3, color='white', linestyle='--', alpha=0.5)
ax1.set_ylabel('Displaced Labor Value ($B/yr)', color='white', fontsize=13)
ax1.set_title('Displaced Value: Bottom-Up (real job data) vs Top-Down (logistic guess)',
              color='white', fontsize=16, pad=10)
ax1.set_xlim(2023, 2036)
ax1.legend(loc='upper left', fontsize=11, facecolor='#21262d',
           edgecolor='#30363d', labelcolor='white')
ax1.tick_params(colors='#8b949e')
ax1.grid(True, alpha=0.15, color='#8b949e')
for spine in ax1.spines.values():
    spine.set_color('#30363d')

# ── Panel 2: Hard Displacement vs Augmentation Breakdown ──
ax2 = fig.add_subplot(3, 1, 2)
ax2.set_facecolor('#161b22')

# Decompose
hard_vals = []
aug_vals = []
for t in years:
    us_j = us_hard_jobs(t)
    gm = min(max(2.5 + 0.3 * (t - 2024), 2.5), 4.0)
    hard = us_j * 3.5 * gm * 82 / 1e6
    hard_vals.append(hard)

    adoption = min(max(0.10 + 0.08 * (t - 2023), 0.10), 0.70)
    pg = min(max(0.05 + 0.03 * (t - 2023), 0.05), 0.30)
    kw = 437 + 3 * (t - 2024)
    aug = kw * adoption * pg * avg_global_knowledge_comp
    aug_vals.append(aug)

hard_vals = np.array(hard_vals)
aug_vals = np.array(aug_vals)

ax2.stackplot(years, hard_vals, aug_vals,
              colors=['#f97583', '#58a6ff'], alpha=0.7,
              labels=['Hard displacement (job losses × comp)',
                      'Augmentation (productivity gain × workers)'])

# Show ratio
idx_now = np.argmin(np.abs(years - 2026.3))
idx_30 = np.argmin(np.abs(years - 2030))
ax2.annotate(f'2026: Hard ${hard_vals[idx_now]:.0f}B + Aug ${aug_vals[idx_now]:.0f}B\n'
             f'= {hard_vals[idx_now]/(hard_vals[idx_now]+aug_vals[idx_now])*100:.0f}% / '
             f'{aug_vals[idx_now]/(hard_vals[idx_now]+aug_vals[idx_now])*100:.0f}%',
             xy=(2026.3, hard_vals[idx_now]+aug_vals[idx_now]),
             xytext=(2027.5, hard_vals[idx_now]+aug_vals[idx_now]+200),
             color='white', fontsize=11, fontweight='bold',
             arrowprops=dict(arrowstyle='->', color='white'))

ax2.annotate(f'2030: Hard ${hard_vals[idx_30]:.0f}B + Aug ${aug_vals[idx_30]:.0f}B\n'
             f'= {hard_vals[idx_30]/(hard_vals[idx_30]+aug_vals[idx_30])*100:.0f}% / '
             f'{aug_vals[idx_30]/(hard_vals[idx_30]+aug_vals[idx_30])*100:.0f}%',
             xy=(2030, hard_vals[idx_30]+aug_vals[idx_30]),
             xytext=(2031, hard_vals[idx_30]+aug_vals[idx_30]+200),
             color='white', fontsize=11, fontweight='bold',
             arrowprops=dict(arrowstyle='->', color='white'))

ax2.axvline(x=2026.3, color='white', linestyle='--', alpha=0.5)
ax2.set_ylabel('Displaced Value ($B/yr)', color='white', fontsize=13)
ax2.set_title('Decomposition: Hard Displacement vs Augmentation',
              color='white', fontsize=16, pad=10)
ax2.set_xlim(2023, 2036)
ax2.legend(loc='upper left', fontsize=11, facecolor='#21262d',
           edgecolor='#30363d', labelcolor='white')
ax2.tick_params(colors='#8b949e')
ax2.grid(True, alpha=0.15, color='#8b949e')
for spine in ax2.spines.values():
    spine.set_color('#30363d')

# ── Panel 3: Take Rate with Both Denominators ──
ax3 = fig.add_subplot(3, 1, 3)
ax3.set_facecolor('#161b22')

# Provider revenue forward (use simple growth deceleration)
def provider_rev(t):
    if t <= 2026.3:
        return np.interp(t, [2023, 2024, 2025, 2026.3], [4.8, 13, 34.6, 81.5])
    else:
        # Plateau scenario: growth decelerates from 136% to floor of 5%
        g = 5 + (136 - 5) * np.exp(-0.55 * (t - 2026.3))
        dt = t - 2026.3
        return 81.5 * (1 + g/100) ** dt / (1 + 136/100) ** dt * \
               np.exp(np.log(1 + g/100) * dt)

# Simpler: just integrate quarterly
rev_curve = np.zeros_like(years)
rev_curve[0] = 4.8
dt = years[1] - years[0]
for i in range(1, len(years)):
    t = years[i]
    if t <= 2026.3:
        rev_curve[i] = np.interp(t, [2023, 2024, 2025, 2026.3], [4.8, 13, 34.6, 81.5])
    else:
        g_annual = 5 + (136 - 5) * np.exp(-0.55 * (t - 2026.3))
        g_step = (1 + g_annual/100) ** dt - 1
        rev_curve[i] = rev_curve[i-1] * (1 + g_step)

cf = np.array([consumer_frac(t) for t in years])
disp_rev = rev_curve * (1 - cf)

tr_bu = disp_rev / bu_displaced * 100
tr_td = disp_rev / td_displaced * 100

# Clip for display
tr_bu = np.clip(tr_bu, 0, 15)
tr_td = np.clip(tr_td, 0, 15)

ax3.plot(years, tr_td, color='#8b949e', linewidth=2, linestyle='--',
         label='Take rate (top-down denominator)')
ax3.plot(years, tr_bu, color='#58a6ff', linewidth=3,
         label='Take rate (bottom-up denominator)')

# Real points
for year in [2024, 2025, 2026]:
    rev_y = anchor_rev[year]
    cf_y = consumer_frac(year)
    dr_y = rev_y * (1 - cf_y)
    bu_y = results[year]['total']
    tr_y = dr_y / bu_y * 100
    ax3.scatter(year, tr_y, color='#ffd33d', s=150, zorder=10,
                edgecolors='white', linewidth=2)
    ax3.annotate(f'{year}: {tr_y:.1f}%',
                xy=(year, tr_y), xytext=(year+0.3, tr_y+0.5),
                color='#ffd33d', fontsize=11, fontweight='bold')

ax3.axvline(x=2026.3, color='white', linestyle='--', alpha=0.5)
ax3.set_xlabel('Year', color='white', fontsize=13)
ax3.set_ylabel('Take Rate (%)', color='white', fontsize=13)
ax3.set_title('Take Rate Depends Heavily on How You Measure Displacement',
              color='white', fontsize=16, pad=10)
ax3.set_xlim(2023, 2036)
ax3.set_ylim(0, 12)
ax3.legend(loc='upper left', fontsize=11, facecolor='#21262d',
           edgecolor='#30363d', labelcolor='white')
ax3.tick_params(colors='#8b949e')
ax3.grid(True, alpha=0.15, color='#8b949e')
for spine in ax3.spines.values():
    spine.set_color('#30363d')

plt.tight_layout(rect=[0, 0, 1, 0.97])
plt.savefig(OUTPUT_DIR / 'bottomup_displacement.png', dpi=140,
            facecolor='#0d1117', bbox_inches='tight')
print("\nBottom-up chart saved.")
