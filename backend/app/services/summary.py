"""
Template-based plain-English summary generator.
Produces a 3-5 sentence summary of market conditions.
"""

from __future__ import annotations

from app.models import CategoryResult, ExecutionResult


def generate_summary(
    decision: str,
    mode: str,
    market_quality_score: int,
    categories: dict[str, CategoryResult],
    execution: ExecutionResult,
) -> str:
    """
    Generate a 3-5 sentence summary using actual metric values.

    Structure:
    1. Decision sentence
    2. Key driver (SPY vs 200d MA, VIX)
    3. Breadth
    4. Risk factor (if any)
    5. Execution quality
    """
    sentences: list[str] = []

    # 1. Decision sentence
    condition_word = {
        "YES": "favorable",
        "CAUTION": "mixed",
        "NO": "unfavorable",
    }.get(decision, "uncertain")
    mode_label = "swing" if mode == "swing" else "day"
    sentences.append(
        f"Market conditions are broadly {condition_word} for {mode_label} trading."
    )

    # 2. Key driver: SPY vs 200d MA + VIX
    trend_cat = categories.get("trend")
    vol_cat = categories.get("volatility")

    spy_200d_val = ""
    spy_200d_dir = "above"
    if trend_cat and "spy_vs_200d" in trend_cat.metrics:
        val = trend_cat.metrics["spy_vs_200d"].value
        try:
            numeric_val = float(val)
            spy_200d_val = f"{abs(numeric_val):.1f}%"
            spy_200d_dir = "above" if numeric_val >= 0 else "below"
        except (ValueError, TypeError):
            spy_200d_val = str(val)

    vix_val = ""
    if vol_cat and "vix_level" in vol_cat.metrics:
        vix_val = str(vol_cat.metrics["vix_level"].value)

    if spy_200d_val and vix_val:
        sentences.append(
            f"SPY is trading {spy_200d_val} {spy_200d_dir} its 200d MA with VIX at {vix_val}."
        )

    # 3. Breadth
    momentum_cat = categories.get("momentum")
    breadth_cat = categories.get("breadth")

    sectors_momentum = ""
    if momentum_cat and "sectors_above_20d" in momentum_cat.metrics:
        sectors_momentum = str(momentum_cat.metrics["sectors_above_20d"].value)

    breadth_note = ""
    if breadth_cat:
        if breadth_cat.score < 50:
            breadth_note = ", though breadth is narrowing"
        elif breadth_cat.score < 70:
            breadth_note = " with moderate breadth"

    if sectors_momentum:
        sentences.append(
            f"{sectors_momentum} sectors show positive momentum{breadth_note}."
        )

    # 4. Risk factor (conditional)
    risk_parts: list[str] = []

    # FOMC proximity
    macro_cat = categories.get("macro")
    if macro_cat and "fomc_proximity" in macro_cat.metrics:
        fomc_days = macro_cat.metrics["fomc_proximity"].value
        try:
            fomc_days_int = int(float(fomc_days))
            if fomc_days_int <= 7:
                risk_parts.append(f"FOMC in {fomc_days_int} days")
        except (ValueError, TypeError):
            pass

    # VIX elevated
    if vol_cat and vol_cat.score < 50:
        risk_parts.append("VIX elevated")

    # Breadth diverging
    if breadth_cat and breadth_cat.score < 40:
        risk_parts.append("breadth diverging")

    if risk_parts:
        sentences.append(f"Note: {' / '.join(risk_parts)}.")

    # 5. Execution quality
    exec_score = execution.score
    if exec_score >= 75:
        exec_quality = "strong"
    elif exec_score >= 50:
        exec_quality = "moderate"
    else:
        exec_quality = "weak"

    # Find best component for detail
    best_comp = max(
        execution.components.values(),
        key=lambda c: c.value,
        default=None,
    )
    detail = ""
    if best_comp:
        detail = f" {best_comp.label} leads at {best_comp.value}%."

    sentences.append(
        f"Breakout follow-through is {exec_quality}.{detail}"
    )

    return " ".join(sentences)
