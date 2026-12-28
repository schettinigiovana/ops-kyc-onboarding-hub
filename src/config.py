"""Business parameters for the hub. All values are illustrative and easy to change."""
from datetime import date

AS_OF = date(2026, 12, 15)  # reporting date used by the sample run

SEGMENTS = {
    "BR_CORPORATE": "Brazilian corporate client (KYC)",
    "OFFSHORE_US": "Offshore entity - US Broker-Dealer account (KYC / CIP)",
    "SUPPLIER_KYS": "Supplier / third party (KYS)",
}

# Onboarding SLA in calendar hours, from complete request to decision.
SLA_HOURS = {"BR_CORPORATE": 48, "OFFSHORE_US": 120, "SUPPLIER_KYS": 72}

# Jurisdiction risk (illustrative). High risk follows the FATF "call for action" list.
HIGH_RISK_JURISDICTIONS = {"Iran", "North Korea", "Myanmar"}
ELEVATED_JURISDICTIONS = {"Cayman Islands", "British Virgin Islands", "Panama", "Bahamas"}

# Beneficial ownership threshold (BCB Circular 3.978/2020 and US CDD Rule both use 25%).
UBO_THRESHOLD_PCT = 25.0

# Name screening thresholds (0-1 similarity after normalisation).
STRONG_MATCH = 0.95
POTENTIAL_MATCH = 0.85

# Periodic KYC refresh by risk rating, in months.
REVIEW_CYCLE_MONTHS = {"LOW": 36, "MEDIUM": 24, "HIGH": 12}

# Transaction monitoring (BCB Circular 3.978/2020 and Carta Circular 4.001/2020).
CASH_REPORTING_THRESHOLD = 50_000.00   # cash operations >= R$ 50k: objective report (art. 49)
SPLIT_CASH_FLOOR = 40_000.00           # deposits just under the threshold
SPLIT_WINDOW_DAYS = 7                  # ~5 business days
PASS_THROUGH_MIN = 100_000.00
PASS_THROUGH_DAYS = 2
VOLUME_MULTIPLE = 3.0                  # monthly inflows vs declared expected volume
ANALYSIS_DEADLINE_DAYS = 45            # analysis must finish within 45 days of selection (art. 43)

RULE_WEIGHTS = {
    "R01_CASH_50K": 10,
    "R02_SPLIT_CASH": 30,
    "R03_PASS_THROUGH": 30,
    "R04_INCOMPATIBLE_VOLUME": 20,
    "R05_HIGH_RISK_COUNTRY": 35,
}
