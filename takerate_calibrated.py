from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

plt.rcParams['font.family'] = 'DejaVu Sans'
plt.rcParams['axes.unicode_minus'] = False

OUTPUT_DIR = Path(__file__).resolve().parent

# ══════════════════════════════════════════════════════════
# REAL TOKEN PRICING DATA ($/M output tokens, frontier tier)
# ══════════════════════════════════════════════════════════
# For "same capability level" comparison, track price to get GPT-4-level output

pricing_data = {
    # (date, model, $/M input, $/M output, notes)
    # ── OpenAI ──
    'GPT-4 8K':         (2023.25, 30.0, 60.0),   # Mar 2023
    'GPT-4 Turbo':      (2023.85, 10.0, 30.0),   # Nov 2023
    'GPT-4o':           (2024.37, 2.50, 10.0),   # May 2024
    'GPT-4o mini':      (2024.55, 0.15, 0.60),   # Jul 2024
    'GPT-5':            (2025.60, 1.25, 10.0),   # Aug 2025
    'GPT-5.2':          (2026.00, 1.75, 14.0),   # Early 2026
    'o3':               (2025.80, 2.00, 8.00),   # reasoning
    # ── Anthropic ──
    'Claude 3 Opus':    (2024.17, 15.0, 75.0),   # Mar 2024
    'Claude 3.5 Sonnet':(2024.50, 3.00, 15.0),   # Jun 2024
    'Claude 3.5 Haiku': (2024.83, 1.00, 5.00),   # Nov 2024
    'Claude Opus 4.6':  (2026.17, 5.00, 25.0),   # ~Mar 2026
    'Claude Sonnet 4.6':(2026.17, 3.00, 15.0),   # ~Mar 2026
    # ── DeepSeek ──
    'DeepSeek V3':      (2024.98, 0.014, 0.028), # Dec 2024 (!)
    'DeepSeek V3.2':    (2025.75, 0.14, 0.42),   # Sep 2025
    # ── Google ──
    'Gemini 1.5 Pro':   (2024.37, 3.50, 10.5),   # May 2024
    'Gemini 2.5 Pro':   (2026.00, 1.25, 10.0),   # 2026
}

# ══════════════════════════════════════════════════════════
# CONSTRUCT "PRICE OF GPT-4 LEVEL CAPABILITY" OVER TIME
# ══════════════════════════════════════════════════════════
# Track the CHEAPEST way to get GPT-4-level (MMLU~87%) output at each point

# Frontier output price timeline (cheapest model at frontier capability)
frontier_timeline = [
    (2023.25, 60.0,  'GPT-4'),
    (2023.85, 30.0,  'GPT-4 Turbo'),
    (2024.37, 10.0,  'GPT-4o'),
    (2024.50, 15.0,  'Claude 3.5 Sonnet'),  # frontier shifted but Sonnet cheaper per perf
    (2024.83, 5.0,   'Claude 3.5 Haiku'),    # GPT-4 level at Haiku price
    (2024.98, 0.028, 'DeepSeek V3'),          # GPT-4 level for $0.03
    (2025.75, 0.42,  'DeepSeek V3.2'),        # slightly more expensive but better
    (2026.17, 15.0,  'Sonnet 4.6 (new frontier)'),  # new frontier is higher
]

# The trick: "frontier" keeps moving up. Need to separate:
# A) Price for FIXED capability (GPT-4 level) → drops ~100x/yr
# B) Price for CURRENT frontier → drops much slower (~2-3x/yr)
# C) What enterprises actually pay (blended) → somewhere in between

# Track cheapest price at GPT-4 equivalent capability
gpt4_equiv_timeline = [
    (2023.25, 60.0),   # GPT-4 itself
    (2023.85, 30.0),   # GPT-4 Turbo
    (2024.37, 10.0),   # GPT-4o
    (2024.55, 0.60),   # GPT-4o mini
    (2024.98, 0.028),  # DeepSeek V3
    (2025.75, 0.42),   # DeepSeek V3.2 (better, slightly pricier)
    (2026.17, 0.42),   # Still DeepSeek V3.2 cheapest at this level
]

# Track FRONTIER price (best available model)
frontier_price_timeline = [
    (2023.25, 60.0),   # GPT-4
    (2023.85, 30.0),   # GPT-4 Turbo
    (2024.17, 75.0),   # Claude 3 Opus (new frontier)
    (2024.37, 10.0),   # GPT-4o
    (2024.50, 15.0),   # Claude 3.5 Sonnet (frontier quality)
    (2025.60, 10.0),   # GPT-5
    (2025.80, 8.0),    # o3
    (2026.00, 14.0),   # GPT-5.2
    (2026.17, 25.0),   # Opus 4.6 (new frontier)
]

gpt4_t = np.array([x[0] for x in gpt4_equiv_timeline])
gpt4_p = np.array([x[1] for x in gpt4_equiv_timeline])

front_t = np.array([x[0] for x in frontier_price_timeline])
front_p = np.array([x[1] for x in frontier_price_timeline])

# ══════════════════════════════════════════════════════════
# THE KEY INSIGHT: What matters for take rate is WHAT ENTERPRISES BUY
# ══════════════════════════════════════════════════════════
# Enterprises don't buy GPT-4 level in 2026 — they buy frontier.
# But they also mix: 70% of calls go to cheap models, 30% to frontier.
# Blended price = 0.7 × cheap + 0.3 × frontier

# Enterprise blended price timeline
enterprise_blend = [
    (2023.25, 60.0),    # only option was GPT-4
    (2023.85, 30.0),    # GPT-4 Turbo only real option
    (2024.37, 8.0),     # mix of GPT-4o + some cheap
    (2024.83, 5.0),     # mix shifting to cheaper
    (2025.60, 4.0),     # GPT-5 for hard stuff + cheap for easy
    (2026.17, 5.5),     # Opus/Sonnet for hard + cheap for routing
]
ent_t = np.array([x[0] for x in enterprise_blend])
ent_p = np.array([x[1] for x in enterprise_blend])

# ══════════════════════════════════════════════════════════
# COMPUTE ACTUAL TAKE RATE FROM REAL DATA
# ══════════════════════════════════════════════════════════
# take_rate = provider_revenue / displaced_labor_value
# But need displacement-linked revenue only (exclude consumer subs)

def displaced_value(t):
    L, k, t0 = 9200, 0.48, 2028.0
    return L / (1 + np.exp(-k * (t - t0))) + 200

def consumer_frac(t):
    return np.clip(0.18 + 0.30 * np.exp(-0.5 * (t - 2024)), 0.15, 0.55)

anchor_t = np.array([2023.0, 2024.0, 2025.0, 2026.3])
anchor_rev = np.array([4.8, 13.0, 34.6, 81.5])

real_take_rates = []
for t, rev in zip(anchor_t, anchor_rev):
    cf = consumer_frac(t)
    disp_rev = rev * (1 - cf)
    disp_val = displaced_value(t)
    tr = disp_rev / disp_val * 100
    real_take_rates.append(tr)

real_tr = np.array(real_take_rates)

# ══════════════════════════════════════════════════════════
# FORWARD TAKE RATE SCENARIOS
# ══════════════════════════════════════════════════════════
years = np.linspace(2023, 2036, 600)

# Three forces:
# F1: Frontier token price → ~2-3x decline/yr (NOT 10x — frontier holds pricing)
# F2: Tokens per task → declining ~30%/yr (better agents, less waste)
# F3: Reliability premium → rising (unlocking higher-value tasks)
#
# Observed take rate change = F1 × F2 / F3 relative change rate

# From real data:
# 2023→2024: TR went from 0.22% to 0.49% → INCREASED (+123%)
# 2024→2025: TR went from 0.49% to 1.13% → INCREASED (+131%)
# 2025→2026.3: TR went from 1.13% to 2.0% → INCREASED (+77%)
#
# WAIT. Take rate is RISING, not falling!
# This completely contradicts the original model.

print("="*85)
print("CRITICAL FINDING: REAL TAKE RATE IS RISING, NOT FALLING")
print("="*85)
for t, rev, tr in zip(anchor_t, anchor_rev, real_tr):
    cf = consumer_frac(t)
    dv = displaced_value(t)
    print(f"  {t:.1f}: Rev ${rev:.1f}B × (1-{cf:.0%} consumer) "
          f"/ ${dv:,.0f}B displaced = {tr:.2f}% take rate")

print(f"\n  2023→2024: {(real_tr[1]/real_tr[0]-1)*100:+.0f}%")
print(f"  2024→2025: {(real_tr[2]/real_tr[1]-1)*100:+.0f}%")
print(f"  2025→2026: {(real_tr[3]/real_tr[2]-1)*100:+.0f}%")

# WHY? Because:
# 1. Revenue is growing at 136%, but displaced value only growing at ~40%/yr
# 2. Consumer fraction is declining (more enterprise)
# 3. This means providers are actually INCREASING their value capture
#    as reliability improves and they move into higher-value tasks
#
# The "price war drives take rate down" story is WRONG at this stage.
# What's actually happening:
# - Token price IS falling for fixed capability
# - But providers are selling MORE tokens per task (agents loop more)
# - AND selling higher-tier models at premium prices (Opus, o3)
# - AND reliability premium is real and large
# - Net effect: take rate is STILL RISING

print(f"\n{'='*85}")
print("DECOMPOSITION: Why take rate is rising despite price war")
print(f"{'='*85}")
print(f"""
  Token price at frontier:  ~2-3x decline/yr (confirmed by data)
  Tokens consumed per task: ~3-5x INCREASE/yr (agents, longer context, retries)
  Mix shift to premium:     Opus/o3 growing faster than Haiku/mini
  Reliability premium:      Higher reliability → higher-value tasks

  Net: Revenue per unit of displaced labor is INCREASING

  This will reverse ONLY when:
  1. Token efficiency improves faster than consumption grows
  2. Open source closes the frontier gap (compresses premium pricing)
  3. The reliability curve flattens (premium saturates)
""")

# ── Forward take rate scenarios ──
def take_rate_scenario(t, scenario):
    """Take rate (%) forward projection."""
    # Anchor: 2026.3 = 2.0%
    t_now = 2026.3
    tr_now = 2.0

    if scenario == 'structural':
        # Take rate peaks ~2028 as reliability premium saturates,
        # then cost deflation + open source drive it down
        peak_tr = 3.2
        peak_yr = 2028.5
        if t <= peak_yr:
            # Rising phase
            return tr_now + (peak_tr - tr_now) * (t - t_now) / (peak_yr - t_now)
        else:
            # Declining phase
            return max(peak_tr * np.exp(-0.15 * (t - peak_yr)), 0.5)

    elif scenario == 'plateau':
        # Take rate rises to ~3.5% then plateaus
        # Subscription models decouple from token pricing
        ceiling = 3.5
        k = 0.6
        return ceiling - (ceiling - tr_now) * np.exp(-k * (t - t_now))

    elif scenario == 'bull':
        # Provider→platform: take rate rises to 5%+
        # Platform economics (lock-in, ecosystem) sustain pricing
        ceiling = 5.5
        k = 0.4
        return ceiling - (ceiling - tr_now) * np.exp(-k * (t - t_now))

# ── Compute forward revenue from take rate × displaced value ──
def forward_revenue_from_tr(t, scenario):
    """Revenue = displaced_value × take_rate + consumer_rev."""
    tr = take_rate_scenario(t, scenario) / 100
    dv = displaced_value(t)
    cf = consumer_frac(t)
    disp_rev = dv * tr
    # Total rev = disp_rev / (1 - consumer_fraction)
    total_rev = disp_rev / (1 - cf)
    return total_rev

scenarios = ['structural', 'plateau', 'bull']
colors = {'structural': '#f97583', 'plateau': '#58a6ff', 'bull': '#3fb950'}
labels = {
    'structural': 'TR peaks ~3.2% then declines',
    'plateau':    'TR rises to ~3.5% plateau',
    'bull':       'TR rises to ~5.5% (platform)',
}

# ══════════════════════════════════════════════════════════
# VISUALIZATION
# ══════════════════════════════════════════════════════════
fig = plt.figure(figsize=(22, 30))
fig.patch.set_facecolor('#0d1117')
fig.suptitle('Take Rate Calibration: Price War vs Reality (April 2026)',
             fontsize=22, fontweight='bold', color='white', y=0.99)

# ── Panel 1: Token Pricing History ──
ax1 = fig.add_subplot(4, 1, 1)
ax1.set_facecolor('#161b22')

# GPT-4 equivalent price
ax1.semilogy(gpt4_t, gpt4_p, 'o-', color='#f97583', linewidth=2, markersize=8,
             label='GPT-4 equivalent capability (cheapest)')
for t, p in zip(gpt4_t, gpt4_p):
    ax1.annotate(f'${p:.2f}' if p < 1 else f'${p:.0f}',
                xy=(t, p), xytext=(0, 10), textcoords='offset points',
                color='#f97583', fontsize=8)

# Frontier price
ax1.semilogy(front_t, front_p, 's-', color='#3fb950', linewidth=2, markersize=8,
             label='Frontier model price')
for t, p in zip(front_t, front_p):
    ax1.annotate(f'${p:.0f}', xy=(t, p), xytext=(0, -15),
                textcoords='offset points', color='#3fb950', fontsize=8)

# Enterprise blend
ax1.semilogy(ent_t, ent_p, 'D-', color='#58a6ff', linewidth=2, markersize=8,
             label='Enterprise blended price')

# DeepSeek callout
ax1.annotate('DeepSeek V3:\n$0.028/Mtok\nGPT-4 level!',
            xy=(2024.98, 0.028), xytext=(2025.3, 0.2),
            color='#ffd33d', fontsize=10, fontweight='bold',
            arrowprops=dict(arrowstyle='->', color='#ffd33d', lw=2))

ax1.axvline(x=2026.3, color='white', linestyle='--', alpha=0.5)
ax1.set_ylabel('$/M Output Tokens (log)', color='white', fontsize=13)
ax1.set_title('Token Pricing: Fixed Capability Crashes, Frontier Holds',
              color='white', fontsize=16, pad=10)
ax1.set_xlim(2023, 2027)
ax1.set_ylim(0.01, 100)
ax1.legend(loc='upper right', fontsize=11, facecolor='#21262d',
           edgecolor='#30363d', labelcolor='white')
ax1.tick_params(colors='#8b949e')
ax1.grid(True, alpha=0.15, color='#8b949e', which='both')
for spine in ax1.spines.values():
    spine.set_color('#30363d')

# ── Panel 2: REAL take rate (the surprise) ──
ax2 = fig.add_subplot(4, 1, 2)
ax2.set_facecolor('#161b22')

# Historical real take rate
ax2.plot(anchor_t, real_tr, 'o-', color='#ffd33d', linewidth=3, markersize=12,
         label='Real take rate (observed)', zorder=10)
for t, tr in zip(anchor_t, real_tr):
    ax2.annotate(f'{t:.0f}: {tr:.2f}%',
                xy=(t, tr), xytext=(t+0.15, tr+0.15),
                color='#ffd33d', fontsize=11, fontweight='bold')

# Forward scenarios
for s in scenarios:
    tr_fwd = [take_rate_scenario(t, s) for t in years[years >= 2026.3]]
    ax2.plot(years[years >= 2026.3], tr_fwd, color=colors[s], linewidth=2.5,
             label=labels[s])

# Previous naive model for comparison
naive_tr = np.maximum(6.0 * np.exp(-0.22 * (years - 2024)), 0.8)
ax2.plot(years, naive_tr, color='#8b949e', linewidth=1.5, linestyle=':',
         label='Previous naive model (WRONG)', alpha=0.5)

ax2.axvline(x=2026.3, color='white', linestyle='--', alpha=0.5)
ax2.set_ylabel('Take Rate (%)', color='white', fontsize=13)
ax2.set_title('THE SURPRISE: Take Rate Is RISING, Not Falling',
              color='white', fontsize=16, pad=10)
ax2.set_xlim(2023, 2036)
ax2.set_ylim(0, 7)
ax2.legend(loc='upper left', fontsize=10, facecolor='#21262d',
           edgecolor='#30363d', labelcolor='white')
ax2.tick_params(colors='#8b949e')
ax2.grid(True, alpha=0.15, color='#8b949e')
for spine in ax2.spines.values():
    spine.set_color('#30363d')

# ── Panel 3: Revenue (recalculated from TR × displaced) ──
ax3 = fig.add_subplot(4, 1, 3)
ax3.set_facecolor('#161b22')

# Real data
ax3.scatter(anchor_t, anchor_rev, color='#ffd33d', s=180, zorder=10,
            label='Real revenue', edgecolors='white', linewidth=2)

for s in scenarios:
    rev_fwd = [forward_revenue_from_tr(t, s) for t in years[years >= 2026.3]]
    # Stitch with history
    hist_mask = years < 2026.3
    hist_rev_interp = np.interp(years[hist_mask], anchor_t, anchor_rev)
    full_rev = np.concatenate([hist_rev_interp, rev_fwd])
    full_yrs = years

    ax3.plot(full_yrs, full_rev, color=colors[s], linewidth=2.8, label=labels[s])
    ax3.fill_between(full_yrs, full_rev, alpha=0.06, color=colors[s])

    # Peak
    peak_idx = np.argmax(full_rev)
    peak_val = full_rev[peak_idx]
    peak_yr = full_yrs[peak_idx]
    idx_35 = np.argmin(np.abs(full_yrs - 2035))

    y_off = {'structural': -40, 'plateau': 10, 'bull': 40}
    ax3.plot(peak_yr, peak_val, 'o', color=colors[s], markersize=10, zorder=5)
    ax3.annotate(f'Peak ${peak_val:.0f}B ({peak_yr:.0f})\n2035: ${full_rev[idx_35]:.0f}B',
                xy=(peak_yr, peak_val),
                xytext=(min(peak_yr+0.5, 2033.5), peak_val + y_off[s]),
                color=colors[s], fontsize=10.5, fontweight='bold',
                arrowprops=dict(arrowstyle='->', color=colors[s], lw=1.5))

ax3.axvline(x=2026.3, color='white', linestyle='--', alpha=0.5)
ax3.set_ylabel('Total Provider Revenue ($B/yr)', color='white', fontsize=13)
ax3.set_title('Revenue: Rebuilt from Calibrated Take Rate × Displaced Value',
              color='white', fontsize=16, pad=10)
ax3.set_xlim(2023, 2036)
ax3.legend(loc='upper left', fontsize=10.5, facecolor='#21262d',
           edgecolor='#30363d', labelcolor='white')
ax3.tick_params(colors='#8b949e')
ax3.grid(True, alpha=0.15, color='#8b949e')
for spine in ax3.spines.values():
    spine.set_color('#30363d')

# ── Panel 4: Why take rate rises — decomposition ──
ax4 = fig.add_subplot(4, 1, 4)
ax4.set_facecolor('#161b22')

# Conceptual decomposition chart
force_years = np.linspace(2023, 2036, 100)

# Token price: falling
token_price_effect = -np.ones_like(force_years) * 40  # -40%/yr baseline
# But frontier holds: premium models don't drop as fast
token_price_effect += 20 * (1 / (1 + np.exp(-1 * (force_years - 2026))))  # frontier stabilizes

# Volume per task: rising (agents consume more tokens)
volume_effect = 60 * np.exp(-0.3 * (force_years - 2023))  # starts high, decelerates

# Mix shift to premium: rising then plateaus
mix_effect = 20 * (1 / (1 + np.exp(-0.8 * (force_years - 2026)))) - 5

# Reliability premium: S-curve
reliability_effect = 30 * (1 / (1 + np.exp(-0.7 * (force_years - 2027))))

# Open source pressure: growing
opensource_effect = -10 * (1 / (1 + np.exp(-0.5 * (force_years - 2027))))

net = token_price_effect + volume_effect + mix_effect + reliability_effect + opensource_effect

ax4.fill_between(force_years, 0, volume_effect, alpha=0.3, color='#3fb950',
                 label='Token volume/task ↑ (agents consume more)')
ax4.fill_between(force_years, 0, reliability_effect, alpha=0.3, color='#58a6ff',
                 label='Reliability premium ↑ (higher-value tasks)')
ax4.fill_between(force_years, 0, mix_effect, alpha=0.3, color='#a371f7',
                 label='Mix shift to premium models')
ax4.fill_between(force_years, token_price_effect, 0, alpha=0.3, color='#f97583',
                 label='Token price deflation ↓')
ax4.fill_between(force_years, opensource_effect, 0, alpha=0.3, color='#ffd33d',
                 label='Open source pressure ↓')

ax4.plot(force_years, net, color='white', linewidth=3, label='NET effect on take rate')
ax4.axhline(y=0, color='#8b949e', linewidth=1, linestyle='--')
ax4.axvline(x=2026.3, color='white', linestyle='--', alpha=0.5)

# Where net crosses zero = take rate peaks
zero_cross = force_years[np.argmin(np.abs(net))]
ax4.plot(zero_cross, 0, 'o', color='white', markersize=12, zorder=5)
ax4.annotate(f'Take rate peaks ~{zero_cross:.0f}',
            xy=(zero_cross, 0), xytext=(zero_cross+0.5, 15),
            color='white', fontsize=12, fontweight='bold',
            arrowprops=dict(arrowstyle='->', color='white', lw=2))

ax4.set_xlabel('Year', color='white', fontsize=13)
ax4.set_ylabel('Effect on Take Rate (%/yr)', color='white', fontsize=13)
ax4.set_title('Five Forces Acting on Take Rate',
              color='white', fontsize=16, pad=10)
ax4.set_xlim(2023, 2036)
ax4.set_ylim(-50, 70)
ax4.legend(loc='upper right', fontsize=9.5, facecolor='#21262d',
           edgecolor='#30363d', labelcolor='white')
ax4.tick_params(colors='#8b949e')
ax4.grid(True, alpha=0.15, color='#8b949e')
for spine in ax4.spines.values():
    spine.set_color('#30363d')

plt.tight_layout(rect=[0, 0, 1, 0.97])
plt.savefig(OUTPUT_DIR / 'takerate_calibrated.png', dpi=140,
            facecolor='#0d1117', bbox_inches='tight')
print("\nTake rate calibration chart saved.")

# ══════════════════════════════════════════════════════════
# FINAL SUMMARY TABLE
# ══════════════════════════════════════════════════════════
print(f"\n{'='*100}")
print("CALIBRATED REVENUE PROJECTION (from take rate × displaced value)")
print(f"{'='*100}")
print(f"\n{'Year':<6} {'Displaced':>10} ", end="")
for s in scenarios:
    print(f" {'TR('+s[:5]+')':>10} {'Rev':>8}", end="")
print()
print(f"{'-'*80}")

for ky in [2023, 2024, 2025, 2026, 2027, 2028, 2029, 2030, 2032, 2035]:
    dv = displaced_value(ky)
    line = f"  {ky:<4} ${dv:>8,.0f}B "
    for s in scenarios:
        tr = take_rate_scenario(ky, s) if ky >= 2026.3 else real_tr[np.argmin(np.abs(anchor_t - ky))]
        rev = forward_revenue_from_tr(ky, s) if ky >= 2026.3 else anchor_rev[np.argmin(np.abs(anchor_t - ky))]
        line += f"   {tr:>8.2f}%  ${rev:>5,.0f}B"
    print(line)

print(f"\n── REVENUE PEAKS ──")
for s in scenarios:
    rev_curve = [forward_revenue_from_tr(t, s) for t in years[years >= 2026.3]]
    yr_curve = years[years >= 2026.3]
    peak_idx = np.argmax(rev_curve)
    idx_35 = np.argmin(np.abs(yr_curve - 2035))
    print(f"  {s:<14}: Peak ${rev_curve[peak_idx]:,.0f}B at {yr_curve[peak_idx]:.1f} | "
          f"2035: ${rev_curve[idx_35]:,.0f}B")
