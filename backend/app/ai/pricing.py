from typing import Dict, Any, Tuple
from datetime import datetime, timezone

# Pricing configuration in USD per 1,000,000 tokens
PROVIDER_PRICING: Dict[str, Dict[str, Any]] = {
    "gemini": {
        "gemini-3.5-flash-lite": {"input_per_million": 0.075, "output_per_million": 0.30},
        "gemini-2.5-flash-lite": {"input_per_million": 0.075, "output_per_million": 0.30},
        "gemini-2.0-flash": {"input_per_million": 0.10, "output_per_million": 0.40},
        "gemini-1.5-flash": {"input_per_million": 0.075, "output_per_million": 0.30},
        "default": {"input_per_million": 0.075, "output_per_million": 0.30}
    },
    "openai": {
        "gpt-5-mini": {"input_per_million": 0.15, "output_per_million": 0.60},
        "gpt-4o-mini": {"input_per_million": 0.15, "output_per_million": 0.60},
        "gpt-4o": {"input_per_million": 2.50, "output_per_million": 10.00},
        "default": {"input_per_million": 0.15, "output_per_million": 0.60}
    },
    "nvidia": {
        "meta/llama-3.1-70b-instruct": {"input_per_million": 0.70, "output_per_million": 0.80},
        "nvidia/nemotron-4-340b-instruct": {"input_per_million": 0.90, "output_per_million": 1.20},
        "default": {"input_per_million": 0.70, "output_per_million": 0.80}
    }
}

USD_TO_INR_DEFAULT: float = 85.0

def calculate_ai_cost(
    provider: str,
    model: str,
    input_tokens: int,
    output_tokens: int,
    usd_to_inr_rate: float = USD_TO_INR_DEFAULT
) -> Tuple[float, float]:
    """
    Calculates estimated cost for an AI inference call in USD and INR.
    Returns (usd_cost, inr_cost) rounded to 6 decimal places.
    """
    prov_key = (provider or "gemini").lower().strip()
    prov_rates = PROVIDER_PRICING.get(prov_key, PROVIDER_PRICING["gemini"])
    
    model_key = (model or "").lower().strip()
    rate = prov_rates.get(model_key, prov_rates.get("default", {"input_per_million": 0.075, "output_per_million": 0.30}))
    
    input_cost_usd = (input_tokens / 1_000_000.0) * rate["input_per_million"]
    output_cost_usd = (output_tokens / 1_000_000.0) * rate["output_per_million"]
    total_usd = round(input_cost_usd + output_cost_usd, 6)
    total_inr = round(total_usd * usd_to_inr_rate, 4)
    
    return total_usd, total_inr

# Alias for backwards compatibility
calculate_cost = calculate_ai_cost

def get_pricing_table() -> Dict[str, Any]:
    """Returns the pricing schedule for administration and reporting."""
    return {
        "currency": "USD",
        "inr_exchange_rate": USD_TO_INR_DEFAULT,
        "effective_date": "2026-03-01",
        "providers": PROVIDER_PRICING
    }
