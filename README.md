# CardSense

**Your Canadian credit card statements, decoded.**

CardSense converts your PDF credit card statements into an interactive dashboard — split by card, category, and merchant — and shows you exactly how much money you're leaving on the table every month by reaching for the wrong card at checkout.

100% local. Your data never leaves your machine.

---

## What it shows you

**Your bill, by card** — color-coded with each issuer's brand color, with month-over-month deltas.

**What changed and why** — was it a new category? A new merchant? Or did dining dollars quietly shift from your 5x Amex to your 2x TD card?

**Where you're losing rewards** — every transaction flagged with the optimal card in your wallet, and an annual opportunity cost calculation showing what you could have earned.

**Merchant-level clarity** — merchant names cleaned and normalized so "UBER *EATS 8005928996 ON" and "UBEREATS TORONTO" are the same row.

---

## Supported cards

CardSense ships with a registry of 50+ Canadian credit and prepaid cards with their correct brand colors — auto-detected from your statement. Big Five banks (TD, RBC, CIBC, BMO, Scotiabank), American Express, Wealthsimple, Neo, Rogers, Tangerine, Koho, EQ Bank, PC Financial, and more.

Don't see your card? CardSense uses Claude to identify unknown cards and adds them to your local registry automatically.

---

## Requirements

- Python 3.11+
- An [Anthropic API key](https://console.anthropic.com) (~$0.07/month in usage)
- macOS, Windows, or Linux
- Your credit card PDFs (downloaded from your bank's app or website)

---

## Setup

**1. Request access**

CardSense is currently in private beta. [Request access here →](https://quizzito.github.io/deepbando.github.io/products.html)

Once approved, you'll receive the repository link by email.

**2. Install**

```bash
git clone https://github.com/quizzito/cardsense.git
cd cardsense
pip install -e .
```

**3. Run setup**

```bash
cardsense setup
```

The setup wizard walks you through:
- Where to store your statement PDFs
- Your Anthropic API key (stored locally in `config.yaml`, never transmitted)
- Auto-detecting your cards from a sample statement

**4. Add your statements**

Download your monthly PDFs from each bank's website or app. Drop them into the folder structure CardSense created:

```
~/CardSense/statements/
└── 2026/
    └── 05/
        ├── td-visa-may2026.pdf
        ├── amex-cobalt-may2026.pdf
        └── cibc-costco-may2026.pdf
```

**5. Convert and analyze**

```bash
cardsense convert    # converts new PDFs to markdown (fast, runs locally)
cardsense analyze    # runs AI analysis and opens your dashboard
```

Your dashboard opens in your browser. It's a self-contained HTML file — no server, no internet required to view it.

---

## Commands

| Command | What it does |
|---------|-------------|
| `cardsense setup` | First-time setup wizard |
| `cardsense convert` | Converts any new PDF statements to markdown |
| `cardsense analyze` | Runs full analysis and regenerates dashboard |
| `cardsense analyze --month 2026/04` | Analyze a specific month vs. the one before it |
| `cardsense status` | Shows what months are in your history |
| `cardsense update-cards` | Pulls latest card registry from GitHub |

---

## Folder structure

```
~/CardSense/
├── statements/
│   └── YYYY/
│       └── MM/
│           └── *.pdf          ← your statements go here
├── output/
│   ├── dashboard.html         ← opens in browser after each analyze run
│   └── history.json           ← cumulative transaction history
└── config.yaml                ← your API key and preferences
```

---

## Privacy

- CardSense runs entirely on your machine
- Your PDFs and transaction data are never uploaded anywhere
- The only external call is to the Anthropic API to parse and analyze your statement text
- Your API key is stored in `config.yaml` on your local machine only
- You can run `cardsense convert` without any API call — only `analyze` uses Claude

---

## Cost

CardSense uses the Anthropic API for statement parsing and analysis. Typical usage for a 4-card wallet costs approximately **$0.07–$0.15 per month** in API credits at claude-sonnet-4-6 pricing. You control your own API key and are billed directly by Anthropic.

---

## Want the right card at checkout — automatically?

CardSense shows you what went wrong last month. **[SuperCards](https://card-wizard--quizzito.replit.app/)** gives you the right answer before you tap — save your wallet once, get an instant recommendation at every checkout.

---

## Roadmap

- [x] Core CLI: setup, convert, analyze
- [x] 50+ Canadian card registry with brand colors
- [x] Merchant name cleaning and normalization
- [x] Opportunity cost calculation
- [x] Animated dark-theme dashboard
- [ ] Browser-based setup (no terminal required)
- [ ] 6-month trend charts
- [ ] Annual summary: total earned vs. total missed
- [ ] Card ROI: is your annual fee worth it?
- [ ] Optimal wallet recommendation
- [ ] US card support

---

## Built by

[Deep Bando](https://quizzito.github.io/deepbando.github.io/) — Analytics & Decision Management leader. Former VP at Citi ($20B+ card portfolios). Former Head of Analytics at EQ Bank ($3B deposit growth). Now writing about how banking systems work — for consumers who want to navigate them, and institutions that want to build them better.

---

## License

MIT
