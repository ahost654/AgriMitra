"""Verified overview of major Indian central and state agricultural schemes.

NOTE: Never collect Aadhaar numbers, bank account numbers, or passwords.
Always direct farmers to official `.gov.in` portals for eligibility checks and applications.
"""

from __future__ import annotations

VERIFICATION_DATE = "2026-12-29"

GOVERNMENT_SCHEMES = [
    {
        "id": "pm-kisan",
        "name": "PM-KISAN (Pradhan Mantri Kisan Samman Nidhi)",
        "category": "Income Support",
        "description": "Direct income support scheme for eligible landholding farmer families across India, paid in three equal installments per year.",
        "eligibility": "Eligible landholding farmer families subject to exclusion criteria published on the official portal (e.g., income-tax payers excluded).",
        "required_documents": ["Land ownership records", "Identity verification via e-KYC on official portal", "Bank account linked for DBT (submit only on official portal/bank)"],
        "application_process": "Register or check status online through the official PM-KISAN portal or visit your nearest Common Service Centre (CSC) / local agriculture office.",
        "official_website": "https://pmkisan.gov.in",
        "verification_date": VERIFICATION_DATE,
    },
    {
        "id": "pmfby",
        "name": "PMFBY (Pradhan Mantri Fasal Bima Yojana)",
        "category": "Crop Insurance",
        "description": "National crop insurance scheme providing financial coverage against crop loss caused by non-preventable natural risks (drought, flood, hail, pests/diseases).",
        "eligibility": "Farmers growing notified crops in notified areas during Kharif/Rabi seasons (both loanee and non-loanee farmers may enroll before seasonal cut-off).",
        "required_documents": ["Land/tenancy records", "Sowing certificate/declaration", "Bank passbook copy (for bank/portal only)"],
        "application_process": "Enroll via the National Crop Insurance Portal, participating bank branch, or authorized CSC before the season deadline.",
        "official_website": "https://pmfby.gov.in",
        "verification_date": VERIFICATION_DATE,
    },
    {
        "id": "kcc",
        "name": "Kisan Credit Card (KCC) / Kisan Rin Portal",
        "category": "Credit & Finance",
        "description": "Short-term institutional crop credit facility helping farmers meet cultivation, post-harvest, and working-capital expenses at subsidized interest rates where eligible.",
        "eligibility": "Owner-cultivators, tenant farmers, oral lessees, and sharecroppers meeting bank norms.",
        "required_documents": ["Land/lease proof", "Crop cultivation details", "Identity & address proof (submit directly to bank)"],
        "application_process": "Apply through your local commercial/cooperative/RRB bank branch, JanSamarth, or check official Kisan Rin Portal details.",
        "official_website": "https://fasalrin.gov.in",
        "secondary_website": "https://www.jansamarth.in",
        "verification_date": VERIFICATION_DATE,
    },
    {
        "id": "soil-health-card",
        "name": "Soil Health Card Scheme",
        "category": "Soil Testing",
        "description": "Provides farmers with soil nutrient status reports (pH, EC, OC, N, P, K, micronutrients) and crop-wise fertilizer recommendations.",
        "eligibility": "All farmers can request periodic soil testing through state agriculture departments or Krishi Vigyan Kendras (KVKs).",
        "required_documents": ["Basic farm plot location / survey details"],
        "application_process": "Submit a representative soil sample at your district soil testing lab / KVK or view issued cards on the official portal.",
        "official_website": "https://soilhealth.dac.gov.in",
        "verification_date": VERIFICATION_DATE,
    },
    {
        "id": "pmksy-pdmc",
        "name": "PMKSY — Per Drop More Crop (Micro-Irrigation Subsidy)",
        "category": "Irrigation Subsidy",
        "description": "Central/state-supported assistance for installing drip and sprinkler irrigation systems to conserve water and improve crop productivity.",
        "eligibility": "Varies by state and farmer category (small/marginal farmers often receive higher subsidy slabs). Verify current state allocation.",
        "required_documents": ["Land records", "Field layout / quotation from empaneled supplier"],
        "application_process": "Apply through your state horticulture / micro-irrigation portal or district agriculture office.",
        "official_website": "https://pmksy.gov.in",
        "verification_date": VERIFICATION_DATE,
    },
    {
        "id": "state-telangana",
        "name": "State Agricultural Schemes (e.g., Telangana Agriculture Dept.)",
        "category": "State Schemes",
        "description": "State-specific farmer assistance programs covering input support, crop insurance coordination, farm mechanization subsidies, and advisories.",
        "eligibility": "State-resident eligible farmers per current state government guidelines. Check your respective state portal for active cycles.",
        "required_documents": ["State land records / Pattadar details (verify on official state portal only)"],
        "application_process": "Consult your local Rythu Vedika / Mandal Agriculture Officer or official state department portal.",
        "official_website": "https://www.agri.telangana.gov.in",
        "verification_date": VERIFICATION_DATE,
    },
]
