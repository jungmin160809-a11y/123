import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go
from ta.momentum import RSIIndicator
from datetime import datetime, timedelta

# 페이지 설정
st.set_page_config(page_title="코스피 종목 추천 & 분석", layout="wide")

st.title("📈 KOSPI 종목 추천 & 주가 분석 대시보드")
st.markdown("시가총액 상위 주요 종목의 기술적 지표를 분석하여 추천 종목을 제안합니다.")

# 코스피 주요 종목 딕셔너리 (종목코드.KS 형식)
KOSPI_STOCKS = {
    "삼성전자": "005930.KS",
    "SK하이닉스": "000660.KS",
    "LGenergy": "373220.KS",
    "삼성바이오로직스": "207940.KS",
    "현대차": "005380.KS",
    "기아": "000270.KS",
    "셀트리온": "068270.KS",
    "POSCO홀딩스": "005490.KS",
    "네이버(NAVER)": "035420.KS",
    "카카오": "035720.KS"
}

# 데이터 수집 및 지표 계산 함수
@st.cache_data(ttl=3600)  # 1시간 동안 캐싱하여 속도 향상
def get_stock_data():
    recommend_list = []
    all_data = {}
    
    # 최근 1년 데이터 가져오기
    end_date = datetime.now()
    start_date = end_date - timedelta(days=365)
    
    for name, ticker in KOSPI_STOCKS.items():
        try:
            df = yf.download(ticker, start=start_date, end=end_date, progress=False)
            if df.empty:
                continue
                
            # RSI 지표 계산 (기간: 14일)
            rsi_series = RSIIndicator(close=df['Close'].squeeze(), window=14).rsi()
            df['RSI'] = rsi_series
            
            latest_price = int(df['Close'].iloc[-1])
            latest_rsi = round(df['RSI'].iloc[-1], 2)
            prev_price = int(df['Close'].iloc[-2])
            change_percent = round(((latest_price - prev_price) / prev_price) * 100, 2)
            
            all_data[name] = df
            
            # 간단한 추천 로직 (예: RSI가 40 이하로 과매도 구간이거나, 40~60 사이 안정적 상승세)
            if 30 <= latest_rsi <= 55:
                status = "🟢 매수 적기 (안정권/과매도 탈출)"
            elif latest_rsi > 70:
                status = "🚨 과열 (매수 유의)"
            elif latest_rsi < 30:
                status = "📉 과매도 (분할매수 추천)"
            else:
                status = "🟡 관망/보유"
                
            recommend_list.append({
                "종목명": name,
                "현재가": f"{latest_price:,}원",
                "전일대비": f"{change_percent}%",
                "RSI(14)": latest_rsi,
                "투자 의견": status
            })
        except Exception as e:
            pass
            
    return pd.DataFrame(recommend_list), all_data

# 데이터 로딩
with st.spinner('코스피 데이터를 불러오는 중입니다...'):
    recommend_df, stock_signals = get_stock_data()

# ----------------- 화면 레이아웃 구성 -----------------

## 1. 종목 추천 요약 테이블
st.subheader("📋 주요 종목 투자 의견 요약")
st.dataframe(recommend_df, use_container_width=True, hide_index=True)

st.write("""
> **💡 추천 로직 설명:** > * **RSI(상대강도지수)**를 기준으로 30 이하는 과매도(저평가), 70 이상은 과열로 판단합니다. 
> * RSI가 **30~55 사이**에 위치하여 바닥을 다지고 올라오는 종목을 우량 추천 주로 분류합니다.
""")

st.markdown("---")

## 2. 개별 종목 상세 분석 (차트)
st.subheader("🔍 종목별 상세 주가 차트")

# 유저가 조회할 종목 선택
selected_stock = st.selectbox("분석할 종목을 선택하세요:", list(KOSPI_STOCKS.keys()))

if selected_stock in stock_signals:
    df_selected = stock_signals[selected_stock]
    
    # 캔들스틱 차트 생성
    fig = go.Figure()
    
    # 주가 캔들스틱
    fig.add_trace(go.Candlestick(
        x=df_selected.index,
        open=df_selected['Open'].squeeze(),
        high=df_selected['High'].squeeze(),
        low=df_selected['Low'].squeeze(),
        close=df_selected['Close'].squeeze(),
        name="주가"
    ))
    
    fig.update_layout(
        title=f"{selected_stock} 최근 1년 주가 흐름",
        yaxis_title="가격 (원)",
        xaxis_title="날짜",
        xaxis_rangeslider_visible=False,
        template="plotly_dark",
        height=500
    )
    
    # 스트림릿에 차트 표시
    st.plotly_chart(fig, use_container_width=True)
    
    # 지표 수치 표시
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric(label="최근 종가", value=f"{int(df_selected['Close'].iloc[-1]):,}원")
    with col2:
        st.metric(label="RSI (14)", value=f"{round(df_selected['RSI'].iloc[-1], 2)}")
    with col3:
        st.metric(label="52주 최고가", value=f"{int(df_selected['High'].max()):,}원")
else:
    st.error("데이터를 불러오지 못했습니다. 종목 코드를 확인해주세요.")