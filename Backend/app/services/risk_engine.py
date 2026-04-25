from app.models.transaction import TransactionStatus


def blend_scores(rule_score: float, ml_score: float) -> float:
    score = (rule_score * 0.6) + (ml_score * 0.4)
    return max(0.0, min(100.0, score))


def classify_risk(risk_score: float) -> TransactionStatus:
    if risk_score <= 40:
        return "normal"
    if risk_score <= 70:
        return "suspicious"
    return "flagged"


def confidence_from_score(score: float, status: TransactionStatus) -> float:
    if status == "normal":
        return max(55.0, 100.0 - score)
    return max(55.0, score)
