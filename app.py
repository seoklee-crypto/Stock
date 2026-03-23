import streamlit as st
import pandas as pd
import yfinance as yf
from datetime import datetime

# --- 1. 페이지 설정 및 스타일 ---
st.set_page_config(page_title="주식 및 테마 통합 분석 시스템", layout="wide")

@st.cache_data(ttl=600)
def get_market_data_engine(tickers):
    """
    실제 시장 데이터를 수집하고 분석 지표를 계산하는 핵심 엔진입니다.
    """
    results = []
    for ticker in tickers:
        try:
            tk = yf.Ticker(ticker)
            # 데이터 수집 (최근 1개월치로 확장하여 변동성 확인)
            hist = tk.history(period="1mo")
            if hist.empty or len(hist) < 2:
                continue

            info = tk.info
            current_price = hist['Close'].iloc[-1]
            prev_close = hist['Close'].iloc[-2]
            change_pct = ((current_price - prev_close) / prev_close) * 100
            
            # 거래대금 및 거래량 지표
            volume = hist['Volume'].iloc[-1]
            avg_vol_5d = hist['Volume'].tail(5).mean()
            vol_ratio = (volume / avg_vol_5d) * 100 if avg_vol_5d > 0 else 0
            
            market_cap = info.get('marketCap', 0) / 100000000 # 억 단위
            trading_value = (current_price * volume) / 100000000 # 억 단위
            
            # 유통주식수 비율 (데이터 부재 시 60% 기본값 적용)
            float_ratio = info.get('floatShares', 0) / info.get('sharesOutstanding', 1)
            if float_ratio <= 0: float_ratio = 0.6
            
            # 수급 분석 로직 (기술적 지표 기반)
            signal = "관망"
            if vol_ratio > 200 and change_pct > 2: signal = "대금폭발"
            elif change_pct > 4: signal = "강세포착"
            elif change_pct < -4: signal = "과매도"

            results.append({
                "종목": info.get('shortName', ticker),
                "거래대금(억)": round(trading_value, 1),
                "대금상승률": f"{round(vol_ratio, 1)}%",
                "주가상승률": f"{change_pct:+.2f}%",
                "수급분석": signal,
                "최고거래량(5일내)": "Y" if volume == hist['Volume'].tail(5).max() else "N",
                "이슈키워드": "실시간 데이터 기반",
                "뉴스": f"https://www.google.com/search?q={ticker}+stock+news&tbm=nws",
                "과거뉴스링크": f"https://finance.yahoo.com/quote/{ticker}/news", # 과거 뉴스 아카이브
                "증권리포트": f"https://finance.yahoo.com/quote/{ticker}/analysis",
                "시총(억)": int(market_cap),
                "유통시총(억)": int(market_cap * float_ratio)
            })
        except Exception as e:
            continue
    return pd.DataFrame(results)

# --- 2. 사이드바 메뉴 ---
st.sidebar.title("분석 시스템 메뉴")
menu = st.sidebar.radio("화면 선택", ["1. 거래대금 및 뉴스 분석", "2. 테마별 통합 상세 분석"])

# --- [화면 1] 거래대금 및 뉴스 분석 ---
if menu == "1. 거래대금 및 뉴스 분석":
    st.header("실시간 시장 수급 및 뉴스 히스토리")
    
    # 분석 대상 실제 티커 (KOSPI 주요 종목 예시)
    main_tickers = ["005930.KS", "000660.KS", "005380.KS", "068270.KS", "035420.KS", "005490.KS", "000270.KS", "105560.KS"]
    
    with st.spinner('데이터를 분석 중입니다...'):
        df_main = get_market_data_engine(main_tickers)
    
    if not df_main.empty:
        # 요청하신 칼럼 순서: 수급분석(주가 우측), 과거뉴스링크(뉴스 우측)
        display_cols = ["종목", "거래대금(억)", "대금상승률", "주가상승률", "수급분석", "최고거래량(5일내)", "뉴스", "과거뉴스링크", "증권리포트"]
        
        st.dataframe(df_main[display_cols], use_container_width=True, hide_index=True,
                     column_config={
                         "뉴스": st.column_config.LinkColumn("최신뉴스", display_text="보기"),
                         "과거뉴스링크": st.column_config.LinkColumn("과거이력", display_text="검색"),
                         "증권리포트": st.column_config.LinkColumn("리포트", display_text="조회")
                     })
    else:
        st.warning("시장 데이터를 불러올 수 없습니다. 티커 설정을 확인해 주세요.")

# --- [화면 2] 테마별 통합 상세 분석 ---
elif menu == "2. 테마별 통합 상세 분석":
    st.header("주요 테마별 모멘텀 및 대장주 실시간 분석")
    
    theme_configs = [
        {
            "이름": "반도체 및 AI 서버",
            "모멘텀": "글로벌 AI 인프라 투자 확대 및 HBM 공급 부족 지속",
            "정보": {"형성": "2025.Q1", "지속성": "상", "수급": "외인 집중 유입", "단계": "성장기"},
            "tickers": ["000660.KS", "005930.KS", "322310.KS"]
        },
        {
            "이름": "자동차 및 모빌리티",
            "모멘텀": "하이브리드 판매 호조 및 주주환원 가이드라인 발표",
            "정보": {"형성": "2025.Q2", "지속성": "중", "수급": "기관 매집", "단계": "턴어라운드"},
            "tickers": ["005380.KS", "000270.KS", "012330.KS"]
        }
    ]

    for theme in theme_configs:
        st.subheader(f"테마: {theme['이름']}")
        # 1. 테마 정성 분석 (모멘텀 및 수급)
        info = theme["정보"]
        c1, c2, c3, c4 = st.columns(4)
        c1.text(f"형성시기: {info['형성']}")
        c2.text(f"지속성: {info['지속성']}")
        c3.text(f"자금수급: {info['수급']}")
        c4.text(f"현재단계: {info['단계']}")
        st.write(f"핵심 모멘텀: {theme['모멘텀']}")
        
        # 2. 테마 대장주 정량 분석
        df_theme = get_market_data_engine(theme['tickers'])
        if not df_theme.empty:
            theme_cols = ["종목", "시총(억)", "거래대금(억)", "유통시총(억)", "주가상승률", "수급분석"]
            st.table(df_theme[theme_cols])
        st.write("")

    st.divider()
    
    # 3. 산업 생애주기 (턴어라운드 강조)
    st.subheader("섹터별 산업 사이클 및 턴어라운드 분석")
    cycle_df = pd.DataFrame([
        {"순위": "1", "섹터": "반도체", "단계": "턴어라운드", "턴어라운드 시점": "2025.Q4", "지표": "DRAM 단가 반등"},
        {"순위": "2", "섹터": "디스플레이", "단계": "턴어라운드", "턴어라운드 시점": "2026.Q1", "지표": "IT OLED 전환"},
        {"순위": "3", "섹터": "방산", "단계": "성장기", "턴어라운드 시점": "2024.Q1", "지표": "수출 잔고 가속"}
    ])
    st.dataframe(cycle_df, use_container_width=True, hide_index=True)