# 🩸 CycleCare – Menstrual Health Tracker

[![Python](https://img.shields.io/badge/Python-3.9%2B-blue.svg)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Flask-2.3.3-green.svg)](https://flask.palletsprojects.com/)
[![MySQL](https://img.shields.io/badge/MySQL-8.0-orange.svg)](https://www.mysql.com/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**CycleCare** is a comprehensive **menstrual health tracker** that helps users monitor cycles, predict future periods, log symptoms, and access educational content. It includes a dedicated **Conceive page** with fertility tracking tools and a **male dashboard** for partner tracking and intimacy suggestions.

---

## ✨ Features

- **Cycle Tracking** – Log periods, view history, see cycle length.
- **Predictions** – Next period, ovulation day, fertile window.
- **Calendar** – Color‑coded days (period 🔴, fertile 💜, ovulation 🥇).
- **Symptom Logging** – Mood, flow, cramps, headache, bloating, fatigue, notes.
- **Actions & Remedies** – Foods, exercises, and remedies for period pain.
- **Conceive Page** – BBT, cervical mucus, ovulation tests, pregnancy tests, doctor visits.
- **Male Dashboard** – Track partner’s cycle, intimacy suggestions, safety tips.
- **Internal Messaging** – Share cycle with partner; messages appear inside the app.
- **Educational Content** – Articles on menstruation, ovulation, fertility, nutrition, and more.
- **Data Export** – Download all cycle data as CSV.
- **Authentication** – Register (with gender & period history), login, forgot password.
- **Multi‑Language** – English and French (ready to extend).

---

## 🛠️ Tech Stack

- **Backend**: Flask (Python)
- **Database**: MySQL (or SQLite in development)
- **Frontend**: HTML, CSS, JavaScript (vanilla)
- **Calendar**: FullCalendar
- **Charts**: Chart.js
- **SMS / Email**: Twilio / Flask‑Mail (optional)

---

## 🚀 Installation

### 1. Clone the repository
```bash
git clone https://github.com/Queen673/cyclecare.git
cd cyclecare