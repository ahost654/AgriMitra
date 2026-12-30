-- AgriMitra AI — Initial SQLite Schema (v001)
-- Single lightweight database with foreign keys, indexes, and FTS5 knowledge search.

CREATE TABLE IF NOT EXISTS user_profiles (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    language TEXT NOT NULL DEFAULT 'te',
    region TEXT DEFAULT '',
    state TEXT DEFAULT 'Telangana',
    district TEXT DEFAULT '',
    password_hash TEXT DEFAULT '',
    is_guest INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS user_preferences (
    profile_id TEXT NOT NULL,
    key TEXT NOT NULL,
    value_json TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (profile_id, key),
    FOREIGN KEY (profile_id) REFERENCES user_profiles(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS farms (
    id TEXT PRIMARY KEY,
    profile_id TEXT NOT NULL DEFAULT 'default',
    name TEXT NOT NULL,
    location TEXT DEFAULT '',
    state TEXT DEFAULT 'Telangana',
    district TEXT DEFAULT '',
    latitude REAL,
    longitude REAL,
    area_value REAL NOT NULL DEFAULT 1.0,
    area_unit TEXT NOT NULL DEFAULT 'acre',
    soil_type TEXT DEFAULT '',
    soil_ph REAL,
    nitrogen REAL,
    phosphorus REAL,
    potassium REAL,
    water_source TEXT DEFAULT '',
    irrigation_method TEXT DEFAULT '',
    water_availability TEXT DEFAULT 'medium',
    budget_inr REAL,
    labour_availability TEXT DEFAULT 'medium',
    equipment_notes TEXT DEFAULT '',
    notes TEXT DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (profile_id) REFERENCES user_profiles(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS fields (
    id TEXT PRIMARY KEY,
    farm_id TEXT NOT NULL,
    name TEXT NOT NULL,
    area_value REAL NOT NULL DEFAULT 1.0,
    area_unit TEXT NOT NULL DEFAULT 'acre',
    soil_type TEXT DEFAULT '',
    soil_ph REAL,
    current_crop TEXT DEFAULT '',
    previous_crop TEXT DEFAULT '',
    notes TEXT DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (farm_id) REFERENCES farms(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_fields_farm ON fields(farm_id);

CREATE TABLE IF NOT EXISTS crop_cycles (
    id TEXT PRIMARY KEY,
    farm_id TEXT NOT NULL,
    field_id TEXT,
    crop_name TEXT NOT NULL,
    season TEXT DEFAULT '',
    sowing_date TEXT DEFAULT '',
    expected_harvest_date TEXT DEFAULT '',
    actual_harvest_date TEXT DEFAULT '',
    status TEXT NOT NULL DEFAULT 'active',
    yield_kg REAL,
    notes TEXT DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (farm_id) REFERENCES farms(id) ON DELETE CASCADE,
    FOREIGN KEY (field_id) REFERENCES fields(id) ON DELETE SET NULL
);
CREATE INDEX IF NOT EXISTS idx_crop_cycles_farm ON crop_cycles(farm_id);

CREATE TABLE IF NOT EXISTS image_references (
    id TEXT PRIMARY KEY,
    sha256 TEXT NOT NULL UNIQUE,
    filename TEXT NOT NULL,
    mime_type TEXT NOT NULL,
    width INTEGER NOT NULL DEFAULT 0,
    height INTEGER NOT NULL DEFAULT 0,
    size_bytes INTEGER NOT NULL DEFAULT 0,
    purpose TEXT NOT NULL DEFAULT 'general',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS conversations (
    id TEXT PRIMARY KEY,
    profile_id TEXT NOT NULL DEFAULT 'default',
    title TEXT NOT NULL,
    language TEXT NOT NULL DEFAULT 'te',
    mode TEXT NOT NULL DEFAULT 'chat',
    farm_id TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (profile_id) REFERENCES user_profiles(id) ON DELETE CASCADE,
    FOREIGN KEY (farm_id) REFERENCES farms(id) ON DELETE SET NULL
);
CREATE INDEX IF NOT EXISTS idx_conversations_updated ON conversations(updated_at DESC);

CREATE TABLE IF NOT EXISTS messages (
    id TEXT PRIMARY KEY,
    conversation_id TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('user', 'assistant', 'system')),
    content TEXT NOT NULL,
    provider TEXT DEFAULT '',
    model TEXT DEFAULT '',
    image_ids_json TEXT DEFAULT '[]',
    citations_json TEXT DEFAULT '[]',
    tokens_est INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_messages_conv ON messages(conversation_id, created_at ASC);

CREATE TABLE IF NOT EXISTS conversation_summaries (
    id TEXT PRIMARY KEY,
    conversation_id TEXT NOT NULL UNIQUE,
    summary_text TEXT NOT NULL,
    message_count INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS user_memory (
    id TEXT PRIMARY KEY,
    profile_id TEXT NOT NULL DEFAULT 'default',
    category TEXT NOT NULL DEFAULT 'general',
    memory_key TEXT NOT NULL,
    memory_value TEXT NOT NULL,
    source TEXT NOT NULL DEFAULT 'user',
    updated_at TEXT NOT NULL,
    UNIQUE(profile_id, category, memory_key),
    FOREIGN KEY (profile_id) REFERENCES user_profiles(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS diagnosis_reports (
    id TEXT PRIMARY KEY,
    farm_id TEXT,
    crop_name TEXT DEFAULT '',
    question TEXT DEFAULT '',
    source_mode TEXT NOT NULL DEFAULT 'api',
    provider TEXT DEFAULT '',
    model TEXT DEFAULT '',
    identified_crop TEXT DEFAULT '',
    symptoms_json TEXT DEFAULT '[]',
    possible_conditions_json TEXT DEFAULT '[]',
    alternative_explanations_json TEXT DEFAULT '[]',
    qualitative_confidence TEXT DEFAULT 'low',
    visible_severity TEXT DEFAULT 'uncertain',
    supporting_evidence TEXT DEFAULT '',
    missing_information_json TEXT DEFAULT '[]',
    immediate_actions_json TEXT DEFAULT '[]',
    preventive_measures_json TEXT DEFAULT '[]',
    followup_instructions TEXT DEFAULT '',
    expert_confirmation_needed INTEGER NOT NULL DEFAULT 1,
    references_json TEXT DEFAULT '[]',
    image_ids_json TEXT DEFAULT '[]',
    raw_response_json TEXT DEFAULT '{}',
    language TEXT DEFAULT 'en',
    created_at TEXT NOT NULL,
    FOREIGN KEY (farm_id) REFERENCES farms(id) ON DELETE SET NULL
);
CREATE INDEX IF NOT EXISTS idx_diagnosis_created ON diagnosis_reports(created_at DESC);

CREATE TABLE IF NOT EXISTS crop_recommendations (
    id TEXT PRIMARY KEY,
    farm_id TEXT,
    input_json TEXT NOT NULL,
    results_json TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (farm_id) REFERENCES farms(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS weather_cache (
    cache_key TEXT PRIMARY KEY,
    latitude REAL NOT NULL,
    longitude REAL NOT NULL,
    payload_json TEXT NOT NULL,
    fetched_at TEXT NOT NULL,
    expires_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS irrigation_plans (
    id TEXT PRIMARY KEY,
    farm_id TEXT,
    crop_name TEXT NOT NULL,
    growth_stage TEXT NOT NULL,
    input_json TEXT NOT NULL,
    result_json TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (farm_id) REFERENCES farms(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS financial_plans (
    id TEXT PRIMARY KEY,
    farm_id TEXT,
    title TEXT NOT NULL,
    crop_name TEXT NOT NULL,
    area_acres REAL NOT NULL,
    input_json TEXT NOT NULL,
    result_json TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (farm_id) REFERENCES farms(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS expenses (
    id TEXT PRIMARY KEY,
    farm_id TEXT,
    plan_id TEXT,
    category TEXT NOT NULL,
    description TEXT DEFAULT '',
    amount_inr REAL NOT NULL,
    expense_date TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (farm_id) REFERENCES farms(id) ON DELETE SET NULL,
    FOREIGN KEY (plan_id) REFERENCES financial_plans(id) ON DELETE SET NULL
);
CREATE INDEX IF NOT EXISTS idx_expenses_date ON expenses(expense_date DESC);

CREATE TABLE IF NOT EXISTS market_prices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    commodity TEXT NOT NULL,
    market TEXT NOT NULL,
    district TEXT DEFAULT '',
    state TEXT DEFAULT '',
    variety TEXT DEFAULT '',
    min_price REAL,
    max_price REAL,
    modal_price REAL,
    price_unit TEXT DEFAULT 'INR/quintal',
    arrival_date TEXT NOT NULL,
    source TEXT NOT NULL,
    fetched_at TEXT NOT NULL,
    UNIQUE(commodity, market, variety, arrival_date, source)
);
CREATE INDEX IF NOT EXISTS idx_market_commodity ON market_prices(commodity, state, arrival_date DESC);

CREATE TABLE IF NOT EXISTS soil_reports (
    id TEXT PRIMARY KEY,
    farm_id TEXT,
    image_id TEXT,
    lab_name TEXT DEFAULT '',
    sample_date TEXT DEFAULT '',
    ph REAL,
    nitrogen REAL,
    phosphorus REAL,
    potassium REAL,
    organic_carbon REAL,
    electrical_conductivity REAL,
    micronutrients_json TEXT DEFAULT '{}',
    recommendations_json TEXT DEFAULT '[]',
    confirmed_by_user INTEGER NOT NULL DEFAULT 0,
    source_provider TEXT DEFAULT '',
    source_model TEXT DEFAULT '',
    created_at TEXT NOT NULL,
    FOREIGN KEY (farm_id) REFERENCES farms(id) ON DELETE SET NULL,
    FOREIGN KEY (image_id) REFERENCES image_references(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS farm_activities (
    id TEXT PRIMARY KEY,
    farm_id TEXT,
    field_id TEXT,
    activity_type TEXT NOT NULL,
    title TEXT NOT NULL,
    notes TEXT DEFAULT '',
    activity_date TEXT NOT NULL,
    cost_inr REAL DEFAULT 0,
    created_at TEXT NOT NULL,
    FOREIGN KEY (farm_id) REFERENCES farms(id) ON DELETE SET NULL,
    FOREIGN KEY (field_id) REFERENCES fields(id) ON DELETE SET NULL
);
CREATE INDEX IF NOT EXISTS idx_activities_date ON farm_activities(activity_date DESC);

CREATE TABLE IF NOT EXISTS reminders (
    id TEXT PRIMARY KEY,
    farm_id TEXT,
    title TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT 'general',
    due_date TEXT NOT NULL,
    due_time TEXT DEFAULT '08:00',
    notes TEXT DEFAULT '',
    is_completed INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    FOREIGN KEY (farm_id) REFERENCES farms(id) ON DELETE SET NULL
);
CREATE INDEX IF NOT EXISTS idx_reminders_due ON reminders(due_date ASC);

CREATE TABLE IF NOT EXISTS knowledge_documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    publisher TEXT DEFAULT '',
    source_url TEXT DEFAULT '',
    published_date TEXT DEFAULT '',
    crop TEXT DEFAULT 'general',
    region TEXT DEFAULT 'India',
    category TEXT DEFAULT 'advisory',
    content TEXT NOT NULL,
    metadata_json TEXT DEFAULT '{}',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS knowledge_chunks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    document_id INTEGER NOT NULL,
    chunk_index INTEGER NOT NULL,
    crop TEXT DEFAULT 'general',
    region TEXT DEFAULT 'India',
    content TEXT NOT NULL,
    page_ref TEXT DEFAULT '',
    FOREIGN KEY (document_id) REFERENCES knowledge_documents(id) ON DELETE CASCADE
);

CREATE VIRTUAL TABLE IF NOT EXISTS knowledge_chunks_fts USING fts5(
    chunk_id UNINDEXED,
    title,
    crop,
    region,
    content
);

CREATE TABLE IF NOT EXISTS provider_config (
    provider TEXT PRIMARY KEY,
    enabled INTEGER NOT NULL DEFAULT 1,
    selected_model TEXT DEFAULT '',
    discovered_models_json TEXT DEFAULT '[]',
    last_checked_at TEXT DEFAULT '',
    last_status TEXT DEFAULT 'unconfigured',
    last_error TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS ai_usage_stats (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    provider TEXT NOT NULL,
    model TEXT DEFAULT '',
    task TEXT NOT NULL,
    status TEXT NOT NULL,
    latency_ms INTEGER NOT NULL DEFAULT 0,
    input_tokens INTEGER NOT NULL DEFAULT 0,
    output_tokens INTEGER NOT NULL DEFAULT 0,
    error_message TEXT DEFAULT '',
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_usage_created ON ai_usage_stats(created_at DESC);

CREATE TABLE IF NOT EXISTS app_settings (
    key TEXT PRIMARY KEY,
    value_json TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
