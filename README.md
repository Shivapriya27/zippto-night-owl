# Zippto Night Owl – Data Analytics Project

## Overview

This project analyses Zippto's night grocery delivery service (12 AM to 4 AM) across Bengaluru, Mumbai, Hyderabad and Gurugram.

The main goal is to understand whether night delivery is profitable, how free delivery affects customer behaviour and whether the company should continue night operations.

I worked with approximately 340,000 raw order records covering 16 weeks of data.

## Live Dashboard

[View Dashboard](https://zippto-night-owl-2je2.onrender.com)

The dashboard is deployed on Render. It may take some time to load initially.

## Technologies Used

Python, Pandas, NumPy, Matplotlib, Seaborn, SciPy, Plotly, Jupyter Notebook, Streamlit, GitHub and Render.

## Project Structure

| Notebook | Description                |
| -------- | -------------------------- |
| 01       | Data Exploration           |
| 02       | Data Cleaning              |
| 03       | Unit Economics             |
| 04       | Data Visualization         |
| 05       | Business Recommendations   |
| 06       | Business Questions         |
| 07       | Dashboard Data Preparation |
| 08       | A/B Experiment Analysis    |
| 09       | Customer Segmentation      |
| 10       | Demand Forecasting         |

## Key Findings

- Removed 3,702 duplicate records during data cleaning.
- Night delivery accounted for 16.89% of post-launch orders.
- Night delivery generated a negative contribution margin of approximately ₹6.32 lakh.
- Bengaluru was close to breaking even, while Hyderabad had the lowest contribution margin per night order.
- Around 85.71% of night customers placed more than one night order.
- Free delivery increased order frequency by 14.85% but reduced variable contribution margin by ₹12.48 per assigned user.
- Around 71.83% of night orders were placed before 2 AM.

## Dashboard Features

- Business performance overview
- City and store-level profitability
- Hourly and weekly demand analysis
- Customer retention and A/B experiment analysis
- What-if simulator
- Business recommendations
- Customer segmentation and four-week demand forecasting

## Business Recommendation

Based on the analysis, I recommend continuing night delivery selectively, reducing operational costs in loss-making cities, testing shorter operating hours and redesigning the free delivery promotion.

## How to Run

```bash
git clone https://github.com/Shivapriya27/zippto-night-owl.git
cd zippto-night-owl
pip install -r requirements.txt
streamlit run app.py
```

The original dataset and individual-level processed records are excluded from the repository. The dashboard uses aggregated data. The original assessment dataset is required to reproduce the notebook analysis.

