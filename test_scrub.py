#!/usr/bin/env python3
"""Regression tests for the excluded-topic scrubber. No API calls, no network."""

import os

# harvester builds its model chain at import time; give it harmless placeholders.
for var in ("NVIDIA_API_KEY", "NIM_VPOWERFUL_MODEL", "NIM_ULTRA_POWERFUL_MODEL",
            "NIM_POWERFUL_MODEL", "NEMOTRON_ULTRA_MODEL", "NEMOTRON_LIGHTNING_MODEL"):
    os.environ.setdefault(var, "test-placeholder")

import harvester  # noqa: E402

BRIEF = """### YOUR NEWS BRIEF

*(A fresh digest of today's news)*

#### TOP STORY

- Nvidia reinstated Jensen Huang as CEO after his removal controversy, and shares surged 31.5% — but the drama continued, as an investigation found Chinese firms installed Nvidia's powerful Blackwell chips at a Shanghai data center linked to Alice Huang, despite US export restrictions.

#### U.S. NEWS

- US stocks rallied Friday, capping a wild holiday week of swings as investors bought up beaten-down tech shares; Treasuries (government bonds) fell as the market reopened after Thanksgiving.

#### BUSINESS & MONEY

- S&P cut its outlook on France's debt to negative ahead of elections, warning political instability will make it harder to tackle the country's deficit; the French economy also shrank 0.2% in the third quarter, worse than first estimated.
- China's stock market had its biggest one-day gain in two years after Beijing issued a rare midday pledge of fresh support measures.
- Anthropic's shares climbed above their $83 IPO (initial public offering) price in a positive first week on the Nasdaq after a record-setting debut.
- Germany's parliament approved a €556 billion budget, ramping up defense and infrastructure spending through new borrowing.
- South Africa edged closer to investment grade after an S&P upgrade — its second in about a year.
- Vertigo-inducing market volatility aside, experts advise long-term investors to stay the course rather than react to every Nvidia down-and-up cycle.

#### TECH & SCIENCE

- Goldman Sachs initiated coverage of Chinese humanoid robot maker Unitree with a sell rating, warning its valuation may have run 48% ahead of reality.

#### SPORTS

- In the Premier League, Manchester United face a growing relegation nightmare — analysts give them a 27% chance of dropping down a division.
"""

MUST_DROP = [
    "IPO", "initial public offering", "Nasdaq", "31.5%", "shares surged",
    "stocks rallied", "stock market had its biggest one-day gain",
    "market volatility", "stay the course", "initiated coverage",
    "sell rating", "48% ahead of reality", "new billionaires",
    "rallied Friday", "holiday week of swings",
    "Anthropic IPO makes many new billionaires",
    "S&P 500 closed at a record high", "price target",
    "became the world's first $500 billionaire",
]

EXTRA_DROPS = [
    "- Anthropic IPO makes many new billionaires as shares jump 20% on debut.",
    "- The S&P 500 closed at a record high, up 1.2%, as investors piled into tech shares.",
    "- Goldman Sachs upgraded the stock to buy with a $200 price target.",
    "- Elon Musk became the world's first $500 billionaire as Tesla shares surged.",
    "- Shares of the chipmaker fell 8% after the guidance miss.",
    # Retired-but-decommissioned usage must survive; real retirement finance must not.
    "- Americans are saving less for retirement as 401(k) balances fall.",
    "- A new rule changes how 401(k) retirement savings plans work for employers.",
    "- Lawmakers debate expanding access to Roth IRA accounts.",
    "- Wealth management firms are seeing record inflows.",
    "- Gold prices surged to a record high on safe-haven demand.",
    "- Executives received million-dollar bonuses last year.",
    "- The fund reported a 12% investment return for the quarter.",
    "- Workers at the plant won salary increases after a long strike.",
    # Romance / sex coverage.
    "- The two stars are dating again after their high-profile breakup.",
    "- The columnist offers sex advice to readers every week.",
    "- Relationship advice for couples struggling after lockdown.",
    "- Celebrity romance gossip dominated the weekend.",
    "- She announced her engagement to the actor last night.",
    "- A new dating app is seeing record sign-ups.",
    # Retirement-adjacent ageing / elder care / people retiring.
    "- Southeast Asia is ageing before it gets rich: one in nine residents was over 60 in 2020, a share headed to one in five by 2050.",
    "- Japan is bracing for a \"2030 problem\": a severe pilot shortage as veteran crews retire and tourism demand climbs.",
    "- Gen Z is changing elder care: new data shows young men are now just as likely as young women to care for older relatives.",
    "- The country's population is ageing rapidly and pension costs are set to double.",
    "- Life expectancy has risen by a decade since 1980.",
    "- Old-age dependency ratios are worsening across Europe.",
    # Low-value filler.
    "- Here is a listicle of the ten best gadgets this year.",
]
EXTRA_KEEPS = [
    "- The central bank raised rates by 25 basis points to combat inflation.",
    "- Poland signed a $300 million deal to use Palantir's AI software.",
    "- Manchester United given a 27% chance of relegation.",
    "- The city turned retired buses into mobile cafes, saving 200 transit jobs.",
    "- US wage growth slowed to 3.2% in November.",
    "- Zara billionaire Amancio Ortega is on a property-buying spree.",
    "- SAP is weighing 10,000 job cuts as AI reshapes the software industry.",
    # Scope guardrails: these must never be caught by the romance patterns.
    "- US–China relations remain tense after the latest trade talks.",
    "- The Fed's relationship with markets is under scrutiny.",
    "- A romantic comedy starring a familiar cast topped the box office.",
    # Things "retired" that were never people must survive.
    "- The US Navy advanced a submarine-launched nuclear cruise missile programme retired in 2013.",
    "- The company retired its old fleet of buses and replaced them with electric models.",
    "- A new cancer treatment extended survival in elderly patients.",
]

MUST_KEEP = [
    "Nvidia reinstated Jensen Huang as CEO",
    "an investigation found Chinese firms installed",
    "S&P cut its outlook on France's debt",
    "shrank 0.2%",
    "Germany's parliament approved a €556 billion budget",
    "South Africa edged closer to investment grade",
    "27% chance of dropping down a division",
]


def main():
    clean, removed = harvester.scrub_excluded_topics(BRIEF)
    upper = clean.upper()
    for needle in MUST_DROP:
        assert needle.upper() not in upper, f"LEAKED: {needle!r}\n{clean}"
    for needle in MUST_KEEP:
        assert needle in clean, f"WRONGLY REMOVED: {needle!r}\n{clean}"
    assert "#### BUSINESS & MONEY" in clean, "surviving heading was dropped"
    for bullet in EXTRA_DROPS:
        assert harvester._scrub_bullet(bullet[2:]) is None, f"NOT REMOVED: {bullet}"
    for bullet in EXTRA_KEEPS:
        assert harvester._scrub_bullet(bullet[2:]) is not None, f"WRONGLY REMOVED: {bullet}"
    print(f"PASS — {removed} excluded-topic bullet(s) removed "
          f"({len(BRIEF)} -> {len(clean)} chars)\n")
    print(clean)


if __name__ == "__main__":
    main()
