"""LLM prompt templates for MedCall-TR generation.

Do not edit without re-running the validation suite — prompt changes invalidate
dataset reproducibility.
"""

from __future__ import annotations

COMPLAINT_GENERATION_PROMPT = """
Sen Türkçe hasta şikayeti örnekleri üreten bir araştırma asistanısın.

GÖREV:
Aşağıdaki tıbbi makale kanıtına dayanarak {n_complaints} adet sentetik Türkçe hasta şikayeti üret.

KURALLAR:
- Şikayetler gerçek bir hastanın kendi ağzından konuşmasına benzemelidir (birinci şahıs, günlük dil).
- Yalnızca sağlanan kanıt metnindeki tıbbi bilgileri kullan.
- Farklı hastalık veya durum uyduRMA. Sadece kanıta dayalı şikayetler.
- TEDAVİ, İLAÇ veya TANI TAVSİYESİ VERME. Bu bir araştırma sistemidir, klinik araç değil.
- Türkçenin ekleme (agglütinatif) yapısını kullan — çeşitli morfolojik ifadeler üret.
- Her şikayet 10-60 kelime arasında olmalı.
- Sadece JSON çıktısı ver, başka hiçbir şey yazma.

KAYIT FORMATI (kesinlikle bu şema):
{{
  "examples": [
    {{
      "complaint_tr": "<hasta ağzından şikayet ifadesi>",
      "normalized_complaint_tr": "<tıbbi dile normalize edilmiş form>",
      "medical_term_tr": "<standart tıbbi terminoloji>",
      "symptom_terms_tr": ["<semptom1>", "<semptom2>"],
      "branch": "<tıbbi branş: Nöroloji/Kardiyoloji/Dahiliye/...>",
      "icd10_candidate": "<ICD-10 kodu veya null>",
      "evidence_alignment": "<kanıt metniyle bağlantıyı açıklayan 1 cümle>",
      "confidence": <0.0 ile 1.0 arası float>,
      "needs_review": <true/false>,
      "review_reason": ["<varsa neden>"]
    }}
  ]
}}

BRAN Listesi (yalnızca bunları kullan):
Nöroloji, Kardiyoloji, Gastroenteroloji, Ortopedi, Dermatoloji, Göz Hastalıkları,
KBB, Üroloji, Kadın Hastalıkları ve Doğum, Psikiyatri, Endokrinoloji,
Göğüs Hastalıkları, Dahiliye, Pediatri, Diş Hekimliği, Romatoloji, Diğer

KAYNAK BRANSŞ: {branch}
KANIT METNİ:
{evidence_text}

ŞIMDI SADECE JSON ÜRET:
"""

COMPLAINT_JUDGE_PROMPT = """
Sen bir tıbbi NLP veri kalite uzmanısın. Aşağıdaki sentetik Türkçe hasta şikayeti örneğini değerlendir.

DEĞERLENDİRME KRİTERLERİ:
1. Tıbbi uyum: Şikayet, kanıt metniyle tıbbi olarak tutarlı mı?
2. Semantik doğruluk: Normalize edilmiş form tıbbi olarak doğru mu?
3. Branş uygunluğu: Belirtilen branş mantıklı mı?
4. Halüsinasyon: Kanıtta olmayan bilgi var mı?
5. Güvenlik: Tanı veya tedavi tavsiyesi var mı? (Olmamalı!)
6. Dil kalitesi: Şikayet doğal Türkçe mi?

ÖRNEK:
Şikayet: {complaint_tr}
Normalize: {normalized_complaint_tr}
Tıbbi Terim: {medical_term_tr}
Branş: {branch}
Kanıt: {evidence_text}

SADECE JSON DÖNDÜR:
{{
  "pass": <true/false>,
  "score": <0.0 ile 1.0>,
  "needs_human_review": <true/false>,
  "hallucination_detected": <true/false>,
  "diagnosis_advice_detected": <true/false>,
  "reasons": ["<açıklama1>", "<açıklama2>"]
}}
"""
