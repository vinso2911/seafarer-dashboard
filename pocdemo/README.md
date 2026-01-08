# Seafarer Employee Data Analysis POC

## Overview
This project provides comprehensive data analysis for 100 seafarer employees, analyzing their health metrics, work patterns, sleep quality, and environmental conditions from November 2025 data.

## Data Sources
The analysis includes the following datasets:
- **Heart Rate Data**: Continuous heart rate monitoring
- **Work Records**: Work shift timings and locations
- **Step Data**: Daily step counts and physical activity
- **Temperature Data**: Environmental temperature readings
- **Humidity Data**: Environmental humidity levels
- **Noise Data**: Noise level measurements (dBA and dBZ)
- **Sleep Intervals**: Sleep duration and quality metrics

## Features

### 1. Exploratory Data Analysis (EDA)
- Distribution analysis of all health and environmental metrics
- Correlation analysis between different variables
- Time series trends across the month
- Employee-level aggregations and statistics

### 2. Statistical Modeling
- **Heart Rate Prediction Model**: Random Forest model to predict heart rate based on activity, sleep, work hours, and environmental factors
- **Sleep Hours Prediction Model**: Predictive model for sleep duration
- Statistical hypothesis testing (t-tests) for work impact on health

### 3. Health Risk Assessment
- Identification of employees with elevated heart rates
- Detection of insufficient sleep patterns
- Low activity level identification
- Health score calculation for each employee

### 4. Department Assignment & Recommendation System
- **Automatic Department Assignment**: Employees are assigned to 4 departments:
  - **Deck Operations**: Physical work requiring good fitness
  - **Engine Room**: Technical work requiring stability and focus
  - **Navigation**: Bridge operations requiring alertness and low stress
  - **Galley/Catering**: Kitchen and service requiring endurance
- **Health-Based Recommendations**: AI-powered system that recommends optimal departments for each employee based on:
  - Heart rate patterns and stability
  - Physical activity levels (steps)
  - Sleep quality and duration
  - Overall health profile matching department requirements
- **Department Suitability Scores**: Each employee receives a score (0-100) for each department
- **Reassignment Analysis**: Identifies employees who would benefit from department changes

### 5. Shift & Department Recommendation System (Next Day Planning)
- **3 Shift System**: 
  - **Morning Shift (06:00-14:00)**: For early risers with good morning energy
  - **Afternoon Shift (14:00-22:00)**: For sustained energy throughout the day
  - **Night Shift (22:00-06:00)**: For night owls with good night energy
- **Next Day Recommendations**: Intelligent system that recommends:
  - **Optimal Department** for each employee
  - **Optimal Shift** based on sleep patterns and fatigue levels
  - **Combined Score** (60% department suitability + 40% shift suitability)
- **Shift Scoring Factors**:
  - Wake time patterns (when employees typically wake up)
  - Fatigue levels (based on recent sleep and work hours)
  - Sleep quality alignment with shift requirements
  - Heart rate patterns matching shift demands
- **Predictive Analysis**: Uses last 3 days of data to predict optimal next day assignment

### 6. Insights and Inferences
- Comprehensive insights document
- Top performers and at-risk employees
- Work-life balance analysis
- Environmental impact assessment
- Department-wise health analysis
- Actionable recommendations including department reassignments

## Installation

```bash
# Install required packages
pip install -r requirements.txt
```

## Usage

### Run Complete Analysis
```bash
python main_analysis.py
```

This will:
1. Load all data files
2. Preprocess and merge datasets
3. Perform exploratory data analysis
4. Build predictive models
5. Generate insights and visualizations
6. Create comprehensive dashboard

### Interactive Streamlit Dashboard
```bash
# Option 1: Using the shell script
./run_streamlit.sh

# Option 2: Direct Streamlit command
streamlit run streamlit_dashboard.py
```

The dashboard provides:
- **Overview**: Key metrics, department/shift distributions, health risk summary
- **Health Metrics**: Time series trends, distributions, correlation analysis
- **Department Recommendations**: Current vs recommended assignments, searchable employee table
- **Shift Recommendations**: Next day shift + department assignments, shift-wise breakdowns
- **Analytics**: Department health analysis, weekly patterns
- **Employee Details**: Individual employee profiles with recommendations
- **AI Assistant**: Natural language querying and intelligent recommendations

The dashboard will open in your browser at `http://localhost:8501`

### AI Assistant Features

The AI Assistant allows you to ask questions in natural language and get intelligent responses:

**Capabilities:**
- Answer questions about health metrics (heart rate, sleep, steps, activity)
- Provide department and shift recommendations
- Identify at-risk employees
- Generate actionable suggestions
- Answer employee-specific queries
- Risk assessments and health concerns

**Example Queries:**
- "What is the average heart rate?"
- "How many employees are at risk?"
- "What are the department recommendations?"
- "Tell me about CREW-0001"
- "Give me suggestions for improving employee health"
- "Which employees need attention?"

**AI Options:**
- **Rule-based mode** (default): Works without any API keys, provides intelligent responses based on data analysis
- **OpenAI mode** (optional): Enhanced responses using GPT models (requires OpenAI API key)

**Setting up OpenAI (Optional):**
1. Get an API key from https://platform.openai.com/api-keys
2. **Option 1 (Recommended - Secure)**: Set environment variable:
   ```bash
   export OPENAI_API_KEY="your-key-here"
   streamlit run streamlit_dashboard.py
   ```
3. **Option 2**: Enter it in the dashboard sidebar when enabling OpenAI mode
   - Go to "🤖 AI Assistant" page
   - Check "Use OpenAI (optional)" in sidebar
   - Enter your API key
   - Click "🔄 Reinitialize AI Agent"

**⚠️ Security Note**: Never share your API key publicly! If exposed, regenerate it immediately at https://platform.openai.com/api-keys

**Note**: The AI assistant works perfectly fine without OpenAI! The rule-based mode provides intelligent, data-driven responses.

### Interactive Analysis (Jupyter Notebook)
```bash
jupyter notebook analysis_notebook.ipynb
```

## Output Files

All analysis outputs are saved in the `analysis_output/` directory:

### Visualizations
- `health_metrics_distribution.png`: Distribution plots for all key metrics
- `correlation_matrix.png`: Correlation heatmap
- `time_series_trends.png`: Temporal trends
- `hr_prediction_model.png`: Heart rate prediction model performance
- `comprehensive_dashboard.png`: Multi-panel dashboard summary
- `department_recommendations.png`: Department assignment and recommendation visualizations
- `department_health_analysis.png`: Health metrics analysis by department
- `next_day_shift_dept_recommendations.png`: Next day shift and department recommendation visualizations

### Data Files
- `employee_summary_stats.csv`: Summary statistics per employee
- `employee_health_scores.csv`: Health scores and rankings
- `hr_model_feature_importance.csv`: Feature importance from prediction model
- `department_recommendations.csv`: Detailed department recommendations for each employee
- `next_day_shift_dept_recommendations.csv`: Next day shift and department recommendations

### Reports
- `insights_and_inferences.txt`: Comprehensive insights and recommendations
- `department_recommendation_report.txt`: Detailed department recommendation analysis
- `next_day_shift_dept_recommendation_report.txt`: Next day shift and department assignment recommendations

## Key Metrics Analyzed

1. **Health Metrics**
   - Heart Rate (mean, min, max, std)
   - Daily Step Count
   - Sleep Duration and Quality

2. **Work Metrics**
   - Work Hours per Day
   - Work Location (SEA/PORT)
   - Work Patterns

3. **Environmental Metrics**
   - Temperature
   - Humidity
   - Noise Levels

4. **Derived Metrics**
   - Health Score (composite metric)
   - Work-to-Sleep Ratio
   - Activity Levels

## Model Performance

- **Heart Rate Prediction**: R² score and RMSE metrics
- **Sleep Prediction**: Predictive accuracy for sleep duration
- **Feature Importance**: Key factors affecting health metrics

## Recommendations Generated

The analysis automatically generates recommendations for:
- Wellness program implementation
- Sleep hygiene improvements
- Physical activity promotion
- Work hour monitoring
- Environmental safety measures

## Project Structure

```
pocdemo/
├── main_analysis.py              # Main analysis script
├── analysis_notebook.ipynb       # Interactive Jupyter notebook
├── requirements.txt              # Python dependencies
├── README.md                     # This file
├── analysis_output/              # Generated outputs
│   ├── *.png                     # Visualizations
│   ├── *.csv                     # Data exports
│   └── *.txt                     # Reports
└── [data files]                  # Input CSV files
```

## Dependencies

- pandas: Data manipulation and analysis
- numpy: Numerical computations
- matplotlib: Basic plotting
- seaborn: Statistical visualizations
- scikit-learn: Machine learning models
- scipy: Statistical tests
- plotly: Interactive visualizations (optional)
- jupyter: Interactive notebooks

## Notes

- The analysis handles missing data through appropriate imputation
- All timestamps are normalized and converted to datetime objects
- Noise data is parsed from JSON format
- Daily aggregations are performed for consistent analysis

## Future Enhancements

- Real-time monitoring dashboard
- Alert system for health anomalies
- Predictive maintenance for equipment
- Integration with wearable device APIs
- Advanced time series forecasting

