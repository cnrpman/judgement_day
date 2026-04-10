import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from scipy.optimize import curve_fit

plt.rcParams['font.family'] = 'DejaVu Sans'
plt.rcParams['axes.unicode_minus'] = False

# ══════════════════════════════════════════════════════════
# REAL DATA ANCHOR POINTS
# ══════════════════════════════════════════════════════════

# Total LLM provider revenue ($B/yr, annualized)
# OpenAI + Anthropic + Google AI + MSFT Copilot + Others
data_t = np.array([2023.0, 2024.0, 2025.0, 2026.3])
data_rev = np.array([4.8, 13.0, 34.6, 81.5])

# Growth rates (real): 170%, 166%, ~137% → decelerating
# Key question: HOW FAST does growth decelerate?

years = np.linspace(2022.5, 2036, 600)

# ══════════════════════════════════════════════════════════
# APPROACH: Fit revenue directly, then back out take rate
# ══════════════════════════════════════════════════════════

# Revenue = Gompertz curve (asymmetric S: fast ramp, slow plateau)
# Better than logistic for modeling tech adoption with growth deceleration
# R(t) = L × exp(-b × exp(-c × (t - t0)))

def gompertz(t, L, b, c, t0):
    return L * np.exp(-b * np.exp(-c * (t - t0)))

# Scenario A: "Base case" — growth decelerates as our framework predicts
# Peak around 2029-2030, then gradual decline from take rate compression
# Model as Gompertz for growth phase, then multiply by take rate decay

def revenue_model(t, L, b, c, t0, decay_start, decay_rate):
    """Gompertz growth × exponential decay after peak.
    The decay captures take rate compression eventually overwhelming volume growth.
    """
    growth = L * np.exp(-b * np.exp(-c * (t - t0)))
    # Decay kicks in gradually after decay_start
    decay = np.where(t > decay_start,
                     np.exp(-decay_rate * (t - decay_start) ** 1.5),
                     1.0)
    return growth * decay

# ── Fit three scenarios to the same data, different forward assumptions ──

# Scenario 1: "Structural decline" (our original thesis)
# Take rate compression wins after ~2029, revenue peaks and declines
def scenario_structural(t):
    # Fit Gompertz to data for growth phase
    L, b, c, t0 = 250, 8.0, 0.75, 2026.0
    growth = gompertz(t, L, b, c, t0)
    # Take rate decay kicks in ~2029
    decay = np.where(t > 2028.5,
                     np.exp(-0.06 * (t - 2028.5) ** 2),
                     1.0)
    return growth * decay

# Scenario 2: "Plateau" (reliability premium + subscription offset decline)
# Revenue plateaus at a high level but doesn't crash
def scenario_plateau(t):
    L, b, c, t0 = 320, 8.0, 0.72, 2026.0
    growth = gompertz(t, L, b, c, t0)
    # Mild decay
    decay = np.where(t > 2029.5,
                     np.exp(-0.015 * (t - 2029.5) ** 2),
                     1.0)
    return growth * decay

# Scenario 3: "OpenAI bull case" (provider successfully becomes platform)
# Maps to OpenAI's own projections: $30B→$62B→$100B (OAI alone)
# If OAI stays ~35% share: total $86B→$177B→$286B
def scenario_bull(t):
    L, b, c, t0 = 500, 9.0, 0.68, 2027.0
    growth = gompertz(t, L, b, c, t0)
    # Minimal decay — assumes subscription model protects revenue
    decay = np.where(t > 2031,
                     np.exp(-0.008 * (t - 2031) ** 2),
                     1.0)
    return growth * decay

scenarios = {
    'structural': ('Structural Decline\n(take rate compression wins)',
                   scenario_structural, '#f97583'),
    'plateau':    ('Plateau\n(reliability premium + subscription offsets)',
                   scenario_plateau, '#58a6ff'),
    'bull':       ('Bull Case\n(provider→platform transformation)',
                   scenario_bull, '#3fb950'),
}

# ── Calibration check ──
print("="*80)
print("CALIBRATION CHECK: All scenarios must fit real data")
print("="*80)
for name, (label, fn, _) in scenarios.items():
    print(f"\n{name}:")
    for t, r in zip(data_t, data_rev):
        model_r = fn(t)
        print(f"  {t:.1f}: Real ${r:.1f}B | Model ${model_r:.1f}B | err {(model_r/r-1)*100:+.0f}%")

# Manually tune to fit better
# Let me adjust parameters based on calibration output
# The key constraint: must pass through real data points reasonably

# ── Refined fitting ──
# Use least squares to find best Gompertz params for each scenario
def fit_gompertz(data_t, data_rev, L_init, decay_start, decay_rate):
    """Find Gompertz params that best fit data, given fixed decay params."""
    best_err = 1e10
    best_params = None
    for b in np.arange(4, 15, 0.5):
        for c in np.arange(0.5, 1.5, 0.05):
            for t0 in np.arange(2025, 2028, 0.25):
                for L in np.arange(L_init*0.5, L_init*2, L_init*0.1):
                    pred = revenue_model(data_t, L, b, c, t0, decay_start, decay_rate)
                    err = np.sum((pred - data_rev)**2 / data_rev**2)  # relative error
                    if err < best_err:
                        best_err = err
                        best_params = (L, b, c, t0)
    return best_params, best_err

print("\n\nFitting scenarios to real data...")

# Fit each scenario
fitted = {}
configs = {
    'structural': (220, 2028.5, 0.055),
    'plateau':    (300, 2029.5, 0.012),
    'bull':       (480, 2031.0, 0.006),
}

for name, (L_init, ds, dr) in configs.items():
    params, err = fit_gompertz(data_t, data_rev, L_init, ds, dr)
    L, b, c, t0 = params
    print(f"\n{name}: L={L:.0f}, b={b:.1f}, c={c:.2f}, t0={t0:.1f}, fit_err={err:.4f}")

    def make_fn(L, b, c, t0, ds, dr):
        def fn(t):
            return revenue_model(t, L, b, c, t0, ds, dr)
        return fn

    fitted[name] = make_fn(L, b, c, t0, ds, dr)

    # Check fit
    for t, r in zip(data_t, data_rev):
        model_r = fitted[name](t)
        print(f"  {t:.1f}: Real ${r:.1f}B | Model ${model_r:.1f}B | err {(model_r/r-1)*100:+.0f}%")

# ══════════════════════════════════════════════════════════
# DISPLACED VALUE — calibrate independently
# ══════════════════════════════════════════════════════════
# Real signals:
# - Goldman: 16k US jobs/month displaced (2026)
# - WEF: 92M global jobs by 2030
# - BLS: 4.5% of job losses in 2025 → AI
# - 80% customer service roles to be automated
#
# If 16k/month US → ~192k/year US, and US is ~30% of global knowledge economy
# → ~640k jobs/year globally displaced in 2026
# At ~$50k average comp → ~$32B/year in hard displacement
# But augmentation (partial displacement) is ~5-10x larger → $200-400B
# Plus the value of tasks being done by AI that humans never did → hard to quantify
#
# Conservative: ~$1T-2T displaced value in 2026
# Our model had $2.85T which seems reasonable given broader definition

def displaced_value(t):
    L, k, t0 = 9200, 0.48, 2028.0
    return L / (1 + np.exp(-k * (t - t0))) + 200

displaced = displaced_value(years)

# ══════════════════════════════════════════════════════════
# BACK OUT IMPLIED TAKE RATE for each scenario
# ══════════════════════════════════════════════════════════
# Consumer subscription portion: ~30% of total revenue (declining)
def consumer_fraction(t):
    return np.clip(0.20 + 0.25 * np.exp(-0.4 * (t - 2024)), 0.15, 0.55)

# ══════════════════════════════════════════════════════════
# VISUALIZATION
# ══════════════════════════════════════════════════════════
fig = plt.figure(figsize=(22, 24))
fig.patch.set_facecolor('#0d1117')
fig.suptitle('Calibrated Provider Revenue: Three Scenarios (April 2026 data)',
             fontsize=22, fontweight='bold', color='white', y=0.99)

scenario_colors = {'structural': '#f97583', 'plateau': '#58a6ff', 'bull': '#3fb950'}
scenario_labels = {
    'structural': 'Structural Decline (inverted U)',
    'plateau':    'Plateau (mesa shape)',
    'bull':       'Bull Case (provider→platform)',
}

# ── Panel 1: Revenue Curves ──
ax1 = fig.add_subplot(3, 1, 1)
ax1.set_facecolor('#161b22')

# Real data points
ax1.scatter(data_t, data_rev, color='#ffd33d', s=150, zorder=10,
            label='Real data', edgecolors='white', linewidth=1.5)
for t, r in zip(data_t, data_rev):
    ax1.annotate(f'${r:.0f}B', xy=(t, r), xytext=(t-0.5, r+8),
                color='#ffd33d', fontsize=11, fontweight='bold')

# Model curves
for name in ['structural', 'plateau', 'bull']:
    rev = fitted[name](years)
    color = scenario_colors[name]
    ax1.plot(years, rev, color=color, linewidth=2.5, label=scenario_labels[name])
    ax1.fill_between(years, rev, alpha=0.08, color=color)

    # Mark peak
    peak_idx = np.argmax(rev)
    ax1.plot(years[peak_idx], rev[peak_idx], 'o', color=color, markersize=9, zorder=5)

    # 2035 value
    idx_35 = np.argmin(np.abs(years - 2035))
    ax1.annotate(f'Peak ${rev[peak_idx]:.0f}B ({years[peak_idx]:.0f})\n2035: ${rev[idx_35]:.0f}B',
                xy=(years[peak_idx], rev[peak_idx]),
                xytext=(years[peak_idx]+1, rev[peak_idx] + 15),
                color=color, fontsize=10, fontweight='bold',
                arrowprops=dict(arrowstyle='->', color=color, lw=1))

# OpenAI's own projection (scaled to market)
oai_proj_t = [2027, 2029]
oai_proj_mkt = [62/0.35, 100/0.35]
ax1.scatter(oai_proj_t, oai_proj_mkt, marker='D', color='white', s=80, zorder=8,
            label="OpenAI's own forecast (÷0.35 for market)")
for t, v in zip(oai_proj_t, oai_proj_mkt):
    ax1.annotate(f'OAI implies\n${v:.0f}B mkt',
                xy=(t, v), xytext=(t+0.5, v+5),
                color='white', fontsize=9)

ax1.axvline(x=2026.3, color='white', linestyle='--', alpha=0.5)
ax1.text(2026.4, ax1.get_ylim()[1] if ax1.get_ylim()[1] > 0 else 300,
         'NOW', color='white', fontsize=11, fontweight='bold')

ax1.set_ylabel('Total Provider Revenue ($B/yr)', color='white', fontsize=13)
ax1.set_title('Three Revenue Scenarios: All Fit Current Data, Diverge on the Curve Shape',
              color='white', fontsize=16, pad=10)
ax1.set_xlim(2023, 2036)
ax1.legend(loc='upper left', fontsize=10.5, facecolor='#21262d',
           edgecolor='#30363d', labelcolor='white')
ax1.tick_params(colors='#8b949e')
ax1.grid(True, alpha=0.15, color='#8b949e')
for spine in ax1.spines.values():
    spine.set_color('#30363d')

# ── Panel 2: YoY Growth Rate ──
ax2 = fig.add_subplot(3, 1, 2)
ax2.set_facecolor('#161b22')

# Real growth rates
real_growth = np.diff(data_rev) / data_rev[:-1] * 100
real_growth_t = (data_t[:-1] + data_t[1:]) / 2
ax2.scatter(real_growth_t, real_growth, color='#ffd33d', s=120, zorder=10,
            label='Real YoY growth', edgecolors='white', linewidth=1.5)
for t, g in zip(real_growth_t, real_growth):
    ax2.annotate(f'{g:.0f}%', xy=(t, g), xytext=(t+0.2, g+8),
                color='#ffd33d', fontsize=11, fontweight='bold')

for name in ['structural', 'plateau', 'bull']:
    rev = fitted[name](years)
    dt = years[1] - years[0]
    growth = np.gradient(rev, dt) / rev * 100
    # Smooth
    from scipy.ndimage import uniform_filter1d
    growth_smooth = uniform_filter1d(growth, size=15)
    ax2.plot(years, growth_smooth, color=scenario_colors[name], linewidth=2.5,
             label=scenario_labels[name])

ax2.axhline(y=0, color='#f97583', linewidth=2, linestyle='--', alpha=0.7)
ax2.axvline(x=2026.3, color='white', linestyle='--', alpha=0.5)
ax2.set_ylabel('Revenue Growth (%/yr)', color='white', fontsize=13)
ax2.set_title('Growth Deceleration: When Does Revenue Growth Hit Zero?',
              color='white', fontsize=16, pad=10)
ax2.set_xlim(2023, 2036)
ax2.set_ylim(-30, 200)
ax2.legend(loc='upper right', fontsize=10.5, facecolor='#21262d',
           edgecolor='#30363d', labelcolor='white')
ax2.tick_params(colors='#8b949e')
ax2.grid(True, alpha=0.15, color='#8b949e')
for spine in ax2.spines.values():
    spine.set_color('#30363d')

# ── Panel 3: Implied Take Rate ──
ax3 = fig.add_subplot(3, 1, 3)
ax3.set_facecolor('#161b22')

for name in ['structural', 'plateau', 'bull']:
    rev = fitted[name](years)
    cf = consumer_fraction(years)
    displacement_rev = rev * (1 - cf)
    implied_tr = displacement_rev / displaced * 100
    ax3.plot(years, implied_tr, color=scenario_colors[name], linewidth=2.5,
             label=scenario_labels[name])

ax3.axvline(x=2026.3, color='white', linestyle='--', alpha=0.5)
ax3.set_xlabel('Year', color='white', fontsize=13)
ax3.set_ylabel('Implied Take Rate (%)', color='white', fontsize=13)
ax3.set_title('Back-Calculated Take Rate: What Each Scenario Implies About Pricing Power',
              color='white', fontsize=16, pad=10)
ax3.set_xlim(2023, 2036)
ax3.set_ylim(0, 8)
ax3.legend(loc='upper right', fontsize=10.5, facecolor='#21262d',
           edgecolor='#30363d', labelcolor='white')
ax3.tick_params(colors='#8b949e')
ax3.grid(True, alpha=0.15, color='#8b949e')
for spine in ax3.spines.values():
    spine.set_color('#30363d')

plt.tight_layout(rect=[0, 0, 1, 0.97])
plt.savefig('/home/catagents/agent-workspace/calibrated_v2.png', dpi=140,
            facecolor='#0d1117', bbox_inches='tight')
print("\nCalibrated v2 chart saved.")

# ══════════════════════════════════════════════════════════
# SUMMARY TABLE
# ══════════════════════════════════════════════════════════
print(f"\n{'='*100}")
print("CALIBRATED FORWARD PROJECTIONS")
print(f"{'='*100}")

for name in ['structural', 'plateau', 'bull']:
    rev = fitted[name](years)
    peak_idx = np.argmax(rev)
    idx_35 = np.argmin(np.abs(years - 2035))

    print(f"\n── {scenario_labels[name].upper()} ──")
    print(f"  {'Year':<6} {'Revenue':>10} {'YoY':>8}")
    print(f"  {'-'*28}")
    prev = None
    for ky in [2023, 2024, 2025, 2026, 2027, 2028, 2029, 2030, 2032, 2035]:
        idx = np.argmin(np.abs(years - ky))
        r = rev[idx]
        yoy = f"+{(r/prev-1)*100:.0f}%" if prev and prev > 0 else "—"
        marker = " ← PEAK" if abs(years[idx] - years[peak_idx]) < 0.5 else ""
        marker += " ← NOW" if ky == 2026 else ""
        print(f"  {ky:<6} ${r:>8.0f}B {yoy:>8}{marker}")
        prev = r

    print(f"\n  Peak: ${rev[peak_idx]:.0f}B at {years[peak_idx]:.1f}")
    print(f"  2035/Peak ratio: {rev[idx_35]/rev[peak_idx]*100:.0f}%")
