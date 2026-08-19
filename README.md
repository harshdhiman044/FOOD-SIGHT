# Food-Sight — AI-Powered Food Safety Risk Intelligence

Food-Sight is an AI-powered food safety intelligence platform designed for public health and food safety inspectors. It aggregates and analyzes customer reviews and previous inspection reports to generate a dynamic **0–100 Inspection Priority Score**, helping authorities direct inspections where they are most urgently needed.

---

## 🌟 Key Features

* **Inspector Authentication & Protected Dashboard:** Role-based inspector login with session management.
* **Customer Review Intelligence:** NLP-based detection of complaints (Hygiene, Pests, Food Poisoning, Stale/Expired Food, Temperature Control, Contamination) and sentiment analysis.
* **Automated PDF Inspection Report Analysis:** Upload PDF inspection reports to automatically extract text, detect violations, and categorize severity (*Critical*, *Major*, *Minor*).
* **Transparent Priority Scoring:**
  $$\text{Priority Score} = (\text{Review Risk} \times 0.40) + (\text{Inspection Risk} \times 0.40) + (\text{Recency Penalty} \times 0.10) + (\text{Registration Status} \times 0.10)$$
* **Restaurant-Specific Analytics:** Interactive Chart.js visualizations for sentiment distribution, complaint frequencies, violation severity, and an evidence-based "Why This Priority?" explanation engine.
* **Future-Ready Citizen Reporting Architecture:** Prepared data models (`ReportedEstablishment`, `CitizenReport`) for upcoming community reporting features.
* **Subtle Animated UI:** Modern public health intelligence aesthetic with floating particle animations.

---

## 🛠 Tech Stack

* **Backend:** Python, Django
* **Frontend:** Django Templates, Tailwind CSS, Vanilla JavaScript, Chart.js
* **PDF Processing:** `pypdf`
* **Database:** SQLite

---

## 🚀 Getting Started

### 1. Clone the repository
```bash
git clone https://github.com/harshdhiman044/FOOD-SIGHT.git
cd FOOD-SIGHT
```

### 2. Set up virtual environment
```bash
python -m venv venv
# On Windows:
.\venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Run database migrations & seed demo data
```bash
python manage.py migrate
python manage.py seed
```

### 5. Start the development server
```bash
python manage.py runserver
```

Visit **http://localhost:8000/** in your browser.

### 🔑 Demo Credentials
* **Username:** `admin`
* **Password:** `inspector123`

---

## ⚠️ Disclaimer
Food-Sight provides decision-support signals based on available data. A high score represents inspection priority and does not prove that an establishment is unsafe or replace an official inspection.
