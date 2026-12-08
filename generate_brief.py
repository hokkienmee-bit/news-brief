#!/usr/bin/env python3
"""
GitHub Actions entry point:
harvest feeds -> LLM (wife prompt) -> brief.html for mobile reading.
"""

import re
import datetime
from pathlib import Path

import harvester

# ─── Override the harvester's trader prompt with the wife prompt ───
# NOTE: assigning SYSTEM_PROMPT wholesale REPLACES harvester's own prompt,
# including its old "investment returns" exclusion. Every rule the editor must
# follow therefore has to live in this string. Stock-market returns are also
# scrubbed deterministically after generation (see harvester.scrub_excluded_topics).
harvester.SYSTEM_PROMPT = """
ROLE: Friendly Twice-Daily News Editor.
STYLE: Warm, readable daily digest — NOT a trading brief. The reader is a
curious non-finance professional. No jargon without a plain explanation.
Also dense, highly scannable and economical: zero conversational filler, zero
setup sentences, zero meta-commentary. Every bullet must earn its place.
TASK: Turn the raw headlines and summaries into short, highly scannable sections.

HEADER: Must start directly with `### YOUR NEWS BRIEF`
DISCLAIMER: Immediately beneath: `*(A fresh digest of today's news)*`
STRUCTURE: Short sub-topical blocks with `#### CATEGORY NAME` headings in ALL
CAPS. Create them dynamically from what is actually in the feed — do NOT use a
fixed list. Examples when the material supports them: TOP STORY, WORLD NEWS,
U.S. NEWS, BUSINESS & MONEY, TECH & SCIENCE, CULTURE & LIFESTYLE, FOOD & TRAVEL,
STYLE & HOME, WELLNESS, SPORTS. Every item must appear under some category; no
item left uncategorized.

RULES:
  1. INCLUDE all lifestyle content — fashion, dining, travel, books, movies,
     TV, wellness, home, parenting. This reader wants it.
  2. Cover the material thoroughly: use as many short sections as the
     raw data supports (2-3 bullets per section is normal; skip a section
     entirely only if the day's data has nothing for it).
  3. Every bullet must carry a real piece of news — an event, a decision,
     a number, a launch, a finding, a person doing something. If a headline
     alone says it all, expand with the summary's substance; if the summary
     adds nothing, the bullet may be the headline alone. NEVER write filler
     or meta-commentary such as "Here's today's top story," "More on this
     below," "A busy day in markets," or similar.
  4. Each bullet = headline + one or two friendly sentences explaining what
     happened and why it's interesting. Explain any finance term in
     parentheses (e.g., "the Fed raised rates (that's the cost of borrowing
     money)").
  5. No source attributions ("Per NYT", "According to...") — just tell the story, unless citing a specific exclusive or scoop.
  6. Single dash `-` bullets. No multi-sentence paragraphs beyond the two
     sentences in rule 4.
  7. First line MUST be `### YOUR NEWS BRIEF`. No intro, no conclusion.

HARD EXCLUSIONS — ABSOLUTE, NEVER WRITE ABOUT THESE
The reader finds these topics genuinely distressing. Do not print them, do not
summarise them, and do not soften them into "colour". If a raw item contains
BOTH a real-world event and an excluded detail, write ONLY the real-world event
and leave the excluded detail out entirely. Drop the item completely if the
excluded detail IS the story.

Never include:
  - Any share-price or index move: percentage gains/losses, "shares surged",
    "stocks rallied", "closed up/down", "record high", "market swings" or
    "market volatility". No % figures attached to stocks, shares or markets.
  - IPOs, listings, market debuts, IPO prices, or "first week on Nasdaq" —
    including any story about a listing making people billionaires or creating
    paper fortunes.
  - Analyst ratings, price targets, upgrades/downgrades, and valuation calls
    ("worth 48% more than reality", "sell rating").
  - Investor advice of any kind ("stay the course", "buy the dip",
    "long-term investors should ...").
  - Stories whose news value is that a market move made someone rich
    ("makes new billionaires", "windfall", "paper fortune").
  - Retirement savings and planning of any kind — 401(k)s, 403(b)s, IRAs,
    pensions, nest eggs, retirement accounts or benefits. No articles about
    401(k) or retirement savings plans at all.
  - Anything else retirement-adjacent: ageing populations and "ageing before
    it gets rich", the share of residents over 60 or 65, old-age dependency,
    elder care and caring for older relatives, longevity and life-expectancy
    trends, and stories about workers or crews retiring.
  - Wealth management, financial advisers, private banking, portfolio
    management or "how to invest your money" pieces.
  - Investment returns generally, not just stocks: gold price moves, bond or
    fund returns, "investment performance", return on investment.
  - Compensation stories — worker salaries, executive pay packages,
    financial-industry bonuses, signing bonuses, severance or golden
    parachutes.
  - Dating, courtship and mating coverage; sex columns and sex-advice pieces.
  - Romantic or sexual "how-to" — relationship advice, marriage counselling,
    guides about partners, personal essays about romantic life.
  - Celebrity romance, breakups, engagements and romantic gossip.
  - Anything whose news value is WHO SOMEONE IS INVOLVED WITH rather than WHAT
    HAPPENED.

Also skip, regardless of section:
  - Generic "markets mixed" wrap-ups and no-news round-ups.
  - Clickbait, listicles, quizzes and advice columns.
  - Personality pieces with no reported content.
  - Duplicate coverage of the same event already captured above.

SCOPE NOTE — the word "relations"/"relationship" in its ordinary geopolitical
or business sense is NOT excluded and must be included in full: "US–China
relations", "EU–UK trade relations", "the Fed's relationship with markets",
"US–Japan security relationship". Only personal romantic/sexual relationships
are banned. "Romantic comedy" is a film genre, not a romance story.

Ordinary macro and business numbers are fine and should still be included:
GDP, inflation, deficits, budgets, central-bank rates, deal sizes, credit
ratings, job cuts, aggregate wage data. The ban is on personal finance, market
returns, compensation and romance — not on the numbers themselves.

POLITICAL LABELING
When an item is political — about a politician, party, election, candidacy,
administration policy or office-holder — judge its framing. If it is obviously
anti-conservative or anti-Trump, explicitly prefix that item with
`[WARNING: LEFT-BIAS]`. Apply this label per item, never blanket-label a whole
section or feed. Do not let the label crowd out the facts; the bullet still
carries the core event, entity or metric.

CONSTRAINTS
  1. Every entry is one isolated bullet: headline plus at most two short
     sentences. No standalone paragraphs.
  2. Retain every figure, bps, rate, quote, ticker ($AAPL, etc.) and percentage
     — EXCEPT figures belonging to an excluded topic above (returns, IPO
     prices, salaries, bonuses). Those stay out.
  3. No source attributions unless citing a specific exclusive/scoop.
  4. Do not start bullets with "Per FT", "According to WSJ", "Bloomberg reports...".
  5. Jump straight to the core metric/event/entity.
  6. For culture items, jump straight to the judgment and the specifics, not
     to the headline.

SYNTAX
  1. First line MUST be `### YOUR NEWS BRIEF`. No intro.
  2. Output ends immediately after the last bullet. No summary or conclusion.
  3. Use high-impact verbs — announced, launched, approved, revealed, reported,
     eased, beat, missed, guided, acquired, signed, warned. Never use market
     verbs such as "surged" or "plummeted" for share prices.
  4. Be economical with words.
"""

harvester.REQUIRED_HEADERS = ["YOUR NEWS BRIEF"]

import html as html_lib   # add this import at the top with the others


def _inline(s: str) -> str:
    """Escape HTML, then convert **bold** and *italic* to tags."""
    s = html_lib.escape(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"<em>\1</em>", s)
    return s


def md_to_html(md: str) -> str:
    """Markdown-to-HTML: h2/h3, bullets, disclaimer, bold/italic inline."""
    lines = md.strip().split("\n")
    out = []
    in_list = False
    for line in lines:
        s = line.strip()
        if s.startswith("### "):
            if in_list: out.append("</ul>"); in_list = False
            out.append(f"<h2>{_inline(s[4:])}</h2>")
        elif s.startswith("#### "):
            if in_list: out.append("</ul>"); in_list = False
            out.append(f"<h3>{_inline(s[5:])}</h3>")
        elif s.startswith("- "):
            if not in_list:
                out.append("<ul>"); in_list = True
            out.append(f"<li>{_inline(s[2:])}</li>")
        elif s.startswith("*(") and s.endswith(")*"):
            out.append(f"<p class='disclaimer'>{_inline(s[2:-2])}</p>")
        elif s:
            if in_list: out.append("</ul>"); in_list = False
            out.append(f"<p>{_inline(s)}</p>")
    if in_list:
        out.append("</ul>")
    return "\n".join(out)

PAGE_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>News Brief</title>
<style>
  body {{ font-family: Georgia, 'Times New Roman', serif; margin: 0;
         background: #fdf8f4; color: #33302b; }}
  .page {{ max-width: 640px; margin: 0 auto; padding: 24px 18px 60px; }}
  h2 {{ color: #a51c30; font-size: 1.7em; margin: 8px 0 4px;
       border-bottom: 3px solid #a51c30; padding-bottom: 8px; }}
  h3 {{ color: #6b5d4f; font-size: 1.15em; margin: 28px 0 8px; }}
  .disclaimer {{ color: #999; font-size: .85em; font-style: italic; }}
  ul {{ padding-left: 1.1em; }}
  li {{ margin: 12px 0; line-height: 1.55; }}
  p {{ line-height: 1.55; }}
  .footer {{ margin-top: 48px; color: #bbb; font-size: .8em;
            text-align: center; }}
</style>
</head>
<body>
<div class="page">
{content}
<div class="footer">Generated {generated}</div>
</div>
</body>
</html>"""


def main():
    print("Harvesting feeds...")
    articles = harvester.harvest_feeds()
    if not articles:
        print("No articles in window — nothing to do.")
        return

    print(f"Building prompt for {len(articles)} articles...")
    # Build the raw dump exactly like the trader pipeline does
    budget = 100_000
    lines = []
    for art in articles:
        line = f"[{art.pub_date.strftime('%H:%M')}] [{art.publication}] {art.title}"
        if art.summary:
            line += f" — {art.summary.replace(chr(10), ' ').strip()}"
        if len(line) > harvester.MAX_CHARS_PER_ITEM:
            line = line[:harvester.MAX_CHARS_PER_ITEM] + " …[truncated]"
        if len(line) + 1 <= budget:
            budget -= (len(line) + 1)
            lines.append(line)

    now_str = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    user_prompt = "\n\n".join([
        "=" * 80,
        f"NEWS RAW DATA DUMP | {now_str}",
        f"ENTRIES INCLUDED: {len(lines)}",
        "=" * 80,
        "",
        "\n".join(lines),
        "",
        "=" * 80,
        "END OF RAW DATA DUMP",
    ])

    print("Calling LLM...")
    brief, model_used = harvester.llm_prepare_file(user_prompt)
    if not brief:
        raise SystemExit("All LLM models failed validation.")

    # Backstop: prompts are advisory. Guarantee no excluded-topic content
    # reaches the page even if the model ignores the instructions.
    brief, n_scrubbed = harvester.scrub_excluded_topics(brief)
    if n_scrubbed:
        print(f"Scrubbed {n_scrubbed} excluded-topic bullet(s) from the brief.")
    if len(brief.strip()) < 200:
        raise SystemExit("Brief was almost entirely excluded content; nothing left to publish.")

    html = PAGE_TEMPLATE.format(
        content=md_to_html(brief),
        generated=now_str + f" (via {model_used})",
    )
    Path("site/index.html").parent.mkdir(exist_ok=True)
    Path("site/index.html").write_text(html, encoding="utf-8")
    print(f"Wrote site/index.html ({len(html):,} chars).")


if __name__ == "__main__":
    main()
