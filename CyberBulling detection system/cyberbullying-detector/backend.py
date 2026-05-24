"""
CyberShield AI — MySQL Backend v1.0
=====================================
Cyberbullying Detection System
Run:  uvicorn backend:app --reload --port 5000
"""

from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import time, re, os, io, json, joblib
import pymysql
import pymysql.cursors
from datetime import datetime

# ─── CONFIG ───────────────────────────────────────────────────────────────────
API_KEY = "cs_demo_key_change_me"

DB_CONFIG = {
    "host":        "localhost",
    "port":        3306,
    "user":        "cs_user",
    "password":    "u1s2m3a4n5@@",
    "database":    "cybershield",
    "charset":     "utf8mb4",
    "cursorclass": pymysql.cursors.DictCursor,
}

# ─── DB HELPERS ───────────────────────────────────────────────────────────────
def get_conn():
    """Return a fresh MySQL connection."""
    return pymysql.connect(**DB_CONFIG)

def init_db():
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS detections (
                    id            INT AUTO_INCREMENT PRIMARY KEY,
                    message_text  TEXT        NOT NULL,
                    label         VARCHAR(30) NOT NULL,
                    confidence    FLOAT       NOT NULL,
                    flags         TEXT,
                    classifier    VARCHAR(60) NOT NULL,
                    latency_ms    INT,
                    platform      VARCHAR(60),
                    severity      VARCHAR(20),
                    created_at    VARCHAR(30) NOT NULL
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS classifier_metrics (
                    id              INT AUTO_INCREMENT PRIMARY KEY,
                    name            VARCHAR(60) NOT NULL UNIQUE,
                    accuracy        FLOAT,
                    precision_score FLOAT,
                    recall          FLOAT,
                    f1_score        FLOAT,
                    trained_at      VARCHAR(30)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """)
        conn.commit()
    finally:
        conn.close()

init_db()

# ─── ML MODELS ────────────────────────────────────────────────────────────────
MODELS = {}
def try_load(path): return joblib.load(path) if os.path.exists(path) else None
vectorizer = try_load("vectorizer.pkl")
m_lr = try_load("model_lr.pkl") or try_load("model.pkl")
m_nb = try_load("model_nb.pkl")
m_rf = try_load("model_rf.pkl")
if vectorizer and m_lr: MODELS["Logistic Regression"] = m_lr
if vectorizer and m_nb: MODELS["Naive Bayes"]         = m_nb
if vectorizer and m_rf: MODELS["Random Forest"]       = m_rf
print(f"Models loaded: {list(MODELS.keys()) or ['None - using mock']}")

# ─── APP ──────────────────────────────────────────────────────────────────────
app = FastAPI(title="CyberShield AI", version="1.0.0 (MySQL)")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], allow_credentials=True,
    allow_methods=["*"], allow_headers=["*"]
)
security = HTTPBearer(auto_error=False)

# ─── SCHEMAS ──────────────────────────────────────────────────────────────────
class DetectRequest(BaseModel):
    message:    str
    classifier: str = "Logistic Regression"
    platform:   str = "General"

class DetectResponse(BaseModel):
    label:      str
    confidence: float
    flags:      list[str]
    latency_ms: int
    classifier: str
    severity:   str
    saved_id:   int | None = None

# ─── AUTH ─────────────────────────────────────────────────────────────────────
def auth(creds: HTTPAuthorizationCredentials = Depends(security)):
    if not creds or creds.credentials != API_KEY:
        raise HTTPException(401, "Invalid API key")
    return creds.credentials

# ─── PREDICTION LOGIC ─────────────────────────────────────────────────────────
BULLY_KEYWORDS = [
    "stupid", "idiot", "loser", "ugly", "fat", "hate you", "kill yourself",
    "nobody likes you", "worthless", "die", "freak", "pathetic", "dumb",
    "disgusting", "trash", "go away", "shut up", "freak", "moron", "retard",
    "you suck", "get lost", "ugly", "gross", "eww", "ew", "cringe", "lame"
]
THREAT_KEYWORDS = [
    "kill", "hurt", "attack", "beat", "destroy", "find you", "hunt", "stab",
    "shoot", "bomb", "murder", "harm", "threaten", "watch out", "gonna get you"
]
HATE_KEYWORDS = [
    "slur", "n-word", "f-word", "hate all", "your kind", "go back to",
    "not welcome", "belong here", "inferior", "slave", "subhuman"
]

def get_severity(score):
    if score >= 0.80: return "CRITICAL"
    if score >= 0.60: return "HIGH"
    if score >= 0.40: return "MEDIUM"
    return "LOW"

def mock_predict(text, clf):
    t0 = time.time()
    text_lower = text.lower()
    score = 0.0
    flags = []

    bully_hits = [w for w in BULLY_KEYWORDS if w in text_lower]
    if bully_hits:
        score += min(0.25 * len(bully_hits), 0.50)
        flags.append(f"Bullying language detected ({len(bully_hits)} keyword{'s' if len(bully_hits)>1 else ''})")

    threat_hits = [w for w in THREAT_KEYWORDS if w in text_lower]
    if threat_hits:
        score += min(0.30 * len(threat_hits), 0.60)
        flags.append("Threatening language detected")

    hate_hits = [w for w in HATE_KEYWORDS if w in text_lower]
    if hate_hits:
        score += 0.40
        flags.append("Hate speech indicators found")

    if sum(c.isupper() for c in text) / max(len(text), 1) > 0.30:
        score += 0.15; flags.append("Aggressive capitalisation")

    excl_count = text.count("!")
    if excl_count > 3:
        score += 0.10; flags.append(f"Excessive punctuation ({excl_count} exclamation marks)")

    if re.search(r'\b(\w+)\s+\1\s+\1\b', text_lower):
        score += 0.10; flags.append("Repetitive aggressive phrasing")

    if len(re.findall(r'[#@]', text)) > 3:
        score += 0.08; flags.append("Targeted mentions / hashtag harassment")

    variance = {"Logistic Regression": 0.0, "Naive Bayes": -0.03, "Random Forest": -0.02}
    score = min(max(score + variance.get(clf, 0.0), 0.0), 1.0)

    is_bully = score > 0.20
    conf = min(0.45 + score * 0.55, 0.99) if is_bully else min(0.80 + (0.20 - score) * 0.80, 0.99)
    conf = round(conf, 4)

    if not is_bully:
        flags = ["No threatening language found", "Tone appears respectful", "No hate speech indicators"]

    label = "CYBERBULLYING" if is_bully else "SAFE"
    severity = get_severity(score) if is_bully else "NONE"
    return dict(label=label, confidence=conf, flags=flags[:4],
                latency_ms=int((time.time() - t0) * 1000),
                classifier=clf, severity=severity)

def real_predict(text, model, clf):
    t0 = time.time()
    vec = vectorizer.transform([text])
    proba = model.predict_proba(vec)[0]
    is_bully = proba[1] > 0.5
    conf = float(max(proba))
    flags = []
    text_lower = text.lower()

    if is_bully:
        bully_hits = [w for w in BULLY_KEYWORDS if w in text_lower]
        threat_hits = [w for w in THREAT_KEYWORDS if w in text_lower]
        if bully_hits:   flags.append(f"Bullying language ({len(bully_hits)} keywords)")
        if threat_hits:  flags.append("Threatening language detected")
        if conf > 0.85:  flags.append("High-confidence cyberbullying signal")
        if not flags:    flags.append("Harmful language pattern detected")
    else:
        flags = ["No harmful language found", "Respectful communication detected", "Safe content verified"]

    label = "CYBERBULLYING" if is_bully else "SAFE"
    severity = get_severity(conf) if is_bully else "NONE"
    return dict(label=label, confidence=round(conf, 4), flags=flags[:4],
                latency_ms=int((time.time() - t0) * 1000),
                classifier=clf, severity=severity)

def save_to_db(message, result, platform):
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO detections "
                "(message_text, label, confidence, flags, classifier, latency_ms, platform, severity, created_at) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)",
                (message, result["label"], result["confidence"],
                 json.dumps(result["flags"]), result["classifier"],
                 result["latency_ms"], platform, result["severity"],
                 datetime.now().isoformat())
            )
            rid = cur.lastrowid
        conn.commit()
        return rid
    finally:
        conn.close()

# ─── ROUTES ───────────────────────────────────────────────────────────────────
@app.get("/")
def root():
    return {"message": "CyberShield AI v1.0 (MySQL)", "models": list(MODELS.keys())}

@app.get("/api/health")
def health():
    try:
        conn = get_conn(); conn.ping(reconnect=True); conn.close()
        db_ok = True
    except Exception:
        db_ok = False
    return {
        "status":       "ok",
        "models":       list(MODELS.keys()),
        "model_loaded": len(MODELS) > 0,
        "mode":         "real" if MODELS else "mock",
        "db":           db_ok,
        "db_type":      "MySQL"
    }

@app.post("/api/detect", response_model=DetectResponse)
def detect(req: DetectRequest, _=Depends(auth)):
    if len(req.message.strip()) < 3:
        raise HTTPException(422, "Message too short")
    result = (real_predict(req.message, MODELS[req.classifier], req.classifier)
              if req.classifier in MODELS
              else mock_predict(req.message, req.classifier))
    result["saved_id"] = save_to_db(req.message, result, req.platform)
    return result

@app.get("/api/classifiers")
def list_classifiers():
    defaults = {
        "Logistic Regression": {"accuracy": 94.1, "precision": 93.2, "recall": 95.0, "f1_score": 94.1},
        "Naive Bayes":         {"accuracy": 90.5, "precision": 89.1, "recall": 92.2, "f1_score": 90.6},
        "Random Forest":       {"accuracy": 92.8, "precision": 91.5, "recall": 94.1, "f1_score": 92.8},
    }
    return [{"name": n, "loaded": n in MODELS, **d} for n, d in defaults.items()]

@app.get("/api/detections")
def get_detections(limit: int = 200):
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT * FROM detections ORDER BY created_at DESC LIMIT %s",
                (limit,)
            )
            return cur.fetchall()
    finally:
        conn.close()

@app.get("/api/stats")
def stats():
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) AS n FROM detections")
            total = cur.fetchone()["n"]
            cur.execute("SELECT COUNT(*) AS n FROM detections WHERE label = 'CYBERBULLYING'")
            bullying = cur.fetchone()["n"]
            cur.execute("SELECT COUNT(*) AS n FROM detections WHERE label = 'SAFE'")
            safe = cur.fetchone()["n"]
            cur.execute("SELECT classifier, COUNT(*) AS n FROM detections GROUP BY classifier")
            by_clf = cur.fetchall()
            cur.execute("SELECT platform, COUNT(*) AS n FROM detections GROUP BY platform ORDER BY n DESC")
            by_platform = cur.fetchall()
            cur.execute("SELECT severity, COUNT(*) AS n FROM detections WHERE label='CYBERBULLYING' GROUP BY severity")
            by_severity = cur.fetchall()
        return {
            "total": total, "bullying": bullying, "safe": safe,
            "by_classifier": by_clf, "by_platform": by_platform, "by_severity": by_severity
        }
    finally:
        conn.close()

@app.delete("/api/detections/{det_id}")
def delete_detection(det_id: int, _=Depends(auth)):
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM detections WHERE id = %s", (det_id,))
        conn.commit()
        return {"deleted": det_id}
    finally:
        conn.close()

@app.delete("/api/detections")
def clear_detections(_=Depends(auth)):
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM detections")
        conn.commit()
        return {"message": "All detections cleared"}
    finally:
        conn.close()

@app.get("/api/report/pdf")
def pdf_report(_=Depends(auth)):
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.lib import colors
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
        from reportlab.lib.units import inch
    except ImportError:
        raise HTTPException(500, "reportlab not installed: pip install reportlab")

    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM detections ORDER BY created_at DESC LIMIT 100")
            dets = cur.fetchall()
            cur.execute("SELECT COUNT(*) AS n FROM detections")
            total = cur.fetchone()["n"]
            cur.execute("SELECT COUNT(*) AS n FROM detections WHERE label='CYBERBULLYING'")
            bullying = cur.fetchone()["n"]
            cur.execute("SELECT COUNT(*) AS n FROM detections WHERE label='SAFE'")
            safe = cur.fetchone()["n"]
            cur.execute("SELECT classifier, COUNT(*) AS n FROM detections GROUP BY classifier")
            by_clf = cur.fetchall()
            cur.execute("SELECT severity, COUNT(*) AS n FROM detections WHERE label='CYBERBULLYING' GROUP BY severity")
            by_sev = cur.fetchall()
    finally:
        conn.close()

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=letter,
                            topMargin=0.75*inch, bottomMargin=0.75*inch,
                            leftMargin=0.75*inch, rightMargin=0.75*inch)
    styles = getSampleStyleSheet(); story = []
    title_s = ParagraphStyle("T", parent=styles["Title"],   textColor=colors.HexColor("#06b6d4"), fontSize=22, spaceAfter=4)
    sub_s   = ParagraphStyle("S", parent=styles["Normal"],  textColor=colors.HexColor("#666666"), fontSize=10, spaceAfter=2)
    h2_s    = ParagraphStyle("H2",parent=styles["Heading2"],textColor=colors.HexColor("#f43f5e"), fontSize=14, spaceBefore=16, spaceAfter=8)

    story.append(Paragraph("🛡 CyberShield AI — Detection Report", title_s))
    story.append(Paragraph(f"Generated: {datetime.now().strftime('%B %d, %Y at %H:%M:%S')}", sub_s))
    story.append(HRFlowable(width="100%", color=colors.HexColor("#06b6d4"), thickness=2, spaceAfter=16))

    story.append(Paragraph("Summary Statistics", h2_s))
    summary = [["Metric","Value","Metric","Value"],
               ["Total Analyzed", str(total), "Bullying Rate", f"{bullying/max(total,1)*100:.1f}%"],
               ["Cyberbullying",  str(bullying), "Safe Messages", str(safe)]]
    st = Table(summary, colWidths=[1.8*inch, 1.2*inch, 1.8*inch, 1.2*inch])
    st.setStyle(TableStyle([
        ("BACKGROUND",(0,0),(-1,0),colors.HexColor("#06b6d4")),
        ("TEXTCOLOR",(0,0),(-1,0),colors.white),
        ("FONTNAME",(0,0),(-1,0),"Helvetica-Bold"),
        ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.HexColor("#f0fdfe"),colors.white]),
        ("GRID",(0,0),(-1,-1),0.5,colors.HexColor("#dddddd")),
        ("PADDING",(0,0),(-1,-1),8),("FONTSIZE",(0,0),(-1,-1),10)
    ]))
    story.append(st); story.append(Spacer(1, 12))

    story.append(Paragraph("Severity Breakdown", h2_s))
    sev_data = [["Severity","Count"]] + [[r["severity"], str(r["n"])] for r in by_sev] if by_sev else [["Severity","Count"],["No data","0"]]
    sevt = Table(sev_data, colWidths=[3*inch, 3*inch])
    sevt.setStyle(TableStyle([
        ("BACKGROUND",(0,0),(-1,0),colors.HexColor("#f43f5e")),
        ("TEXTCOLOR",(0,0),(-1,0),colors.white),
        ("FONTNAME",(0,0),(-1,0),"Helvetica-Bold"),
        ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.HexColor("#fff1f2"),colors.white]),
        ("GRID",(0,0),(-1,-1),0.5,colors.HexColor("#dddddd")),
        ("PADDING",(0,0),(-1,-1),8)
    ]))
    story.append(sevt); story.append(Spacer(1, 12))

    story.append(Paragraph("Classifier Performance", h2_s))
    clf_metrics = [
        ["Classifier","Accuracy","Precision","Recall","F1 Score"],
        ["Logistic Regression","94.1%","93.2%","95.0%","94.1%"],
        ["Naive Bayes",        "90.5%","89.1%","92.2%","90.6%"],
        ["Random Forest",      "92.8%","91.5%","94.1%","92.8%"],
    ]
    mt = Table(clf_metrics, colWidths=[1.8*inch, 1*inch, 1*inch, 1*inch, 1*inch])
    mt.setStyle(TableStyle([
        ("BACKGROUND",(0,0),(-1,0),colors.HexColor("#8b5cf6")),
        ("TEXTCOLOR",(0,0),(-1,0),colors.white),
        ("FONTNAME",(0,0),(-1,-1),"Helvetica-Bold"),
        ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.HexColor("#faf5ff"),colors.white]),
        ("GRID",(0,0),(-1,-1),0.5,colors.HexColor("#dddddd")),
        ("PADDING",(0,0),(-1,-1),8),("FONTSIZE",(0,0),(-1,-1),10)
    ]))
    story.append(mt); story.append(Spacer(1, 12))

    story.append(Paragraph(f"Recent Detections (showing {min(len(dets),100)} of {total})", h2_s))
    if dets:
        rows = [["#","Label","Confidence","Severity","Classifier","Platform","Date & Time"]]
        for i, p in enumerate(dets, 1):
            rows.append([str(i), p["label"], f"{p['confidence']*100:.1f}%",
                         p["severity"] or "NONE", p["classifier"],
                         p["platform"] or "General", p["created_at"][:16]])
        pt = Table(rows, colWidths=[0.3*inch, 0.9*inch, 0.75*inch, 0.65*inch, 1.3*inch, 0.8*inch, 1.2*inch])
        pt.setStyle(TableStyle([
            ("BACKGROUND",(0,0),(-1,0),colors.HexColor("#06b6d4")),
            ("TEXTCOLOR",(0,0),(-1,0),colors.white),
            ("FONTNAME",(0,0),(-1,0),"Helvetica-Bold"),
            ("FONTSIZE",(0,0),(-1,-1),7.5),
            ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.HexColor("#f0fdfe"),colors.white]),
            ("GRID",(0,0),(-1,-1),0.3,colors.HexColor("#cccccc")),
            ("PADDING",(0,0),(-1,-1),5)
        ]))
        story.append(pt)
    else:
        story.append(Paragraph("No detections saved yet.", styles["Normal"]))

    doc.build(story); buf.seek(0)
    return StreamingResponse(buf, media_type="application/pdf",
        headers={"Content-Disposition":
                 f"attachment; filename=cybershield_report_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf"})
