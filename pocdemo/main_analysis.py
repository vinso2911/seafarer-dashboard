"""
Main Data Analysis POC for Seafarer Employee Data
Analyzes health, work, and environmental data for 100 employees
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime, timedelta
import json
import warnings
warnings.filterwarnings('ignore')

# Set style
try:
    plt.style.use('seaborn-v0_8-darkgrid')
except:
    try:
        plt.style.use('seaborn-darkgrid')
    except:
        plt.style.use('ggplot')
sns.set_palette("husl")

class SeafarerDataAnalyzer:
    """Main class for analyzing seafarer employee data"""
    
    def __init__(self, data_dir='.'):
        self.data_dir = data_dir
        self.heartrate_df = None
        self.work_records_df = None
        self.step_df = None
        self.temperature_df = None
        self.humidity_df = None
        self.noise_df = None
        self.sleep_df = None
        self.merged_df = None
        self.employee_departments = None
        self.department_requirements = None
        self.shift_requirements = None
        
    def load_data(self):
        """Load all CSV data files"""
        print("Loading data files...")
        
        # Load heart rate data
        self.heartrate_df = pd.read_csv(f'{self.data_dir}/heartrate_data_nov2025.csv')
        self.heartrate_df['time_stamp'] = pd.to_datetime(self.heartrate_df['time_stamp'])
        
        # Load work records
        self.work_records_df = pd.read_csv(f'{self.data_dir}/work_records_nov2025.csv')
        self.work_records_df['start_time'] = pd.to_datetime(self.work_records_df['start_time'])
        self.work_records_df['end_time'] = pd.to_datetime(self.work_records_df['end_time'], errors='coerce')
        
        # Load step data
        self.step_df = pd.read_csv(f'{self.data_dir}/step_data_nov2025.csv')
        self.step_df['time_stamp'] = pd.to_datetime(self.step_df['time_stamp'])
        
        # Load temperature data
        self.temperature_df = pd.read_csv(f'{self.data_dir}/temperature_data_nov2025.csv')
        self.temperature_df['time_stamp'] = pd.to_datetime(self.temperature_df['time_stamp'])
        
        # Load humidity data
        self.humidity_df = pd.read_csv(f'{self.data_dir}/humidity_data_nov2025.csv')
        self.humidity_df['time_stamp'] = pd.to_datetime(self.humidity_df['time_stamp'])
        
        # Load noise data
        self.noise_df = pd.read_csv(f'{self.data_dir}/noise_data_nov2025.csv')
        self.noise_df['time_stamp'] = pd.to_datetime(self.noise_df['time_stamp'])
        # Parse JSON noise data
        self.noise_df['noise_dBA'] = self.noise_df['noise'].apply(
            lambda x: json.loads(x.replace("'", '"'))['dBA'] if pd.notna(x) and x != '' else np.nan
        )
        self.noise_df['noise_dBZ'] = self.noise_df['noise'].apply(
            lambda x: json.loads(x.replace("'", '"'))['dBZ'] if pd.notna(x) and x != '' else np.nan
        )
        
        # Load sleep data
        self.sleep_df = pd.read_csv(f'{self.data_dir}/synthetic_sleep_intervals_nov2025_multisegment.csv')
        self.sleep_df['start_time'] = pd.to_datetime(self.sleep_df['start_time'])
        self.sleep_df['end_time'] = pd.to_datetime(self.sleep_df['end_time'])
        self.sleep_df['date'] = pd.to_datetime(self.sleep_df['date'])
        
        print(f"✓ Heart rate records: {len(self.heartrate_df):,}")
        print(f"✓ Work records: {len(self.work_records_df):,}")
        print(f"✓ Step records: {len(self.step_df):,}")
        print(f"✓ Temperature records: {len(self.temperature_df):,}")
        print(f"✓ Humidity records: {len(self.humidity_df):,}")
        print(f"✓ Noise records: {len(self.noise_df):,}")
        print(f"✓ Sleep records: {len(self.sleep_df):,}")
        
        # Get unique employees
        unique_crew = set()
        for df in [self.heartrate_df, self.work_records_df, self.step_df, 
                   self.temperature_df, self.humidity_df, self.noise_df, self.sleep_df]:
            if 'crew_id' in df.columns:
                unique_crew.update(df['crew_id'].unique())
        
        print(f"\n✓ Total unique employees (crew): {len(unique_crew)}")
        return self
    
    def preprocess_data(self):
        """Preprocess and merge data"""
        print("\nPreprocessing data...")
        
        # Create daily aggregations for each employee
        daily_stats = []
        
        for crew_id in sorted(self.heartrate_df['crew_id'].unique()):
            # Heart rate stats
            hr_crew = self.heartrate_df[self.heartrate_df['crew_id'] == crew_id].copy()
            hr_crew['date'] = hr_crew['time_stamp'].dt.date
            
            hr_daily = hr_crew.groupby('date').agg({
                'heart_rate': ['mean', 'std', 'min', 'max', 'count']
            }).reset_index()
            hr_daily.columns = ['date', 'hr_mean', 'hr_std', 'hr_min', 'hr_max', 'hr_count']
            
            # Step stats
            step_crew = self.step_df[self.step_df['crew_id'] == crew_id].copy()
            step_crew['date'] = step_crew['time_stamp'].dt.date
            step_daily = step_crew.groupby('date')['step'].sum().reset_index()
            step_daily.columns = ['date', 'total_steps']
            
            # Temperature stats
            temp_crew = self.temperature_df[self.temperature_df['crew_id'] == crew_id].copy()
            temp_crew['date'] = temp_crew['time_stamp'].dt.date
            temp_daily = temp_crew.groupby('date')['temperature'].mean().reset_index()
            temp_daily.columns = ['date', 'avg_temperature']
            
            # Humidity stats
            hum_crew = self.humidity_df[self.humidity_df['crew_id'] == crew_id].copy()
            hum_crew['date'] = hum_crew['time_stamp'].dt.date
            hum_daily = hum_crew.groupby('date')['humidity'].mean().reset_index()
            hum_daily.columns = ['date', 'avg_humidity']
            
            # Noise stats
            noise_crew = self.noise_df[self.noise_df['crew_id'] == crew_id].copy()
            noise_crew['date'] = noise_crew['time_stamp'].dt.date
            noise_daily = noise_crew.groupby('date')['noise_dBA'].mean().reset_index()
            noise_daily.columns = ['date', 'avg_noise_dBA']
            
            # Sleep stats
            sleep_crew = self.sleep_df[self.sleep_df['crew_id'] == crew_id].copy()
            sleep_crew['date'] = sleep_crew['date'].dt.date
            sleep_daily = sleep_crew.groupby('date').agg({
                'duration_hours': 'sum',
                'sleep_type': lambda x: x.mode()[0] if len(x.mode()) > 0 else 'UNKNOWN'
            }).reset_index()
            sleep_daily.columns = ['date', 'total_sleep_hours', 'dominant_sleep_type']
            
            # Work stats
            work_crew = self.work_records_df[self.work_records_df['crew_id'] == crew_id].copy()
            work_crew['date'] = work_crew['start_time'].dt.date
            work_crew['work_duration'] = (work_crew['end_time'] - work_crew['start_time']).dt.total_seconds() / 3600
            work_daily = work_crew.groupby('date').agg({
                'work_duration': 'sum',
                'vessel_location': lambda x: x.mode()[0] if len(x.mode()) > 0 else 'UNKNOWN'
            }).reset_index()
            work_daily.columns = ['date', 'total_work_hours', 'primary_location']
            
            # Merge all daily stats
            daily_merged = hr_daily.copy()
            for df in [step_daily, temp_daily, hum_daily, noise_daily, sleep_daily, work_daily]:
                daily_merged = daily_merged.merge(df, on='date', how='outer')
            
            daily_merged['crew_id'] = crew_id
            daily_merged['date'] = pd.to_datetime(daily_merged['date'])
            daily_stats.append(daily_merged)
        
        self.merged_df = pd.concat(daily_stats, ignore_index=True)
        self.merged_df = self.merged_df.sort_values(['crew_id', 'date'])
        
        print(f"✓ Created merged dataset with {len(self.merged_df):,} daily records")
        print(f"✓ Date range: {self.merged_df['date'].min()} to {self.merged_df['date'].max()}")
        
        return self
    
    def assign_ages(self):
        """Assign ages to employees (25-55 years) and create age groups"""
        print("\nAssigning ages to employees...")
        
        # Get unique employees
        unique_employees = sorted(self.merged_df['crew_id'].unique())
        
        # Assign ages (25-55 years) with realistic distribution
        np.random.seed(42)  # For reproducibility
        age_assignments = []
        
        for emp_id in unique_employees:
            # Create realistic age distribution (more in middle ages)
            # Use beta distribution to create bell curve between 25-55
            age = int(25 + np.random.beta(2, 2) * 30)  # Beta distribution for realistic curve
            age = max(25, min(55, age))  # Ensure within range
            
            # Define age groups
            if age <= 30:
                age_group = '25-30'
            elif age <= 35:
                age_group = '31-35'
            elif age <= 40:
                age_group = '36-40'
            elif age <= 45:
                age_group = '41-45'
            elif age <= 50:
                age_group = '46-50'
            else:
                age_group = '51-55'
            
            age_assignments.append({
                'crew_id': emp_id,
                'age': age,
                'age_group': age_group
            })
        
        self.employee_ages = pd.DataFrame(age_assignments)
        
        # Merge age data into merged_df
        self.merged_df = self.merged_df.merge(self.employee_ages[['crew_id', 'age', 'age_group']], 
                                              on='crew_id', how='left')
        
        print(f"✓ Age distribution:")
        age_dist = self.employee_ages['age_group'].value_counts().sort_index()
        for age_group, count in age_dist.items():
            print(f"  • {age_group}: {count} employees")
        
        return self
    
    def assign_departments(self):
        """Assign employees to departments based on current distribution"""
        print("\nAssigning departments to employees...")
        
        # Define 4 departments for maritime/seafarer context
        departments = ['DECK_OPERATIONS', 'ENGINE_ROOM', 'NAVIGATION', 'GALLEY_CATERING']
        
        # Get unique employees
        unique_employees = sorted(self.merged_df['crew_id'].unique())
        
        # Assign departments (distribute evenly with some variation)
        np.random.seed(42)  # For reproducibility
        department_assignments = []
        
        for i, emp_id in enumerate(unique_employees):
            # Distribute employees across departments
            dept_idx = i % len(departments)
            # Add some randomness for more realistic distribution
            if np.random.random() < 0.2:  # 20% chance to shift
                dept_idx = (dept_idx + np.random.randint(1, len(departments))) % len(departments)
            department_assignments.append({
                'crew_id': emp_id,
                'current_department': departments[dept_idx]
            })
        
        self.employee_departments = pd.DataFrame(department_assignments)
        
        # Merge with age data if available
        if hasattr(self, 'employee_ages'):
            self.employee_departments = self.employee_departments.merge(
                self.employee_ages[['crew_id', 'age', 'age_group']], 
                on='crew_id', how='left'
            )
        
        # Define department health requirements
        # Each department has ideal ranges for health metrics
        self.department_requirements = {
            'DECK_OPERATIONS': {
                'description': 'Physical work on deck, requires good fitness',
                'hr_ideal_range': (70, 90),  # Moderate heart rate
                'steps_ideal_min': 8000,  # High activity
                'sleep_ideal_min': 6.0,  # Good sleep needed
                'work_hours_typical': (6, 10),  # Moderate to high
                'health_priority': 'fitness'  # Fitness is key
            },
            'ENGINE_ROOM': {
                'description': 'Technical work, requires stability and focus',
                'hr_ideal_range': (65, 85),  # Lower, more stable
                'steps_ideal_min': 5000,  # Moderate activity
                'sleep_ideal_min': 7.0,  # Better sleep for focus
                'work_hours_typical': (8, 12),  # Longer shifts
                'health_priority': 'stability'  # Stability and focus
            },
            'NAVIGATION': {
                'description': 'Bridge operations, requires alertness and low stress',
                'hr_ideal_range': (60, 80),  # Lower stress
                'steps_ideal_min': 4000,  # Lower activity OK
                'sleep_ideal_min': 7.5,  # Excellent sleep critical
                'work_hours_typical': (4, 8),  # Shorter, focused shifts
                'health_priority': 'alertness'  # Mental alertness
            },
            'GALLEY_CATERING': {
                'description': 'Kitchen and service, requires endurance',
                'hr_ideal_range': (75, 95),  # Can handle higher
                'steps_ideal_min': 6000,  # Moderate-high activity
                'sleep_ideal_min': 6.5,  # Adequate sleep
                'work_hours_typical': (6, 10),  # Variable shifts
                'health_priority': 'endurance'  # Physical endurance
            }
        }
        
        # Add department to merged_df
        self.merged_df = self.merged_df.merge(
            self.employee_departments, on='crew_id', how='left'
        )
        
        # Define shift requirements (3 shifts)
        # Adjusted thresholds for better distribution across shifts
        self.shift_requirements = {
            'MORNING': {
                'description': 'Morning shift (06:00-14:00), requires early risers with good morning energy',
                'ideal_sleep_end': (5, 8),  # Expanded: Should wake up between 5-8 AM (was 5-7)
                'hr_ideal_range': (65, 90),  # Expanded: Lower to moderate morning heart rate (was 65-85)
                'activity_preference': 'moderate',  # Moderate morning activity
                'alertness_priority': 'high'  # Need to be alert early
            },
            'AFTERNOON': {
                'description': 'Afternoon shift (14:00-22:00), requires sustained energy',
                'ideal_sleep_end': (6, 10),  # Expanded: Should wake up between 6-10 AM (was 7-9)
                'hr_ideal_range': (68, 92),  # Expanded: Moderate to higher heart rate (was 70-90)
                'activity_preference': 'high',  # Higher activity during day
                'alertness_priority': 'moderate'  # Moderate alertness
            },
            'NIGHT': {
                'description': 'Night shift (22:00-06:00), requires night owls with good night energy',
                'ideal_sleep_end': (8, 13),  # Expanded: Should wake up between 8 AM-1 PM (was 9-12)
                'hr_ideal_range': (70, 95),  # Expanded: Can handle higher heart rate (was 70-90)
                'activity_preference': 'moderate',  # Moderate night activity
                'alertness_priority': 'high'  # Need alertness at night
            }
        }
        
        print(f" Assigned {len(unique_employees)} employees to {len(departments)} departments")
        dept_counts = self.employee_departments['current_department'].value_counts()
        for dept, count in dept_counts.items():
            print(f"  • {dept}: {count} employees")
        
        print(f"\n Defined {len(self.shift_requirements)} shifts:")
        for shift, reqs in self.shift_requirements.items():
            print(f"  • {shift}: {reqs['description']}")
        
        return self
    
    def department_recommendation_system(self):
        """Recommend optimal departments for employees based on health metrics"""
        print("\nGenerating Department Recommendations...")
        
        # Calculate employee health profiles
        employee_profiles = self.merged_df.groupby('crew_id').agg({
            'hr_mean': 'mean',
            'hr_std': 'mean',
            'total_steps': 'mean',
            'total_sleep_hours': 'mean',
            'total_work_hours': 'mean',
            'avg_temperature': 'mean',
            'avg_humidity': 'mean',
            'avg_noise_dBA': 'mean'
        }).reset_index()
        
        # Fill NaN values with reasonable defaults for scoring
        employee_profiles['hr_std'] = employee_profiles['hr_std'].fillna(10)
        employee_profiles['hr_mean'] = employee_profiles['hr_mean'].fillna(employee_profiles['hr_mean'].median())
        employee_profiles['total_steps'] = employee_profiles['total_steps'].fillna(employee_profiles['total_steps'].median())
        employee_profiles['total_sleep_hours'] = employee_profiles['total_sleep_hours'].fillna(employee_profiles['total_sleep_hours'].median())
        
        employee_profiles = employee_profiles.merge(
            self.employee_departments, on='crew_id', how='left'
        )
        
        print(f"  Processing {len(employee_profiles)} employee profiles...")
        
        # First pass: Calculate all scores for all employees
        employee_scores = []
        
        for _, emp in employee_profiles.iterrows():
            # Handle missing values with defaults
            emp_hr = float(emp['hr_mean']) if pd.notna(emp['hr_mean']) else 85.0
            emp_steps = float(emp['total_steps']) if pd.notna(emp['total_steps']) else 6000.0
            emp_sleep = float(emp['total_sleep_hours']) if pd.notna(emp['total_sleep_hours']) else 6.0
            
            dept_scores = {}
            
            for dept_name, requirements in self.department_requirements.items():
                score = 0.0
                max_score = 0.0
                
                # Heart rate score (0-30 points)
                hr_min, hr_max = requirements['hr_ideal_range']
                hr_range = hr_max - hr_min
                # Use a more lenient penalty for small deviations, especially for stability/alertness departments
                if hr_min <= emp_hr <= hr_max:
                    hr_score = 30  # Perfect match
                elif emp_hr < hr_min:
                    # More lenient penalty for being slightly below
                    deviation = hr_min - emp_hr
                    if deviation <= 5:  # Small deviation (within 5 bpm)
                        hr_score = 30 * (1 - deviation / 15)  # Less penalty
                    else:
                        hr_score = 30 * (1 - (hr_min - emp_hr) / 20)  # Standard penalty
                else:
                    # More lenient penalty for being slightly above, especially for stability departments
                    deviation = emp_hr - hr_max
                    if requirements['health_priority'] in ['stability', 'alertness']:
                        # For stability-focused departments, be more lenient with small HR deviations
                        if deviation <= 5:  # Small deviation (within 5 bpm)
                            hr_score = 30 * (1 - deviation / 25)  # Much less penalty
                        else:
                            hr_score = 30 * (1 - (emp_hr - hr_max) / 20)  # Standard penalty
                    else:
                        hr_score = 30 * (1 - (emp_hr - hr_max) / 20)  # Standard penalty
                hr_score = max(0, min(30, hr_score))
                score += hr_score
                max_score += 30
                
                # Steps score (0-25 points)
                steps_min = requirements['steps_ideal_min']
                if emp_steps >= steps_min:
                    steps_score = 25  # Meets requirement
                else:
                    steps_score = 25 * (emp_steps / steps_min)  # Proportional
                steps_score = max(0, min(25, steps_score))
                score += steps_score
                max_score += 25
                
                # Sleep score (0-25 points) - more lenient for small deviations
                sleep_min = requirements['sleep_ideal_min']
                if emp_sleep >= sleep_min:
                    sleep_score = 25  # Meets requirement
                else:
                    deviation = sleep_min - emp_sleep
                    # More lenient penalty for small sleep deviations (within 0.5h)
                    if deviation <= 0.5 and requirements['health_priority'] in ['stability', 'alertness']:
                        sleep_score = 25 * (1 - deviation / 2)  # Less penalty for small deviation
                    else:
                        sleep_score = 25 * (emp_sleep / sleep_min)  # Proportional
                sleep_score = max(0, min(25, sleep_score))
                score += sleep_score
                max_score += 25
                
                # Health stability score (0-20 points) - based on HR std
                hr_std = emp.get('hr_std', 10)
                if requirements['health_priority'] == 'stability' or requirements['health_priority'] == 'alertness':
                    # Lower std is better for these departments
                    stability_score = 20 * (1 - min(hr_std / 15, 1))
                else:
                    # Some variation is OK for fitness/endurance
                    stability_score = 20 * (1 - min(abs(hr_std - 8) / 10, 1))
                stability_score = max(0, min(20, stability_score))
                score += stability_score
                max_score += 20
                
                # Bonus for stability-focused departments when employee has good overall health
                # This helps prioritize ENGINE_ROOM/NAVIGATION for employees with good metrics
                if requirements['health_priority'] in ['stability', 'alertness']:
                    # Check if employee has good overall health (all metrics are reasonable)
                    hr_reasonable = 60 <= emp_hr <= 100
                    sleep_reasonable = emp_sleep >= 6.0
                    steps_reasonable = emp_steps >= 4000
                    
                    # If all metrics are reasonable, give a bonus (up to 5 points)
                    if hr_reasonable and sleep_reasonable and steps_reasonable:
                        # Calculate bonus based on how close they are to ideal
                        hr_bonus = 0
                        if hr_min <= emp_hr <= hr_max:
                            hr_bonus = 2.5  # Perfect HR match
                        elif abs(emp_hr - hr_max) <= 5 or abs(emp_hr - hr_min) <= 5:
                            hr_bonus = 1.5  # Close to ideal
                        
                        sleep_bonus = 0
                        if emp_sleep >= sleep_min:
                            sleep_bonus = 2.5  # Meets requirement
                        elif (sleep_min - emp_sleep) <= 0.5:
                            sleep_bonus = 1.5  # Close to requirement
                        
                        bonus = hr_bonus + sleep_bonus
                        score += bonus
                        max_score += 5  # Add to max_score to normalize properly
                
                # Normalize to 0-100
                normalized_score = (score / max_score) * 100
                dept_scores[dept_name] = normalized_score
            
            # Store scores for clustering
            employee_scores.append({
                'crew_id': emp['crew_id'],
                'current_department': emp['current_department'],
                'dept_scores': dept_scores.copy(),
                'hr_mean': emp_hr,
                'total_steps': emp_steps,
                'total_sleep_hours': emp_sleep,
                'total_work_hours': float(emp.get('total_work_hours', 0)) if pd.notna(emp.get('total_work_hours')) else 0
            })
        
        # Second pass: Apply clustering to distribute recommendations evenly
        dept_counts = {dept: 0 for dept in self.department_requirements.keys()}
        total_employees = len(employee_scores)
        target_per_dept = total_employees / len(self.department_requirements)
        max_per_dept = int(target_per_dept) + 2
        min_per_dept = max(1, int(target_per_dept) - 2)
        
        # Sort employees by score variance (easier to balance those with similar scores)
        employee_scores_sorted = sorted(employee_scores, 
                                       key=lambda x: max(x['dept_scores'].values()) - min(x['dept_scores'].values()))
        
        recommendations = []
        
        for emp_data in employee_scores_sorted:
            dept_scores = emp_data['dept_scores']
            
            # Calculate balance bonuses for clustering
            balance_bonus_dept = {}
            
            for dept, score in dept_scores.items():
                current_count = dept_counts[dept]
                
                # If department is at or above max quota, heavily penalize it
                if current_count >= max_per_dept:
                    balance_bonus_dept[dept] = -50.0  # Heavy penalty
                # If department is below minimum, heavily favor it
                elif current_count < min_per_dept:
                    shortage = min_per_dept - current_count
                    balance_bonus_dept[dept] = 30.0 + (shortage * 10.0)  # Strong bonus
                # If department is in acceptable range but below target, give moderate bonus
                elif current_count < target_per_dept:
                    shortage = target_per_dept - current_count
                    balance_bonus_dept[dept] = shortage * 3.0  # Moderate bonus
                # If department is above target but below max, small penalty
                else:
                    excess = current_count - target_per_dept
                    balance_bonus_dept[dept] = -excess * 2.0  # Small penalty
            
            # Apply bonuses to scores
            adjusted_dept_scores = {}
            for dept, score in dept_scores.items():
                adjusted_dept_scores[dept] = score + balance_bonus_dept[dept]
            
            # Find best department with clustering
            # Exclude departments at max quota unless all are at max
            available_depts = {k: v for k, v in adjusted_dept_scores.items() 
                             if dept_counts[k] < max_per_dept or all(c >= max_per_dept for c in dept_counts.values())}
            
            if available_depts:
                best_dept = max(available_depts.items(), key=lambda x: x[1])[0]
            else:
                best_dept = max(adjusted_dept_scores.items(), key=lambda x: x[1])[0]
            
            best_score = dept_scores[best_dept]  # Use original score for display
            
            # Update counts
            dept_counts[best_dept] += 1
            
            # Generate reasons for recommendation
            best_dept_reqs = self.department_requirements[best_dept]
            reasons = []
            
            # Check heart rate
            hr_min, hr_max = best_dept_reqs['hr_ideal_range']
            if emp_data['hr_mean'] < hr_min:
                reasons.append(f"Low HR ({emp_data['hr_mean']:.1f} bpm, ideal: {hr_min}-{hr_max})")
            elif emp_data['hr_mean'] > hr_max:
                reasons.append(f"High HR ({emp_data['hr_mean']:.1f} bpm, ideal: {hr_min}-{hr_max})")
            else:
                reasons.append(f"Optimal HR ({emp_data['hr_mean']:.1f} bpm)")
            
            # Check sleep
            sleep_min = best_dept_reqs['sleep_ideal_min']
            if emp_data['total_sleep_hours'] < sleep_min:
                reasons.append(f"Insufficient sleep ({emp_data['total_sleep_hours']:.1f}h, need: {sleep_min}h+)")
            else:
                reasons.append(f"Good sleep ({emp_data['total_sleep_hours']:.1f}h)")
            
            # Check steps/activity
            steps_min = best_dept_reqs['steps_ideal_min']
            if emp_data['total_steps'] < steps_min:
                reasons.append(f"Low activity ({emp_data['total_steps']:.0f} steps, need: {steps_min:.0f}+)")
            else:
                reasons.append(f"Good activity ({emp_data['total_steps']:.0f} steps)")
            
            # Check work hours
            if emp_data['total_work_hours'] > 10:
                reasons.append(f"Heavy workload ({emp_data['total_work_hours']:.1f}h/day)")
            elif emp_data['total_work_hours'] > 0:
                reasons.append(f"Normal workload ({emp_data['total_work_hours']:.1f}h/day)")
            
            recommendation_reason = " | ".join(reasons)
            
            recommendations.append({
                'crew_id': emp_data['crew_id'],
                'current_department': emp_data['current_department'],
                'recommended_department': best_dept,
                'recommendation_score': round(best_score, 2),
                'recommendation_reason': recommendation_reason,
                'all_scores': dept_scores,
                'hr_mean': round(emp_data['hr_mean'], 2),
                'total_steps': round(emp_data['total_steps'], 0),
                'total_sleep_hours': round(emp_data['total_sleep_hours'], 2)
            })
        
        recommendations_df = pd.DataFrame(recommendations)
        
        # Expand all_scores into separate columns
        for dept in self.department_requirements.keys():
            recommendations_df[f'{dept}_score'] = recommendations_df['all_scores'].apply(
                lambda x: round(x.get(dept, 0), 2)
            )
        
        # Drop the all_scores column
        recommendations_df = recommendations_df.drop('all_scores', axis=1)
        
        # Save recommendations
        recommendations_df.to_csv('analysis_output/department_recommendations.csv', index=False)
        
        # Analysis
        same_dept = recommendations_df[
            recommendations_df['current_department'] == recommendations_df['recommended_department']
        ]
        different_dept = recommendations_df[
            recommendations_df['current_department'] != recommendations_df['recommended_department']
        ]
        
        print(f"\n✓ Recommendation Analysis:")
        print(f"  • Employees well-placed (same department): {len(same_dept)} ({len(same_dept)/len(recommendations_df)*100:.1f}%)")
        print(f"  • Employees needing reassignment: {len(different_dept)} ({len(different_dept)/len(recommendations_df)*100:.1f}%)")
        print(f"  • Average recommendation score: {recommendations_df['recommendation_score'].mean():.2f}")
        
        # Department-wise recommendations
        print(f"\n Recommendations by Department:")
        for dept in self.department_requirements.keys():
            dept_recs = recommendations_df[recommendations_df['recommended_department'] == dept]
            current_in_dept = recommendations_df[recommendations_df['current_department'] == dept]
            print(f"  • {dept}:")
            print(f"    - Currently assigned: {len(current_in_dept)}")
            print(f"    - Recommended: {len(dept_recs)}")
            if len(dept_recs) > 0:
                avg_score = recommendations_df[f'{dept}_score'].mean()  # Use all employees' scores for this dept
                print(f"    - Avg score (all employees): {avg_score:.2f}")
                print(f"    - Avg score (recommended): {dept_recs[f'{dept}_score'].mean():.2f}")
            else:
                avg_score = recommendations_df[f'{dept}_score'].mean()  # Still show overall avg
                print(f"    - Avg score (all employees): {avg_score:.2f}")
                print(f"    - Avg score (recommended): N/A (no employees recommended)")
        
        # Save detailed analysis
        self.save_recommendation_analysis(recommendations_df)
        
        return recommendations_df
    
    def save_recommendation_analysis(self, recommendations_df):
        """Save detailed recommendation analysis and visualizations"""
        import os
        os.makedirs('analysis_output', exist_ok=True)
        
        # 1. Visualization: Current vs Recommended Departments
        fig, axes = plt.subplots(2, 2, figsize=(16, 12))
        
        # Current department distribution
        current_counts = recommendations_df['current_department'].value_counts()
        axes[0, 0].bar(current_counts.index, current_counts.values, color='steelblue', alpha=0.7)
        axes[0, 0].set_title('Current Department Distribution', fontweight='bold', fontsize=12)
        axes[0, 0].set_xlabel('Department')
        axes[0, 0].set_ylabel('Number of Employees')
        axes[0, 0].tick_params(axis='x', rotation=45)
        axes[0, 0].grid(True, alpha=0.3, axis='y')
        
        # Recommended department distribution
        rec_counts = recommendations_df['recommended_department'].value_counts()
        axes[0, 1].bar(rec_counts.index, rec_counts.values, color='forestgreen', alpha=0.7)
        axes[0, 1].set_title('Recommended Department Distribution', fontweight='bold', fontsize=12)
        axes[0, 1].set_xlabel('Department')
        axes[0, 1].set_ylabel('Number of Employees')
        axes[0, 1].tick_params(axis='x', rotation=45)
        axes[0, 1].grid(True, alpha=0.3, axis='y')
        
        # Recommendation scores distribution
        axes[1, 0].hist(recommendations_df['recommendation_score'], bins=20, 
                       edgecolor='black', color='coral', alpha=0.7)
        axes[1, 0].set_title('Recommendation Score Distribution', fontweight='bold', fontsize=12)
        axes[1, 0].set_xlabel('Recommendation Score (0-100)')
        axes[1, 0].set_ylabel('Number of Employees')
        axes[1, 0].axvline(recommendations_df['recommendation_score'].mean(), 
                          color='red', linestyle='--', linewidth=2, label='Mean')
        axes[1, 0].legend()
        axes[1, 0].grid(True, alpha=0.3, axis='y')
        
        # Department scores comparison
        dept_scores = []
        dept_names = []
        for dept in self.department_requirements.keys():
            dept_scores.append(recommendations_df[f'{dept}_score'].mean())
            dept_names.append(dept.replace('_', '\n'))
        
        axes[1, 1].bar(range(len(dept_names)), dept_scores, color='mediumpurple', alpha=0.7)
        axes[1, 1].set_xticks(range(len(dept_names)))
        axes[1, 1].set_xticklabels(dept_names, fontsize=9)
        axes[1, 1].set_title('Average Department Suitability Scores', fontweight='bold', fontsize=12)
        axes[1, 1].set_ylabel('Average Score')
        axes[1, 1].grid(True, alpha=0.3, axis='y')
        
        plt.tight_layout()
        plt.savefig('analysis_output/department_recommendations.png', dpi=300, bbox_inches='tight')
        print("✓ Saved: department_recommendations.png")
        
        # 2. Health metrics by department
        fig, axes = plt.subplots(2, 2, figsize=(16, 12))
        
        # Heart rate by department
        hr_by_dept = recommendations_df.groupby('recommended_department')['hr_mean'].mean().sort_values()
        axes[0, 0].barh(range(len(hr_by_dept)), hr_by_dept.values, color='crimson', alpha=0.7)
        axes[0, 0].set_yticks(range(len(hr_by_dept)))
        axes[0, 0].set_yticklabels([d.replace('_', ' ') for d in hr_by_dept.index])
        axes[0, 0].set_xlabel('Average Heart Rate (bpm)')
        axes[0, 0].set_title('Average Heart Rate by Recommended Department', fontweight='bold')
        axes[0, 0].grid(True, alpha=0.3, axis='x')
        
        # Steps by department
        steps_by_dept = recommendations_df.groupby('recommended_department')['total_steps'].mean().sort_values()
        axes[0, 1].barh(range(len(steps_by_dept)), steps_by_dept.values, color='green', alpha=0.7)
        axes[0, 1].set_yticks(range(len(steps_by_dept)))
        axes[0, 1].set_yticklabels([d.replace('_', ' ') for d in steps_by_dept.index])
        axes[0, 1].set_xlabel('Average Daily Steps')
        axes[0, 1].set_title('Average Steps by Recommended Department', fontweight='bold')
        axes[0, 1].grid(True, alpha=0.3, axis='x')
        
        # Sleep by department
        sleep_by_dept = recommendations_df.groupby('recommended_department')['total_sleep_hours'].mean().sort_values()
        axes[1, 0].barh(range(len(sleep_by_dept)), sleep_by_dept.values, color='purple', alpha=0.7)
        axes[1, 0].set_yticks(range(len(sleep_by_dept)))
        axes[1, 0].set_yticklabels([d.replace('_', ' ') for d in sleep_by_dept.index])
        axes[1, 0].set_xlabel('Average Sleep Hours')
        axes[1, 0].set_title('Average Sleep Hours by Recommended Department', fontweight='bold')
        axes[1, 0].grid(True, alpha=0.3, axis='x')
        
        # Recommendation score by current department
        score_by_current = recommendations_df.groupby('current_department')['recommendation_score'].mean().sort_values()
        axes[1, 1].bar(range(len(score_by_current)), score_by_current.values, 
                      color='orange', alpha=0.7)
        axes[1, 1].set_xticks(range(len(score_by_current)))
        axes[1, 1].set_xticklabels([d.replace('_', '\n') for d in score_by_current.index], fontsize=9)
        axes[1, 1].set_ylabel('Average Recommendation Score')
        axes[1, 1].set_title('Recommendation Score by Current Department', fontweight='bold')
        axes[1, 1].grid(True, alpha=0.3, axis='y')
        
        plt.tight_layout()
        plt.savefig('analysis_output/department_health_analysis.png', dpi=300, bbox_inches='tight')
        print("✓ Saved: department_health_analysis.png")
        
        # 3. Generate recommendation report
        report_lines = []
        report_lines.append("=" * 80)
        report_lines.append("DEPARTMENT RECOMMENDATION SYSTEM - DETAILED REPORT")
        report_lines.append("=" * 80)
        report_lines.append("")
        
        report_lines.append("DEPARTMENT REQUIREMENTS:")
        report_lines.append("-" * 80)
        for dept, reqs in self.department_requirements.items():
            report_lines.append(f"\n{dept.replace('_', ' ').title()}:")
            report_lines.append(f"  Description: {reqs['description']}")
            report_lines.append(f"  Ideal Heart Rate: {reqs['hr_ideal_range'][0]}-{reqs['hr_ideal_range'][1]} bpm")
            report_lines.append(f"  Minimum Steps: {reqs['steps_ideal_min']:,} steps/day")
            report_lines.append(f"  Minimum Sleep: {reqs['sleep_ideal_min']} hours/day")
            report_lines.append(f"  Health Priority: {reqs['health_priority'].title()}")
        
        report_lines.append("\n" + "=" * 80)
        report_lines.append("TOP 10 EMPLOYEES NEEDING REASSIGNMENT")
        report_lines.append("=" * 80)
        reassign = recommendations_df[
            recommendations_df['current_department'] != recommendations_df['recommended_department']
        ].nlargest(10, 'recommendation_score')
        
        for idx, (_, emp) in enumerate(reassign.iterrows(), 1):
            report_lines.append(f"\n{idx}. {emp['crew_id']}")
            report_lines.append(f"   Current: {emp['current_department'].replace('_', ' ')}")
            report_lines.append(f"   Recommended: {emp['recommended_department'].replace('_', ' ')}")
            report_lines.append(f"   Score: {emp['recommendation_score']:.2f}")
            report_lines.append(f"   Health: HR={emp['hr_mean']:.1f} bpm, Steps={emp['total_steps']:.0f}, Sleep={emp['total_sleep_hours']:.1f}h")
        
        report_lines.append("\n" + "=" * 80)
        report_lines.append("DEPARTMENT-WISE RECOMMENDATIONS")
        report_lines.append("=" * 80)
        
        for dept in self.department_requirements.keys():
            dept_emps = recommendations_df[recommendations_df['recommended_department'] == dept]
            report_lines.append(f"\n{dept.replace('_', ' ').title()} ({len(dept_emps)} employees recommended):")
            if len(dept_emps) > 0:
                top_5 = dept_emps.nlargest(min(5, len(dept_emps)), f'{dept}_score')
                for idx, (_, emp) in enumerate(top_5.iterrows(), 1):
                    report_lines.append(f"  {idx}. {emp['crew_id']} (Score: {emp[f'{dept}_score']:.2f}, "
                                      f"Current: {emp['current_department'].replace('_', ' ')})")
            else:
                # Show top 5 employees with highest scores for this department even if not recommended
                top_5_all = recommendations_df.nlargest(5, f'{dept}_score')
                report_lines.append(f"  (No employees recommended. Top 5 by suitability score:)")
                for idx, (_, emp) in enumerate(top_5_all.iterrows(), 1):
                    report_lines.append(f"  {idx}. {emp['crew_id']} (Score: {emp[f'{dept}_score']:.2f}, "
                                      f"Current: {emp['current_department'].replace('_', ' ')}, "
                                      f"Recommended: {emp['recommended_department'].replace('_', ' ')})")
        
        report_text = "\n".join(report_lines)
        with open('analysis_output/department_recommendation_report.txt', 'w') as f:
            f.write(report_text)
        
        print("✓ Saved: department_recommendation_report.txt")
    
    def exploratory_data_analysis(self):
        """Perform exploratory data analysis"""
        print("\nPerforming Exploratory Data Analysis...")
        
        # Create output directory
        import os
        os.makedirs('analysis_output', exist_ok=True)
        
        # 1. Basic Statistics
        print("\n1. Basic Statistics Summary")
        summary_stats = self.merged_df.groupby('crew_id').agg({
            'hr_mean': ['mean', 'std'],
            'total_steps': ['mean', 'sum'],
            'total_sleep_hours': 'mean',
            'total_work_hours': 'mean',
            'avg_temperature': 'mean',
            'avg_humidity': 'mean',
            'avg_noise_dBA': 'mean'
        }).round(2)
        
        print(summary_stats.head(10))
        summary_stats.to_csv('analysis_output/employee_summary_stats.csv')
        
        # 2. Health Metrics Distribution
        fig, axes = plt.subplots(2, 3, figsize=(18, 12))
        
        # Heart rate distribution
        axes[0, 0].hist(self.merged_df['hr_mean'].dropna(), bins=50, edgecolor='black')
        axes[0, 0].set_title('Heart Rate Distribution (Mean)', fontsize=12, fontweight='bold')
        axes[0, 0].set_xlabel('Heart Rate (bpm)')
        axes[0, 0].set_ylabel('Frequency')
        
        # Steps distribution
        axes[0, 1].hist(self.merged_df['total_steps'].dropna(), bins=50, edgecolor='black', color='green')
        axes[0, 1].set_title('Daily Steps Distribution', fontsize=12, fontweight='bold')
        axes[0, 1].set_xlabel('Total Steps')
        axes[0, 1].set_ylabel('Frequency')
        
        # Sleep hours distribution
        axes[0, 2].hist(self.merged_df['total_sleep_hours'].dropna(), bins=50, edgecolor='black', color='purple')
        axes[0, 2].set_title('Sleep Hours Distribution', fontsize=12, fontweight='bold')
        axes[0, 2].set_xlabel('Total Sleep Hours')
        axes[0, 2].set_ylabel('Frequency')
        
        # Work hours distribution
        axes[1, 0].hist(self.merged_df['total_work_hours'].dropna(), bins=50, edgecolor='black', color='orange')
        axes[1, 0].set_title('Work Hours Distribution', fontsize=12, fontweight='bold')
        axes[1, 0].set_xlabel('Total Work Hours')
        axes[1, 0].set_ylabel('Frequency')
        
        # Temperature distribution
        axes[1, 1].hist(self.merged_df['avg_temperature'].dropna(), bins=50, edgecolor='black', color='red')
        axes[1, 1].set_title('Temperature Distribution', fontsize=12, fontweight='bold')
        axes[1, 1].set_xlabel('Average Temperature (°C)')
        axes[1, 1].set_ylabel('Frequency')
        
        # Noise distribution
        axes[1, 2].hist(self.merged_df['avg_noise_dBA'].dropna(), bins=50, edgecolor='black', color='brown')
        axes[1, 2].set_title('Noise Level Distribution', fontsize=12, fontweight='bold')
        axes[1, 2].set_xlabel('Average Noise (dBA)')
        axes[1, 2].set_ylabel('Frequency')
        
        plt.tight_layout()
        plt.savefig('analysis_output/health_metrics_distribution.png', dpi=300, bbox_inches='tight')
        print("✓ Saved: health_metrics_distribution.png")
        
        # 3. Correlation Analysis
        numeric_cols = ['hr_mean', 'total_steps', 'total_sleep_hours', 'total_work_hours',
                       'avg_temperature', 'avg_humidity', 'avg_noise_dBA']
        corr_matrix = self.merged_df[numeric_cols].corr()
        
        plt.figure(figsize=(12, 10))
        sns.heatmap(corr_matrix, annot=True, fmt='.2f', cmap='coolwarm', center=0,
                   square=True, linewidths=1, cbar_kws={"shrink": 0.8})
        plt.title('Correlation Matrix of Health and Environmental Metrics', 
                 fontsize=14, fontweight='bold', pad=20)
        plt.tight_layout()
        plt.savefig('analysis_output/correlation_matrix.png', dpi=300, bbox_inches='tight')
        print("✓ Saved: correlation_matrix.png")
        
        # 4. Time Series Trends
        fig, axes = plt.subplots(3, 1, figsize=(16, 12))
        
        # Aggregate by date across all employees
        daily_agg = self.merged_df.groupby('date').agg({
            'hr_mean': 'mean',
            'total_steps': 'mean',
            'total_sleep_hours': 'mean'
        }).reset_index()
        
        axes[0].plot(daily_agg['date'], daily_agg['hr_mean'], linewidth=2, color='red')
        axes[0].set_title('Average Heart Rate Trend (All Employees)', fontsize=12, fontweight='bold')
        axes[0].set_xlabel('Date')
        axes[0].set_ylabel('Heart Rate (bpm)')
        axes[0].grid(True, alpha=0.3)
        
        axes[1].plot(daily_agg['date'], daily_agg['total_steps'], linewidth=2, color='green')
        axes[1].set_title('Average Daily Steps Trend (All Employees)', fontsize=12, fontweight='bold')
        axes[1].set_xlabel('Date')
        axes[1].set_ylabel('Steps')
        axes[1].grid(True, alpha=0.3)
        
        axes[2].plot(daily_agg['date'], daily_agg['total_sleep_hours'], linewidth=2, color='purple')
        axes[2].set_title('Average Sleep Hours Trend (All Employees)', fontsize=12, fontweight='bold')
        axes[2].set_xlabel('Date')
        axes[2].set_ylabel('Sleep Hours')
        axes[2].grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig('analysis_output/time_series_trends.png', dpi=300, bbox_inches='tight')
        print("✓ Saved: time_series_trends.png")
        
        return self
    
    def advanced_feature_engineering(self, df):
        """Create advanced features for better model accuracy"""
        df = df.copy()
        
        # Basic temporal features
        df['day_of_week'] = df['date'].dt.dayofweek
        df['is_weekend'] = df['day_of_week'].isin([5, 6]).astype(int)
        df['day_of_month'] = df['date'].dt.day
        df['month'] = df['date'].dt.month
        
        # Employee-level aggregations (rolling features)
        for crew_id in df['crew_id'].unique():
            crew_mask = df['crew_id'] == crew_id
            crew_data = df[crew_mask].sort_values('date')
            
            # Rolling averages (last 3 days)
            for col in ['hr_mean', 'total_steps', 'total_sleep_hours', 'total_work_hours']:
                if col in crew_data.columns:
                    df.loc[crew_mask, f'{col}_rolling_3d'] = crew_data[col].rolling(window=3, min_periods=1).mean().values
                    df.loc[crew_mask, f'{col}_rolling_7d'] = crew_data[col].rolling(window=7, min_periods=1).mean().values
            
            # Lag features (previous day values)
            for col in ['hr_mean', 'total_steps', 'total_sleep_hours']:
                if col in crew_data.columns:
                    df.loc[crew_mask, f'{col}_lag1'] = crew_data[col].shift(1).fillna(crew_data[col].mean()).values
        
        # Interaction features
        df['steps_sleep_ratio'] = df['total_steps'] / (df['total_sleep_hours'] + 1)
        df['work_sleep_ratio'] = df['total_work_hours'] / (df['total_sleep_hours'] + 1)
        df['hr_steps_interaction'] = df['hr_mean'] * df['total_steps'] / 1000
        df['temp_humidity_interaction'] = df['avg_temperature'] * df['avg_humidity'] / 100
        
        # Health score features
        df['activity_level'] = pd.cut(df['total_steps'], 
                                      bins=[0, 3000, 6000, 9000, float('inf')],
                                      labels=[0, 1, 2, 3]).astype(int)
        df['sleep_quality'] = pd.cut(df['total_sleep_hours'],
                                     bins=[0, 5, 6, 7, 8, float('inf')],
                                     labels=[0, 1, 2, 3, 4]).astype(int)
        
        # Environmental stress index
        df['env_stress'] = (
            (df['avg_temperature'] - 25) ** 2 / 100 +
            (df['avg_humidity'] - 60) ** 2 / 100 +
            (df['avg_noise_dBA'] - 50) ** 2 / 100
        )
        
        # Fill remaining NaN values
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        df[numeric_cols] = df[numeric_cols].fillna(df[numeric_cols].median())
        
        return df
    
    def statistical_modeling(self):
        """Perform statistical modeling and analysis with improved accuracy"""
        print("\nPerforming Advanced Statistical Modeling...")
        
        from scipy import stats
        from sklearn.model_selection import train_test_split, cross_val_score, RandomizedSearchCV, KFold
        from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor, VotingRegressor
        from sklearn.linear_model import LinearRegression, Ridge, Lasso
        from sklearn.preprocessing import StandardScaler, RobustScaler
        from sklearn.metrics import r2_score, mean_squared_error, mean_absolute_error, make_scorer
        from sklearn.pipeline import Pipeline
        import time
        
        # Prepare data for modeling
        model_df = self.merged_df.copy()
        model_df = model_df.dropna(subset=['hr_mean', 'total_steps', 'total_sleep_hours'])
        
        # Advanced feature engineering
        print("  Creating advanced features...")
        model_df = self.advanced_feature_engineering(model_df)
        
        # Model 1: Predict Heart Rate from other factors (IMPROVED)
        print("\n1. Heart Rate Prediction Model (Enhanced)")
        
        # Select comprehensive features
        feature_candidates = [
            'total_steps', 'total_sleep_hours', 'total_work_hours',
            'avg_temperature', 'avg_humidity', 'avg_noise_dBA',
            'is_weekend', 'day_of_week', 'day_of_month',
            'hr_mean_rolling_3d', 'hr_mean_rolling_7d', 'hr_mean_lag1',
            'total_steps_rolling_3d', 'total_sleep_hours_rolling_3d',
            'steps_sleep_ratio', 'work_sleep_ratio',
            'hr_steps_interaction', 'temp_humidity_interaction',
            'activity_level', 'sleep_quality', 'env_stress'
        ]
        
        # Only use features that exist in the dataframe
        features_hr = [f for f in feature_candidates if f in model_df.columns]
        X_hr = model_df[features_hr]
        y_hr = model_df['hr_mean']
        
        # Remove any remaining NaN
        valid_mask = ~(X_hr.isna().any(axis=1) | y_hr.isna())
        X_hr = X_hr[valid_mask]
        y_hr = y_hr[valid_mask]
        
        X_train, X_test, y_train, y_test = train_test_split(
            X_hr, y_hr, test_size=0.2, random_state=42, stratify=None
        )
        
        # Scale features for better performance
        scaler = RobustScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        X_test_scaled = scaler.transform(X_test)
        
        print(f"   Training with {len(features_hr)} features on {len(X_train)} samples...")
        
        # Hyperparameter tuning for Random Forest (using RandomizedSearchCV for speed)
        print("   Tuning Random Forest hyperparameters...")
        print("   (Testing 6 random combinations with 2-fold CV - should take ~30-60 seconds)")
        start_time = time.time()
        
        rf_param_dist = {
            'n_estimators': [100, 150, 200],
            'max_depth': [15, 20, None],
            'min_samples_split': [2, 5],
            'min_samples_leaf': [1, 2]
        }
        
        rf_base = RandomForestRegressor(random_state=42, n_jobs=-1)
        # Use RandomizedSearchCV with fewer iterations for speed (6 iterations, 2-fold CV = 12 fits)
        rf_grid = RandomizedSearchCV(
            rf_base, rf_param_dist, n_iter=6, cv=2, 
            scoring='r2', n_jobs=-1, verbose=2, random_state=42
        )
        print("   Starting Random Forest tuning...")
        rf_grid.fit(X_train_scaled, y_train)
        rf_hr = rf_grid.best_estimator_
        elapsed = time.time() - start_time
        print(f"   ✓ Random Forest tuned in {elapsed:.1f}s")
        print(f"   Best params: {rf_grid.best_params_}")
        
        # Gradient Boosting (faster tuning)
        print("\n   Training Gradient Boosting model...")
        print("   (Testing 5 random combinations with 2-fold CV - should take ~20-40 seconds)")
        start_time = time.time()
        gb_param_dist = {
            'n_estimators': [100, 150],
            'max_depth': [3, 5],
            'learning_rate': [0.05, 0.1, 0.15]
        }
        gb_base = GradientBoostingRegressor(random_state=42)
        gb_grid = RandomizedSearchCV(
            gb_base, gb_param_dist, n_iter=5, cv=2,
            scoring='r2', n_jobs=-1, verbose=2, random_state=42
        )
        print("   Starting Gradient Boosting tuning...")
        gb_grid.fit(X_train_scaled, y_train)
        gb_hr = gb_grid.best_estimator_
        elapsed = time.time() - start_time
        print(f"   ✓ Gradient Boosting tuned in {elapsed:.1f}s")
        print(f"   Best params: {gb_grid.best_params_}")
        
        # Ensemble: Voting Regressor
        print("   Creating ensemble model...")
        ensemble_hr = VotingRegressor([
            ('rf', rf_hr),
            ('gb', gb_hr)
        ])
        ensemble_hr.fit(X_train_scaled, y_train)
        
        # Evaluate all models
        models = {
            'Random Forest (Tuned)': rf_hr,
            'Gradient Boosting (Tuned)': gb_hr,
            'Ensemble (RF + GB)': ensemble_hr
        }
        
        results = []
        best_model = None
        best_score = -np.inf
        
        for name, model in models.items():
            y_pred = model.predict(X_test_scaled)
            r2 = r2_score(y_test, y_pred)
            rmse = np.sqrt(mean_squared_error(y_test, y_pred))
            mae = mean_absolute_error(y_test, y_pred)
            
            # Cross-validation score
            cv_scores = cross_val_score(model, X_train_scaled, y_train, cv=5, scoring='r2')
            
            results.append({
                'model': name,
                'r2': r2,
                'rmse': rmse,
                'mae': mae,
                'cv_r2_mean': cv_scores.mean(),
                'cv_r2_std': cv_scores.std()
            })
            
            if r2 > best_score:
                best_score = r2
                best_model = (name, model, y_pred)
            
            print(f"   {name}:")
            print(f"      R²: {r2:.4f}, RMSE: {rmse:.2f}, MAE: {mae:.2f}")
            print(f"      CV R²: {cv_scores.mean():.4f} (±{cv_scores.std():.4f})")
        
        # Use best model for final predictions
        best_name, best_model_obj, y_pred_best = best_model
        print(f"\n   ✓ Best Model: {best_name} (R² = {best_score:.4f})")
        
        # Feature importance from best model
        if hasattr(best_model_obj, 'feature_importances_'):
            feature_importance = pd.DataFrame({
                'feature': features_hr,
                'importance': best_model_obj.feature_importances_
            }).sort_values('importance', ascending=False)
        elif hasattr(best_model_obj, 'named_estimators_'):
            # For ensemble, use average importance
            importances = []
            for est_name, est in best_model_obj.named_estimators_.items():
                if hasattr(est, 'feature_importances_'):
                    importances.append(est.feature_importances_)
            if importances:
                avg_importance = np.mean(importances, axis=0)
                feature_importance = pd.DataFrame({
                    'feature': features_hr,
                    'importance': avg_importance
                }).sort_values('importance', ascending=False)
            else:
                feature_importance = pd.DataFrame({
                    'feature': features_hr,
                    'importance': [0] * len(features_hr)
                })
        else:
            feature_importance = pd.DataFrame({
                'feature': features_hr,
                'importance': [0] * len(features_hr)
            })
        
        print("\n   Top 10 Feature Importance:")
        print(feature_importance.head(10).to_string(index=False))
        feature_importance.to_csv('analysis_output/hr_model_feature_importance.csv', index=False)
        
        # Save model comparison
        results_df = pd.DataFrame(results)
        results_df.to_csv('analysis_output/hr_model_comparison.csv', index=False)
        
        # Store models and scalers for later use
        self.hr_model = best_model_obj
        self.hr_scaler = scaler
        self.hr_features = features_hr
        self.hr_model_name = best_name
        
        # Visualize predictions
        fig, axes = plt.subplots(1, 2, figsize=(16, 6))
        
        axes[0].scatter(y_test, y_pred_best, alpha=0.5, s=30)
        axes[0].plot([y_test.min(), y_test.max()], [y_test.min(), y_test.max()], 'r--', lw=2)
        axes[0].set_xlabel('Actual Heart Rate (bpm)')
        axes[0].set_ylabel('Predicted Heart Rate (bpm)')
        axes[0].set_title(f'{best_name} - Heart Rate Prediction (R² = {best_score:.4f})', fontweight='bold')
        axes[0].grid(True, alpha=0.3)
        
        # Residuals plot
        residuals = y_test - y_pred_best
        axes[1].scatter(y_pred_best, residuals, alpha=0.5, s=30)
        axes[1].axhline(y=0, color='r', linestyle='--', linewidth=2)
        axes[1].set_xlabel('Predicted Heart Rate (bpm)')
        axes[1].set_ylabel('Residuals (Actual - Predicted)')
        axes[1].set_title('Residuals Plot', fontweight='bold')
        axes[1].grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig('analysis_output/hr_prediction_model.png', dpi=300, bbox_inches='tight')
        print("✓ Saved: hr_prediction_model.png")
        
        # Model 2: Predict Sleep Hours (IMPROVED)
        print("\n2. Sleep Hours Prediction Model (Enhanced)")
        
        feature_candidates_sleep = [
            'total_steps', 'total_work_hours', 'hr_mean',
            'avg_temperature', 'avg_noise_dBA', 'is_weekend',
            'day_of_week', 'total_sleep_hours_rolling_3d', 'total_sleep_hours_lag1',
            'hr_mean_rolling_3d', 'total_steps_rolling_3d',
            'work_sleep_ratio', 'steps_sleep_ratio',
            'activity_level', 'env_stress', 'sleep_quality'
        ]
        
        features_sleep = [f for f in feature_candidates_sleep if f in model_df.columns]
        X_sleep = model_df[features_sleep]
        y_sleep = model_df['total_sleep_hours']
        
        valid_mask_s = ~(X_sleep.isna().any(axis=1) | y_sleep.isna())
        X_sleep = X_sleep[valid_mask_s]
        y_sleep = y_sleep[valid_mask_s]
        
        X_train_s, X_test_s, y_train_s, y_test_s = train_test_split(
            X_sleep, y_sleep, test_size=0.2, random_state=42
        )
        
        scaler_s = RobustScaler()
        X_train_s_scaled = scaler_s.fit_transform(X_train_s)
        X_test_s_scaled = scaler_s.transform(X_test_s)
        
        print(f"   Training with {len(features_sleep)} features on {len(X_train_s)} samples...")
        
        # Tune Random Forest for sleep (faster)
        print("   Tuning Random Forest for sleep prediction...")
        start_time = time.time()
        rf_sleep_grid = RandomizedSearchCV(
            RandomForestRegressor(random_state=42, n_jobs=-1),
            rf_param_dist, n_iter=6, cv=2, scoring='r2', n_jobs=-1, verbose=2, random_state=42
        )
        rf_sleep_grid.fit(X_train_s_scaled, y_train_s)
        rf_sleep = rf_sleep_grid.best_estimator_
        print(f"   ✓ Random Forest tuned in {time.time() - start_time:.1f}s")
        
        # Tune Gradient Boosting for sleep (faster)
        print("   Tuning Gradient Boosting for sleep prediction...")
        start_time = time.time()
        gb_sleep_grid = RandomizedSearchCV(
            GradientBoostingRegressor(random_state=42),
            gb_param_dist, n_iter=5, cv=2, scoring='r2', n_jobs=-1, verbose=2, random_state=42
        )
        gb_sleep_grid.fit(X_train_s_scaled, y_train_s)
        gb_sleep = gb_sleep_grid.best_estimator_
        print(f"   ✓ Gradient Boosting tuned in {time.time() - start_time:.1f}s")
        
        # Ensemble for sleep
        ensemble_sleep = VotingRegressor([
            ('rf', rf_sleep),
            ('gb', gb_sleep)
        ])
        ensemble_sleep.fit(X_train_s_scaled, y_train_s)
        
        # Evaluate sleep models
        sleep_models = {
            'Random Forest (Tuned)': rf_sleep,
            'Gradient Boosting (Tuned)': gb_sleep,
            'Ensemble (RF + GB)': ensemble_sleep
        }
        
        sleep_results = []
        best_sleep_model = None
        best_sleep_score = -np.inf
        
        for name, model in sleep_models.items():
            y_pred_sleep = model.predict(X_test_s_scaled)
            r2_sleep = r2_score(y_test_s, y_pred_sleep)
            rmse_sleep = np.sqrt(mean_squared_error(y_test_s, y_pred_sleep))
            mae_sleep = mean_absolute_error(y_test_s, y_pred_sleep)
            cv_scores_s = cross_val_score(model, X_train_s_scaled, y_train_s, cv=5, scoring='r2')
            
            sleep_results.append({
                'model': name,
                'r2': r2_sleep,
                'rmse': rmse_sleep,
                'mae': mae_sleep,
                'cv_r2_mean': cv_scores_s.mean(),
                'cv_r2_std': cv_scores_s.std()
            })
            
            if r2_sleep > best_sleep_score:
                best_sleep_score = r2_sleep
                best_sleep_model = (name, model, y_pred_sleep)
            
            print(f"   {name}:")
            print(f"      R²: {r2_sleep:.4f}, RMSE: {rmse_sleep:.2f} hrs, MAE: {mae_sleep:.2f} hrs")
            print(f"      CV R²: {cv_scores_s.mean():.4f} (±{cv_scores_s.std():.4f})")
        
        best_sleep_name, best_sleep_model_obj, y_pred_sleep_best = best_sleep_model
        print(f"\n   ✓ Best Model: {best_sleep_name} (R² = {best_sleep_score:.4f})")
        
        sleep_results_df = pd.DataFrame(sleep_results)
        sleep_results_df.to_csv('analysis_output/sleep_model_comparison.csv', index=False)
        
        # Store sleep models and scalers for later use
        self.sleep_model = best_sleep_model_obj
        self.sleep_scaler = scaler_s
        self.sleep_features = features_sleep
        self.sleep_model_name = best_sleep_name
        
        # Statistical Tests
        print("\n3. Statistical Tests")
        
        # T-test: Heart rate difference between high and low work hours
        median_work = model_df['total_work_hours'].median()
        high_work_hr = model_df[model_df['total_work_hours'] > median_work]['hr_mean']
        low_work_hr = model_df[model_df['total_work_hours'] <= median_work]['hr_mean']
        
        t_stat, p_value = stats.ttest_ind(high_work_hr.dropna(), low_work_hr.dropna())
        print(f"   Heart Rate: High vs Low Work Hours")
        print(f"   T-statistic: {t_stat:.3f}, P-value: {p_value:.6f}")
        print(f"   High work hours mean HR: {high_work_hr.mean():.2f} bpm")
        print(f"   Low work hours mean HR: {low_work_hr.mean():.2f} bpm")
        
        # Store model_df for predictions
        self.model_df = model_df
        
        return self
    
    def predict_hr_and_sleep(self, df):
        """Generate predictions for heart rate and sleep hours for given dataframe"""
        if not hasattr(self, 'hr_model') or self.hr_model is None:
            return None, None
        if not hasattr(self, 'sleep_model') or self.sleep_model is None:
            return None, None
        
        try:
            # Prepare dataframe with feature engineering
            pred_df = df.copy()
            
            # Ensure date column exists and is datetime
            if 'date' not in pred_df.columns:
                return None, None
            if not pd.api.types.is_datetime64_any_dtype(pred_df['date']):
                pred_df['date'] = pd.to_datetime(pred_df['date'])
            
            # Sort by date to ensure proper feature engineering
            pred_df = pred_df.sort_values('date').reset_index(drop=True)
            
            # Apply feature engineering
            pred_df = self.advanced_feature_engineering(pred_df)
            
            # Predict Heart Rate
            hr_features_available = [f for f in self.hr_features if f in pred_df.columns]
            if len(hr_features_available) == len(self.hr_features):
                X_hr = pred_df[self.hr_features].copy()
                # Fill missing values with median from training data if available, otherwise from current data
                if hasattr(self, 'model_df') and self.model_df is not None:
                    for col in X_hr.columns:
                        if X_hr[col].isna().any():
                            if col in self.model_df.columns:
                                X_hr[col] = X_hr[col].fillna(self.model_df[col].median())
                            else:
                                X_hr[col] = X_hr[col].fillna(X_hr[col].median())
                else:
                    X_hr = X_hr.fillna(X_hr.median())
                
                X_hr_scaled = self.hr_scaler.transform(X_hr)
                hr_predictions = self.hr_model.predict(X_hr_scaled)
            else:
                missing_hr = set(self.hr_features) - set(hr_features_available)
                print(f"Missing HR features: {missing_hr}")
                hr_predictions = None
            
            # Predict Sleep
            sleep_features_available = [f for f in self.sleep_features if f in pred_df.columns]
            if len(sleep_features_available) == len(self.sleep_features):
                X_sleep = pred_df[self.sleep_features].copy()
                # Fill missing values with median from training data if available
                if hasattr(self, 'model_df') and self.model_df is not None:
                    for col in X_sleep.columns:
                        if X_sleep[col].isna().any():
                            if col in self.model_df.columns:
                                X_sleep[col] = X_sleep[col].fillna(self.model_df[col].median())
                            else:
                                X_sleep[col] = X_sleep[col].fillna(X_sleep[col].median())
                else:
                    X_sleep = X_sleep.fillna(X_sleep.median())
                
                X_sleep_scaled = self.sleep_scaler.transform(X_sleep)
                sleep_predictions = self.sleep_model.predict(X_sleep_scaled)
            else:
                missing_sleep = set(self.sleep_features) - set(sleep_features_available)
                print(f"Missing sleep features: {missing_sleep}")
                sleep_predictions = None
            
            return hr_predictions, sleep_predictions
        except Exception as e:
            import traceback
            print(f"Error generating predictions: {e}")
            print(traceback.format_exc())
            return None, None
    
    def predict_future_days(self, df, n_days=10):
        """Generate predictions for the next n days using iterative prediction"""
        if not hasattr(self, 'hr_model') or self.hr_model is None:
            return None, None, None
        if not hasattr(self, 'sleep_model') or self.sleep_model is None:
            return None, None, None
        
        try:
            import numpy as np
            
            # Get the last date and employee info
            if 'date' not in df.columns or len(df) == 0:
                return None, None, None
            
            # Ensure date is datetime
            df = df.copy()
            if not pd.api.types.is_datetime64_any_dtype(df['date']):
                df['date'] = pd.to_datetime(df['date'])
            
            # Sort by date
            df = df.sort_values('date').reset_index(drop=True)
            last_date = df['date'].max()
            last_row = df.iloc[-1]
            
            # Get employee ID
            crew_id = last_row.get('crew_id', df['crew_id'].iloc[0] if 'crew_id' in df.columns else None)
            
            # Generate future dates
            future_dates = pd.date_range(start=last_date + pd.Timedelta(days=1), periods=n_days, freq='D')
            
            # Calculate baseline trends from historical data
            last_7_days = df.tail(7)
            
            # Get day-of-week patterns from historical data for variation
            day_of_week_patterns = {}
            for day in range(7):
                day_data = df[df['date'].dt.dayofweek == day]
                if len(day_data) > 0:
                    day_of_week_patterns[day] = {
                        'hr_mean': day_data['hr_mean'].mean(),
                        'total_steps': day_data['total_steps'].mean(),
                        'total_sleep_hours': day_data['total_sleep_hours'].mean(),
                        'total_work_hours': day_data['total_work_hours'].mean() if 'total_work_hours' in day_data.columns else 8
                    }
            
            # Initialize predictions list
            hr_future_predictions = []
            sleep_future_predictions = []
            
            # Start with historical data - we'll append predictions iteratively
            working_df = df.copy()
            
            # Iteratively predict each future day (each prediction uses previous predictions)
            for day_idx, future_date in enumerate(future_dates):
                # Create a new row for this future day
                new_row = pd.DataFrame({
                    'date': [future_date],
                    'crew_id': [crew_id]
                })
                
                # Use day-of-week pattern if available for initial estimates
                day_of_week = future_date.dayofweek
                if day_of_week in day_of_week_patterns:
                    pattern = day_of_week_patterns[day_of_week]
                    new_row['hr_mean'] = pattern['hr_mean']
                    new_row['total_steps'] = pattern['total_steps']
                    new_row['total_sleep_hours'] = pattern['total_sleep_hours']
                    new_row['total_work_hours'] = pattern['total_work_hours']
                else:
                    # Use rolling averages from recent data (includes previous predictions)
                    recent_data = working_df.tail(7)
                    new_row['hr_mean'] = recent_data['hr_mean'].mean() if len(recent_data) > 0 else last_row.get('hr_mean', 90)
                    new_row['total_steps'] = recent_data['total_steps'].mean() if len(recent_data) > 0 else last_row.get('total_steps', 7000)
                    new_row['total_sleep_hours'] = recent_data['total_sleep_hours'].mean() if len(recent_data) > 0 else last_row.get('total_sleep_hours', 6)
                    new_row['total_work_hours'] = recent_data['total_work_hours'].mean() if len(recent_data) > 0 else last_row.get('total_work_hours', 8)
                
                # Environmental factors - add small day-to-day variation
                np.random.seed(42 + day_idx)  # Reproducible variation
                new_row['avg_temperature'] = last_7_days['avg_temperature'].mean() + np.random.normal(0, 1.5) if 'avg_temperature' in last_7_days.columns and len(last_7_days) > 0 else 25
                new_row['avg_humidity'] = last_7_days['avg_humidity'].mean() + np.random.normal(0, 3) if 'avg_humidity' in last_7_days.columns and len(last_7_days) > 0 else 65
                new_row['avg_noise_dBA'] = last_7_days['avg_noise_dBA'].mean() + np.random.normal(0, 2) if 'avg_noise_dBA' in last_7_days.columns and len(last_7_days) > 0 else 50
                
                # Copy other columns
                for col in ['current_department', 'age_group', 'age']:
                    if col in last_row:
                        new_row[col] = last_row[col]
                
                # Append to working dataframe
                working_df = pd.concat([working_df, new_row], ignore_index=True)
                working_df = working_df.sort_values('date').reset_index(drop=True)
                
                # Apply feature engineering to get rolling averages and lag features
                # This will use previous predictions in rolling averages and lag features
                working_df = self.advanced_feature_engineering(working_df)
                
                # Get the last row (the one we just added) for prediction
                future_row = working_df.iloc[-1:].copy()
                
                # Predict Heart Rate
                hr_features_available = [f for f in self.hr_features if f in future_row.columns]
                if len(hr_features_available) == len(self.hr_features):
                    X_hr = future_row[self.hr_features].copy()
                    # Fill missing values
                    if hasattr(self, 'model_df') and self.model_df is not None:
                        for col in X_hr.columns:
                            if X_hr[col].isna().any():
                                if col in self.model_df.columns:
                                    X_hr[col] = X_hr[col].fillna(self.model_df[col].median())
                                else:
                                    X_hr[col] = X_hr[col].fillna(X_hr[col].median())
                    else:
                        X_hr = X_hr.fillna(X_hr.median())
                    
                    X_hr_scaled = self.hr_scaler.transform(X_hr)
                    hr_pred = self.hr_model.predict(X_hr_scaled)[0]
                    hr_future_predictions.append(hr_pred)
                    
                    # Update the working dataframe with the prediction for next iteration
                    working_df.loc[working_df.index[-1], 'hr_mean'] = hr_pred
                else:
                    hr_future_predictions.append(None)
                
                # Predict Sleep
                sleep_features_available = [f for f in self.sleep_features if f in future_row.columns]
                if len(sleep_features_available) == len(self.sleep_features):
                    X_sleep = future_row[self.sleep_features].copy()
                    # Fill missing values
                    if hasattr(self, 'model_df') and self.model_df is not None:
                        for col in X_sleep.columns:
                            if X_sleep[col].isna().any():
                                if col in self.model_df.columns:
                                    X_sleep[col] = X_sleep[col].fillna(self.model_df[col].median())
                                else:
                                    X_sleep[col] = X_sleep[col].fillna(X_sleep[col].median())
                    else:
                        X_sleep = X_sleep.fillna(X_sleep.median())
                    
                    X_sleep_scaled = self.sleep_scaler.transform(X_sleep)
                    sleep_pred = self.sleep_model.predict(X_sleep_scaled)[0]
                    sleep_future_predictions.append(sleep_pred)
                    
                    # Update the working dataframe with the prediction for next iteration
                    working_df.loc[working_df.index[-1], 'total_sleep_hours'] = sleep_pred
                else:
                    sleep_future_predictions.append(None)
            
            # Convert to numpy arrays
            hr_future_predictions = np.array(hr_future_predictions) if all(p is not None for p in hr_future_predictions) else None
            sleep_future_predictions = np.array(sleep_future_predictions) if all(p is not None for p in sleep_future_predictions) else None
            
            return future_dates, hr_future_predictions, sleep_future_predictions
            
        except Exception as e:
            import traceback
            print(f"Error generating future predictions: {e}")
            print(traceback.format_exc())
            return None, None, None
    
    def analyze_age_group_relationships(self):
        """Analyze relationships between variables by age group"""
        print("\nAnalyzing age group relationships...")
        
        if 'age_group' not in self.merged_df.columns:
            print("  ⚠️ Age groups not assigned. Running assign_ages()...")
            self.assign_ages()
        
        # Age group analysis
        age_group_stats = self.merged_df.groupby('age_group').agg({
            'hr_mean': ['mean', 'std'],
            'total_steps': ['mean', 'std'],
            'total_sleep_hours': ['mean', 'std'],
            'total_work_hours': ['mean', 'std'],
            'avg_temperature': 'mean',
            'avg_humidity': 'mean',
            'avg_noise_dBA': 'mean'
        }).round(2)
        
        # Correlation analysis by age group
        age_group_correlations = {}
        numeric_cols = ['hr_mean', 'total_steps', 'total_sleep_hours', 'total_work_hours',
                       'avg_temperature', 'avg_humidity', 'avg_noise_dBA']
        
        for age_group in sorted(self.merged_df['age_group'].unique()):
            age_data = self.merged_df[self.merged_df['age_group'] == age_group][numeric_cols]
            age_group_correlations[age_group] = age_data.corr()
        
        # Save age group analysis
        import os
        os.makedirs('analysis_output', exist_ok=True)
        age_group_stats.to_csv('analysis_output/age_group_statistics.csv')
        
        print("✓ Saved: age_group_statistics.csv")
        
        # Generate insights
        insights = []
        
        # Compare age groups
        for metric in ['hr_mean', 'total_steps', 'total_sleep_hours']:
            metric_by_age = self.merged_df.groupby('age_group')[metric].mean().sort_values()
            youngest = metric_by_age.index[0]
            oldest = metric_by_age.index[-1]
            
            if metric == 'hr_mean':
                insights.append(f"Age Group {youngest} has lowest average heart rate ({metric_by_age[youngest]:.1f} bpm), "
                              f"while {oldest} has highest ({metric_by_age[oldest]:.1f} bpm)")
            elif metric == 'total_steps':
                insights.append(f"Age Group {youngest} is most active ({metric_by_age[youngest]:.0f} steps/day), "
                              f"while {oldest} is least active ({metric_by_age[oldest]:.0f} steps/day)")
            elif metric == 'total_sleep_hours':
                insights.append(f"Age Group {youngest} gets most sleep ({metric_by_age[youngest]:.1f} hrs), "
                              f"while {oldest} gets least ({metric_by_age[oldest]:.1f} hrs)")
        
        self.age_group_stats = age_group_stats
        self.age_group_correlations = age_group_correlations
        self.age_group_insights = insights
        
        return {
            'stats': age_group_stats,
            'correlations': age_group_correlations,
            'insights': insights
        }
    
    def calculate_health_score(self, hr, steps, sleep, work_hours):
        """Calculate health score (0-100) based on multiple factors"""
        score = 100.0
        
        # Heart rate penalty (ideal: 60-80)
        if hr < 60:
            score -= (60 - hr) * 0.5
        elif hr > 100:
            score -= (hr - 100) * 1.0
        elif hr > 80:
            score -= (hr - 80) * 0.3
        
        # Steps penalty (ideal: >= 7000)
        if steps < 7000:
            score -= (7000 - steps) / 100
        
        # Sleep penalty (ideal: >= 7 hours)
        if sleep < 7:
            score -= (7 - sleep) * 5
        
        # Work hours penalty (ideal: <= 8 hours)
        if work_hours > 10:
            score -= (work_hours - 10) * 2
        
        return max(0, min(100, score))
    
    def generate_detailed_insights(self):
        """Generate detailed multi-variable insights"""
        print("\nGenerating Detailed Multi-Variable Insights...")
        
        if 'age_group' not in self.merged_df.columns:
            self.assign_ages()
        
        # Calculate health scores
        self.merged_df['health_score'] = self.merged_df.apply(
            lambda row: self.calculate_health_score(
                row.get('hr_mean', 85),
                row.get('total_steps', 6000),
                row.get('total_sleep_hours', 6),
                row.get('total_work_hours', 8)
            ), axis=1
        )
        
        # Add day of week
        self.merged_df['day_of_week'] = pd.to_datetime(self.merged_df['date']).dt.day_name()
        self.merged_df['day_of_week_num'] = pd.to_datetime(self.merged_df['date']).dt.dayofweek
        
        # Temperature bins
        self.merged_df['temp_category'] = pd.cut(
            self.merged_df['avg_temperature'],
            bins=[0, 20, 25, 30, 100],
            labels=['Cold (<20°C)', 'Moderate (20-25°C)', 'Warm (25-30°C)', 'Hot (>30°C)']
        )
        
        insights = []
        
        # 1. Health Score by Age Group + Department + Temperature
        print("  Analyzing health scores by age group, department, and temperature...")
        health_by_combo = self.merged_df.groupby(['age_group', 'current_department', 'temp_category']).agg({
            'health_score': ['mean', 'count', 'min'],
            'hr_mean': 'mean',
            'total_steps': 'mean',
            'total_sleep_hours': 'mean'
        }).round(2)
        
        # Find worst combinations
        worst_combos = health_by_combo.sort_values(('health_score', 'mean')).head(10)
        insights.append("=" * 80)
        insights.append("HEALTH SCORE ANALYSIS BY AGE GROUP + DEPARTMENT + TEMPERATURE")
        insights.append("=" * 80)
        insights.append("\n⚠️ WORST HEALTH SCORE COMBINATIONS (Lowest Average Health Scores):")
        for idx, row in worst_combos.iterrows():
            age, dept, temp = idx
            avg_score = row[('health_score', 'mean')]
            count = int(row[('health_score', 'count')])
            insights.append(f"  • Age {age} + {dept} + {temp}: Avg Health Score = {avg_score:.1f} ({count} records)")
            insights.append(f"    - Avg HR: {row[('hr_mean', 'mean')]:.1f} bpm, Steps: {row[('total_steps', 'mean')]:.0f}, Sleep: {row[('total_sleep_hours', 'mean')]:.1f} hrs")
        
        # 2. Heart Rate by Age Group + Department + Shift (using work hours as proxy)
        print("  Analyzing heart rate patterns by age group, department, and work patterns...")
        
        # Create shift proxy from work hours (morning: 6-10, afternoon: 10-14, night: 14-22)
        def infer_shift_pattern(work_hours, work_start_hour=None):
            if pd.isna(work_hours):
                return 'UNKNOWN'
            if work_hours <= 4:
                return 'SHORT_SHIFT'
            elif work_hours <= 8:
                return 'STANDARD_SHIFT'
            else:
                return 'LONG_SHIFT'
        
        self.merged_df['shift_pattern'] = self.merged_df['total_work_hours'].apply(infer_shift_pattern)
        
        hr_by_dept_shift = self.merged_df.groupby(['age_group', 'current_department', 'shift_pattern']).agg({
            'hr_mean': ['mean', 'count', 'min'],
            'health_score': 'mean',
            'total_steps': 'mean',
            'total_sleep_hours': 'mean'
        }).round(2)
        
        # Find low heart rate combinations (could indicate fatigue or health issues)
        low_hr_combos = hr_by_dept_shift[hr_by_dept_shift[('hr_mean', 'mean')] < 70].sort_values(('hr_mean', 'mean')).head(10)
        insights.append("\n" + "=" * 80)
        insights.append("LOW HEART RATE ANALYSIS BY AGE GROUP + DEPARTMENT + SHIFT PATTERN")
        insights.append("=" * 80)
        insights.append("\n⚠️ LOW HEART RATE COMBINATIONS (<70 bpm - May indicate fatigue or health concerns):")
        if len(low_hr_combos) > 0:
            for idx, row in low_hr_combos.iterrows():
                age, dept, shift = idx
                avg_hr = row[('hr_mean', 'mean')]
                count = int(row[('hr_mean', 'count')])
                insights.append(f"  • Age {age} + {dept} + {shift}: Avg HR = {avg_hr:.1f} bpm ({count} records)")
                insights.append(f"    - Health Score: {row[('health_score', 'mean')]:.1f}, Steps: {row[('total_steps', 'mean')]:.0f}, Sleep: {row[('total_sleep_hours', 'mean')]:.1f} hrs")
        else:
            insights.append("  No significant low heart rate patterns found.")
        
        # 3. Day of Week Patterns
        print("  Analyzing day-of-week patterns...")
        day_patterns = self.merged_df.groupby(['day_of_week', 'age_group', 'current_department']).agg({
            'health_score': 'mean',
            'hr_mean': 'mean',
            'total_steps': 'mean',
            'total_sleep_hours': 'mean',
            'total_work_hours': 'mean'
        }).round(2)
        
        # Find worst days
        worst_days = day_patterns.sort_values('health_score').head(10)
        insights.append("\n" + "=" * 80)
        insights.append("DAY-OF-WEEK PATTERN ANALYSIS")
        insights.append("=" * 80)
        insights.append("\n⚠️ WORST HEALTH PERFORMANCE BY DAY:")
        for idx, row in worst_days.iterrows():
            day, age, dept = idx
            insights.append(f"  • {day} - Age {age} - {dept}: Health Score = {row['health_score']:.1f}")
            insights.append(f"    - HR: {row['hr_mean']:.1f} bpm, Steps: {row['total_steps']:.0f}, Sleep: {row['total_sleep_hours']:.1f} hrs, Work: {row['total_work_hours']:.1f} hrs")
        
        # 4. Temperature Impact Analysis
        print("  Analyzing temperature impact...")
        temp_impact = self.merged_df.groupby(['temp_category', 'age_group']).agg({
            'health_score': 'mean',
            'hr_mean': 'mean',
            'total_steps': 'mean',
            'total_sleep_hours': 'mean'
        }).round(2)
        
        insights.append("\n" + "=" * 80)
        insights.append("TEMPERATURE IMPACT ANALYSIS")
        insights.append("=" * 80)
        for temp_cat in temp_impact.index.get_level_values(0).unique():
            insights.append(f"\n{temp_cat}:")
            temp_data = temp_impact.loc[temp_cat]
            for age_group in temp_data.index:
                row = temp_data.loc[age_group]
                insights.append(f"  • Age {age_group}: Health Score = {row['health_score']:.1f}, HR = {row['hr_mean']:.1f} bpm")
        
        # 5. Specific Risk Scenarios
        print("  Identifying specific risk scenarios...")
        insights.append("\n" + "=" * 80)
        insights.append("SPECIFIC RISK SCENARIOS")
        insights.append("=" * 80)
        
        # Low health score + high temperature
        risk_scenarios = []
        for age in self.merged_df['age_group'].unique():
            for dept in self.merged_df['current_department'].unique():
                for temp in ['Warm (25-30°C)', 'Hot (>30°C)']:
                    scenario_data = self.merged_df[
                        (self.merged_df['age_group'] == age) &
                        (self.merged_df['current_department'] == dept) &
                        (self.merged_df['temp_category'] == temp) &
                        (self.merged_df['health_score'] < 50)
                    ]
                    if len(scenario_data) > 0:
                        risk_scenarios.append({
                            'age': age,
                            'dept': dept,
                            'temp': temp,
                            'count': len(scenario_data),
                            'avg_score': scenario_data['health_score'].mean(),
                            'avg_hr': scenario_data['hr_mean'].mean()
                        })
        
        if risk_scenarios:
            insights.append("\n⚠️ HIGH RISK: Low Health Score (<50) + High Temperature:")
            for scenario in sorted(risk_scenarios, key=lambda x: x['avg_score'])[:10]:
                insights.append(f"  • Age {scenario['age']} + {scenario['dept']} + {scenario['temp']}: "
                             f"{scenario['count']} cases, Avg Score = {scenario['avg_score']:.1f}, Avg HR = {scenario['avg_hr']:.1f} bpm")
        
        # Save insights
        import os
        os.makedirs('analysis_output', exist_ok=True)
        
        insights_text = '\n'.join(insights)
        with open('analysis_output/detailed_insights.txt', 'w') as f:
            f.write(insights_text)
        
        print("✓ Saved: detailed_insights.txt")
        
        # Store for dashboard
        self.detailed_insights = insights
        self.health_by_combo = health_by_combo
        self.hr_by_dept_shift = hr_by_dept_shift
        self.day_patterns = day_patterns
        self.temp_impact = temp_impact
        self.risk_scenarios = risk_scenarios
        
        return {
            'insights': insights,
            'health_by_combo': health_by_combo,
            'hr_by_dept_shift': hr_by_dept_shift,
            'day_patterns': day_patterns,
            'temp_impact': temp_impact,
            'risk_scenarios': risk_scenarios
        }
    
    def generate_insights(self):
        """Generate comprehensive insights and inferences"""
        print("\nGenerating Insights and Inferences...")
        
        insights = []
        
        # 1. Overall Health Metrics
        avg_hr = self.merged_df['hr_mean'].mean()
        avg_steps = self.merged_df['total_steps'].mean()
        avg_sleep = self.merged_df['total_sleep_hours'].mean()
        avg_work = self.merged_df['total_work_hours'].mean()
        
        insights.append("=" * 80)
        insights.append("COMPREHENSIVE DATA ANALYSIS INSIGHTS - SEAFARER EMPLOYEE DATA")
        insights.append("=" * 80)
        insights.append(f"\n1. OVERALL HEALTH METRICS (Across {len(self.merged_df['crew_id'].unique())} Employees)")
        insights.append(f"   • Average Heart Rate: {avg_hr:.2f} bpm")
        insights.append(f"   • Average Daily Steps: {avg_steps:.0f} steps")
        insights.append(f"   • Average Sleep Hours: {avg_sleep:.2f} hours/day")
        insights.append(f"   • Average Work Hours: {avg_work:.2f} hours/day")
        
        # 2. Employee Health Risk Assessment
        high_hr_employees = self.merged_df[self.merged_df['hr_mean'] > 92]['crew_id'].unique()
        # Calculate average sleep per employee, then count those with average < 5 hours
        avg_sleep_per_employee = self.merged_df.groupby('crew_id')['total_sleep_hours'].mean()
        low_sleep_employees = avg_sleep_per_employee[avg_sleep_per_employee < 5].index.tolist()
        # Calculate average steps per employee, then count those with average < 5000 steps
        avg_steps_per_employee = self.merged_df.groupby('crew_id')['total_steps'].mean()
        low_activity_employees = avg_steps_per_employee[avg_steps_per_employee < 5000].index.tolist()
        
        insights.append(f"\n2. HEALTH RISK ASSESSMENT")
        insights.append(f"   • Employees with elevated heart rate (>100 bpm): {len(high_hr_employees)}")
        insights.append(f"   • Employees with insufficient sleep (<5 hours average): {len(low_sleep_employees)}")
        insights.append(f"   • Employees with low activity (<5000 steps): {len(low_activity_employees)}")
        
        # 3. Work-Life Balance
        work_sleep_ratio = avg_work / avg_sleep if avg_sleep > 0 else 0
        insights.append(f"\n3. WORK-LIFE BALANCE ANALYSIS")
        insights.append(f"   • Work-to-Sleep Ratio: {work_sleep_ratio:.2f}")
        if work_sleep_ratio > 1.5:
            insights.append("   ⚠️  WARNING: High work-to-sleep ratio indicates potential overwork")
        
        # 4. Environmental Impact
        avg_temp = self.merged_df['avg_temperature'].mean()
        avg_humidity = self.merged_df['avg_humidity'].mean()
        avg_noise = self.merged_df['avg_noise_dBA'].mean()
        
        insights.append(f"\n4. ENVIRONMENTAL CONDITIONS")
        insights.append(f"   • Average Temperature: {avg_temp:.2f}°C")
        insights.append(f"   • Average Humidity: {avg_humidity:.2f}%")
        insights.append(f"   • Average Noise Level: {avg_noise:.2f} dBA")
        
        if avg_noise > 70:
            insights.append("   ⚠️  WARNING: High noise levels (>70 dBA) may impact health")
        
        # 5. Correlation Insights
        corr_steps_hr = self.merged_df[['total_steps', 'hr_mean']].corr().iloc[0, 1]
        corr_sleep_hr = self.merged_df[['total_sleep_hours', 'hr_mean']].corr().iloc[0, 1]
        corr_work_hr = self.merged_df[['total_work_hours', 'hr_mean']].corr().iloc[0, 1]
        
        insights.append(f"\n5. KEY CORRELATIONS")
        insights.append(f"   • Steps vs Heart Rate: {corr_steps_hr:.3f}")
        insights.append(f"   • Sleep vs Heart Rate: {corr_sleep_hr:.3f}")
        insights.append(f"   • Work Hours vs Heart Rate: {corr_work_hr:.3f}")
        
        # 6. Top Performers and At-Risk Employees
        employee_summary = self.merged_df.groupby('crew_id').agg({
            'hr_mean': 'mean',
            'total_steps': 'mean',
            'total_sleep_hours': 'mean',
            'total_work_hours': 'mean'
        }).round(2)
        
        # Healthiest employees (low HR, high steps, good sleep)
        employee_summary['health_score'] = (
            (100 - employee_summary['hr_mean']) / 100 * 0.4 +
            (employee_summary['total_steps'] / 10000) * 0.3 +
            (employee_summary['total_sleep_hours'] / 8) * 0.3
        )
        
        top_healthy = employee_summary.nlargest(5, 'health_score')
        at_risk = employee_summary.nsmallest(5, 'health_score')
        
        insights.append(f"\n6. TOP 5 HEALTHIEST EMPLOYEES")
        for idx, (crew_id, row) in enumerate(top_healthy.iterrows(), 1):
            insights.append(f"   {idx}. {crew_id}: HR={row['hr_mean']:.1f}, Steps={row['total_steps']:.0f}, "
                          f"Sleep={row['total_sleep_hours']:.1f}h, Score={row['health_score']:.3f}")
        
        insights.append(f"\n7. TOP 5 AT-RISK EMPLOYEES (Require Attention)")
        for idx, (crew_id, row) in enumerate(at_risk.iterrows(), 1):
            insights.append(f"   {idx}. {crew_id}: HR={row['hr_mean']:.1f}, Steps={row['total_steps']:.0f}, "
                          f"Sleep={row['total_sleep_hours']:.1f}h, Score={row['health_score']:.3f}")
        
        # 8. Department Analysis (if departments are assigned)
        if 'current_department' in self.merged_df.columns:
            insights.append(f"\n8. DEPARTMENT ANALYSIS")
            dept_counts = self.merged_df['current_department'].value_counts()
            for dept, count in dept_counts.items():
                dept_data = self.merged_df[self.merged_df['current_department'] == dept]
                insights.append(f"   • {dept.replace('_', ' ').title()}: {count} employees")
                insights.append(f"     - Avg HR: {dept_data['hr_mean'].mean():.1f} bpm")
                insights.append(f"     - Avg Steps: {dept_data['total_steps'].mean():.0f}")
                insights.append(f"     - Avg Sleep: {dept_data['total_sleep_hours'].mean():.1f}h")
        
        # 9. Recommendations
        insights.append(f"\n9. RECOMMENDATIONS")
        insights.append("   • Implement wellness programs for employees with elevated heart rates")
        insights.append("   • Promote better sleep hygiene for employees with <5 hours sleep")
        insights.append("   • Encourage physical activity for low-activity employees")
        insights.append("   • Monitor work hours to prevent overwork and burnout")
        insights.append("   • Consider noise reduction measures if noise levels remain high")
        insights.append("   • Regular health check-ups for at-risk employees")
        if 'current_department' in self.merged_df.columns:
            insights.append("   • Review department assignments based on health-based recommendations")
            insights.append("   • Consider reassigning employees to departments matching their health profiles")
        
        # Save insights
        insights_text = "\n".join(insights)
        with open('analysis_output/insights_and_inferences.txt', 'w') as f:
            f.write(insights_text)
        
        print(insights_text)
        print("\n✓ Saved: insights_and_inferences.txt")
        
        # Save employee summary
        employee_summary.to_csv('analysis_output/employee_health_scores.csv')
        print("✓ Saved: employee_health_scores.csv")
        
        return self
    
    def create_dashboard_summary(self):
        """Create a summary dashboard visualization"""
        print("\nCreating Summary Dashboard...")
        
        fig = plt.figure(figsize=(20, 12))
        gs = fig.add_gridspec(3, 3, hspace=0.3, wspace=0.3)
        
        # 1. Heart Rate by Employee (sample)
        ax1 = fig.add_subplot(gs[0, 0])
        sample_employees = self.merged_df['crew_id'].unique()[:10]
        hr_by_employee = self.merged_df[self.merged_df['crew_id'].isin(sample_employees)].groupby('crew_id')['hr_mean'].mean().sort_values()
        ax1.barh(range(len(hr_by_employee)), hr_by_employee.values, color='coral')
        ax1.set_yticks(range(len(hr_by_employee)))
        ax1.set_yticklabels(hr_by_employee.index, fontsize=8)
        ax1.set_xlabel('Average Heart Rate (bpm)')
        ax1.set_title('Average Heart Rate by Employee (Sample)', fontweight='bold')
        ax1.grid(True, alpha=0.3, axis='x')
        
        # 2. Steps Distribution
        ax2 = fig.add_subplot(gs[0, 1])
        ax2.boxplot([self.merged_df[self.merged_df['crew_id'] == emp]['total_steps'].dropna() 
                    for emp in sample_employees[:5]], labels=sample_employees[:5])
        ax2.set_ylabel('Daily Steps')
        ax2.set_title('Steps Distribution by Employee', fontweight='bold')
        ax2.tick_params(axis='x', rotation=45)
        ax2.grid(True, alpha=0.3, axis='y')
        
        # 3. Sleep vs Work Hours
        ax3 = fig.add_subplot(gs[0, 2])
        sample_data = self.merged_df[self.merged_df['crew_id'].isin(sample_employees[:5])]
        ax3.scatter(sample_data['total_work_hours'], sample_data['total_sleep_hours'], 
                   alpha=0.6, s=50)
        ax3.set_xlabel('Work Hours')
        ax3.set_ylabel('Sleep Hours')
        ax3.set_title('Work vs Sleep Hours', fontweight='bold')
        ax3.grid(True, alpha=0.3)
        
        # 4. Environmental Factors
        ax4 = fig.add_subplot(gs[1, 0])
        env_data = self.merged_df[['avg_temperature', 'avg_humidity', 'avg_noise_dBA']].mean()
        ax4.bar(env_data.index, env_data.values, color=['red', 'blue', 'brown'])
        ax4.set_ylabel('Average Value')
        ax4.set_title('Environmental Conditions', fontweight='bold')
        ax4.tick_params(axis='x', rotation=45)
        ax4.grid(True, alpha=0.3, axis='y')
        
        # 5. Health Score Distribution
        ax5 = fig.add_subplot(gs[1, 1])
        employee_summary = self.merged_df.groupby('crew_id').agg({
            'hr_mean': 'mean',
            'total_steps': 'mean',
            'total_sleep_hours': 'mean'
        })
        employee_summary['health_score'] = (
            (100 - employee_summary['hr_mean']) / 100 * 0.4 +
            (employee_summary['total_steps'] / 10000) * 0.3 +
            (employee_summary['total_sleep_hours'] / 8) * 0.3
        )
        ax5.hist(employee_summary['health_score'], bins=20, edgecolor='black', color='green')
        ax5.set_xlabel('Health Score')
        ax5.set_ylabel('Number of Employees')
        ax5.set_title('Health Score Distribution', fontweight='bold')
        ax5.grid(True, alpha=0.3, axis='y')
        
        # 6. Daily Activity Pattern
        ax6 = fig.add_subplot(gs[1, 2])
        daily_pattern = self.merged_df.groupby(self.merged_df['date'].dt.dayofweek).agg({
            'total_steps': 'mean',
            'total_work_hours': 'mean'
        })
        days = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
        x = np.arange(len(days))
        width = 0.35
        ax6.bar(x - width/2, daily_pattern['total_steps']/100, width, label='Steps (x100)', color='green', alpha=0.7)
        ax6.bar(x + width/2, daily_pattern['total_work_hours'], width, label='Work Hours', color='orange', alpha=0.7)
        ax6.set_xlabel('Day of Week')
        ax6.set_ylabel('Value')
        ax6.set_title('Weekly Activity Pattern', fontweight='bold')
        ax6.set_xticks(x)
        ax6.set_xticklabels(days)
        ax6.legend()
        ax6.grid(True, alpha=0.3, axis='y')
        
        # 7. Correlation Heatmap (smaller)
        ax7 = fig.add_subplot(gs[2, :])
        numeric_cols = ['hr_mean', 'total_steps', 'total_sleep_hours', 'total_work_hours',
                       'avg_temperature', 'avg_humidity', 'avg_noise_dBA']
        corr_matrix = self.merged_df[numeric_cols].corr()
        im = ax7.imshow(corr_matrix.values, cmap='coolwarm', aspect='auto', vmin=-1, vmax=1)
        ax7.set_xticks(range(len(corr_matrix.columns)))
        ax7.set_yticks(range(len(corr_matrix.columns)))
        ax7.set_xticklabels(corr_matrix.columns, rotation=45, ha='right')
        ax7.set_yticklabels(corr_matrix.columns)
        ax7.set_title('Correlation Matrix', fontweight='bold')
        plt.colorbar(im, ax=ax7)
        
        # Add correlation values
        for i in range(len(corr_matrix.columns)):
            for j in range(len(corr_matrix.columns)):
                text = ax7.text(j, i, f'{corr_matrix.iloc[i, j]:.2f}',
                              ha="center", va="center", color="black", fontsize=8)
        
        plt.suptitle('Seafarer Employee Health & Activity Dashboard', 
                    fontsize=16, fontweight='bold', y=0.995)
        plt.savefig('analysis_output/comprehensive_dashboard.png', dpi=300, bbox_inches='tight')
        print("✓ Saved: comprehensive_dashboard.png")
        
        return self
    
    def shift_and_department_recommendation_system(self):
        """Recommend optimal department AND shift for next day based on health metrics"""
        print("\nGenerating Department + Shift Recommendations for Next Day...")
        
        # Ensure requirements are initialized
        if self.department_requirements is None or self.shift_requirements is None:
            if not hasattr(self, 'employee_departments') or self.employee_departments is None:
                self.assign_departments()
            else:
                # Just define requirements if departments already assigned
                self.department_requirements = {
                    'DECK_OPERATIONS': {
                        'description': 'Physical work on deck, requires good fitness',
                        'hr_ideal_range': (70, 90),
                        'steps_ideal_min': 8000,
                        'sleep_ideal_min': 6.0,
                        'work_hours_typical': (6, 10),
                        'health_priority': 'fitness'
                    },
                    'ENGINE_ROOM': {
                        'description': 'Technical work, requires stability and focus',
                        'hr_ideal_range': (65, 85),
                        'steps_ideal_min': 5000,
                        'sleep_ideal_min': 7.0,
                        'work_hours_typical': (8, 12),
                        'health_priority': 'stability'
                    },
                    'NAVIGATION': {
                        'description': 'Bridge operations, requires alertness and low stress',
                        'hr_ideal_range': (60, 80),
                        'steps_ideal_min': 4000,
                        'sleep_ideal_min': 7.5,
                        'work_hours_typical': (4, 8),
                        'health_priority': 'alertness'
                    },
                    'GALLEY_CATERING': {
                        'description': 'Kitchen and service, requires endurance',
                        'hr_ideal_range': (75, 95),
                        'steps_ideal_min': 6000,
                        'sleep_ideal_min': 6.5,
                        'work_hours_typical': (6, 10),
                        'health_priority': 'endurance'
                    }
                }
                self.shift_requirements = {
                    'MORNING': {
                        'description': 'Morning shift (06:00-14:00), requires early risers with good morning energy',
                        'ideal_sleep_end': (5, 8),
                        'hr_ideal_range': (65, 90),
                        'activity_preference': 'moderate',
                        'alertness_priority': 'high'
                    },
                    'AFTERNOON': {
                        'description': 'Afternoon shift (14:00-22:00), requires sustained energy',
                        'ideal_sleep_end': (6, 10),
                        'hr_ideal_range': (68, 92),
                        'activity_preference': 'high',
                        'alertness_priority': 'moderate'
                    },
                    'NIGHT': {
                        'description': 'Night shift (22:00-06:00), requires night owls with good night energy',
                        'ideal_sleep_end': (8, 13),
                        'hr_ideal_range': (70, 95),
                        'activity_preference': 'moderate',
                        'alertness_priority': 'high'
                    }
                }
        
        # Get recent employee health data (last 3 days for trend analysis)
        recent_data = self.merged_df.sort_values('date').groupby('crew_id').tail(3)
        
        # Calculate employee health profiles with temporal patterns
        employee_profiles = []
        
        for crew_id in sorted(self.merged_df['crew_id'].unique()):
            emp_data = recent_data[recent_data['crew_id'] == crew_id]
            latest = emp_data.iloc[-1] if len(emp_data) > 0 else None
            
            if latest is None:
                continue
            
            # Get sleep pattern (when they typically wake up)
            sleep_data = self.sleep_df[self.sleep_df['crew_id'] == crew_id].copy()
            if len(sleep_data) > 0:
                sleep_data['wake_time'] = pd.to_datetime(sleep_data['end_time']).dt.hour
                avg_wake_hour = sleep_data['wake_time'].mean() if len(sleep_data) > 0 else 8.0
            else:
                avg_wake_hour = 8.0
            
            # Calculate fatigue score (based on recent sleep and work)
            recent_sleep = emp_data['total_sleep_hours'].mean() if len(emp_data) > 0 else 6.0
            recent_work = emp_data['total_work_hours'].mean() if len(emp_data) > 0 else 8.0
            fatigue_score = max(0, 100 - (recent_sleep * 10) - (recent_work * 2))  # Higher = more fatigued
            
            # Current health metrics
            current_hr = float(latest['hr_mean']) if pd.notna(latest['hr_mean']) else 85.0
            current_steps = float(latest['total_steps']) if pd.notna(latest['total_steps']) else 6000.0
            current_sleep = float(latest['total_sleep_hours']) if pd.notna(latest['total_sleep_hours']) else 6.0
            hr_std = float(latest.get('hr_std', 10)) if pd.notna(latest.get('hr_std', 10)) else 10.0
            
            employee_profiles.append({
                'crew_id': crew_id,
                'current_department': latest.get('current_department', 'UNKNOWN'),
                'avg_wake_hour': avg_wake_hour,
                'recent_sleep': recent_sleep,
                'recent_work': recent_work,
                'fatigue_score': fatigue_score,
                'current_hr': current_hr,
                'current_steps': current_steps,
                'current_sleep': current_sleep,
                'hr_std': hr_std
            })
        
        employee_profiles_df = pd.DataFrame(employee_profiles)
        
        # Merge with employee departments, handling missing values
        if self.employee_departments is not None and len(self.employee_departments) > 0:
            employee_profiles_df = employee_profiles_df.merge(
                self.employee_departments, on='crew_id', how='left'
            )
            # Fill missing current_department with first available department
            if 'current_department' in employee_profiles_df.columns:
                employee_profiles_df['current_department'] = employee_profiles_df['current_department'].fillna(
                    list(self.department_requirements.keys())[0]
                )
            else:
                employee_profiles_df['current_department'] = list(self.department_requirements.keys())[0]
        else:
            # If no departments assigned, use default
            employee_profiles_df['current_department'] = list(self.department_requirements.keys())[0]
        
        # Generate recommendations for each employee
        # First pass: Calculate all scores
        employee_scores = []
        
        for _, emp in employee_profiles_df.iterrows():
            # Calculate department scores (reuse logic from department_recommendation_system)
            dept_scores = {}
            for dept_name, dept_reqs in self.department_requirements.items():
                score = 0.0
                max_score = 0.0
                
                # Heart rate score (same lenient logic as department_recommendation_system)
                hr_min, hr_max = dept_reqs['hr_ideal_range']
                current_hr = float(emp.get('current_hr', 85.0))
                if hr_min <= current_hr <= hr_max:
                    hr_score = 30  # Perfect match
                elif current_hr < hr_min:
                    # More lenient penalty for being slightly below
                    deviation = hr_min - current_hr
                    if deviation <= 5:  # Small deviation (within 5 bpm)
                        hr_score = 30 * (1 - deviation / 15)  # Less penalty
                    else:
                        hr_score = 30 * (1 - (hr_min - current_hr) / 20)  # Standard penalty
                else:
                    # More lenient penalty for being slightly above, especially for stability departments
                    deviation = current_hr - hr_max
                    if dept_reqs['health_priority'] in ['stability', 'alertness']:
                        # For stability-focused departments, be more lenient with small HR deviations
                        if deviation <= 5:  # Small deviation (within 5 bpm)
                            hr_score = 30 * (1 - deviation / 25)  # Much less penalty
                        else:
                            hr_score = 30 * (1 - (current_hr - hr_max) / 20)  # Standard penalty
                    else:
                        hr_score = 30 * (1 - (current_hr - hr_max) / 20)  # Standard penalty
                hr_score = max(0, min(30, hr_score))
                score += hr_score
                max_score += 30
                
                # Steps score
                steps_min = dept_reqs['steps_ideal_min']
                current_steps = float(emp.get('current_steps', 6000.0))
                if current_steps >= steps_min:
                    steps_score = 25
                else:
                    steps_score = 25 * (current_steps / steps_min)
                steps_score = max(0, min(25, steps_score))
                score += steps_score
                max_score += 25
                
                # Sleep score (more lenient for small deviations)
                sleep_min = dept_reqs['sleep_ideal_min']
                current_sleep = float(emp.get('current_sleep', 6.0))
                if current_sleep >= sleep_min:
                    sleep_score = 25  # Meets requirement
                else:
                    deviation = sleep_min - current_sleep
                    # More lenient penalty for small sleep deviations (within 0.5h)
                    if deviation <= 0.5 and dept_reqs['health_priority'] in ['stability', 'alertness']:
                        sleep_score = 25 * (1 - deviation / 2)  # Less penalty for small deviation
                    else:
                        sleep_score = 25 * (current_sleep / sleep_min)  # Proportional
                sleep_score = max(0, min(25, sleep_score))
                score += sleep_score
                max_score += 25
                
                # Stability score
                hr_std = float(emp.get('hr_std', 10.0))
                if dept_reqs['health_priority'] in ['stability', 'alertness']:
                    stability_score = 20 * (1 - min(hr_std / 15, 1))
                else:
                    stability_score = 20 * (1 - min(abs(hr_std - 8) / 10, 1))
                stability_score = max(0, min(20, stability_score))
                score += stability_score
                max_score += 20
                
                # Bonus for stability-focused departments when employee has good overall health
                if dept_reqs['health_priority'] in ['stability', 'alertness']:
                    # Check if employee has good overall health (all metrics are reasonable)
                    hr_reasonable = 60 <= current_hr <= 100
                    sleep_reasonable = current_sleep >= 6.0
                    steps_reasonable = current_steps >= 4000
                    
                    # If all metrics are reasonable, give a bonus (up to 5 points)
                    if hr_reasonable and sleep_reasonable and steps_reasonable:
                        # Calculate bonus based on how close they are to ideal
                        hr_bonus = 0
                        if hr_min <= current_hr <= hr_max:
                            hr_bonus = 2.5  # Perfect HR match
                        elif abs(current_hr - hr_max) <= 5 or abs(current_hr - hr_min) <= 5:
                            hr_bonus = 1.5  # Close to ideal
                        
                        sleep_bonus = 0
                        if current_sleep >= sleep_min:
                            sleep_bonus = 2.5  # Meets requirement
                        elif (sleep_min - current_sleep) <= 0.5:
                            sleep_bonus = 1.5  # Close to requirement
                        
                        bonus = hr_bonus + sleep_bonus
                        score += bonus
                        max_score += 5  # Add to max_score to normalize properly
                
                dept_scores[dept_name] = (score / max_score) * 100
            
            # Calculate shift scores
            shift_scores = {}
            for shift_name, shift_reqs in self.shift_requirements.items():
                score = 0.0
                max_score = 0.0
                
                # Wake time alignment (0-30 points) - more lenient for better distribution
                wake_min, wake_max = shift_reqs['ideal_sleep_end']
                avg_wake_hour = float(emp.get('avg_wake_hour', 8.0))
                if wake_min <= avg_wake_hour <= wake_max:
                    wake_score = 30  # Perfect alignment
                elif avg_wake_hour < wake_min:
                    # More lenient penalty - allow up to 2 hours before ideal range
                    deviation = wake_min - avg_wake_hour
                    if deviation <= 2:
                        wake_score = 30 * (1 - deviation / 5)  # Less penalty for small deviation
                    else:
                        wake_score = 30 * (1 - (wake_min - avg_wake_hour) / 4)  # More lenient than before
                else:
                    # More lenient penalty - allow up to 2 hours after ideal range
                    deviation = avg_wake_hour - wake_max
                    if deviation <= 2:
                        wake_score = 30 * (1 - deviation / 5)  # Less penalty for small deviation
                    else:
                        wake_score = 30 * (1 - (avg_wake_hour - wake_max) / 4)  # More lenient than before
                wake_score = max(0, min(30, wake_score))
                score += wake_score
                max_score += 30
                
                # Fatigue level (0-25 points) - more lenient for better distribution
                fatigue_score_val = float(emp.get('fatigue_score', 50.0))
                if shift_reqs['alertness_priority'] == 'high':
                    # High alertness shifts need low fatigue, but be more lenient
                    # Allow moderate fatigue (up to 40) with less penalty
                    if fatigue_score_val <= 40:
                        fatigue_score_shift = 25 * (1 - fatigue_score_val / 120)  # More lenient
                    else:
                        fatigue_score_shift = 25 * (1 - fatigue_score_val / 100)
                else:
                    # Moderate alertness can handle more fatigue
                    fatigue_score_shift = 25 * (1 - fatigue_score_val / 180)  # More lenient (was 150)
                fatigue_score_shift = max(0, min(25, fatigue_score_shift))
                score += fatigue_score_shift
                max_score += 25
                
                # Recent sleep quality (0-25 points) - more lenient for better distribution
                recent_sleep = float(emp.get('recent_sleep', 6.0))
                if shift_reqs['alertness_priority'] == 'high':
                    # More lenient: accept lower sleep with less penalty
                    if recent_sleep >= 6.0:
                        sleep_quality = 25 * min(recent_sleep / 7.5, 1)  # More lenient (was 8)
                    else:
                        sleep_quality = 25 * min(recent_sleep / 6.5, 1)  # Less penalty for low sleep
                else:
                    # More lenient for moderate alertness
                    sleep_quality = 25 * min(recent_sleep / 6.5, 1)  # More lenient (was 7)
                sleep_quality = max(0, min(25, sleep_quality))
                score += sleep_quality
                max_score += 25
                
                # Heart rate alignment (0-20 points) - more lenient for better distribution
                hr_min, hr_max = shift_reqs['hr_ideal_range']
                if hr_min <= current_hr <= hr_max:
                    hr_shift_score = 20
                elif current_hr < hr_min:
                    # More lenient penalty for being slightly below
                    deviation = hr_min - current_hr
                    if deviation <= 5:
                        hr_shift_score = 20 * (1 - deviation / 25)  # Less penalty for small deviation
                    else:
                        hr_shift_score = 20 * (1 - (hr_min - current_hr) / 25)  # More lenient (was 20)
                else:
                    # More lenient penalty for being slightly above
                    deviation = current_hr - hr_max
                    if deviation <= 5:
                        hr_shift_score = 20 * (1 - deviation / 25)  # Less penalty for small deviation
                    else:
                        hr_shift_score = 20 * (1 - (current_hr - hr_max) / 25)  # More lenient (was 20)
                hr_shift_score = max(0, min(20, hr_shift_score))
                score += hr_shift_score
                max_score += 20
                
                shift_scores[shift_name] = (score / max_score) * 100
            
            # Store scores for balancing
            employee_scores.append({
                'crew_id': emp['crew_id'],
                'current_department': emp.get('current_department', list(self.department_requirements.keys())[0]),
                'dept_scores': dept_scores.copy(),
                'shift_scores': shift_scores.copy(),
                'current_hr': current_hr,
                'current_steps': current_steps,
                'recent_sleep': recent_sleep,
                'fatigue_score': fatigue_score_val,
                'avg_wake_hour': avg_wake_hour
            })
        
        # Second pass: Apply balancing to distribute recommendations more evenly
        # Track current distribution
        dept_counts = {dept: 0 for dept in self.department_requirements.keys()}
        shift_counts = {'MORNING': 0, 'AFTERNOON': 0, 'NIGHT': 0}
        total_employees = len(employee_scores)
        target_per_dept = total_employees / len(self.department_requirements)
        target_per_shift = total_employees / len(shift_counts)
        
        # Set maximum quota per department (allow some flexibility: ±2 from target)
        max_per_dept = int(target_per_dept) + 2
        min_per_dept = max(1, int(target_per_dept) - 2)
        
        # Sort employees by score variance (more variance = easier to balance)
        # Employees with similar scores across options are easier to reassign
        employee_scores_sorted = sorted(employee_scores, 
                                       key=lambda x: max(x['dept_scores'].values()) - min(x['dept_scores'].values()) +
                                                     max(x['shift_scores'].values()) - min(x['shift_scores'].values()))
        
        next_day_recommendations = []
        
        for emp_data in employee_scores_sorted:
            dept_scores = emp_data['dept_scores']
            shift_scores = emp_data['shift_scores']
            
            # Calculate balance bonuses (favor less-populated options when scores are close)
            balance_bonus_dept = {}
            balance_bonus_shift = {}
            
            # Calculate how imbalanced the current distribution is
            max_dept_count = max(dept_counts.values()) if dept_counts.values() else 0
            max_shift_count = max(shift_counts.values()) if shift_counts.values() else 0
            
            # Department balancing: enforce clustering with quota system
            for dept, score in dept_scores.items():
                current_count = dept_counts[dept]
                
                # If department is at or above max quota, heavily penalize it
                if current_count >= max_per_dept:
                    balance_bonus_dept[dept] = -50.0  # Heavy penalty to prevent over-assignment
                # If department is below minimum, heavily favor it
                elif current_count < min_per_dept:
                    shortage = min_per_dept - current_count
                    balance_bonus_dept[dept] = 30.0 + (shortage * 10.0)  # Strong bonus
                # If department is in acceptable range but below target, give moderate bonus
                elif current_count < target_per_dept:
                    shortage = target_per_dept - current_count
                    balance_bonus_dept[dept] = shortage * 3.0  # Moderate bonus
                # If department is above target but below max, small penalty
                else:
                    excess = current_count - target_per_dept
                    balance_bonus_dept[dept] = -excess * 2.0  # Small penalty
            
            # Shift balancing: if a shift is under-represented, add bonus
            for shift, score in shift_scores.items():
                current_count = shift_counts[shift]
                shortage = max(0, target_per_shift - current_count)
                # More aggressive bonus: up to 15 points, scaled by how imbalanced we are
                imbalance_factor = max_shift_count / target_per_shift if target_per_shift > 0 else 1.0
                bonus = min(15.0, shortage * 1.5 * imbalance_factor)
                balance_bonus_shift[shift] = bonus
            
            # Apply bonuses to scores (enforce clustering with quota system)
            adjusted_dept_scores = {}
            adjusted_shift_scores = {}
            
            max_dept_score = max(dept_scores.values())
            min_dept_score = min(dept_scores.values())
            dept_score_range = max_dept_score - min_dept_score
            
            max_shift_score = max(shift_scores.values())
            min_shift_score = min(shift_scores.values())
            shift_score_range = max_shift_score - min_shift_score
            
            # Apply department balancing - always enforce quotas regardless of score range
            for dept, score in dept_scores.items():
                # Always apply full balancing bonus/penalty to enforce clustering
                adjusted_dept_scores[dept] = score + balance_bonus_dept[dept]
            
            for shift, score in shift_scores.items():
                if shift_score_range <= 25:  # Scores are relatively close, apply balancing
                    adjusted_shift_scores[shift] = score + balance_bonus_shift[shift]
                else:  # Scores are far apart, but still apply small bonus for under-represented
                    # Even if scores are far apart, give small bonus to under-represented shifts
                    adjusted_shift_scores[shift] = score + balance_bonus_shift[shift] * 0.3
            
            # Find best department and shift with balancing
            # For departments: if a department is at max quota, exclude it unless all are at max
            available_depts = {k: v for k, v in adjusted_dept_scores.items() 
                             if dept_counts[k] < max_per_dept or all(c >= max_per_dept for c in dept_counts.values())}
            
            if available_depts:
                best_dept = max(available_depts.items(), key=lambda x: x[1])[0]
            else:
                best_dept = max(adjusted_dept_scores.items(), key=lambda x: x[1])[0]
            
            best_dept_score = dept_scores[best_dept]  # Use original score for display
            
            best_shift = max(adjusted_shift_scores.items(), key=lambda x: x[1])[0]
            best_shift_score = shift_scores[best_shift]  # Use original score for display
            
            # Update counts
            dept_counts[best_dept] += 1
            shift_counts[best_shift] += 1
            
            # Combined score (weighted: 60% department, 40% shift)
            combined_score = (best_dept_score * 0.6) + (best_shift_score * 0.4)
            
            current_dept = emp_data['current_department']
            if pd.isna(current_dept):
                current_dept = list(self.department_requirements.keys())[0]
            
            next_day_recommendations.append({
                'crew_id': emp_data['crew_id'],
                'current_department': current_dept,
                'recommended_department': best_dept,
                'recommended_shift': best_shift,
                'department_score': round(best_dept_score, 2),
                'shift_score': round(best_shift_score, 2),
                'combined_score': round(combined_score, 2),
                'current_hr': round(emp_data['current_hr'], 2),
                'current_steps': round(emp_data['current_steps'], 0),
                'recent_sleep': round(emp_data['recent_sleep'], 2),
                'fatigue_score': round(emp_data['fatigue_score'], 2),
                'avg_wake_hour': round(emp_data['avg_wake_hour'], 1),
                'MORNING_score': round(shift_scores['MORNING'], 2),
                'AFTERNOON_score': round(shift_scores['AFTERNOON'], 2),
                'NIGHT_score': round(shift_scores['NIGHT'], 2),
                'DECK_OPERATIONS_score': round(dept_scores['DECK_OPERATIONS'], 2),
                'ENGINE_ROOM_score': round(dept_scores['ENGINE_ROOM'], 2),
                'NAVIGATION_score': round(dept_scores['NAVIGATION'], 2),
                'GALLEY_CATERING_score': round(dept_scores['GALLEY_CATERING'], 2)
            })
        
        recommendations_df = pd.DataFrame(next_day_recommendations)
        
        # Save recommendations
        recommendations_df.to_csv('analysis_output/next_day_shift_dept_recommendations.csv', index=False)
        
        # Analysis
        print(f"\n✓ Next Day Recommendations Generated:")
        print(f"  • Total employees: {len(recommendations_df)}")
        print(f"  • Average combined score: {recommendations_df['combined_score'].mean():.2f}")
        
        # Department distribution
        print(f"\n✓ Recommended Departments for Next Day:")
        dept_counts = recommendations_df['recommended_department'].value_counts()
        for dept, count in dept_counts.items():
            print(f"  • {dept.replace('_', ' ')}: {count} employees")
        
        # Shift distribution
        print(f"\n✓ Recommended Shifts for Next Day:")
        shift_counts = recommendations_df['recommended_shift'].value_counts()
        for shift, count in shift_counts.items():
            print(f"  • {shift}: {count} employees")
        
        # Combined recommendations
        print(f"\n✓ Department + Shift Combinations:")
        combo_counts = recommendations_df.groupby(['recommended_department', 'recommended_shift']).size()
        for (dept, shift), count in combo_counts.items():
            print(f"  • {dept.replace('_', ' ')} + {shift}: {count} employees")
        
        # Save detailed report
        self.save_shift_dept_recommendation_report(recommendations_df)
        
        return recommendations_df
    
    def save_shift_dept_recommendation_report(self, recommendations_df):
        """Save detailed shift and department recommendation report"""
        import os
        os.makedirs('analysis_output', exist_ok=True)
        
        # Create visualization
        fig, axes = plt.subplots(2, 2, figsize=(16, 12))
        
        # Department recommendations
        dept_counts = recommendations_df['recommended_department'].value_counts()
        axes[0, 0].bar(range(len(dept_counts)), dept_counts.values, color='steelblue', alpha=0.7)
        axes[0, 0].set_xticks(range(len(dept_counts)))
        axes[0, 0].set_xticklabels([d.replace('_', '\n') for d in dept_counts.index], fontsize=9)
        axes[0, 0].set_ylabel('Number of Employees')
        axes[0, 0].set_title('Recommended Departments for Next Day', fontweight='bold')
        axes[0, 0].grid(True, alpha=0.3, axis='y')
        
        # Shift recommendations
        shift_counts = recommendations_df['recommended_shift'].value_counts()
        axes[0, 1].bar(range(len(shift_counts)), shift_counts.values, color='forestgreen', alpha=0.7)
        axes[0, 1].set_xticks(range(len(shift_counts)))
        axes[0, 1].set_xticklabels(shift_counts.index, fontsize=10)
        axes[0, 1].set_ylabel('Number of Employees')
        axes[0, 1].set_title('Recommended Shifts for Next Day', fontweight='bold')
        axes[0, 1].grid(True, alpha=0.3, axis='y')
        
        # Combined score distribution
        axes[1, 0].hist(recommendations_df['combined_score'], bins=20, 
                       edgecolor='black', color='coral', alpha=0.7)
        axes[1, 0].set_xlabel('Combined Recommendation Score (0-100)')
        axes[1, 0].set_ylabel('Number of Employees')
        axes[1, 0].set_title('Combined Department + Shift Score Distribution', fontweight='bold')
        axes[1, 0].axvline(recommendations_df['combined_score'].mean(), 
                          color='red', linestyle='--', linewidth=2, label='Mean')
        axes[1, 0].legend()
        axes[1, 0].grid(True, alpha=0.3, axis='y')
        
        # Department-Shift heatmap
        combo_matrix = recommendations_df.groupby(['recommended_department', 'recommended_shift']).size().unstack(fill_value=0)
        sns.heatmap(combo_matrix, annot=True, fmt='d', cmap='YlOrRd', ax=axes[1, 1], cbar_kws={'label': 'Count'})
        axes[1, 1].set_title('Department-Shift Combination Matrix', fontweight='bold')
        axes[1, 1].set_xlabel('Shift')
        axes[1, 1].set_ylabel('Department')
        axes[1, 1].set_yticklabels([d.replace('_', ' ') for d in combo_matrix.index], rotation=0)
        
        plt.tight_layout()
        plt.savefig('analysis_output/next_day_shift_dept_recommendations.png', dpi=300, bbox_inches='tight')
        print("✓ Saved: next_day_shift_dept_recommendations.png")
        
        # Generate text report
        report_lines = []
        report_lines.append("=" * 80)
        report_lines.append("NEXT DAY SHIFT & DEPARTMENT RECOMMENDATIONS")
        report_lines.append("=" * 80)
        report_lines.append("")
        
        report_lines.append("SHIFT REQUIREMENTS:")
        report_lines.append("-" * 80)
        for shift, reqs in self.shift_requirements.items():
            report_lines.append(f"\n{shift}:")
            report_lines.append(f"  Description: {reqs['description']}")
            report_lines.append(f"  Ideal Wake Time: {reqs['ideal_sleep_end'][0]}:00 - {reqs['ideal_sleep_end'][1]}:00")
            report_lines.append(f"  Ideal Heart Rate: {reqs['hr_ideal_range'][0]}-{reqs['hr_ideal_range'][1]} bpm")
            report_lines.append(f"  Alertness Priority: {reqs['alertness_priority'].title()}")
        
        report_lines.append("\n" + "=" * 80)
        report_lines.append("TOP 20 EMPLOYEES - NEXT DAY RECOMMENDATIONS")
        report_lines.append("=" * 80)
        
        top_20 = recommendations_df.nlargest(20, 'combined_score')
        for idx, (_, emp) in enumerate(top_20.iterrows(), 1):
            report_lines.append(f"\n{idx}. {emp['crew_id']}")
            report_lines.append(f"   Recommended: {emp['recommended_department'].replace('_', ' ')} - {emp['recommended_shift']} Shift")
            report_lines.append(f"   Combined Score: {emp['combined_score']:.2f} (Dept: {emp['department_score']:.2f}, Shift: {emp['shift_score']:.2f})")
            report_lines.append(f"   Current: {emp['current_department'].replace('_', ' ')}")
            report_lines.append(f"   Health: HR={emp['current_hr']:.1f} bpm, Steps={emp['current_steps']:.0f}, "
                              f"Sleep={emp['recent_sleep']:.1f}h, Fatigue={emp['fatigue_score']:.1f}")
            report_lines.append(f"   Wake Pattern: {emp['avg_wake_hour']:.1f}:00 average")
        
        report_lines.append("\n" + "=" * 80)
        report_lines.append("SHIFT-WISE BREAKDOWN")
        report_lines.append("=" * 80)
        
        for shift in ['MORNING', 'AFTERNOON', 'NIGHT']:
            shift_emps = recommendations_df[recommendations_df['recommended_shift'] == shift]
            report_lines.append(f"\n{shift} SHIFT ({len(shift_emps)} employees):")
            if len(shift_emps) > 0:
                top_5 = shift_emps.nlargest(5, 'combined_score')
                for idx, (_, emp) in enumerate(top_5.iterrows(), 1):
                    report_lines.append(f"  {idx}. {emp['crew_id']}: {emp['recommended_department'].replace('_', ' ')} "
                                      f"(Score: {emp['combined_score']:.2f})")
        
        report_lines.append("\n" + "=" * 80)
        report_lines.append("DEPARTMENT-WISE BREAKDOWN")
        report_lines.append("=" * 80)
        
        for dept in self.department_requirements.keys():
            dept_emps = recommendations_df[recommendations_df['recommended_department'] == dept]
            report_lines.append(f"\n{dept.replace('_', ' ').title()} ({len(dept_emps)} employees):")
            if len(dept_emps) > 0:
                shift_dist = dept_emps['recommended_shift'].value_counts()
                for shift, count in shift_dist.items():
                    report_lines.append(f"  • {shift}: {count} employees")
        
        report_text = "\n".join(report_lines)
        with open('analysis_output/next_day_shift_dept_recommendation_report.txt', 'w') as f:
            f.write(report_text)
        
        print("✓ Saved: next_day_shift_dept_recommendation_report.txt")

    def input_daily_metrics_and_predict(self, crew_id=None):
        """
        Input daily metrics via popup dialog and predict health score with recommendations.
        
        Parameters:
        -----------
        crew_id : int, optional
            Employee ID. If None, will be asked in the popup.
        """
        try:
            import tkinter as tk
            from tkinter import ttk, messagebox
        except ImportError:
            print("Error: tkinter is required for the popup dialog. Please install it.")
            return None
        
        # Create main window
        root = tk.Tk()
        root.title("Daily Health Metrics Input")
        root.geometry("500x450")
        root.configure(bg='#f0f0f0')
        
        # Variables to store input
        input_data = {}
        
        # Create input fields
        fields = [
            ('crew_id', 'Employee ID (Crew ID):', 'int'),
            ('avg_hr', 'Daily Average Heart Rate (bpm):', 'float'),
            ('avg_temperature', 'Average Temperature (°C):', 'float'),
            ('avg_noise', 'Average Noise Level (dBA):', 'float'),
            ('avg_humidity', 'Average Humidity (%):', 'float'),
            ('steps', 'Total Steps:', 'int'),
            ('work_hours', 'Work Hours:', 'float')
        ]
        
        entries = {}
        
        # Title
        title_label = tk.Label(root, text="Enter Daily Health Metrics", 
                              font=('Arial', 16, 'bold'), bg='#f0f0f0')
        title_label.pack(pady=10)
        
        # Create frame for inputs
        input_frame = tk.Frame(root, bg='#f0f0f0')
        input_frame.pack(pady=10, padx=20, fill='both', expand=True)
        
        for field_name, label_text, field_type in fields:
            row_frame = tk.Frame(input_frame, bg='#f0f0f0')
            row_frame.pack(fill='x', pady=5)
            
            label = tk.Label(row_frame, text=label_text, width=25, anchor='w', bg='#f0f0f0')
            label.pack(side='left', padx=5)
            
            entry = tk.Entry(row_frame, width=15)
            entry.pack(side='left', padx=5)
            
            # Pre-fill crew_id if provided
            if field_name == 'crew_id' and crew_id is not None:
                entry.insert(0, str(crew_id))
            
            entries[field_name] = (entry, field_type)
        
        result_container = {'data': None, 'closed': False}
        
        def submit():
            """Validate and collect input data"""
            try:
                for field_name, (entry, field_type) in entries.items():
                    value = entry.get().strip()
                    if not value:
                        messagebox.showerror("Error", f"Please fill in {field_name.replace('_', ' ').title()}")
                        return
                    
                    if field_type == 'int':
                        input_data[field_name] = int(value)
                    elif field_type == 'float':
                        input_data[field_name] = float(value)
                    else:
                        input_data[field_name] = value
                
                result_container['data'] = input_data.copy()
                root.destroy()
            except ValueError as e:
                messagebox.showerror("Error", f"Invalid input format: {str(e)}")
        
        def cancel():
            """Cancel and close"""
            result_container['closed'] = True
            root.destroy()
        
        # Buttons
        button_frame = tk.Frame(root, bg='#f0f0f0')
        button_frame.pack(pady=20)
        
        submit_btn = tk.Button(button_frame, text="Submit", command=submit, 
                              bg='#4CAF50', fg='white', width=12, height=2)
        submit_btn.pack(side='left', padx=10)
        
        cancel_btn = tk.Button(button_frame, text="Cancel", command=cancel, 
                              bg='#f44336', fg='white', width=12, height=2)
        cancel_btn.pack(side='left', padx=10)
        
        # Run the dialog
        root.mainloop()
        
        # Check if cancelled
        if result_container['closed'] or result_container['data'] is None:
            print("Input cancelled by user.")
            return None
        
        # Process the input and generate predictions/recommendations
        return self._process_daily_input_and_recommend(result_container['data'])
    
    def _process_daily_input_and_recommend(self, input_data):
        """
        Process daily input data and generate health score prediction and recommendations.
        
        Parameters:
        -----------
        input_data : dict
            Dictionary containing daily metrics
        """
        crew_id = input_data['crew_id']
        avg_hr = input_data['avg_hr']
        avg_temperature = input_data['avg_temperature']
        avg_noise = input_data['avg_noise']
        avg_humidity = input_data['avg_humidity']
        steps = input_data['steps']
        work_hours = input_data['work_hours']
        
        # Get historical data for this employee
        if self.merged_df is None:
            print("Error: Data not loaded. Please run load_data() and preprocess_data() first.")
            return None
        
        employee_data = self.merged_df[self.merged_df['crew_id'] == crew_id].copy()
        
        if len(employee_data) == 0:
            print(f"Warning: No historical data found for employee {crew_id}. Using default values.")
            # Use average sleep from all employees as default
            avg_sleep = self.merged_df['total_sleep_hours'].mean() if 'total_sleep_hours' in self.merged_df.columns else 7.0
        else:
            # Calculate average sleep from historical data
            avg_sleep = employee_data['total_sleep_hours'].mean() if 'total_sleep_hours' in employee_data.columns else 7.0
        
        # Analyze sleep cycle trend
        sleep_trend_analysis = self._analyze_sleep_trend(employee_data)
        
        # Calculate health score
        health_score = self.calculate_health_score(avg_hr, steps, avg_sleep, work_hours)
        
        # Generate personalized recommendations
        recommendations = self._generate_personalized_recommendations(
            avg_hr, steps, avg_sleep, work_hours, sleep_trend_analysis, employee_data
        )
        
        # Generate environmental warnings
        env_warnings = self._analyze_environmental_factors(avg_temperature, avg_noise, avg_humidity)
        
        # Display results in a popup
        self._display_results_popup(
            crew_id, health_score, recommendations, env_warnings, 
            avg_hr, steps, avg_sleep, work_hours, avg_temperature, avg_noise, avg_humidity
        )
        
        return {
            'crew_id': crew_id,
            'health_score': health_score,
            'recommendations': recommendations,
            'environmental_warnings': env_warnings,
            'metrics': {
                'avg_hr': avg_hr,
                'steps': steps,
                'sleep_hours': avg_sleep,
                'work_hours': work_hours,
                'avg_temperature': avg_temperature,
                'avg_noise': avg_noise,
                'avg_humidity': avg_humidity
            }
        }
    
    def _analyze_sleep_trend(self, employee_data):
        """
        Analyze sleep cycle trend from historical data.
        
        Parameters:
        -----------
        employee_data : pd.DataFrame
            Historical data for the employee
        
        Returns:
        --------
        dict : Sleep trend analysis results
        """
        if len(employee_data) == 0 or 'total_sleep_hours' not in employee_data.columns:
            return {
                'trend': 'insufficient_data',
                'avg_sleep': 7.0,
                'recent_avg': 7.0,
                'deficiency_detected': False,
                'message': 'Insufficient historical data for sleep trend analysis'
            }
        
        # Calculate average sleep
        avg_sleep = employee_data['total_sleep_hours'].mean()
        
        # Get recent 7 days average
        if len(employee_data) >= 7:
            recent_avg = employee_data['total_sleep_hours'].tail(7).mean()
        else:
            recent_avg = avg_sleep
        
        # Detect deficiency (less than 7 hours is considered deficient)
        deficiency_detected = recent_avg < 7.0
        
        # Determine trend
        if len(employee_data) >= 7:
            recent_7 = employee_data['total_sleep_hours'].tail(7).mean()
            previous_7 = employee_data['total_sleep_hours'].tail(14).head(7).mean() if len(employee_data) >= 14 else recent_7
            if recent_7 < previous_7 - 0.5:
                trend = 'decreasing'
            elif recent_7 > previous_7 + 0.5:
                trend = 'increasing'
            else:
                trend = 'stable'
        else:
            trend = 'insufficient_data'
        
        return {
            'trend': trend,
            'avg_sleep': avg_sleep,
            'recent_avg': recent_avg,
            'deficiency_detected': deficiency_detected,
            'message': f'Recent 7-day average: {recent_avg:.1f} hours'
        }
    
    def _generate_personalized_recommendations(self, hr, steps, sleep, work_hours, sleep_trend, employee_data):
        """
        Generate personalized health recommendations.
        
        Parameters:
        -----------
        hr : float
            Heart rate
        steps : int
            Step count
        sleep : float
            Sleep hours
        work_hours : float
            Work hours
        sleep_trend : dict
            Sleep trend analysis
        employee_data : pd.DataFrame
            Historical employee data
        
        Returns:
        --------
        list : List of recommendation strings
        """
        recommendations = []
        
        # Sleep recommendations - based on sleep cycle trend
        if sleep_trend['deficiency_detected']:
            recommendations.append(
                f"⚠️ SLEEP DEFICIENCY FOUND: According to your sleep cycle trend, you're averaging "
                f"{sleep_trend['recent_avg']:.1f} hours of sleep, which is below the recommended 7+ hours. "
                f"Your historical data shows a concerning pattern. Consider improving your sleep schedule "
                f"and maintaining consistent sleep hours for better health and recovery."
            )
        elif sleep_trend['trend'] == 'decreasing':
            recommendations.append(
                f"⚠️ SLEEP TREND WARNING: According to your sleep cycle trend, your sleep hours are decreasing. "
                f"Recent average: {sleep_trend['recent_avg']:.1f} hours. This trend may lead to sleep deficiency. "
                f"Take proactive steps to improve your sleep schedule."
            )
        
        if sleep < 7.0:
            recommendations.append(
                f"💤 SLEEP: You got {sleep:.1f} hours of sleep today. Aim for at least 7-8 hours "
                f"for optimal health and recovery."
            )
        elif sleep >= 7.0 and sleep < 8.0:
            recommendations.append(
                f"✅ SLEEP: You got {sleep:.1f} hours of sleep today, which is within the acceptable range. "
                f"Consider aiming for 8 hours for optimal recovery."
            )
        else:
            recommendations.append(
                f"✅ SLEEP: Excellent! You got {sleep:.1f} hours of sleep today, which is optimal for health."
            )
        
        # Heart rate recommendations - explicit high/low warnings
        if hr < 60:
            recommendations.append(
                f"⚠️ HEART RATE (LOW): Your heart rate ({hr:.0f} bpm) is below the normal range (60-80 bpm). "
                f"This low heart rate may indicate bradycardia. Consider consulting a healthcare provider "
                f"if this persists or if you experience symptoms like dizziness or fatigue."
            )
        elif hr > 100:
            recommendations.append(
                f"⚠️ HEART RATE (HIGH): Your heart rate ({hr:.0f} bpm) is elevated above normal (60-80 bpm). "
                f"This high heart rate could indicate stress, overexertion, dehydration, or health concerns. "
                f"Consider rest, hydration, and monitoring. If persistent, consult a healthcare provider."
            )
        elif hr > 80:
            recommendations.append(
                f"⚠️ HEART RATE (ELEVATED): Your heart rate ({hr:.0f} bpm) is slightly above the ideal range (60-80 bpm). "
                f"Monitor your heart rate and consider stress management techniques, adequate rest, and hydration."
            )
        else:
            recommendations.append(
                f"✅ HEART RATE: Your heart rate ({hr:.0f} bpm) is within the healthy range (60-80 bpm)."
            )
        
        # Work hours recommendations - flag if > 10 hours
        if work_hours > 10:
            recommendations.append(
                f"🚨 WORK HOURS WARNING: You worked {work_hours:.1f} hours today, which exceeds the allowed "
                f"maximum of 10 hours. Extended work hours can lead to fatigue, decreased performance, "
                f"and health issues. This is a critical concern - ensure you take adequate breaks, rest, "
                f"and consider reducing work hours to maintain your health and safety."
            )
        elif work_hours > 8:
            recommendations.append(
                f"⏰ WORK HOURS: You worked {work_hours:.1f} hours today. While within limits, "
                f"ensure you're getting adequate rest and breaks to prevent fatigue."
            )
        else:
            recommendations.append(
                f"✅ WORK HOURS: Your work hours ({work_hours:.1f}) are within healthy limits."
            )
        
        # Step count recommendations - flag if < 5000, healthy range 7000-10000
        if steps < 5000:
            recommendations.append(
                f"⚠️ LOW STEP COUNT: Your step count ({steps:,}) is below the minimum threshold (5,000 steps). "
                f"Considering 7,000-10,000 steps as a healthy average, you need to significantly increase "
                f"your daily activity. Low step count can impact cardiovascular health and overall fitness. "
                f"Try to incorporate more walking and physical activity into your daily routine."
            )
        elif steps < 7000:
            recommendations.append(
                f"⚠️ STEP COUNT BELOW IDEAL: Your step count ({steps:,}) is below the healthy average range "
                f"(7,000-10,000 steps). Try to increase activity gradually to reach the healthy average "
                f"for better cardiovascular health and fitness."
            )
        elif steps >= 7000 and steps <= 10000:
            recommendations.append(
                f"✅ STEPS: Your step count ({steps:,}) is within the healthy range (7,000-10,000 steps). "
                f"Keep up the good activity level!"
            )
        elif steps > 10000:
            recommendations.append(
                f"✅ STEPS: Excellent! Your step count ({steps:,}) exceeds the healthy range. "
                f"Keep up the great activity level!"
            )
        
        return recommendations
    
    def _analyze_environmental_factors(self, temperature, noise, humidity):
        """
        Analyze environmental factors and generate warnings.
        
        Parameters:
        -----------
        temperature : float
            Average temperature in °C
        noise : float
            Average noise level in dBA
        humidity : float
            Average humidity in %
        
        Returns:
        --------
        list : List of environmental warning strings
        """
        warnings = []
        
        # Temperature analysis - as warning blocks
        # Normal range: 20-26°C, Comfortable: 18-28°C, High risk: >30°C, Low risk: <15°C
        if temperature > 30:
            warnings.append(
                f"🚨 HIGH TEMPERATURE WARNING: High temperature detected today ({temperature:.1f}°C). "
                f"This exceeds safe working conditions (>30°C). High temperature can lead to heat stress, "
                f"dehydration, and heat-related illnesses. Ensure adequate hydration, cooling measures, "
                f"frequent breaks, and proper ventilation. Monitor for symptoms of heat exhaustion."
            )
        elif temperature > 28:
            warnings.append(
                f"⚠️ ELEVATED TEMPERATURE: Temperature is elevated today ({temperature:.1f}°C). "
                f"Monitor for heat stress symptoms, maintain proper hydration, and take regular breaks "
                f"in cooler areas if possible."
            )
        elif temperature < 15:
            warnings.append(
                f"🚨 LOW TEMPERATURE WARNING: Low temperature detected today ({temperature:.1f}°C). "
                f"Low temperature can lead to cold stress, hypothermia risk, and decreased dexterity. "
                f"Ensure proper insulation, protective clothing, and protection from cold exposure. "
                f"Monitor for signs of cold stress."
            )
        else:
            warnings.append(
                f"✅ TEMPERATURE: Temperature ({temperature:.1f}°C) is within acceptable range (15-30°C)."
            )
        
        # Noise analysis - threshold of human ear warnings
        # Normal conversation: 60 dBA, OSHA limit: 90 dBA, Threshold of pain: 120-140 dBA
        # Human ear threshold for damage: ~85 dBA for prolonged exposure
        if noise >= 90:
            warnings.append(
                f"🚨 NOISE LEVEL WARNING: Noise levels reached {noise:.1f} dBA today, exceeding the threshold "
                f"of human ear safety (90 dBA OSHA limit). This level has reached the threshold that can cause "
                f"hearing damage with prolonged exposure. Use hearing protection immediately and limit exposure time. "
                f"Prolonged exposure at this level can cause permanent hearing loss."
            )
        elif noise >= 85:
            warnings.append(
                f"⚠️ NOISE LEVEL APPROACHING THRESHOLD: Noise levels are {noise:.1f} dBA today, approaching "
                f"the threshold of human ear safety (85-90 dBA). Consider using hearing protection for extended "
                f"exposure to prevent potential hearing damage."
            )
        elif noise >= 70:
            warnings.append(
                f"⚠️ MODERATE NOISE: Noise levels are {noise:.1f} dBA today. Monitor exposure time and "
                f"consider protection if working for extended periods (>8 hours)."
            )
        else:
            warnings.append(
                f"✅ NOISE: Noise level ({noise:.1f} dBA) is within acceptable range (<70 dBA)."
            )
        
        # Humidity analysis - high/low warnings
        # Comfortable range: 30-60%, High: >60%, Low: <30%
        if humidity > 70:
            warnings.append(
                f"🚨 HIGH HUMIDITY WARNING: High humidity level detected today ({humidity:.1f}%). "
                f"This is significantly above the comfortable range (30-60%). High humidity can affect comfort, "
                f"increase heat stress (especially when combined with high temperature), promote mold growth, "
                f"and impact respiratory health. Ensure proper ventilation and dehumidification if possible."
            )
        elif humidity > 60:
            warnings.append(
                f"⚠️ ELEVATED HUMIDITY: Humidity is elevated today ({humidity:.1f}%), above the comfortable "
                f"range (30-60%). Monitor for discomfort, ensure proper ventilation, and be aware of increased "
                f"heat stress risk when combined with high temperature."
            )
        elif humidity < 30:
            warnings.append(
                f"🚨 LOW HUMIDITY WARNING: Low humidity level detected today ({humidity:.1f}%), below the "
                f"comfortable range (30-60%). Low humidity can cause dry skin, respiratory irritation, "
                f"increased static electricity, and discomfort. Consider using humidification if available "
                f"and ensure adequate hydration."
            )
        else:
            warnings.append(
                f"✅ HUMIDITY: Humidity ({humidity:.1f}%) is within the comfortable range (30-60%)."
            )
        
        return warnings
    
    def _display_results_popup(self, crew_id, health_score, recommendations, env_warnings, 
                               hr, steps, sleep, work_hours, temp, noise, humidity):
        """
        Display results in a popup window.
        
        Parameters:
        -----------
        crew_id : int
            Employee ID
        health_score : float
            Calculated health score
        recommendations : list
            List of personalized recommendations
        env_warnings : list
            List of environmental warnings
        hr, steps, sleep, work_hours, temp, noise, humidity : float
            Input metrics
        """
        try:
            import tkinter as tk
            from tkinter import ttk, scrolledtext
        except ImportError:
            print("Error: tkinter is required for displaying results.")
            return
        
        # Create results window
        result_window = tk.Tk()
        result_window.title(f"Health Analysis Results - Employee {crew_id}")
        result_window.geometry("800x700")
        result_window.configure(bg='#f0f0f0')
        
        # Title
        title_label = tk.Label(result_window, text=f"Health Analysis for Employee {crew_id}", 
                              font=('Arial', 18, 'bold'), bg='#f0f0f0', fg='#1f77b4')
        title_label.pack(pady=15)
        
        # Health Score Display
        score_frame = tk.Frame(result_window, bg='#ffffff', relief='raised', bd=2)
        score_frame.pack(pady=10, padx=20, fill='x')
        
        score_label = tk.Label(score_frame, text="HEALTH SCORE", 
                              font=('Arial', 12, 'bold'), bg='#ffffff')
        score_label.pack(pady=5)
        
        # Color code health score
        if health_score >= 80:
            score_color = '#4CAF50'  # Green
        elif health_score >= 60:
            score_color = '#FF9800'  # Orange
        else:
            score_color = '#f44336'  # Red
        
        score_value = tk.Label(score_frame, text=f"{health_score:.1f}/100", 
                              font=('Arial', 24, 'bold'), bg='#ffffff', fg=score_color)
        score_value.pack(pady=10)
        
        # Metrics Summary
        metrics_frame = tk.Frame(result_window, bg='#f0f0f0')
        metrics_frame.pack(pady=10, padx=20, fill='x')
        
        metrics_title = tk.Label(metrics_frame, text="Today's Metrics", 
                                 font=('Arial', 12, 'bold'), bg='#f0f0f0')
        metrics_title.pack(anchor='w')
        
        metrics_text = (
            f"• Heart Rate: {hr:.0f} bpm\n"
            f"• Steps: {steps:,}\n"
            f"• Sleep Hours: {sleep:.1f} hrs\n"
            f"• Work Hours: {work_hours:.1f} hrs\n"
            f"• Temperature: {temp:.1f}°C\n"
            f"• Noise: {noise:.1f} dBA\n"
            f"• Humidity: {humidity:.1f}%"
        )
        metrics_label = tk.Label(metrics_frame, text=metrics_text, 
                                font=('Arial', 10), bg='#f0f0f0', justify='left', anchor='w')
        metrics_label.pack(anchor='w', pady=5)
        
        # Create notebook for tabs
        notebook = ttk.Notebook(result_window)
        notebook.pack(pady=10, padx=20, fill='both', expand=True)
        
        # Personalized Recommendations Tab
        rec_frame = tk.Frame(notebook, bg='#ffffff')
        notebook.add(rec_frame, text='Personalized Recommendations')
        
        rec_title = tk.Label(rec_frame, text="Personalized Health Recommendations", 
                            font=('Arial', 12, 'bold'), bg='#ffffff')
        rec_title.pack(pady=10)
        
        rec_text = scrolledtext.ScrolledText(rec_frame, wrap=tk.WORD, width=70, height=15,
                                             font=('Arial', 10), bg='#ffffff')
        rec_text.pack(pady=10, padx=10, fill='both', expand=True)
        
        for rec in recommendations:
            rec_text.insert(tk.END, rec + "\n\n")
        rec_text.config(state='disabled')
        
        # Environmental Analysis Tab - Display as warning blocks
        env_frame = tk.Frame(notebook, bg='#f0f0f0')
        notebook.add(env_frame, text='Environmental Analysis')
        
        env_title = tk.Label(env_frame, text="Environmental Factor Warnings & Alerts", 
                            font=('Arial', 14, 'bold'), bg='#f0f0f0', fg='#d32f2f')
        env_title.pack(pady=15)
        
        # Create scrollable canvas for warning blocks
        canvas = tk.Canvas(env_frame, bg='#f0f0f0', highlightthickness=0)
        scrollbar = ttk.Scrollbar(env_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg='#f0f0f0')
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # Display each warning as a prominent block
        for i, warning in enumerate(env_warnings):
            # Determine warning level and color
            if '🚨' in warning or 'WARNING' in warning.upper():
                bg_color = '#ffebee'  # Light red
                border_color = '#d32f2f'  # Red
                text_color = '#c62828'  # Dark red
            elif '⚠️' in warning or 'ELEVATED' in warning.upper() or 'APPROACHING' in warning.upper():
                bg_color = '#fff3e0'  # Light orange
                border_color = '#f57c00'  # Orange
                text_color = '#e65100'  # Dark orange
            else:
                bg_color = '#e8f5e9'  # Light green
                border_color = '#4caf50'  # Green
                text_color = '#2e7d32'  # Dark green
            
            # Create warning block frame
            warning_block = tk.Frame(scrollable_frame, bg=bg_color, relief='solid', bd=2)
            warning_block.pack(pady=8, padx=15, fill='x')
            
            # Add border highlight
            border_frame = tk.Frame(warning_block, bg=border_color, height=3)
            border_frame.pack(fill='x', side='top')
            
            # Warning text
            warning_label = tk.Label(warning_block, text=warning, 
                                    font=('Arial', 10), bg=bg_color, fg=text_color,
                                    wraplength=700, justify='left', anchor='w')
            warning_label.pack(pady=10, padx=15, fill='x')
        
        # Add mouse wheel support for canvas scrolling
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        
        canvas.bind_all("<MouseWheel>", _on_mousewheel)
        
        canvas.pack(side="left", fill="both", expand=True, padx=10, pady=10)
        scrollbar.pack(side="right", fill="y")
        
        # Close button
        close_btn = tk.Button(result_window, text="Close", command=result_window.destroy,
                             bg='#2196F3', fg='white', width=15, height=2, font=('Arial', 10, 'bold'))
        close_btn.pack(pady=15)
        
        # Run the window
        result_window.mainloop()


def main():
    """Main execution function"""
    print("=" * 80)
    print("SEAFARER EMPLOYEE DATA ANALYSIS POC")
    print("=" * 80)
    
    analyzer = SeafarerDataAnalyzer()
    
    # Execute analysis pipeline
    analyzer.load_data()
    analyzer.preprocess_data()
    analyzer.assign_ages()  # Assign ages and age groups to employees
    analyzer.assign_departments()  # Assign departments to employees
    analyzer.exploratory_data_analysis()
    analyzer.statistical_modeling()
    analyzer.generate_insights()
    analyzer.create_dashboard_summary()
    
    # Department recommendation system
    recommendations = analyzer.department_recommendation_system()
    
    # Shift and Department recommendation system for next day
    next_day_recommendations = analyzer.shift_and_department_recommendation_system()
    
    print("\n" + "=" * 80)
    print("ANALYSIS COMPLETE!")
    print("=" * 80)
    print("\nAll outputs saved to 'analysis_output' directory:")
    print("  • health_metrics_distribution.png")
    print("  • correlation_matrix.png")
    print("  • time_series_trends.png")
    print("  • hr_prediction_model.png")
    print("  • comprehensive_dashboard.png")
    print("  • department_recommendations.png")
    print("  • department_health_analysis.png")
    print("  • employee_summary_stats.csv")
    print("  • employee_health_scores.csv")
    print("  • hr_model_feature_importance.csv")
    print("  • department_recommendations.csv")
    print("  • next_day_shift_dept_recommendations.csv")
    print("  • next_day_shift_dept_recommendations.png")
    print("  • insights_and_inferences.txt")
    print("  • department_recommendation_report.txt")
    print("  • next_day_shift_dept_recommendation_report.txt")


if __name__ == "__main__":
    main()

