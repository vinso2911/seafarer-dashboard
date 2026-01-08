"""
AI Agent for Seafarer Employee Data Analysis
Provides natural language querying and intelligent recommendations
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional
import json
import warnings
warnings.filterwarnings('ignore')

try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
    print("OpenAI not available. Using rule-based responses.")

class SeafarerAIAgent:
    """AI Agent for answering questions about seafarer employee data"""
    
    def __init__(self, analyzer, dept_recommendations=None, shift_recommendations=None, use_openai=False, api_key=None):
        self.analyzer = analyzer
        self.dept_recommendations = dept_recommendations
        self.shift_recommendations = shift_recommendations
        self.client = None
        self.use_openai = False
        self.init_error = None
        
        # Only enable OpenAI if library is available
        if not OPENAI_AVAILABLE:
            print("OpenAI library not installed. Using rule-based responses.")
            self.init_error = "OpenAI library not installed"
            return
        
        # If use_openai is True and we have an API key, initialize
        if use_openai and api_key:
            try:
                # Validate API key format
                if not api_key.startswith('sk-'):
                    raise ValueError("API key must start with 'sk-'")
                
                # Create client
                self.client = OpenAI(api_key=api_key)
                
                # Test the connection with a simple call
                try:
                    # Make a minimal test call to verify the key works
                    test_response = self.client.models.list(timeout=5)
                    self.use_openai = True
                    self.init_error = None
                    print(f"✅ OpenAI initialized and verified successfully")
                except Exception as test_error:
                    error_msg = str(test_error)
                    # Check for specific error types
                    if "insufficient_quota" in error_msg or "429" in error_msg or "quota" in error_msg.lower():
                        self.init_error = "Insufficient quota: Your OpenAI account has exceeded its quota or needs billing setup. Visit https://platform.openai.com/account/billing"
                    elif "Invalid API key" in error_msg or "401" in error_msg:
                        self.init_error = "Invalid API key: The API key is incorrect or has been revoked"
                    else:
                        self.init_error = error_msg
                    self.use_openai = False
                    self.client = None
                    print(f"❌ Error verifying OpenAI API key: {error_msg}")
            except ValueError as ve:
                self.use_openai = False
                self.client = None
                self.init_error = str(ve)
                print(f"❌ API key format error: {ve}")
            except Exception as e:
                self.use_openai = False
                self.client = None
                self.init_error = str(e)
                print(f"❌ Error initializing OpenAI: {e}")
        elif use_openai:
            # Try to get from environment
            import os
            env_api_key = os.getenv('OPENAI_API_KEY')
            if env_api_key:
                try:
                    if not env_api_key.startswith('sk-'):
                        raise ValueError("API key must start with 'sk-'")
                    
                    self.client = OpenAI(api_key=env_api_key)
                    # Test the connection
                    try:
                        test_response = self.client.models.list(timeout=5)
                        self.use_openai = True
                        self.init_error = None
                        print("✅ OpenAI initialized from environment variable and verified")
                    except Exception as test_error:
                        error_msg = str(test_error)
                        # Check for specific error types
                        if "insufficient_quota" in error_msg or "429" in error_msg or "quota" in error_msg.lower():
                            self.init_error = "Insufficient quota: Your OpenAI account has exceeded its quota or needs billing setup. Visit https://platform.openai.com/account/billing"
                        elif "Invalid API key" in error_msg or "401" in error_msg:
                            self.init_error = "Invalid API key: The API key is incorrect or has been revoked"
                        else:
                            self.init_error = error_msg
                        self.use_openai = False
                        self.client = None
                        print(f"❌ Error verifying OpenAI from environment: {error_msg}")
                except ValueError as ve:
                    self.use_openai = False
                    self.client = None
                    self.init_error = str(ve)
                    print(f"❌ API key format error: {ve}")
                except Exception as e:
                    self.use_openai = False
                    self.client = None
                    self.init_error = str(e)
                    print(f"❌ Error initializing OpenAI from environment: {e}")
            else:
                print("⚠️ OpenAI requested but no API key provided. Using rule-based responses.")
                self.use_openai = False
                self.init_error = "No API key provided"
        
        # Final check - if use_openai was requested but failed, ensure error is set
        if use_openai and not self.use_openai and not self.init_error:
            self.init_error = "OpenAI initialization failed for unknown reason. Check console logs."
            print(f"⚠️ Warning: OpenAI requested but initialization failed without error message")
    
    def get_data_summary(self) -> Dict:
        """Get comprehensive data summary for context"""
        # Calculate average sleep and steps per employee for accurate counts
        avg_sleep_per_employee = self.analyzer.merged_df.groupby('crew_id')['total_sleep_hours'].mean() if len(self.analyzer.merged_df) > 0 else pd.Series()
        avg_steps_per_employee = self.analyzer.merged_df.groupby('crew_id')['total_steps'].mean() if len(self.analyzer.merged_df) > 0 else pd.Series()
        
        summary = {
            'total_employees': len(self.analyzer.merged_df['crew_id'].unique()),
            'date_range': {
                'start': str(self.analyzer.merged_df['date'].min()),
                'end': str(self.analyzer.merged_df['date'].max())
            },
            'health_metrics': {
                'avg_heart_rate': float(self.analyzer.merged_df['hr_mean'].mean()),
                'avg_steps': float(self.analyzer.merged_df['total_steps'].mean()),
                'avg_sleep': float(self.analyzer.merged_df['total_sleep_hours'].mean()),
                'avg_work_hours': float(self.analyzer.merged_df['total_work_hours'].mean())
            },
            'departments': list(self.analyzer.department_requirements.keys()) if hasattr(self.analyzer, 'department_requirements') else [],
            'shifts': ['MORNING', 'AFTERNOON', 'NIGHT'],
            'health_risks': {
                'high_hr_count': len(self.analyzer.merged_df[self.analyzer.merged_df['hr_mean'] > 100]['crew_id'].unique()),
                'low_sleep_count': len(avg_sleep_per_employee[avg_sleep_per_employee < 5]) if len(avg_sleep_per_employee) > 0 else 0,
                'low_activity_count': len(avg_steps_per_employee[avg_steps_per_employee < 5000]) if len(avg_steps_per_employee) > 0 else 0
            }
        }
        
        if self.dept_recommendations is not None and len(self.dept_recommendations) > 0:
            summary['department_recommendations'] = {
                'total': len(self.dept_recommendations),
                'need_reassignment': len(self.dept_recommendations[
                    self.dept_recommendations['current_department'] != self.dept_recommendations['recommended_department']
                ]),
                'avg_score': float(self.dept_recommendations['recommendation_score'].mean())
            }
        
        if self.shift_recommendations is not None and len(self.shift_recommendations) > 0:
            summary['shift_recommendations'] = {
                'total': len(self.shift_recommendations),
                'morning': len(self.shift_recommendations[self.shift_recommendations['recommended_shift'] == 'MORNING']),
                'afternoon': len(self.shift_recommendations[self.shift_recommendations['recommended_shift'] == 'AFTERNOON']),
                'night': len(self.shift_recommendations[self.shift_recommendations['recommended_shift'] == 'NIGHT']),
                'avg_score': float(self.shift_recommendations['combined_score'].mean())
            }
        
        return summary
    
    def query_data(self, query: str) -> pd.DataFrame:
        """Query the data based on natural language"""
        query_lower = query.lower()
        
        # Employee-specific queries
        if 'employee' in query_lower or 'crew' in query_lower:
            # Extract employee ID if mentioned
            import re
            crew_ids = re.findall(r'CREW-\d+', query.upper())
            if crew_ids:
                return self.analyzer.merged_df[self.analyzer.merged_df['crew_id'].isin(crew_ids)]
        
        # Department queries
        if 'department' in query_lower:
            if 'current_department' in self.analyzer.merged_df.columns:
                dept_keywords = {
                    'deck': 'DECK_OPERATIONS',
                    'engine': 'ENGINE_ROOM',
                    'navigation': 'NAVIGATION',
                    'galley': 'GALLEY_CATERING',
                    'catering': 'GALLEY_CATERING'
                }
                for keyword, dept in dept_keywords.items():
                    if keyword in query_lower:
                        return self.analyzer.merged_df[self.analyzer.merged_df['current_department'] == dept]
        
        # Health metric queries
        if 'heart rate' in query_lower or 'hr' in query_lower:
            if 'high' in query_lower:
                return self.analyzer.merged_df[self.analyzer.merged_df['hr_mean'] > 100]
            elif 'low' in query_lower:
                return self.analyzer.merged_df[self.analyzer.merged_df['hr_mean'] < 70]
        
        if 'sleep' in query_lower:
            if 'low' in query_lower or 'insufficient' in query_lower:
                # Get employees with average sleep < 5 hours
                avg_sleep_per_employee = self.analyzer.merged_df.groupby('crew_id')['total_sleep_hours'].mean()
                low_sleep_crew_ids = avg_sleep_per_employee[avg_sleep_per_employee < 5].index.tolist()
                return self.analyzer.merged_df[self.analyzer.merged_df['crew_id'].isin(low_sleep_crew_ids)]
        
        if 'steps' in query_lower or 'activity' in query_lower:
            if 'low' in query_lower:
                # Get employees with average steps < 5000
                avg_steps_per_employee = self.analyzer.merged_df.groupby('crew_id')['total_steps'].mean()
                low_activity_crew_ids = avg_steps_per_employee[avg_steps_per_employee < 5000].index.tolist()
                return self.analyzer.merged_df[self.analyzer.merged_df['crew_id'].isin(low_activity_crew_ids)]
        
        # Return all data if no specific match
        return self.analyzer.merged_df
    
    def generate_rule_based_response(self, query: str) -> str:
        """Generate response using rule-based logic"""
        query_lower = query.lower()
        summary = self.get_data_summary()
        
        # Greetings
        if any(word in query_lower for word in ['hello', 'hi', 'hey', 'greetings']):
            return f"Hello! I'm your AI assistant for seafarer employee data analysis. I can help you with:\n" \
                   f"- Health metrics and trends\n" \
                   f"- Department and shift recommendations\n" \
                   f"- Employee-specific queries\n" \
                   f"- Risk assessments\n\n" \
                   f"We have data for {summary['total_employees']} employees. How can I help you?"
        
        # Overview questions
        if any(word in query_lower for word in ['overview', 'summary', 'total', 'how many']):
            return f"**Data Overview:**\n\n" \
                   f"📊 **Total Employees**: {summary['total_employees']}\n" \
                   f"📅 **Date Range**: {summary['date_range']['start'][:10]} to {summary['date_range']['end'][:10]}\n\n" \
                   f"**Average Health Metrics:**\n" \
                   f"💓 Heart Rate: {summary['health_metrics']['avg_heart_rate']:.1f} bpm\n" \
                   f"🚶 Daily Steps: {summary['health_metrics']['avg_steps']:.0f}\n" \
                   f"😴 Sleep Hours: {summary['health_metrics']['avg_sleep']:.2f} hrs\n" \
                   f"💼 Work Hours: {summary['health_metrics']['avg_work_hours']:.2f} hrs\n\n" \
                   f"**Health Risks:**\n" \
                   f"⚠️ High Heart Rate (>100 bpm): {summary['health_risks']['high_hr_count']} employees\n" \
                   f"⚠️ Insufficient Sleep (<5 hrs): {summary['health_risks']['low_sleep_count']} employees\n" \
                   f"⚠️ Low Activity (<5000 steps): {summary['health_risks']['low_activity_count']} employees"
        
        # Health metrics questions
        if 'heart rate' in query_lower or 'hr' in query_lower:
            avg_hr = summary['health_metrics']['avg_heart_rate']
            high_hr = summary['health_risks']['high_hr_count']
            if 'average' in query_lower or 'mean' in query_lower:
                return f"The average heart rate across all employees is **{avg_hr:.1f} bpm**.\n\n" \
                       f"⚠️ {high_hr} employees have elevated heart rates (>100 bpm), which may indicate stress or health concerns."
            elif 'high' in query_lower:
                return f"**High Heart Rate Alert:**\n\n" \
                       f"⚠️ {high_hr} employees have heart rates above 100 bpm.\n\n" \
                       f"**Recommendation**: These employees should:\n" \
                       f"- Consider stress management programs\n" \
                       f"- Review work assignments for high-stress roles\n" \
                       f"- Schedule health check-ups"
        
        if 'sleep' in query_lower:
            avg_sleep = summary['health_metrics']['avg_sleep']
            low_sleep = summary['health_risks']['low_sleep_count']
            if 'average' in query_lower or 'mean' in query_lower:
                return f"The average sleep duration is **{avg_sleep:.2f} hours** per day.\n\n" \
                       f"⚠️ {low_sleep} employees are getting less than 5 hours of sleep, which is below recommended levels."
            elif 'low' in query_lower or 'insufficient' in query_lower:
                return f"**Insufficient Sleep Alert:**\n\n" \
                       f"⚠️ {low_sleep} employees are getting less than 5 hours of sleep.\n\n" \
                       f"**Recommendations**:\n" \
                       f"- Implement sleep hygiene programs\n" \
                       f"- Review shift schedules to allow adequate rest\n" \
                       f"- Consider assigning these employees to shifts that align with their sleep patterns"
        
        if 'steps' in query_lower or 'activity' in query_lower:
            avg_steps = summary['health_metrics']['avg_steps']
            low_activity = summary['health_risks']['low_activity_count']
            return f"**Physical Activity Analysis:**\n\n" \
                   f"📊 Average daily steps: **{avg_steps:.0f} steps**\n" \
                   f"⚠️ {low_activity} employees have low activity levels (<5000 steps/day)\n\n" \
                   f"**Recommendations**:\n" \
                   f"- Encourage physical activity programs\n" \
                   f"- Consider assigning low-activity employees to more physically demanding departments"
        
        # Department questions
        if 'department' in query_lower or 'engine room' in query_lower or 'deck' in query_lower or 'navigation' in query_lower or 'galley' in query_lower:
            # Specific department queries
            if 'engine room' in query_lower or 'engine' in query_lower:
                dept_data = self.analyzer.merged_df[self.analyzer.merged_df['current_department'] == 'ENGINE_ROOM'] if 'current_department' in self.analyzer.merged_df.columns else pd.DataFrame()
                if len(dept_data) > 0:
                    return f"**Engine Room Department Details:**\n\n" \
                           f"👥 **Employees**: {len(dept_data['crew_id'].unique())} employees\n" \
                           f"💓 **Avg Heart Rate**: {dept_data['hr_mean'].mean():.1f} bpm\n" \
                           f"🚶 **Avg Steps**: {dept_data['total_steps'].mean():.0f} steps/day\n" \
                           f"😴 **Avg Sleep**: {dept_data['total_sleep_hours'].mean():.2f} hrs/day\n" \
                           f"💼 **Avg Work Hours**: {dept_data['total_work_hours'].mean():.2f} hrs/day\n\n" \
                           f"**Department Requirements:**\n" \
                           f"- Ideal Heart Rate: 65-85 bpm (Technical work, requires stability)\n" \
                           f"- Minimum Steps: 5,000 steps/day\n" \
                           f"- Minimum Sleep: 7.0 hours/day\n" \
                           f"- Health Priority: Stability and focus"
                else:
                    return "Engine Room department data not available."
            
            if 'recommend' in query_lower or 'suggest' in query_lower:
                if summary.get('department_recommendations'):
                    recs = summary['department_recommendations']
                    return f"**Department Recommendations:**\n\n" \
                           f"📊 Total analyzed: {recs['total']} employees\n" \
                           f"🔄 Need reassignment: {recs['need_reassignment']} employees\n" \
                           f"⭐ Average recommendation score: {recs['avg_score']:.2f}\n\n" \
                           f"**Recommendation**: Review the department assignments page to see specific recommendations for each employee."
                else:
                    return "Department recommendations are not available. Please run the analysis first."
            elif 'distribution' in query_lower or 'how many' in query_lower:
                if 'current_department' in self.analyzer.merged_df.columns:
                    dept_counts = self.analyzer.merged_df['current_department'].value_counts()
                    response = "**Current Department Distribution:**\n\n"
                    for dept, count in dept_counts.items():
                        response += f"• {dept.replace('_', ' ')}: {count} employees\n"
                    return response
        
        # Shift questions
        if 'shift' in query_lower:
            if 'recommend' in query_lower or 'next day' in query_lower:
                if summary.get('shift_recommendations'):
                    recs = summary['shift_recommendations']
                    return f"**Next Day Shift Recommendations:**\n\n" \
                           f"🌅 Morning Shift: {recs['morning']} employees\n" \
                           f"🌆 Afternoon Shift: {recs['afternoon']} employees\n" \
                           f"🌙 Night Shift: {recs['night']} employees\n\n" \
                           f"⭐ Average combined score: {recs['avg_score']:.2f}\n\n" \
                           f"These recommendations are based on employee sleep patterns, fatigue levels, and health metrics."
                else:
                    return "Shift recommendations are not available. Please run the analysis first."
        
        # Risk assessment
        if 'risk' in query_lower or 'at risk' in query_lower or 'concern' in query_lower:
            risks = summary['health_risks']
            total = summary['total_employees']
            return f"**Health Risk Assessment:**\n\n" \
                   f"⚠️ **High Heart Rate**: {risks['high_hr_count']} employees ({risks['high_hr_count']/total*100:.1f}%)\n" \
                   f"⚠️ **Insufficient Sleep**: {risks['low_sleep_count']} employees ({risks['low_sleep_count']/total*100:.1f}%)\n" \
                   f"⚠️ **Low Activity**: {risks['low_activity_count']} employees ({risks['low_activity_count']/total*100:.1f}%)\n\n" \
                   f"**Action Items**:\n" \
                   f"1. Schedule health check-ups for high-risk employees\n" \
                   f"2. Implement wellness programs\n" \
                   f"3. Review work assignments and shift schedules"
        
        # Employee-specific queries
        if any(word in query_lower for word in ['employee', 'crew', 'worker']):
            import re
            crew_ids = re.findall(r'CREW-\d+', query.upper())
            if crew_ids:
                emp_id = crew_ids[0]
                emp_data = self.analyzer.merged_df[self.analyzer.merged_df['crew_id'] == emp_id]
                if len(emp_data) > 0:
                    return f"**Employee {emp_id} Analysis:**\n\n" \
                           f"💓 Avg Heart Rate: {emp_data['hr_mean'].mean():.1f} bpm\n" \
                           f"🚶 Avg Steps: {emp_data['total_steps'].mean():.0f}\n" \
                           f"😴 Avg Sleep: {emp_data['total_sleep_hours'].mean():.2f} hrs\n" \
                           f"💼 Avg Work: {emp_data['total_work_hours'].mean():.2f} hrs\n\n" \
                           f"View detailed recommendations on the Employee Details page."
                else:
                    return f"Employee {emp_id} not found in the dataset."
        
        # Suggestions and recommendations
        if any(word in query_lower for word in ['suggest', 'recommend', 'advice', 'what should']):
            return self._generate_suggestions(summary)
        
        # Default response
        return f"I understand you're asking about: '{query}'\n\n" \
               f"I can help you with:\n" \
               f"- Health metrics (heart rate, sleep, steps, activity)\n" \
               f"- Department and shift recommendations\n" \
               f"- Risk assessments\n" \
               f"- Employee-specific queries\n" \
               f"- Data summaries and trends\n\n" \
               f"Try asking:\n" \
               f"- 'What is the average heart rate?'\n" \
               f"- 'Show me employees at risk'\n" \
               f"- 'What are the department recommendations?'\n" \
               f"- 'Recommend shifts for next day'"
    
    def _generate_suggestions(self, summary: Dict) -> str:
        """Generate actionable suggestions based on data"""
        suggestions = []
        
        # Health-based suggestions
        if summary['health_risks']['high_hr_count'] > summary['total_employees'] * 0.3:
            suggestions.append("⚠️ **High Heart Rate Concern**: Over 30% of employees have elevated heart rates. Consider implementing stress management programs.")
        
        if summary['health_risks']['low_sleep_count'] > summary['total_employees'] * 0.5:
            suggestions.append("😴 **Sleep Deprivation**: Over 50% of employees are getting insufficient sleep. Review shift schedules and work hours.")
        
        if summary['health_metrics']['avg_sleep'] < 5:
            suggestions.append("💤 **Sleep Quality**: Average sleep is below 5 hours. This may impact employee health and performance.")
        
        # Department suggestions
        if summary.get('department_recommendations'):
            if summary['department_recommendations']['need_reassignment'] > 0:
                suggestions.append(f"🔄 **Department Optimization**: {summary['department_recommendations']['need_reassignment']} employees could benefit from department reassignment.")
        
        # Shift suggestions
        if summary.get('shift_recommendations'):
            suggestions.append("🕐 **Shift Planning**: Use the shift recommendations to optimize next-day assignments based on employee health patterns.")
        
        if not suggestions:
            suggestions.append("✅ Overall health metrics look good. Continue monitoring and use recommendations for optimization.")
        
        return "**Actionable Suggestions:**\n\n" + "\n\n".join(suggestions)
    
    def ask(self, query: str) -> str:
        """Main method to ask questions and get responses"""
        # Debug: Check if OpenAI should be used
        if self.use_openai and self.client:
            try:
                return self._ask_with_openai(query)
            except Exception as e:
                # If OpenAI fails, fall back to rule-based
                print(f"OpenAI error: {e}")
                return f"⚠️ OpenAI error occurred. Using rule-based response:\n\n{self.generate_rule_based_response(query)}"
        else:
            return self.generate_rule_based_response(query)
    
    def _ask_with_openai(self, query: str) -> str:
        """Use OpenAI to generate responses"""
        try:
            summary = self.get_data_summary()
            summary_text = json.dumps(summary, indent=2)
            
            system_prompt = """You are an AI assistant for seafarer employee health and activity data analysis.
            You help answer questions about employee health metrics, department assignments, shift recommendations, and provide insights.
            Be concise, helpful, and data-driven in your responses."""
            
            user_prompt = f"""Data Summary:
{summary_text}

User Question: {query}

Please provide a helpful, data-driven response. If you need specific data, mention what information would be helpful.
Be concise and actionable."""
            
            response = self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                max_tokens=500,
                temperature=0.7
            )
            
            return response.choices[0].message.content
        except Exception as e:
            # Fallback to rule-based
            return f"Error with AI response: {e}\n\n" + self.generate_rule_based_response(query)

