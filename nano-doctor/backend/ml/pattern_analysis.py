import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression

def generate_insights(records_df):
    """
    Analyzes historical data to generate AI/ML insights.
    Requires at least 7 days of data.
    """
    if records_df.empty or len(records_df) < 7:
        return [{
            'type': 'General',
            'title': 'Need More Data',
            'insight': 'Continue recording your daily information to generate personalized trend insights.',
            'severity': 'Info'
        }]

    insights = []
    
    # Sort chronologically
    df = records_df.sort_values(by='record_date').reset_index(drop=True)
    
    # 1. Sleep Trend Analysis (using Linear Regression)
    if 'sleep_duration' in df.columns:
        df['sleep_duration'] = df['sleep_duration'].astype(float)
        X = np.arange(len(df)).reshape(-1, 1)
        y_sleep = df['sleep_duration'].values
        
        model_sleep = LinearRegression()
        model_sleep.fit(X, y_sleep)
        slope_sleep = model_sleep.coef_[0]
        
        # If slope is negative and significant (e.g., losing > 15 mins per day over the period)
        if slope_sleep < -0.25: 
            insights.append({
                'type': 'Sleep',
                'title': 'Sleep Duration Trend',
                'insight': 'Your recent data shows a pattern of progressively reduced sleep.',
                'explanation': f'Your average sleep is decreasing by roughly {abs(slope_sleep)*60:.0f} minutes per day.',
                'severity': 'Warning',
                'action': 'Try setting a consistent bedtime and avoiding screens 1 hour before sleep.'
            })
        elif slope_sleep > 0.25:
            insights.append({
                'type': 'Sleep',
                'title': 'Sleep Duration Trend',
                'insight': 'Your water intake is improving compared with last week (or rather, your sleep is increasing).',
                'explanation': 'Your average sleep duration is trending upwards.',
                'severity': 'Good',
                'action': 'Keep maintaining your consistent sleep schedule.'
            })

    # 2. Hydration Pattern
    if 'water_intake' in df.columns:
        df['water_intake'] = df['water_intake'].astype(float)
        # Using simple pandas rolling/statistical analysis
        last_7 = df.tail(7)
        # Assuming target is around 2.5 for this simple check
        low_water_days = last_7[last_7['water_intake'] < 2.0].shape[0]
        
        if low_water_days >= 5:
            insights.append({
                'type': 'Hydration',
                'title': 'Hydration Consistency',
                'insight': f'Your hydration has been below optimal levels on {low_water_days} of the last 7 days.',
                'explanation': 'Consistent mild dehydration can lead to fatigue and headaches.',
                'severity': 'Warning',
                'action': 'Try keeping a water bottle at your desk or setting hourly reminders.'
            })
        elif low_water_days <= 1:
            insights.append({
                'type': 'Hydration',
                'title': 'Hydration Consistency',
                'insight': 'Your water intake is excellent.',
                'explanation': 'You are consistently hitting optimal hydration levels.',
                'severity': 'Good',
                'action': 'Keep up the great work!'
            })

    # 3. Activity vs Sleep Correlation (Simple Pattern Matching)
    if 'steps' in df.columns and 'sleep_duration' in df.columns:
        df['steps'] = df['steps'].astype(float)
        recent = df.tail(3)
        if recent['steps'].mean() > df['steps'].mean() and recent['sleep_duration'].mean() < df['sleep_duration'].mean():
            insights.append({
                'type': 'Activity',
                'title': 'Activity vs Recovery',
                'insight': 'Your recent data shows a pattern of reduced sleep combined with increased activity.',
                'explanation': 'High activity requires adequate recovery. Reducing sleep during active periods may lead to burnout.',
                'severity': 'Alert',
                'action': 'Prioritize an extra hour of sleep tonight to aid muscle and nervous system recovery.'
            })

    if not insights:
        insights.append({
            'type': 'General',
            'title': 'Stable Routine',
            'insight': 'Your health metrics have remained relatively consistent.',
            'explanation': 'No significant negative trends or anomalies detected.',
            'severity': 'Good',
            'action': 'Continue logging data daily.'
        })

    return insights
