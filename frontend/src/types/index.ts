export type PageKey =
  | "home"
  | "assistant"
  | "voice"
  | "camera"
  | "crop-doctor"
  | "farm"
  | "settings";

export type FarmSubTab =
  | "farms"
  | "weather"
  | "recommend"
  | "irrigation"
  | "finances"
  | "market"
  | "soil"
  | "calendar"
  | "knowledge"
  | "schemes";

export interface Citation {
  title: string;
  publisher?: string;
  source_url?: string;
  page_ref?: string;
  snippet?: string;
}

export interface ChatMessage {
  id?: string;
  role: "user" | "assistant" | "system";
  content: string;
  provider?: string;
  model?: string;
  image_ids?: string[];
  citations?: Citation[];
  created_at?: string;
}

export interface DiagnosisReport {
  id: string;
  crop_name: string;
  identified_crop: string;
  question: string;
  source_mode: string;
  provider: string;
  model: string;
  symptoms: string[];
  possible_conditions: string[];
  alternative_explanations: string[];
  qualitative_confidence: string;
  visible_severity: string;
  supporting_evidence: string;
  missing_information: string[];
  immediate_actions: string[];
  preventive_measures: string[];
  followup_instructions: string;
  expert_confirmation_needed: boolean;
  references: Array<{ title?: string; url?: string } | string>;
  image_ids: string[];
  created_at: string;
}
