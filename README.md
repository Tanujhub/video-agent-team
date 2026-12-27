# Video Agent Team (100% Free Cloud Pipeline)

एक ही **single workflow** में चलने वाली **6-एजेंट वीडियो क्रिएशन टीम** — मोबाइल से सिर्फ़ टॉपिक डालें, और GitHub Actions (फ्री क्लाउड कंप्यूटर) पर पूरा MP4 वीडियो तैयार हो जाएगा।

## 6 Agents (One Workflow)
1. **PlannerAgent** — टॉपिक को hook, scenes और duration plan में बदलता है।
2. **ScriptwriterAgent** — हिंदी (`hi`), Hinglish (`hinglish`), या English (`en`) में स्क्रिप्ट और captions लिखता है।
3. **VoiceAgent** — 100% फ्री **Edge TTS** से नेचुरल वॉइसओवर + `captions.srt` बनाता है (कोई API key नहीं चाहिए)।
4. **VisualsAgent** — **Pexels** से फ्री स्टॉक वीडियो लाता है (multiple keys supported); अगर key न हो तो खुद clean motion background बनाता है।
5. **EditorAgent** — **FFmpeg** से `9:16` (Shorts/Reels) या `16:9` (YouTube) MP4 रेंडर करता है।
6. **QAAgent** — फ़ाइनल वीडियो की लंबाई, ऑडियो, वीडियो और साइज़ चेक करके `qa_report.json` बनाता है।

## Multiple API Keys + Free LLM Support
`llm_router.py` इस क्रम में अपने-आप काम करता है (अगर एक key या provider की limit खत्म हो जाए तो अगली पर स्विच कर जाता है):
1. `GEMINI_API_KEYS` (Google AI Studio — comma-separated multiple keys)
2. `GROQ_API_KEYS` (Groq — comma-separated multiple keys)
3. `OPENROUTER_API_KEYS` (OpenRouter free models — comma-separated multiple keys)
4. **Free No-Key LLM Fallback** (`FREE_LLM_ENABLED=true`, Pollinations OpenAI-compatible endpoint)
5. Offline built-in template (ताकि workflow कभी न रुके)

## GitHub Secrets में API Keys कैसे डालें (मोबाइल से)
1. GitHub पर इस repo को खोलें → **Settings** → **Secrets and variables** → **Actions** → **New repository secret**।
2. जितनी keys आपके पास हैं, उतनी ऐड करें (multiple keys को comma `,` से अलग करें):
   - `GEMINI_API_KEYS` → `key1,key2`
   - `GROQ_API_KEYS` → `key1,key2`
   - `OPENROUTER_API_KEYS` → `key1,key2`
   - `PEXELS_API_KEYS` → `key1,key2`
3. वीडियो बनाने के लिए **Actions** टैब → **Video Agent Team** → **Run workflow** → टॉपिक, format (`9:16`/`16:9`), language (`hi`/`hinglish`/`en`) और duration चुनकर चलाएँ।
4. पूरा होने पर नीचे **Artifacts** से `video-agent-output` डाउनलोड करें — इसमें `final_video.mp4`, `captions.srt`, और `qa_report.json` मिलेगा।

## Local Test (Optional)
```bash
cp .env.example .env
python3 run_team.py --topic "5 AI tools for students" --format 9:16 --language hi --duration 20 --dry-run
```
