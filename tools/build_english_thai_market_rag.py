"""Generate independent English SET/SEC RAG entries from Thai source metadata.

Preserves source URLs and review dates. English bodies are authored educational
copy, not machine translation. Human approval remains ``approved_for_rag=yes``.
"""

from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KNOWLEDGE = ROOT / "data" / "knowledge"
FIELDS = [
    "id",
    "category",
    "level",
    "title",
    "text",
    "key_points",
    "common_mistake",
    "example",
    "questions",
    "tags",
    "source_name",
    "source_url",
    "reviewed_on",
    "language",
    "approved_for_rag",
    "version",
    "source_owner",
]

SET_EN = {
    "SET001": {
        "title": "Listed shares represent ownership in a company",
        "text": "Ordinary shares traded on the Stock Exchange of Thailand represent ownership interests issued by public companies. Shareholders may benefit from price changes or dividends, but listing does not guarantee principal, dividends, or rising prices.",
        "key_points": "Shareholders hold ownership rights attached to the shares; prices move with information and supply and demand; dividends depend on earnings and related decisions.",
        "common_mistake": "Treating a SET-listed share as deposit-safe merely because the company is listed.",
        "example": "Buying 100 shares creates economic rights proportional to those shares, without a guaranteed return of capital.",
        "questions": "What is a listed share?|Does buying shares make me an owner?|Does a SET share guarantee principal?",
        "tags": "SET,Thai stocks,ordinary shares,ownership,dividend",
        "source_name": "SET — market overview",
    },
    "SET002": {
        "title": "How SET Index differs from the TRI total-return index",
        "text": "A price index mainly tracks security price changes. A total return index (TRI) also accounts for dividends and certain rights under a reinvestment assumption, so it is often better for long-horizon total-return comparisons.",
        "key_points": "Price indexes omit some cash flows; TRI includes dividends and some rights; match the benchmark to the return you want to measure.",
        "common_mistake": "Comparing a dividend-inclusive portfolio with the price-only SET Index and claiming the portfolio beat the market.",
        "example": "If prices are flat but dividends are paid, TRI can rise while the price index is unchanged.",
        "questions": "How does SET Index differ from SET TRI?|Does TRI include dividends?|Which index should I use as a benchmark?",
        "tags": "SET Index,SET TRI,total return index,benchmark",
        "source_name": "SET — TRI index information",
    },
    "SET003": {
        "title": "Read market cap, P/E, P/BV, and dividend yield carefully",
        "text": "SET market summaries show market capitalization and ratios such as P/E, P/BV, and dividend yield. These figures are starting points for comparison, not standalone proof that a share is cheap, expensive, high quality, or safe.",
        "key_points": "Market cap is price times shares; P/E depends on earnings quality and sustainability; a high yield can result from a falling price.",
        "common_mistake": "Buying only because P/E is low or yield is high without checking debt, cash flow, and one-off items.",
        "example": "A low P/E may reflect expectations of falling earnings, so further company evidence is required.",
        "questions": "What is market cap?|Does a low P/E always mean undervalued?|Is a high dividend yield always good?",
        "tags": "market cap,P/E,P/BV,dividend yield,valuation,SET",
        "source_name": "SET — equity market summary",
    },
    "SET004": {
        "title": "Volume, trading value, and liquidity",
        "text": "SET reports volume and trading value to show market activity. Liquidity is the ability to buy or sell without moving price much, so investors should also consider bid-ask spreads and order size.",
        "key_points": "High volume does not guarantee rising prices; illiquid shares can have wide spreads; large orders may fill at multiple prices.",
        "common_mistake": "Buying solely because volume rises without checking whether buying or selling pressure and spreads support the move.",
        "example": "If the bid is 10.00 and the ask is 10.20, an immediate buyer starts with about 0.20 of spread cost per share.",
        "questions": "What does volume show?|How does trading value differ from volume?|What risk does low liquidity create?",
        "tags": "SET,volume,trading value,liquidity,bid ask spread",
        "source_name": "SET — market statistics glossary",
    },
    "SET005": {
        "title": "How limit orders differ from market orders",
        "text": "A limit order sets the highest buy price or lowest sell price you will accept, controlling price if filled but not guaranteeing a fill. A market order seeks prompt execution at the best available prices and may fill across multiple price levels.",
        "key_points": "Limit controls price, not completion; market prioritizes speed and has price risk; liquidity affects slippage.",
        "common_mistake": "Using a market order in an illiquid share and expecting the full size at the single displayed quote.",
        "example": "If little size is offered at 10.00, the rest of a market buy may fill at 10.10 or higher.",
        "questions": "How do limit and market orders differ?|Why might an order not fill?|What is slippage?",
        "tags": "SET,limit order,market order,slippage,order types",
        "source_name": "SET — order types",
    },
    "SET006": {
        "title": "ATO, ATC, FAK, and FOK are conditional order types",
        "text": "ATO targets the opening price and ATC targets the closing price within designated windows. FAK fills immediately as much as possible and cancels the rest. FOK must fill entirely at once or the whole order is cancelled.",
        "key_points": "ATO and ATC do not lock a known price in advance; FAK allows partial fills; FOK requires a complete immediate fill.",
        "common_mistake": "Sending ATC while assuming the closing price is already known.",
        "example": "A FOK buy for 1,000 shares cancels entirely if only 900 can fill immediately.",
        "questions": "What is ATO?|What is ATC?|How does FAK differ from FOK?",
        "tags": "SET,ATO,ATC,FAK,FOK,order condition",
        "source_name": "SET — order types",
    },
    "SET007": {
        "title": "XD, XR, and XW marks mean the price excludes a right",
        "text": "On an X-marked day, the traded price excludes a corporate entitlement for that cycle—XD for dividends, XR for subscription rights, and XW for warrant rights. Buyers that day do not receive that cycle's entitlement.",
        "key_points": "Check the ex-date before buying; prices often adjust for the entitlement value; an X mark is not automatically a sign of company trouble.",
        "common_mistake": "Seeing a price drop on XD and concluding the business worsened without accounting for the dividend carve-out.",
        "example": "A buyer on the XD date does not receive that declared dividend even if the shares are held afterward.",
        "questions": "What is XD?|What is XR?|Do XD buyers receive the dividend?|Why can price fall after XD?",
        "tags": "SET,XD,XR,XW,corporate action,dividend,rights",
        "source_name": "SET — order types and corporate marks",
    },
    "SET008": {
        "title": "Thai-listed ETFs trade like shares during the day",
        "text": "An ETF is an open-end fund listed on the exchange. Its price moves during the day and the fund usually tracks a basket or index, giving access to many holdings through one unit while still carrying the risks of the underlying assets.",
        "key_points": "ETFs trade through a securities account; diversification depends on holdings; returns can differ from the index because of fees and tracking error.",
        "common_mistake": "Assuming every ETF is globally diversified when some hold a single sector or theme.",
        "example": "A sector ETF can fall sharply if that sector declines even though it holds many companies.",
        "questions": "What is a Thai ETF?|Does an ETF guarantee index matching?|Can a thematic ETF still be concentrated?",
        "tags": "SET,ETF,index tracking,tracking error,diversification",
        "source_name": "SET — ETF introduction",
    },
    "SET009": {
        "title": "ETF creation, redemption, and premium or discount",
        "text": "Authorized participants can create or redeem ETF units against the underlying basket, which helps keep market price near net asset value. Investors still may buy at a premium or sell at a discount, especially when liquidity is thin.",
        "key_points": "Creation and redemption support price alignment; premiums and discounts can still appear; compare market price with NAV before trading.",
        "common_mistake": "Ignoring a large premium and overpaying relative to the fund's underlying value.",
        "example": "If NAV implies 10.00 but the ETF trades at 10.30, the buyer pays a 3% premium before other costs.",
        "questions": "What is ETF NAV?|Why can an ETF trade at a premium?|Who creates and redeems units?",
        "tags": "SET,ETF,NAV,premium,discount,creation redemption",
        "source_name": "SET — ETF introduction",
    },
    "SET010": {
        "title": "Leveraged and inverse ETFs magnify short-term moves",
        "text": "Some ETFs seek a multiple of daily index returns or the opposite daily move. Compounding over multiple days can make longer-term results differ from the stated multiple, so they are advanced tools rather than beginner buy-and-hold products.",
        "key_points": "Daily reset products behave differently over multi-day holds; leverage magnifies losses as well as gains; beginners should understand the reset mechanic before use.",
        "common_mistake": "Holding a 2x daily ETF for months and expecting twice the index's long-term return.",
        "example": "In a volatile sideways market, a leveraged daily ETF can lose value even if the index ends near its start.",
        "questions": "What is a leveraged ETF?|Why can multi-day results differ?|Are inverse ETFs suitable for beginners?",
        "tags": "SET,leveraged ETF,inverse ETF,daily reset,advanced product",
        "source_name": "SET — leveraged and inverse ETF information",
    },
    "SET011": {
        "title": "Depositary receipts (DR) give exposure to foreign shares",
        "text": "A depositary receipt listed in Thailand represents an interest linked to an underlying foreign security. It can simplify access, but currency, issuer, custody, and underlying-company risks still apply.",
        "key_points": "A DR is not identical to holding the foreign share directly; FX can change local returns; read the product terms and underlying risks.",
        "common_mistake": "Assuming a Thai-listed DR removes foreign-market and currency risk.",
        "example": "If the foreign share is flat in local currency but the foreign currency weakens, the DR's baht value can fall.",
        "questions": "What is a DR?|Does a DR eliminate currency risk?|What risks remain with depositary receipts?",
        "tags": "SET,DR,depositary receipt,foreign shares,currency risk",
        "source_name": "SET — DR introduction",
    },
    "SET012": {
        "title": "Compare DR fees, tracking, and liquidity before buying",
        "text": "DR products can differ in fees, tracking quality, corporate-action handling, and trading liquidity. A familiar underlying name is not enough to choose among DRs without reading those product details.",
        "key_points": "Check ongoing costs and spreads; tracking can diverge; thin liquidity raises execution cost.",
        "common_mistake": "Choosing the first DR with a familiar ticker without comparing fees and liquidity.",
        "example": "Two DRs on related underlyings can have different spreads, making the cheaper headline fee more expensive after trading costs.",
        "questions": "What should I compare across DRs?|How do fees affect DR returns?|Why does DR liquidity matter?",
        "tags": "SET,DR,fees,liquidity,tracking",
        "source_name": "SET — DR introduction",
    },
    "SET013": {
        "title": "REITs package property income with market price risk",
        "text": "A REIT pools capital into income-producing property or related assets and can distribute rental income, while unit prices can still fall with interest rates, occupancy, leverage, or sentiment.",
        "key_points": "Income is not guaranteed; price volatility remains; leverage and property concentration matter.",
        "common_mistake": "Treating REIT yield as a fixed deposit substitute.",
        "example": "If vacancies rise, distributions and unit prices can both decline even though the REIT remains listed.",
        "questions": "What is a REIT?|Is REIT income guaranteed?|What risks do REITs carry?",
        "tags": "SET,REIT,property income,yield,interest rate risk",
        "source_name": "SET — REIT listing information",
    },
    "SET014": {
        "title": "Beginner SET research starts with verified company facts",
        "text": "Educational SET materials encourage beginners to verify company information, financial statements, and risks before acting on headlines. Social posts and tips are not substitutes for primary disclosures.",
        "key_points": "Prefer official disclosures; separate facts from opinions; check dates and conflicting evidence.",
        "common_mistake": "Buying from an unverified tip without reading current company filings.",
        "example": "A viral claim of guaranteed growth should be checked against the company's latest reported numbers and risks.",
        "questions": "Where should beginners start SET research?|Are tips enough?|Why verify disclosures?",
        "tags": "SET,research,disclosure,beginner,verification",
        "source_name": "SET Invest Now — beginner knowledge",
    },
    "SET015": {
        "title": "SET market data supports learning, not guaranteed forecasts",
        "text": "Exchange market pages provide educational and informational market data. Past prices, volumes, and ratios can support study, but they do not predict future returns or remove investment risk.",
        "key_points": "Historical data is descriptive; forecasts remain uncertain; combine data with goals and risk capacity.",
        "common_mistake": "Assuming recent market strength proves the next purchase will profit.",
        "example": "A strong week of index gains does not guarantee that buying today will be profitable next week.",
        "questions": "Can SET data guarantee returns?|What is market data useful for?|Does past performance predict the future?",
        "tags": "SET,market data,education,uncertainty,no guarantee",
        "source_name": "SET — market overview",
    },
}

SEC_EN = {
    "SEC001": {
        "title": "Thailand's SEC protects investors through regulation",
        "text": "The Securities and Exchange Commission of Thailand supervises capital-market conduct and provides investor-education resources. Regulation reduces some risks of misconduct but cannot eliminate market losses.",
        "key_points": "The SEC sets and enforces rules; education helps investors spot risks; regulation is not a profit guarantee.",
        "common_mistake": "Believing SEC oversight means every investment product is safe.",
        "example": "An approved product can still fall in value when markets or issuers perform poorly.",
        "questions": "What does the Thai SEC do?|Does SEC oversight guarantee profits?|Where can investors find SEC education?",
        "tags": "SEC Thailand,investor protection,regulation,education",
        "source_name": "SEC Thailand — investors",
    },
    "SEC002": {
        "title": "Check licensing before trusting an investment offer",
        "text": "Investors should verify whether a person or business is authorized to offer securities or investment services. Unlicensed sellers are a common scam channel, especially with urgency and private transfers.",
        "key_points": "Verify authorization independently; urgency is a warning sign; official channels beat chat screenshots.",
        "common_mistake": "Trusting a tip because a website looks professional.",
        "example": "A stranger demanding an immediate crypto transfer for 'guaranteed daily profit' should be treated as high-risk until independently verified.",
        "questions": "How do I check licensing?|Why is urgency a red flag?|Can a polished website still be a scam?",
        "tags": "SEC,licensing,scam,authorization,verify",
        "source_name": "SEC Thailand — investor alerts",
    },
    "SEC003": {
        "title": "Guaranteed high returns are a classic warning sign",
        "text": "SEC investor materials warn that promises of high, fixed, or guaranteed returns with little risk are common scam markers. Legitimate investments can lose money and do not remove uncertainty.",
        "key_points": "No credible offer removes risk entirely; guarantees plus urgency raise concern; verify before transferring money.",
        "common_mistake": "Accepting 'risk-free 20% a month' claims because many comments appear supportive.",
        "example": "An offer that forbids questions and demands secrecy should be refused and reported through official channels.",
        "questions": "Why are guaranteed returns suspicious?|Can investments be risk-free?|What should I do with a suspicious offer?",
        "tags": "SEC,guaranteed returns,scam warning,investor alert",
        "source_name": "SEC Thailand — investor alerts",
    },
    "SEC004": {
        "title": "Report suspected investment fraud through official channels",
        "text": "When an offer looks fraudulent, preserve evidence and use official complaint or alert channels rather than sending more money to 'unlock' a withdrawal. Do not rely on the suspected seller for recovery advice.",
        "key_points": "Keep records; use official contacts; do not pay recovery fees demanded by the same network.",
        "common_mistake": "Paying an extra fee to a stranger who claims they can release trapped funds.",
        "example": "Screenshot chats, wallet addresses, and payment records before contacting the official reporting channel.",
        "questions": "How should I report a scam?|Should I pay to unlock funds?|What evidence should I keep?",
        "tags": "SEC,report fraud,scam response,evidence",
        "source_name": "SEC Thailand — investor alerts",
    },
    "SEC005": {
        "title": "Investor education covers products, risks, and rights",
        "text": "SEC investor pages explain product types, common risks, and investor rights in accessible language. Education helps beginners ask better questions before committing money.",
        "key_points": "Learn product mechanics first; know your complaint rights; education complements, not replaces, personal judgment.",
        "common_mistake": "Skipping product documents because a salesperson already 'explained everything'.",
        "example": "Before buying a fund, read the objective, fees, and risk disclosures rather than relying only on a brochure highlight.",
        "questions": "What topics does SEC investor education cover?|Why read product documents?|What rights do investors have?",
        "tags": "SEC,investor education,product risk,investor rights",
        "source_name": "SEC Thailand — investor education",
    },
    "SEC006": {
        "title": "Mutual-fund basics for Thai beginners",
        "text": "A mutual fund pools investors' money under a stated policy. It can diversify holdings, but professional management and past returns do not guarantee future profit.",
        "key_points": "Read the fund objective; fees reduce compounding; past performance is not a promise.",
        "common_mistake": "Choosing a fund only because last year's return was highest.",
        "example": "Two funds with similar names can hold very different risks and fee levels.",
        "questions": "What is a mutual fund?|Do fund managers guarantee returns?|Why do fees matter?",
        "tags": "SEC,mutual fund,fees,diversification,past performance",
        "source_name": "SEC Thailand — mutual fund knowledge",
    },
    "SEC007": {
        "title": "Compare mutual funds with objectives and fees, not names",
        "text": "SEC fund information tools help investors compare policies, risks, and expenses. Similar marketing names can hide different strategies, so compare disclosures rather than branding alone.",
        "key_points": "Match the fund to the goal; compare ongoing charges; check risk ratings and holdings concentration.",
        "common_mistake": "Assuming a 'defensive' label means losses are impossible.",
        "example": "A bond fund can still lose market value when interest rates rise.",
        "questions": "How should I compare funds?|Can bond funds lose money?|What should I read besides the fund name?",
        "tags": "SEC,fund comparison,fees,risk rating,objective",
        "source_name": "SEC Thailand — mutual fund information",
    },
    "SEC008": {
        "title": "Use official fund data portals for verified facts",
        "text": "Official mutual-fund information portals publish standardized facts that are more reliable than informal social summaries. Beginners should confirm NAV, fees, and policy on trusted portals.",
        "key_points": "Prefer official data; check dates; screenshots can be outdated or altered.",
        "common_mistake": "Relying on an influencer's screenshot of yesterday's return.",
        "example": "Before transferring money, confirm the fund code and fee table on the official portal.",
        "questions": "Where can I find official fund facts?|Are social screenshots enough?|What details should I confirm?",
        "tags": "SEC,fund portal,NAV,official data,verification",
        "source_name": "SEC Insight Fund portal",
    },
    "SEC009": {
        "title": "Understand risk levels before selecting a fund",
        "text": "Fund risk ratings summarize relative uncertainty, not a promise about future outcomes. A higher rating usually means larger possible swings, including larger losses.",
        "key_points": "Risk ratings are comparative; higher potential return usually means higher loss potential; fit risk to horizon and capacity.",
        "common_mistake": "Picking the highest historical return without reading the risk rating.",
        "example": "An equity fund rated higher risk can fall sharply in a broad market decline.",
        "questions": "What does a fund risk rating mean?|Does higher risk guarantee higher return?|How should beginners use risk ratings?",
        "tags": "SEC,fund risk rating,volatility,investor education",
        "source_name": "SEC Thailand — mutual fund knowledge",
    },
    "SEC010": {
        "title": "Know the difference between advice and general education",
        "text": "General education explains concepts that apply broadly. Personalized advice recommends actions for a specific person's money and situation. SEC materials support education and consumer protection; they are not a substitute for licensed personal advice when that is required.",
        "key_points": "Education is general; advice is personal; bots and articles should not pretend to know your full situation.",
        "common_mistake": "Treating a generic article as a personal buy order.",
        "example": "Learning what diversification means is education; being told which ticker to buy with your salary is personal advice.",
        "questions": "How does education differ from advice?|Can a general article tell me what to buy?|When is licensed advice relevant?",
        "tags": "SEC,financial advice,education,personal advice boundary",
        "source_name": "SEC Thailand — laws and investor guidance",
    },
    "SEC011": {
        "title": "Investors have rights and complaint channels",
        "text": "Investors can study their rights regarding disclosures, fair dealing, and complaint processes. Knowing where to escalate problems is part of safer participation in the market.",
        "key_points": "Keep transaction records; use official complaint paths; rights do not erase market risk.",
        "common_mistake": "Throwing away confirmations and then being unable to support a complaint.",
        "example": "Save order confirmations and fund documents before you need them for a dispute.",
        "questions": "What rights do investors have?|How do I complain?|Do investor rights guarantee profits?",
        "tags": "SEC,investor rights,complaints,records",
        "source_name": "SEC Thailand — investor rights",
    },
    "SEC012": {
        "title": "Suitability and risk disclosure protect decision quality",
        "text": "Suitability processes and risk disclosures exist so products are explained against an investor's situation. Skipping them to 'save time' removes an important safety check.",
        "key_points": "Answer suitability questions honestly; read risk disclosures; mismatch increases harm when losses occur.",
        "common_mistake": "Claiming high risk capacity to unlock a product you do not understand.",
        "example": "A complex product may be unsuitable for a short emergency-fund horizon even if a friend made money with it.",
        "questions": "What is suitability?|Why do risk disclosures matter?|Can unsuitable products still be offered?",
        "tags": "SEC,suitability,risk disclosure,investor protection",
        "source_name": "SEC Thailand — investment services guidance",
    },
    "SEC013": {
        "title": "Digital-asset rules still leave price and fraud risk",
        "text": "Digital-asset regulations define licensing and conduct expectations, but tokens can still be extremely volatile and scams remain common. Rules do not create a guaranteed profit path.",
        "key_points": "Regulation ≠ safety of price; custody and platform risk matter; reject guaranteed-return crypto pitches.",
        "common_mistake": "Assuming a licensed platform makes speculative tokens safe for all savings.",
        "example": "A token can lose most of its value quickly even when traded on a supervised venue.",
        "questions": "Do digital-asset rules remove price risk?|Are crypto returns guaranteed?|What risks remain?",
        "tags": "SEC,digital assets,crypto,regulation,volatility",
        "source_name": "SEC Thailand — digital asset regulations",
    },
    "SEC014": {
        "title": "Read digital-asset risk documents before transferring value",
        "text": "Official digital-asset materials emphasize operational, custody, cyber, and market risks. Beginners should understand how assets are held and how losses can occur before transferring value.",
        "key_points": "Know custody arrangements; phishing is common; irreversible transfers raise stakes.",
        "common_mistake": "Sharing seed phrases or one-time codes with anyone who claims to be support.",
        "example": "A fake support agent asking for a recovery phrase is attempting theft, not help.",
        "questions": "What risks do digital-asset documents highlight?|Should I share a seed phrase?|Why are transfers hard to reverse?",
        "tags": "SEC,digital assets,custody,phishing,operational risk",
        "source_name": "SEC Thailand — digital asset documents",
    },
    "SEC015": {
        "title": "Stay alert to evolving scam patterns in capital markets",
        "text": "Scam tactics change, but patterns often include guaranteed returns, urgency, secrecy, and unofficial payment channels. Ongoing SEC alerts help investors refresh their warning checklist.",
        "key_points": "Update your scam checklist; verify independently; refuse pressure to hide transactions from family.",
        "common_mistake": "Thinking you are too careful to be targeted after reading one old alert.",
        "example": "A new app may reuse old guaranteed-return scripts with different branding.",
        "questions": "What scam patterns keep recurring?|Why do alerts change?|How should beginners respond to pressure?",
        "tags": "SEC,scam patterns,investor alert,urgency,secrecy",
        "source_name": "SEC Thailand — digital asset and investor alerts",
    },
}


def _write_english(thai_name: str, english_name: str, mapping: dict[str, dict], id_prefix: str) -> int:
    thai_path = KNOWLEDGE / thai_name
    english_path = KNOWLEDGE / english_name
    with thai_path.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    output = []
    for row in rows:
        thai_id = row["id"]
        content = mapping[thai_id]
        output.append(
            {
                "id": f"{id_prefix}{thai_id}",
                "category": row["category"],
                "level": row["level"],
                "title": content["title"],
                "text": content["text"],
                "key_points": content["key_points"],
                "common_mistake": content["common_mistake"],
                "example": content["example"],
                "questions": content["questions"],
                "tags": content["tags"],
                "source_name": content["source_name"],
                "source_url": row["source_url"],
                "reviewed_on": row["reviewed_on"],
                "language": "english",
                "approved_for_rag": "yes",
                "version": row.get("version") or "1.0",
                "source_owner": row.get("source_owner") or "curriculum-owner",
            }
        )
    with english_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(output)
    return len(output)


def main() -> None:
    set_count = _write_english(
        "RAG_Approved_06_Thai_SET.csv",
        "RAG_Approved_06_Thai_SET_EN.csv",
        SET_EN,
        "E",
    )
    sec_count = _write_english(
        "RAG_Approved_07_Thai_SEC.csv",
        "RAG_Approved_07_Thai_SEC_EN.csv",
        SEC_EN,
        "E",
    )
    print(f"wrote SET EN rows={set_count} SEC EN rows={sec_count}")


if __name__ == "__main__":
    main()
