import streamlit as st
import json
import subprocess
import time
import os
import sys
from datetime import datetime
import yfinance as yf

# =====================================================================
# 1. CORE QUANT & SENTIMENT DISAGREEMENT ENGINE
# =====================================================================
class NSECloudClient:
    def __init__(self):
        self.base_url = "https://www.nseindia.com"
        self.announcement_base_url = f"{self.base_url}/api/corporate-announcements"
        self.user_agent = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        self.curl_cmd = "curl.exe" if sys.platform == "win32" else "curl"
        self.cookie_file = os.path.join(os.getcwd(), "nse_cookies.txt")

        # Granular Categorized Keyword Matrix
        self.catalysts = {
            "Growth & Expansion": ["acquisition", "expansion", "growth", "orders", "won", "capacity", "joint venture", "jv"],
            "Capital Allocation": ["dividend", "bonus", "buyback", "split", "dividend declared"],
            "Financial Performance": ["profit", "earnings", "revenue", "outperformed", "ebitda", "beats"],
            "Operational Risk": ["loss", "resignation", "fine", "penalty", "dispute", "investigation", "strike", "audit", "show cause"]
        }

    def establish_session(self) -> bool:
        try:
            if os.path.exists(self.cookie_file):
                try: os.remove(self.cookie_file)
                except OSError: pass
            
            subprocess.run([
                self.curl_cmd, "-s", "-c", self.cookie_file,
                "-H", f"User-Agent: {self.user_agent}",
                "-H", "Accept: text/html,application/xhtml+xml",
                "-H", "Accept-Language: en-US,en;q=0.9",
                "--compressed", self.base_url
            ], check=True, capture_output=True)
            
            time.sleep(1.0)
            
            subprocess.run([
                self.curl_cmd, "-s", "-b", self.cookie_file, "-c", self.cookie_file,
                "-H", f"User-Agent: {self.user_agent}",
                "-H", "Accept: */*",
                "--compressed", f"{self.base_url}/api/marketStatus"
            ], check=True, capture_output=True)
            return True
        except Exception:
            return False

    def generate_detailed_insights(self, payload: dict, announcements: list, ticker: str) -> dict:
        """
        Advanced Evaluation Suite: Computes numeric trend variances, 
        volatility bands, and maps semantic text vectors.
        """
        hist_df = payload["raw_history"]
        current_price = payload["ltp"]
        prev_close = payload["prev_close"]
        day_high = payload["day_high"]
        day_low = payload["day_low"]
        
        score = 0
        technical_logs = []
        sentiment_logs = []
        metrics_block = {}

        # -------------------------------------------------------------
        # METRIC LAYER 1: TREND DIVERGENCE ANALYSIS
        # -------------------------------------------------------------
        if not hist_df.empty and len(hist_df) >= 3:
            rolling_mean = float(hist_df['Close'].rolling(window=3).mean().iloc[-1])
            divergence = ((current_price - rolling_mean) / rolling_mean) * 100
            metrics_block["trend_divergence"] = f"{divergence:+.2f}%"
            
            if divergence > 0:
                score += 1
                technical_logs.append(f"Bullish Divergence: Asset is trading **{abs(divergence):.2f}% above** its 3-period moving average, indicating micro-momentum support.")
            else:
                score -= 1
                technical_logs.append(f"Bearish Compression: Asset has drifted **{abs(divergence):.2f}% below** its 3-period moving average, signaling short-term distribution.")
        else:
            metrics_block["trend_divergence"] = "Insufficient Data Window"

        # -------------------------------------------------------------
        # METRIC LAYER 2: VOLATILITY SPREAD CALCULATIONS
        # -------------------------------------------------------------
        if day_low > 0:
            intraday_spread = ((day_high - day_low) / day_low) * 100
            metrics_block["volatility_spread"] = f"{intraday_spread:.2f}%"
            
            if intraday_spread > 3.0:
                technical_logs.append(f"High Volatility Alert: High/Low variance is wide (**{intraday_spread:.2f}%**). Heavy institutional order matching or retail speculation detected.")
            else:
                technical_logs.append(f"Low Volatility Compression: Tight consolidation range (**{intraday_spread:.2f}%**). A breakout move typically follows these periods.")
        else:
            metrics_block["volatility_spread"] = "0.00%"

        # Intraday Gap Velocity Calculation
        gap_velocity = ((current_price - prev_close) / prev_close) * 100
        metrics_block["gap_velocity"] = f"{gap_velocity:+.2f}%"
        
        if gap_velocity > 1.5:
            score += 1.5
            technical_logs.append(f"Velocity Spike: Positive price momentum has cleared the **+1.50% dynamic barrier**.")
        elif gap_velocity < -1.5:
            score -= 1.5
            technical_logs.append(f"Velocity Drop: Price contraction has broken down past the **-1.50% liquidation floor**.")

        # -------------------------------------------------------------
        # METRIC LAYER 3: CATEGORIZED SENTIMENT PARSING
        # -------------------------------------------------------------
        ticker_announcements = [a for a in announcements if str(a.get("ticker")).upper() == ticker.upper()]
        metrics_block["matched_filings_count"] = len(ticker_announcements)
        
        category_hits = {"Bullish": 0, "Bearish": 0}
        
        for item in ticker_announcements:
            text_pool = (item.get("text_summary", "") + " " + item.get("category", "")).lower()
            
            for cat_name, keywords in self.catalysts.items():
                for word in keywords:
                    if word in text_pool:
                        if cat_name in ["Growth & Expansion", "Capital Allocation", "Financial Performance"]:
                            score += 1.2
                            category_hits["Bullish"] += 1
                            sentiment_logs.append(f"Found **[{cat_name}]** catalyst: Filing references key narrative identifier: `{word.upper()}`.")
                        else:
                            score -= 1.5
                            category_hits["Bearish"] += 1
                            sentiment_logs.append(f"Found **[{cat_name}]** alert flags: Filing references corporate risk factor: `{word.upper()}`.")

        metrics_block["sentiment_ratio"] = f"Bullish: {category_hits['Bullish']} | Bearish: {category_hits['Bearish']}"

        # -------------------------------------------------------------
        # METRIC LAYER 4: STRUCTURAL SIGNAL ARBITRAGE
        # -------------------------------------------------------------
        if score >= 2.0:
            signal = "BUY"
            color_theme = "green"
            executive_summary = "Technical trend breakout paired with positive news disclosures indicates a high-probability continuation window."
        elif score <= -2.0:
            signal = "SELL"
            color_theme = "red"
            executive_summary = "Distribution indicators combined with potential regulatory or fundamental headwind flags suggest a defensive capital preservation posture."
        else:
            signal = "HOLD"
            color_theme = "blue"
            executive_summary = "The asset is currently consolidating sideways. Technical metrics and fundamental news flow are offsetting each other in an equilibrium state."

        return {
            "signal": signal,
            "theme": color_theme,
            "summary": executive_summary,
            "score": round(score, 2),
            "technical_insights": technical_logs,
            "sentiment_insights": sentiment_logs,
            "metrics_table": metrics_block
        }

    def fetch_live_price(self, symbol: str, period: str = "5d") -> dict:
        symbol = symbol.upper().strip()
        yf_symbol = f"{symbol}.NS"
        try:
            ticker = yf.Ticker(yf_symbol)
            hist = ticker.history(period=period) 
            
            if hist.empty:
                return {"status": "FAILED", "error_code": f"Timeframe window '{period}' or symbol invalid."}
                
            current_price = float(hist['Close'].iloc[-1])
            prev_close = float(hist['Close'].iloc[-2]) if len(hist) > 1 else current_price
            percent_change = ((current_price - prev_close) / prev_close) * 100
            
            return {
                "status": "SUCCESS",
                "payload": {
                    "ticker": symbol,
                    "ltp": round(current_price, 2),
                    "percent_change": f"{percent_change:.2f}%",
                    "prev_close": prev_close,
                    "day_high": round(float(hist['High'].iloc[-1]), 2),
                    "day_low": round(float(hist['Low'].iloc[-1]), 2),
                    "volume": int(hist['Volume'].iloc[-1]),
                    "raw_history": hist 
                }
            }
        except Exception as e:
            return {"status": "ERROR", "message": str(e)}

    def fetch_latest_announcements(self) -> dict:
        today_str = datetime.now().strftime("%d-%m-%Y")
        query_url = f"{self.announcement_base_url}?index=equities&from_date={today_str}&to_date={today_str}"
        try:
            cmd = [self.curl_cmd, "-s", "-b", self.cookie_file, "-H", f"User-Agent: {self.user_agent}", "-H", "Accept: */*", "--compressed", query_url]
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            if not result.stdout.strip(): return {"status": "SUCCESS", "payload": []}
            raw_list = json.loads(result.stdout)
            
            processed_documents = []
            for item in raw_list:
                processed_documents.append({
                    "ticker": item.get("symbol", "UNKNOWN"),
                    "company": item.get("companyName", "UNKNOWN"),
                    "category": item.get("subject", "General Disclosure"),
                    "text_summary": item.get("desc", ""),
                    "timestamp": item.get("an_dt", "")
                })
            return {"status": "SUCCESS", "payload": processed_documents}
        except Exception:
            return {"status": "FAILED", "payload": []}


# =====================================================================
# 2. ADVANCED INTERACTIVE UI PRESENTATION LAYER
# =====================================================================
st.set_page_config(page_title="Alpha Matrix: Core Quant Pro", layout="wide")

st.title("📊 Alpha Matrix Advanced Analytics Terminal")
st.caption("Quantitative Multi-Horizon Metrics & Unstructured Corporate Text Processing Suite")
st.markdown("---")

# Session State Persistence
if "market_client" not in st.session_state:
    client_instance = NSECloudClient()
    with st.spinner("Locking secure cross-platform infrastructure tunnels..."):
        if client_instance.establish_session():
            st.session_state.market_client = client_instance
            st.rerun()
        else:
            st.error("Security authorization rejected by exchange perimeter firewall.")
            st.stop()

client = st.session_state.market_client

# Sidebar Control Settings
st.sidebar.header("🕹️ Control Dashboard")
ticker_input = st.sidebar.text_input("Enter Ticker Token Symbol:", value="TMPV").upper().strip()

time_frame_map = {
    "1 Day": "1d",
    "5 Days": "5d",
    "1 Month": "1mo",
    "3 Months": "3mo",
    "1 Year": "1y",
    "5 Years": "5y"
}
selected_time_label = st.sidebar.selectbox("Analysis Chart Horizon:", options=list(time_frame_map.keys()), index=1)
period_argument = time_frame_map[selected_time_label]

execute_update = st.sidebar.button("Flush Cache & Synchronize Streams", use_container_width=True)

# Central Global Cached Announcements Layer
if "cached_announcements" not in st.session_state or execute_update:
    with st.spinner("Streaming active exchange regulatory packages..."):
        news_data = client.fetch_latest_announcements()
        st.session_state.cached_announcements = news_data.get("payload", [])

announcements_pool = st.session_state.cached_announcements

# Master Split Layout
col1, col2 = st.columns([1.4, 1.6], gap="large")

with col1:
    st.subheader("🎯 Intelligence & Diagnostic Report")
    
    if ticker_input:
        with st.spinner(f"Running deep-feature compilation for {ticker_input}..."):
            price_data = client.fetch_live_price(ticker_input, period=period_argument)
            
            if price_data["status"] == "SUCCESS":
                payload = price_data["payload"]
                
                # Execute Deep Feature Signal Extractor
                insights = client.generate_detailed_insights(payload, announcements_pool, ticker_input)
                
                # Highlighted Dynamic Executive Banner Output
                if insights["theme"] == "green":
                    st.success(f"### 🟩 POSITION RECOMMENDATION: **{insights['signal']}**")
                elif insights["theme"] == "red":
                    st.error(f"### 🟥 POSITION RECOMMENDATION: **{insights['signal']}**")
                else:
                    st.warning(f"### 🟨 POSITION RECOMMENDATION: **{insights['signal']}**")
                
                # Print Executive Summary Paragraph
                st.write(f"**Executive Synthesis:** {insights['summary']}")
                
                # Sub-system Data Breakdown Matrix Tabs
                tab_tech, tab_sent, tab_matrix = st.tabs([
                    "📈 Technical Insights", 
                    "📰 Sentiment Breakdown", 
                    "📊 Calculated Metrics Table"
                ])
                
                with tab_tech:
                    st.markdown("##### Technical Vectors & Momentum Traces")
                    for log in insights["technical_insights"]:
                        st.markdown(f"* {log}")
                        
                with tab_sent:
                    st.markdown("##### Categorized Event Disclosures Analysis")
                    if insights["sentiment_insights"]:
                        for log in insights["sentiment_insights"]:
                            st.markdown(f"* {log}")
                    else:
                        st.info("No text filing keyword matches identified for this specific asset ticker token today.")
                        
                with tab_matrix:
                    st.markdown("##### Internal Real-time Computed Parameters")
                    st.table(insights["metrics_table"])
                
                # Raw Performance Visual Metrics Card
                st.markdown("---")
                st.subheader("📈 Core Pricing Vectors")
                st.metric(label="Last Traded Value", value=f"₹{payload['ltp']}", delta=payload['percent_change'])
                
                m_col1, m_col2 = st.columns(2)
                m_col1.metric("Day High Barrier", f"₹{payload['day_high']}")
                m_col2.metric("Day Low Floor", f"₹{payload['day_low']}")
                
                # Multi-Horizon Trend Chart Output
                st.markdown(f"**Trajectory Visualization ({selected_time_label} View)**")
                if "raw_history" in payload and not payload["raw_history"].empty:
                    chart_data = payload["raw_history"][["Close"]]
                    st.line_chart(chart_data, y_label="Price (INR)")
                    
            else:
                st.error(f"Failed to compile asset parameters: {price_data.get('error_code')}")

with col2:
    st.subheader("📜 Live Regulatory Document Feed")
    st.markdown("Unstructured corporate announcements ingested directly from exchange networks today:")
    
    if announcements_pool:
        for idx, doc in enumerate(announcements_pool[:8]):
            is_match = str(doc['ticker']).upper() == ticker_input.upper()
            border_label = "🟢 Target Match Catalyst Identified" if is_match else "⚪ Market Stream Log"
            
            with st.expander(f"{border_label} | {doc['ticker']} - {doc['category']}"):
                st.markdown(f"**Entity Global Registration:** `{doc['company']}`")
                st.markdown("**Summary Narrative Payload:**")
                st.info(doc['text_summary'])
                st.caption(f"Logged Pipeline Microsecond Timestamp: {doc['timestamp']}")
    else:
        st.info("No unstructured filing text streamed from exchange routers today.")