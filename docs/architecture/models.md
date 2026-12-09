# Übersicht der genutzten KI-Modelle

## **1. Whisper** (ASR Service)
- **Beschreibung:** Ein neuronales Modell von OpenAI für die automatische Spracherkennung (ASR). Es ist für viele Sprachen verfügbar.
- **Lizenz:** MIT License
- **Link:** [https://github.com/openai/whisper](https://github.com/openai/whisper)
- **Verwendung im Code:**
  - **Datei:** `services/asr/app.py`
  - **Details:** Wird über `import whisper` mit `whisper.load_model("large-v3-turbo", ...)` geladen. Die Transkription verwendet `model.transcribe(...)`.


## **2. M2M100** (Translation Service)
- **Beschreibung:** Ein neuronales Übersetzungsmodell von Facebook, das Übersetzungen zwischen über 100 Sprachen ermöglicht. Es wird die größere Variante mit 1.2B genutzt.
- **Lizenz:** MIT License
- **Link:** [https://huggingface.co/facebook/m2m100_1.2B](https://huggingface.co/facebook/m2m100_1.2B)
- **Verwendung im Code:**
  - **Datei:** `services/translation/app.py`
  - **Details:** Es werden `M2M100ForConditionalGeneration` und `M2M100Tokenizer` aus der `transformers`-Bibliothek importiert. Das Modell wird über `M2M100ForConditionalGeneration.from_pretrained(MODEL_NAME, ...)` geladen.


## **3. Piper** (TTS Service)
- **Description:** VITS voices exported to ONNX, with espeak-ng as the phonemizer. Runs on the GPU through `onnxruntime-gpu` (CUDA execution provider).
- **Licence:** `piper-tts` is GPL-3.0-or-later; each voice carries its own licence (below).
- **Link:** [https://github.com/OHF-Voice/piper1-gpl](https://github.com/OHF-Voice/piper1-gpl), voices from [`rhasspy/piper-voices`](https://huggingface.co/rhasspy/piper-voices)
- **Used in:** `services/tts/piper_engine.py`; the voice per language and its pinned files are in `services/tts/voices.py`. The files are baked into the image at build time.
- **Voices:**
  - **German:** `de_DE-thorsten-high` (CC0)
  - **English:** `en_US-ljspeech-high` (public domain)
  - **Turkish:** `tr_TR-dfki-medium` (CC BY-NC-SA 4.0)
  - **Russian:** `ru_RU-denis-medium` (CC0)
  - **Ukrainian:** `uk_UA-tetiana-high` (Apache 2.0)
  - **Arabic:** `ar_JO-kareem-medium` (licence not stated upstream)
  - **Persian:** `fa_IR-gyro-medium` (licence not stated upstream)
  - **Italian:** `it_IT-serena-medium` (CC BY 4.0)
  - **Romanian:** `ro_RO-mihai-medium` (CC0)
  - **Polish:** `pl_PL-gosia-medium` (CC0)
  - **Bulgarian:** `bg_BG-dimitar-medium` (CC0)
  - **Greek:** `el_GR-joy-medium` (CC BY-NC 4.0)
  - **French:** `fr_FR-siwis-medium` (CC BY 4.0)
  - **Spanish:** `es_ES-davefx-medium` (CC0)
  - **Portuguese:** `pt_BR-faber-medium` (CC0)
  - **Albanian:** `sq_AL-edon-medium` (CC0)
  - **Hungarian:** `hu_HU-imre-medium` (CC0)
  - **Chinese (Mandarin):** `zh_CN-huayan-medium` (licence not stated upstream)
  - **Hindi:** `hi_IN-priyamvada-medium` (CC BY-NC-SA 4.0)

## **4. Meta MMS-TTS** (TTS Service)
- **Description:** Massively Multilingual Speech TTS from Meta, used for Amharic, which Piper has no voice for.
- **Licence:** CC-BY-NC 4.0
- **Link:** [https://huggingface.co/facebook/mms-tts](https://huggingface.co/facebook/mms-tts)
- **Used in:** `services/tts/mms_engine.py`, loaded as `VitsModel` on the GPU.
- **Voices:**
  - **Amharic:** [`facebook/mms-tts-amh`](https://huggingface.co/facebook/mms-tts-amh)

MMS was trained on text without digits, so `services/tts/speech_text.py` spells
numbers out for Amharic before synthesis.

## 5. Qwen3.5-4B (translation refinement)

The [production Compose configuration](../../deploy/production/docker-compose.production.yml) uses `Qwen/Qwen3.5-4B` through vLLM by default. This optional step edits the M2M100 translation. The gateway passes the M2M100 output through for target languages listed in `LLM_REFINEMENT_SKIP_TARGET_LANGUAGES`. [Model card](https://huggingface.co/Qwen/Qwen3.5-4B) · [Gateway implementation](../../services/api_gateway/translation_refiner.py)

## Accessibility, fairness, and known limitations

### Speech recognition

The EUSIPCO 2025 study by Mihajlik et al. tested Whisper `large-v3-turbo` on recordings of one Hungarian speaker with severe dysarthria. The unadapted model had a 68% word error rate on the evaluation set. An external benchmark also reports different error rates across Spanish accents using read speech. These results concern the speakers and recordings tested. Performance across accents, dialects, and speech impairments in SSF consultations remains unmeasured in a systematic evaluation. [Dysarthria study, Table II](https://arxiv.org/html/2508.06391v1) · [Accent benchmark](https://vozbench.com/en/stt/accuracy-by-accent/)

### Translation and refinement

A 2024 study of M2M100 1.2B found that it preserved masculine references more reliably than feminine references when translating from English into Catalan and Spanish. The gap was larger on WinoMT examples that ran against occupational gender stereotypes. For Qwen3.5-4B, a preprint reports stereotyped answers on a demographic question-answering benchmark. Evidence on stereotypes in SSF's translation refinement remains open. [M2M100 study, Tables 6 and 7](https://aclanthology.org/2024.gebnlp-1.7.pdf#page=25) · [Qwen benchmark preprint](https://arxiv.org/abs/2611.00496)

In SSF production tests, Qwen improved some translations but introduced errors such as invented words, incorrect grammatical cases, or changed weekdays. Polish, Bulgarian, Greek, Albanian, and Hindi joined the default skip list after Qwen made translations worse about as often as it improved them. Amharic and Persian were carried over from the earlier Phi-4-mini configuration. Later Qwen tests also found that Tuesday became Monday in 7 of 14 Persian examples. The default list is configurable and applies to the **target** language. [Production test findings](https://github.com/smart-village-solutions/smart-speech-flow/commit/075e14df78e408e4b87a1617b91c412a36caaa20) · [Origin of the skip list](https://github.com/smart-village-solutions/smart-speech-flow/commit/4ba7a4a9046b6e264ebc943db494236e10a98cba)

### Speech synthesis

A small Persian listening study evaluated Piper for perceived naturalness. Published evidence on intelligibility for the specific voices used by SSF, including for listeners with hearing impairments, remains limited. For the Amharic MMS-TTS checkpoint, the AmhTTS paper notes that Meta's original evaluation did not report separate human listening scores for Amharic. [Piper listening study](https://arxiv.org/html/2512.08006v1) · [AmhTTS, Table 1](https://aclanthology.org/2026.winlp-main.7/)

### Evidence for the complete application

SSF offers [text input](../user-guide/pages/12-nachricht-schreiben.md) as an alternative to speaking. The interface includes screen-reader announcements for recording status. The [accessibility test matrix](../testing/AUDIO_RECORDING_TEST_MATRIX.md#accessibility-a11y-tests) lists checks for keyboard operation, screen-reader use, and contrast. The repository does not document a complete WCAG conformance evaluation for SSF. [Recording interface](../../services/frontend/src/features/conversation/GuestRecordingComposer.tsx) · [W3C evaluation guidance](https://www.w3.org/WAI/test-evaluate/)

Comparable performance across language pairs and user groups remains unverified for the end-to-end pipeline. The [quality measurement catalog](../operations/conversation-quality-kpis.en.md) lists fairness and coverage metrics as candidates. In consultations, check consequential details such as names, dates, and amounts with the other participant, especially before acting on a translation. [User guidance on AI limitations](../user-guide/pages/18-ki-grenzen-erkennen.md)
