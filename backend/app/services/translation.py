from typing import Dict, Optional
from app.config import get_settings

settings = get_settings()

SUPPORTED_LANGUAGES: Dict[str, str] = {
    "en": "English",
    "ta": "Tamil",
    "hi": "Hindi",
    "te": "Telugu",
    "kn": "Kannada",
    "ml": "Malayalam",
}

# Clearly-labeled local demo phrasebook for common wedding announcements
DEMO_PHRASEBOOK: Dict[str, Dict[str, str]] = {
    "welcome to our wedding": {
        "ta": "எங்கள் திருமணத்திற்கு வரவேற்கிறோம்!",
        "hi": "हमारी शादी में आपका स्वागत है!",
        "te": "మా వివాహానికి స్వాగతం!",
        "kn": "ನಮ್ಮ ವಿವಾಹಕ್ಕೆ ಸ್ವಾಗತ!",
        "ml": "ഞങ്ങളുടെ വിവാഹത്തിലേക്ക് സ്വാഗതം!",
    },
    "please proceed to your assigned tables": {
        "ta": "தயவுசெய்து உங்களுக்கு ஒதுக்கப்பட்ட மேசைகளுக்குச் செல்லுங்கள்.",
        "hi": "कृपया अपनी निर्धारित मेज़ों पर पधारें।",
        "te": "దయచేసి మీకు కేటాయించిన టేబుళ్లకు వెళ్లండి.",
        "kn": "ದಯವಿಟ್ಟು ನಿಮಗೆ ನಿಗದಿಪಡಿಸಿದ ಮೇಜುಗಳಿಗೆ ತೆರಳಿ.",
        "ml": "ദയവായി നിങ്ങൾക്ക് അനുവദിച്ച മേശകളിലേക്ക് പോവുക.",
    },
    "dinner is now available": {
        "ta": "இரவு உணவு இப்போது தயாராக உள்ளது.",
        "hi": "रात्रि भोज अब उपलब्ध है।",
        "te": "రాత్రి భోజనం ఇప్పుడు సిద్ధంగా ఉంది.",
        "kn": "ರಾತ್ರಿ ಊಟ ಈಗ ಲಭ್ಯವಿದೆ.",
        "ml": "അത്താഴം ഇപ്പോൾ തയ്യാറാണ്.",
    },
    "the ceremony begins in 10 minutes": {
        "ta": "திருமண சடங்கு 10 நிமிடங்களில் தொடங்கும்.",
        "hi": "समारोह 10 मिनट में शुरू होगा।",
        "te": "వేడుక 10 నిమిషాల్లో ప్రారంభమవుతుంది.",
        "kn": "ಸಮಾರಂಭ 10 ನಿಮಿಷಗಳಲ್ಲಿ ಪ್ರಾರಂಭವಾಗುತ್ತದೆ.",
        "ml": "ചടങ്ങ് 10 മിനിറ്റിനുള്ളിൽ ആരംഭിക്കും.",
    },
    "please move to the indoor hall": {
        "ta": "தயவுசெய்து உள்ளரங்க மண்டபத்திற்குச் செல்லுங்கள்.",
        "hi": "कृपया इनडोर हॉल में पधारें।",
        "te": "దయచేసి ఇండోర్ హాల్‌కు వెళ్లండి.",
        "kn": "ದಯವಿಟ್ಟು ಒಳಾಂಗಣ ಸಭಾಂಗಣಕ್ಕೆ ತೆರಳಿ.",
        "ml": "ദയവായി ഇൻഡോർ ഹാളിലേക്ക് മാറുക.",
    },
    "due to rain outside, all guests are requested to move to the indoor wedding hall": {
        "ta": "வெளியே மழை பெய்வதால், அனைத்து விருந்தினர்களும் உள்ளரங்க திருமண மண்டபத்திற்குச் செல்லுமாறு கேட்டுக்கொள்ளப்படுகிறார்கள்.",
        "hi": "बाहर बारिश के कारण, सभी अतिथियों से अनुरोध है कि कृपया इनडोर विवाह हॉल में आ जाएं।",
        "te": "బయట వర్షం కారణంగా, అతిథులందరూ ఇండోర్ వివాహ హాల్‌కు రావలసిందిగా కోరుతున్నాము.",
        "kn": "ಹೊರಗೆ ಮಳೆಯ ಕಾರಣದಿಂದಾಗಿ, ಎಲ್ಲಾ ಅತಿಥಿಗಳು ಒಳಾಂಗಣ ಮದುವೆ ಮಂಟಪಕ್ಕೆ ಬರಬೇಕಾಗಿ ವಿನಂತಿ.",
        "ml": "പുറത്ത് മഴയായതിനാൽ, എല്ലാ അതിഥികളും ഇൻഡോർ വിവാഹ ഹാളിലേക്ക് മാറണമെന്ന് അഭ്യർത്ഥിക്കുന്നു.",
    },
}


class TranslationService:
    """Translation adapter supporting Amazon Translate in AWS mode and transparent demo mode locally."""

    def __init__(self):
        self.use_aws = settings.aws_configured
        self._client = None
        if self.use_aws:
            import boto3
            self._client = boto3.client(
                "translate",
                region_name=settings.aws_region,
                aws_access_key_id=settings.aws_access_key_id,
                aws_secret_access_key=settings.aws_secret_access_key,
            )

    @property
    def provider_name(self) -> str:
        return "AWS_TRANSLATE" if self.use_aws else "LOCAL_DEMO"

    def translate(
        self,
        text: str,
        target_language: str,
        source_language: str = "en",
        manual_translation: Optional[str] = None,
    ) -> dict:
        if manual_translation and manual_translation.strip():
            return {
                "translated_text": manual_translation.strip(),
                "target_language": target_language,
                "provider": "MANUAL",
                "is_demo": False,
            }

        if target_language == source_language:
            return {
                "translated_text": text,
                "target_language": target_language,
                "provider": "ORIGINAL",
                "is_demo": False,
            }

        if self.use_aws and self._client:
            resp = self._client.translate_text(
                Text=text,
                SourceLanguageCode=source_language,
                TargetLanguageCode=target_language,
            )
            return {
                "translated_text": resp["TranslatedText"],
                "target_language": target_language,
                "provider": "AWS_TRANSLATE",
                "is_demo": False,
            }

        # Check demo phrasebook for exact/substring matches
        normalized = text.strip().lower().rstrip(".!")
        lang_name = SUPPORTED_LANGUAGES.get(target_language, target_language.upper())
        if normalized in DEMO_PHRASEBOOK and target_language in DEMO_PHRASEBOOK[normalized]:
            return {
                "translated_text": DEMO_PHRASEBOOK[normalized][target_language],
                "target_language": target_language,
                "provider": "LOCAL_DEMO",
                "is_demo": True,
            }

        for phrase, translations in DEMO_PHRASEBOOK.items():
            if phrase in normalized and target_language in translations:
                return {
                    "translated_text": f"[DEMO {lang_name}] {translations[target_language]}",
                    "target_language": target_language,
                    "provider": "LOCAL_DEMO",
                    "is_demo": True,
                }

        # Transparent fallback when no live translation API is connected
        return {
            "translated_text": (
                f"[DEMO MODE - {lang_name} translation unavailable without AWS Translate] "
                f"Original: {text}"
            ),
            "target_language": target_language,
            "provider": "LOCAL_DEMO",
            "is_demo": True,
        }


translation_service = TranslationService()
