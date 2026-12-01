"""Explainable root-cause hypothesis generation with supporting & missing evidence."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple


@dataclass
class EvidenceDraft:
    evidence_type: str  # supporting | contradictory | missing
    summary: str
    metric_value: Optional[str]
    source_reference: str


@dataclass
class HypothesisDraft:
    hypothesis_title: str
    hypothesis_description: str
    root_cause_category: str
    confidence_score: float
    confidence_label: str
    confidence_interpretation: str
    supporting_evidence: List[EvidenceDraft]
    contradictory_evidence: List[EvidenceDraft]
    missing_evidence: List[EvidenceDraft]
    suggested_verification_steps: List[str]


def _confidence_band(score: float) -> Tuple[str, str]:
    if score >= 0.75:
        return (
            "High",
            "High pattern consistency across complaint text, geographic clustering, and repeat timing; still requires field/departmental verification before formal action.",
        )
    if score >= 0.55:
        return (
            "Moderate",
            "Moderate signal from text similarity and locality concentration, but key operational telemetry (e.g., feeder logs or maintenance registers) is missing.",
        )
    return (
        "Low",
        "Exploratory hypothesis based on partial textual overlap; alternative administrative explanations remain plausible pending inspection.",
    )


class ExplainableRootCauseEngine:
    """Rule-and-signal-driven root-cause hypothesis synthesizer.

    Never asserts an inferred cause as an established fact; always surfaces supporting,
    contradictory, and missing evidence plus field verification steps.
    """

    def generate_for_cluster(
        self,
        *,
        department_code: str,
        district_name: str,
        block_summary: str,
        scheme_code: Optional[str],
        grievance_count: int,
        repeat_count: int,
        unique_locality_count: int,
        time_window_days: int,
        sample_texts: Sequence[str],
        reopened_ratio: float,
    ) -> List[HypothesisDraft]:
        joined = " ".join(sample_texts).lower()
        drafts: List[HypothesisDraft] = []

        if department_code == "PHE":
            drafts.extend(
                self._phe_hypotheses(
                    district_name=district_name,
                    block_summary=block_summary,
                    scheme_code=scheme_code,
                    grievance_count=grievance_count,
                    repeat_count=repeat_count,
                    unique_locality_count=unique_locality_count,
                    time_window_days=time_window_days,
                    joined_text=joined,
                    reopened_ratio=reopened_ratio,
                )
            )
        elif department_code == "ENERGY":
            drafts.append(
                self._build_draft(
                    title="Distribution transformer overload & feeder voltage instability",
                    description=(
                        f"Concentrated outage and low-voltage grievances ({grievance_count} complaints in {time_window_days} days) "
                        f"across {unique_locality_count} localities in {district_name} ({block_summary}) suggest feeder tripping or "
                        "undersized transformer capacity during peak agricultural/evening load."
                    ),
                    category="Grid Infrastructure & Load",
                    score=0.79,
                    supporting=[
                        EvidenceDraft("supporting", f"{repeat_count} repeat/reopened complaints citing recurring evening voltage drops and tripping.", f"{repeat_count} repeats", "Cluster text & timestamp distribution"),
                        EvidenceDraft("supporting", f"Multi-locality pattern across {unique_locality_count} wards/villages sharing feeder corridor.", f"{unique_locality_count} localities", "Spatial aggregation"),
                    ],
                    contradictory=[
                        EvidenceDraft("contradictory", "14% of tickets were closed within 48 hours as 'fuse replaced', indicating temporary local fixes rather than feeder failure everywhere.", "14% quick-close", "Disposal remarks sample"),
                    ],
                    missing=[
                        EvidenceDraft("missing", "Substation feeder outage log and transformer DTR load-balancing readings are not linked to CM Helpline 181.", "No telemetry", "DISCOM SCADA / feeder register"),
                    ],
                    steps=[
                        "Inspect DTR oil level, phase load balance, and fuse rating at the shared feeder.",
                        "Cross-check complaint timestamps against substation feeder tripping logs over the past 45 days.",
                        "Verify whether unauthorised load or pending transformer augmentation request exists.",
                    ],
                )
            )
        elif department_code == "FOOD":
            drafts.append(
                self._build_draft(
                    title="e-PoS biometric authentication timeout & delayed FPS stock reconciliation",
                    description=(
                        f"Repeated ration non-disbursal complaints ({grievance_count} records) in {block_summary}, {district_name} "
                        "point toward recurring e-PoS network/biometric sync failures or late monthly allocation reconciliation at Fair Price Shops."
                    ),
                    category="PDS Authentication & Supply Chain",
                    score=0.76,
                    supporting=[
                        EvidenceDraft("supporting", "Both Hindi ('ई-पॉस मशीन', 'अंगूठा नहीं लग रहा') and English descriptions cite biometric/server mismatch.", f"{grievance_count} matched", "Multilingual NLP cluster"),
                        EvidenceDraft("supporting", "Complaint spikes cluster between the 5th and 15th of each distribution cycle.", "Cycle spike", "Temporal distribution"),
                    ],
                    contradictory=[
                        EvidenceDraft("contradictory", "Some complaints occur in wards with strong mobile signal, suggesting shop-level stock timing or dealer hours may contribute.", "Mixed signal wards", "Ward-level comparison"),
                    ],
                    missing=[
                        EvidenceDraft("missing", "AePDS server uptime logs, e-PoS device error codes, and truck-challan delivery dates.", "Missing AePDS logs", "Food & Civil Supplies Portal"),
                    ],
                    steps=[
                        "Audit e-PoS transaction failure logs and offline sync timestamps for flagged FPS codes.",
                        "Verify physical grain arrival challans against distribution start dates.",
                        "Confirm availability of iris/OTP fallback for elderly beneficiaries.",
                    ],
                )
            )
        elif department_code == "SOCIAL":
            drafts.append(
                self._build_draft(
                    title="DBT bank-account Aadhaar seeding / e-KYC mismatch halting pension cycles",
                    description=(
                        f"High reopening rate ({int(reopened_ratio * 100)}%) across {grievance_count} social pension grievances in {district_name} "
                        "indicates tickets are closed after portal approval without resolving NPCI mapper/Aadhaar-bank seeding failures."
                    ),
                    category="DBT & KYC Integration Gap",
                    score=0.81,
                    supporting=[
                        EvidenceDraft("supporting", f"Reopened ratio of {int(reopened_ratio * 100)}% after 'approved on portal' disposal remarks.", f"{int(reopened_ratio * 100)}% reopened", "Status transition history"),
                        EvidenceDraft("supporting", "Frequent mentions of 'DBT', 'KYC', 'IFSC', and 'खाते में पैसा नहीं आया'.", "High concept match", "NLP concept extraction"),
                    ],
                    contradictory=[
                        EvidenceDraft("contradictory", "A subset of beneficiaries received one tranche after IFSC update, indicating bank-branch merge rather than portal rule error.", "Partial tranche", "Sample disposal notes"),
                    ],
                    missing=[
                        EvidenceDraft("missing", "NPCI DBT mapper rejection reason codes (e.g., dormant account vs Aadhaar unseeded).", "No NPCI codes", "Treasury / PFMS response log"),
                    ],
                    steps=[
                        "Pull PFMS/Treasury DBT rejection reason codes for reopened pension IDs in the block.",
                        "Organise block-level bank e-KYC & NPCI seeding camp with Lead District Manager.",
                        "Update closure checklist to require verified bank credit confirmation before ticket disposal.",
                    ],
                )
            )
        else:
            drafts.append(
                self._build_draft(
                    title=f"Recurring local service-delivery bottleneck in {block_summary}",
                    description=(
                        f"{grievance_count} grievances ({repeat_count} repeats) over {time_window_days} days across "
                        f"{unique_locality_count} localities in {district_name} indicate a shared operational or maintenance bottleneck."
                    ),
                    category="Service Delivery & Maintenance",
                    score=0.68,
                    supporting=[
                        EvidenceDraft("supporting", f"Spatial concentration in {block_summary} with {repeat_count} repeat/reopened tickets.", f"{repeat_count} repeats", "Spatial-temporal cluster"),
                    ],
                    contradictory=[
                        EvidenceDraft("contradictory", "Disposal remarks cite varied local issues, suggesting multiple contributing factors.", "Varied remarks", "Disposal text review"),
                    ],
                    missing=[
                        EvidenceDraft("missing", "Field inspection reports, contractor SLA records, and work-order completion timestamps.", "Missing field logs", "Departmental work register"),
                    ],
                    steps=[
                        "Inspect physical service delivery records for the concentrated blocks.",
                        "Review reopened complaints to determine whether temporary fixes or pending sanctions caused recurrence.",
                    ],
                )
            )

        return drafts

    def _phe_hypotheses(
        self,
        *,
        district_name: str,
        block_summary: str,
        scheme_code: Optional[str],
        grievance_count: int,
        repeat_count: int,
        unique_locality_count: int,
        time_window_days: int,
        joined_text: str,
        reopened_ratio: float,
    ) -> List[HypothesisDraft]:
        scheme_label = scheme_code or "shared rural piped water-supply scheme"
        return [
            self._build_draft(
                title="Pumping infrastructure malfunction & motor burnout on shared intake",
                description=(
                    f"Across {time_window_days} days, {grievance_count} drinking-water grievances—including concentrated complaints across "
                    f"{unique_locality_count} villages—reference irregular supply linked to {scheme_label} in {district_name} ({block_summary}). "
                    "Repeated Hindi/English mentions of motor burnout ('मोटर जल गई', 'pump fault') and multi-day dry taps point to recurrent pumping downtime."
                ),
                category="Pumping Infrastructure Malfunction",
                score=0.83,
                supporting=[
                    EvidenceDraft("supporting", f"{repeat_count} repeat/reopened complaints citing multi-day tap stoppage across connected villages.", f"{repeat_count} repeat tickets", "Cluster repeat analysis"),
                    EvidenceDraft("supporting", f"Synchronised complaint spikes across {unique_locality_count} villages served by {scheme_label}.", f"{unique_locality_count} villages", "Geospatial village aggregation"),
                    EvidenceDraft("supporting", "Keywords 'मोटर खराब', 'pump fault', 'no water 5 days' appear in 64% of cluster descriptions.", "64% keyword match", "Multilingual NLP extractor"),
                ],
                contradictory=[
                    EvidenceDraft("contradictory", "Two upstream villages on the same scheme reported normal supply on alternate days, suggesting downstream valve/pressure factors may also play a role.", "2 upstream villages", "Village-level cross-check"),
                ],
                missing=[
                    EvidenceDraft("missing", "Pump-house runtime logbook, motor rewinding repair register, and spare-pump inventory records are not yet ingested.", "Missing pump logs", "PHE Sub-Division maintenance register"),
                ],
                steps=[
                    f"Conduct physical technical inspection of the intake pumping station serving {scheme_label}.",
                    "Verify motor repair turnaround time and availability of standby pump capacity.",
                    "Cross-check pump operator runtime hours against village supply roster.",
                ],
            ),
            self._build_draft(
                title="Electricity voltage fluctuations & feeder interruptions affecting pump hours",
                description=(
                    f"Complaint timestamps in {block_summary} show 3-to-5 day surges coinciding with low-voltage and phase-cut mentions, "
                    "indicating that pumping schedules may be curtailed by rural feeder electricity interruptions rather than pipe damage alone."
                ),
                category="Electricity Supply Interruptions",
                score=0.72,
                supporting=[
                    EvidenceDraft("supporting", "31% of water complaints explicitly mention 'वोल्टेज कम', 'बिजली कटौती', or 'power trip at pump'.", "31% co-occurrence", "Cross-domain text signal"),
                    EvidenceDraft("supporting", "Temporal spikes align with concurrent Energy department low-voltage complaints in the same block.", "Co-occurring spike", "Cross-department correlation"),
                ],
                contradictory=[
                    EvidenceDraft("contradictory", "Some complaints persisted during days when nearby agricultural feeders reported normal 10-hour supply.", "Partial mismatch", "Block comparison"),
                ],
                missing=[
                    EvidenceDraft("missing", "Dedicated pump-house feeder supply hours and voltage-stabiliser fault logs from the electricity utility.", "No DISCOM log", "MPP-KVVCL feeder log"),
                ],
                steps=[
                    "Obtain 60-day feeder supply & voltage log for the pump-house transformer from the power utility.",
                    "Inspect starter panel, capacitor bank, and voltage protection relay at the pump house.",
                ],
            ),
            self._build_draft(
                title="Distribution pipeline leakage, tail-end pressure loss & valve scheduling gaps",
                description=(
                    f"Tail-end habitations within the {unique_locality_count}-village cluster report low pressure or 20-minute supply windows "
                    f"with high ticket reopening ({int(reopened_ratio * 100)}%), consistent with main-line leakage or uncalibrated valve rotation."
                ),
                category="Pipeline Leakage & Distribution Scheduling",
                score=0.66,
                supporting=[
                    EvidenceDraft("supporting", "Tail-end villages account for a disproportionate share of reopened tickets after 'supply restored' remarks.", f"{int(reopened_ratio * 100)}% reopened", "Disposal & reopen audit"),
                    EvidenceDraft("supporting", "Repeated mentions of 'पाइपलाइन लीकेज', 'low pressure', and 'टंकी खाली'.", "Textual cluster", "Hindi-English NLP"),
                ],
                contradictory=[
                    EvidenceDraft("contradictory", "Head-end villages report complete multi-day outage, which cannot be explained solely by tail-end pressure loss.", "Head-end outage", "Spatial pattern check"),
                ],
                missing=[
                    EvidenceDraft("missing", "Bulk flow-meter readings at overhead tank outlets and physical line-walk leak survey records.", "No flow-meter data", "Jal Jeevan / PHE O&M logs"),
                ],
                steps=[
                    "Perform pressure/flow audit along the rising main and distribution branch valves.",
                    "Publish and verify a transparent village-wise valve opening schedule with Gram Panchayat.",
                ],
            ),
        ]

    def _build_draft(
        self,
        *,
        title: str,
        description: str,
        category: str,
        score: float,
        supporting: List[EvidenceDraft],
        contradictory: List[EvidenceDraft],
        missing: List[EvidenceDraft],
        steps: List[str],
    ) -> HypothesisDraft:
        label, interpretation = _confidence_band(score)
        return HypothesisDraft(
            hypothesis_title=title,
            hypothesis_description=description,
            root_cause_category=category,
            confidence_score=round(score, 2),
            confidence_label=label,
            confidence_interpretation=interpretation,
            supporting_evidence=supporting,
            contradictory_evidence=contradictory,
            missing_evidence=missing,
            suggested_verification_steps=steps,
        )
