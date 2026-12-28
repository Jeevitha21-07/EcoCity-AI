# 🌱 EcoCity AI – Intelligent Waste Management & Recycling Platform

<p align="center">
  <strong>A CBA Internship Group Project | 2026</strong>
</p>

<p align="center">
  An AI-powered smart city waste management platform integrating Machine Learning, Generative AI, Data Engineering, and Cloud Computing to promote sustainable urban development.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Internship-CBA-blue?style=for-the-badge" alt="CBA Internship">
  <img src="https://img.shields.io/badge/Frontend-React-61DAFB?style=for-the-badge&logo=react&logoColor=black" alt="React">
  <img src="https://img.shields.io/badge/Backend-FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI">
  <img src="https://img.shields.io/badge/Database-PostgreSQL-4169E1?style=for-the-badge&logo=postgresql&logoColor=white" alt="PostgreSQL">
  <img src="https://img.shields.io/badge/Cloud-AWS-FF9900?style=for-the-badge&logo=amazonaws&logoColor=white" alt="AWS">
</p>

---

## 🌐 Live Application

**[Launch EcoCity AI](http://13.207.153.39)**

**GitHub Repository:** [Jeevitha21-07/EcoCity-AI](https://github.com/Jeevitha21-07/EcoCity-AI)

> The application is deployed on AWS EC2 and currently uses HTTP rather than HTTPS. Availability depends on the AWS instance remaining active.

---

## Project Overview

EcoCity AI is an intelligent waste management and recycling platform developed as part of the CBA Internship.

The platform aims to improve urban waste management through centralized waste monitoring, automated classification, predictive analytics, data processing, and AI-assisted sustainability solutions.

It combines full-stack web development, machine learning, data engineering, and cloud computing into one integrated application.

## Key Features

- **Dashboard & Analytics:** Interactive dashboards, waste statistics, recycling rates, and visual reports.
- **Waste Management:** Create, view, update, delete, search, and export waste records.
- **Waste Classification:** Machine learning-based waste category prediction.
- **Waste Prediction:** Predictive analysis of waste generation using Random Forest Regression.
- **Zone Clustering:** K-Means clustering for identifying waste management patterns.
- **AI Chatbot:** Waste management assistance with multi-turn conversations.
- **AI Report Generator:** Generates sustainability reports using application statistics.
- **AI Recycling Recommendations:** Provides recycling and waste recovery suggestions.
- **Data Engineering:** CSV uploads, data cleaning, transformation, Pandas ETL, and PySpark demonstrations.
- **Authentication & Authorization:** JWT authentication and role-based access for Admin, Officer, and Manager.
- **Cloud Deployment:** Dockerized application deployed on AWS.

---

## Technology Stack

| Category | Technologies |
|---|---|
| Frontend | React 18, Vite, Tailwind CSS |
| Charts | Recharts |
| Backend | Python, FastAPI, Pydantic |
| Database | PostgreSQL 16, SQLite |
| ORM | SQLAlchemy |
| Authentication | JWT, bcrypt |
| Data Processing | Pandas, NumPy |
| Big Data | Apache PySpark |
| Machine Learning | Scikit-learn, Joblib |
| Containerization | Docker, Docker Compose |
| Web Server | Nginx |
| Cloud | AWS EC2, S3, IAM, CloudWatch |

---

## System Architecture

```text
                  USERS
                    |
                    v
             REACT FRONTEND
              Vite + Tailwind
                    |
                    v
               NGINX SERVER
                    |
                    v
              FASTAPI BACKEND
                    |
          +---------+---------+
          |         |         |
          v         v         v
       DATABASE     ML       GENAI
      PostgreSQL  MODELS    FEATURES
          |         |         |
          +---------+---------+
                    |
                    v
             DATA ENGINEERING
              Pandas / PySpark
                    |
                    v
                AWS CLOUD
             EC2 | S3 | IAM
                CloudWatch
```

---

## Machine Learning Models

The project integrates three machine learning components:

| Model | Purpose |
|---|---|
| Random Forest Classifier | Waste classification |
| Random Forest Regressor | Waste generation prediction |
| K-Means Clustering | Waste zone pattern analysis |

### Model Evaluation Results

| Metric | Result |
|---|---:|
| Classification Accuracy | 94.96% |
| Classification Macro F1-score | 0.9448 |
| Regression R² Score | 0.9895 |
| Regression MAE | 154.71 kg |
| Regression RMSE | 188.87 kg |
| K-Means Silhouette Score | 0.4118 |

*Note: Models were trained and evaluated using synthetic project datasets. These results do not represent verified real-world performance.*

---

## Data Engineering and ETL

The project demonstrates data processing using Pandas and PySpark.

| Processing Activity | Result |
|---|---:|
| Initial Dataset | 1,450 rows |
| Missing Values Handled | 218 |
| Duplicate Records Removed | 50 |
| Invalid Records Filtered | 10 |
| Final Cleaned Dataset | 1,390 rows |

**Deployment note:** PySpark execution was tested locally. The AWS deployment currently provides access to precomputed PySpark results rather than executing Spark inside the production backend container.

---

## Generative AI Features

EcoCity AI includes three AI-assisted features:

1. **AI Waste Management Chatbot** – Answers waste management-related questions.
2. **AI Sustainability Report Generator** – Generates reports using application statistics.
3. **AI Recycling Recommendations** – Suggests recycling and waste recovery strategies.

*Implementation note: These features currently operate using a rule-based fallback because external OpenAI/Gemini API credentials are not configured. Live external LLM inference is not enabled.*

---

## AWS Deployment

The application is deployed using the following AWS services:

| Service | Purpose |
|---|---|
| Amazon EC2 | Application hosting |
| Amazon S3 | File and dataset storage |
| AWS IAM | Access and permission management |
| Amazon CloudWatch | Application logging |

The application runs using Docker Compose with separate frontend, backend, and PostgreSQL containers.

**Live URL:** [http://13.207.153.39](http://13.207.153.39)

---

## Installation and Setup

### Prerequisites

- Git
- Python
- Node.js and npm
- Docker Desktop
- Docker Compose

### 1. Clone the Repository

```bash
git clone https://github.com/Jeevitha21-07/EcoCity-AI.git
cd EcoCity-AI
```

### 2. Configure Environment Variables

Copy `.env.example` and create a local `.env` file.

```bash
cp .env.example .env
```

Configure the required variables according to the project configuration.

**Never upload `.env` files or credentials to GitHub.**

### 3. Build and Run with Docker

```bash
docker compose up --build -d
```

### 4. Check Container Status

```bash
docker compose ps
```

### 5. Access the Application

| Service | Local URL |
|---|---|
| Frontend | http://localhost:3000 |
| Backend API | http://localhost:8000 |
| Swagger API Docs | http://localhost:8000/docs |
| ReDoc API Docs | http://localhost:8000/redoc |

### 6. Stop the Application

```bash
docker compose down
```

The default command retains the database volume.

---

## Testing and Validation

The project underwent automated API testing, integration testing, live AWS testing, and browser-based validation.

Testing covered:

- Authentication and role-based access.
- Waste management CRUD operations.
- Dashboard and analytics.
- Machine learning predictions.
- AI-assisted features.
- Pandas ETL and PySpark outputs.
- CSV upload and download.
- AWS S3 integration.
- Docker container health.
- Responsive frontend layouts.

**Final browser verification: 12/12 visual and interactive checks passed.**

**Browser console errors:** 0  
**Network 4xx/5xx errors:** 0 during recorded checks.

Refer to `documentation/11_Testing_Report.md` for detailed testing results.

---

## 📂 Project Documentation

The `documentation/` directory contains:

- Project Proposal
- Software Requirements Specification (SRS)
- System Architecture
- Database Design and ER Diagram
- Dataset Documentation
- Machine Learning Documentation
- Generative AI Documentation
- ETL Documentation
- AWS Deployment Documentation
- Final Project Report
- Testing Report
- Team Contribution Distribution

---

## 👥 Team Members

Developed collaboratively as part of the **CBA Internship – 2026**.

| S.No. | Team Member |
|---|---|
| 1 | Abinaya V |
| 2 | Darshan R |
| 3 | Jeevitha S |
| 4 | Vinay VY|

---

## Future Enhancements

- Live OpenAI/Gemini API integration.
- Real-world municipal waste dataset integration.
- IoT-enabled smart waste bin monitoring.
- GPS-based waste collection tracking.
- Optimized waste collection routes.
- Improved waste prediction models.
- Mobile application integration.
- HTTPS and custom domain configuration.

---

## 🔐 Security

- JWT-based authentication.
- Password hashing using bcrypt.
- Role-based authorization.
- Environment-based secret configuration.
- Private S3 storage.
- IAM role-based AWS access.
- Restricted database and backend network access.

Never commit API keys, passwords, AWS credentials, or `.env` files to the repository.

---

## 📄 License

This project was developed as part of the CBA Internship for academic and educational purposes. No open-source license is currently specified.

---

## 🌱 Conclusion

EcoCity AI demonstrates how Full-Stack Development, Machine Learning, Data Engineering, AI-assisted capabilities, and Cloud Computing can be integrated to address urban waste management challenges.

**Our Vision: Building cleaner, smarter, and more sustainable cities through intelligent waste management.**

<p align="center">
  <strong>🌍 EcoCity AI – Smart Waste Management for a Sustainable Future 🌱</strong>
</p>

<p align="center">
  Developed by the CBA Internship Team | 2026
</p>
