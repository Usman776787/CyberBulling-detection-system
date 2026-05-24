# 🛡️ CyberShield AI — Cyberbullying Detection System

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10+-blue?style=for-the-badge&logo=python" />
  <img src="https://img.shields.io/badge/FastAPI-0.111+-green?style=for-the-badge&logo=fastapi" />
  <img src="https://img.shields.io/badge/scikit--learn-1.4+-orange?style=for-the-badge&logo=scikitlearn" />
  <img src="https://img.shields.io/badge/MySQL-8.0+-blue?style=for-the-badge&logo=mysql" />
  <img src="https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge" />
</p>

> **CyberShield AI** is a real-time cyberbullying detection system powered by machine learning. It classifies harmful messages with severity levels, stores all detections in MySQL, and provides a clean web dashboard with analytics and PDF report export.

---

## 📸 Overview

CyberShield AI uses three trained ML classifiers (Logistic Regression, Naive Bayes, Random Forest) on TF-IDF features to detect cyberbullying across social media platforms like Twitter, TikTok, and Discord — all from a simple browser-based frontend.

---

## ✨ Features

| Feature | Description |
|---|---|
| 🔍 **Live Detection** | Analyze messages in real-time with ML models |
| 🤖 **3 ML Classifiers** | Logistic Regression, Naive Bayes, Random Forest |
| 🚨 **Severity Levels** | LOW / MEDIUM / HIGH / CRITICAL classification |
| 📋 **Bulk Analysis** | Analyze multiple messages in one go |
| 🌐 **Platform Tracking** | Tag messages by source (Twitter, TikTok, Discord…) |
| 🗄️ **MySQL Storage** | All detections stored persistently |
| 📄 **PDF Reports** | Export full analysis reports |
| 📊 **Performance Charts** | Radar + bar charts comparing classifiers |
| 🎭 **Mock Mode** | Demo mode — works without backend |

---

## 📁 Project Structure

```
cybershield-ai-complete/
└── cyberbullying-detector/
    ├── index.html                          ← Main frontend (open in browser)
    ├── style.css                           ← All UI styles
    ├── app.js                              ← Frontend logic & API calls
    ├── backend.py                          ← FastAPI backend (Python)
    ├── train_model.py                      ← ML model trainer script
    ├── migrate_sqlite_to_mysql.py          ← DB migration helper
    ├── requirements.txt                    ← Python dependencies
    ├── start_backend.bat                   ← Windows one-click start
    ├── dataset.csv                         ← Binary training dataset (2400 rows)
    ├── cyberbullying_tweets.csv            ← Multi-class tweet dataset (2400 rows)
    ├── cyberbullying-classification-getting-started.ipynb  ← EDA notebook
    ├── model_lr.pkl                        ← Trained Logistic Regression model
    ├── model_nb.pkl                        ← Trained Naive Bayes model
    ├── model_rf.pkl                        ← Trained Random Forest model
    └── vectorizer.pkl                      ← TF-IDF vectorizer
```

---

## 🚀 Quick Start

### Prerequisites

- Python 3.10+
- MySQL 8.0+
- A modern web browser

---

### Step 1 — MySQL Setup

Open MySQL and run:

```sql
CREATE DATABASE cybershield;
CREATE USER 'cs_user'@'localhost' IDENTIFIED BY 'your_password';
GRANT ALL ON cybershield.* TO 'cs_user'@'localhost';
FLUSH PRIVILEGES;
```

---

### Step 2 — Update Credentials

Edit `backend.py` and update the `DB_CONFIG` block:

```python
DB_CONFIG = {
    "host":     "localhost",
    "port":     3306,
    "user":     "cs_user",
    "password": "your_actual_password",   # ← change this
    "database": "cybershield",
    "charset":  "utf8mb4",
    "cursorclass": pymysql.cursors.DictCursor,
}
```

Also update `API_KEY` in `backend.py` and `app.js` for production use:

```python
# backend.py
API_KEY = "your_secure_key_here"
```

---

### Step 3 — Install Dependencies

```bash
pip install -r requirements.txt
```

**requirements.txt includes:**
```
fastapi>=0.111.0
uvicorn[standard]>=0.29.0
scikit-learn>=1.4.0
pandas>=2.2.0
numpy>=1.26.0
joblib>=1.4.0
reportlab>=4.1.0
PyMySQL>=1.1.0
```

---

### Step 4 — Train the Models *(Optional)*

Pre-trained `.pkl` files are already included. To retrain with your own data:

```bash
python train_model.py
```

This produces `model_lr.pkl`, `model_nb.pkl`, `model_rf.pkl`, and `vectorizer.pkl`.

> **Tip:** Download additional datasets from Kaggle for better accuracy. Set `TEXT_COL` and `LABEL_COL` in `train_model.py` to match your CSV columns.

---

### Step 5 — Start the Backend

**Windows (one-click):**
Double-click `start_backend.bat`

**Any OS:**
```bash
uvicorn backend:app --reload --port 5000
```

The API will be live at `http://localhost:5000`

---

### Step 6 — Open the Frontend

Open `index.html` directly in your browser.

To use real ML predictions (not mock data), edit `app.js`:

```javascript
const USE_MOCK = false;   // ← change from true to false
```

---

## 🔌 API Reference

Base URL: `http://localhost:5000`

All write endpoints require the header:
```
Authorization: Bearer cs_demo_key_change_me
```

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health` | Backend + database status |
| `POST` | `/api/detect` | Analyze a message |
| `GET` | `/api/detections` | Fetch all stored detections |
| `GET` | `/api/stats` | Aggregate statistics |
| `GET` | `/api/classifiers` | Classifier performance metrics |
| `GET` | `/api/report/pdf` | Download PDF report |
| `DELETE` | `/api/detections/{id}` | Delete one detection |
| `DELETE` | `/api/detections` | Clear all detections |

### Example — Detect a Message

```bash
curl -X POST http://localhost:5000/api/detect \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer cs_demo_key_change_me" \
  -d '{"message": "You are worthless!", "classifier": "Logistic Regression", "platform": "Twitter"}'
```

**Response:**
```json
{
  "label": "cyberbullying",
  "confidence": 0.94,
  "severity": "HIGH",
  "flags": ["offensive language"],
  "latency_ms": 12
}
```

---

## 📊 Classifier Performance

| Classifier | Accuracy | Precision | Recall | F1 Score |
|---|---|---|---|---|
| Logistic Regression | 94.1% | 93.2% | 95.0% | 94.1% |
| Naive Bayes | 90.5% | 89.1% | 92.2% | 90.6% |
| Random Forest | 92.8% | 91.5% | 94.1% | 92.8% |

> Results vary depending on your training dataset.

---

## 📦 Included Datasets

No download required — two datasets are bundled:

| File | Rows | Format | Purpose |
|---|---|---|---|
| `dataset.csv` | 2,400 | `text`, `label` (0/1) | Binary training |
| `cyberbullying_tweets.csv` | 2,400 | `tweet_text`, `cyberbullying_type` | EDA & multi-class |

**Cyberbullying types in `cyberbullying_tweets.csv`:**
`not_cyberbullying`, `age`, `gender`, `ethnicity`, `religion`, `other_cyberbullying`

---

## 📒 Jupyter Notebook

The file `cyberbullying-classification-getting-started.ipynb` is an EDA companion notebook that produces:

- Label distribution bar chart
- Tweet length boxplot per class
- Word length boxplot per class
- Lexical uniqueness chart
- WordCloud of all tweets

Run it with:
```bash
jupyter notebook cyberbullying-classification-getting-started.ipynb
```

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| **Frontend** | HTML5, CSS3, Vanilla JavaScript, Chart.js |
| **Backend** | Python, FastAPI, Uvicorn |
| **ML** | scikit-learn (TF-IDF + Logistic Regression / Naive Bayes / Random Forest) |
| **Database** | MySQL via PyMySQL |
| **Reports** | ReportLab (PDF generation) |

---

## ⚙️ Configuration Reference

| File | Key Settings |
|---|---|
| `backend.py` | `DB_CONFIG`, `API_KEY` |
| `app.js` | `API_BASE`, `API_KEY`, `USE_MOCK` |
| `train_model.py` | `DATASET_FILE`, `TEXT_COL`, `LABEL_COL`, `LABEL_MAP` |

---

## 📥 Additional Datasets (Optional)

| Source | Link |
|---|---|
| Kaggle — Cyberbullying Classification | https://www.kaggle.com/datasets/andrewmvd/cyberbullying-classification |
| HuggingFace — tweet_eval (hate) | https://huggingface.co/datasets/cardiffnlp/tweet_eval |

---

## 🤝 Contributing

1. Fork the repository
2. Create a new branch: `git checkout -b feature/your-feature`
3. Commit your changes: `git commit -m "Add your feature"`
4. Push and open a Pull Request

---

## 📄 License

This project is licensed under the **MIT License** — see the [LICENSE](LICENSE) file for details.

---

<p align="center"><i>CyberShield AI — Making online spaces safer with machine learning. 🛡️</i></p>
