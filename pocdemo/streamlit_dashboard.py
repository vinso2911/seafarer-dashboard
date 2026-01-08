"""
Streamlit Dashboard for Seafarer Employee Data Analysis
Interactive dashboard for viewing health metrics, recommendations, and insights
"""

import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import os
from main_analysis import SeafarerDataAnalyzer
from ai_agent import SeafarerAIAgent
import warnings
warnings.filterwarnings('ignore')

# Page configuration
st.set_page_config(
    page_title="Seafarer Employee Health Dashboard",
    page_icon="⚓",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Set environment variable to use polling file watcher (avoids inotify limit issues)
# This prevents "inotify watch limit reached" errors
if 'STREAMLIT_SERVER_FILE_WATCHER_TYPE' not in os.environ:
    os.environ['STREAMLIT_SERVER_FILE_WATCHER_TYPE'] = 'poll'

# Custom CSS
st.markdown("""
    <style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        padding: 1rem 0;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #1f77b4;
    }
    .stAlert {
        margin-top: 1rem;
    }
    </style>
""", unsafe_allow_html=True)

@st.cache_data
def load_analysis_data():
    """Load and cache analysis data"""
    import os
    
    # Determine data directory - works both locally and on Railway/Cloud
    # Try multiple possible locations
    current_dir = os.path.dirname(os.path.abspath(__file__))
    possible_dirs = [
        current_dir,  # Same directory as streamlit_dashboard.py
        '.',  # Current working directory
        os.path.join(current_dir, 'pocdemo'),  # If running from parent
        os.getcwd(),  # Working directory
    ]
    
    data_dir = None
    test_file = 'heartrate_data_nov2025.csv'
    
    for dir_path in possible_dirs:
        test_path = os.path.join(dir_path, test_file)
        if os.path.exists(test_path):
            data_dir = dir_path
            break
    
    if data_dir is None:
        # Show debug info
        st.error("❌ **Data files not found!**")
        st.error(f"**Current directory:** `{os.getcwd()}`")
        st.error(f"**Script directory:** `{current_dir}`")
        st.error(f"**Looking for:** `{test_file}`")
        st.error("**Checked directories:**")
        for dir_path in possible_dirs:
            st.error(f"  - `{dir_path}`")
            if os.path.exists(dir_path):
                files = os.listdir(dir_path)
                csv_files = [f for f in files if f.endswith('.csv')]
                st.error(f"    (Contains {len(csv_files)} CSV files: {', '.join(csv_files[:5])}...)")
        st.stop()
    
    try:
        analyzer = SeafarerDataAnalyzer(data_dir=data_dir)
        analyzer.load_data()
        analyzer.preprocess_data()
        analyzer.assign_ages()  # Assign ages and age groups to employees
        analyzer.assign_departments()
        
        # Try to load models if they exist (from previous analysis run)
        # Models are trained during statistical_modeling() which may not be cached
        # So we'll train them if not available
        if not hasattr(analyzer, 'hr_model') or analyzer.hr_model is None:
            try:
                analyzer.statistical_modeling()
            except Exception as e:
                st.warning(f"⚠️ Could not load models: {e}. Predictions will not be available.")
        
        return analyzer
    except FileNotFoundError as e:
        st.error(f"❌ **File not found:** {e}")
        st.error(f"**Data directory used:** `{data_dir}`")
        st.error("**Please ensure all CSV data files are in the repository.**")
        st.stop()
    except Exception as e:
        st.error(f"❌ **Error loading data:** {e}")
        st.error(f"**Data directory used:** `{data_dir}`")
        import traceback
        st.error(f"**Traceback:**\n```\n{traceback.format_exc()}\n```")
        st.stop()

@st.cache_data
def run_recommendations(_analyzer):
    """Run recommendation systems and cache results"""
    try:
        dept_recommendations = _analyzer.department_recommendation_system()
    except Exception as e:
        st.warning(f"Department recommendations error: {e}")
        dept_recommendations = pd.DataFrame()
    
    try:
        shift_recommendations = _analyzer.shift_and_department_recommendation_system()
    except Exception as e:
        st.warning(f"Shift recommendations error: {e}")
        shift_recommendations = pd.DataFrame()
    
    return dept_recommendations, shift_recommendations

def check_and_award_goals(analyzer, crew_id, avg_hr, steps, sleep_hours, work_hours, health_score, employee_data=None):
    """
    Shared goal checking function used by both Health Assessment and Gamification tabs.
    
    Parameters:
    -----------
    analyzer : SeafarerDataAnalyzer
        The analyzer instance
    crew_id : int
        Employee ID
    avg_hr : float
        Average heart rate
    steps : int
        Total steps
    sleep_hours : float
        Sleep hours
    work_hours : float
        Work hours
    health_score : float
        Calculated health score
    employee_data : pd.DataFrame, optional
        Historical employee data for calculating averages
        
    Returns:
    --------
    dict : Goals data with completion status, points, and badges
    """
    # Get historical data if not provided
    if employee_data is None:
        employee_data = analyzer.merged_df[analyzer.merged_df['crew_id'] == crew_id].copy()
    
    # Calculate averages from historical data (last 30 days or all available)
    if len(employee_data) > 0:
        employee_data['date'] = pd.to_datetime(employee_data['date'])
        employee_data_sorted = employee_data.sort_values('date')
        last_30_days = employee_data_sorted.tail(30) if len(employee_data_sorted) >= 30 else employee_data_sorted
        
        avg_steps = last_30_days['total_steps'].mean() if 'total_steps' in last_30_days.columns else steps
        avg_sleep = last_30_days['total_sleep_hours'].mean() if 'total_sleep_hours' in last_30_days.columns else sleep_hours
    else:
        # Use current values as averages if no historical data
        avg_steps = steps
        avg_sleep = sleep_hours
    
    # Define goals with updated point values
    goals = {
        'steps': {
            'name': '🏃 Steps Goal',
            'description': 'Complete more steps than average',
            'current': steps,
            'target': avg_steps,
            'completed': steps >= avg_steps,
            'points': 50,
            'badge': '🏃 Steps Champion',
            'badge_color': '#2ecc71'
        },
        'sleep': {
            'name': '💤 Sleep Goal',
            'description': 'Get sleep ≥ average',
            'current': sleep_hours,
            'target': avg_sleep,
            'completed': sleep_hours >= avg_sleep,
            'points': 50,
            'badge': '💤 Sleep Master',
            'badge_color': '#3498db'
        },
        'heart_rate': {
            'name': '❤️ Heart Rate Goal',
            'description': 'Maintain HR within 60-90 bpm',
            'current': avg_hr,
            'target_min': 60,
            'target_max': 90,
            'completed': 60 <= avg_hr <= 90,
            'points': 30,
            'badge': '❤️ Heart Health Hero',
            'badge_color': '#e74c3c'
        },
        'work_life': {
            'name': '⚖️ Work-Life Balance',
            'description': 'Keep work hours between 5-10 hours',
            'current': work_hours,
            'target_min': 5,
            'target_max': 10,
            'completed': 5 <= work_hours <= 10,
            'points': 40,
            'badge': '⚖️ Balance Master',
            'badge_color': '#9b59b6'
        },
        'health_score': {
            'name': '⭐ Health Score Goal',
            'description': 'Achieve health score ≥ 70',
            'current': health_score,
            'target': 70,
            'completed': health_score >= 70,
            'points': 100,
            'badge': '🌟 Health Star',
            'badge_color': '#f39c12'
        }
    }
    
    # Calculate total points
    total_points = sum(goal['points'] for goal in goals.values() if goal['completed'])
    total_possible = sum(goal['points'] for goal in goals.values())
    completion_rate = (total_points / total_possible * 100) if total_possible > 0 else 0
    
    # Get completed goals
    completed_goals = [name for name, goal in goals.items() if goal['completed']]
    
    return {
        'goals': goals,
        'total_points': total_points,
        'total_possible': total_possible,
        'completion_rate': completion_rate,
        'completed_goals': completed_goals,
        'avg_steps': avg_steps,
        'avg_sleep': avg_sleep
    }

def main():
    """Main dashboard function"""
    
    # Header
    st.markdown('<h1 class="main-header">⚓ Seafarer Employee Health & Activity Dashboard</h1>', 
                unsafe_allow_html=True)
    st.markdown("---")
    
    # Sidebar navigation
    st.sidebar.title("🧭 Navigation")
    page = st.sidebar.radio(
        "Select Page",
        ["🏠 Overview", "💓 Health Metrics", "👔 Workforce Assignment System", 
         "👥 Age Group Insights", "🔍 Detailed Insights", "📈 Model Performance", "👤 Employee Details", "🩺 Digital Health Coach", "🎮 Gamification", "🤖 AI Assistant"]
    )
    
    # Load data
    with st.spinner("Loading data and running analysis..."):
        try:
            analyzer = load_analysis_data()
            dept_recs, shift_recs = run_recommendations(analyzer)
        except Exception as e:
            st.error(f"Error loading data: {e}")
            st.stop()
    
    # Page routing
    if page == "🏠 Overview":
        show_overview(analyzer, dept_recs, shift_recs)
    elif page == "💓 Health Metrics":
        show_health_metrics(analyzer)
    elif page == "👔 Workforce Assignment System":
        show_workforce_assignment_system(analyzer, dept_recs, shift_recs)
    elif page == "👥 Age Group Insights":
        show_age_group_insights(analyzer)
    elif page == "🔍 Detailed Insights":
        show_detailed_insights(analyzer)
    elif page == "📈 Model Performance":
        show_model_performance(analyzer)
    elif page == "👤 Employee Details":
        show_employee_details(analyzer, dept_recs, shift_recs)
    elif page == "🩺 Digital Health Coach":
        show_daily_health_prediction(analyzer)
    elif page == "🎮 Gamification":
        show_gamification(analyzer)
    elif page == "🤖 AI Assistant":
        show_ai_assistant(analyzer, dept_recs, shift_recs)

def show_overview(analyzer, dept_recs, shift_recs):
    """Display overview dashboard"""
    st.header("📊 Dashboard Overview")
    
    # Key metrics
    col1, col2, col3, col4 = st.columns(4)
    
    total_employees = len(analyzer.merged_df['crew_id'].unique())
    avg_hr = analyzer.merged_df['hr_mean'].mean()
    avg_steps = analyzer.merged_df['total_steps'].mean()
    avg_sleep = analyzer.merged_df['total_sleep_hours'].mean()
    
    with col1:
        st.metric("Total Employees", f"{total_employees}")
    with col2:
        st.metric("Avg Heart Rate", f"{avg_hr:.1f} bpm")
    with col3:
        st.metric("Avg Daily Steps", f"{avg_steps:.0f}")
    with col4:
        st.metric("Avg Sleep Hours", f"{avg_sleep:.2f} hrs")
    
    st.markdown("---")
    
    # Department distribution
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📋 Current Department Distribution")
        dept_counts = analyzer.employee_departments['current_department'].value_counts()
        fig = px.pie(
            values=dept_counts.values,
            names=[d.replace('_', ' ') for d in dept_counts.index],
            title="Employees by Department"
        )
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.subheader("🕐 Recommended Shift Distribution")
        if len(shift_recs) > 0:
            shift_counts = shift_recs['recommended_shift'].value_counts()
            fig = px.bar(
                x=shift_counts.index,
                y=shift_counts.values,
                title="Next Day Shift Recommendations",
                labels={'x': 'Shift', 'y': 'Number of Employees'},
                color=shift_counts.values,
                color_continuous_scale="Blues"
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No shift recommendations available yet.")
    
    # Health risk summary
    st.subheader("⚠️ Health Risk Summary")
    col1, col2, col3 = st.columns(3)
    
    high_hr = len(analyzer.merged_df[analyzer.merged_df['hr_mean'] > 100]['crew_id'].unique())
    # Calculate average sleep per employee, then count those with average < 5 hours
    avg_sleep_per_employee = analyzer.merged_df.groupby('crew_id')['total_sleep_hours'].mean()
    low_sleep = len(avg_sleep_per_employee[avg_sleep_per_employee < 5])
    # Calculate average steps per employee, then count those with average < 6000 steps
    avg_steps_per_employee = analyzer.merged_df.groupby('crew_id')['total_steps'].mean()
    low_activity = len(avg_steps_per_employee[avg_steps_per_employee < 6000])
    
    with col1:
        st.metric("High Heart Rate (>100 bpm)", f"{high_hr} employees", 
                 delta=f"{high_hr/total_employees*100:.1f}%")
    with col2:
        st.metric("Insufficient Sleep (<5 hrs)", f"{low_sleep} employees",
                 delta=f"{low_sleep/total_employees*100:.1f}%")
    with col3:
        st.metric("Low Activity (<6000 steps)", f"{low_activity} employees",
                 delta=f"{low_activity/total_employees*100:.1f}%")
    
    # Top recommendations
    st.subheader("🎯 Top Recommendations")
    col1, col2 = st.columns(2)
    
    with col1:
        st.write("**Top 5 Department Reassignments Needed:**")
        reassign = dept_recs[
            dept_recs['current_department'] != dept_recs['recommended_department']
        ].nlargest(5, 'recommendation_score')
        
        for idx, (_, emp) in enumerate(reassign.iterrows(), 1):
            dept_change = f"{emp['current_department'].replace('_', ' ')} → {emp['recommended_department'].replace('_', ' ')}"
            score_text = f"(Score: {emp['recommendation_score']:.1f})"
            
            # Get reason if available
            reason_text = ""
            if 'recommendation_reason' in reassign.columns and pd.notna(emp.get('recommendation_reason', None)):
                reason_text = f"<br><small style='color: #666;'>💡 {emp['recommendation_reason']}</small>"
            else:
                # Generate reason from available data
                reasons = []
                hr = emp.get('hr_mean', 0)
                sleep = emp.get('total_sleep_hours', 0)
                steps = emp.get('total_steps', 0)
                work_hours = emp.get('total_work_hours', 0)
                
                if hr > 0:
                    if hr > 100:
                        reasons.append(f"High HR ({hr:.1f} bpm)")
                    elif hr < 60:
                        reasons.append(f"Low HR ({hr:.1f} bpm)")
                
                if sleep > 0 and sleep < 5:
                    reasons.append(f"Insufficient sleep ({sleep:.1f}h)")
                
                if steps > 0 and steps < 5000:
                    reasons.append(f"Low activity ({steps:.0f} steps)")
                
                if work_hours > 10:
                    reasons.append(f"Heavy workload ({work_hours:.1f}h)")
                
                if reasons:
                    reason_text = f"<br><small style='color: #666;'>💡 {' | '.join(reasons)}</small>"
            
            st.markdown(f"{idx}. **{emp['crew_id']}**: {dept_change} {score_text}{reason_text}", unsafe_allow_html=True)
    
    with col2:
        st.write("**Top 5 Next Day Assignments:**")
        top_assignments = shift_recs.nlargest(5, 'combined_score')
        for idx, (_, emp) in enumerate(top_assignments.iterrows(), 1):
            st.write(f"{idx}. **{emp['crew_id']}**: {emp['recommended_department'].replace('_', ' ')} - "
                    f"{emp['recommended_shift']} Shift (Score: {emp['combined_score']:.1f})")

def show_health_metrics(analyzer):
    """Display health metrics analysis"""
    st.header("💓 Health Metrics Analysis")
    
    # Filters
    col1, col2 = st.columns(2)
    with col1:
        selected_employees = st.multiselect(
            "Select Employees (leave empty for all)",
            options=sorted(analyzer.merged_df['crew_id'].unique()),
            default=[]
        )
    with col2:
        date_range = st.date_input(
            "Date Range",
            value=(
                analyzer.merged_df['date'].min(),
                analyzer.merged_df['date'].max()
            ),
            min_value=analyzer.merged_df['date'].min(),
            max_value=analyzer.merged_df['date'].max()
        )
    
    # Filter data
    filtered_df = analyzer.merged_df.copy()
    if selected_employees:
        filtered_df = filtered_df[filtered_df['crew_id'].isin(selected_employees)]
    if isinstance(date_range, tuple) and len(date_range) == 2:
        filtered_df = filtered_df[
            (filtered_df['date'] >= pd.to_datetime(date_range[0])) &
            (filtered_df['date'] <= pd.to_datetime(date_range[1]))
        ]
    
    # Time series charts
    st.subheader("📈 Time Series Trends")
    
    col1, col2 = st.columns(2)
    
    with col1:
        daily_agg = filtered_df.groupby('date').agg({
            'hr_mean': 'mean',
            'total_steps': 'mean',
            'total_work_hours': 'mean'
        }).reset_index()
        
        # Generate predictions if models are available
        hr_predictions = None
        if hasattr(analyzer, 'hr_model') and hasattr(analyzer, 'predict_hr_and_sleep'):
            try:
                hr_pred, _ = analyzer.predict_hr_and_sleep(filtered_df)
                if hr_pred is not None:
                    filtered_df_with_pred = filtered_df.copy()
                    filtered_df_with_pred['hr_predicted'] = hr_pred
                    daily_agg_pred = filtered_df_with_pred.groupby('date').agg({
                        'hr_predicted': 'mean'
                    }).reset_index()
                    hr_predictions = daily_agg_pred['hr_predicted'].values
            except Exception as e:
                pass
        
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=daily_agg['date'],
            y=daily_agg['hr_mean'],
            mode='lines+markers',
            name='Heart Rate (Actual)',
            line=dict(color='red', width=2)
        ))
        if hr_predictions is not None:
            fig.add_trace(go.Scatter(
                x=daily_agg['date'],
                y=hr_predictions,
                mode='lines+markers',
                name='Heart Rate (Predicted)',
                line=dict(color='red', width=2, dash='dash'),
                opacity=0.7
            ))
        fig.update_layout(
            title='Average Heart Rate Trend',
            xaxis_title='Date',
            yaxis_title='Heart Rate (bpm)',
            height=400,
            legend=dict(x=0.02, y=0.98)
        )
        st.plotly_chart(fig, use_container_width=True)
        
        # Add work hours chart
        if 'total_work_hours' in filtered_df.columns:
            daily_agg_work = filtered_df.groupby('date').agg({
                'total_work_hours': 'mean'
            }).reset_index()
            
            fig_work = go.Figure()
            fig_work.add_trace(go.Scatter(
                x=daily_agg_work['date'],
                y=daily_agg_work['total_work_hours'],
                mode='lines+markers',
                name='Work Hours (Actual)',
                line=dict(color='orange', width=2)
            ))
            fig_work.update_layout(
                title='Average Work Hours Trend',
                xaxis_title='Date',
                yaxis_title='Work Hours',
                height=400,
                legend=dict(x=0.02, y=0.98)
            )
            st.plotly_chart(fig_work, use_container_width=True)
    
    with col2:
        # Generate sleep predictions if models are available
        sleep_predictions = None
        if hasattr(analyzer, 'sleep_model') and hasattr(analyzer, 'predict_hr_and_sleep'):
            try:
                _, sleep_pred = analyzer.predict_hr_and_sleep(filtered_df)
                if sleep_pred is not None:
                    filtered_df_with_pred = filtered_df.copy()
                    filtered_df_with_pred['sleep_predicted'] = sleep_pred
                    daily_agg_sleep = filtered_df_with_pred.groupby('date').agg({
                        'sleep_predicted': 'mean'
                    }).reset_index()
                    sleep_predictions = daily_agg_sleep['sleep_predicted'].values
            except Exception as e:
                pass
        
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=daily_agg['date'],
            y=daily_agg['total_steps'],
            mode='lines+markers',
            name='Steps (Actual)',
            line=dict(color='green', width=2)
        ))
        fig.update_layout(
            title='Average Daily Steps Trend',
            xaxis_title='Date',
            yaxis_title='Steps',
            height=400
        )
        st.plotly_chart(fig, use_container_width=True)
        
        # Add sleep chart with predictions
        if 'total_sleep_hours' in filtered_df.columns:
            daily_agg_sleep_actual = filtered_df.groupby('date').agg({
                'total_sleep_hours': 'mean'
            }).reset_index()
            
            fig_sleep = go.Figure()
            fig_sleep.add_trace(go.Scatter(
                x=daily_agg_sleep_actual['date'],
                y=daily_agg_sleep_actual['total_sleep_hours'],
                mode='lines+markers',
                name='Sleep Hours (Actual)',
                line=dict(color='blue', width=2)
            ))
            if sleep_predictions is not None:
                fig_sleep.add_trace(go.Scatter(
                    x=daily_agg_sleep_actual['date'],
                    y=sleep_predictions,
                    mode='lines+markers',
                    name='Sleep Hours (Predicted)',
                    line=dict(color='blue', width=2, dash='dash'),
                    opacity=0.7
                ))
            fig_sleep.update_layout(
                title='Average Sleep Hours Trend',
                xaxis_title='Date',
                yaxis_title='Sleep Hours',
                height=400,
                legend=dict(x=0.02, y=0.98)
            )
            st.plotly_chart(fig_sleep, use_container_width=True)
    
    # Distribution charts
    st.subheader("📊 Distribution Analysis")
    col1, col2, col3 = st.columns(3)
    
    with col1:
        fig = px.histogram(
            filtered_df,
            x='hr_mean',
            nbins=30,
            title='Heart Rate Distribution',
            labels={'hr_mean': 'Heart Rate (bpm)', 'count': 'Frequency'}
        )
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        fig = px.histogram(
            filtered_df,
            x='total_steps',
            nbins=30,
            title='Steps Distribution',
            labels={'total_steps': 'Steps', 'count': 'Frequency'}
        )
        st.plotly_chart(fig, use_container_width=True)
    
    with col3:
        fig = px.histogram(
            filtered_df,
            x='total_sleep_hours',
            nbins=30,
            title='Sleep Hours Distribution',
            labels={'total_sleep_hours': 'Sleep Hours', 'count': 'Frequency'}
        )
        st.plotly_chart(fig, use_container_width=True)
    
    # Correlation matrix
    st.subheader("🔗 Correlation Matrix")
    numeric_cols = ['hr_mean', 'total_steps', 'total_sleep_hours', 'total_work_hours',
                   'avg_temperature', 'avg_humidity', 'avg_noise_dBA']
    corr_df = filtered_df[numeric_cols].corr()
    
    fig = px.imshow(
        corr_df,
        text_auto=True,
        aspect="auto",
        title="Health Metrics Correlation",
        color_continuous_scale="RdBu",
        color_continuous_midpoint=0
    )
    st.plotly_chart(fig, use_container_width=True)

def show_workforce_assignment_system(analyzer, dept_recs, shift_recs):
    """Display workforce assignment system with department and shift recommendations"""
    st.header("👔 Workforce Assignment System")
    
    # Create sub-tabs for Department and Shift Recommendations
    tab1, tab2 = st.tabs(["🏢 Department Recommendations", "🕐 Shift Recommendations"])
    
    with tab1:
        show_department_recommendations(analyzer, dept_recs)
    
    with tab2:
        show_shift_recommendations(analyzer, shift_recs)

def show_department_recommendations(analyzer, dept_recs):
    """Display department recommendations"""
    st.header("🏢 Department Recommendations")
    
    # Summary stats
    col1, col2, col3 = st.columns(3)
    same_dept = len(dept_recs[dept_recs['current_department'] == dept_recs['recommended_department']])
    different_dept = len(dept_recs[dept_recs['current_department'] != dept_recs['recommended_department']])
    
    with col1:
        st.metric("Well-Placed Employees", f"{same_dept}", 
                 delta=f"{same_dept/len(dept_recs)*100:.1f}%")
    with col2:
        st.metric("Need Reassignment", f"{different_dept}",
                 delta=f"{different_dept/len(dept_recs)*100:.1f}%")
    with col3:
        st.metric("Avg Recommendation Score", f"{dept_recs['recommendation_score'].mean():.2f}")
    
    # Department comparison
    st.subheader("📊 Department Comparison")
    col1, col2 = st.columns(2)
    
    with col1:
        current_counts = dept_recs['current_department'].value_counts()
        fig = px.bar(
            x=[d.replace('_', ' ') for d in current_counts.index],
            y=current_counts.values,
            title="Current Department Distribution",
            labels={'x': 'Department', 'y': 'Number of Employees'}
        )
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        rec_counts = dept_recs['recommended_department'].value_counts()
        fig = px.bar(
            x=[d.replace('_', ' ') for d in rec_counts.index],
            y=rec_counts.values,
            title="Recommended Department Distribution",
            labels={'x': 'Department', 'y': 'Number of Employees'},
            color=rec_counts.values,
            color_continuous_scale="Viridis"
        )
        st.plotly_chart(fig, use_container_width=True)
    
    # Employee search and filter
    st.subheader("🔍 Search Employees")
    search_term = st.text_input("Search by Employee ID", "", key="dept_search_employee")
    
    if search_term:
        filtered_recs = dept_recs[dept_recs['crew_id'].str.contains(search_term, case=False)]
    else:
        filtered_recs = dept_recs
    
    # Department filter
    dept_filter = st.multiselect(
        "Filter by Department",
        options=sorted(dept_recs['recommended_department'].unique()),
        default=[],
        key="dept_filter_department"
    )
    if dept_filter:
        filtered_recs = filtered_recs[filtered_recs['recommended_department'].isin(dept_filter)]
    
    # Display table
    display_cols = ['crew_id', 'current_department', 'recommended_department', 
                    'recommendation_score', 'hr_mean', 'total_steps', 'total_sleep_hours']
    display_df = filtered_recs[display_cols].copy()
    display_df.columns = [c.replace('_', ' ').title() for c in display_cols]
    
    st.dataframe(display_df, use_container_width=True, height=400)
    
    # Download button
    csv = filtered_recs.to_csv(index=False)
    st.download_button(
        label="📥 Download Recommendations CSV",
        data=csv,
        file_name="department_recommendations.csv",
        mime="text/csv"
    )

def show_shift_recommendations(analyzer, shift_recs):
    """Display shift recommendations"""
    st.header("🕐 Next Day Shift & Department Recommendations")
    
    st.info("💡 These recommendations are based on employee health patterns, sleep cycles, and fatigue levels for optimal next-day assignments.")
    
    if len(shift_recs) == 0:
        st.warning("⚠️ No shift recommendations available. Please run the analysis first.")
        return
    
    # Summary metrics
    col1, col2, col3, col4, col5 = st.columns(5)
    
    with col1:
        st.metric("Total Employees", len(shift_recs))
    with col2:
        st.metric("Avg Combined Score", f"{shift_recs['combined_score'].mean():.2f}")
    with col3:
        st.metric("Morning Shift", len(shift_recs[shift_recs['recommended_shift'] == 'MORNING']))
    with col4:
        st.metric("Afternoon Shift", len(shift_recs[shift_recs['recommended_shift'] == 'AFTERNOON']))
    with col5:
        st.metric("Night Shift", len(shift_recs[shift_recs['recommended_shift'] == 'NIGHT']))
    
    # Visualizations
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Department-Shift Matrix")
        combo_matrix = shift_recs.groupby(['recommended_department', 'recommended_shift']).size().unstack(fill_value=0)
        fig = px.imshow(
            combo_matrix,
            text_auto=True,
            aspect="auto",
            title="Employee Distribution by Department & Shift",
            labels=dict(x="Shift", y="Department", color="Count"),
            color_continuous_scale="YlOrRd"
        )
        fig.update_yaxes(ticktext=[d.replace('_', ' ') for d in combo_matrix.index], tickvals=list(range(len(combo_matrix.index))))
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.subheader("Score Distribution")
        fig = px.histogram(
            shift_recs,
            x='combined_score',
            nbins=20,
            title="Combined Recommendation Score Distribution",
            labels={'combined_score': 'Score', 'count': 'Number of Employees'}
        )
        fig.add_vline(
            x=shift_recs['combined_score'].mean(),
            line_dash="dash",
            line_color="red",
            annotation_text=f"Mean: {shift_recs['combined_score'].mean():.2f}"
        )
        st.plotly_chart(fig, use_container_width=True)
    
    # Shift breakdown
    st.subheader("📋 Shift-Wise Breakdown")
    shift_tabs = st.tabs(["MORNING", "AFTERNOON", "NIGHT"])
    
    for idx, shift in enumerate(['MORNING', 'AFTERNOON', 'NIGHT']):
        with shift_tabs[idx]:
            shift_emps = shift_recs[shift_recs['recommended_shift'] == shift]
            st.write(f"**{shift} Shift**: {len(shift_emps)} employees")
            
            if len(shift_emps) > 0:
                dept_dist = shift_emps['recommended_department'].value_counts()
                fig = px.pie(
                    values=dept_dist.values,
                    names=[d.replace('_', ' ') for d in dept_dist.index],
                    title=f"{shift} Shift - Department Distribution"
                )
                st.plotly_chart(fig, use_container_width=True)
                
                # Top employees for this shift
                top_emps = shift_emps.nlargest(10, 'combined_score')
                st.write("**Top 10 Employees for this Shift:**")
                display_cols = ['crew_id', 'recommended_department', 'combined_score', 
                              'department_score', 'shift_score']
                display_df = top_emps[display_cols].copy()
                display_df.columns = [c.replace('_', ' ').title() for c in display_cols]
                st.dataframe(display_df, use_container_width=True)
    
    # Full recommendations table
    st.subheader("📊 All Recommendations")
    
    # Filters
    col1, col2 = st.columns(2)
    with col1:
        shift_filter = st.multiselect(
            "Filter by Shift",
            options=sorted(shift_recs['recommended_shift'].unique()),
            default=[],
            key="shift_filter_shift"
        )
    with col2:
        dept_filter = st.multiselect(
            "Filter by Department",
            options=sorted(shift_recs['recommended_department'].unique()),
            default=[],
            key="shift_filter_department"
        )
    
    filtered_shift_recs = shift_recs.copy()
    if shift_filter:
        filtered_shift_recs = filtered_shift_recs[filtered_shift_recs['recommended_shift'].isin(shift_filter)]
    if dept_filter:
        filtered_shift_recs = filtered_shift_recs[filtered_shift_recs['recommended_department'].isin(dept_filter)]
    
    # Display table
    display_cols = ['crew_id', 'recommended_department', 'recommended_shift',
                    'combined_score', 'department_score', 'shift_score', 
                    'current_hr', 'recent_sleep', 'fatigue_score']
    display_df = filtered_shift_recs[display_cols].copy()
    display_df.columns = [c.replace('_', ' ').title() for c in display_cols]
    
    st.dataframe(display_df, use_container_width=True, height=400)
    
    # Download button
    csv = filtered_shift_recs.to_csv(index=False)
    st.download_button(
        label="📥 Download Shift Recommendations CSV",
        data=csv,
        file_name="next_day_shift_recommendations.csv",
        mime="text/csv"
    )

def show_age_group_insights(analyzer):
    """Display age group analysis, relationships, and insights"""
    st.header("👥 Age Group Insights & Relationships")
    st.info("📊 Analyze employee health, work patterns, and relationships by age groups (25-55 years)")
    
    # Check if age groups are available, if not assign them
    if 'age_group' not in analyzer.merged_df.columns:
        with st.spinner("Assigning ages to employees..."):
            analyzer.assign_ages()
    
    # Run age group analysis if not already done
    if not hasattr(analyzer, 'age_group_stats'):
        with st.spinner("Analyzing age group relationships..."):
            analyzer.analyze_age_group_relationships()
    
    # Tabs for different analyses
    tab1, tab2, tab3 = st.tabs(["📊 Age Group Statistics", "💡 Insights & Suggestions", "📈 Correlation Analysis"])
    
    with tab1:
        st.subheader("Health & Work Metrics by Age Group")
        
        # Age group distribution
        col1, col2 = st.columns(2)
        
        with col1:
            age_dist = analyzer.employee_ages['age_group'].value_counts().sort_index()
            fig = px.bar(
                x=age_dist.index,
                y=age_dist.values,
                title="Employee Distribution by Age Group",
                labels={'x': 'Age Group', 'y': 'Number of Employees'},
                color=age_dist.values,
                color_continuous_scale="Blues"
            )
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            avg_age_by_dept = analyzer.merged_df.groupby('current_department')['age'].mean().reset_index()
            fig = px.bar(
                avg_age_by_dept,
                x='current_department',
                y='age',
                title="Average Age by Department",
                labels={'current_department': 'Department', 'age': 'Average Age'},
                color='age',
                color_continuous_scale="Viridis"
            )
            fig.update_xaxes(tickangle=45)
            st.plotly_chart(fig, use_container_width=True)
        
        # Key metrics by age group
        st.subheader("📈 Key Metrics Comparison")
        
        metrics = ['hr_mean', 'total_steps', 'total_sleep_hours', 'total_work_hours']
        metric_names = {
            'hr_mean': 'Heart Rate (bpm)',
            'total_steps': 'Daily Steps',
            'total_sleep_hours': 'Sleep Hours',
            'total_work_hours': 'Work Hours'
        }
        
        col1, col2 = st.columns(2)
        
        with col1:
            selected_metric1 = st.selectbox("Select Metric 1", list(metric_names.keys()), 
                                           format_func=lambda x: metric_names[x], key="metric1")
            age_metric1 = analyzer.merged_df.groupby('age_group')[selected_metric1].mean().sort_index()
            
            fig = go.Figure()
            fig.add_trace(go.Bar(
                x=age_metric1.index,
                y=age_metric1.values,
                name=metric_names[selected_metric1],
                marker_color='lightblue',
                text=[f"{v:.1f}" for v in age_metric1.values],
                textposition='outside'
            ))
            fig.update_layout(
                title=f'{metric_names[selected_metric1]} by Age Group',
                xaxis_title='Age Group',
                yaxis_title=metric_names[selected_metric1],
                height=400
            )
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            selected_metric2 = st.selectbox("Select Metric 2", list(metric_names.keys()), 
                                           format_func=lambda x: metric_names[x], key="metric2")
            age_metric2 = analyzer.merged_df.groupby('age_group')[selected_metric2].mean().sort_index()
            
            fig = go.Figure()
            fig.add_trace(go.Bar(
                x=age_metric2.index,
                y=age_metric2.values,
                name=metric_names[selected_metric2],
                marker_color='lightcoral',
                text=[f"{v:.1f}" for v in age_metric2.values],
                textposition='outside'
            ))
            fig.update_layout(
                title=f'{metric_names[selected_metric2]} by Age Group',
                xaxis_title='Age Group',
                yaxis_title=metric_names[selected_metric2],
                height=400
            )
            st.plotly_chart(fig, use_container_width=True)
        
        # Detailed statistics table
        st.subheader("📋 Detailed Statistics by Age Group")
        if hasattr(analyzer, 'age_group_stats'):
            st.dataframe(analyzer.age_group_stats, use_container_width=True)
    
    with tab2:
        st.subheader("💡 Key Insights & Suggestions")
        
        # Generate insights if not available
        if not hasattr(analyzer, 'age_group_insights'):
            with st.spinner("Generating insights..."):
                analyzer.analyze_age_group_relationships()
        
        # Display insights
        st.markdown("### 🔍 Key Findings")
        for i, insight in enumerate(analyzer.age_group_insights, 1):
            st.info(f"**{i}.** {insight}")
        
        # Age group specific suggestions
        st.markdown("### 💼 Recommendations by Age Group")
        
        age_groups = sorted(analyzer.merged_df['age_group'].unique())
        selected_age_group = st.selectbox("Select Age Group for Detailed Recommendations", age_groups)
        
        age_data = analyzer.merged_df[analyzer.merged_df['age_group'] == selected_age_group]
        avg_hr = age_data['hr_mean'].mean()
        avg_steps = age_data['total_steps'].mean()
        avg_sleep = age_data['total_sleep_hours'].mean()
        avg_work = age_data['total_work_hours'].mean()
        
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Avg Heart Rate", f"{avg_hr:.1f} bpm")
        with col2:
            st.metric("Avg Steps", f"{avg_steps:.0f}")
        with col3:
            st.metric("Avg Sleep", f"{avg_sleep:.1f} hrs")
        with col4:
            st.metric("Avg Work", f"{avg_work:.1f} hrs")
        
        suggestions = []
        
        # Heart rate suggestions
        if avg_hr > 90:
            suggestions.append(f"⚠️ **High Heart Rate**: Age group {selected_age_group} shows elevated heart rate ({avg_hr:.1f} bpm). "
                             f"Recommend: Reduce work stress, increase rest periods, consider lighter duties.")
        elif avg_hr < 65:
            suggestions.append(f"✅ **Good Heart Rate**: Age group {selected_age_group} maintains healthy heart rate ({avg_hr:.1f} bpm).")
        
        # Activity suggestions
        if avg_steps < 5000:
            suggestions.append(f"⚠️ **Low Activity**: Age group {selected_age_group} averages only {avg_steps:.0f} steps/day. "
                             f"Recommend: Encourage physical activity, walking breaks, fitness programs.")
        elif avg_steps > 8000:
            suggestions.append(f"✅ **High Activity**: Age group {selected_age_group} is very active ({avg_steps:.0f} steps/day). "
                             f"Good for maintaining fitness.")
        
        # Sleep suggestions
        if avg_sleep < 5:
            suggestions.append(f"⚠️ **Insufficient Sleep**: Age group {selected_age_group} gets only {avg_sleep:.1f} hours of sleep. "
                             f"Recommend: Adjust shift schedules, create better sleep environment, reduce work hours.")
        elif avg_sleep >= 7:
            suggestions.append(f"✅ **Adequate Sleep**: Age group {selected_age_group} maintains good sleep ({avg_sleep:.1f} hrs).")
        
        # Work hours suggestions
        if avg_work > 10:
            suggestions.append(f"⚠️ **Long Work Hours**: Age group {selected_age_group} works {avg_work:.1f} hours/day on average. "
                             f"Recommend: Reduce overtime, implement work-life balance programs.")
        
        # Department recommendations by age
        dept_by_age = age_data.groupby('current_department').size().sort_values(ascending=False)
        suggestions.append(f"📊 **Department Distribution**: {len(dept_by_age)} departments represented. "
                         f"Most common: {dept_by_age.index[0]} ({dept_by_age.iloc[0]} employees)")
        
        # Display suggestions
        for suggestion in suggestions:
            st.markdown(f"- {suggestion}")
        
        # Comparison with other age groups
        st.markdown("### 📊 Comparison with Other Age Groups")
        comparison_df = analyzer.merged_df.groupby('age_group').agg({
            'hr_mean': 'mean',
            'total_steps': 'mean',
            'total_sleep_hours': 'mean',
            'total_work_hours': 'mean'
        }).round(2)
        
        st.dataframe(comparison_df.style.highlight_max(axis=0, color='lightgreen')
                    .highlight_min(axis=0, color='lightcoral'), use_container_width=True)
    
    with tab3:
        st.subheader("Correlation Analysis by Age Group")
        
        selected_age_group = st.selectbox(
            "Select Age Group for Correlation Analysis",
            sorted(analyzer.merged_df['age_group'].unique()),
            key="corr_age"
        )
        
        if hasattr(analyzer, 'age_group_correlations') and selected_age_group in analyzer.age_group_correlations:
            corr_matrix = analyzer.age_group_correlations[selected_age_group]
            
            # Heatmap
            fig = go.Figure(data=go.Heatmap(
                z=corr_matrix.values,
                x=corr_matrix.columns,
                y=corr_matrix.index,
                colorscale='RdBu',
                zmid=0,
                text=corr_matrix.values.round(2),
                texttemplate='%{text}',
                textfont={"size": 10},
                colorbar=dict(title="Correlation")
            ))
            fig.update_layout(
                title=f'Correlation Matrix - Age Group {selected_age_group}',
                height=600
            )
            st.plotly_chart(fig, use_container_width=True)
            
            # Key correlations
            st.subheader("🔗 Strongest Relationships")
            corr_pairs = []
            for i in range(len(corr_matrix.columns)):
                for j in range(i+1, len(corr_matrix.columns)):
                    corr_val = corr_matrix.iloc[i, j]
                    if abs(corr_val) > 0.3:  # Significant correlation
                        corr_pairs.append({
                            'Variable 1': corr_matrix.columns[i],
                            'Variable 2': corr_matrix.columns[j],
                            'Correlation': corr_val
                        })
            
            if corr_pairs:
                corr_df = pd.DataFrame(corr_pairs).sort_values('Correlation', key=abs, ascending=False)
                st.dataframe(corr_df, use_container_width=True)
            else:
                st.info("No strong correlations (|r| > 0.3) found in this age group.")

@st.cache_data
def load_model_results():
    """Load model performance results from CSV files"""
    results = {}
    
    # Load model comparison results
    try:
        hr_comparison = pd.read_csv('analysis_output/hr_model_comparison.csv')
        results['hr_comparison'] = hr_comparison
    except FileNotFoundError:
        results['hr_comparison'] = None
    
    try:
        sleep_comparison = pd.read_csv('analysis_output/sleep_model_comparison.csv')
        results['sleep_comparison'] = sleep_comparison
    except FileNotFoundError:
        results['sleep_comparison'] = None
    
    # Load feature importance
    try:
        hr_features = pd.read_csv('analysis_output/hr_model_feature_importance.csv')
        results['hr_features'] = hr_features
    except FileNotFoundError:
        results['hr_features'] = None
    
    return results

def show_detailed_insights(analyzer):
    """Display detailed multi-variable insights"""
    st.header("🔍 Detailed Multi-Variable Insights")
    st.info("📊 Deep dive into health patterns: Age Group × Department × Temperature, Heart Rate by Shift, Day-of-Week patterns, and risk scenarios")
    
    # Check if age groups are available
    if 'age_group' not in analyzer.merged_df.columns:
        with st.spinner("Assigning ages to employees..."):
            analyzer.assign_ages()
    
    # Generate detailed insights if not already done
    if not hasattr(analyzer, 'detailed_insights'):
        with st.spinner("Generating detailed insights (this may take a moment)..."):
            analyzer.generate_detailed_insights()
    
    # Tabs for different insight categories
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "🏥 Health Score Analysis", 
        "💓 Heart Rate Patterns", 
        "📅 Day-of-Week Patterns",
        "🌡️ Temperature Impact",
        "⚠️ Risk Scenarios"
    ])
    
    with tab1:
        st.subheader("Health Score by Age Group × Department × Temperature")
        st.write("Analyze how health scores vary across different combinations of age groups, departments, and temperature conditions.")
        
        # Filters
        col1, col2, col3 = st.columns(3)
        with col1:
            selected_age = st.selectbox("Filter by Age Group", 
                                       ['All'] + sorted(analyzer.merged_df['age_group'].unique().tolist()),
                                       key="health_age")
        with col2:
            selected_dept = st.selectbox("Filter by Department",
                                        ['All'] + sorted(analyzer.merged_df['current_department'].unique().tolist()),
                                        key="health_dept")
        with col3:
            selected_temp = st.selectbox("Filter by Temperature",
                                       ['All'] + sorted(analyzer.merged_df['temp_category'].dropna().unique().tolist()) if 'temp_category' in analyzer.merged_df.columns else ['All'],
                                       key="health_temp")
        
        # Filter data
        filtered_data = analyzer.merged_df.copy()
        if selected_age != 'All':
            filtered_data = filtered_data[filtered_data['age_group'] == selected_age]
        if selected_dept != 'All':
            filtered_data = filtered_data[filtered_data['current_department'] == selected_dept]
        if selected_temp != 'All' and 'temp_category' in filtered_data.columns:
            filtered_data = filtered_data[filtered_data['temp_category'] == selected_temp]
        
        # Health score analysis
        if len(filtered_data) > 0 and 'health_score' in filtered_data.columns:
            health_analysis = filtered_data.groupby(['age_group', 'current_department', 'temp_category']).agg({
                'health_score': ['mean', 'count', 'min', 'max'],
                'hr_mean': 'mean',
                'total_steps': 'mean',
                'total_sleep_hours': 'mean'
            }).round(2)
            
            # Display worst combinations
            st.subheader("⚠️ Worst Health Score Combinations")
            worst_combos = health_analysis.sort_values(('health_score', 'mean')).head(10)
            worst_df = worst_combos.reset_index()
            worst_df.columns = ['Age Group', 'Department', 'Temperature', 'Avg Health Score', 'Count', 'Min Score', 'Max Score', 
                              'Avg HR', 'Avg Steps', 'Avg Sleep']
            st.dataframe(worst_df[['Age Group', 'Department', 'Temperature', 'Avg Health Score', 'Count', 'Avg HR', 'Avg Steps', 'Avg Sleep']], 
                        use_container_width=True)
            
            # Visualization
            col1, col2 = st.columns(2)
            
            with col1:
                # Heatmap of health scores
                pivot_data = filtered_data.groupby(['age_group', 'current_department'])['health_score'].mean().reset_index()
                pivot_table = pivot_data.pivot(index='age_group', columns='current_department', values='health_score')
                
                fig = go.Figure(data=go.Heatmap(
                    z=pivot_table.values,
                    x=pivot_table.columns,
                    y=pivot_table.index,
                    colorscale='RdYlGn',
                    text=pivot_table.values.round(1),
                    texttemplate='%{text}',
                    textfont={"size": 10},
                    colorbar=dict(title="Health Score")
                ))
                fig.update_layout(
                    title='Average Health Score: Age Group × Department',
                    height=400
                )
                st.plotly_chart(fig, use_container_width=True)
            
            with col2:
                # Health score by temperature
                if 'temp_category' in filtered_data.columns:
                    temp_health = filtered_data.groupby('temp_category')['health_score'].mean().sort_values()
                    fig = go.Figure()
                    fig.add_trace(go.Bar(
                        x=temp_health.index,
                        y=temp_health.values,
                        marker_color='lightcoral',
                        text=[f"{v:.1f}" for v in temp_health.values],
                        textposition='outside'
                    ))
                    fig.update_layout(
                        title='Average Health Score by Temperature',
                        xaxis_title='Temperature Category',
                        yaxis_title='Health Score',
                        height=400
                    )
                    st.plotly_chart(fig, use_container_width=True)
        else:
            st.warning("No data available for selected filters or health scores not calculated.")
    
    with tab2:
        st.subheader("Heart Rate Patterns by Age Group × Department × Shift")
        st.write("Analyze heart rate patterns across different work conditions. Low heart rate may indicate fatigue or health concerns.")
        
        # Filters
        col1, col2 = st.columns(2)
        with col1:
            selected_age_hr = st.selectbox("Filter by Age Group",
                                          ['All'] + sorted(analyzer.merged_df['age_group'].unique().tolist()),
                                          key="hr_age")
        with col2:
            selected_dept_hr = st.selectbox("Filter by Department",
                                            ['All'] + sorted(analyzer.merged_df['current_department'].unique().tolist()),
                                            key="hr_dept")
        
        # Filter data
        hr_data = analyzer.merged_df.copy()
        if selected_age_hr != 'All':
            hr_data = hr_data[hr_data['age_group'] == selected_age_hr]
        if selected_dept_hr != 'All':
            hr_data = hr_data[hr_data['current_department'] == selected_dept_hr]
        
        if len(hr_data) > 0:
            # Low heart rate analysis
            st.subheader("⚠️ Low Heart Rate Combinations (<70 bpm)")
            low_hr_data = hr_data[hr_data['hr_mean'] < 70].groupby(['age_group', 'current_department', 'shift_pattern']).agg({
                'hr_mean': ['mean', 'count'],
                'health_score': 'mean' if 'health_score' in hr_data.columns else 'count',
                'total_steps': 'mean',
                'total_sleep_hours': 'mean'
            }).round(2)
            
            if len(low_hr_data) > 0:
                low_hr_df = low_hr_data.sort_values(('hr_mean', 'mean')).head(10).reset_index()
                low_hr_df.columns = ['Age Group', 'Department', 'Shift Pattern', 'Avg HR', 'Count', 'Avg Health Score', 'Avg Steps', 'Avg Sleep']
                st.dataframe(low_hr_df, use_container_width=True)
                
                st.info("💡 **Interpretation**: Low heart rate (<70 bpm) in active work environments may indicate fatigue, overwork, or health concerns. Monitor these combinations closely.")
            else:
                st.success("✅ No significant low heart rate patterns found for selected filters.")
            
            # Heart rate distribution
            col1, col2 = st.columns(2)
            
            with col1:
                if 'shift_pattern' in hr_data.columns:
                    hr_by_shift = hr_data.groupby('shift_pattern')['hr_mean'].mean().sort_values()
                    fig = go.Figure()
                    fig.add_trace(go.Bar(
                        x=hr_by_shift.index,
                        y=hr_by_shift.values,
                        marker_color='lightblue',
                        text=[f"{v:.1f}" for v in hr_by_shift.values],
                        textposition='outside'
                    ))
                    fig.update_layout(
                        title='Average Heart Rate by Shift Pattern',
                        xaxis_title='Shift Pattern',
                        yaxis_title='Heart Rate (bpm)',
                        height=400
                    )
                    st.plotly_chart(fig, use_container_width=True)
            
            with col2:
                hr_by_dept_age = hr_data.groupby(['age_group', 'current_department'])['hr_mean'].mean().reset_index()
                pivot_hr = hr_by_dept_age.pivot(index='age_group', columns='current_department', values='hr_mean')
                
                fig = go.Figure(data=go.Heatmap(
                    z=pivot_hr.values,
                    x=pivot_hr.columns,
                    y=pivot_hr.index,
                    colorscale='Reds',
                    text=pivot_hr.values.round(1),
                    texttemplate='%{text}',
                    textfont={"size": 10},
                    colorbar=dict(title="Heart Rate (bpm)")
                ))
                fig.update_layout(
                    title='Heart Rate: Age Group × Department',
                    height=400
                )
                st.plotly_chart(fig, use_container_width=True)
    
    with tab3:
        st.subheader("Day-of-Week Patterns")
        st.write("Analyze how health metrics vary across different days of the week.")
        
        # Day patterns
        day_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        if 'day_of_week' not in analyzer.merged_df.columns:
            analyzer.merged_df['day_of_week'] = pd.to_datetime(analyzer.merged_df['date']).dt.day_name()
        
        day_patterns = analyzer.merged_df.groupby('day_of_week').agg({
            'health_score': 'mean' if 'health_score' in analyzer.merged_df.columns else 'count',
            'hr_mean': 'mean',
            'total_steps': 'mean',
            'total_sleep_hours': 'mean',
            'total_work_hours': 'mean'
        }).reindex(day_order)
        
        # Worst days
        st.subheader("⚠️ Worst Performing Days")
        worst_days = day_patterns.sort_values('health_score' if 'health_score' in analyzer.merged_df.columns else 'hr_mean').head(3)
        for day, row in worst_days.iterrows():
            st.warning(f"**{day}**: HR = {row['hr_mean']:.1f} bpm, "
                      f"Steps = {row['total_steps']:.0f}, Sleep = {row['total_sleep_hours']:.1f} hrs, "
                      f"Work = {row['total_work_hours']:.1f} hrs")
        
        # Visualizations
        col1, col2 = st.columns(2)
        
        with col1:
            if 'health_score' in analyzer.merged_df.columns:
                fig = go.Figure()
                fig.add_trace(go.Scatter(
                    x=day_patterns.index,
                    y=day_patterns['health_score'],
                    mode='lines+markers',
                    name='Health Score',
                    line=dict(color='red', width=2),
                    marker=dict(size=8)
                ))
                fig.update_layout(
                    title='Health Score by Day of Week',
                    xaxis_title='Day',
                    yaxis_title='Health Score',
                    height=400
                )
                st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=day_patterns.index,
                y=day_patterns['hr_mean'],
                mode='lines+markers',
                name='Heart Rate',
                line=dict(color='blue', width=2),
                marker=dict(size=8)
            ))
            fig.update_layout(
                title='Heart Rate by Day of Week',
                xaxis_title='Day',
                yaxis_title='Heart Rate (bpm)',
                height=400
            )
            st.plotly_chart(fig, use_container_width=True)
        
        # Day × Age Group × Department
        st.subheader("Day Patterns by Age Group and Department")
        selected_day = st.selectbox("Select Day", day_order, key="day_select")
        
        day_data = analyzer.merged_df[analyzer.merged_df['day_of_week'] == selected_day]
        day_analysis = day_data.groupby(['age_group', 'current_department']).agg({
            'health_score': 'mean' if 'health_score' in day_data.columns else 'count',
            'hr_mean': 'mean',
            'total_steps': 'mean'
        }).round(2)
        
        st.dataframe(day_analysis, use_container_width=True)
    
    with tab4:
        st.subheader("Temperature Impact Analysis")
        st.write("Analyze how different temperature conditions affect employee health across age groups.")
        
        if hasattr(analyzer, 'temp_impact') and analyzer.temp_impact is not None:
            temp_impact_df = analyzer.temp_impact.reset_index()
            
            # Visualization
            fig = go.Figure()
            for age_group in temp_impact_df['age_group'].unique():
                age_data = temp_impact_df[temp_impact_df['age_group'] == age_group]
                fig.add_trace(go.Scatter(
                    x=age_data['temp_category'],
                    y=age_data['health_score'],
                    mode='lines+markers',
                    name=f'Age {age_group}',
                    marker=dict(size=8)
                ))
            
            fig.update_layout(
                title='Health Score by Temperature Category (by Age Group)',
                xaxis_title='Temperature Category',
                yaxis_title='Health Score',
                height=500
            )
            st.plotly_chart(fig, use_container_width=True)
            
            # Table
            st.subheader("Temperature Impact Details")
            display_temp = temp_impact_df[['temp_category', 'age_group', 'health_score', 'hr_mean', 'total_steps', 'total_sleep_hours']]
            display_temp.columns = ['Temperature', 'Age Group', 'Health Score', 'Avg HR', 'Avg Steps', 'Avg Sleep']
            st.dataframe(display_temp.sort_values(['Temperature', 'Age Group']), use_container_width=True)
        else:
            st.info("Temperature impact analysis not available. Please run the detailed insights generation.")
    
    with tab5:
        st.subheader("⚠️ High-Risk Scenarios")
        st.write("Identify specific combinations of conditions that pose health risks to employees.")
        
        if hasattr(analyzer, 'risk_scenarios') and len(analyzer.risk_scenarios) > 0:
            risk_df = pd.DataFrame(analyzer.risk_scenarios)
            risk_df = risk_df.sort_values('avg_score')
            
            st.subheader("High Risk: Low Health Score (<50) + High Temperature")
            
            for idx, scenario in risk_df.head(10).iterrows():
                st.error(f"**Age {scenario['age']} + {scenario['dept']} + {scenario['temp']}**")
                st.write(f"- Cases: {scenario['count']}")
                st.write(f"- Average Health Score: {scenario['avg_score']:.1f}")
                st.write(f"- Average Heart Rate: {scenario['avg_hr']:.1f} bpm")
                st.write("---")
            
            # Summary statistics
            st.subheader("Risk Summary")
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Total Risk Cases", len(risk_df))
            with col2:
                st.metric("Average Health Score", f"{risk_df['avg_score'].mean():.1f}")
            with col3:
                st.metric("Most Affected Age Group", risk_df['age'].mode()[0] if len(risk_df['age'].mode()) > 0 else "N/A")
            
            # Recommendations
            st.subheader("💼 Recommendations")
            st.info("""
            **For High-Risk Scenarios:**
            1. **Temperature Control**: Implement cooling measures in hot conditions for affected age groups
            2. **Workload Adjustment**: Reduce work hours or intensity during high-temperature periods
            3. **Health Monitoring**: Increase monitoring frequency for employees in high-risk combinations
            4. **Department Rotation**: Consider temporary department reassignment during extreme conditions
            5. **Rest Periods**: Increase rest breaks for affected employees
            """)
        else:
            st.success("✅ No high-risk scenarios identified with current thresholds.")
            
            # Custom risk scenario finder
            if 'health_score' in analyzer.merged_df.columns and 'temp_category' in analyzer.merged_df.columns:
                st.subheader("🔍 Custom Risk Scenario Finder")
                col1, col2, col3 = st.columns(3)
                with col1:
                    max_health_score = st.slider("Maximum Health Score", 0, 100, 50, key="risk_score")
                with col2:
                    min_temp = st.slider("Minimum Temperature (°C)", 15, 35, 25, key="risk_temp")
                with col3:
                    min_cases = st.slider("Minimum Cases", 1, 50, 5, key="risk_cases")
                
                custom_risks = analyzer.merged_df[
                    (analyzer.merged_df['health_score'] < max_health_score) &
                    (analyzer.merged_df['avg_temperature'] > min_temp)
                ]
                
                if len(custom_risks) > 0:
                    custom_risk_analysis = custom_risks.groupby(['age_group', 'current_department', 'temp_category']).agg({
                        'health_score': ['mean', 'count'],
                        'hr_mean': 'mean'
                    }).round(2)
                    custom_risk_analysis = custom_risk_analysis[custom_risk_analysis[('health_score', 'count')] >= min_cases]
                    
                    if len(custom_risk_analysis) > 0:
                        st.write(f"Found {len(custom_risk_analysis)} risk scenarios matching your criteria:")
                        custom_df = custom_risk_analysis.reset_index()
                        custom_df.columns = ['Age Group', 'Department', 'Temperature', 'Avg Health Score', 'Count', 'Avg HR']
                        st.dataframe(custom_df, use_container_width=True)
                    else:
                        st.info("No scenarios match your criteria. Try adjusting the filters.")

def show_model_performance(analyzer):
    """Display model performance metrics and predictions"""
    st.header("📈 Model Performance & Accuracy")
    st.info("📊 View machine learning model performance metrics, predictions, and feature importance")
    
    # Load model results
    model_results = load_model_results()
    
    # Check if models have been trained
    if model_results['hr_comparison'] is None:
        st.warning("⚠️ Model results not found. Please run the analysis first using `python main_analysis.py`")
        st.info("💡 The models need to be trained to display performance metrics.")
        return
    
    # Tabs for different models
    tab1, tab2, tab3 = st.tabs(["📈 Heart Rate Model", "😴 Sleep Model", "🔍 Feature Importance"])
    
    with tab1:
        st.subheader("Heart Rate Prediction Model Performance")
        
        if model_results['hr_comparison'] is not None:
            hr_comp = model_results['hr_comparison']
            
            # Display metrics in columns
            col1, col2, col3, col4 = st.columns(4)
            
            # Find best model
            best_model_idx = hr_comp['r2'].idxmax()
            best_model = hr_comp.loc[best_model_idx]
            
            with col1:
                st.metric(
                    "Best Model",
                    best_model['model'],
                    delta=f"R²: {best_model['r2']:.4f}"
                )
            with col2:
                st.metric(
                    "R² Score",
                    f"{best_model['r2']:.4f}",
                    delta=f"±{best_model.get('cv_r2_std', 0):.4f} (CV)"
                )
            with col3:
                st.metric(
                    "RMSE",
                    f"{best_model['rmse']:.2f} bpm",
                    delta=f"MAE: {best_model['mae']:.2f} bpm"
                )
            with col4:
                st.metric(
                    "CV R² Mean",
                    f"{best_model.get('cv_r2_mean', 0):.4f}",
                    delta=f"±{best_model.get('cv_r2_std', 0):.4f}"
                )
            
            st.markdown("---")
            
            # Model comparison table
            st.subheader("📊 Model Comparison")
            display_hr_comp = hr_comp.copy()
            display_hr_comp['r2'] = display_hr_comp['r2'].round(4)
            display_hr_comp['rmse'] = display_hr_comp['rmse'].round(2)
            display_hr_comp['mae'] = display_hr_comp['mae'].round(2)
            if 'cv_r2_mean' in display_hr_comp.columns:
                display_hr_comp['cv_r2_mean'] = display_hr_comp['cv_r2_mean'].round(4)
                display_hr_comp['cv_r2_std'] = display_hr_comp['cv_r2_std'].round(4)
            
            st.dataframe(
                display_hr_comp.style.highlight_max(subset=['r2'], color='lightgreen'),
                use_container_width=True
            )
            
            # Visual comparison
            col1, col2 = st.columns(2)
            
            with col1:
                fig = go.Figure()
                fig.add_trace(go.Bar(
                    x=hr_comp['model'],
                    y=hr_comp['r2'],
                    name='R² Score',
                    marker_color='lightblue',
                    text=[f"{x:.4f}" for x in hr_comp['r2']],
                    textposition='outside'
                ))
                fig.update_layout(
                    title='Model R² Score Comparison',
                    xaxis_title='Model',
                    yaxis_title='R² Score',
                    height=400,
                    yaxis=dict(range=[0, 1])
                )
                st.plotly_chart(fig, use_container_width=True)
            
            with col2:
                fig = go.Figure()
                fig.add_trace(go.Bar(
                    x=hr_comp['model'],
                    y=hr_comp['rmse'],
                    name='RMSE',
                    marker_color='lightcoral',
                    text=[f"{x:.2f}" for x in hr_comp['rmse']],
                    textposition='outside'
                ))
                fig.update_layout(
                    title='Model RMSE Comparison (Lower is Better)',
                    xaxis_title='Model',
                    yaxis_title='RMSE (bpm)',
                    height=400
                )
                st.plotly_chart(fig, use_container_width=True)
            
            # Cross-validation scores
            if 'cv_r2_mean' in hr_comp.columns:
                st.subheader("📉 Cross-Validation Performance")
                fig = go.Figure()
                fig.add_trace(go.Bar(
                    x=hr_comp['model'],
                    y=hr_comp['cv_r2_mean'],
                    name='CV R² Mean',
                    marker_color='lightgreen',
                    error_y=dict(
                        type='data',
                        array=hr_comp['cv_r2_std'],
                        visible=True
                    ),
                    text=[f"{x:.4f}" for x in hr_comp['cv_r2_mean']],
                    textposition='outside'
                ))
                fig.update_layout(
                    title='Cross-Validation R² Score (with Standard Deviation)',
                    xaxis_title='Model',
                    yaxis_title='CV R² Score',
                    height=400,
                    yaxis=dict(range=[0, 1])
                )
                st.plotly_chart(fig, use_container_width=True)
    
    with tab2:
        st.subheader("Sleep Hours Prediction Model Performance")
        
        if model_results['sleep_comparison'] is not None:
            sleep_comp = model_results['sleep_comparison']
            
            # Display metrics
            col1, col2, col3, col4 = st.columns(4)
            
            best_sleep_idx = sleep_comp['r2'].idxmax()
            best_sleep = sleep_comp.loc[best_sleep_idx]
            
            with col1:
                st.metric(
                    "Best Model",
                    best_sleep['model'],
                    delta=f"R²: {best_sleep['r2']:.4f}"
                )
            with col2:
                st.metric(
                    "R² Score",
                    f"{best_sleep['r2']:.4f}",
                    delta=f"±{best_sleep.get('cv_r2_std', 0):.4f} (CV)"
                )
            with col3:
                st.metric(
                    "RMSE",
                    f"{best_sleep['rmse']:.2f} hrs",
                    delta=f"MAE: {best_sleep['mae']:.2f} hrs"
                )
            with col4:
                st.metric(
                    "CV R² Mean",
                    f"{best_sleep.get('cv_r2_mean', 0):.4f}",
                    delta=f"±{best_sleep.get('cv_r2_std', 0):.4f}"
                )
            
            st.markdown("---")
            
            # Model comparison table
            st.subheader("📊 Model Comparison")
            display_sleep_comp = sleep_comp.copy()
            display_sleep_comp['r2'] = display_sleep_comp['r2'].round(4)
            display_sleep_comp['rmse'] = display_sleep_comp['rmse'].round(2)
            display_sleep_comp['mae'] = display_sleep_comp['mae'].round(2)
            if 'cv_r2_mean' in display_sleep_comp.columns:
                display_sleep_comp['cv_r2_mean'] = display_sleep_comp['cv_r2_mean'].round(4)
                display_sleep_comp['cv_r2_std'] = display_sleep_comp['cv_r2_std'].round(4)
            
            st.dataframe(
                display_sleep_comp.style.highlight_max(subset=['r2'], color='lightgreen'),
                use_container_width=True
            )
            
            # Visual comparison
            col1, col2 = st.columns(2)
            
            with col1:
                fig = go.Figure()
                fig.add_trace(go.Bar(
                    x=sleep_comp['model'],
                    y=sleep_comp['r2'],
                    name='R² Score',
                    marker_color='lightblue',
                    text=[f"{x:.4f}" for x in sleep_comp['r2']],
                    textposition='outside'
                ))
                fig.update_layout(
                    title='Model R² Score Comparison',
                    xaxis_title='Model',
                    yaxis_title='R² Score',
                    height=400,
                    yaxis=dict(range=[0, 1])
                )
                st.plotly_chart(fig, use_container_width=True)
            
            with col2:
                fig = go.Figure()
                fig.add_trace(go.Bar(
                    x=sleep_comp['model'],
                    y=sleep_comp['rmse'],
                    name='RMSE',
                    marker_color='lightcoral',
                    text=[f"{x:.2f}" for x in sleep_comp['rmse']],
                    textposition='outside'
                ))
                fig.update_layout(
                    title='Model RMSE Comparison (Lower is Better)',
                    xaxis_title='Model',
                    yaxis_title='RMSE (hours)',
                    height=400
                )
                st.plotly_chart(fig, use_container_width=True)
    
    with tab3:
        st.subheader("Feature Importance Analysis")
        
        if model_results['hr_features'] is not None:
            hr_features = model_results['hr_features'].sort_values('importance', ascending=False)
            
            st.write("**Top Features for Heart Rate Prediction:**")
            
            # Display top features
            top_n = st.slider("Number of top features to display", 5, 20, 10, key="hr_features")
            top_features = hr_features.head(top_n)
            
            # Feature importance chart
            fig = go.Figure()
            fig.add_trace(go.Bar(
                x=top_features['importance'],
                y=top_features['feature'],
                orientation='h',
                marker_color='steelblue',
                text=[f"{x:.4f}" for x in top_features['importance']],
                textposition='outside'
            ))
            fig.update_layout(
                title=f'Top {top_n} Most Important Features for Heart Rate Prediction',
                xaxis_title='Importance Score',
                yaxis_title='Feature',
                height=max(400, top_n * 30),
                yaxis=dict(autorange='reversed')
            )
            st.plotly_chart(fig, use_container_width=True)
            
            # Feature importance table
            st.subheader("📋 Feature Importance Table")
            display_features = top_features.copy()
            display_features['importance'] = display_features['importance'].round(4)
            display_features['importance_pct'] = (display_features['importance'] / display_features['importance'].sum() * 100).round(2)
            display_features.columns = ['Feature', 'Importance', 'Importance %']
            st.dataframe(display_features, use_container_width=True)
            
            # Insights
            st.subheader("💡 Insights")
            st.info(f"""
            **Most Important Feature**: {top_features.iloc[0]['feature']} (Importance: {top_features.iloc[0]['importance']:.4f})
            
            The top {top_n} features account for {(top_features['importance'].sum() / hr_features['importance'].sum() * 100):.1f}% of the total feature importance.
            """)
        else:
            st.warning("Feature importance data not available. Please run the analysis first.")
    
    # Model training info
    st.markdown("---")
    with st.expander("ℹ️ About Model Performance Metrics"):
        st.markdown("""
        **R² Score (Coefficient of Determination)**:
        - Measures how well the model explains the variance in the data
        - Range: 0 to 1 (higher is better)
        - 1.0 = perfect predictions, 0.0 = model performs as well as predicting the mean
        
        **RMSE (Root Mean Squared Error)**:
        - Average magnitude of prediction errors
        - Lower is better
        - In the same units as the target variable
        
        **MAE (Mean Absolute Error)**:
        - Average absolute difference between predictions and actual values
        - Lower is better
        - More robust to outliers than RMSE
        
        **Cross-Validation (CV) R²**:
        - Average R² score across multiple train/test splits
        - Provides more reliable estimate of model performance
        - Standard deviation shows consistency across folds
        """)

def show_employee_details(analyzer, dept_recs, shift_recs):
    """Display individual employee details"""
    st.header("👤 Employee Details")
    
    # Employee selector
    selected_employee = st.selectbox(
        "Select Employee",
        options=sorted(analyzer.merged_df['crew_id'].unique())
    )
    
    if selected_employee:
        emp_data = analyzer.merged_df[analyzer.merged_df['crew_id'] == selected_employee]
        emp_dept_rec = dept_recs[dept_recs['crew_id'] == selected_employee]
        emp_shift_rec = shift_recs[shift_recs['crew_id'] == selected_employee]
        
        # Employee summary
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Avg Heart Rate", f"{emp_data['hr_mean'].mean():.1f} bpm")
        with col2:
            st.metric("Avg Daily Steps", f"{emp_data['total_steps'].mean():.0f}")
        with col3:
            st.metric("Avg Sleep Hours", f"{emp_data['total_sleep_hours'].mean():.2f} hrs")
        with col4:
            st.metric("Avg Work Hours", f"{emp_data['total_work_hours'].mean():.2f} hrs")
        
        # Recommendations
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("🏢 Department Recommendation")
            if len(emp_dept_rec) > 0:
                emp_rec = emp_dept_rec.iloc[0]
                st.write(f"**Current**: {emp_rec['current_department'].replace('_', ' ')}")
                st.write(f"**Recommended**: {emp_rec['recommended_department'].replace('_', ' ')}")
                st.write(f"**Score**: {emp_rec['recommendation_score']:.2f}")
                
                # Department scores
                dept_scores = {
                    'DECK_OPERATIONS': emp_rec.get('DECK_OPERATIONS_score', 0),
                    'ENGINE_ROOM': emp_rec.get('ENGINE_ROOM_score', 0),
                    'NAVIGATION': emp_rec.get('NAVIGATION_score', 0),
                    'GALLEY_CATERING': emp_rec.get('GALLEY_CATERING_score', 0)
                }
                fig = px.bar(
                    x=list(dept_scores.keys()),
                    y=list(dept_scores.values()),
                    title="Department Suitability Scores",
                    labels={'x': 'Department', 'y': 'Score'}
                )
                fig.update_xaxes(tickangle=45)
                st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            st.subheader("🕐 Shift Recommendation")
            if len(emp_shift_rec) > 0:
                emp_shift = emp_shift_rec.iloc[0]
                st.write(f"**Recommended**: {emp_shift['recommended_department'].replace('_', ' ')} - {emp_shift['recommended_shift']} Shift")
                st.write(f"**Combined Score**: {emp_shift['combined_score']:.2f}")
                st.write(f"**Department Score**: {emp_shift['department_score']:.2f}")
                st.write(f"**Shift Score**: {emp_shift['shift_score']:.2f}")
                
                # Shift scores
                shift_scores = {
                    'MORNING': emp_shift.get('MORNING_score', 0),
                    'AFTERNOON': emp_shift.get('AFTERNOON_score', 0),
                    'NIGHT': emp_shift.get('NIGHT_score', 0)
                }
                fig = px.bar(
                    x=list(shift_scores.keys()),
                    y=list(shift_scores.values()),
                    title="Shift Suitability Scores",
                    labels={'x': 'Shift', 'y': 'Score'},
                    color=list(shift_scores.values()),
                    color_continuous_scale="Viridis"
                )
                st.plotly_chart(fig, use_container_width=True)
        
        # Time series for this employee
        st.subheader("📈 Health Trends Over Time")
        
        # Generate predictions if models are available
        hr_pred_emp = None
        sleep_pred_emp = None
        prediction_error = None
        
        # Check if models exist
        has_hr_model = hasattr(analyzer, 'hr_model') and analyzer.hr_model is not None
        has_sleep_model = hasattr(analyzer, 'sleep_model') and analyzer.sleep_model is not None
        has_predict_method = hasattr(analyzer, 'predict_hr_and_sleep')
        
        # Variables for future predictions
        future_dates = None
        hr_future_pred = None
        sleep_future_pred = None
        
        if has_hr_model and has_sleep_model and has_predict_method:
            try:
                # Sort by date to ensure proper ordering
                emp_data_sorted = emp_data.sort_values('date').reset_index(drop=True)
                hr_pred_emp, sleep_pred_emp = analyzer.predict_hr_and_sleep(emp_data_sorted)
                
                # Generate future predictions for next 10 days
                if hasattr(analyzer, 'predict_future_days'):
                    try:
                        future_dates, hr_future_pred, sleep_future_pred = analyzer.predict_future_days(emp_data_sorted, n_days=10)
                        if future_dates is not None:
                            st.success(f"✓ Predictions generated: {len(hr_pred_emp) if hr_pred_emp is not None else 0} historical + {len(future_dates)} future days")
                    except Exception as e:
                        st.warning(f"⚠️ Could not generate future predictions: {e}")
                
                if hr_pred_emp is not None and len(hr_pred_emp) > 0:
                    if future_dates is None:
                        st.success(f"✓ Predictions generated: {len(hr_pred_emp)} data points")
                else:
                    st.warning("⚠️ Predictions returned None. Check if all required features are available.")
            except Exception as e:
                prediction_error = str(e)
                st.error(f"❌ Error generating predictions: {prediction_error}")
        else:
            missing = []
            if not has_hr_model:
                missing.append("HR model")
            if not has_sleep_model:
                missing.append("Sleep model")
            if not has_predict_method:
                missing.append("Prediction method")
            st.info(f"ℹ️ Models not available ({', '.join(missing)}). Please run `python main_analysis.py` first to train models.")
        
        fig = make_subplots(
            rows=2, cols=2,
            subplot_titles=('Heart Rate', 'Steps', 'Sleep Hours', 'Work Hours'),
            vertical_spacing=0.1
        )
        
        # Heart Rate with predictions
        fig.add_trace(
            go.Scatter(x=emp_data_sorted['date'], y=emp_data_sorted['hr_mean'], name='HR (Actual)', 
                      line=dict(color='red', width=2), showlegend=True, mode='lines+markers'),
            row=1, col=1
        )
        if hr_pred_emp is not None and len(hr_pred_emp) == len(emp_data_sorted):
            fig.add_trace(
                go.Scatter(x=emp_data_sorted['date'], y=hr_pred_emp, name='HR (Predicted)', 
                          line=dict(color='red', width=2, dash='dash'), opacity=0.7, showlegend=True, mode='lines+markers'),
                row=1, col=1
            )
        # Future predictions for Heart Rate
        if future_dates is not None and hr_future_pred is not None and len(hr_future_pred) > 0:
            # Add a vertical line to separate historical from future
            last_actual_date = emp_data_sorted['date'].max()
            fig.add_vline(x=last_actual_date, line_dash="dot", line_color="gray", opacity=0.5, row=1, col=1)
            fig.add_trace(
                go.Scatter(x=future_dates, y=hr_future_pred, name='HR (Future Prediction)', 
                          line=dict(color='red', width=2, dash='dot'), opacity=0.8, showlegend=True, mode='lines+markers',
                          marker=dict(symbol='triangle-right', size=8)),
                row=1, col=1
            )
        
        # Steps
        fig.add_trace(
            go.Scatter(x=emp_data_sorted['date'], y=emp_data_sorted['total_steps'], name='Steps', 
                      line=dict(color='green', width=2), showlegend=False, mode='lines+markers'),
            row=1, col=2
        )
        
        # Sleep Hours with predictions
        fig.add_trace(
            go.Scatter(x=emp_data_sorted['date'], y=emp_data_sorted['total_sleep_hours'], name='Sleep (Actual)', 
                      line=dict(color='purple', width=2), showlegend=True, mode='lines+markers'),
            row=2, col=1
        )
        if sleep_pred_emp is not None and len(sleep_pred_emp) == len(emp_data_sorted):
            fig.add_trace(
                go.Scatter(x=emp_data_sorted['date'], y=sleep_pred_emp, name='Sleep (Predicted)', 
                          line=dict(color='purple', width=2, dash='dash'), opacity=0.7, showlegend=True, mode='lines+markers'),
                row=2, col=1
            )
        # Future predictions for Sleep
        if future_dates is not None and sleep_future_pred is not None and len(sleep_future_pred) > 0:
            # Add a vertical line to separate historical from future
            last_actual_date = emp_data_sorted['date'].max()
            fig.add_vline(x=last_actual_date, line_dash="dot", line_color="gray", opacity=0.5, row=2, col=1)
            fig.add_trace(
                go.Scatter(x=future_dates, y=sleep_future_pred, name='Sleep (Future Prediction)', 
                          line=dict(color='purple', width=2, dash='dot'), opacity=0.8, showlegend=True, mode='lines+markers',
                          marker=dict(symbol='triangle-right', size=8)),
                row=2, col=1
            )
        
        # Work Hours
        fig.add_trace(
            go.Scatter(x=emp_data_sorted['date'], y=emp_data_sorted['total_work_hours'], name='Work', 
                      line=dict(color='orange', width=2), showlegend=False, mode='lines+markers'),
            row=2, col=2
        )
        
        fig.update_layout(height=600, legend=dict(x=1.02, y=1))
        st.plotly_chart(fig, use_container_width=True)

def show_daily_health_prediction(analyzer):
    """Display daily health metrics input and prediction interface"""
    st.header("🩺 Digital Health Coach")
    st.markdown("An AI-powered Digital Health Coach delivers personalized health recommendations derived from your individual health data and historical records.")
    
    # Check if data is loaded
    if analyzer.merged_df is None:
        st.error("❌ Data not loaded. Please ensure data is properly loaded.")
        return
    
    # Get available employee IDs
    available_employees = sorted(analyzer.merged_df['crew_id'].unique())
    
    if len(available_employees) == 0:
        st.error("❌ No employee data available.")
        return
    
    # Create input form
    with st.form("daily_health_input_form"):
        st.subheader("📝 Enter Daily Health Metrics")
        
        col1, col2 = st.columns(2)
        
        with col1:
            crew_id = st.selectbox(
                "Employee ID (Crew ID)",
                options=available_employees,
                help="Select the employee for whom you want to predict health score"
            )
            
            avg_hr = st.number_input(
                "Daily Average Heart Rate (bpm)",
                min_value=40.0,
                max_value=200.0,
                value=75.0,
                step=1.0,
                help="Enter the average heart rate in beats per minute"
            )
            
            avg_temperature = st.number_input(
                "Average Temperature (°C)",
                min_value=-10.0,
                max_value=50.0,
                value=25.0,
                step=0.1,
                help="Enter the average environmental temperature"
            )
            
            avg_noise = st.number_input(
                "Average Noise Level (dBA)",
                min_value=0.0,
                max_value=150.0,
                value=65.0,
                step=0.1,
                help="Enter the average noise level in decibels"
            )
        
        with col2:
            avg_humidity = st.number_input(
                "Average Humidity (%)",
                min_value=0.0,
                max_value=100.0,
                value=50.0,
                step=0.1,
                help="Enter the average humidity percentage"
            )
            
            steps = st.number_input(
                "Total Steps",
                min_value=0,
                max_value=50000,
                value=8000,
                step=100,
                help="Enter the total number of steps taken today"
            )
            
            work_hours = st.number_input(
                "Work Hours",
                min_value=0.0,
                max_value=24.0,
                value=8.0,
                step=0.5,
                help="Enter the total work hours for today"
            )
            
            sleep_hours = st.number_input(
                "Sleep Hours",
                min_value=0.0,
                max_value=24.0,
                value=7.0,
                step=0.5,
                help="Enter the total sleep hours for today"
            )
        
        submitted = st.form_submit_button("🔍 Predict Health Score & Get Recommendations", 
                                         type="primary", use_container_width=True)
    
    # Process input when form is submitted
    if submitted:
        with st.spinner("Analyzing health metrics and generating predictions..."):
            try:
                # Prepare input data
                input_data = {
                    'crew_id': crew_id,
                    'avg_hr': float(avg_hr),
                    'avg_temperature': float(avg_temperature),
                    'avg_noise': float(avg_noise),
                    'avg_humidity': float(avg_humidity),
                    'steps': int(steps),
                    'work_hours': float(work_hours),
                    'sleep_hours': float(sleep_hours)
                }
                
                # Process the input and get recommendations (without tkinter popup)
                # We'll call the internal methods directly to avoid tkinter popup
                crew_id = input_data['crew_id']
                avg_hr = input_data['avg_hr']
                avg_temperature = input_data['avg_temperature']
                avg_noise = input_data['avg_noise']
                avg_humidity = input_data['avg_humidity']
                steps = input_data['steps']
                work_hours = input_data['work_hours']
                avg_sleep = input_data['sleep_hours']  # Use input sleep hours
                
                # Get historical data for this employee (for trend analysis)
                employee_data = analyzer.merged_df[analyzer.merged_df['crew_id'] == crew_id].copy()
                
                # Analyze sleep cycle trend
                sleep_trend_analysis = analyzer._analyze_sleep_trend(employee_data)
                
                # Calculate health score
                health_score = analyzer.calculate_health_score(avg_hr, steps, avg_sleep, work_hours)
                
                # Check goals and award badges/points
                goals_result = check_and_award_goals(
                    analyzer, crew_id, avg_hr, steps, avg_sleep, work_hours, health_score, employee_data
                )
                
                # Store data in session state for Gamification tab
                st.session_state['health_assessment_data'] = {
                    'crew_id': crew_id,
                    'avg_hr': avg_hr,
                    'steps': steps,
                    'sleep_hours': avg_sleep,
                    'work_hours': work_hours,
                    'health_score': health_score,
                    'avg_temperature': avg_temperature,
                    'avg_noise': avg_noise,
                    'avg_humidity': avg_humidity,
                    'goals_result': goals_result,
                    'timestamp': pd.Timestamp.now()
                }
                
                # Show reward pop-ups for completed goals (no balloons in Health Assessment tab)
                if goals_result['completed_goals']:
                    for goal_name in goals_result['completed_goals']:
                        goal = goals_result['goals'][goal_name]
                        st.success(f"🎉 **{goal['badge']}** - {goal['name']} completed! Earned {goal['points']} points!")
                
                # Generate personalized recommendations
                recommendations = analyzer._generate_personalized_recommendations(
                    avg_hr, steps, avg_sleep, work_hours, sleep_trend_analysis, employee_data
                )
                
                # Generate environmental warnings
                env_warnings = analyzer._analyze_environmental_factors(avg_temperature, avg_noise, avg_humidity)
                
                # Prepare result
                result = {
                    'crew_id': crew_id,
                    'health_score': health_score,
                    'recommendations': recommendations,
                    'environmental_warnings': env_warnings,
                    'goals_result': goals_result,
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
                
                # Display results
                st.markdown("---")
                st.success("✅ Analysis Complete!")
                
                # Display Goal Summary as textual info
                if goals_result['completed_goals']:
                    completed_count = len(goals_result['completed_goals'])
                    completed_goals_list = ', '.join([goals_result['goals'][name]['name'] for name in goals_result['completed_goals']])
                    st.info(f"""
                    **🎯 Goal Achievement Summary:**
                    - **Goals Completed:** {completed_count} out of 5 goals
                    - **Total Points Earned:** {goals_result['total_points']} out of {goals_result['total_possible']} possible points
                    - **Completion Rate:** {goals_result['completion_rate']:.1f}%
                    - **Completed Goals:** {completed_goals_list}
                    
                    🎮 Check the **Gamification** tab to see all your badges and achievements!
                    """)
                
                # Health Score Display
                health_score = result['health_score']
                score_color = "#4CAF50" if health_score >= 80 else "#FF9800" if health_score >= 60 else "#f44336"
                
                col1, col2, col3 = st.columns([1, 2, 1])
                with col2:
                    st.markdown(f"""
                    <div style="text-align: center; padding: 20px; background-color: #f0f0f0; border-radius: 10px; margin: 20px 0;">
                        <h3 style="color: #666; margin-bottom: 10px;">Health Score</h3>
                        <h1 style="color: {score_color}; font-size: 4rem; margin: 0;">{health_score:.1f}/100</h1>
                    </div>
                    """, unsafe_allow_html=True)
                
                # Historical Comparison Section
                st.markdown("---")
                st.subheader("📈 Historical Comparison")
                
                # Get historical data for last 30 days
                employee_data = analyzer.merged_df[analyzer.merged_df['crew_id'] == crew_id].copy()
                
                if len(employee_data) > 0:
                    # Sort by date and get last 30 days
                    employee_data['date'] = pd.to_datetime(employee_data['date'])
                    employee_data_sorted = employee_data.sort_values('date')
                    last_30_days = employee_data_sorted.tail(30)
                    
                    # Calculate historical averages
                    hist_avg_hr = last_30_days['hr_mean'].mean() if 'hr_mean' in last_30_days.columns else avg_hr
                    hist_avg_steps = last_30_days['total_steps'].mean() if 'total_steps' in last_30_days.columns else steps
                    hist_avg_sleep = last_30_days['total_sleep_hours'].mean() if 'total_sleep_hours' in last_30_days.columns else avg_sleep
                    hist_avg_work = last_30_days['total_work_hours'].mean() if 'total_work_hours' in last_30_days.columns else work_hours
                    
                    # Calculate deviations
                    hr_deviation = avg_hr - hist_avg_hr
                    steps_deviation = steps - hist_avg_steps
                    sleep_deviation = avg_sleep - hist_avg_sleep
                    work_deviation = work_hours - hist_avg_work
                    
                    # Calculate percentage changes
                    hr_pct_change = (hr_deviation / hist_avg_hr * 100) if hist_avg_hr > 0 else 0
                    steps_pct_change = (steps_deviation / hist_avg_steps * 100) if hist_avg_steps > 0 else 0
                    sleep_pct_change = (sleep_deviation / hist_avg_sleep * 100) if hist_avg_sleep > 0 else 0
                    work_pct_change = (work_deviation / hist_avg_work * 100) if hist_avg_work > 0 else 0
                    
                    # Current vs Historical Averages
                    st.markdown("### 📊 Current Metrics vs Historical Averages (Last 30 Days)")
                    
                    metrics_comparison_cols = st.columns(4)
                    
                    with metrics_comparison_cols[0]:
                        # Heart Rate comparison
                        hr_delta_color = "normal" if abs(hr_pct_change) < 5 else "inverse" if hr_deviation > 0 else "normal"
                        hr_delta = f"{hr_pct_change:+.1f}%"
                        st.metric(
                            "Heart Rate",
                            f"{avg_hr:.0f} bpm",
                            delta=hr_delta,
                            delta_color=hr_delta_color,
                            help=f"Historical avg: {hist_avg_hr:.1f} bpm"
                        )
                        if abs(hr_pct_change) > 5:
                            if hr_deviation > 0:
                                st.caption("⚠️ Above average")
                            else:
                                st.caption("✅ Below average")
                    
                    with metrics_comparison_cols[1]:
                        # Steps comparison
                        steps_delta_color = "normal" if steps_pct_change > -10 else "inverse"
                        steps_delta = f"{steps_pct_change:+.1f}%"
                        st.metric(
                            "Steps",
                            f"{steps:,}",
                            delta=steps_delta,
                            delta_color=steps_delta_color,
                            help=f"Historical avg: {hist_avg_steps:.0f} steps"
                        )
                        if steps_pct_change < -10:
                            st.caption("⚠️ Below average")
                        elif steps_pct_change > 10:
                            st.caption("✅ Above average")
                    
                    with metrics_comparison_cols[2]:
                        # Sleep comparison
                        sleep_delta_color = "normal" if sleep_pct_change > -5 else "inverse"
                        sleep_delta = f"{sleep_pct_change:+.1f}%"
                        st.metric(
                            "Sleep Hours",
                            f"{avg_sleep:.1f} hrs",
                            delta=sleep_delta,
                            delta_color=sleep_delta_color,
                            help=f"Historical avg: {hist_avg_sleep:.1f} hrs"
                        )
                        if sleep_pct_change < -5:
                            st.caption("⚠️ Below average")
                        elif sleep_pct_change > 5:
                            st.caption("✅ Above average")
                    
                    with metrics_comparison_cols[3]:
                        # Work Hours comparison
                        work_delta_color = "normal" if work_pct_change < 10 else "inverse"
                        work_delta = f"{work_pct_change:+.1f}%"
                        st.metric(
                            "Work Hours",
                            f"{work_hours:.1f} hrs",
                            delta=work_delta,
                            delta_color=work_delta_color,
                            help=f"Historical avg: {hist_avg_work:.1f} hrs"
                        )
                        if work_pct_change > 10:
                            st.caption("⚠️ Above average")
                        elif work_pct_change < -10:
                            st.caption("✅ Below average")
                    
                    # Trend Charts - Last 30 Days
                    st.markdown("### 📉 Trend Charts: Last 30 Days vs Today")
                    
                    # Prepare data for charts
                    chart_data = last_30_days.copy()
                    today_date = pd.Timestamp.now().normalize()
                    
                    # Create subplots for all metrics
                    fig = make_subplots(
                        rows=2, cols=2,
                        subplot_titles=('Heart Rate (bpm)', 'Steps', 'Sleep Hours', 'Work Hours'),
                        vertical_spacing=0.12,
                        horizontal_spacing=0.1
                    )
                    
                    # Heart Rate Chart
                    fig.add_trace(
                        go.Scatter(
                            x=chart_data['date'],
                            y=chart_data['hr_mean'],
                            mode='lines+markers',
                            name='Historical HR',
                            line=dict(color='#1f77b4', width=2),
                            marker=dict(size=4),
                            showlegend=False
                        ),
                        row=1, col=1
                    )
                    # Add today's value
                    fig.add_trace(
                        go.Scatter(
                            x=[today_date],
                            y=[avg_hr],
                            mode='markers',
                            name="Today's HR",
                            marker=dict(size=12, color='red', symbol='star'),
                            showlegend=False
                        ),
                        row=1, col=1
                    )
                    # Add historical average line
                    fig.add_hline(
                        y=hist_avg_hr,
                        line_dash="dash",
                        line_color="gray",
                        annotation_text=f"Avg: {hist_avg_hr:.1f}",
                        row=1, col=1
                    )
                    
                    # Steps Chart
                    fig.add_trace(
                        go.Scatter(
                            x=chart_data['date'],
                            y=chart_data['total_steps'],
                            mode='lines+markers',
                            name='Historical Steps',
                            line=dict(color='#2ca02c', width=2),
                            marker=dict(size=4),
                            showlegend=False
                        ),
                        row=1, col=2
                    )
                    fig.add_trace(
                        go.Scatter(
                            x=[today_date],
                            y=[steps],
                            mode='markers',
                            name="Today's Steps",
                            marker=dict(size=12, color='red', symbol='star'),
                            showlegend=False
                        ),
                        row=1, col=2
                    )
                    fig.add_hline(
                        y=hist_avg_steps,
                        line_dash="dash",
                        line_color="gray",
                        annotation_text=f"Avg: {hist_avg_steps:.0f}",
                        row=1, col=2
                    )
                    
                    # Sleep Hours Chart
                    fig.add_trace(
                        go.Scatter(
                            x=chart_data['date'],
                            y=chart_data['total_sleep_hours'],
                            mode='lines+markers',
                            name='Historical Sleep',
                            line=dict(color='#9467bd', width=2),
                            marker=dict(size=4),
                            showlegend=False
                        ),
                        row=2, col=1
                    )
                    fig.add_trace(
                        go.Scatter(
                            x=[today_date],
                            y=[avg_sleep],
                            mode='markers',
                            name="Today's Sleep",
                            marker=dict(size=12, color='red', symbol='star'),
                            showlegend=False
                        ),
                        row=2, col=1
                    )
                    fig.add_hline(
                        y=hist_avg_sleep,
                        line_dash="dash",
                        line_color="gray",
                        annotation_text=f"Avg: {hist_avg_sleep:.1f}",
                        row=2, col=1
                    )
                    
                    # Work Hours Chart
                    fig.add_trace(
                        go.Scatter(
                            x=chart_data['date'],
                            y=chart_data['total_work_hours'],
                            mode='lines+markers',
                            name='Historical Work',
                            line=dict(color='#ff7f0e', width=2),
                            marker=dict(size=4),
                            showlegend=False
                        ),
                        row=2, col=2
                    )
                    fig.add_trace(
                        go.Scatter(
                            x=[today_date],
                            y=[work_hours],
                            mode='markers',
                            name="Today's Work",
                            marker=dict(size=12, color='red', symbol='star'),
                            showlegend=False
                        ),
                        row=2, col=2
                    )
                    fig.add_hline(
                        y=hist_avg_work,
                        line_dash="dash",
                        line_color="gray",
                        annotation_text=f"Avg: {hist_avg_work:.1f}",
                        row=2, col=2
                    )
                    
                    # Update layout
                    fig.update_layout(
                        height=700,
                        showlegend=False,
                        title_text="30-Day Trend Comparison with Today's Values",
                        title_x=0.5
                    )
                    
                    # Update x-axis labels
                    fig.update_xaxes(title_text="Date", row=2, col=1)
                    fig.update_xaxes(title_text="Date", row=2, col=2)
                    fig.update_xaxes(title_text="Date", row=1, col=1)
                    fig.update_xaxes(title_text="Date", row=1, col=2)
                    
                    # Update y-axis labels
                    fig.update_yaxes(title_text="Heart Rate (bpm)", row=1, col=1)
                    fig.update_yaxes(title_text="Steps", row=1, col=2)
                    fig.update_yaxes(title_text="Sleep Hours", row=2, col=1)
                    fig.update_yaxes(title_text="Work Hours", row=2, col=2)
                    
                    st.plotly_chart(fig, use_container_width=True)
                    
                    # Deviation Summary
                    st.markdown("### 📊 Deviation Summary")
                    deviation_cols = st.columns(4)
                    
                    deviation_data = [
                        ("Heart Rate", hr_deviation, hr_pct_change, "bpm"),
                        ("Steps", steps_deviation, steps_pct_change, "steps"),
                        ("Sleep", sleep_deviation, sleep_pct_change, "hrs"),
                        ("Work Hours", work_deviation, work_pct_change, "hrs")
                    ]
                    
                    for idx, (metric_name, deviation, pct_change, unit) in enumerate(deviation_data):
                        with deviation_cols[idx]:
                            # Determine color and icon
                            if abs(pct_change) < 5:
                                status = "✅ Normal"
                                color = "#4CAF50"
                            elif (metric_name in ["Heart Rate", "Work Hours"] and deviation > 0) or \
                                 (metric_name in ["Steps", "Sleep"] and deviation < 0):
                                status = "⚠️ Concerning"
                                color = "#FF9800"
                            else:
                                status = "✅ Good"
                                color = "#4CAF50"
                            
                            st.markdown(f"""
                            <div style="padding: 10px; background-color: #f0f0f0; border-radius: 5px; border-left: 4px solid {color};">
                                <strong>{metric_name}</strong><br>
                                <span style="font-size: 1.2em;">{deviation:+.1f} {unit}</span><br>
                                <small>{pct_change:+.1f}% from avg</small><br>
                                <small style="color: {color};">{status}</small>
                            </div>
                            """, unsafe_allow_html=True)
                
                else:
                    st.info("ℹ️ No historical data available for comparison. Historical comparison will be available after you have at least one day of recorded data.")
                
                # Today's Metrics Summary
                st.subheader("📊 Today's Metrics Summary")
                metrics_cols = st.columns(4)
                
                metrics_data = result['metrics']
                with metrics_cols[0]:
                    st.metric("Heart Rate", f"{metrics_data['avg_hr']:.0f} bpm")
                with metrics_cols[1]:
                    st.metric("Steps", f"{metrics_data['steps']:,}")
                with metrics_cols[2]:
                    st.metric("Sleep Hours", f"{metrics_data['sleep_hours']:.1f} hrs")
                with metrics_cols[3]:
                    st.metric("Work Hours", f"{metrics_data['work_hours']:.1f} hrs")
                
                # Create tabs for recommendations and environmental analysis
                rec_tab, env_tab = st.tabs(["💡 Personalized Recommendations", "🌍 Environmental Analysis"])
                
                # Personalized Recommendations Tab
                with rec_tab:
                    st.subheader("💡 Personalized Health Recommendations")
                    recommendations = result['recommendations']
                    
                    if recommendations:
                        for i, rec in enumerate(recommendations, 1):
                            # Determine icon and color based on recommendation type
                            if "⚠️" in rec or "🚨" in rec:
                                st.warning(rec)
                            elif "✅" in rec:
                                st.success(rec)
                            else:
                                st.info(rec)
                    else:
                        st.info("No specific recommendations at this time.")
                
                # Environmental Analysis Tab
                with env_tab:
                    st.subheader("🌍 Environmental Factor Warnings & Alerts")
                    env_warnings = result['environmental_warnings']
                    
                    if env_warnings:
                        for warning in env_warnings:
                            # Determine warning level and display accordingly
                            if "🚨" in warning or "WARNING" in warning.upper():
                                st.error(warning)
                            elif "⚠️" in warning or "ELEVATED" in warning.upper() or "APPROACHING" in warning.upper():
                                st.warning(warning)
                            else:
                                st.success(warning)
                    else:
                        st.info("No environmental warnings at this time.")
                
                # Additional Information
                with st.expander("ℹ️ About This Analysis"):
                    st.markdown("""
                    **How the Health Score is Calculated:**
                    - The health score (0-100) is based on multiple factors including heart rate, steps, sleep hours, and work hours
                    - Your historical data is analyzed to identify trends and patterns
                    - Sleep cycle trends are evaluated to detect deficiencies
                    
                    **Recommendations:**
                    - Personalized recommendations are generated based on your input metrics and historical patterns
                    - Sleep deficiency warnings are based on your sleep cycle trend analysis
                    - Heart rate, work hours, and step count recommendations follow health guidelines
                    
                    **Environmental Factors:**
                    - Temperature, noise, and humidity levels are analyzed separately
                    - Warnings are provided when thresholds are exceeded
                    - These factors can impact your health and should be monitored
                    """)
                
            except Exception as e:
                st.error(f"❌ Error during analysis: {str(e)}")
                st.exception(e)
    
    else:
        # Show instructions when form is not submitted
        st.info("👆 Fill in the form above and click 'Predict Health Score & Get Recommendations' to see your personalized health analysis.")

def show_gamification(analyzer):
    """Display gamification system with goals, rewards, badges, and progress tracking"""
    st.header("🎮 Health Gamification & Achievements")
    st.markdown("Complete daily health goals to earn points, badges, and achievements!")
    
    # Check if data is loaded
    if analyzer.merged_df is None:
        st.error("❌ Data not loaded. Please ensure data is properly loaded.")
        return
    
    # Check if data from Health Assessment tab is available
    using_health_assessment_data = False
    health_assessment_data = st.session_state.get('health_assessment_data', None)
    
    if health_assessment_data is not None:
        # Check if data is recent (within last hour)
        time_diff = pd.Timestamp.now() - health_assessment_data.get('timestamp', pd.Timestamp.now())
        if time_diff.total_seconds() < 3600:  # 1 hour
            using_health_assessment_data = True
            st.info("✅ **Using data from Health Assessment tab!** Your goals are based on the metrics you just entered.")
    
    # Get available employee IDs
    available_employees = sorted(analyzer.merged_df['crew_id'].unique())
    
    if len(available_employees) == 0:
        st.error("❌ No employee data available.")
        return
    
    # Employee selector
    if using_health_assessment_data:
        selected_employee = health_assessment_data['crew_id']
        st.info(f"👤 **Employee Selected:** {selected_employee} (from Health Assessment tab)")
    else:
        selected_employee = st.selectbox(
            "👤 Select Employee",
            options=available_employees,
            help="Choose an employee to view their gamification progress",
            key="gamification_employee"
        )
    
    if selected_employee:
        # Initialize variables for weekly progress (ensure they're always in scope)
        employee_data_sorted = None
        last_30_days = None
        
        # Use data from Health Assessment tab if available, otherwise use historical data
        if using_health_assessment_data:
            # Get goals result from Health Assessment tab
            goals_result = health_assessment_data['goals_result']
            goals = goals_result['goals']
            total_points = goals_result['total_points']
            total_possible = goals_result['total_possible']
            completion_rate = goals_result['completion_rate']
            completed_goals = goals_result['completed_goals']
            
            # Get today's values from Health Assessment data
            today_hr = health_assessment_data['avg_hr']
            today_steps = health_assessment_data['steps']
            today_sleep = health_assessment_data['sleep_hours']
            today_work = health_assessment_data['work_hours']
            today_health_score = health_assessment_data['health_score']
            
            # Get employee data for historical comparison
            employee_data = analyzer.merged_df[analyzer.merged_df['crew_id'] == selected_employee].copy()
            
            if len(employee_data) > 0:
                employee_data['date'] = pd.to_datetime(employee_data['date'])
                employee_data_sorted = employee_data.sort_values('date')
                
                # Get averages for weekly progress
                last_30_days = employee_data_sorted.tail(30) if len(employee_data_sorted) >= 30 else employee_data_sorted
            else:
                # If no historical data, create empty structure
                employee_data_sorted = pd.DataFrame()
                last_30_days = pd.DataFrame()
            avg_steps = last_30_days['total_steps'].mean() if 'total_steps' in last_30_days.columns else 0
            avg_sleep = last_30_days['total_sleep_hours'].mean() if 'total_sleep_hours' in last_30_days.columns else 7.0
            
            # Show entered metrics summary as a table
            st.markdown("### 📊 Entered Metrics Summary")
            
            # Create metrics data for table
            metrics_data = {
                'Metric': ['Heart Rate', 'Steps', 'Sleep Hours', 'Work Hours', 
                          'Temperature', 'Noise Level', 'Humidity'],
                'Value': [
                    f"{today_hr:.0f} bpm",
                    f"{today_steps:,}",
                    f"{today_sleep:.1f} hrs",
                    f"{today_work:.1f} hrs",
                    f"{health_assessment_data.get('avg_temperature', 0):.1f}°C",
                    f"{health_assessment_data.get('avg_noise', 0):.1f} dBA",
                    f"{health_assessment_data.get('avg_humidity', 0):.1f}%"
                ]
            }
            
            metrics_df = pd.DataFrame(metrics_data)
            st.dataframe(
                metrics_df,
                use_container_width=True,
                hide_index=True,
                column_config={
                    "Metric": st.column_config.TextColumn("Metric", width="medium"),
                    "Value": st.column_config.TextColumn("Value", width="medium")
                }
            )
            
            # Show reward pop-ups if goals were just completed (fireworks effect)
            if completed_goals:
                st.balloons()
        else:
            # Use historical data (original logic)
            # Get employee data
            employee_data = analyzer.merged_df[analyzer.merged_df['crew_id'] == selected_employee].copy()
            
            if len(employee_data) == 0:
                st.warning(f"⚠️ No data found for employee {selected_employee}.")
                return
            
            # Sort by date
            employee_data['date'] = pd.to_datetime(employee_data['date'])
            employee_data_sorted = employee_data.sort_values('date')
            
            # Get today's data (most recent entry) or use latest available
            today_data = employee_data_sorted.iloc[-1] if len(employee_data_sorted) > 0 else None
            
            if today_data is None:
                st.warning("⚠️ No recent data available for this employee.")
                return
            
            # Get today's values
            today_steps = today_data.get('total_steps', 0)
            today_sleep = today_data.get('total_sleep_hours', 0)
            today_hr = today_data.get('hr_mean', 75)
            today_work = today_data.get('total_work_hours', 8)
            
            # Calculate health score for today
            today_health_score = analyzer.calculate_health_score(today_hr, today_steps, today_sleep, today_work)
            
            # Get last 30 days for weekly progress calculations
            last_30_days = employee_data_sorted.tail(30) if len(employee_data_sorted) >= 30 else employee_data_sorted
            
            # Check goals using shared function
            goals_result = check_and_award_goals(
                analyzer, selected_employee, today_hr, today_steps, today_sleep, today_work, today_health_score, employee_data
            )
            
            goals = goals_result['goals']
            total_points = goals_result['total_points']
            total_possible = goals_result['total_possible']
            completion_rate = goals_result['completion_rate']
            completed_goals = goals_result['completed_goals']
            
            # Show entered metrics summary as a table
            st.markdown("### 📊 Metrics Summary")
            
            # Create metrics data for table
            metrics_data = {
                'Metric': ['Heart Rate', 'Steps', 'Sleep Hours', 'Work Hours'],
                'Value': [
                    f"{today_hr:.0f} bpm",
                    f"{today_steps:,}",
                    f"{today_sleep:.1f} hrs",
                    f"{today_work:.1f} hrs"
                ]
            }
            
            metrics_df = pd.DataFrame(metrics_data)
            st.dataframe(
                metrics_df,
                use_container_width=True,
                hide_index=True,
                column_config={
                    "Metric": st.column_config.TextColumn("Metric", width="medium"),
                    "Value": st.column_config.TextColumn("Value", width="medium")
                }
            )
            
            # Show reward pop-ups for completed goals (fireworks effect)
            if completed_goals:
                st.balloons()

        
        # Display header with points and completion
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Total Points", f"{total_points}", delta=f"{total_possible} possible")
        with col2:
            st.metric("Goals Completed", f"{len(completed_goals)}/5", delta=f"{completion_rate:.1f}%")
        with col3:
            # Determine milestone badge
            if total_points >= 300:
                milestone = "🏆 Legend"
                milestone_color = "#ffd700"
            elif total_points >= 250:
                milestone = "🥇 Champion"
                milestone_color = "#c0c0c0"
            elif total_points >= 200:
                milestone = "⚔️ Health Warrior"
                milestone_color = "#cd7f32"
            elif total_points >= 100:
                milestone = "⭐ Rising Star"
                milestone_color = "#87ceeb"
            else:
                milestone = "🌱 Beginner"
                milestone_color = "#90ee90"
            
            st.markdown(f"""
            <div style="text-align: center; padding: 15px; background: linear-gradient(135deg, {milestone_color}22, {milestone_color}44); 
                        border-radius: 10px; border: 2px solid {milestone_color};">
                <h3 style="margin: 0; color: {milestone_color};">{milestone}</h3>
            </div>
            """, unsafe_allow_html=True)
        
        st.markdown("---")
        
        # Daily Goals Section
        st.subheader("🎯 Daily Goals Progress")
        
        # Display each goal with progress bar and badge
        for goal_name, goal in goals.items():
            with st.container():
                col1, col2, col3 = st.columns([3, 2, 1])
                
                with col1:
                    # Goal name and description
                    status_icon = "✅" if goal['completed'] else "⏳"
                    st.markdown(f"### {status_icon} {goal['name']}")
                    st.caption(goal['description'])
                
                with col2:
                    # Progress display
                    if goal_name == 'heart_rate':
                        # Special handling for heart rate (range)
                        hr_value = today_hr if using_health_assessment_data else goal['current']
                        progress_pct = 100 if goal['completed'] else max(0, min(100, 
                            ((hr_value - goal['target_min']) / (goal['target_max'] - goal['target_min']) * 100)))
                        current_display = f"{goal['current']:.1f} bpm"
                        target_display = f"{goal['target_min']}-{goal['target_max']} bpm"
                    elif goal_name == 'work_life':
                        # Special handling for work hours (range: 5-10 hours)
                        work_value = goal['current']
                        if goal['completed']:
                            progress_pct = 100
                        elif work_value < goal['target_min']:
                            # Below minimum (5 hours)
                            progress_pct = max(0, min(50, (work_value / goal['target_min']) * 50))
                        elif work_value > goal['target_max']:
                            # Above maximum (10 hours)
                            progress_pct = 50  # Show 50% if over limit
                        else:
                            # Within range
                            progress_pct = 50 + ((work_value - goal['target_min']) / (goal['target_max'] - goal['target_min']) * 50)
                        current_display = f"{goal['current']:.1f} hrs"
                        target_display = f"{goal['target_min']}-{goal['target_max']} hrs"
                    else:
                        # For other goals
                        if 'target' in goal and goal['target'] > 0:
                            progress_pct = min(100, (goal['current'] / goal['target']) * 100) if goal['target'] > 0 else 0
                        else:
                            progress_pct = 100 if goal['completed'] else 0
                        
                        if goal_name == 'steps':
                            current_display = f"{goal['current']:,.0f}"
                            target_display = f"{goal['target']:,.0f}"
                        elif goal_name == 'sleep':
                            current_display = f"{goal['current']:.1f} hrs"
                            target_display = f"{goal['target']:.1f} hrs"
                        else:  # health_score
                            current_display = f"{goal['current']:.1f}"
                            target_display = f"≥ {goal['target']:.1f}"
                    
                    # Progress bar
                    bar_color = goal['badge_color'] if goal['completed'] else "#95a5a6"
                    st.progress(progress_pct / 100)
                    st.caption(f"Current: {current_display} | Target: {target_display}")
                
                with col3:
                    # Points display
                    st.markdown(f"""
                    <div style="text-align: center; padding: 10px; background-color: #ecf0f1; border-radius: 8px; border: 2px solid #bdc3c7;">
                        <div style="font-weight: bold; color: #7f8c8d; font-size: 1.2em;">{goal['points']} pts</div>
                    </div>
                    """, unsafe_allow_html=True)
                
                # Show badge (earned or locked) under the goal
                badge_col = st.columns(1)[0]
                with badge_col:
                    if goal['completed']:
                        st.markdown(f"""
                        <div style="text-align: center; padding: 15px; background: linear-gradient(135deg, {goal['badge_color']}22, {goal['badge_color']}44); 
                                    border-radius: 10px; border: 2px solid {goal['badge_color']}; margin: 10px 0; min-height: 140px; max-height: 140px; display: flex; flex-direction: column; justify-content: center;">
                            <div style="font-size: 2.5em; margin-bottom: 6px; line-height: 1.2;">{goal['badge']}</div>
                            <div style="font-weight: bold; font-size: 0.75em; color: {goal['badge_color']}; margin-bottom: 4px; line-height: 1.2; word-wrap: break-word; overflow: hidden; text-overflow: ellipsis;">{goal['name']}</div>
                            <div style="color: #7f8c8d; font-size: 0.8em; margin-top: auto;">✅ Earned - {goal['points']} points</div>
                        </div>
                        """, unsafe_allow_html=True)
                    else:
                        st.markdown(f"""
                        <div style="text-align: center; padding: 15px; background-color: #ecf0f1; border-radius: 10px; border: 2px solid #bdc3c7; margin: 10px 0; opacity: 0.6; min-height: 140px; max-height: 140px; display: flex; flex-direction: column; justify-content: center;">
                            <div style="font-size: 2.5em; margin-bottom: 6px; filter: grayscale(100%); line-height: 1.2;">{goal['badge']}</div>
                            <div style="font-weight: bold; font-size: 0.75em; color: #7f8c8d; margin-bottom: 4px; line-height: 1.2; word-wrap: break-word; overflow: hidden; text-overflow: ellipsis;">{goal['name']}</div>
                            <div style="color: #95a5a6; font-size: 0.8em; margin-top: auto;">🔒 Locked - {goal['points']} points</div>
                        </div>
                        """, unsafe_allow_html=True)
                
                st.markdown("---")
        
        # Badges & Achievements Section
        st.subheader("🏅 Badges & Achievements")
        
        # All Goal Badges (Earned and Locked)
        st.markdown("### 🎯 Goal Completion Badges")
        badge_cols = st.columns(5)
        for idx, (goal_name, goal) in enumerate(goals.items()):
            with badge_cols[idx]:
                if goal['completed']:
                    st.markdown(f"""
                    <div style="text-align: center; padding: 15px; background: linear-gradient(135deg, {goal['badge_color']}22, {goal['badge_color']}44); 
                                border-radius: 10px; border: 2px solid {goal['badge_color']}; margin: 5px 0; min-height: 160px; max-height: 160px; display: flex; flex-direction: column; justify-content: center;">
                        <div style="font-size: 1.5em; margin-bottom: 6px; line-height: 1.2;">{goal['badge']}</div>
                        <div style="font-weight: bold; font-size: 0.7em; color: {goal['badge_color']}; margin-bottom: 4px; line-height: 1.2; word-wrap: break-word; overflow: hidden; text-overflow: ellipsis;">{goal['name']}</div>
                        <div style="color: #7f8c8d; font-size: 0.65em; margin-top: auto;">✅ Earned</div>
                    </div>
                    """, unsafe_allow_html=True)
                else:
                    st.markdown(f"""
                    <div style="text-align: center; padding: 15px; background-color: #ecf0f1; border-radius: 10px; border: 2px solid #bdc3c7; margin: 5px 0; opacity: 0.6; min-height: 160px; max-height: 160px; display: flex; flex-direction: column; justify-content: center;">
                        <div style="font-size: 1.5em; margin-bottom: 6px; filter: grayscale(100%); line-height: 1.2;">{goal['badge']}</div>
                        <div style="font-weight: bold; font-size: 0.7em; color: #7f8c8d; margin-bottom: 4px; line-height: 1.2; word-wrap: break-word; overflow: hidden; text-overflow: ellipsis;">{goal['name']}</div>
                        <div style="color: #95a5a6; font-size: 0.65em; margin-top: auto;">🔒 Locked</div>
                    </div>
                    """, unsafe_allow_html=True)
        
        # Insights for Locked Goals
        locked_goals = {name: goal for name, goal in goals.items() if not goal['completed']}
        if locked_goals:
            st.markdown("---")
            
            # Get current values and averages (already defined in the scope above)
            current_steps = today_steps
            current_sleep = today_sleep
            current_hr = today_hr
            current_work = today_work
            current_health_score = today_health_score
            personal_avg_steps = goals_result.get('avg_steps', 0)
            personal_avg_sleep = goals_result.get('avg_sleep', 7.0)
            
            for goal_name, goal in locked_goals.items():
                insight = ""
                suggestion = ""
                
                if goal_name == 'steps':
                    diff = personal_avg_steps - current_steps
                    if diff > 0:
                        insight = f"You are {int(diff):,} steps below your personal average ({int(personal_avg_steps):,} steps) based on your steps trend."
                        suggestion = "Try to move more throughout the day - take walking breaks, use stairs instead of elevators, or go for a walk to reach the goal!"
                
                elif goal_name == 'sleep':
                    diff = personal_avg_sleep - current_sleep
                    if diff > 0:
                        insight = f"You are {diff:.1f} hours below your personal average ({personal_avg_sleep:.1f} hours) based on your sleep trend."
                        suggestion = "Aim for better sleep hygiene - maintain a consistent sleep schedule, create a relaxing bedtime routine, and ensure your sleep environment is comfortable to reach the goal!"
                
                elif goal_name == 'heart_rate':
                    if current_hr < 60:
                        diff = 60 - current_hr
                        insight = f"Your heart rate ({current_hr:.0f} bpm) is {diff:.0f} bpm below the healthy range (60-90 bpm)."
                        suggestion = "Consider light physical activity or consult with a healthcare provider. Aim to maintain your heart rate between 60-90 bpm for optimal health!"
                    elif current_hr > 90:
                        diff = current_hr - 90
                        insight = f"Your heart rate ({current_hr:.0f} bpm) is {diff:.0f} bpm above the healthy range (60-90 bpm)."
                        suggestion = "Take time to rest and relax - practice deep breathing, reduce stress, and avoid overexertion. Aim to bring your heart rate within 60-90 bpm range!"
                
                elif goal_name == 'work_life':
                    if current_work < 5:
                        diff = 5 - current_work
                        insight = f"Your work hours ({current_work:.1f} hrs) are {diff:.1f} hours below the recommended range (5-10 hours)."
                        suggestion = "While low work hours can be good, ensure you're maintaining a balanced schedule. Aim for 5-10 hours of work for optimal work-life balance!"
                    elif current_work > 10:
                        diff = current_work - 10
                        insight = f"Your work hours ({current_work:.1f} hrs) are {diff:.1f} hours above the recommended range (5-10 hours)."
                        suggestion = "Consider reducing your work hours and taking more breaks. Aim to keep work hours between 5-10 hours for better work-life balance and health!"
                
                elif goal_name == 'health_score':
                    diff = 70 - current_health_score
                    if diff > 0:
                        insight = f"Your health score ({current_health_score:.0f}) is {diff:.0f} points below the target (70) based on your entered metrics."
                        suggestion = "Focus on improving your heart rate, steps, sleep, and work-life balance. Small improvements in each area will help boost your overall health score to reach the goal!"
                
                if insight and suggestion:
                    st.info(f"**{goal['name']}** 🔒\n\n{insight}\n\n💡 **Suggestion:** {suggestion}")
        
        st.markdown("---")
        
        # Milestone badges
        st.markdown("### 🏆 Milestone Badges")
        milestone_badges = [
            {"name": "🌱 Beginner", "points": 0, "color": "#90ee90", "desc": "Start your health journey"},
            {"name": "⭐ Rising Star", "points": 100, "color": "#87ceeb", "desc": "Earn 100+ points"},
            {"name": "⚔️ Health Warrior", "points": 200, "color": "#cd7f32", "desc": "Earn 200+ points"},
            {"name": "🥇 Champion", "points": 250, "color": "#c0c0c0", "desc": "Earn 250+ points"},
            {"name": "🏆 Legend", "points": 300, "color": "#ffd700", "desc": "Earn 300+ points"}
        ]
        
        milestone_cols = st.columns(5)
        for idx, milestone in enumerate(milestone_badges):
            with milestone_cols[idx]:
                is_earned = total_points >= milestone['points']
                opacity = "1" if is_earned else "0.3"
                border_color = milestone['color'] if is_earned else "#bdc3c7"
                
                st.markdown(f"""
                <div style="text-align: center; padding: 15px; background: linear-gradient(135deg, {milestone['color']}{'44' if is_earned else '11'}, {milestone['color']}{'66' if is_earned else '22'}); 
                            border-radius: 10px; border: 2px solid {border_color}; opacity: {opacity}; min-height: 160px; display: flex; flex-direction: column; justify-content: center;">
                    <div style="font-size: 1.5em; margin-bottom: 8px; line-height: 1.2;">{milestone['name']}</div>
                    <div style="font-size: 0.8em; color: #7f8c8d; margin-bottom: 5px; line-height: 1.3;">{milestone['desc']}</div>
                    <div style="font-weight: bold; font-size: 0.85em; margin-top: 5px; color: {milestone['color'] if is_earned else '#7f8c8d'};">{milestone['points']} pts</div>
                    <div style="font-size: 0.7em; margin-top: auto; color: #7f8c8d;">{"✅ Earned" if is_earned else "🔒 Locked"}</div>
                </div>
                """, unsafe_allow_html=True)
        
        # Progress to Next Badge
        next_milestone = None
        for milestone in milestone_badges:
            if total_points < milestone['points']:
                next_milestone = milestone
                break
        
        st.markdown("---")
        
        if next_milestone:
            points_needed = next_milestone['points'] - total_points
            
            # Progress bar: max is next milestone points, current is total_points
            progress_percentage = (total_points / next_milestone['points'] * 100) if next_milestone['points'] > 0 else 0
            
            col1, col2 = st.columns([2, 1])
            
            with col1:
                st.markdown(f"🎯 {points_needed} more points to reach {next_milestone['name']} level")
                
                # Visual progress bar showing current points out of next milestone points
                st.markdown(f"""
                <div style="background-color: #ecf0f1; border-radius: 10px; height: 30px; position: relative; margin: 10px 0;">
                    <div style="background: linear-gradient(90deg, #3498db, #2980b9); 
                                border-radius: 10px; height: 100%; width: {min(progress_percentage, 100)}%; 
                                display: flex; align-items: center; justify-content: center; transition: width 0.5s;">
                        <span style="color: white; font-weight: bold; font-size: 0.85em; text-shadow: 1px 1px 2px rgba(0,0,0,0.3);">
                            {total_points} / {next_milestone['points']} pts
                        </span>
                    </div>
                </div>
                """, unsafe_allow_html=True)
            
            with col2:
                st.metric("Current Points", f"{total_points}", delta=f"{points_needed} to go")
        else:
            # User has reached the highest badge
            highest_badge = milestone_badges[-1]
            st.success(f"🎉 **Congratulations!** You've reached the highest badge: **{highest_badge['name']}** with {total_points} points!")
            st.markdown(f"""
            <div style="background: linear-gradient(135deg, {highest_badge['color']}44, {highest_badge['color']}66); 
                        border-radius: 10px; padding: 20px; text-align: center; margin: 10px 0;">
                <div style="font-size: 2em; margin-bottom: 10px;">{highest_badge['name']}</div>
                <div style="font-size: 1.2em; color: #7f8c8d;">Keep maintaining your excellent health habits!</div>
            </div>
            """, unsafe_allow_html=True)
        
        st.markdown("---")
        
        # Weekly Progress Section - Only show if data is available
        try:
            # Check if required variables are available
            if employee_data_sorted is not None and len(employee_data_sorted) > 0:
                # Ensure last_30_days is available for calculations
                if last_30_days is None:
                    last_30_days = employee_data_sorted.tail(30) if len(employee_data_sorted) >= 30 else employee_data_sorted
                
                # Get last 7 days of data
                last_7_days = employee_data_sorted.tail(7) if len(employee_data_sorted) >= 7 else employee_data_sorted
                
                if len(last_7_days) > 0 and last_30_days is not None and len(last_30_days) > 0:
                    st.subheader("📈 Weekly Progress Dashboard")
                    
                    # Calculate goals completed per day
                    daily_goals_data = []
                    daily_points_data = []
                    
                    for _, day_data in last_7_days.iterrows():
                        day_steps = day_data.get('total_steps', 0)
                        day_sleep = day_data.get('total_sleep_hours', 0)
                        day_hr = day_data.get('hr_mean', 75)
                        day_work = day_data.get('total_work_hours', 8)
                        day_health_score = analyzer.calculate_health_score(day_hr, day_steps, day_sleep, day_work)
                        
                        day_goals_completed = 0
                        day_points = 0
                        
                        # Use averages from goals_result if available, otherwise calculate
                        if using_health_assessment_data and 'avg_steps' in goals_result:
                            day_avg_steps = goals_result['avg_steps']
                            day_avg_sleep = goals_result['avg_sleep']
                        else:
                            # Calculate from historical data
                            day_avg_steps = last_30_days['total_steps'].mean() if 'total_steps' in last_30_days.columns else 0
                            day_avg_sleep = last_30_days['total_sleep_hours'].mean() if 'total_sleep_hours' in last_30_days.columns else 7.0
                        
                        if day_steps >= day_avg_steps:
                            day_goals_completed += 1
                            day_points += 50
                        if day_sleep >= day_avg_sleep:
                            day_goals_completed += 1
                            day_points += 50
                        if 60 <= day_hr <= 90:
                            day_goals_completed += 1
                            day_points += 30
                        if 5 <= day_work <= 10:
                            day_goals_completed += 1
                            day_points += 40
                        if day_health_score >= 70:
                            day_goals_completed += 1
                            day_points += 100
                        
                        daily_goals_data.append(day_goals_completed)
                        daily_points_data.append(day_points)
                    
                    # Create weekly progress chart
                    fig = make_subplots(
                        rows=2, cols=1,
                        subplot_titles=('Goals Completed per Day', 'Points Earned per Day'),
                        vertical_spacing=0.15
                    )
                    
                    # Goals completed chart
                    fig.add_trace(
                        go.Bar(
                            x=last_7_days['date'].dt.strftime('%Y-%m-%d'),
                            y=daily_goals_data,
                            name='Goals Completed',
                            marker_color='#3498db',
                            text=daily_goals_data,
                            textposition='outside'
                        ),
                        row=1, col=1
                    )
                    
                    # Points earned chart
                    fig.add_trace(
                        go.Bar(
                            x=last_7_days['date'].dt.strftime('%Y-%m-%d'),
                            y=daily_points_data,
                            name='Points Earned',
                            marker_color='#2ecc71',
                            text=daily_points_data,
                            textposition='outside'
                        ),
                        row=2, col=1
                    )
                    
                    fig.update_layout(
                        height=600,
                        showlegend=False,
                        title_text="7-Day Progress Overview",
                        title_x=0.5
                    )
                    
                    fig.update_xaxes(title_text="Date", row=2, col=1)
                    fig.update_yaxes(title_text="Goals Completed", row=1, col=1)
                    fig.update_yaxes(title_text="Points", row=2, col=1)
                    
                    st.plotly_chart(fig, use_container_width=True)
                    
                    # Weekly summary metrics
                    st.markdown("### 📊 Weekly Summary")
                    summary_cols = st.columns(4)
                    
                    total_weekly_goals = sum(daily_goals_data)
                    total_weekly_points = sum(daily_points_data)
                    avg_daily_goals = np.mean(daily_goals_data) if daily_goals_data else 0
                    
                    # Safely calculate best day
                    best_day = None
                    best_day_points = 0
                    if daily_points_data and len(daily_points_data) > 0:
                        best_day_idx = np.argmax(daily_points_data)
                        if 0 <= best_day_idx < len(daily_points_data) and best_day_idx < len(last_7_days):
                            best_day = last_7_days.iloc[best_day_idx]['date']
                            best_day_points = daily_points_data[best_day_idx]
                    
                    with summary_cols[0]:
                        st.metric("Total Goals", f"{total_weekly_goals}", delta=f"{avg_daily_goals:.1f} avg/day")
                    with summary_cols[1]:
                        st.metric("Total Points", f"{total_weekly_points}", delta=f"{total_weekly_points/7:.0f} avg/day")
                    with summary_cols[2]:
                        st.metric("Avg Daily Goals", f"{avg_daily_goals:.1f}/5")
                    with summary_cols[3]:
                        if best_day is not None:
                            st.metric("Best Day", best_day.strftime('%b %d'), delta=f"{best_day_points} pts")
                        else:
                            st.metric("Best Day", "N/A")
                    
                    # Information message under Weekly Summary
                    st.markdown("---")
                    st.info("""
                    **📊 Weekly Summary Information:**
                    - **Total Goals**: Sum of all goals completed across the 7-day period
                    - **Total Points**: Cumulative points earned from all completed goals over the week
                    - **Avg Daily Goals**: Average number of goals completed per day (out of 5 possible goals)
                    - **Best Day**: The day with the highest points earned, showing your peak performance day
                    
                    💡 **Tip**: Aim to maintain consistent daily goal completion to improve your weekly average and unlock more achievements!
                    """)
                else:
                    # Hide section if not enough data
                    pass
            else:
                # Hide section if employee_data_sorted is not available
                pass
        except (NameError, KeyError, AttributeError, UnboundLocalError) as e:
            # Hide weekly progress sections if there's a reference error
            pass

def show_ai_assistant(analyzer, dept_recs, shift_recs):
    """Display AI Assistant interface"""
    st.header("🤖 AI Assistant")
    st.info("💡 Ask me anything about the employee data, health metrics, recommendations, or get suggestions in natural language!")
    
    # AI Configuration in Sidebar (always visible)
    import os
    env_api_key = os.getenv('OPENAI_API_KEY')
    
    st.sidebar.markdown("### 🤖 AI Configuration")
    st.sidebar.info("💡 **Note**: The AI assistant works great without an API key using rule-based responses!")
    
    use_openai = st.sidebar.checkbox(
        "Use OpenAI (optional)", 
        value=bool(env_api_key) or (st.session_state.get('use_openai', False)),
        help="Enable for enhanced AI responses. Requires OpenAI API key.",
        key="use_openai_checkbox"
    )
    
    api_key = env_api_key  # Use environment variable if available
    
    if use_openai:
        if env_api_key:
            st.sidebar.success("✅ Using API key from environment")
            api_key = env_api_key
        else:
            api_key = st.sidebar.text_input(
                "OpenAI API Key", 
                type="password", 
                help="Enter your OpenAI API key (or set OPENAI_API_KEY environment variable)",
                placeholder="sk-...",
                value=st.session_state.get('openai_api_key', ''),
                key="openai_api_key_input"
            )
            if api_key:
                st.session_state['openai_api_key'] = api_key
            else:
                st.sidebar.warning("⚠️ No API key provided. Using rule-based mode.")
                use_openai = False
    else:
        api_key = None
    
    # Initialize or update AI agent
    needs_reinit = (
        'ai_agent' not in st.session_state or
        st.session_state.get('last_use_openai') != use_openai or
        st.session_state.get('last_api_key') != api_key
    )
    
    if needs_reinit:
        # Only pass use_openai=True if we actually have an API key
        should_use_openai = use_openai and bool(api_key)
        
        st.session_state.ai_agent = SeafarerAIAgent(
            analyzer, 
            dept_recommendations=dept_recs,
            shift_recommendations=shift_recs,
            use_openai=should_use_openai,
            api_key=api_key if should_use_openai else None
        )
        st.session_state['last_use_openai'] = use_openai
        st.session_state['last_api_key'] = api_key
        if not st.session_state.get('chat_history'):
            st.session_state.chat_history = []
        if 'last_processed_query' not in st.session_state:
            st.session_state['last_processed_query'] = ''
        if 'just_processed' not in st.session_state:
            st.session_state['just_processed'] = False
    
    # Show current mode with status
    agent = st.session_state.get('ai_agent')
    if agent:
        if agent.use_openai and agent.client:
            st.sidebar.success("🤖 Using OpenAI mode ✅")
        else:
            if use_openai and api_key:
                error_msg = getattr(agent, 'init_error', None)
                if error_msg:
                    st.sidebar.error(f"❌ OpenAI failed to initialize")
                    with st.sidebar.expander("🔍 Error Details", expanded=True):
                        st.error(f"**Error:** {error_msg}")
                        # Check if it's a quota error
                        if "quota" in error_msg.lower() or "insufficient_quota" in error_msg.lower():
                            st.error("**This is a billing/quota issue:**")
                            st.write("1. Visit https://platform.openai.com/account/billing")
                            st.write("2. Add a payment method to your OpenAI account")
                            st.write("3. Check your usage limits and upgrade if needed")
                            st.write("4. The rule-based mode works great without API!")
                        else:
                            st.write("**Troubleshooting:**")
                            st.write("1. Verify your API key is correct and complete")
                            st.write("2. Check if the key starts with 'sk-'")
                            st.write("3. Ensure you have API credits/quota")
                            st.write("4. Check your internet connection")
                            st.write("5. Try regenerating the key at platform.openai.com")
                            st.write("6. Make sure the key hasn't been revoked")
                else:
                    st.sidebar.warning("⚠️ OpenAI initialization status unknown")
            else:
                st.sidebar.info("📊 Using rule-based mode")
    else:
        st.sidebar.info("📊 Using rule-based mode")
    
    # Reinitialize button
    if st.sidebar.button("🔄 Reinitialize AI Agent", help="Click if you changed API key settings"):
        if 'ai_agent' in st.session_state:
            del st.session_state['ai_agent']
        st.rerun()
    
    # Chat interface
    st.subheader("💬 Chat with AI Assistant")
    
    # Display chat history
    chat_container = st.container()
    with chat_container:
        for i, (role, message) in enumerate(st.session_state.chat_history):
            if role == "user":
                st.markdown(f"**You:** {message}")
            else:
                st.markdown(f"**AI:** {message}")
            st.markdown("---")
    
    # Quick questions
    st.subheader("💡 Quick Questions")
    quick_questions = [
        "What is the average heart rate?",
        "How many employees are at risk?",
        "What are the department recommendations?",
        "Show me shift recommendations for next day",
        "Which employees need attention?",
        "Give me suggestions for improving employee health"
    ]
    
    cols = st.columns(3)
    for idx, question in enumerate(quick_questions):
        with cols[idx % 3]:
            if st.button(question, key=f"quick_{idx}", use_container_width=True):
                # Check if already processed
                last_query = st.session_state.get('last_processed_query', '')
                if question != last_query:
                    # Add to chat history
                    st.session_state.chat_history.append(("user", question))
                    # Get response
                    with st.spinner("Thinking..."):
                        response = st.session_state.ai_agent.ask(question)
                        st.session_state.chat_history.append(("assistant", response))
                        st.session_state['last_processed_query'] = question
                        st.session_state['just_processed'] = True
                    st.rerun()
    
    # User input
    st.subheader("Ask a Question")
    
    # Use a form to handle input properly - this automatically clears on submit
    with st.form(key="chat_form", clear_on_submit=True):
        user_query = st.text_input(
            "Type your question here...",
            placeholder="e.g., What is the health status of CREW-0001?",
            key="chat_input"
        )
        
        col1, col2 = st.columns([1, 4])
        with col1:
            ask_button = st.form_submit_button("Ask", type="primary", use_container_width=True)
        with col2:
            clear_button = st.form_submit_button("Clear Chat", use_container_width=True)
    
    # Handle clear button
    if clear_button:
        st.session_state.chat_history = []
        st.session_state['last_processed_query'] = ''
        st.rerun()
    
    # Handle ask button
    if ask_button and user_query:
        # Check if this query was already processed (prevent duplicate processing)
        last_query = st.session_state.get('last_processed_query', '')
        if user_query != last_query:
            # Add user query to history
            st.session_state.chat_history.append(("user", user_query))
            
            # Get AI response
            with st.spinner("Thinking..."):
                try:
                    # Check if using OpenAI
                    is_using_openai = st.session_state.ai_agent.use_openai and st.session_state.ai_agent.client is not None
                    if is_using_openai:
                        st.info("🤖 Using OpenAI for enhanced response...")
                    else:
                        st.info("📊 Using rule-based response...")
                    
                    response = st.session_state.ai_agent.ask(user_query)
                    st.session_state.chat_history.append(("assistant", response))
                    st.session_state['last_processed_query'] = user_query
                except Exception as e:
                    error_msg = f"Error getting response: {str(e)}"
                    st.error(error_msg)
                    st.session_state.chat_history.append(("assistant", error_msg))
                    st.session_state['last_processed_query'] = user_query
            
            st.rerun()
    
    # Example queries
    with st.expander("📚 Example Queries"):
        st.markdown("""
        **Health Metrics:**
        - "What is the average heart rate?"
        - "How many employees have insufficient sleep?"
        - "Show me employees with high heart rate"
        
        **Recommendations:**
        - "What are the department recommendations?"
        - "Recommend shifts for next day"
        - "Which employees need reassignment?"
        
        **Employee Specific:**
        - "Tell me about CREW-0001"
        - "What is the health status of CREW-0050?"
        
        **Risk Assessment:**
        - "Which employees are at risk?"
        - "Show me health concerns"
        - "What are the main health issues?"
        
        **Suggestions:**
        - "Give me suggestions for improving employee health"
        - "What should we do about low sleep?"
        - "Recommend actions for high heart rate employees"
        """)

if __name__ == "__main__":
    main()

