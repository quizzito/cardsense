import json
import webbrowser
from pathlib import Path
from jinja2 import Template


DASHBOARD_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1.0"/>
<title>CardSense Dashboard — {{ current_month }}</title>
<style>
:root {
  --bg: #0f1117; --surface: #1a1d27; --surface2: #22263a;
  --border: #2a2d3e; --ink: #f0f0f0; --ink-mid: #a0a8c0; --ink-soft: #5a6080;
  --accent: #c8a84b;
  --ease: cubic-bezier(0.16,1,0.3,1);
}
*{box-sizing:border-box;margin:0;padding:0}
body{background:var(--bg);color:var(--ink);font-family:'Helvetica Neue',Arial,sans-serif;
     -webkit-font-smoothing:antialiased;padding:2rem}
h1{font-size:1.8rem;font-weight:700;letter-spacing:-0.02em;margin-bottom:0.3rem}
.sub{color:var(--ink-soft);font-size:0.82rem;margin-bottom:2.5rem;
     font-family:'SF Mono',monospace}
.section-label{font-family:'SF Mono',monospace;font-size:0.62rem;
  letter-spacing:0.14em;text-transform:uppercase;color:var(--ink-soft);
  margin-bottom:1rem;margin-top:2.5rem}
.cards-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));
  gap:1px;background:var(--border);border:1px solid var(--border);border-radius:4px;
  overflow:hidden;margin-bottom:0.5rem}
.card-cell{background:var(--surface);padding:1.4rem 1.2rem;position:relative;
  overflow:hidden;transition:background 0.2s}
.card-cell:hover{background:var(--surface2)}
.card-cell::after{content:'';position:absolute;top:0;left:0;right:0;height:2px}
.card-name{font-family:'SF Mono',monospace;font-size:0.62rem;letter-spacing:0.08em;
  text-transform:uppercase;color:var(--ink-mid);margin-bottom:0.8rem;
  display:flex;align-items:center;gap:0.4rem}
.card-dot{width:7px;height:7px;border-radius:50%}
.card-amount{font-size:1.8rem;font-weight:700;letter-spacing:-0.03em;margin-bottom:0.4rem}
.card-delta{font-family:'SF Mono',monospace;font-size:0.72rem}
.up{color:#e87070}.down{color:#70c870}
table{width:100%;border-collapse:collapse;background:var(--surface);
  border:1px solid var(--border);border-radius:4px;overflow:hidden}
th{font-family:'SF Mono',monospace;font-size:0.62rem;letter-spacing:0.1em;
  text-transform:uppercase;color:var(--ink-soft);padding:0.8rem 1.2rem;
  text-align:left;border-bottom:1px solid var(--border);background:var(--bg)}
td{padding:0.75rem 1.2rem;font-size:0.84rem;color:var(--ink-mid);
  border-bottom:1px solid var(--border)}
tr:last-child td{border-bottom:none}
tr:hover td{background:var(--surface2)}
.r{text-align:right;font-family:'SF Mono',monospace;font-size:0.78rem}
.warn{display:inline-block;font-family:'SF Mono',monospace;font-size:0.6rem;
  color:#c8a020;background:rgba(200,160,32,0.12);padding:0.1rem 0.4rem;
  border-radius:2px;margin-left:0.5rem}
.opp-box{background:var(--surface);border:1px solid var(--border);border-radius:4px;
  padding:2rem;margin-top:1rem;display:grid;grid-template-columns:1fr 1fr;gap:2rem}
.opp-amount{font-size:4rem;font-weight:700;letter-spacing:-0.04em;color:#e87070}
.opp-label{font-family:'SF Mono',monospace;font-size:0.65rem;color:var(--ink-soft);
  letter-spacing:0.1em;text-transform:uppercase;margin-bottom:0.5rem}
.opp-sub{font-size:0.82rem;color:var(--ink-mid);margin-top:0.5rem;line-height:1.5}
.breakdown-row{display:flex;justify-content:space-between;padding:0.5rem 0;
  border-bottom:1px solid var(--border);font-size:0.82rem}
.breakdown-row:last-child{border-bottom:none}
.breakdown-amt{font-family:'SF Mono',monospace;font-size:0.78rem;color:#e87070}
footer{margin-top:3rem;padding-top:1rem;border-top:1px solid var(--border);
  font-family:'SF Mono',monospace;font-size:0.65rem;color:var(--ink-soft);
  display:flex;justify-content:space-between;align-items:center}
.supercards-cta{color:var(--accent);text-decoration:none;font-weight:600}
</style>
</head>
<body>
<h1>CardSense</h1>
<div class="sub">{{ current_month }} · Total: ${{ "%.2f"|format(current.total) }}
  · vs. {{ prev_month }}: ${{ "%.2f"|format(prev.total) }}
  ({{ "+" if current.total > prev.total else "" }}{{ "%.1f"|format(
    (current.total - prev.total) / prev.total * 100 if prev.total else 0) }}%)
</div>

<div class="section-label">01 · Card balances</div>
<div class="cards-grid">
{% for card_id, amount in current.by_card.items() %}
{% set card = cards[card_id] %}
{% set prev_amount = prev.by_card.get(card_id, 0) %}
{% set delta = amount - prev_amount %}
<div class="card-cell" style="border-top: 2px solid {{ card.color }}">
  <div class="card-name">
    <div class="card-dot" style="background:{{ card.color }}"></div>
    {{ card.name }}
  </div>
  <div class="card-amount">${{ "%.2f"|format(amount) }}</div>
  <div class="card-delta {{ 'up' if delta > 0 else 'down' }}">
    {{ "+" if delta > 0 else "" }}${{ "%.2f"|format(delta) }}
    vs. prev month
  </div>
</div>
{% endfor %}
</div>

<div class="section-label">02 · Category breakdown</div>
<table>
  <thead>
    <tr>
      <th>Category</th>
      <th class="r">{{ prev_month }}</th>
      <th class="r">{{ current_month }}</th>
      <th class="r">Change $</th>
      <th class="r">Change %</th>
    </tr>
  </thead>
  <tbody>
  {% for cat, amount in current.by_category.items()|sort(attribute='1', reverse=True) %}
  {% set prev_amt = prev.by_category.get(cat, 0) %}
  {% set delta = amount - prev_amt %}
  <tr>
    <td>{{ cat }}</td>
    <td class="r">${{ "%.2f"|format(prev_amt) }}</td>
    <td class="r">${{ "%.2f"|format(amount) }}</td>
    <td class="r {{ 'up' if delta > 0 else 'down' }}">
      {{ "+" if delta > 0 else "" }}${{ "%.2f"|format(delta) }}
    </td>
    <td class="r {{ 'up' if delta > 0 else 'down' }}">
      {% if prev_amt > 0 %}
        {{ "+" if delta > 0 else "" }}{{ "%.1f"|format(delta/prev_amt*100) }}%
      {% else %}New{% endif %}
    </td>
  </tr>
  {% endfor %}
  </tbody>
</table>

<div class="section-label">03 · Card mismatches this month</div>
{% if current_misroutes %}
<table>
  <thead>
    <tr>
      <th>Merchant</th><th>Category</th><th>Card used</th>
      <th>Should use</th><th class="r">Amount</th><th class="r">Missed</th>
    </tr>
  </thead>
  <tbody>
  {% for t in current_misroutes %}
  <tr>
    <td>{{ t.merchant_clean }}</td>
    <td>{{ t.category }}</td>
    <td>{{ cards.get(t.card_id, {}).get('name', t.card_id) }}</td>
    <td>{{ cards.get(t.optimal_card, {}).get('name', t.optimal_card) }}</td>
    <td class="r">${{ "%.2f"|format(t.amount) }}</td>
    <td class="r up">${{ "%.2f"|format(t.missed_rewards) }}</td>
  </tr>
  {% endfor %}
  </tbody>
</table>
{% else %}
<p style="color:var(--ink-soft);font-size:0.84rem;padding:1rem 0">
  No mismatches detected. 
</p>
{% endif %}

<div class="section-label">04 · Opportunity cost</div>
<div class="opp-box">
  <div>
    <div class="opp-label">Annual unrealized rewards</div>
    <div class="opp-amount">${{ "%.0f"|format(current.annual_opportunity_cost) }}</div>
    <div class="opp-sub">Left on the table by routing spend to the wrong card.
    The cards are right. The routing is wrong.</div>
  </div>
  <div>
    <div class="opp-label">Where it's coming from</div>
    {% for cat, amount in current.by_category.items()|sort(attribute='1', reverse=True) %}
    <div class="breakdown-row">
      <span>{{ cat }}</span>
      <span class="breakdown-amt">${{ "%.2f"|format(amount) }}</span>
    </div>
    {% endfor %}
  </div>
</div>

<footer>
  <span>CardSense · Built by Deep Bando · deepbando.github.io</span>
  <a href="https://card-wizard--quizzito.replit.app/" class="supercards-cta"
     target="_blank">Fix misroutes at checkout → SuperCards</a>
</footer>
</body>
</html>"""


def render_dashboard(
    current_month: str,
    prev_month: str,
    current: dict,
    prev: dict,
    current_misroutes: list,
    cards: dict,
    output_path: Path,
):
    template = Template(DASHBOARD_TEMPLATE)
    html = template.render(
        current_month=current_month,
        prev_month=prev_month,
        current=current,
        prev=prev,
        current_misroutes=current_misroutes,
        cards=cards,
    )
    output_path.write_text(html, encoding="utf-8")
    return output_path