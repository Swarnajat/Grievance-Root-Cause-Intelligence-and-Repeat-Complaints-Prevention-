"""Seed service creating an entirely synthetic Madhya Pradesh demonstration dataset."""

from __future__ import annotations

import os
import random
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Tuple

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.nlp_engine import MultilingualNLPEngine
from app.ai.pii_redactor import PIIRedactor
from app.ai.root_cause import ExplainableRootCauseEngine
from app.core.config import get_settings
from app.core.security import hash_citizen_identifier, hash_password
from app.models.domain import (
    AuditLog,
    ClusterEvidence,
    Department,
    District,
    EvidenceType,
    Grievance,
    GrievanceCategory,
    GrievanceCluster,
    GrievanceStatus,
    Intervention,
    InterventionAssignment,
    InterventionPriority,
    InterventionStatus,
    InterventionUpdate,
    ModelVersion,
    OfficerReview,
    Permission,
    RepeatType,
    ReviewDecision,
    Role,
    RoleName,
    RolePermission,
    RootCauseHypothesis,
    User,
    VerificationStatus,
)
from app.services.auth_service import ROLE_PERMISSIONS_MAP


def _make_box_polygon(lat: float, lng: float, d_lat: float = 0.24, d_lng: float = 0.28) -> List[List[float]]:
    """Create an illustrative district bounding polygon around centroid."""
    return [
        [round(lat - d_lat, 4), round(lng - d_lng, 4)],
        [round(lat - d_lat * 0.6, 4), round(lng + d_lng, 4)],
        [round(lat + d_lat, 4), round(lng + d_lng * 0.7, 4)],
        [round(lat + d_lat * 0.8, 4), round(lng - d_lng * 0.9, 4)],
        [round(lat - d_lat, 4), round(lng - d_lng, 4)],
    ]


MP_DEPARTMENTS = [
    ("PHE", "Public Health Engineering", "लोक स्वास्थ्य यांत्रिकी"),
    ("ENERGY", "Energy & Power Distribution", "ऊर्जा एवं विद्युत वितरण"),
    ("FOOD", "Food, Civil Supplies & PDS", "खाद्य, नागरिक आपूर्ति एवं पीडीएस"),
    ("SOCIAL", "Social Justice & Pensions", "सामाजिक न्याय एवं पेंशन"),
    ("REVENUE", "Revenue & Land Records", "राजस्व एवं भू-अभिलेख"),
    ("PWD", "Public Works (Roads & Bridges)", "लोक निर्माण विभाग (सड़क एवं पुल)"),
    ("URBAN", "Urban Development & Municipal Services", "नगरीय विकास एवं नगर सेवाएं"),
    ("PANCHAYAT", "Panchayat & Rural Services", "पंचायत एवं ग्रामीण सेवाएं"),
]

MP_DISTRICTS = [
    ("SEHORE", "Sehore (Demo Focus)", "सीहोर (प्रदर्शन जिला)", "Bhopal", 23.2030, 77.0844),
    ("BHOPAL", "Bhopal", "भोपाल", "Bhopal", 23.2599, 77.4126),
    ("INDORE", "Indore", "इंदौर", "Indore", 22.7196, 75.8577),
    ("JABALPUR", "Jabalpur", "जबलपुर", "Jabalpur", 23.1815, 79.9864),
    ("GWALIOR", "Gwalior", "ग्वालियर", "Gwalior", 26.2183, 78.1828),
    ("REWA", "Rewa", "रीवा", "Rewa", 24.5362, 81.3037),
    ("SAGAR", "Sagar", "सागर", "Sagar", 23.8388, 78.7378),
    ("UJJAIN", "Ujjain", "उज्जैन", "Ujjain", 23.1765, 75.7885),
    ("SATNA", "Satna", "सतना", "Rewa", 24.6005, 80.8322),
    ("CHHINDWARA", "Chhindwara", "छिंदवाड़ा", "Jabalpur", 22.0574, 78.9382),
]

CATEGORIES_SPEC = [
    ("PHE", "Drinking Water", "Irregular Piped Water Supply", 7, ["water", "tap", "pump", "pipeline", "nal jal"], ["पेयजल", "पानी", "नल जल", "मोटर", "टंकी"]),
    ("ENERGY", "Electricity", "Transformer & Voltage Faults", 5, ["electricity", "voltage", "transformer", "feeder"], ["बिजली", "वोल्टेज", "ट्रांसफार्मर", "कटौती"]),
    ("FOOD", "Public Distribution System", "e-PoS & Ration Disbursal", 7, ["ration", "pds", "pos", "biometric", "dealer"], ["राशन", "पीडीएस", "ई-पॉस", "अनाज"]),
    ("SOCIAL", "Pension Payments", "DBT & KYC Pension Delay", 15, ["pension", "widow", "dbt", "kyc", "bank"], ["पेंशन", "विधवा", "डीबीटी", "केवाईसी"]),
    ("REVENUE", "Land Records", "Mutation & Khasra Correction", 30, ["land", "mutation", "khasra", "demarcation", "patwari"], ["नामांतरण", "खसरा", "सीमांकन", "पटवारी"]),
    ("PWD", "Roads", "Potholes & Culvert Damage", 21, ["road", "pothole", "culvert", "waterlogging"], ["सड़क", "गड्ढे", "पुलिया", "मरम्मत"]),
    ("URBAN", "Streetlights", "Non-Functional Ward Streetlights", 7, ["streetlight", "led", "pole", "dark"], ["स्ट्रीट लाइट", "खंभा", "अंधेरा"]),
    ("URBAN", "Municipal Services", "Drainage & Waste Collection", 5, ["drain", "garbage", "sanitation", "sewer"], ["नाली", "कचरा", "सफाई"]),
    ("PANCHAYAT", "Municipal Services", "Rural Drainage & Handpump Maintenance", 10, ["drain", "handpump", "sanitation"], ["नाली", "हैंडपंप", "सफाई"]),
]


def ensure_seed_data(db: Session) -> None:
    """Populate normalized reference tables, RBAC accounts, and synthetic demo analytics once."""
    existing_role = db.scalar(select(Role).limit(1))
    if existing_role is not None:
        return

    settings = get_settings()
    rng = random.Random(20261201)
    now = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    redactor = PIIRedactor()
    nlp = MultilingualNLPEngine(settings.AI_MODEL_VERSION)
    rc_engine = ExplainableRootCauseEngine()

    # 1. Permissions & Roles
    perm_objs: Dict[str, Permission] = {}
    all_codes = sorted({c for perms in ROLE_PERMISSIONS_MAP.values() for c in perms})
    for code in all_codes:
        perm = Permission(code=code, description=f"Permission to {code.replace(':', ' ')}")
        db.add(perm)
        perm_objs[code] = perm
    db.flush()

    role_meta = {
        RoleName.STATE_ADMIN: ("State Administrator", "Full cross-department and cross-district state oversight."),
        RoleName.DEPARTMENT_OFFICER: ("Department Officer", "Scoped to assigned line department across districts."),
        RoleName.DISTRICT_OFFICER: ("District Officer", "Scoped to assigned district across departments."),
        RoleName.DATA_ANALYST: ("Data Analyst", "Cross-cutting analytics, CSV ingestion, and model evaluation."),
        RoleName.AUDITOR: ("Read-only Auditor", "Independent read-only audit of reviews, interventions, and logs."),
    }
    role_objs: Dict[RoleName, Role] = {}
    for role_name, (disp, desc) in role_meta.items():
        role = Role(name=role_name, display_name=disp, description=desc)
        db.add(role)
        db.flush()
        for code in ROLE_PERMISSIONS_MAP[role_name]:
            db.add(RolePermission(role_id=role.id, permission_id=perm_objs[code].id))
        role_objs[role_name] = role

    # 2. Departments & Districts
    dept_objs: Dict[str, Department] = {}
    for code, name_en, name_hi in MP_DEPARTMENTS:
        dept = Department(code=code, name_en=name_en, name_hi=name_hi)
        db.add(dept)
        dept_objs[code] = dept

    dist_objs: Dict[str, District] = {}
    for code, name_en, name_hi, div, lat, lng in MP_DISTRICTS:
        dist = District(
            code=code,
            name_en=name_en,
            name_hi=name_hi,
            division=div,
            centroid_lat=lat,
            centroid_lng=lng,
            boundary_polygon=_make_box_polygon(lat, lng),
        )
        db.add(dist)
        dist_objs[code] = dist
    db.flush()

    # 3. Categories
    cat_objs: Dict[Tuple[str, str], GrievanceCategory] = {}
    for dept_code, cat_name, sub_name, sla, kw_en, kw_hi in CATEGORIES_SPEC:
        cat = GrievanceCategory(
            department_id=dept_objs[dept_code].id,
            category_name=cat_name,
            subcategory_name=sub_name,
            service_standard_days=sla,
            keywords_en=kw_en,
            keywords_hi=kw_hi,
        )
        db.add(cat)
        cat_objs[(dept_code, cat_name)] = cat
    db.flush()

    # 4. Seed Demo Users (password configurable via env var DEMO_USER_PASSWORD)
    demo_pw = os.environ.get("DEMO_USER_PASSWORD", "JanDrishti#Demo2026")
    pw_hash = hash_password(demo_pw)
    users_spec = [
        ("state.admin", "Ananya Deshmukh (IAS)", "state.admin@mp.demo.gov.in", RoleName.STATE_ADMIN, None, None),
        ("phe.officer", "Rajeshwar Tiwari (Chief Engineer, PHE)", "phe.officer@mp.demo.gov.in", RoleName.DEPARTMENT_OFFICER, dept_objs["PHE"].id, None),
        ("sehore.collector", "Meenakshi Verma (District Officer, Sehore)", "sehore.do@mp.demo.gov.in", RoleName.DISTRICT_OFFICER, None, dist_objs["SEHORE"].id),
        ("data.analyst", "Vikramaditya Kulkarni (Lead Data Analyst)", "analyst@mp.demo.gov.in", RoleName.DATA_ANALYST, None, None),
        ("state.auditor", "Dr. Kavita Joshi (Audit Officer)", "auditor@mp.demo.gov.in", RoleName.AUDITOR, None, None),
    ]
    user_objs: Dict[str, User] = {}
    for uname, fname, email, rname, dept_id, dist_id in users_spec:
        u = User(
            username=uname,
            full_name=fname,
            email=email,
            password_hash=pw_hash,
            role_id=role_objs[rname].id,
            department_id=dept_id,
            district_id=dist_id,
        )
        db.add(u)
        user_objs[uname] = u
    db.flush()

    # 5. Model Version
    model_v = ModelVersion(
        version_tag=settings.AI_MODEL_VERSION,
        provider_name=settings.AI_PROVIDER,
        embedding_method="Multilingual Character+Concept TF-IDF (n-gram 3-5, cross-lingual lexicon)",
        clustering_method="Spatio-Temporal + Cosine Similarity Agglomerative Grouping",
        classification_f1=0.89,
        duplicate_precision=0.92,
        cluster_silhouette=0.71,
        root_cause_acceptance_rate=0.78,
        notes="Deterministic synthetic demonstration evaluation benchmark across Hindi, Hinglish, and English records.",
        is_active=True,
    )
    db.add(model_v)
    db.flush()

    # 6. Build Clusters & Grievances
    # Primary Showcase Cluster: PHE Sehore (420 complaints over 60 days; 280 concentrated across 12 villages)
    phe_villages_12 = [
        "Bilquisganj", "Amlaha", "Jamoniya", "Bilkisganj Khurd",
        "Kothri", "Lasudiya", "Jhagariya", "Semra",
        "Mundi", "Barkheda", "Nijampur", "Pipaliya Mira",
    ]
    phe_other_villages = ["Ichhawar Ward-2", "Nasrullaganj", "Budhni", "Ashta Rural", "Shyampur"]

    phe_cluster = GrievanceCluster(
        cluster_code="CLU-SEHORE-PHE-01",
        title_en="Irregular Drinking-Water Supply — Sehore Rural Piped Scheme (420 Complaints / 60 Days)",
        title_hi="अनियमित पेयजल आपूर्ति — सीहोर ग्रामीण नल-जल योजना (420 शिकायतें / 60 दिन)",
        department_id=dept_objs["PHE"].id,
        district_id=dist_objs["SEHORE"].id,
        category_id=cat_objs[("PHE", "Drinking Water")].id,
        block_summary="Sehore & Ichhawar Blocks (280 concentrated across 12 villages)",
        scheme_code="NAL-JAL-SEHORE-04",
        grievance_count=420,
        repeat_count=238,
        unique_locality_count=12,
        time_window_days=60,
        first_seen_at=now - timedelta(days=60),
        last_seen_at=now - timedelta(hours=6),
        cohesion_score=0.86,
        grouping_explanation=(
            "Grouped 420 PHE drinking-water grievances over 60 days: 280 records concentrate across "
            "12 villages linked to scheme NAL-JAL-SEHORE-04, sharing Hindi/English concepts "
            "(water_supply, pump_fault, pipeline_leak) and synchronised 4-6 day outage spikes."
        ),
        is_emerging_alert=True,
        model_version_id=model_v.id,
    )
    db.add(phe_cluster)
    db.flush()

    phe_templates = [
        ("hi", "ग्राम {village} में नल-जल योजना {scheme} से पिछले 5 दिनों से पीने का पानी नहीं आ रहा है। पंप मोटर खराब बताई जा रही है।"),
        ("hi", "ग्राम {village} की पानी की टंकी खाली पड़ी है, पाइपलाइन में प्रेशर बिल्कुल नहीं है और बिजली वोल्टेज भी कम रहता है।"),
        ("hinglish", "{village} mein pichle 4 din se nal jal paani nahi aa raha hai, pump motor jal gayi hai aur repair pending hai."),
        ("en", "Irregular drinking water supply in {village} under {scheme}; intake pump tripped due to voltage fluctuation and taps remain dry."),
        ("en", "Repeated complaint for {village}: tail-end pipeline leakage and no scheduled tap water for 6 days despite previous ticket closure."),
    ]

    seq_num = 1
    first_phe_id: str | None = None
    for i in range(420):
        is_core_12 = i < 280
        village = phe_villages_12[i % 12] if is_core_12 else phe_other_villages[i % len(phe_other_villages)]
        block = "Sehore Rural" if (is_core_12 and i % 2 == 0) else "Ichhawar"
        lang, tmpl = phe_templates[i % len(phe_templates)]
        raw_desc = tmpl.format(village=village, scheme="NAL-JAL-SEHORE-04")
        # Inject synthetic PII on a small subset to prove redaction works
        if i % 45 == 0:
            raw_desc += " Contact 9876543210, Aadhaar 1234 5678 9012."
        red = redactor.redact(raw_desc)

        day_offset = int((i / 420) * 59)
        reg_at = now - timedelta(days=59 - day_offset, hours=(i % 18))

        if i % 9 == 0 and first_phe_id is not None:
            r_type = RepeatType.DUPLICATE_SUBMISSION
            status = GrievanceStatus.CLOSED
            near_dup = first_phe_id
            sim_score = round(0.84 + (i % 10) * 0.012, 3)
            is_rep, is_reop = True, False
        elif i % 5 == 0:
            r_type = RepeatType.REOPENED_GRIEVANCE
            status = GrievanceStatus.REOPENED
            near_dup = None
            sim_score = 0.76
            is_rep, is_reop = True, True
        elif i % 3 == 0:
            r_type = RepeatType.MULTI_CITIZEN_CLUSTER
            status = GrievanceStatus.IN_PROGRESS if i % 2 == 0 else GrievanceStatus.OPEN
            near_dup = None
            sim_score = 0.81
            is_rep, is_reop = True, False
        elif i % 4 == 0:
            r_type = RepeatType.LEGITIMATE_REPEAT
            status = GrievanceStatus.OPEN
            near_dup = None
            sim_score = 0.79
            is_rep, is_reop = True, False
        else:
            r_type = RepeatType.FIRST_TIME
            status = GrievanceStatus.RESOLVED if day_offset < 45 else GrievanceStatus.OPEN
            near_dup = None
            sim_score = 0.68
            is_rep, is_reop = False, False

        resolved_at = (
            reg_at + timedelta(days=4)
            if status in (GrievanceStatus.RESOLVED, GrievanceStatus.CLOSED)
            else None
        )
        citizen_seed = f"sehore-cit-{i % 190}"
        g = Grievance(
            complaint_code=f"MP181-2026-{seq_num:06d}",
            department_id=dept_objs["PHE"].id,
            district_id=dist_objs["SEHORE"].id,
            category_id=cat_objs[("PHE", "Drinking Water")].id,
            block_name=block,
            village_or_ward=village,
            scheme_code="NAL-JAL-SEHORE-04",
            service_type="Rural Piped Water Supply",
            language=lang,
            redacted_description=red.redacted_text,
            redacted_remarks="Pump inspection scheduled; temporary tanker deployed." if resolved_at else None,
            pii_redacted_count=red.redacted_count,
            status=status,
            is_repeat=is_rep,
            is_reopened=is_reop,
            repeat_type=r_type,
            citizen_hash=hash_citizen_identifier(citizen_seed),
            near_duplicate_of_id=near_dup,
            similarity_score=sim_score,
            cluster_id=phe_cluster.id,
            registered_at=reg_at,
            resolved_at=resolved_at,
            is_demo_data=True,
        )
        db.add(g)
        if first_phe_id is None:
            db.flush()
            first_phe_id = g.id
        seq_num += 1

    db.flush()

    # Additional representative clusters across other MP districts and departments
    secondary_specs = [
        {
            "code": "CLU-REWA-ENERGY-02",
            "title_en": "Evening Feeder Tripping & Low Voltage — Rewa Teonthar Corridor",
            "title_hi": "शाम के समय फीडर ट्रिपिंग एवं कम वोल्टेज — रीवा त्यौंथर क्षेत्र",
            "dept": "ENERGY",
            "cat": "Electricity",
            "dist": "REWA",
            "block": "Teonthar & Jawa Blocks",
            "scheme": "FEEDER-REWA-11KV-09",
            "service": "Rural Domestic Feeder",
            "count": 85,
            "localities": ["Teonthar", "Jawa", "Chakghat", "Sirmaur"],
            "days": 45,
            "emerging": True,
            "templates": [
                ("hi", "{village} में शाम 6 से रात 11 बजे तक बार-बार बिजली कटौती और कम वोल्टेज से ट्रांसफार्मर ट्रिप हो रहा है।"),
                ("en", "Repeated transformer tripping and voltage drop in {village} under {scheme} during evening peak hours."),
            ],
        },
        {
            "code": "CLU-SAGAR-FOOD-03",
            "title_en": "e-PoS Biometric Failure & Ration Non-Disbursal — Sagar Bina Block",
            "title_hi": "ई-पॉस बायोमेट्रिक विफलता एवं राशन वितरण विलंब — सागर बीना ब्लॉक",
            "dept": "FOOD",
            "cat": "Public Distribution System",
            "dist": "SAGAR",
            "block": "Bina & Khurai Blocks",
            "scheme": "FPS-SAGAR-BINA-17",
            "service": "Fair Price Shop Ration",
            "count": 64,
            "localities": ["Bina Ward-4", "Khurai", "Malthone", "Banda"],
            "days": 40,
            "emerging": True,
            "templates": [
                ("hi", "{village} राशन दुकान पर ई-पॉस मशीन में अंगूठा नहीं लग रहा और नेटवर्क फेल होने से अनाज नहीं मिला।"),
                ("en", "Biometric authentication failure on e-PoS machine at FPS in {village}; eligible families denied monthly ration."),
            ],
        },
        {
            "code": "CLU-JABALPUR-SOCIAL-04",
            "title_en": "Widow & Old-Age Pension DBT Rejection After Portal Disposal — Jabalpur",
            "title_hi": "पोर्टल निराकरण के बाद भी पेंशन डीबीटी भुगतान अटका — जबलपुर",
            "dept": "SOCIAL",
            "cat": "Pension Payments",
            "dist": "JABALPUR",
            "block": "Patan & Shahpura Blocks",
            "scheme": "SSPY-DBT-JBP-02",
            "service": "Social Security Pension DBT",
            "count": 72,
            "localities": ["Patan", "Shahpura", "Sihora", "Panagar"],
            "days": 55,
            "emerging": False,
            "templates": [
                ("hi", "मेरी वृद्धावस्था पेंशन पोर्टल पर स्वीकृत दिख रही है लेकिन 3 माह से खाते में डीबीटी राशि नहीं आई, केवाईसी अटका है।"),
                ("en", "Widow pension ticket closed on portal as approved in {village}, yet bank DBT credit rejected due to Aadhaar seeding mismatch."),
            ],
        },
        {
            "code": "CLU-UJJAIN-REVENUE-05",
            "title_en": "Delayed Undisputed Land Mutation & Khasra Sync — Ujjain Rural",
            "title_hi": "अविवादित नामांतरण एवं खसरा अद्यतन में विलंब — उज्जैन ग्रामीण",
            "dept": "REVENUE",
            "cat": "Land Records",
            "dist": "UJJAIN",
            "block": "Badnagar & Tarana Tehsils",
            "scheme": "RCMS-UJN-MUT-08",
            "service": "Land Mutation & Khasra",
            "count": 56,
            "localities": ["Badnagar", "Tarana", "Nagda", "Ghatiya"],
            "days": 60,
            "emerging": False,
            "templates": [
                ("hi", "{village} हल्का में अविवादित नामांतरण आवेदन 45 दिन से लंबित है और खसरा नकल में नाम अद्यतन नहीं हुआ।"),
                ("en", "Undisputed land mutation and khasra correction pending beyond SLA in {village}, {scheme}."),
            ],
        },
        {
            "code": "CLU-INDORE-PWD-06",
            "title_en": "Post-Monsoon Culvert Erosion & Potholes — Indore-Depalpur Link Road",
            "title_hi": "पुलिया क्षति एवं सड़क गड्ढे — इंदौर-देपालपुर संपर्क मार्ग",
            "dept": "PWD",
            "cat": "Roads",
            "dist": "INDORE",
            "block": "Depalpur & Sanwer Blocks",
            "scheme": "MDR-IND-DEP-12",
            "service": "District Road Maintenance",
            "count": 48,
            "localities": ["Depalpur", "Sanwer", "Hatod", "Gautampura"],
            "days": 50,
            "emerging": False,
            "templates": [
                ("hi", "{village} मुख्य मार्ग पर गहरे गड्ढे और पुलिया धंसने से जलभराव हो रहा है, पूर्व शिकायत के बाद भी मरम्मत अधूरी।"),
                ("en", "Severe potholes and damaged culvert causing waterlogging near {village} on {scheme}; repeat complaints unresolved."),
            ],
        },
        {
            "code": "CLU-BHOPAL-URBAN-07",
            "title_en": "Ward LED Streetlight Timer Faults & Feeder Outages — Bhopal Zone 7",
            "title_hi": "वार्ड एलईडी स्ट्रीट लाइट टाइमर खराबी — भोपाल जोन 7",
            "dept": "URBAN",
            "cat": "Streetlights",
            "dist": "BHOPAL",
            "block": "Kolar & Huzur Wards",
            "scheme": "SMART-LED-BPL-07",
            "service": "Ward Streetlight Maintenance",
            "count": 58,
            "localities": ["Kolar Ward-80", "Shahpura Ward-48", "Ayodhya Nagar", "Bairagarh"],
            "days": 45,
            "emerging": False,
            "templates": [
                ("hinglish", "{village} main road ki LED streetlight 10 din se band hai, timer box kharaab hai aur raat mein andhera rehta hai."),
                ("en", "Cluster of 22 consecutive LED streetlight poles dark in {village} under {scheme} due to faulty feeder timer switch."),
            ],
        },
        {
            "code": "CLU-GWALIOR-SAN-08",
            "title_en": "Stormwater Drain Desilting & Waste Collection Gaps — Gwalior East",
            "title_hi": "नाली सिल्ट सफाई एवं कचरा संग्रहण अंतराल — ग्वालियर पूर्व",
            "dept": "URBAN",
            "cat": "Municipal Services",
            "dist": "GWALIOR",
            "block": "Morar & Lashkar Zones",
            "scheme": "SWM-GWL-MORAR-03",
            "service": "Drainage & Solid Waste",
            "count": 46,
            "localities": ["Morar Ward-21", "Thatipur", "Lashkar", "Gole Ka Mandir"],
            "days": 38,
            "emerging": True,
            "templates": [
                ("hi", "{village} में मुख्य नाली चोक होने से गंदा पानी सड़क पर भर रहा है और कचरा गाड़ी नियमित नहीं आ रही।"),
                ("en", "Blocked stormwater drain and irregular door-to-door garbage pickup in {village} causing recurring sanitation complaints."),
            ],
        },
        {
            "code": "CLU-SATNA-PANCHAYAT-09",
            "title_en": "Rural Handpump Riser-Pipe & Panchayat Drain Repair — Satna",
            "title_hi": "ग्रामीण हैंडपंप एवं पंचायत नाली मरम्मत — सतना",
            "dept": "PANCHAYAT",
            "cat": "Municipal Services",
            "dist": "SATNA",
            "block": "Nagod & Maihar Blocks",
            "scheme": "GP-MAINTENANCE-STN-05",
            "service": "Gram Panchayat Civic Works",
            "count": 42,
            "localities": ["Nagod", "Unchehara", "Amarpatan", "Rampur Baghelan"],
            "days": 50,
            "emerging": False,
            "templates": [
                ("hi", "{village} पंचायत में हैंडपंप की पाइप टूट गई है और नाली की सफाई न होने से कीचड़ जमा है।"),
                ("en", "Broken handpump riser pipe and silted village drain reported repeatedly in {village} Gram Panchayat."),
            ],
        },
        {
            "code": "CLU-CHHINDWARA-PHE-10",
            "title_en": "Summer Borewell Yield Drop & Tanker Scheduling — Chhindwara",
            "title_hi": "बोरवेल जलस्तर गिरावट एवं टैंकर रोस्टर — छिंदवाड़ा",
            "dept": "PHE",
            "cat": "Drinking Water",
            "dist": "CHHINDWARA",
            "block": "Tamia & Parasia Blocks",
            "scheme": "PHE-CHH-TANKER-02",
            "service": "Rural Water Supply",
            "count": 39,
            "localities": ["Tamia", "Parasia", "Junnardeo", "Amarwara"],
            "days": 42,
            "emerging": False,
            "templates": [
                ("hi", "{village} में बोरवेल सूखने से पानी की किल्लत है, टैंकर रोस्टर नियमित नहीं चल रहा।"),
                ("en", "Declining borewell yield in {village}; residents report irregular emergency water tanker schedule."),
            ],
        },
    ]

    all_clusters: List[Tuple[GrievanceCluster, str, List[str], float]] = [
        (
            phe_cluster,
            "PHE",
            [t.format(village="Bilquisganj", scheme="NAL-JAL-SEHORE-04") for _, t in phe_templates],
            0.22,
        )
    ]

    for spec in secondary_specs:
        dept = dept_objs[spec["dept"]]
        dist = dist_objs[spec["dist"]]
        cat = cat_objs[(spec["dept"], spec["cat"])]
        c_count = int(spec["count"])
        rep_count = int(c_count * 0.45)

        cluster = GrievanceCluster(
            cluster_code=spec["code"],
            title_en=spec["title_en"],
            title_hi=spec["title_hi"],
            department_id=dept.id,
            district_id=dist.id,
            category_id=cat.id,
            block_summary=spec["block"],
            scheme_code=spec["scheme"],
            grievance_count=c_count,
            repeat_count=rep_count,
            unique_locality_count=len(spec["localities"]),
            time_window_days=spec["days"],
            first_seen_at=now - timedelta(days=spec["days"]),
            last_seen_at=now - timedelta(days=1),
            cohesion_score=0.79,
            grouping_explanation=(
                f"Grouped {c_count} complaints in {dist.name_en} ({spec['block']}) based on "
                f"multilingual concept similarity and shared scheme {spec['scheme']}."
            ),
            is_emerging_alert=bool(spec["emerging"]),
            model_version_id=model_v.id,
        )
        db.add(cluster)
        db.flush()

        first_id: str | None = None
        sample_texts: List[str] = []
        reopened_n = 0
        for idx in range(c_count):
            loc = spec["localities"][idx % len(spec["localities"])]
            lang, tmpl = spec["templates"][idx % len(spec["templates"])]
            text = tmpl.format(village=loc, scheme=spec["scheme"])
            red = redactor.redact(text)
            if len(sample_texts) < 6:
                sample_texts.append(red.redacted_text)
            day_off = int((idx / max(c_count, 1)) * (spec["days"] - 1))
            reg_at = now - timedelta(days=spec["days"] - day_off, hours=idx % 12)

            if idx % 11 == 0 and first_id is not None:
                r_type = RepeatType.DUPLICATE_SUBMISSION
                status = GrievanceStatus.CLOSED
                near_dup = first_id
                sim = 0.87
                is_rep, is_reop = True, False
            elif idx % 6 == 0:
                r_type = RepeatType.REOPENED_GRIEVANCE
                status = GrievanceStatus.REOPENED
                near_dup = None
                sim = 0.75
                is_rep, is_reop = True, True
                reopened_n += 1
            elif idx % 3 == 0:
                r_type = RepeatType.MULTI_CITIZEN_CLUSTER
                status = GrievanceStatus.IN_PROGRESS
                near_dup = None
                sim = 0.78
                is_rep, is_reop = True, False
            else:
                r_type = RepeatType.FIRST_TIME
                status = GrievanceStatus.RESOLVED if day_off < spec["days"] - 10 else GrievanceStatus.OPEN
                near_dup = None
                sim = 0.66
                is_rep, is_reop = False, False

            resolved_at = (
                reg_at + timedelta(days=5)
                if status in (GrievanceStatus.RESOLVED, GrievanceStatus.CLOSED)
                else None
            )
            g = Grievance(
                complaint_code=f"MP181-2026-{seq_num:06d}",
                department_id=dept.id,
                district_id=dist.id,
                category_id=cat.id,
                block_name=spec["block"].split("&")[0].strip(),
                village_or_ward=loc,
                scheme_code=spec["scheme"],
                service_type=spec["service"],
                language=lang,
                redacted_description=red.redacted_text,
                redacted_remarks="Field verification initiated by department." if resolved_at else None,
                pii_redacted_count=red.redacted_count,
                status=status,
                is_repeat=is_rep,
                is_reopened=is_reop,
                repeat_type=r_type,
                citizen_hash=hash_citizen_identifier(f"{spec['code']}-cit-{idx % 40}"),
                near_duplicate_of_id=near_dup,
                similarity_score=sim,
                cluster_id=cluster.id,
                registered_at=reg_at,
                resolved_at=resolved_at,
                is_demo_data=True,
            )
            db.add(g)
            if first_id is None:
                db.flush()
                first_id = g.id
            seq_num += 1

        all_clusters.append((cluster, spec["dept"], sample_texts, reopened_n / max(c_count, 1)))

    db.flush()

    # 7. Generate Explainable Root-Cause Hypotheses & Sample Officer Reviews + Interventions
    created_hypotheses: List[Tuple[RootCauseHypothesis, GrievanceCluster]] = []
    for c_idx, (cluster, dept_code, samples, reopen_ratio) in enumerate(all_clusters):
        dist = db.get(District, cluster.district_id)
        drafts = rc_engine.generate_for_cluster(
            department_code=dept_code,
            district_name=dist.name_en if dist else "MP District",
            block_summary=cluster.block_summary,
            scheme_code=cluster.scheme_code,
            grievance_count=cluster.grievance_count,
            repeat_count=cluster.repeat_count,
            unique_locality_count=cluster.unique_locality_count,
            time_window_days=cluster.time_window_days,
            sample_texts=samples,
            reopened_ratio=reopen_ratio,
        )

        for d_idx, draft in enumerate(drafts):
            # Vary initial workflow statuses across demonstration hypotheses
            if c_idx == 0 and d_idx == 0:
                v_status = VerificationStatus.VERIFIED_BY_OFFICER
                prov = "Verified by authorised officer"
            elif c_idx == 0 and d_idx == 1:
                v_status = VerificationStatus.PENDING_VERIFICATION
                prov = "AI-generated hypothesis"
            elif c_idx == 0 and d_idx == 2:
                v_status = VerificationStatus.AI_GENERATED
                prov = "AI-generated hypothesis"
            elif c_idx in (3, 6):
                v_status = VerificationStatus.VERIFIED_BY_OFFICER
                prov = "Verified by authorised officer"
            elif c_idx == 8:
                v_status = VerificationStatus.REJECTED_AFTER_REVIEW
                prov = "Rejected after review"
            else:
                v_status = VerificationStatus.PENDING_VERIFICATION
                prov = "AI-generated hypothesis"

            hyp = RootCauseHypothesis(
                cluster_id=cluster.id,
                hypothesis_title=draft.hypothesis_title,
                hypothesis_description=draft.hypothesis_description,
                root_cause_category=draft.root_cause_category,
                related_complaint_count=cluster.grievance_count,
                geographic_concentration=f"{dist.name_en if dist else ''} — {cluster.block_summary}",
                time_period_label=f"Last {cluster.time_window_days} days",
                confidence_score=draft.confidence_score,
                confidence_label=draft.confidence_label,
                confidence_interpretation=draft.confidence_interpretation,
                verification_status=v_status,
                suggested_verification_steps=draft.suggested_verification_steps,
                provenance_label=prov,
                is_demo_data=True,
            )
            db.add(hyp)
            db.flush()

            for ev in [*draft.supporting_evidence, *draft.contradictory_evidence, *draft.missing_evidence]:
                db.add(
                    ClusterEvidence(
                        hypothesis_id=hyp.id,
                        evidence_type=EvidenceType(ev.evidence_type),
                        summary=ev.summary,
                        metric_value=ev.metric_value,
                        source_reference=ev.source_reference,
                    )
                )

            if v_status == VerificationStatus.VERIFIED_BY_OFFICER:
                reviewer = user_objs["phe.officer"] if dept_code == "PHE" else user_objs["state.admin"]
                db.add(
                    OfficerReview(
                        hypothesis_id=hyp.id,
                        reviewer_id=reviewer.id,
                        decision=ReviewDecision.ACCEPT,
                        justification="Field inspection corroborated hypothesis; corrective work-order initiated.",
                        reviewed_at=now - timedelta(days=20),
                    )
                )
            elif v_status == VerificationStatus.REJECTED_AFTER_REVIEW:
                db.add(
                    OfficerReview(
                        hypothesis_id=hyp.id,
                        reviewer_id=user_objs["state.admin"].id,
                        decision=ReviewDecision.REJECT,
                        justification="Sub-division audit found separate road-widening contractor damage rather than routine O&M gap.",
                        reviewed_at=now - timedelta(days=12),
                    )
                )

            created_hypotheses.append((hyp, cluster))

    db.flush()

    # 8. Preventive Interventions & Before/After Impact Records
    interventions_spec = [
        (
            created_hypotheses[0][0],
            "Technical Inspection & Standby Pump Retrofit for NAL-JAL-SEHORE-04",
            "Repeated drinking-water complaints (420 over 60 days; 280 across 12 villages) linked to intake pump downtime.",
            "Conduct a technical inspection of the common pumping infrastructure, install surge/voltage protection, verify electricity availability, and restore standby pump capacity.",
            InterventionPriority.CRITICAL,
            "Joint Sub-Divisional Engineer inspection sign-off + 30-day pump runtime log audit.",
            "Reduction in comparable repeat water-supply complaints across the 12 connected villages after verified corrective action.",
            30,
            InterventionStatus.IN_PROGRESS,
            238,
            96,
            -11.4,
            "S. K. Dubey (Executive Engineer, PHE Sehore)",
            "Executive Engineer",
            14,
        ),
        (
            created_hypotheses[3][0],
            "Feeder Load Balancing & DTR Augmentation Audit — Rewa Teonthar",
            "85 recurring evening outage and low-voltage grievances along 11kV rural feeder corridor.",
            "Perform phase-load balancing on overloaded DTRs and cross-verify peak evening feeder tripping logs.",
            InterventionPriority.HIGH,
            "Substation feeder availability sheet & voltage logger reading at tail-end village.",
            "Fewer evening tripping repeat complaints over a 30-day monitoring window.",
            30,
            InterventionStatus.ACCEPTED,
            38,
            None,
            None,
            "A. Verma (Assistant Engineer, DISCOM Rewa)",
            "Assistant Engineer",
            21,
        ),
        (
            created_hypotheses[5][0],
            "Block e-KYC & NPCI DBT Seeding Camp — Jabalpur Patan/Shahpura",
            "High pension ticket reopening rate despite portal approval due to DBT bank seeding rejections.",
            "Conduct joint block-level bank e-KYC & NPCI Aadhaar mapper camp and mandate bank-credit check prior to ticket closure.",
            InterventionPriority.HIGH,
            "Reconciled PFMS DBT success batch list against reopened grievance IDs.",
            "Sustained drop in reopened pension grievances following verified DBT clearance.",
            45,
            InterventionStatus.COMPLETED,
            42,
            11,
            -8.2,
            "R. Patel (District Social Justice Officer, Jabalpur)",
            "District Officer",
            40,
        ),
        (
            created_hypotheses[8][0],
            "Smart LED Feeder Timer Replacement — Bhopal Zone 7",
            "58 streetlight complaints concentrated across 4 wards due to synchronised feeder timer switch failure.",
            "Replace faulty astronomical timer switches across Zone 7 feeders and institute weekly dusk patrol checklist.",
            InterventionPriority.MEDIUM,
            "Ward Engineer dusk-inspection checklist & feeder log verification.",
            "Reduction in multi-pole dark-stretch repeat complaints over 30 days.",
            30,
            InterventionStatus.COMPLETED,
            26,
            6,
            -6.5,
            "M. Khan (Zonal Electrical Officer, BMC)",
            "Zonal Officer",
            35,
        ),
        (
            created_hypotheses[4][0],
            "e-PoS Connectivity Fallback & FPS Delivery Audit — Sagar Bina",
            "64 PDS grievances citing e-PoS biometric timeout during peak distribution window.",
            "Verify cellular/offline sync firmware on flagged e-PoS units and audit monthly grain arrival dates.",
            InterventionPriority.HIGH,
            "AePDS transaction success ratio report >95% across flagged FPS shops.",
            "Lower repeat non-disbursal grievances during the next two monthly ration cycles.",
            30,
            InterventionStatus.RECOMMENDED,
            29,
            None,
            None,
            None,
            None,
            0,
        ),
    ]

    for (
        hyp,
        title,
        prob,
        action,
        prio,
        verif,
        outcome,
        mon_days,
        st,
        base_rep,
        post_rep,
        ctrl_pct,
        assignee,
        assignee_role,
        days_ago,
    ) in interventions_spec:
        started_at = now - timedelta(days=days_ago) if st in (InterventionStatus.IN_PROGRESS, InterventionStatus.COMPLETED) else None
        completed_at = now - timedelta(days=4) if st == InterventionStatus.COMPLETED else None
        intv = Intervention(
            hypothesis_id=hyp.id,
            department_id=hyp.cluster.department_id,
            district_id=hyp.cluster.district_id,
            title=title,
            problem_summary=prob,
            recommended_action=action,
            priority=prio,
            verification_process=verif,
            expected_outcome=outcome,
            monitoring_period_days=mon_days,
            status=st,
            baseline_repeat_count=base_rep,
            post_repeat_count=post_rep,
            control_baseline_change_pct=ctrl_pct,
            created_at=now - timedelta(days=max(days_ago + 3, 5)),
            started_at=started_at,
            completed_at=completed_at,
        )
        db.add(intv)
        db.flush()

        if assignee and assignee_role:
            db.add(
                InterventionAssignment(
                    intervention_id=intv.id,
                    assigned_to_name=assignee,
                    assigned_to_role=assignee_role,
                    assigned_by_id=user_objs["state.admin"].id,
                    due_date=now + timedelta(days=15),
                )
            )
            db.add(
                InterventionUpdate(
                    intervention_id=intv.id,
                    updated_by_id=user_objs["state.admin"].id,
                    status=st,
                    notes=f"Intervention status recorded as {st.value}. Monitoring window: {mon_days} days.",
                    evidence_reference="DEMO-INSPECTION-LOG-01",
                )
            )

    # 9. Initial Audit Log entries
    db.add_all(
        [
            AuditLog(
                actor_id=user_objs["state.admin"].id,
                actor_username="state.admin",
                actor_role=RoleName.STATE_ADMIN.value,
                action="DEMO_DATASET_SEEDED",
                entity_type="system",
                entity_id="jan-drishti-demo",
                details_json={"records_seeded": seq_num - 1, "clusters": len(all_clusters), "demo_mode": True},
                created_at=now - timedelta(days=20),
            ),
            AuditLog(
                actor_id=user_objs["phe.officer"].id,
                actor_username="phe.officer",
                actor_role=RoleName.DEPARTMENT_OFFICER.value,
                action="HYPOTHESIS_REVIEW_ACCEPT",
                entity_type="root_cause_hypothesis",
                entity_id=created_hypotheses[0][0].id,
                details_json={"cluster": "CLU-SEHORE-PHE-01", "status": "verified_by_officer"},
                created_at=now - timedelta(days=20),
            ),
        ]
    )

    db.commit()
