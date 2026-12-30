"""Small curated agricultural knowledge base seeded into SQLite FTS5.

All documents reference verified institutional sources (ICAR, FAO, PJTAU).
Users can ingest additional local PDFs/notes via Knowledge Base UI.
"""

from __future__ import annotations

SEED_DOCUMENTS = [
    {
        "title": "Integrated Pest Management (IPM) Core Principles",
        "publisher": "ICAR — Indian Council of Agricultural Research",
        "source_url": "https://icar.gov.in/",
        "published_date": "2025-01-01",
        "crop": "general",
        "region": "India",
        "category": "ipm",
        "content": (
            "Integrated Pest Management (IPM) combines cultural, mechanical, biological, and need-based chemical "
            "methods to keep pest populations below the Economic Threshold Level (ETL) while protecting beneficial insects, "
            "soil microbes, and farmer health.\n\n"
            "Prevention first: Use certified disease-free seed, follow recommended spacing and crop rotation (e.g., rotating "
            "cereals or cotton with legumes), remove infected plant debris, and monitor fields weekly using yellow/blue "
            "sticky traps or pheromone traps.\n\n"
            "Chemical safety rule: Never spray prophylactically without identifying the pest and checking ETL. "
            "Use only CIB&RC-approved crop-specific labels and recommended doses verified with your local KVK or "
            "agriculture officer. Always wear protective gear and avoid spraying during strong wind, extreme heat, or peak bee activity."
        ),
    },
    {
        "title": "FAO-56 Crop Water Needs & Irrigation Scheduling",
        "publisher": "FAO — Food and Agriculture Organization",
        "source_url": "https://www.fao.org/",
        "published_date": "1998-01-01",
        "crop": "general",
        "region": "Global / India",
        "category": "irrigation",
        "content": (
            "Under the FAO-56 Penman-Monteith methodology, crop evapotranspiration under standard conditions is "
            "estimated as ETc = Kc × ET0, where ET0 is reference evapotranspiration (mm/day) from weather data and Kc is "
            "the stage-specific crop coefficient.\n\n"
            "Growth stages: Initial stage (germination to 10% ground cover) usually has lower Kc (except flooded rice "
            "where wet soil raises Kc_ini to ~1.05). Mid-season stage (full canopy, flowering/fruiting) has the highest Kc "
            "(1.15–1.25 for many field crops), making water stress most damaging to yield during flowering and grain filling.\n\n"
            "Adjusting for rain and efficiency: Subtract effective rainfall from weekly ETc, then divide by irrigation "
            "system efficiency (drip ~90%, sprinkler ~75%, furrow/flood ~50–60%) to estimate gross water delivery. "
            "Always confirm actual soil moisture in the root zone before irrigating."
        ),
    },
    {
        "title": "Paddy (Rice) Disease & Nutrient Management Notes",
        "publisher": "ICAR / PJTAU Reference Summary",
        "source_url": "https://www.pjtau.edu.in/",
        "published_date": "2025-01-01",
        "crop": "rice",
        "region": "Telangana / South India",
        "category": "crop_advisory",
        "content": (
            "Rice Blast (Magnaporthe oryzae): Appears as diamond/spindle-shaped lesions with grey centers and dark brown "
            "margins on leaves; neck blast attacks the panicle base. Risk rises with high humidity, heavy nitrogen application, "
            "and cool nights. Avoid excessive split doses of urea and ensure good field drainage.\n\n"
            "Bacterial Leaf Blight (BLB): Water-soaked yellow-to-straw stripes starting from leaf margins/tips moving downward. "
            "Avoid clipping seedling tips during transplanting, avoid excessive nitrogen, and temporarily drain excess standing water.\n\n"
            "Brown Planthopper (BPH): Causes 'hopper burn' (circular yellowing/drying patches). Provide alleyways (30 cm every 2–3 m) "
            "for aeration, monitor the base of tillers, and conserve natural predators such as mirid bugs and spiders."
        ),
    },
    {
        "title": "Cotton Sucking Pests & Pink Bollworm Advisory",
        "publisher": "ICAR / PJTAU Reference Summary",
        "source_url": "https://icar.gov.in/",
        "published_date": "2025-01-01",
        "crop": "cotton",
        "region": "Telangana / Central & South India",
        "category": "crop_advisory",
        "content": (
            "Sucking pests (aphids, jassids, thrips, whitefly): Check the undersides of young leaves regularly. "
            "Curled yellowing leaf margins often indicate jassids; silvery stippling points to thrips. Conserve ladybird "
            "beetles and lacewings; use sticky traps and neem-based botanicals early before considering approved options.\n\n"
            "Pink Bollworm (Pectinophora gossypiella): Install pheromone traps (~2–4 per acre) starting around 45 days after "
            "sowing to monitor moth catches. Inspect rosette flowers and green bolls for entry holes. Terminate crop promptly "
            "after final picking and destroy crop residues to break the pest lifecycle."
        ),
    },
    {
        "title": "Chilli Thrips, Mites & Leaf Curl Management",
        "publisher": "PJTAU / ICAR Reference Summary",
        "source_url": "https://www.pjtau.edu.in/",
        "published_date": "2025-01-01",
        "crop": "chilli",
        "region": "Telangana / Andhra Pradesh",
        "category": "crop_advisory",
        "content": (
            "Upward leaf curling in chilli is often associated with thrips (scraping damage and yellowing), whereas downward "
            "curling (inverted boat shape) commonly points to yellow mites. Severe puckering and stunted yellow plants may "
            "indicate viral leaf curl transmitted by whiteflies or thrips.\n\n"
            "Cultural & IPM practices: Raise border crops such as maize or sorghum around the field, install blue/yellow sticky traps, "
            "avoid over-applying nitrogen, maintain balanced micronutrients, and consult your local KVK for approved rotation of "
            "active ingredients to avoid pesticide resistance."
        ),
    },
    {
        "title": "Soil Health Card Interpretation Basics",
        "publisher": "Department of Agriculture & Farmers Welfare (India)",
        "source_url": "https://soilhealth.dac.gov.in",
        "published_date": "2025-01-01",
        "crop": "general",
        "region": "India",
        "category": "soil",
        "content": (
            "Soil pH indicates acidity or alkalinity: 6.5–7.5 is generally near-neutral and optimal for nutrient availability "
            "in most field crops. Acidic soils (<5.5) may limit phosphorus and calcium availability; alkaline soils (>8.0) "
            "can reduce iron, zinc, and phosphorus uptake.\n\n"
            "Organic Carbon (OC): Levels below 0.5% are generally classified as low in Indian soil testing standards. "
            "Improving OC through farmyard manure (FYM), compost, green manuring (e.g., sunhemp, dhaincha), and crop residue "
            "retention enhances water holding capacity and fertilizer efficiency.\n\n"
            "NPK & Electrical Conductivity (EC): High EC (>1.0 dS/m) warns of potential salinity stress. Apply balanced N, P, K "
            "based on your confirmed Soil Health Card values rather than blanket fertilizer dosing."
        ),
    },
    {
        "title": "Spraying Weather Safety Guidance",
        "publisher": "ICAR / FAO Good Agricultural Practices",
        "source_url": "https://www.fao.org/",
        "published_date": "2025-01-01",
        "crop": "general",
        "region": "India",
        "category": "weather_safety",
        "content": (
            "Ideal spraying window: Calm wind speeds (roughly 3–12 km/h), moderate temperatures (<32°C), and no heavy rain "
            "forecast within the next 4–6 hours so droplets dry on foliage without washing off or drifting.\n\n"
            "Avoid spraying during strong gusts (>15–18 km/h) due to drift hazard, during peak midday heat (risk of leaf burn "
            "and rapid evaporation), or immediately before rainfall. Always check the approved product label for rainfastness "
            "and pre-harvest intervals."
        ),
    },
]
