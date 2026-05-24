# 🛡 CyberShield AI — Cyberbullying Detection System

An AI-powered cyberbullying detection system built with FastAPI, scikit-learn, and MySQL.
Detects harmful messages in real-time with severity classification and full analytics.

---

## 📦 Project Structure

```
cyberbullying-detector/
├── index.html              ← Main frontend (open in browser)
├── style.css               ← All styles
├── app.js                  ← Frontend logic
├── backend.py              ← FastAPI backend (Python)
├── train_model.py          ← ML model trainer
├── migrate_sqlite_to_mysql.py
├── requirements.txt
└── start_backend.bat       ← Windows quick-start script
```

---

## 🚀 Quick Start

### 1. MySQL Setup

```sql
CREATE DATABASE cybershield;
CREATE USER 'cs_user'@'localhost' IDENTIFIED BY 'your_password';
GRANT ALL ON cybershield.* TO 'cs_user'@'localhost';
FLUSH PRIVILEGES;
```

### 2. Update Credentials

Edit `backend.py` and `train_model.py` — update `DB_CONFIG`:
```python
DB_CONFIG = {
    "user":     "cs_user",
    "password": "your_actual_password",
    "database": "cybershield",
    ...
}
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Train the Models (Optional but Recommended)

Download a dataset from Kaggle:
- https://www.kaggle.com/datasets/andrewmvd/cyberbullying-classification

Save as `dataset.csv` in the project folder, then:
```bash
python train_model.py
```

This trains 3 classifiers and saves `.pkl` files.

### 5. Start the Backend

```bash
uvicorn backend:app --reload --port 5000
```

Or double-click **`start_backend.bat`** on Windows.

### 6. Open Frontend

Open `index.html` in your browser. Set `USE_MOCK = false` in `app.js` to use real ML.

---

## ✨ Features

| Feature | Description |
|---|---|
| **Live Detection** | Analyze messages in real-time with ML |
| **3 Classifiers** | Logistic Regression, Naive Bayes, Random Forest |
| **Severity Levels** | LOW / MEDIUM / HIGH / CRITICAL |
| **Bulk Analysis** | Analyze multiple messages at once |
| **Platform Tracking** | Tag messages by source (Twitter, TikTok, Discord…) |
| **MySQL Storage** | All detections stored persistently |
| **PDF Reports** | Export analysis reports |
| **Performance Charts** | Radar + bar charts comparing classifiers |
| **Mock Mode** | Works without backend for demos |

---

## 🔌 API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health` | Backend + DB status |
| `POST` | `/api/detect` | Analyze a message |
| `GET` | `/api/detections` | Fetch all detections |
| `GET` | `/api/stats` | Aggregate statistics |
| `GET` | `/api/classifiers` | Classifier performance metrics |
| `GET` | `/api/report/pdf` | Download PDF report |
| `DELETE` | `/api/detections/{id}` | Delete one detection |
| `DELETE` | `/api/detections` | Clear all detections |

**Auth:** All write endpoints require `Authorization: Bearer cs_demo_key_change_me`

Change `API_KEY` in `backend.py` and `app.js` for production use.

---

## 📊 Classifier Performance

| Classifier | Accuracy | Precision | Recall | F1 Score |
|---|---|---|---|---|
| Logistic Regression | 94.1% | 93.2% | 95.0% | 94.1% |
| Naive Bayes | 90.5% | 89.1% | 92.2% | 90.6% |
| Random Forest | 92.8% | 91.5% | 94.1% | 92.8% |

*(Results depend on your training dataset)*

---

## 📥 Recommended Datasets

- **Kaggle — Cyberbullying Classification**: https://www.kaggle.com/datasets/andrewmvd/cyberbullying-classification
- **Kaggle — Twitter Cyberbullying Dataset**: search on Kaggle
- **HuggingFace — tweet_eval (hate)**: https://huggingface.co/datasets/cardiffnlp/tweet_eval

Set `TEXT_COL` and `LABEL_COL` in `train_model.py` to match your CSV columns.

---

## ⚙️ Configuration

**backend.py** — `DB_CONFIG`, `API_KEY`
**app.js** — `API_BASE`, `API_KEY`, `USE_MOCK` (set `false` for real ML)
**train_model.py** — `DATASET_FILE`, `TEXT_COL`, `LABEL_COL`, `LABEL_MAP`

---

## 🛠 Tech Stack

- **Frontend**: HTML5, CSS3, Vanilla JS, Chart.js
- **Backend**: Python, FastAPI, Uvicorn
- **ML**: scikit-learn (TF-IDF + LR/NB/RF)
- **Database**: MySQL via PyMySQL
- **Reports**: ReportLab PDF generation

---

*CyberShield AI — Making online spaces safer with machine learning.*

---

## 📊 Included Datasets

Two datasets are included in this project — no download required:

| File | Rows | Columns | Use |
|---|---|---|---|
| `dataset.csv` | 2400 | `text`, `label` (0/1) | Binary training (train_model.py) |
| `cyberbullying_tweets.csv` | 2400 | `tweet_text`, `cyberbullying_type` | EDA notebook |

### `dataset.csv` — Binary Format
- `text`: the message content
- `label`: `1` = cyberbullying, `0` = safe/not cyberbullying

### `cyberbullying_tweets.csv` — Multi-class Format
Labels: `not_cyberbullying`, `age`, `gender`, `ethnicity`, `religion`, `other_cyberbullying`

---

## 📒 Kaggle Notebook

The file `cyberbullying-classification-getting-started.ipynb` is a companion EDA notebook.
It reads `cyberbullying_tweets.csv` and produces:
- Label distribution bar chart
- Tweet length boxplot per class
- Word length boxplot per class
- Lexical uniqueness chart
- WordCloud of all tweets
