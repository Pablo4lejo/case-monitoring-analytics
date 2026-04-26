# Case Monitoring Analytics 

> **Author:** Pablo Rodriguez  
> **Connect:** [LinkedIn](https://www.linkedin.com/in/pablo-alejandro-rodriguez-camargo/)

### Overview

This project analyzes a case management dataset to identify data quality issues, generate operational insights, and support decision-making through a Power BI dashboard.

The solution combines exploratory analysis, data cleaning, and visualization to monitor case performance, detect bottlenecks, and prioritize high-risk cases.

---

### Problem

The dataset presented several data quality issues that affected reliability and analysis:

- Duplicate case IDs  
- Inconsistent categorical values  
- Invalid or incorrect date formats  
- Inconsistencies between case status and closing dates  

Additionally, there was limited visibility into case performance, backlog, and operational risk.

---

### Solution

The project addresses these challenges through:

- Data cleaning and validation (Excel + Python)
- Development of a Power BI dashboard for monitoring
- Definition of key performance indicators (KPIs)
- Implementation of a first version of a data cleaning script

---

### Data Cleaning

Initial data cleaning was performed in Excel due to the small dataset size, allowing for quick identification and correction of inconsistencies.

A Python script (`scripts/data_clean.py`) was developed as a first version to start automating part of the cleaning and validation process.

The script includes:

- Duplicate detection  
- Text standardization  
- Date validation  
- Data quality flagging  

This script is a Version 1 prototype. It does not fully replace the manual cleaning process and should not be considered a complete production-ready pipeline.

---

### Dashboard

The Power BI dashboard provides a structured view of case management performance, including:

- Total, open, and closed cases  
- Risk classification based on time open  
- Monthly trends of case openings and closures  
- Closure rate and median resolution time  
- Distribution by channel, role, territory, gender, and age  

![Dashboard Overview](../assets/dashboard_overview.jpg)
---

### Key Insights

- Case openings exceed closures, generating a backlog of unresolved cases  
- A large proportion of cases remain open for extended periods (>90 days)  
- Case volume is concentrated in specific channels  
- Workload is mainly handled by specific roles  
- Certain territories show higher case concentration  
- Average age is approximately 10 years  

---

### Project Structure

```text
case-monitoring-analytics/
│
├── assets/
├── dashboard/
├── data/
│ ├── raw/
│ └── processed/
├── notebooks/
├── scripts/
├── README.md
├── requirements.txt
└── .gitignore
```

---

### How to Use

1. Open the notebook:
   notebooks/Case_Monitoring_Analytics.ipynb

2. Run the data cleaning script:
   scripts/data_clean.py

3. Open the dashboard:
   dashboard/case_monitoring_dashboard.pbix


---

## Limitations

- The dataset is relatively small  
- Part of the cleaning process was manual  
- The Python script is a first version and not fully automated  
- Results are based on historical data  

---

## Next Steps

- Fully automate the data cleaning pipeline  
- Implement predictive models  
- Improve data quality controls  
- Enable real-time monitoring  

---

*Note: The data presented in this project has been modified and anonymized for confidentiality purposes and was provided as part of a technical assessment.*