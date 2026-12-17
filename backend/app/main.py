import json
import os
import re
from pathlib import Path
from urllib.parse import urlparse

from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import func

from .database import Base, engine, get_db, SessionLocal
from .models import User, Scheme, SavedScheme
from .schemas import RegisterIn, LoginIn, SearchIn, SchemeIn
from .security import (
    hash_password,
    verify_password,
    create_token,
    current_user,
    admin_user
)


# ==================================================
# DATABASE AND APPLICATION SETUP
# ==================================================

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="GovScheme AI API",
    version="2.3.0",
    description="Database-backed government scheme discovery"
)


# ==================================================
# CORS
# ==================================================

_default_origins = (
    "http://localhost:5173,"
    "http://127.0.0.1:5173,"
    "http://localhost:5174,"
    "http://127.0.0.1:5174"
)

_origins = os.getenv(
    "CORS_ORIGINS",
    _default_origins
).split(",")

allowed_origins = list(dict.fromkeys(
    origin.strip().rstrip("/")
    for origin in _origins
    if origin.strip()
))

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


# ==================================================
# STATES
# ==================================================

STATES = [
    "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar",
    "Chhattisgarh", "Goa", "Gujarat", "Haryana",
    "Himachal Pradesh", "Jharkhand", "Karnataka", "Kerala",
    "Madhya Pradesh", "Maharashtra", "Manipur", "Meghalaya",
    "Mizoram", "Nagaland", "Odisha", "Punjab", "Rajasthan",
    "Sikkim", "Tamil Nadu", "Telangana", "Tripura",
    "Uttar Pradesh", "Uttarakhand", "West Bengal",
    "Andaman and Nicobar Islands", "Chandigarh",
    "Dadra and Nagar Haveli and Daman and Diu",
    "Delhi", "Jammu and Kashmir", "Ladakh",
    "Lakshadweep", "Puducherry"
]

STATE_ALIASES = {s.lower(): s for s in STATES}

STATE_ALIASES.update({
    "nct of delhi": "Delhi",
    "orissa": "Odisha",
    "pondicherry": "Puducherry",
    "jammu & kashmir": "Jammu and Kashmir",
    "andaman & nicobar islands": "Andaman and Nicobar Islands"
})


def normalize_state(value):
    if not value:
        return None

    return STATE_ALIASES.get(value.strip().lower())


# ==================================================
# DATABASE SEEDING
# ==================================================

def seed():
    db = SessionLocal()

    try:
        if db.query(Scheme).count() == 0:

            data_path = (
                Path(__file__).parent.parent
                / "data"
                / "schemes.json"
            )

            if data_path.exists():
                data = json.loads(data_path.read_text())

                for item in data:
                    db.add(Scheme(**item))

                db.commit()

        admin_email = os.getenv(
            "ADMIN_EMAIL", ""
        ).strip().lower()

        admin_password = os.getenv(
            "ADMIN_PASSWORD", ""
        )

        if (
            admin_email
            and admin_password
            and not db.query(User).filter_by(
                email=admin_email
            ).first()
        ):
            admin = User(
                name="GovScheme Administrator",
                email=admin_email,
                password_hash=hash_password(admin_password),
                role="admin"
            )

            db.add(admin)
            db.commit()

    finally:
        db.close()


seed()


# ==================================================
# SCHEME RESPONSE
# ==================================================

def scheme_out(s):
    return {
        key: getattr(s, key)
        for key in [
            "id", "slug", "name", "ministry",
            "category", "jurisdiction", "states",
            "summary", "benefits", "eligibility",
            "documents", "application_steps",
            "official_url", "source_name",
            "source_checked", "active"
        ]
    }


# ==================================================
# SEARCH FUNCTIONS
# ==================================================

def tokenize(value):
    return set(
        re.findall(r"[a-z0-9]+", (value or "").lower())
    )


def expand_search_tokens(query):

    tokens = tokenize(query)
    expanded = set(tokens)

    synonyms = {
        "pm": ["pradhan", "mantri"],
        "kisan": ["farmer", "farmers"],
        "farmer": ["kisan", "farmers"],
        "farmers": ["kisan", "farmer"],
        "scholarship": ["education", "student"],
        "scholarships": ["education", "student"],
        "student": ["scholarship", "education"],
        "students": ["scholarship", "education"],
        "medical": ["health", "healthcare"],
        "healthcare": ["health", "medical"],
        "house": ["housing", "home"],
        "home": ["housing", "house"],
        "business": ["entrepreneurship", "enterprise"],
        "loan": ["credit", "finance"],
        "loans": ["credit", "finance"],
        "pension": ["retirement", "financial"]
    }

    for token in tokens:
        expanded.update(synonyms.get(token, []))

    return expanded


def score_scheme(s, query):

    search_tokens = expand_search_tokens(query)

    searchable_text = " ".join([
        s.name or "",
        s.ministry or "",
        s.category or "",
        s.jurisdiction or "",
        s.summary or "",
        s.benefits or "",
        " ".join(s.eligibility or []),
        " ".join(s.documents or []),
        " ".join(s.application_steps or [])
    ])

    document_tokens = tokenize(searchable_text)

    if not search_tokens:
        return 0.0

    matched = search_tokens.intersection(document_tokens)

    score = len(matched) / max(len(search_tokens), 1)

    name_matches = search_tokens.intersection(
        tokenize(s.name or "")
    )

    score += len(name_matches) * 0.15

    if query.lower().strip() in searchable_text.lower():
        score += 0.5

    return round(score, 4)


def validate_official_url(value):

    parsed = urlparse(value)

    if parsed.scheme != "https" or not parsed.netloc:
        raise HTTPException(
            422,
            "Official URL must be a valid HTTPS URL"
        )

    return value


# ==================================================
# CATEGORY NORMALISATION
# ==================================================

CATEGORY_GROUPS = {

    "agriculture": {
        "agriculture", "agricultural", "farmer", "farmers",
        "farming", "crop", "crops", "kisan", "horticulture",
        "cultivation", "livestock", "fishermen", "fishing",
        "dairy", "animal", "cattle", "goat", "buffaloes",
        "plantation", "harvesting", "fodder"
    },

    "education": {
        "education", "educational", "educaction", "academic",
        "scholarship", "scholarships", "student", "students",
        "school", "college", "colleges", "tuition",
        "fellowship", "freeship", "coaching", "hostel",
        "merit", "exam", "degree", "diploma",
        "postgraduate", "laptop", "tablet"
    },

    "health": {
        "health", "medical", "hospital", "hospitalization",
        "healthcare", "cancer", "insurance", "cashless",
        "aids", "arogya", "bedridden", "disability",
        "disabled", "disablement", "assistive", "eyes",
        "hearing"
    },

    "housing": {
        "housing", "home", "awas", "accommodation",
        "shelter", "house", "construction", "rent",
        "flats", "thatched"
    },

    "business": {
        "business", "buisness", "entrepreneurship",
        "entrepreneur", "entrepreneureship", "enterprise",
        "startup", "msme", "industry", "commercial",
        "company", "exporter", "market", "sales", "shop"
    },

    "livelihood": {
        "livelihood", "employment", "unemployed",
        "unemployment", "labour", "worker", "workers",
        "skill", "skills", "training", "artisan",
        "artisans", "craftsman", "craft", "internship",
        "driver"
    },

    "banking": {
        "bank", "banking", "loan", "credit", "financial",
        "banking & financial services", "capital",
        "interest", "bankable", "bima", "dbt",
        "cash", "refund", "subsidy"
    },

    "women": {
        "women", "woman", "girl", "girls", "child",
        "children", "maternity", "widow", "marriage",
        "mahila", "anganwadi", "daughter", "bride"
    },

    "social welfare": {
        "pension", "welfare", "aged", "old", "senior",
        "widow", "disabled", "divyang", "assistance",
        "backward", "tribal", "bpl", "obc",
        "destitute", "orphan", "divorced", "relief",
        "deprived"
    }
}


CATEGORY_ALIASES = {
    "agriculture": "agriculture",
    "education": "education",
    "health": "health",
    "housing": "housing",
    "business": "business",
    "business & entrepreneurship": "business",
    "livelihood": "livelihood",
    "skills & employment": "livelihood",
    "banking": "banking",
    "banking & loans": "banking",
    "banking & financial services": "banking",
    "women": "women",
    "women & child": "women",
    "social welfare": "social welfare"
}


def category_matches(scheme_category, group_key):

    value = (scheme_category or "").strip().lower()

    return value in CATEGORY_GROUPS.get(
        group_key, {group_key}
    )


# ==================================================
# HEALTH CHECK
# ==================================================

@app.get("/api/health")
def health(db: Session = Depends(get_db)):

    return {
        "status": "ok",
        "database": "connected",
        "scheme_records": db.query(Scheme).filter(
            Scheme.active.is_(True)
        ).count(),
        "database_engine": engine.dialect.name,
        "catalogue": (
            "Imported records are database-backed. "
            "Verify provenance and freshness against official sources."
        )
    }


# ==================================================
# USER REGISTRATION
# ==================================================

@app.post("/api/auth/register")
def register(
    payload: RegisterIn,
    db: Session = Depends(get_db)
):

    email = str(payload.email).strip().lower()

    existing = db.query(User).filter(
        func.lower(User.email) == email
    ).first()

    if existing:
        raise HTTPException(409, "Email already registered")

    user = User(
        name=payload.name.strip(),
        email=email,
        password_hash=hash_password(payload.password),
        role="citizen"
    )

    db.add(user)

    try:
        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(
            409,
            "Could not create account. The email may already be registered."
        )

    db.refresh(user)

    return {
        "access_token": create_token(user),
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "role": user.role
        }
    }


# ==================================================
# USER LOGIN
# ==================================================

@app.post("/api/auth/login")
def login(
    payload: LoginIn,
    db: Session = Depends(get_db)
):

    user = db.query(User).filter(
        func.lower(User.email) ==
        str(payload.email).strip().lower()
    ).first()

    if not user or not verify_password(
        payload.password,
        user.password_hash
    ):
        raise HTTPException(401, "Incorrect email or password")

    return {
        "access_token": create_token(user),
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "role": user.role
        }
    }


# ==================================================
# CURRENT USER
# ==================================================

@app.get("/api/auth/me")
def me(user: User = Depends(current_user)):

    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "role": user.role
    }


# ==================================================
# MAIN SCHEME SEARCH API
# ==================================================

@app.get("/api/schemes")
def list_schemes(
    q: str = "",
    category: str | None = None,
    state: str | None = None,
    jurisdiction: str | None = None,
    limit: int = Query(24, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db)
):

    rows = db.query(Scheme).filter(
        Scheme.active.is_(True)
    ).all()

    # Category filtering
    if category and category.strip():

        selected = category.strip().lower()

        group_key = CATEGORY_ALIASES.get(selected)

        if group_key:
            rows = [
                s for s in rows
                if category_matches(s.category, group_key)
            ]
        else:
            rows = [
                s for s in rows
                if (s.category or "").strip().lower() == selected
            ]

    # Jurisdiction filtering
    if jurisdiction and jurisdiction.strip():

        needle = jurisdiction.strip().lower()

        rows = [
            s for s in rows
            if needle in (s.jurisdiction or "").lower()
        ]

    # State filtering
    if state and state.strip():

        normalized = normalize_state(state)

        if not normalized:
            raise HTTPException(
                422,
                f"Unrecognised state/UT. Use one of: {', '.join(STATES)}"
            )

        rows = [
            s for s in rows
            if (
                "central" in (s.jurisdiction or "").lower()
                or normalized in (s.states or [])
            )
        ]

    # Keyword search
    search_text = q.strip().lower()

    if search_text:

        search_tokens = expand_search_tokens(search_text)

        matches = []

        for scheme in rows:

            searchable_text = " ".join([
                scheme.name or "",
                scheme.ministry or "",
                scheme.category or "",
                scheme.jurisdiction or "",
                scheme.summary or "",
                scheme.benefits or "",
                " ".join(scheme.eligibility or []),
                " ".join(scheme.documents or []),
                " ".join(scheme.application_steps or [])
            ]).lower()

            document_tokens = tokenize(searchable_text)

            matched_tokens = search_tokens.intersection(
                document_tokens
            )

            exact_phrase = search_text in searchable_text

            if len(search_tokens) == 1:
                token = next(iter(search_tokens))
                partial_match = token in searchable_text
            else:
                required = max(
                    1,
                    (len(search_tokens) + 1) // 2
                )
                partial_match = len(matched_tokens) >= required

            if exact_phrase or partial_match:
                matches.append(scheme)

        rows = matches

        rows.sort(
            key=lambda s: (
                score_scheme(s, search_text),
                (s.name or "").lower()
            ),
            reverse=True
        )

    else:

        rows.sort(
            key=lambda s: (s.name or "").lower()
        )

    total = len(rows)

    page = rows[offset:offset + limit]

    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "has_more": offset + len(page) < total,
        "items": [
            scheme_out(s)
            for s in page
        ]
    }


# ==================================================
# INDIVIDUAL SCHEME DETAILS
# ==================================================

@app.get("/api/schemes/{slug}")
def scheme_detail(
    slug: str,
    db: Session = Depends(get_db)
):

    scheme = db.query(Scheme).filter_by(
        slug=slug,
        active=True
    ).first()

    if not scheme:
        raise HTTPException(404, "Scheme not found")

    return scheme_out(scheme)


# ==================================================
# METADATA AND CATEGORY COUNTS
# ==================================================

@app.get("/api/meta")
def meta(db: Session = Depends(get_db)):

    categories = [
        item[0]
        for item in db.query(Scheme.category)
        .filter(Scheme.active.is_(True))
        .distinct()
        .order_by(Scheme.category)
        .all()
        if item[0]
    ]

    jurisdictions = [
        item[0]
        for item in db.query(Scheme.jurisdiction)
        .filter(Scheme.active.is_(True))
        .distinct()
        .order_by(Scheme.jurisdiction)
        .all()
        if item[0]
    ]

    active_rows = db.query(Scheme).filter(
        Scheme.active.is_(True)
    ).all()

    category_counts = {}

    display_categories = [
        ("Agriculture", "agriculture"),
        ("Education", "education"),
        ("Health", "health"),
        ("Housing", "housing"),
        ("Business", "business"),
        ("Livelihood", "livelihood"),
        ("Banking & Loans", "banking"),
        ("Women & Child", "women"),
        ("Social Welfare", "social welfare")
    ]

    for display_name, group_key in display_categories:

        category_counts[display_name] = sum(
            1 for s in active_rows
            if category_matches(s.category, group_key)
        )

    return {
        "categories": categories,
        "category_counts": category_counts,
        "jurisdictions": jurisdictions,
        "states": STATES,
        "count": len(active_rows)
    }


# ==================================================
# ELIGIBILITY RULE EVALUATION
# ==================================================

def evaluate_condition(text, profile):

    text_lower = (text or "").lower()

    checks = []

    age = profile.age
    income = profile.annual_income

    state = (
        normalize_state(profile.state)
        if profile.state else None
    )

    match = re.search(
        r"age\s*(?:between|from)\s*(\d{1,3})\s*(?:to|and|-)\s*(\d{1,3})",
        text_lower
    )

    if match:

        lower, upper = map(int, match.groups())

        checks.append((
            "age",
            None if age is None else lower <= age <= upper,
            f"Age must be between {lower} and {upper}."
        ))

    else:

        match = (
            re.search(
                r"(?:minimum|min\.? age|at least)\s*(\d{1,3})\s*years?",
                text_lower
            )
            or re.search(
                r"age\s*(?:>=|above|over|at least)\s*(\d{1,3})",
                text_lower
            )
        )

        if match:

            number = int(match.group(1))

            checks.append((
                "age",
                None if age is None else age >= number,
                f"Age must be at least {number}."
            ))

        match = (
            re.search(
                r"(?:maximum|max\.? age|not more than|below)\s*(\d{1,3})\s*years?",
                text_lower
            )
            or re.search(
                r"age\s*(?:<=|below|under|less than)\s*(\d{1,3})",
                text_lower
            )
        )

        if match:

            number = int(match.group(1))

            checks.append((
                "age",
                None if age is None else age <= number,
                f"Age must not exceed {number}."
            ))

    match = re.search(
        r"(?:annual|yearly|household)?\s*income\s*"
        r"(?:below|less than|not exceed|up to|maximum of)\s*"
        r"(?:rs\.?|₹)?\s*([\d,.]+)\s*"
        r"(lakh|lakhs|l|crore|crores)?",
        text_lower
    )

    if match:

        number = float(
            match.group(1).replace(",", "")
        )

        unit = match.group(2) or ""

        if unit.startswith("crore"):
            number *= 10000000

        elif unit.startswith("l"):
            number *= 100000

        checks.append((
            "annual_income",
            None if income is None else income <= number,
            f"Annual income must be at most ₹{number:,.0f}."
        ))

    for state_name in STATES:

        if (
            state_name.lower() in text_lower
            and any(
                word in text_lower
                for word in [
                    "resident",
                    "residing",
                    "domicile",
                    "state of",
                    "from"
                ]
            )
        ):

            checks.append((
                "state",
                None if state is None else state == state_name,
                f"Applicant must be associated with {state_name}."
            ))

            break

    if not checks:

        return {
            "condition": text,
            "status": "unknown",
            "reason": (
                "No safely machine-readable rule found; "
                "verify the full official guideline."
            )
        }

    statuses = [
        value for _, value, _ in checks
    ]

    if all(value is True for value in statuses):
        status = "satisfied"

    elif any(value is False for value in statuses):
        status = "not_satisfied"

    else:
        status = "unknown"

    return {
        "condition": text,
        "status": status,
        "reason": "; ".join(
            message for _, _, message in checks
        ),
        "evaluated_fields": [
            key for key, _, _ in checks
        ]
    }


# ==================================================
# ELIGIBILITY CHECK API
# ==================================================

@app.post("/api/eligibility/check")
def eligibility(
    payload: SearchIn,
    db: Session = Depends(get_db)
):

    rows = db.query(Scheme).filter(
        Scheme.active.is_(True)
    ).all()

    if payload.category:

        selected = payload.category.strip().lower()

        group_key = CATEGORY_ALIASES.get(selected)

        if group_key:
            rows = [
                s for s in rows
                if category_matches(s.category, group_key)
            ]
        else:
            rows = [
                s for s in rows
                if (s.category or "").lower() == selected
            ]

    if payload.state:

        normalized = normalize_state(payload.state)

        if not normalized:
            raise HTTPException(
                422,
                "Unrecognised state/UT"
            )

        rows = [
            s for s in rows
            if (
                "central" in (s.jurisdiction or "").lower()
                or normalized in (s.states or [])
            )
        ]

    results = []

    for scheme in rows:

        conditions = [
            evaluate_condition(rule, payload.profile)
            for rule in (scheme.eligibility or [])
        ]

        statuses = [
            condition["status"]
            for condition in conditions
        ]

        if "not_satisfied" in statuses:
            overall = "not_satisfied"

        elif statuses and all(
            status == "satisfied"
            for status in statuses
        ):
            overall = "satisfied"

        else:
            overall = "unknown"

        results.append({
            "scheme": scheme_out(scheme),
            "relevance_score": score_scheme(
                scheme,
                payload.query
            ),
            "eligibility_status": overall,
            "conditions": conditions,
            "notice": (
                "Automated screening only. Unknown means "
                "the rule could not be safely interpreted "
                "or profile information is missing. "
                "This is not an official eligibility decision."
            )
        })

    results.sort(
        key=lambda item: (
            item["eligibility_status"] == "satisfied",
            item["relevance_score"]
        ),
        reverse=True
    )

    return {
        "results": results[:payload.limit],
        "method": (
            "Conservative explicit-rule extraction, "
            "tri-state evaluation and lexical relevance ranking."
        ),
        "note": (
            "Only simple explicit age, income and state rules "
            "are evaluated. All other conditions remain unknown "
            "and must be checked against current official guidelines."
        )
    }


# ==================================================
# SAVE A SCHEME
# ==================================================

@app.post("/api/saved/{scheme_id}")
def save_scheme(
    scheme_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user)
):

    scheme = db.query(Scheme).filter_by(
        id=scheme_id,
        active=True
    ).first()

    if not scheme:
        raise HTTPException(
            404,
            "Active scheme not found"
        )

    existing = db.query(SavedScheme).filter_by(
        user_id=user.id,
        scheme_id=scheme_id
    ).first()

    if not existing:

        db.add(
            SavedScheme(
                user_id=user.id,
                scheme_id=scheme_id
            )
        )

        db.commit()

    return {"saved": True}


# ==================================================
# REMOVE SAVED SCHEME
# ==================================================

@app.delete("/api/saved/{scheme_id}")
def unsave_scheme(
    scheme_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user)
):

    row = db.query(SavedScheme).filter_by(
        user_id=user.id,
        scheme_id=scheme_id
    ).first()

    if row:
        db.delete(row)
        db.commit()

    return {"saved": False}


# ==================================================
# LIST SAVED SCHEMES
# ==================================================

@app.get("/api/saved")
def saved(
    db: Session = Depends(get_db),
    user: User = Depends(current_user)
):

    rows = db.query(SavedScheme).filter_by(
        user_id=user.id
    ).all()

    items = []

    for row in rows:

        scheme = db.get(
            Scheme,
            row.scheme_id
        )

        if scheme and scheme.active:
            items.append(scheme_out(scheme))

    return {"items": items}


# ==================================================
# ADMIN: CREATE SCHEME
# ==================================================

@app.post("/api/admin/schemes")
def create_scheme(
    payload: SchemeIn,
    db: Session = Depends(get_db),
    user: User = Depends(admin_user)
):

    slug = re.sub(
        r"[^a-z0-9]+",
        "-",
        payload.name.lower()
    ).strip("-")[:175]

    existing = db.query(Scheme).filter_by(
        slug=slug
    ).first()

    if existing:
        raise HTTPException(
            409,
            "Scheme already exists"
        )

    data = payload.model_dump()

    data["official_url"] = validate_official_url(
        data["official_url"]
    )

    scheme = Scheme(
        slug=slug,
        **data
    )

    db.add(scheme)
    db.commit()
    db.refresh(scheme)

    return scheme_out(scheme)


# ==================================================
# ADMIN: ENABLE OR DISABLE SCHEME
# ==================================================

@app.patch("/api/admin/schemes/{scheme_id}/active")
def toggle_scheme(
    scheme_id: int,
    active: bool = Query(...),
    db: Session = Depends(get_db),
    user: User = Depends(admin_user)
):

    scheme = db.get(Scheme, scheme_id)

    if not scheme:
        raise HTTPException(
            404,
            "Scheme not found"
        )

    scheme.active = active
    db.commit()

    return {
        "id": scheme.id,
        "active": scheme.active
    }


# ==================================================
# MYSCHEME INTEGRATION STATUS
# ==================================================

@app.get("/api/integrations/myscheme/status")
def myscheme_status():

    configured = bool(
        os.getenv("MYSCHEME_API_BASE")
        and os.getenv("MYSCHEME_API_KEY")
    )

    return {
        "configured": configured,
        "provider": "myScheme via API Setu",
        "message": (
            "Requires API Setu registration and authorised "
            "credentials. Automated scraping is not used."
        )
    }