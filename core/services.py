"""Application service: validate -> predict -> add warnings -> store."""
from core import database
from core.red_flags import find_red_flags
from core.risk import risk_level


def analyze_job(registry, db_path, clean_job: dict, model_key=None) -> dict:
    """Run the prediction for an already validated job and persist it.

    Returns the stored prediction dict (including its database id).
    """
    result = registry.predict(clean_job, model_key)
    result["warnings"] = find_red_flags(clean_job, result)
    result["risk"] = risk_level(result["is_fake"], result["fake_probability"], result["warnings"])
    result["id"] = database.save_prediction(db_path, clean_job, result)
    return result
