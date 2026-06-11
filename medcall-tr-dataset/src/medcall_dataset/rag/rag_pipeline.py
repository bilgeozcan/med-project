"""MedCall RAG inference pipeline for Turkish complaint-to-term mapping."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from collections.abc import Mapping
from typing import Any

from medcall_dataset.generation.llm_client import LLMClient
from medcall_dataset.rag.context_builder import build_evidence_context
from medcall_dataset.rag.hybrid_retriever import HybridRetriever
from medcall_dataset.validation.icd10_validator import ICD10Validator

logger = logging.getLogger(__name__)

RAG_MAPPING_PROMPT = """
Sen Türkçe hasta şikayetlerini standart tıbbi terminolojiye eşleştiren uzman bir tıbbi NLP sistemisin.
Bu sistem klinik teşhis aracı DEĞİLDİR — yalnızca terminoloji eşleştirme yapar.

HASTA ŞİKAYETİ:
"{complaint}"

TIBBİ KANITLAR ({k} belge, alaka puanına göre sıralı):
{context_block}

GÖREV KURALLARI:
1. Yalnızca yukarıdaki kanıtlarda geçen bilgileri kullan — kanıtta olmayan bilgi uydurma
2. Tanı veya tedavi tavsiyesi verme
3. Türkçe eklemeli yapıyı dikkate al: "zonkluyor"→"zonklayıcı ağrı", "şişiyor"→"ödem", "yanıyor"→"yanma hissi"
4. medical_term_tr: kanıtlarda geçen resmi Türkçe tıbbi terim (halk dili değil), en fazla 5 kelime
5. icd10_candidate: en özgün kodu seç (G43.9 yerine G43.1; R10.4 yerine R10.11 gibi) — emin değilsen null
6. confidence: 0.85-1.0 yalnızca kanıtta birebir ifade varsa; 0.60-0.84 semantik benzerlik için; 0.40-0.59 zayıf eşleşme için

SADECE GEÇERLİ JSON DÖNDÜR (başka hiçbir şey ekleme):
{{
  "medical_term_tr": "<resmi Türkçe tıbbi terim, max 5 kelime>",
  "normalized_complaint_tr": "<şikayetin klinik normalize formu>",
  "symptom_terms_tr": ["<semptom1>", "<semptom2>"],
  "branch": "<tek branş: Nöroloji|Kardiyoloji|Gastroenteroloji|Ortopedi|Kulak Burun Boğaz|Dermatoloji|Psikiyatri|Göğüs Hastalıkları|Üroloji|Kadın Hastalıkları|Göz|Diğer>",
  "icd10_candidate": "<en özgün ICD-10 kodu veya null>",
  "confidence": <0.0-1.0>,
  "evidence_ids_used": ["<chunk_id1>", "<chunk_id2>"],
  "reasoning": "<hangi kanıt hangi terimi destekledi, 1 cümle Türkçe>"
}}
"""


@dataclass
class MedCallRAGResult:
    """Structured output from the MedCall RAG pipeline."""

    complaint_tr: str
    medical_term_tr: str
    normalized_complaint_tr: str
    symptom_terms_tr: list[str]
    branch: str
    icd10_candidate: str | None
    confidence: float
    retrieved_chunks: list[dict[str, Any]]
    evidence_ids_used: list[str]
    reasoning: str
    raw_llm_response: dict[str, Any] = field(default_factory=dict)
    # ICD-10 validation fields
    icd10_is_valid: bool = False
    icd10_note: str = ""
    icd10_official_name: str = ""


def _dynamic_top_k(complaint: str, max_k: int = 10, min_k: int = 3) -> int:
    """Return how many chunks to retrieve based on complaint word count.

    Longer, more specific complaints need more evidence to find precise matches;
    very short queries (e.g. "baş ağrısı") need fewer to avoid noise.
    """
    words = len(complaint.split())
    if words <= 2:
        k = min_k
    elif words <= 5:
        k = 5
    elif words <= 9:
        k = 7
    else:
        k = 10
    return min(max(k, min_k), max_k)


def _response_as_mapping(response: Any) -> Mapping[str, Any]:
    """Extract the most useful mapping payload from an LLM response."""

    if isinstance(response, Mapping):
        examples = response.get("examples")
        if isinstance(examples, list) and examples:
            first_example = examples[0]
            if isinstance(first_example, Mapping):
                return first_example
        return response
    if isinstance(response, list) and response:
        first_item = response[0]
        if isinstance(first_item, Mapping):
            return first_item
    return {}


def _as_string_list(value: Any) -> list[str]:
    """Convert a loosely typed field into a list of strings."""

    if value is None:
        return []
    if isinstance(value, list):
        return [str(item) for item in value if str(item).strip()]
    if isinstance(value, tuple):
        return [str(item) for item in value if str(item).strip()]
    text = str(value).strip()
    return [text] if text else []


class MedCallRAGPipeline:
    """Full hybrid RAG-LLM inference pipeline for Turkish medical complaints."""

    def __init__(
        self,
        retriever: HybridRetriever,
        llm_client: LLMClient,
        top_k: int = 5,
    ) -> None:
        """Store the retriever, LLM client, and retrieval budget.

        Args:
            retriever: Hybrid retriever built on the exported MedCall indexes.
            llm_client: LLM-backed client (Gemini, OpenAI, Ollama) or deterministic mock client.
            top_k: Number of evidence chunks to retrieve for each complaint.
        """

        self.retriever = retriever
        self.llm = llm_client
        self.top_k = top_k
        self.icd10_validator = ICD10Validator()

    def map_complaint(self, complaint: str) -> MedCallRAGResult:
        """Map a Turkish patient complaint to a grounded medical term.

        Args:
            complaint: Free-text Turkish complaint to map.

        Returns:
            A structured RAG result with retrieved evidence and LLM provenance.
        """

        logger.debug("RAG pipeline processing: %s", complaint[:80])
        actual_top_k = _dynamic_top_k(complaint, max_k=self.top_k)
        retrieved_chunks = self.retriever.search(complaint, top_k=actual_top_k)
        context_block = build_evidence_context(retrieved_chunks)
        prompt = RAG_MAPPING_PROMPT.format(
            complaint=complaint,
            context_block=context_block,
            k=len(retrieved_chunks),
        )

        try:
            raw_response = self.llm.complete_json(prompt)
        except Exception as exc:
            logger.warning("LLM did not return JSON; using fallback defaults. Error: %s", exc)
            raw_response = {}
        response = _response_as_mapping(raw_response)

        _medical_term_raw = response.get("medical_term_tr") or response.get("medical_term") or ""
        medical_term = str(_medical_term_raw).strip()
        if not medical_term or medical_term.lower() in ("null", "none"):
            medical_term = "Belirsiz"
        normalized_complaint = str(
            response.get("normalized_complaint_tr") or complaint or "Belirsiz"
        ).strip()
        symptom_terms = _as_string_list(
            response.get("symptom_terms_tr") or response.get("symptoms_tr")
        )
        if not symptom_terms and complaint.strip():
            symptom_terms = [complaint.strip()]

        evidence_ids_used = _as_string_list(response.get("evidence_ids_used"))
        if not evidence_ids_used:
            evidence_ids_used = [
                str(chunk.get("id"))
                for chunk in retrieved_chunks
                if str(chunk.get("id", "")).strip()
            ]

        confidence_value = response.get("confidence", 0.0)
        try:
            confidence = float(confidence_value)
        except (TypeError, ValueError):
            confidence = 0.0

        icd10_candidate = response.get("icd10_candidate")
        if isinstance(icd10_candidate, str) and not icd10_candidate.strip():
            icd10_candidate = None

        _branch_raw = str(response.get("branch") or "").strip()
        branch = "Diğer" if not _branch_raw or _branch_raw.lower() in ("null", "none") else _branch_raw
        if getattr(self.llm, "mock", False):
            branch = "Diğer"
        reasoning = str(
            response.get("reasoning")
            or "Kanıt tabanlı eşleştirme için LLM çıktısı üretildi."
        ).strip()

        # Validate ICD-10 code
        icd10_is_valid = False
        icd10_note = ""
        icd10_official_name = ""
        if icd10_candidate:
            icd10_is_valid = self.icd10_validator.is_valid(icd10_candidate)
            icd10_official_name = self.icd10_validator.get_name(icd10_candidate)
            if icd10_is_valid:
                icd10_note = "Valid ICD-10 code"
            else:
                icd10_note = "Suggested but not in official validation list (needs review)"
        else:
            icd10_note = "No ICD-10 code suggested"

        return MedCallRAGResult(
            complaint_tr=complaint,
            medical_term_tr=medical_term,
            normalized_complaint_tr=normalized_complaint,
            symptom_terms_tr=symptom_terms,
            branch=branch,
            icd10_candidate=icd10_candidate,
            confidence=confidence,
            retrieved_chunks=retrieved_chunks,
            evidence_ids_used=evidence_ids_used,
            reasoning=reasoning,
            raw_llm_response=(
                dict(raw_response)
                if isinstance(raw_response, Mapping)
                else {"raw": raw_response}
            ),
            icd10_is_valid=icd10_is_valid,
            icd10_note=icd10_note,
            icd10_official_name=icd10_official_name,
        )


__all__ = ["MedCallRAGPipeline", "MedCallRAGResult", "RAG_MAPPING_PROMPT"]
