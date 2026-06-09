import math
from decimal import Decimal, InvalidOperation
from numbers import Real


class WildfireInteractionFeatureError(ValueError):
    pass


def add_interaction_features(features: dict) -> dict:
    """Return a copy containing the trained model's interaction features."""
    if not isinstance(features, dict):
        raise WildfireInteractionFeatureError(
            "Wildfire features must be a dictionary."
        )

    enriched = dict(features)

    if "RH2M" in enriched:
        enriched["Low_Humidity_Signal"] = (
            100 - _as_number(enriched["RH2M"], "RH2M")
        )

    _add_product(
        enriched,
        "T2M_MAX",
        "Low_Humidity_Signal",
        "T2M_MAX_x_LowHumidity",
    )
    _add_product(
        enriched,
        "WS10M",
        "Low_Humidity_Signal",
        "Wind_x_LowHumidity",
    )
    _add_product(
        enriched,
        "T2M_MAX",
        "WS10M",
        "T2M_MAX_x_WS10M",
    )
    _add_product(
        enriched,
        "Kuraklik_Olasilik_Skoru",
        "Yangin_Sezonu_Flag",
        "DroughtScore_x_FireSeason",
    )
    _add_product(
        enriched,
        "GWETTOP_Anomaly",
        "T2M_MAX",
        "GWETTOP_Anomaly_x_T2M_MAX",
    )
    _add_product(
        enriched,
        "Lag_1_GWETTOP_Anomaly",
        "T2M_MAX",
        "Lag1_GWETTOP_Anomaly_x_T2M_MAX",
    )
    _add_product(
        enriched,
        "Insan_Baski_Skoru",
        "Yangin_Sezonu_Flag",
        "HumanPressure_x_FireSeason",
    )
    _add_product(
        enriched,
        "Sicak_Kurak_Ay_Sayisi",
        "Kuraklik_Olasilik_Skoru",
        "HotDryMonths_x_DroughtScore",
    )

    return enriched


def _add_product(
    features: dict,
    left_column: str,
    right_column: str,
    output_column: str,
) -> None:
    # The training helper only creates a product when both inputs exist.
    if left_column not in features or right_column not in features:
        return

    left_value = _as_number(features[left_column], left_column)
    right_value = _as_number(features[right_column], right_column)
    features[output_column] = left_value * right_value


def _as_number(value: object, column_name: str) -> int | float:
    if value is None or isinstance(value, bool):
        raise WildfireInteractionFeatureError(
            f"Interaction source feature {column_name} must be numeric."
        )

    if isinstance(value, Decimal):
        numeric_value = value
    elif isinstance(value, Real):
        numeric_float = float(value)
        if not math.isfinite(numeric_float):
            raise WildfireInteractionFeatureError(
                f"Interaction source feature {column_name} must be finite."
            )
        return int(value) if numeric_float.is_integer() else numeric_float
    elif isinstance(value, str):
        try:
            numeric_value = Decimal(value.strip())
        except InvalidOperation as exc:
            raise WildfireInteractionFeatureError(
                f"Interaction source feature {column_name} must be numeric."
            ) from exc
    else:
        raise WildfireInteractionFeatureError(
            f"Interaction source feature {column_name} must be numeric."
        )

    if not numeric_value.is_finite():
        raise WildfireInteractionFeatureError(
            f"Interaction source feature {column_name} must be finite."
        )
    if numeric_value == numeric_value.to_integral_value():
        return int(numeric_value)
    return float(numeric_value)
