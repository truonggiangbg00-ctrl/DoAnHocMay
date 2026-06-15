import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import os

# ==========================================
# 1. CẤU HÌNH TRANG & ĐƯỜNG DẪN TƯƠNG ĐỐI (CẬP NHẬT CHẠY CLOUD)
# ==========================================
st.set_page_config(page_title="ITS Dashboard | METR-LA", page_icon="🚦", layout="wide")

# Lấy thư mục hiện tại của file app.py và nối với thư mục Data
# Cách này giúp code chạy được trên cả máy cá nhân lẫn trên máy chủ Linux của Streamlit
current_dir = os.path.dirname(__file__)
DATA_DIR = os.path.join(current_dir, "Data")

DASHBOARD_FILE = os.path.join(DATA_DIR, 'SV12_METR_LA_dashboard_ready.csv')
SENSOR_FILE = os.path.join(DATA_DIR, 'SV12_METR_LA_selected_sensors.csv')

# ==========================================
# 2. HÀM TẢI DỮ LIỆU (CÓ CACHE ĐỂ TĂNG TỐC)
# ==========================================
@st.cache_data
def load_data():
    try:
        df = pd.read_csv(DASHBOARD_FILE)
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        
        sensors = pd.read_csv(SENSOR_FILE)
        return df, sensors
    except FileNotFoundError:
        st.error(f"❌ Không tìm thấy dữ liệu. Vui lòng kiểm tra lại đường dẫn: {DATA_DIR}")
        st.stop()

df, sensors_df = load_data()
TARGET_SENSOR = '770023'

# ==========================================
# 3. GIAO DIỆN BẢNG ĐIỀU KHIỂN (SIDEBAR)
# ==========================================
st.sidebar.image("https://cdn-icons-png.flaticon.com/512/2086/2086415.png", width=100)
st.sidebar.title("⚙️ Bảng Điều Khiển")
st.sidebar.markdown("---")

# Chọn mốc thời gian để "mô phỏng" giám sát realtime
time_options = df['timestamp'].dt.strftime('%Y-%m-%d %H:%M:%S').tolist()
selected_time_str = st.sidebar.selectbox("📍 Chọn thời điểm giám sát:", time_options, index=len(time_options)//2)
selected_time = pd.to_datetime(selected_time_str)

# Trích xuất dữ liệu tại thời điểm đã chọn
current_data = df[df['timestamp'] == selected_time].iloc[0]

# Tùy chọn hiển thị
st.sidebar.markdown("---")
show_map = st.sidebar.checkbox("🗺️ Hiển thị Bản đồ Cảm biến", value=True)
show_chart = st.sidebar.checkbox("📈 Hiển thị Biểu đồ Lịch sử", value=True)

# ==========================================
# 4. GIAO DIỆN CHÍNH (MAIN DASHBOARD)
# ==========================================
st.title("🚦 HỆ THỐNG GIÁM SÁT GIAO THÔNG THÔNG MINH (ITS)")
st.markdown(f"**Trạm mục tiêu (Target Sensor):** `{TARGET_SENSOR}` | **Cập nhật lúc:** `{selected_time_str}`")

# --- HÀNG 1: CÁC THẺ CHỈ SỐ (METRICS) ---
col1, col2, col3, col4 = st.columns(4)

# Hàm hỗ trợ định dạng màu cảnh báo
def get_alert_color(level):
    if level == 'xanh': return "🟢 Bình thường"
    elif level == 'vàng': return "🟡 Chậm"
    else: return "🔴 Tắc nghẽn"

with col1:
    st.metric(label="Tốc độ Hiện tại (mph)", value=round(current_data[TARGET_SENSOR], 1))

with col2:
    st.metric(label="Dự báo 5 Phút Tới", 
              value=round(current_data['speed_future_5min'], 1),
              delta=round(current_data['speed_future_5min'] - current_data[TARGET_SENSOR], 1))
    st.caption(get_alert_color(current_data['warning_level_5min']))

with col3:
    st.metric(label="Dự báo 15 Phút Tới", 
              value=round(current_data['speed_future_15min'], 1),
              delta=round(current_data['speed_future_15min'] - current_data[TARGET_SENSOR], 1))
    st.caption(get_alert_color(current_data['warning_level_15min']))

with col4:
    st.metric(label="Dự báo 30 Phút Tới", 
              value=round(current_data['speed_future_30min'], 1),
              delta=round(current_data['speed_future_30min'] - current_data[TARGET_SENSOR], 1))
    st.caption(get_alert_color(current_data['warning_level_30min']))

st.markdown("---")

# --- HÀNG 2: BẢN ĐỒ VÀ BIỂU ĐỒ ---
col_left, col_right = st.columns([1, 1.5])

# Vẽ Bản đồ Cảm biến
with col_left:
    if show_map:
        st.subheader("📍 Vị trí Cảm biến")
        df_map = sensors_df.copy()
        df_map['Vai trò'] = df_map['role'].apply(lambda x: "🎯 Target" if x == 'target' else "📡 Neighbor")
        df_map['Kích thước'] = df_map['role'].apply(lambda x: 15 if x == 'target' else 8)
        
        fig_map = px.scatter_mapbox(
            df_map, lat="latitude", lon="longitude", hover_name="sensor_id",
            color="Vai trò", size="Kích thước", zoom=12, height=400,
            color_discrete_map={"🎯 Target": "crimson", "📡 Neighbor": "royalblue"}
        )
        fig_map.update_layout(mapbox_style="carto-positron", margin={"r":0,"t":0,"l":0,"b":0})
        st.plotly_chart(fig_map, use_container_width=True)

# Vẽ Biểu đồ Diễn biến Tốc độ
with col_right:
    if show_chart:
        st.subheader(f"📈 Diễn biến Tốc độ Trạm {TARGET_SENSOR}")
        
        # Lọc dữ liệu 12 giờ trước thời điểm được chọn
        start_time = selected_time - pd.Timedelta(hours=12)
        history_df = df[(df['timestamp'] >= start_time) & (df['timestamp'] <= selected_time)]
        
        fig_chart = go.Figure()
        fig_chart.add_trace(go.Scatter(
            x=history_df['timestamp'], y=history_df[TARGET_SENSOR],
            mode='lines+markers', name='Tốc độ thực tế', line=dict(color='#2ecc71', width=2)
        ))
        
        # Thêm đường gióng thời điểm hiện tại
        fig_chart.add_vline(x=selected_time, line_width=2, line_dash="dash", line_color="red", annotation_text=" Hiện tại")
        
        fig_chart.update_layout(height=400, margin={"r":0,"t":0,"l":0,"b":0}, yaxis_title="Tốc độ (mph)", xaxis_title="")
        st.plotly_chart(fig_chart, use_container_width=True)