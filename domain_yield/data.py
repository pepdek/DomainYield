"""Static knowledge and priors.

EVERYTHING in this file is an editable ASSUMPTION, not measured data. The ledger
(ledger.py) is what turns these priors into calibrated numbers over time.
"""

# Heuristic trademark screen. A hit means "stop and run a real USPTO search",
# not "this is definitely infringing". Terms of 4 letters or fewer match whole
# tokens only; longer terms match as substrings.
BRAND_TERMS = {
    "apple", "google", "tesla", "ford", "chevrolet", "chevy", "nike", "prada",
    "stanley", "mastercard", "visa", "iphone", "ipad", "sealy", "overstock",
    "dodge", "renault", "amazon", "walmart", "costco", "disney", "netflix",
    "samsung", "sony", "gucci", "adidas", "rolex", "starbucks", "mcdonalds",
    "toyota", "honda", "bmw", "mercedes", "jeep", "lego", "nintendo", "youtube",
    "facebook", "instagram", "microsoft", "juiceplus", "canadiandry", "sobe",
    "gymshark", "roadrunner",
}

# Categories that trigger ad-platform restrictions or outright bans.
RESTRICTED = {
    "loans": (
        ["loan", "loans", "payday", "lender", "cashadvance", "titleloan"],
        "Google Personal Loans / High-APR policies and Meta payday ban apply (title and payday loans).",
    ),
    "health_claims": (
        ["weightloss", "losingweight", "supplement", "pills", "vitamin", "detox",
         "melatonin", "quitsmoking", "dnatest", "genderTest".lower(), "cleansing",
         "cbd", "kratom", "steroid", "viagra", "refluxpills"],
        "Health-claim and supplement ads are restricted or disapproved on most platforms.",
    ),
    "gambling": (
        ["blackjack", "casino", "poker", "betting", "slots", "lottery"],
        "Gambling requires certification and is banned in most geos.",
    ),
    "adult": (["adult", "escort", "nsfw", "porn"], "Adult content is restricted."),
    "tobacco_vape": (["vape", "cigar", "tobacco", "cigarette"], "Tobacco/vape ads are restricted."),
    "firearms": (["firearm", "ammo", "gun", "guns"], "Weapons ads are restricted."),
    "government_benefit": (
        ["freephone", "freephones", "obamaphone", "lifeline", "freegovernment"],
        "Government-benefit claims are a common misrepresentation flag.",
    ),
}

# Names containing these are probably not US-market intent.
FOREIGN_GEO = {
    "spain", "paris", "sofia", "jaipur", "madrid", "berlin", "dubai", "india",
    "mumbai", "delhi", "london", "salou", "dehaan", "uk",
}

# Common typos that tank credibility and often inflate keyword-tool volume.
TYPO_MAP = {
    "harwood": "hardwood", "cheep": "cheap", "strom": "storm", "rachet": "ratchet",
    "businesss": "business", "colours": "colors (UK spelling)", "cheper": "cheaper",
}

SERVICE_WORDS = {
    "repair", "repairs", "cleaning", "cleaner", "cleaners", "removal", "mechanic",
    "wrap", "wrapping", "scoop", "pest", "roofing", "plumber", "plumbing", "hvac",
    "install", "installation", "contractor", "lawyer", "attorney", "lease",
    "rental", "rentals", "hire", "towing", "movers", "locksmith", "service",
    "services",
}
PRODUCT_WORDS = {
    "treadmill", "bike", "sauna", "mattress", "mattresses", "shirt", "shoes",
    "bag", "jewelry", "decor", "decors", "furniture", "store", "shop", "buy",
    "sale", "gift", "supplies", "gazebo", "kitchenware",
}
B2B_WORDS = {"foam", "polyurethane", "wholesale", "bulk", "industrial", "fabrication"}

# Priors per model type. Replace with your real offers / buyer prices.
PRIORS = {
    "lead": {"payout": 45.0, "cvr": 0.08, "close": 0.15},
    "b2b": {"payout": 55.0, "cvr": 0.05, "close": 0.20},
    "ecom": {"aov": 400.0, "commission": 0.06, "cvr": 0.008},
}

DEFAULTS = {
    "test_budget": 300.0,        # total ad budget for the first test
    "min_clicks": 100,           # clicks needed for a readable first signal
    "target_roi": 0.25,          # need revenue >= (1 + roi) * cost
    "us_share": 0.40,            # US share of global volume (rule of thumb, NOT a standard)
    "paid_click_share": 0.06,    # share of US monthly searches you can realistically buy as clicks
    "fixed_monthly": 10.0,       # page + tooling + renewal amortization when a site is live
    "park_fixed_monthly": 1.0,   # renewal only
    "monthly_ad_budget": 1000.0,
    "typein_capture": (0.001, 0.003, 0.006),  # share of US volume that lands on a parked page
    "park_rev_per_visit_cpc_share": 0.04,     # revenue per parked visit = cpc * this
    "flip_multiples": (15, 25, 35),           # x monthly net profit, only after proven profit
    "reg_cost": 15.0,
}

WEIGHTS = {
    "headroom": 0.30,
    "speed": 0.20,
    "resale": 0.15,
    "auction": 0.10,
    "intent": 0.10,
    "offer": 0.10,
    "build": 0.05,
}

MODEL_VERSION = "0.1.0-priors"
