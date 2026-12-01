"""
Generate a realistic, documented synthetic CRM Lead Conversion dataset
with missing values and class balance suitable for supervised learning.
"""
from pathlib import Path
import numpy as np
import pandas as pd

LEAD_SOURCES = [
    "Website",
    "Referral",
    "Cold Call",
    "Email Campaign",
    "Social Media",
    "Trade Show",
    "Partner",
]
CUSTOMER_TYPES = ["Enterprise", "SMB", "Startup", "Individual"]
CAMPAIGN_RESPONSES = ["Positive", "Neutral", "No Response", "Negative"]


def generate_dataset(n_samples: int = 2500, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)

    lead_source = rng.choice(
        LEAD_SOURCES,
        size=n_samples,
        p=[0.26, 0.16, 0.14, 0.16, 0.12, 0.08, 0.08],
    )
    customer_type = rng.choice(
        CUSTOMER_TYPES,
        size=n_samples,
        p=[0.24, 0.38, 0.24, 0.14],
    )
    previous_campaign_response = rng.choice(
        CAMPAIGN_RESPONSES,
        size=n_samples,
        p=[0.28, 0.30, 0.28, 0.14],
    )

    engagement_score = np.clip(rng.normal(loc=56, scale=22, size=n_samples), 2, 100).round(1)
    previous_interactions = np.clip(rng.poisson(lam=4.2, size=n_samples), 0, 25)
    base_deal = np.where(
        customer_type == "Enterprise",
        rng.lognormal(mean=10.3, sigma=0.55, size=n_samples),
        np.where(
            customer_type == "SMB",
            rng.lognormal(mean=9.0, sigma=0.55, size=n_samples),
            np.where(
                customer_type == "Startup",
                rng.lognormal(mean=8.3, sigma=0.55, size=n_samples),
                rng.lognormal(mean=7.2, sigma=0.50, size=n_samples),
            ),
        ),
    )
    expected_deal_value = np.clip(base_deal, 500, 250000).round(2)
    days_since_creation = rng.integers(1, 90, size=n_samples)
    days_since_last_contact = np.minimum(
        days_since_creation,
        np.clip(rng.exponential(scale=5.5, size=n_samples).astype(int), 0, 60),
    )

    source_effect = pd.Series(lead_source).map(
        {
            "Referral": 1.05,
            "Partner": 0.85,
            "Website": 0.45,
            "Trade Show": 0.35,
            "Email Campaign": 0.10,
            "Social Media": -0.25,
            "Cold Call": -0.65,
        }
    ).to_numpy()

    campaign_effect = pd.Series(previous_campaign_response).map(
        {
            "Positive": 1.15,
            "Neutral": 0.15,
            "No Response": -0.45,
            "Negative": -1.25,
        }
    ).to_numpy()

    type_effect = pd.Series(customer_type).map(
        {
            "Enterprise": 0.35,
            "SMB": 0.25,
            "Startup": 0.05,
            "Individual": -0.35,
        }
    ).to_numpy()

    logit = (
        -2.35
        + 0.038 * (engagement_score - 50.0)
        + 0.20 * previous_interactions
        - 0.11 * days_since_last_contact
        - 0.008 * days_since_creation
        + 0.18 * np.log1p(expected_deal_value / 1000.0)
        + source_effect
        + campaign_effect
        + type_effect
        + rng.normal(0, 0.55, size=n_samples)
    )
    probs = 1.0 / (1.0 + np.exp(-logit))
    converted = rng.binomial(1, probs)

    df = pd.DataFrame(
        {
            "lead_source": lead_source,
            "customer_type": customer_type,
            "previous_campaign_response": previous_campaign_response,
            "engagement_score": engagement_score,
            "previous_interactions": previous_interactions,
            "expected_deal_value": expected_deal_value,
            "days_since_creation": days_since_creation,
            "days_since_last_contact": days_since_last_contact,
            "converted": converted,
        }
    )

    # Introduce ~4% missing values in realistic optional fields to verify cleaning pipeline
    for col in ["engagement_score", "previous_campaign_response", "expected_deal_value", "lead_source"]:
        mask = rng.random(n_samples) < 0.04
        df.loc[mask, col] = np.nan

    # Introduce a few duplicate rows to verify deduplication in cleaning step
    duplicates = df.sample(n=15, random_state=seed)
    df = pd.concat([df, duplicates], ignore_index=True)

    return df


if __name__ == "__main__":
    output_dir = Path(__file__).resolve().parent / "data"
    output_dir.mkdir(parents=True, exist_ok=True)
    dataset_path = output_dir / "crm_leads_dataset.csv"
    df = generate_dataset()
    df.to_csv(dataset_path, index=False)
    print(f"Generated {len(df)} rows -> {dataset_path}")
    print(f"Conversion rate: {df['converted'].mean():.2%}")
