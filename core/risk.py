"""Transparent risk classification shown in reports.

The risk level combines two inputs that exist in the backend:
  * the classifier verdict and its model score, and
  * the severity of rule-based indicators found in the posting text.
It is a heuristic summary, not a calibrated fraud probability.
"""

HIGH_SCORE = 0.85


def risk_points(is_fake, fake_probability, warnings):
    pts = 2 if is_fake else 0
    if (fake_probability or 0) >= HIGH_SCORE:
        pts += 1
    high = sum(1 for w in warnings if w.get("severity") == "high")
    medium = sum(1 for w in warnings if w.get("severity") == "medium")
    pts += min(high, 2)
    if medium:
        pts += 1
    return pts


def risk_factors(is_fake, fake_probability, warnings) -> list:
    """The exact contributions behind the risk level: list of (description, points)."""
    out = [("Classifier verdict: " + ("Potentially Fake" if is_fake else "Likely Genuine"), 2 if is_fake else 0)]
    out.append((f"Model fake score {'at or above' if (fake_probability or 0) >= HIGH_SCORE else 'below'} "
                f"{int(HIGH_SCORE * 100)}%", 1 if (fake_probability or 0) >= HIGH_SCORE else 0))
    high = sum(1 for w in warnings if w.get("severity") == "high")
    medium = sum(1 for w in warnings if w.get("severity") == "medium")
    out.append((f"High-severity text indicators found: {high} (max 2 counted)", min(high, 2)))
    out.append((f"Medium-severity text indicators found: {medium}", 1 if medium else 0))
    return out


def risk_level(is_fake, fake_probability, warnings) -> str:
    """Return 'Low', 'Medium' or 'High'."""
    pts = risk_points(is_fake, fake_probability, warnings or [])
    return "High" if pts >= 3 else "Medium" if pts >= 1 else "Low"
