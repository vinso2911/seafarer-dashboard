# Health Score Variables Documentation

## Overview
The health score is a composite metric (0-100) that evaluates employee wellness. It uses **direct calculation** from 4 core variables, with **indirect influence** from 21+ features used in predictive models.

---

## Direct Variables (Used in Health Score Calculation)

The health score is calculated using a **rule-based formula** with these 4 variables:

### 1. Heart Rate (`hr_mean`)
- **Ideal Range**: 60-80 bpm
- **Penalties**:
  - If < 60 bpm: `score -= (60 - hr) * 0.5`
  - If > 100 bpm: `score -= (hr - 100) * 1.0`
  - If 80-100 bpm: `score -= (hr - 80) * 0.3`

### 2. Daily Steps (`total_steps`)
- **Ideal**: ≥ 7,000 steps
- **Penalty**: If < 7,000: `score -= (7000 - steps) / 100`

### 3. Sleep Hours (`total_sleep_hours`)
- **Ideal**: ≥ 7 hours
- **Penalty**: If < 7 hours: `score -= (7 - sleep) * 5`

### 4. Work Hours (`total_work_hours`)
- **Ideal**: ≤ 10 hours
- **Penalty**: If > 10 hours: `score -= (work_hours - 10) * 2`

**Final Score**: `max(0, min(100, score))` (clamped between 0 and 100)

---

## Indirect Variables (Used in Predictive Models)

These variables are used to **predict Heart Rate and Sleep**, which then feed into the health score calculation:

### Basic Health & Work Metrics
1. `total_steps` - Daily step count
2. `total_sleep_hours` - Sleep duration
3. `total_work_hours` - Work duration
4. `hr_mean` - Average heart rate

### Environmental Factors
5. `avg_temperature` - Average temperature (°C)
6. `avg_humidity` - Average humidity (%)
7. `avg_noise_dBA` - Average noise level (dBA)

### Temporal Features
8. `day_of_week` - Day of week (0=Monday, 6=Sunday)
9. `is_weekend` - Weekend indicator (0/1)
10. `day_of_month` - Day of month (1-31)
11. `month` - Month (1-12)

### Rolling Averages (Historical Trends)
12. `hr_mean_rolling_3d` - 3-day rolling average of heart rate
13. `hr_mean_rolling_7d` - 7-day rolling average of heart rate
14. `total_steps_rolling_3d` - 3-day rolling average of steps
15. `total_sleep_hours_rolling_3d` - 3-day rolling average of sleep

### Lag Features (Previous Day Values)
16. `hr_mean_lag1` - Previous day's heart rate
17. `total_steps_lag1` - Previous day's steps
18. `total_sleep_hours_lag1` - Previous day's sleep

### Interaction Features
19. `steps_sleep_ratio` - Steps / Sleep hours
20. `work_sleep_ratio` - Work hours / Sleep hours
21. `hr_steps_interaction` - Heart rate × Steps / 1000
22. `temp_humidity_interaction` - Temperature × Humidity / 100

### Derived Features
23. `activity_level` - Categorical (0-3) based on steps:
   - 0: < 3,000 steps
   - 1: 3,000-6,000 steps
   - 2: 6,000-9,000 steps
   - 3: ≥ 9,000 steps

24. `sleep_quality` - Categorical (0-4) based on sleep:
   - 0: < 5 hours
   - 1: 5-6 hours
   - 2: 6-7 hours
   - 3: 7-8 hours
   - 4: ≥ 8 hours

25. `env_stress` - Environmental stress index:
   ```
   env_stress = (temp - 25)²/100 + (humidity - 60)²/100 + (noise - 50)²/100
   ```

---

## Model Architecture

### Heart Rate Prediction Model
- **Target**: Predict `hr_mean`
- **Features**: All 21+ features listed above
- **Models Used**:
  - Random Forest Regressor (with hyperparameter tuning)
  - Gradient Boosting Regressor (with hyperparameter tuning)
  - Ensemble (Voting Regressor combining RF + GB)
- **Evaluation**: R² score, RMSE, MAE, Cross-Validation

### Sleep Prediction Model
- **Target**: Predict `total_sleep_hours`
- **Features**: Similar feature set (subset of above)
- **Models Used**: Similar ensemble approach

---

## Data Flow

```
Raw Data (CSV files)
    ↓
Preprocessing & Feature Engineering
    ↓
Predictive Models (Heart Rate, Sleep)
    ↓
Predicted Values → Health Score Calculation
    ↓
Health Score (0-100)
```

---

## Usage in Dashboard

The health score is used for:
1. **Employee Health Ranking** - Top 5 healthiest and at-risk employees
2. **Department Recommendations** - Matching employees to departments based on health
3. **Shift Recommendations** - Optimal shift assignment based on health patterns
4. **Risk Analysis** - Identifying low health score scenarios by age, department, temperature
5. **Trend Analysis** - Health score patterns over time, by day of week, etc.

---

## Notes

- The health score is **calculated**, not predicted directly by a model
- Predictive models improve accuracy by better estimating Heart Rate and Sleep
- All features are scaled using `RobustScaler` before model training
- Feature importance is available from the trained models (Random Forest, Gradient Boosting)


