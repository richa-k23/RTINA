# RTINA Traffic System - Streamlit Interface (FIXED)
# Save as: app_streamlit.py
# Run: streamlit run app_streamlit.py

import streamlit as st
import requests
import folium
from streamlit_folium import st_folium
import pandas as pd
import time
from datetime import datetime
import json

# Page configuration
st.set_page_config(
    page_title="RTINA - Traffic Navigation",
    page_icon="🚗",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main {
        padding: 0rem 0rem;
    }
    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 20px;
        border-radius: 10px;
        color: white;
        margin: 10px 0;
    }
    .traffic-high {
        background: #ffebee;
        border-left: 4px solid #e74c3c;
        padding: 10px;
        border-radius: 5px;
    }
    .traffic-medium {
        background: #fff3e0;
        border-left: 4px solid #f39c12;
        padding: 10px;
        border-radius: 5px;
    }
    .traffic-low {
        background: #e8f5e9;
        border-left: 4px solid #34a853;
        padding: 10px;
        border-radius: 5px;
    }
</style>
""", unsafe_allow_html=True)

# API Base URL
API_BASE = "http://localhost:8001"

# Title
st.markdown("# 🚗 RTINA - Real-Time Traffic Navigation System")
st.markdown("Intelligent traffic management using AI-powered vehicle detection")

# Sidebar
with st.sidebar:
    st.header("🎮 Route Planner")
    
    # Get intersections
    try:
        response = requests.get(f"{API_BASE}/api/intersections")
        intersections_data = response.json()['data']
        intersections_dict = {i['name']: i['id'] for i in intersections_data}
    except:
        st.error("❌ Cannot connect to backend API")
        st.info("Make sure FastAPI is running on port 8001")
        st.stop()
    
    # Route planning inputs (FIXED - removed unnecessary column split)
    source_name = st.selectbox(
        "📍 Select Start Point",
        list(intersections_dict.keys()),
        key="source"
    )
    source_id = intersections_dict[source_name]
    
    destination_name = st.selectbox(
        "📍 Select Destination",
        list(intersections_dict.keys()),
        key="destination"
    )
    destination_id = intersections_dict[destination_name]
    
    # Route type selection
    st.markdown("**Route Type:**")
    route_type = st.radio(
        "Choose route optimization",
        ["Shortest Distance", "Fastest (Avoid Traffic)"],
        horizontal=True,
        label_visibility="collapsed"
    )
    
    # Calculate button
    if st.button("🗺️ Calculate Route", use_container_width=True):
        st.session_state.calculate_route = True
    
    # Traffic Status Section
    st.markdown("---")
    st.header("🚦 Traffic Status")
    
    try:
        response = requests.get(f"{API_BASE}/api/traffic/all")
        traffic_data = response.json()['data']
        
        # Display traffic for each intersection
        for int_id, traffic in traffic_data.items():
            status = traffic['status'].upper()
            icon = "🟢" if status == "LOW" else "🟡" if status == "MEDIUM" else "🔴"
            
            with st.container():
                col1, col2, col3 = st.columns([2, 1, 1])
                with col1:
                    st.markdown(f"**{traffic['name']}**")
                with col2:
                    st.markdown(f"{traffic['vehicle_count']} vehicles")
                with col3:
                    st.markdown(f"{icon}")
                
                # Congestion bar
                congestion = traffic['congestion_percentage']
                st.progress(congestion / 100, text=f"{congestion:.0f}%")
    except Exception as e:
        st.warning(f"⚠️ Unable to fetch traffic data: {str(e)}")

# Main content area
tab1, tab2, tab3 = st.tabs(["🗺️ Route Map", "📊 Traffic Analytics", "ℹ️ System Status"])

with tab1:
    st.subheader("Traffic Map - Nagpur City")
    
    # Create Folium map
    m = folium.Map(
        location=[21.145, 79.088],
        zoom_start=13,
        tiles="OpenStreetMap"
    )
    
    # Add intersection markers
    try:
        response = requests.get(f"{API_BASE}/api/intersections")
        intersections = response.json()['data']
        
        for intersection in intersections:
            status = intersection.get('status', 'low')
            color = "green" if status == "low" else "orange" if status == "medium" else "red"
            icon = folium.Icon(color=color, icon="info-sign")
            
            popup_text = f"""
            <b>{intersection['name']}</b><br>
            Vehicles: {intersection['vehicle_count']}<br>
            Congestion: {intersection['congestion']:.1f}%<br>
            Capacity: {intersection['capacity']}
            """
            
            folium.Marker(
                location=[intersection['lat'], intersection['lon']],
                popup=popup_text,
                icon=icon
            ).add_to(m)
        
        # Display map
        st_folium(m, width=1200, height=500)
    except Exception as e:
        st.error(f"❌ Error loading map: {e}")
    
    # Route calculation results
    if st.session_state.get('calculate_route'):
        st.markdown("---")
        st.subheader("📍 Calculated Route")
        
        try:
            if route_type == "Shortest Distance":
                endpoint = f"{API_BASE}/api/routes/shortest?source={source_id}&destination={destination_id}"
            else:
                endpoint = f"{API_BASE}/api/routes/fastest?source={source_id}&destination={destination_id}&avoid_congestion=true"
            
            response = requests.post(endpoint)
            route_data = response.json()['data']
            
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("📏 Distance", f"{route_data['distance_km']} km")
            with col2:
                st.metric("⏱️ Est. Time", f"{route_data['estimated_time_minutes']} min")
            with col3:
                st.metric("🛣️ Intersections", len(route_data['intersections']))
            
            # Route details
            st.markdown("**Route Path:**")
            st.markdown(" → ".join(route_data['intersections']))
            
            # Congestion levels on route
            if 'congestion_levels' in route_data:
                st.markdown("**Congestion Levels Along Route:**")
                for item in route_data['congestion_levels']:
                    congestion = item['congestion']
                    status = "🔴 High ⚠️" if congestion >= 80 else "🟡 Medium ⚡" if congestion >= 50 else "🟢 Low ✅"
                    col1, col2 = st.columns([3, 1])
                    with col1:
                        st.markdown(f"**{item['intersection']}**")
                    with col2:
                        st.markdown(f"{congestion:.0f}%")
                    st.progress(congestion / 100)
        except Exception as e:
            st.error(f"❌ Error calculating route: {e}")

with tab2:
    st.subheader("📊 Traffic Analytics")
    
    # Get all traffic data
    try:
        response = requests.get(f"{API_BASE}/api/traffic/all")
        traffic_data = response.json()['data']
        
        # Create dataframe
        df_data = []
        for int_id, traffic in traffic_data.items():
            df_data.append({
                'Intersection': traffic['name'],
                'Vehicles': traffic['vehicle_count'],
                'Congestion %': traffic['congestion_percentage'],
                'Capacity': traffic.get('capacity', 0),
                'Status': traffic['status'].upper()
            })
        
        df = pd.DataFrame(df_data)
        
        # Display table
        st.dataframe(df, use_container_width=True, hide_index=True)
        
        # Statistics
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("🚗 Total Vehicles", int(df['Vehicles'].sum()))
        with col2:
            st.metric("📊 Avg Congestion", f"{df['Congestion %'].mean():.1f}%")
        with col3:
            high_congestion = len(df[df['Status'] == 'HIGH'])
            st.metric("🔴 High Traffic", high_congestion)
        with col4:
            total_capacity = int(df['Capacity'].sum())
            st.metric("🚦 Total Capacity", total_capacity)
        
        # Charts
        st.markdown("---")
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("**Vehicle Count by Intersection**")
            st.bar_chart(df.set_index('Intersection')['Vehicles'])
        
        with col2:
            st.markdown("**Congestion % by Intersection**")
            st.bar_chart(df.set_index('Intersection')['Congestion %'])
    
    except Exception as e:
        st.error(f"❌ Error loading analytics: {e}")

with tab3:
    st.subheader("ℹ️ System Information")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### ✅ Backend Status")
        try:
            response = requests.get(f"{API_BASE}/api/health")
            health = response.json()
            st.success(f"✅ API Status: {health['status']}")
            st.info(f"Version: {health['version']}")
        except:
            st.error("❌ Backend API not responding")
    
    with col2:
        st.markdown("### ⚙️ System Configuration")
        st.info("""
        **Vehicle Detection:** YOLOv8 Nano
        
        **Database:** SQLite
        
        **Update Interval:** 15 seconds
        
        **Congestion Threshold:** 80%
        
        **Pathfinding:** A* Algorithm
        """)
    
    # Instructions
    st.markdown("---")
    st.markdown("### 📖 How to Use RTINA")
    st.markdown("""
    1. **Select Route** - Choose start and end points from sidebar
    2. **Choose Type** - Pick "Shortest Distance" or "Fastest Route"
    3. **Calculate** - Click the calculate button to see optimal path
    4. **Monitor** - View real-time traffic in sidebar
    5. **Analytics** - Check detailed stats in Analytics tab
    
    **Key Features:**
    - 🚗 Real-time vehicle detection using YOLOv8 AI
    - 🗺️ Interactive map with live traffic data
    - 📊 Traffic analytics with visual charts
    - 🛣️ Intelligent route optimization
    - 🚦 Congestion-aware navigation
    - ⚠️ Real-time traffic alerts
    """)
    
    st.markdown("---")
    st.markdown("### 👥 Project Information")
    st.markdown("""
    **System:** RTINA (Real-Time IoT-based Traffic Navigation)
    
    **Tech Stack:** Python • FastAPI • YOLOv8 • Streamlit • SQLite
    
    **Purpose:** Smart city traffic management and optimization
    
    **Status:** ✅ Fully Operational
    
    **Location:** Nagpur, India (5 major intersections)
    """)

# Auto-refresh section
st.markdown("---")
col1, col2 = st.columns(2)
with col1:
    if st.checkbox("🔄 Auto-refresh every 15 seconds"):
        time.sleep(15)
        st.rerun()

with col2:
    st.info("💡 Tip: Use the sidebar to plan routes and monitor traffic")

st.markdown("""
---
<div style='text-align: center; margin-top: 20px; padding: 20px; background: #f0f2f6; border-radius: 10px;'>
    <p style='color: #666; font-size: 12px; margin: 5px 0;'>
        <b>RTINA Traffic Navigation System</b> v1.0
    </p>
    <p style='color: #999; font-size: 11px; margin: 5px 0;'>
        Powered by FastAPI • YOLOv8 • Streamlit • SQLite
    </p>
    <p style='color: #999; font-size: 11px;'>
        Real-Time IoT-based Traffic Navigation for Smart Cities
    </p>
</div>
""", unsafe_allow_html=True)