export const SUPPORTED_LANGUAGES = [
  { code: "en", label: "English", native: "English" },
  { code: "te", label: "Telugu", native: "తెలుగు" },
  { code: "hi", label: "Hindi", native: "हिन्दी" },
  { code: "ta", label: "Tamil", native: "தமிழ்" },
  { code: "kn", label: "Kannada", native: "ಕನ್ನಡ" },
  { code: "ml", label: "Malayalam", native: "മലയാളം" },
  { code: "mr", label: "Marathi", native: "मराठी" },
  { code: "bn", label: "Bengali", native: "বাংলা" },
  { code: "gu", label: "Gujarati", native: "ગુજરાતી" },
  { code: "pa", label: "Punjabi", native: "ਪੰਜਾਬੀ" },
  { code: "or", label: "Odia", native: "ଓଡ଼ିଆ" },
];

type Dict = Record<string, string>;

const EN: Dict = {
  appName: "AgriMitra AI",
  tagline: "Smart, local-first companion for your farm",
  navHome: "Home",
  navAssistant: "AI Assistant",
  navCropDoctor: "Crop Doctor",
  navMyFarm: "My Farm",
  navSettings: "Settings",
  voiceAssistant: "Voice Assistant",
  interactiveChat: "AI Chat",
  liveCamera: "Live AI Camera",
  weather: "Weather",
  cropRecommend: "Crop Advisor",
  irrigation: "Irrigation Plan",
  finances: "Farm Finances",
  market: "Market Prices",
  soil: "Soil Analysis",
  calendar: "Farm Calendar",
  knowledge: "Knowledge Base",
  schemes: "Govt Schemes",
  recentReports: "Recent Reports",
  offlineBanner: "You are offline. Saved farm data and calculators remain available; AI chat needs internet.",
  send: "Send",
  stop: "Stop",
  askPlaceholder: "Ask about crops, pests, weather, soil, or markets...",
  newChat: "New Chat",
  save: "Save",
  loading: "Loading...",
};

const TE: Dict = {
  appName: "అగ్రిమిత్ర AI",
  tagline: "మీ పొలం కోసం సులభమైన స్థానిక సహాయకుడు",
  navHome: "హోమ్",
  navAssistant: "AI సహాయకుడు",
  navCropDoctor: "పంట డాక్టర్",
  navMyFarm: "నా పొలం",
  navSettings: "సెట్టింగ్స్",
  voiceAssistant: "వాయిస్ సహాయకుడు",
  interactiveChat: "AI చాట్",
  liveCamera: "లైవ్ AI కెమెరా",
  weather: "వాతావరణం",
  cropRecommend: "పంట సలహా",
  irrigation: "నీటి పారుదల",
  finances: "ఖర్చులు & లాభం",
  market: "మార్కెట్ ధరలు",
  soil: "భూసార పరీక్ష",
  calendar: "వ్యవసాయ క్యాలెండర్",
  knowledge: "వ్యవసాయ సమాచారం",
  schemes: "ప్రభుత్వ పథకాలు",
  recentReports: "తాజా నివేదికలు",
  offlineBanner: "మీరు ఆఫ్‌లైన్‌లో ఉన్నారు. సేవ్ చేసిన డేటా అందుబాటులో ఉంటుంది; AI చాట్‌కు ఇంటర్నెట్ అవసరం.",
  send: "పంపండి",
  stop: "ఆపండి",
  askPlaceholder: "పంటలు, తెగుళ్లు, వాతావరణం లేదా ధరల గురించి అడగండి...",
  newChat: "కొత్త చాట్",
  save: "సేవ్",
  loading: "లోడ్ అవుతోంది...",
};

const HI: Dict = {
  appName: "एग्रीमित्र AI",
  tagline: "आपके खेत के लिए सरल स्थानीय सहायक",
  navHome: "होम",
  navAssistant: "AI सहायक",
  navCropDoctor: "फसल डॉक्टर",
  navMyFarm: "मेरा खेत",
  navSettings: "सेटिंग्स",
  voiceAssistant: "वॉइस सहायक",
  interactiveChat: "AI चैट",
  liveCamera: "लाइव AI कैमरा",
  weather: "मौसम",
  cropRecommend: "फसल सलाह",
  irrigation: "सिंचाई योजना",
  finances: "खेत वित्त",
  market: "मंडी भाव",
  soil: "मिट्टी जांच",
  calendar: "कृषि कैलेंडर",
  knowledge: "ज्ञान भंडार",
  schemes: "सरकारी योजनाएं",
  recentReports: "हाल की रिपोर्ट",
  offlineBanner: "आप ऑफ़लाइन हैं। सहेजा गया डेटा उपलब्ध है; AI चैट के लिए इंटरनेट चाहिए।",
  send: "भेजें",
  stop: "रोकें",
  askPlaceholder: "फसल, कीट, मौसम, मिट्टी या मंडी भाव पूछें...",
  newChat: "नई चैट",
  save: "सहेजें",
  loading: "लोड हो रहा है...",
};

const PACKS: Record<string, Dict> = { en: EN, te: TE, hi: HI };

export function t(lang: string, key: string): string {
  const code = lang.slice(0, 2).toLowerCase();
  return PACKS[code]?.[key] || EN[key] || key;
}

export function isFallbackLanguage(lang: string): boolean {
  const code = lang.slice(0, 2).toLowerCase();
  return !(code in PACKS);
}
