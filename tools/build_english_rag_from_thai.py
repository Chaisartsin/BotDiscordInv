"""Build approved English RAG CSVs from the matching Thai curriculum metadata.

The Thai files remain the source of truth for row order, topics, and citations.
This helper replaces the learner-facing fields with reviewed English copy while
preserving each row's category and source URL. Run from the project root:
    python tools/build_english_rag_from_thai.py
"""

from __future__ import annotations

import csv
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
KNOWLEDGE = ROOT / "data" / "knowledge"
FIELDS = [
    "id", "category", "level", "title", "text", "key_points",
    "common_mistake", "example", "questions", "tags", "source_name",
    "source_url", "reviewed_on", "language", "approved_for_rag", "version",
]

# (Thai input file, English output file, ID prefix, English title/text by Thai ID)
SPECS = [
    (
        "RAG_Approved_01_Foundations.csv",
        "RAG_Approved_01_Foundations_EN.csv",
        "EF",
        {
            "F001": ("Saving and Investing", "Saving is generally for emergency money and short-term needs that must remain accessible. Investing puts money into assets that may grow over time, but their value can fall and returns are not guaranteed."),
            "F002": ("Stocks Represent Company Ownership", "A share represents an ownership interest in a company. Shareholders may benefit from price gains or dividends, but they can also lose money and common shareholders are last in line if a company is liquidated."),
            "F003": ("Stock Total Return: Price and Dividends", "A stock's total return includes its price change and any dividends received. Trading costs and fees reduce the return an investor actually keeps."),
            "F004": ("What Is a Bond?", "A bond is a loan from an investor to an issuer such as a government or company. The issuer promises interest and repayment under stated terms, but it can default."),
            "F005": ("Key Bond Risks", "Bonds can face credit, interest-rate, inflation, liquidity, and call risks. When market interest rates rise, the market value of existing lower-rate bonds often falls."),
            "F006": ("What Is a Mutual Fund?", "A mutual fund pools money from many investors and invests according to a stated objective. It can diversify a portfolio, but professional management and past performance do not guarantee a profit."),
            "F007": ("What Is an ETF?", "An exchange-traded fund holds a basket of securities and trades on an exchange during the day like a stock. An ETF can be diversified, but a narrowly focused fund may still be concentrated."),
            "F008": ("Index Funds and Passive Investing", "An index fund seeks to track a market index before fees rather than select investments actively. It can still lose value and may not match the index exactly because of fees and tracking error."),
            "F009": ("How Compounding Works", "Compounding occurs when prior gains remain invested and can generate additional gains. It also works in reverse when losses reduce the amount available to recover, and assumed returns are never promises."),
            "F010": ("Goals and Time Horizon", "An investment goal should state what the money is for and when it will be needed. A short time horizon usually leaves less time to recover from market declines."),
            "F011": ("Emergency Savings and High-Interest Debt", "Before taking investment risk, beginners should consider essential expenses, emergency savings, and costly debt. Interest on high-rate debt can outweigh uncertain investment returns."),
            "F012": ("Total Return and Annualized Return", "Total return measures all gains, income, and costs over a holding period. Annualized return helps compare investments held for different lengths of time by reflecting compounding."),
        },
    ),
    (
        "RAG_Approved_02_Risk_Portfolio.csv",
        "RAG_Approved_02_Risk_Portfolio_EN.csv",
        "ER",
        {
            "R001": ("Risk Tolerance and Risk Capacity", "Risk tolerance is the amount of uncertainty and loss a person is willing and able to bear. It depends on goals, time horizon, financial resources, and reliance on the money—not just comfort with risk."),
            "R002": ("Risk and Potential Return", "Investments with greater potential returns often involve greater potential losses. Taking more risk does not guarantee a higher return."),
            "R003": ("Time Helps but Does Not Remove Risk", "A longer horizon can provide more time to recover from volatility, but it cannot make losses impossible. Investments should still fit the goal and the money's required date."),
            "R004": ("Asset Allocation", "Asset allocation is the division of a portfolio among stocks, bonds, cash, and other asset types. The appropriate mix depends on a person's goals, horizon, and ability to handle losses."),
            "R005": ("Diversification", "Diversification spreads investments across and within asset classes so one company, sector, or event matters less. It can reduce concentration risk, but it cannot eliminate a broad market decline."),
            "R006": ("Overlapping Fund Holdings", "Owning several funds does not automatically create diversification. Funds with different names can hold many of the same companies, sectors, or countries."),
            "R007": ("Concentration Risk", "Concentration risk arises when much of a portfolio depends on one company, sector, country, or asset. A single adverse event can then have an outsized effect on the portfolio."),
            "R008": ("Volatility", "Volatility describes the size and frequency of price movements. It signals uncertainty, but a temporary price change is not automatically a permanent loss."),
            "R009": ("Liquidity Risk", "Liquidity is the ability to buy or sell an asset quickly without moving its price much. Less-liquid investments can have wide bid-ask spreads and may be difficult to sell when cash is needed."),
            "R010": ("Rebalancing a Portfolio", "Price changes can move a portfolio away from its target allocation. Rebalancing restores the planned mix through trades or new contributions while considering costs and taxes."),
            "R011": ("Dollar-Cost Averaging", "Dollar-cost averaging means investing the same amount at regular intervals regardless of market direction. It can support discipline, but it does not prevent losses or make a poor investment suitable."),
            "R012": ("How Fees Affect Returns", "Fees and expenses reduce the money that remains invested and able to compound. Small annual differences can have meaningful long-term effects, and zero commission does not mean zero cost."),
        },
    ),
    (
        "RAG_Approved_03_Orders_Research.csv",
        "RAG_Approved_03_Orders_Research_EN.csv",
        "EO",
        {
            "O001": ("Bid, Ask, and Spread", "The bid is the highest price a buyer offers, and the ask is the lowest price a seller accepts. Their difference, the spread, is an implicit cost of entering and leaving a position."),
            "O002": ("Market Orders", "A market order prioritizes prompt execution rather than a specific price. In a fast or illiquid market, the execution price can differ from the quote displayed before the order was sent."),
            "O003": ("Limit Orders", "A limit order sets the highest acceptable purchase price or lowest acceptable sale price. It controls price if filled, but the trade may not occur."),
            "O004": ("Stop Orders and Stop Losses", "A stop order becomes a market order after the stop price is reached. It can support an exit plan, but gaps and rapid volatility mean the final execution price is not guaranteed."),
            "O005": ("Stop-Limit Orders", "A stop-limit order activates a limit order when its stop price is reached. It gives more price control than a stop market order, but may remain unfilled if the market moves past the limit."),
            "O006": ("Slippage", "Slippage is the difference between an expected price and the actual execution price. Volatility, low liquidity, order size, and market speed can all increase it."),
            "O007": ("Cash Accounts and Margin Accounts", "A cash account uses the investor's own settled funds. A margin account uses borrowed money and can magnify both gains and losses, including losses beyond the deposited amount."),
            "O008": ("Short Selling", "Short selling involves borrowing shares, selling them, and later buying them back. Because a share price can rise without a fixed ceiling, losses on a short position can be very large."),
            "O009": ("Margin Calls and Forced Liquidation", "If account equity falls below requirements, a broker may require additional funds or sell securities to cover the shortfall. Account agreements may allow this without waiting for the investor's approval."),
            "O010": ("Investment Due Diligence", "Due diligence is the process of checking a business, its financial information, risks, competitors, and fit with a stated objective using multiple sources. It is not simply collecting evidence for an existing opinion."),
            "O011": ("What a 10-K Can Tell You", "A U.S. public company's Form 10-K describes its business, risks, management discussion, audited financial statements, and notes. Reading several sections together provides more context than a single earnings number."),
            "O012": ("Using 10-Q and 8-K Filings", "A 10-Q is a quarterly report, while an 8-K reports certain material events between reporting periods. A headline alone is not enough; the filing's date, details, and financial implications matter."),
            "O013": ("Income Statements", "An income statement reports revenue, costs, expenses, and profit or loss for a period. Accounting profit is useful information, but it is not the same as cash received."),
            "O014": ("Balance Sheets", "A balance sheet shows assets, liabilities, and shareholders' equity at a point in time. It helps readers consider liquidity, debt structure, and the company's capital base."),
            "O015": ("Cash Flow Statements", "A cash flow statement shows cash from operating, investing, and financing activities. It helps assess whether accounting earnings are being converted into cash and how the company uses funds."),
            "O016": ("EPS and P/E in Context", "Earnings per share divides profit by common shares, and the price-to-earnings ratio compares share price with earnings. Both require context about business quality, one-time items, growth, and comparable companies."),
            "O017": ("Choosing a Comparable Benchmark", "A benchmark is a standard used to evaluate investment performance. A useful comparison has similar assets, market exposure, and risk, and should be evaluated over a meaningful period."),
            "O018": ("Measuring Performance After Costs", "Performance should include price changes, dividends or interest, and all relevant costs. Gross gains can overstate results when frequent trading, fees, or inflation are ignored."),
        },
    ),
    (
        "RAG_Approved_04_Psychology_Safety.csv",
        "RAG_Approved_04_Psychology_Safety_EN.csv",
        "EP",
        {
            "P001": ("FOMO: Fear of Missing Out", "FOMO is pressure to buy because a price is rising or others are talking about an investment. It can cause people to skip research, valuation, risk checks, and their own plan."),
            "P002": ("Panic Selling", "Panic selling is selling from fear without checking whether the original facts or objective changed. Short-term volatility can trigger emotion, so a written process can help separate news from noise."),
            "P003": ("Overtrading and Accumulated Costs", "Frequent trading can add commissions, spreads, and emotional errors without adding useful information. Each trade should have a reason that fits a defined plan and be reviewed after costs."),
            "P004": ("Limits of Social Sentiment", "Social-sentiment tools can rely on incomplete, stale, inaccurate, or manipulated posts. They are not price predictions and should not replace primary sources or independent research."),
            "P005": ("Do Not Rely on a Hot Tip", "Tips from acquaintances, chat groups, or influencers may be wrong, conflicted, or part of a fraud. Check official information and do not share personal or financial details because of a promotion."),
            "P006": ("Guaranteed High Returns Are a Warning Sign", "Every investment has risk, so promises of high returns with little or no risk deserve careful scrutiny. A guarantee may signal fraud or a risk that has not been disclosed."),
            "P007": ("Pressure and False Urgency", "Fraudsters often claim that an opportunity must be accepted immediately. A legitimate decision should allow time to read documents, ask questions, and verify the person making the offer."),
            "P008": ("Unsolicited Investment Contact", "Unexpected messages, calls, or groups can be the start of an investment scam. Verify identities independently and never provide passwords, financial information, or money before checking the provider."),
            "P009": ("Checking Providers and Conflicts", "Before using an investment provider, verify registration through official channels and understand its fees. Ask how the person is paid and whether compensation creates a conflict of interest."),
            "P010": ("Pump-and-Dump Schemes", "A pump-and-dump scheme promotes an asset with misleading information to raise its price before organizers sell. People who buy after the promotion may be left with an asset that drops sharply."),
            "P011": ("Ponzi Schemes", "A Ponzi scheme pays earlier participants with money from newer participants instead of genuine business profits. It depends on a continuing inflow of money and often collapses when withdrawals increase."),
            "P012": ("Relationship Investment Scams", "Scammers may build friendship or romance before steering a person to a fake investment platform. Personal trust is not financial verification, especially when a platform blocks withdrawals or requests extra payments."),
            "P013": ("Writing a Plan Before an Order", "A decision plan can state the reason for an investment, position size, risks, and facts that would change the thesis. Writing it before emotions rise makes the process easier to review."),
            "P014": ("Decision Quality Versus Outcome", "A profitable result can be luck, and a loss can occur despite a sound process. Review the evidence, risk, position size, and adherence to the plan separately from a single outcome."),
        },
    ),
    (
        "RAG_Approved_05_Macro_News.csv",
        "RAG_Approved_05_Macro_News_EN.csv",
        "EM",
        {
            "M001": ("Real GDP and Nominal GDP", "GDP measures the value of goods and services produced in an economy. Real GDP removes the effect of price changes, so it is more useful for distinguishing output growth from inflation."),
            "M002": ("CPI, PPI, and PCE Inflation Measures", "CPI tracks consumer prices, PPI focuses on producer prices, and PCE measures consumption prices with a different method and weighting. They answer related but different questions and should not be used interchangeably."),
            "M003": ("Interest Rates, Borrowing, and Spending", "Lower interest rates can reduce borrowing costs, while higher rates can restrain borrowing and spending. Market reactions depend on expectations and economic conditions, so a rate change is not automatically good or bad for every asset."),
            "M004": ("Interest Rates and Bond Prices", "Existing bond prices and market interest rates generally move in opposite directions. When new bonds offer higher rates, older lower-rate bonds often need a lower price to remain competitive."),
            "M005": ("Employment Data and Unemployment", "Employment reports and unemployment rates describe conditions in the labor market. Markets may also focus on trends, revisions, and whether the result differs from expectations."),
            "M006": ("Economic Data Versus Expectations", "Prices often reflect expectations before a report is released. The market response may therefore depend more on the difference between actual and expected data than on whether a number sounds good or bad alone."),
            "M007": ("Company News Versus Macro News", "A single stock can move because of company results, while an index can move because of inflation, rates, or economic confidence. Several forces can occur together, so avoid assigning every price move to one headline."),
            "M008": ("Inflation and Real Return", "Real return is the return after considering inflation and therefore reflects purchasing power. A positive account balance can still lose purchasing power if it grows more slowly than prices."),
            "M009": ("PMI and Business Activity", "A purchasing managers' index summarizes survey responses about orders, production, employment, inventories, and deliveries. A reading above or below 50 commonly indicates expansion or contraction from the prior month, not a percentage growth rate."),
            "M010": ("A Process for Reading Financial News", "When reading news, check the source, date, underlying facts, comparisons, and uncertainty. Consider how the information could affect revenue, costs, cash, or risk before drawing conclusions."),
        },
    ),
]


def supporting_fields(title: str, category: str) -> dict[str, str]:
    """Produce concise, neutral study prompts for each reviewed topic."""
    topic = title.lower()
    return {
        "key_points": (
            f"Learn the definition and limits of {topic}; identify relevant risks, "
            "costs, and assumptions; use reliable sources before acting."
        ),
        "common_mistake": (
            f"Treating {topic} as a guarantee or a personalized recommendation "
            "instead of a concept that needs context."
        ),
        "example": (
            f"Example: A beginner compares the facts, risks, costs, and time horizon "
            f"before applying the idea of {topic}."
        ),
        "questions": (
            f"What does {topic} mean?|What are the main limits or risks of {topic}?"
        ),
        "tags": f"english,beginner,investing education,{category.replace('_', ' ')},{topic}",
    }


def build() -> None:
    total = 0
    for input_name, output_name, prefix, translations in SPECS:
        with (KNOWLEDGE / input_name).open(encoding="utf-8-sig", newline="") as source:
            source_rows = list(csv.DictReader(source))

        if set(translations) != {row["id"] for row in source_rows}:
            raise ValueError(f"Translation IDs do not match {input_name}")

        output_rows = []
        for row in source_rows:
            title, text = translations[row["id"]]
            result = {field: row.get(field, "") for field in FIELDS}
            result.update(supporting_fields(title, row["category"]))
            result.update(
                id=f"{prefix}{row['id'][1:]}",
                title=title,
                text=text,
                reviewed_on="2026-08-12",
                language="en",
                approved_for_rag="yes",
                version="1.0",
            )
            output_rows.append(result)

        with (KNOWLEDGE / output_name).open("w", encoding="utf-8", newline="") as target:
            writer = csv.DictWriter(target, fieldnames=FIELDS, quoting=csv.QUOTE_ALL)
            writer.writeheader()
            writer.writerows(output_rows)
        total += len(output_rows)
        print(f"{output_name}: {len(output_rows)} rows")
    print(f"Created {total} English RAG rows.")


if __name__ == "__main__":
    build()
