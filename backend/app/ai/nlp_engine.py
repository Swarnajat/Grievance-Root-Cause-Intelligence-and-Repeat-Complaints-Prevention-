"""Multilingual Hindi-English NLP, cross-lingual concept mapping, embeddings, and clustering."""

from __future__ import annotations

import re
import unicodedata
from typing import Dict, List, Sequence, Tuple

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.ai.interfaces import SimilarityMatch


# Cross-lingual concept dictionary mapping Hindi (Devanagari), Hinglish, and English tokens
# to canonical service-delivery concepts so Hindi and English complaints cluster together.
CONCEPT_LEXICON: Dict[str, List[str]] = {
    "water_supply": [
        "water", "drinking water", "tap", "nal jal", "jal", "pani", "paani",
        "पेयजल", "पानी", "नल जल", "नल", "जल आपूर्ति", "टंकी", "tanki",
    ],
    "pump_fault": [
        "pump", "motor", "submersible", "borewell", "handpump", "burned", "burnt",
        "पंप", "मोटर", "सबमर्सिबल", "हैंडपंप", "बोरवेल", "खराब", "जल गई", "मरम्मत",
    ],
    "pipeline_leak": [
        "pipe", "pipeline", "leak", "leakage", "burst", "broken pipe", "pressure",
        "पाइपलाइन", "पाइप", "रिसाव", "लीकेज", "फूट", "प्रेशर", "दबाव",
    ],
    "power_outage": [
        "electricity", "power", "voltage", "transformer", "feeder", "tripping", "bijli", "light",
        "बिजली", "वोल्टेज", "ट्रांसफार्मर", "फीडर", "कटौती", "लाइन", "सप्लाई",
    ],
    "pds_ration": [
        "ration", "pds", "pos", "pos machine", "biometric", "dealer", "fair price", "kotedar", "galla",
        "राशन", "पीडीएस", "ई-पॉस", "बायोमेट्रिक", "कोटेदार", "उचित मूल्य", "अनाज", "गेहूं",
    ],
    "pension_dbt": [
        "pension", "widow", "old age", "dbt", "bank", "kyc", "ifsc", "aadhaar seeding", "disbursal",
        "पेंशन", "वृद्धावस्था", "विधवा", "डीबीटी", "केवाईसी", "बैंक खाता", "भुगतान", "किस्त",
    ],
    "land_records": [
        "land", "mutation", "namantaran", "khasra", "khatauni", "bhu-abhilekh", "patwari", "demarcation", "seemaankan",
        "नामांतरण", "खसरा", "खतौनी", "सीमांकन", "पटवारी", "भूमि", "रकबा",
    ],
    "road_damage": [
        "road", "pothole", "culvert", "waterlogging", "asphalt", "sadak", "gaddha",
        "सड़क", "गड्ढे", "मरम्मत", "डामर", "पुलिया", "जलभराव", "कीचड़",
    ],
    "streetlight": [
        "streetlight", "street light", "led", "pole", "timer", "dark", "lamp",
        "स्ट्रीट लाइट", "खंभा", "अंधेरा", "बंद", "एलईडी", "रोशनी",
    ],
    "sanitation_drain": [
        "drain", "sewer", "garbage", "waste", "sanitation", "naali", "kachra", "safai",
        "नाली", "कचरा", "सफाई", "सीवर", "गंदगी", "चोक", "जल निकासी",
    ],
}

_DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")
_LATIN_RE = re.compile(r"[A-Za-z]")
_HINGLISH_MARKERS = {
    "nahi", "nahin", "paani", "pani", "bijli", "sadak", "kharaab", "kharab",
    "hafta", "din", "band", "jaldi", "chalu", "karaye", "mil", "raha", "hai",
}


class MultilingualNLPEngine:
    """Deterministic, explainable Hindi-English-Hinglish NLP & clustering service."""

    def __init__(self, model_version: str = "jan-drishti-nlp-v1.2.0-demo") -> None:
        self.model_version = model_version
        self._vectorizer = TfidfVectorizer(
            analyzer="char_wb",
            ngram_range=(3, 5),
            min_df=1,
            sublinear_tf=True,
        )

    def detect_language(self, text: str) -> str:
        """Identify whether text is Hindi (hi), English (en), or Hinglish (hinglish)."""
        dev_count = len(_DEVANAGARI_RE.findall(text))
        lat_count = len(_LATIN_RE.findall(text))
        lower_tokens = set(re.findall(r"[a-z]+", text.lower()))

        if dev_count > 5 and lat_count < 10:
            return "hi"
        if dev_count > 3 and lat_count >= 10:
            return "hinglish"
        if lower_tokens & _HINGLISH_MARKERS:
            return "hinglish"
        return "en"

    def normalize_and_extract_concepts(self, text: str) -> Tuple[str, List[str]]:
        """Normalize Unicode text and augment with canonical cross-lingual concept tokens."""
        normalized = unicodedata.normalize("NFKC", text or "").lower()
        normalized = re.sub(r"\[redacted_[a-z_]+\]", " ", normalized)
        normalized = re.sub(r"\s+", " ", normalized).strip()

        matched_concepts: List[str] = []
        for concept, keywords in CONCEPT_LEXICON.items():
            if any(kw in normalized for kw in keywords):
                matched_concepts.append(concept)

        # Append canonical concept tokens twice to bridge Devanagari and English representations
        augmented = normalized
        if matched_concepts:
            concept_bridge = " ".join(matched_concepts * 2)
            augmented = f"{normalized} {concept_bridge}"

        return augmented, matched_concepts

    def encode(self, texts: Sequence[str]) -> np.ndarray:
        """Compute L2-normalized TF-IDF embeddings over normalized + concept-bridged text."""
        if not texts:
            return np.zeros((0, 1), dtype=np.float32)
        augmented_texts = [self.normalize_and_extract_concepts(t)[0] for t in texts]
        matrix = self._vectorizer.fit_transform(augmented_texts)
        return matrix.toarray().astype(np.float32)

    def classify_category(
        self, text: str, categories: Sequence[Tuple[str, str, List[str], List[str]]]
    ) -> Tuple[str, float, List[str]]:
        """Map grievance text to best matching category_id using multilingual keyword overlap.

        `categories` entries: (category_id, category_name, keywords_en, keywords_hi).
        """
        normalized = unicodedata.normalize("NFKC", text or "").lower()
        best_id = categories[0][0]
        best_score = 0.0
        best_hits: List[str] = []

        for cat_id, _cat_name, kw_en, kw_hi in categories:
            hits = [kw for kw in [*kw_en, *kw_hi] if kw.lower() in normalized]
            score = len(hits) / max(len(kw_en) + len(kw_hi), 1)
            if len(hits) > len(best_hits) or (
                len(hits) == len(best_hits) and score > best_score
            ):
                best_id = cat_id
                best_score = min(0.95, 0.45 + 0.12 * len(hits))
                best_hits = hits

        if not best_hits:
            return best_id, 0.35, []
        return best_id, round(best_score, 3), best_hits[:5]

    def find_near_duplicates(
        self, texts: Sequence[str], threshold: float = 0.78
    ) -> List[SimilarityMatch]:
        """Identify near-duplicate pairs using cosine similarity over cross-lingual embeddings."""
        if len(texts) < 2:
            return []
        vectors = self.encode(texts)
        sim_matrix = cosine_similarity(vectors)
        concepts_per_doc = [self.normalize_and_extract_concepts(t)[1] for t in texts]

        matches: List[SimilarityMatch] = []
        n = len(texts)
        for i in range(n):
            for j in range(i + 1, n):
                sim = float(sim_matrix[i, j])
                if sim >= threshold:
                    shared = sorted(
                        set(concepts_per_doc[i]).intersection(concepts_per_doc[j])
                    )
                    explanation = (
                        f"Cosine similarity {sim:.2f} across multilingual n-grams"
                        + (
                            f" and shared concepts ({', '.join(shared)})"
                            if shared
                            else ""
                        )
                    )
                    matches.append(
                        SimilarityMatch(
                            source_index=i,
                            target_index=j,
                            similarity=round(sim, 4),
                            shared_concepts=shared,
                            explanation=explanation,
                        )
                    )
        return matches

    def explain_cluster_grouping(
        self,
        texts: Sequence[str],
        district_name: str,
        block_summary: str,
        scheme_code: str | None = None,
    ) -> Tuple[float, str]:
        """Compute cluster cohesion score and a plain-language grouping explanation."""
        if not texts:
            return 0.0, "No records in cluster."
        if len(texts) == 1:
            return 0.65, f"Single record in {district_name} ({block_summary})."

        vectors = self.encode(texts[:120])
        sim_matrix = cosine_similarity(vectors)
        triu_idx = np.triu_indices(len(vectors), k=1)
        mean_sim = float(np.mean(sim_matrix[triu_idx])) if len(triu_idx[0]) > 0 else 0.7

        concept_counts: Dict[str, int] = {}
        for t in texts:
            for c in self.normalize_and_extract_concepts(t)[1]:
                concept_counts[c] = concept_counts.get(c, 0) + 1
        top_concepts = [
            k for k, _ in sorted(concept_counts.items(), key=lambda kv: kv[1], reverse=True)[:3]
        ]

        scheme_part = f", common scheme reference `{scheme_code}`" if scheme_code else ""
        concept_part = (
            f"shared cross-lingual terms ({', '.join(top_concepts)})"
            if top_concepts
            else "high character/phrase overlap"
        )
        explanation = (
            f"Grouped by {concept_part}, spatial concentration in {district_name} "
            f"({block_summary}){scheme_part}, and temporal clustering "
            f"(mean semantic cohesion {mean_sim:.2f})."
        )
        return round(min(0.96, max(0.55, mean_sim + 0.18)), 3), explanation
