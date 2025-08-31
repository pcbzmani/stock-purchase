import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import numpy as np

# Configure the page
st.set_page_config(
    page_title="Indian Stock Portfolio Analyzer",
    page_icon="🇮🇳",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #FF6B35;
        text-align: center;
        margin-bottom: 2rem;
    }
    .portfolio-summary {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 2rem;
        border-radius: 15px;
        color: white;
        margin: 1rem 0;
    }
    .profit {
        color: #00C851;
        font-weight: bold;
    }
    .loss {
        color: #FF4444;
        font-weight: bold;
    }
    .stock-card {
        background-color: #f8f9fa;
        padding: 1rem;
        border-radius: 10px;
        border-left: 4px solid #FF6B35;
        margin: 0.5rem 0;
    }
    .metric-container {
        background-color: #ffffff;
        padding: 1.5rem;
        border-radius: 12px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        margin: 0.5rem 0;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state for storing portfolio
if 'portfolio' not in st.session_state:
    st.session_state.portfolio = []

# Cache stock data to improve performance
@st.cache_data(ttl=300)  # Cache for 5 minutes
def get_stock_data(ticker, period="1y"):
    """
    Fetch Indian stock data using yfinance
    """
    try:
        # Ensure ticker has .NS suffix for NSE stocks
        if not ticker.endswith('.NS') and not ticker.endswith('.BO'):
            ticker = ticker + '.NS'
        
        stock = yf.Ticker(ticker)
        hist = stock.history(period=period)
        info = stock.info
        return hist, info, ticker
    except Exception as e:
        st.error(f"Error fetching data for {ticker}: {str(e)}")
        return None, None, ticker

@st.cache_data(ttl=300)
def calculate_returns(ticker, periods):
    """
    Calculate returns for different time periods
    """
    returns_data = {}
    
    # Ensure ticker has .NS suffix
    if not ticker.endswith('.NS') and not ticker.endswith('.BO'):
        ticker = ticker + '.NS'
    
    stock = yf.Ticker(ticker)
    
    for period_name, period_code in periods.items():
        try:
            if period_name == "YTD":
                start_date = datetime(datetime.now().year, 1, 1)
                hist = stock.history(start=start_date)
            else:
                hist = stock.history(period=period_code)
            
            if len(hist) > 0:
                start_price = hist['Close'].iloc[0]
                end_price = hist['Close'].iloc[-1]
                total_return = ((end_price - start_price) / start_price) * 100
                returns_data[period_name] = {
                    'Start Price': start_price,
                    'End Price': end_price,
                    'Return (%)': total_return
                }
        except:
            returns_data[period_name] = {
                'Start Price': 'N/A',
                'End Price': 'N/A',
                'Return (%)': 'N/A'
            }
    
    return returns_data

def format_currency(value):
    """Format currency values in Indian Rupees"""
    return f"₹{value:,.2f}"

def format_percentage(value):
    """Format percentage values"""
    return f"{value:.2f}%"

def add_stock_to_portfolio(ticker, avg_price, quantity):
    """Add stock to portfolio"""
    # Ensure ticker has .NS suffix
    if not ticker.endswith('.NS') and not ticker.endswith('.BO'):
        ticker = ticker + '.NS'
    
    # Check if stock already exists
    for i, stock in enumerate(st.session_state.portfolio):
        if stock['ticker'] == ticker:
            # Update existing stock
            st.session_state.portfolio[i] = {
                'ticker': ticker,
                'avg_price': avg_price,
                'quantity': quantity,
                'added_date': datetime.now().strftime("%Y-%m-%d %H:%M")
            }
            return f"Updated {ticker} in portfolio"
    
    # Add new stock
    st.session_state.portfolio.append({
        'ticker': ticker,
        'avg_price': avg_price,
        'quantity': quantity,
        'added_date': datetime.now().strftime("%Y-%m-%d %H:%M")
    })
    return f"Added {ticker} to portfolio"

def remove_stock_from_portfolio(ticker):
    """Remove stock from portfolio"""
    st.session_state.portfolio = [stock for stock in st.session_state.portfolio if stock['ticker'] != ticker]

def get_portfolio_summary():
    """Calculate overall portfolio summary"""
    if not st.session_state.portfolio:
        return None
    
    total_invested = 0
    total_current_value = 0
    portfolio_data = []
    
    for stock in st.session_state.portfolio:
        ticker = stock['ticker']
        avg_price = stock['avg_price']
        quantity = stock['quantity']
        
        # Get current price
        hist, info, _ = get_stock_data(ticker, "1d")
        if hist is not None and not hist.empty:
            current_price = hist['Close'].iloc[-1]
            invested = avg_price * quantity
            current_value = current_price * quantity
            profit_loss = current_value - invested
            profit_loss_pct = (profit_loss / invested) * 100 if invested > 0 else 0
            
            total_invested += invested
            total_current_value += current_value
            
            portfolio_data.append({
                'Ticker': ticker.replace('.NS', ''),
                'Quantity': quantity,
                'Avg Price': avg_price,
                'Current Price': current_price,
                'Invested': invested,
                'Current Value': current_value,
                'P&L': profit_loss,
                'P&L %': profit_loss_pct
            })
    
    total_profit_loss = total_current_value - total_invested
    total_profit_loss_pct = (total_profit_loss / total_invested) * 100 if total_invested > 0 else 0
    
    return {
        'total_invested': total_invested,
        'total_current_value': total_current_value,
        'total_profit_loss': total_profit_loss,
        'total_profit_loss_pct': total_profit_loss_pct,
        'stocks': portfolio_data
    }

# Main app
def main():
    st.markdown('<h1 class="main-header">🇮🇳 Indian Stock Portfolio Analyzer</h1>', unsafe_allow_html=True)
    
    # Create main navigation
    page = st.sidebar.selectbox(
        "📋 Navigate",
        ["🏠 Portfolio Overview", "📈 Stock Performance"],
        index=0
    )
    
    if page == "🏠 Portfolio Overview":
        portfolio_page()
    else:
        performance_page()

def portfolio_page():
    """Portfolio Overview Page"""
    st.header("🏠 Portfolio Overview")
    
    # Add stock section in sidebar
    with st.sidebar:
        st.markdown("---")
        st.subheader("➕ Add Stock to Portfolio")
        
        # Popular Indian stocks for quick selection
        popular_stocks = {
            "RELIANCE": "Reliance Industries",
            "TCS": "Tata Consultancy Services", 
            "HDFCBANK": "HDFC Bank",
            "INFY": "Infosys",
            "HINDUNILVR": "Hindustan Unilever",
            "ICICIBANK": "ICICI Bank",
            "SBIN": "State Bank of India",
            "ITC": "ITC Limited",
            "BHARTIARTL": "Bharti Airtel",
            "KOTAKBANK": "Kotak Mahindra Bank"
        }
        
        # Stock selection
        selected_stock = st.selectbox(
            "Select Popular Stock",
            options=list(popular_stocks.keys()),
            format_func=lambda x: f"{x} - {popular_stocks[x]}"
        )
        
        # Or enter custom ticker
        custom_ticker = st.text_input(
            "Or Enter Stock Ticker",
            placeholder="e.g., WIPRO, ADANIPORTS",
            help="Enter NSE stock symbol without .NS suffix"
        )
        
        # Use custom ticker if provided, otherwise use selected
        ticker_to_add = custom_ticker.upper() if custom_ticker else selected_stock
        
        # Stock details
        avg_price = st.number_input(
            "Average Buy Price (₹)",
            min_value=0.01,
            value=100.00,
            step=0.01,
            help="Your average purchase price per share"
        )
        
        quantity = st.number_input(
            "Number of Shares",
            min_value=1,
            value=10,
            step=1,
            help="Total shares owned"
        )
        
        # Add stock button
        if st.button("➕ Add/Update Stock", type="primary"):
            if ticker_to_add:
                message = add_stock_to_portfolio(ticker_to_add, avg_price, quantity)
                st.success(message)
                st.rerun()
    
    # Portfolio Summary Section
    portfolio_summary = get_portfolio_summary()
    
    if portfolio_summary:
        # Overall portfolio metrics
        st.markdown(
            f"""
            <div class="portfolio-summary">
                <h2>💼 Portfolio Summary</h2>
                <div style="display: flex; justify-content: space-around; flex-wrap: wrap;">
                    <div style="text-align: center; margin: 1rem;">
                        <h3>Total Invested</h3>
                        <h2>{format_currency(portfolio_summary['total_invested'])}</h2>
                    </div>
                    <div style="text-align: center; margin: 1rem;">
                        <h3>Current Value</h3>
                        <h2>{format_currency(portfolio_summary['total_current_value'])}</h2>
                    </div>
                    <div style="text-align: center; margin: 1rem;">
                        <h3>Total P&L</h3>
                        <h2 class="{'profit' if portfolio_summary['total_profit_loss'] >= 0 else 'loss'}">
                            {format_currency(portfolio_summary['total_profit_loss'])}
                        </h2>
                        <p style="font-size: 1.2rem;">({format_percentage(portfolio_summary['total_profit_loss_pct'])})</p>
                    </div>
                </div>
            </div>
            """, 
            unsafe_allow_html=True
        )
        
        # Individual stock details
        st.subheader("📊 Individual Stock Performance")
        
        if portfolio_summary['stocks']:
            df = pd.DataFrame(portfolio_summary['stocks'])
            
            # Format the dataframe for better display
            formatted_df = df.copy()
            formatted_df['Avg Price'] = formatted_df['Avg Price'].apply(lambda x: f"₹{x:.2f}")
            formatted_df['Current Price'] = formatted_df['Current Price'].apply(lambda x: f"₹{x:.2f}")
            formatted_df['Invested'] = formatted_df['Invested'].apply(lambda x: f"₹{x:,.2f}")
            formatted_df['Current Value'] = formatted_df['Current Value'].apply(lambda x: f"₹{x:,.2f}")
            formatted_df['P&L'] = formatted_df['P&L'].apply(lambda x: f"₹{x:,.2f}")
            formatted_df['P&L %'] = formatted_df['P&L %'].apply(lambda x: f"{x:.2f}%")
            
            st.dataframe(formatted_df, use_container_width=True, hide_index=True)
            
            # Portfolio allocation pie chart
            col1, col2 = st.columns(2)
            
            with col1:
                st.subheader("💹 Portfolio Allocation")
                fig_pie = px.pie(
                    df, 
                    values='Current Value', 
                    names='Ticker',
                    title="Portfolio Distribution by Current Value"
                )
                st.plotly_chart(fig_pie, use_container_width=True)
            
            with col2:
                st.subheader("📈 Profit/Loss by Stock")
                # Color code based on profit/loss
                colors = ['green' if x >= 0 else 'red' for x in df['P&L']]
                fig_bar = px.bar(
                    df,
                    x='Ticker',
                    y='P&L',
                    title="Profit/Loss by Stock (₹)",
                    color='P&L',
                    color_continuous_scale=['red', 'green']
                )
                st.plotly_chart(fig_bar, use_container_width=True)
        
        # Manage stocks section
        st.subheader("🗂️ Manage Portfolio")
        
        if st.session_state.portfolio:
            for stock in st.session_state.portfolio:
                col1, col2, col3, col4, col5 = st.columns([2, 1, 1, 1, 1])
                
                with col1:
                    st.write(f"**{stock['ticker'].replace('.NS', '')}**")
                with col2:
                    st.write(f"₹{stock['avg_price']:.2f}")
                with col3:
                    st.write(f"{stock['quantity']} shares")
                with col4:
                    st.write(stock['added_date'])
                with col5:
                    if st.button(f"🗑️ Remove", key=f"remove_{stock['ticker']}"):
                        remove_stock_from_portfolio(stock['ticker'])
                        st.rerun()
    
    else:
        # Empty portfolio state
        st.info("📝 Your portfolio is empty. Add some stocks using the sidebar to get started!")
        
        # Show some sample Indian stocks
        st.subheader("🏆 Popular Indian Stocks")
        sample_data = {
            "Stock": ["RELIANCE", "TCS", "HDFCBANK", "INFY", "HINDUNILVR"],
            "Company": ["Reliance Industries", "Tata Consultancy Services", "HDFC Bank", "Infosys", "Hindustan Unilever"],
            "Sector": ["Oil & Gas", "IT Services", "Banking", "IT Services", "FMCG"]
        }
        st.dataframe(pd.DataFrame(sample_data), use_container_width=True, hide_index=True)

def performance_page():
    """Stock Performance Analysis Page"""
    st.header("📈 Stock Performance Analysis")
    
    if not st.session_state.portfolio:
        st.warning("⚠️ No stocks in portfolio. Please add stocks in the Portfolio Overview page first.")
        return
    
    # Select stock for detailed analysis
    stock_options = [stock['ticker'].replace('.NS', '') for stock in st.session_state.portfolio]
    
    selected_stock = st.selectbox(
        "Select Stock for Detailed Analysis",
        options=stock_options,
        help="Choose a stock from your portfolio for detailed performance analysis"
    )
    
    if selected_stock:
        # Find the full ticker with .NS suffix
        full_ticker = next((stock['ticker'] for stock in st.session_state.portfolio 
                           if stock['ticker'].replace('.NS', '') == selected_stock), None)
        
        if full_ticker:
            # Create tabs for different analyses
            tab1, tab2, tab3, tab4 = st.tabs(["📊 Stock Info", "📉 Historical Returns", "📈 Price Charts", "📋 Technical Analysis"])
            
            with tab1:
                st.subheader(f"Stock Information - {selected_stock}")
                
                # Get stock info
                hist, info, _ = get_stock_data(full_ticker, "1d")
                
                if info and hist is not None:
                    current_price = hist['Close'].iloc[-1] if not hist.empty else 0
                    
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        st.markdown("**📋 Company Details**")
                        company_name = info.get('longName', 'N/A')
                        sector = info.get('sector', 'N/A')
                        industry = info.get('industry', 'N/A')
                        market_cap = info.get('marketCap', 'N/A')
                        
                        if market_cap != 'N/A' and market_cap:
                            market_cap_cr = market_cap / 1e7  # Convert to crores
                            market_cap_formatted = f"₹{market_cap_cr:,.0f} Cr"
                        else:
                            market_cap_formatted = 'N/A'
                        
                        st.write(f"• **Company:** {company_name}")
                        st.write(f"• **Sector:** {sector}")
                        st.write(f"• **Industry:** {industry}")
                        st.write(f"• **Market Cap:** {market_cap_formatted}")
                    
                    with col2:
                        st.markdown("**💹 Trading Information**")
                        day_high = info.get('dayHigh', current_price)
                        day_low = info.get('dayLow', current_price)
                        volume = info.get('volume', 'N/A')
                        pe_ratio = info.get('trailingPE', 'N/A')
                        
                        st.write(f"• **Current Price:** ₹{current_price:.2f}")
                        st.write(f"• **Day High:** ₹{day_high:.2f}")
                        st.write(f"• **Day Low:** ₹{day_low:.2f}")
                        st.write(f"• **Volume:** {volume:,}" if volume != 'N/A' else "• **Volume:** N/A")
                        st.write(f"• **P/E Ratio:** {pe_ratio:.2f}" if pe_ratio != 'N/A' else "• **P/E Ratio:** N/A")
                        
                        # Your position info
                        stock_data = next((stock for stock in st.session_state.portfolio 
                                         if stock['ticker'] == full_ticker), None)
                        if stock_data:
                            profit_loss = (current_price - stock_data['avg_price']) * stock_data['quantity']
                            profit_loss_pct = ((current_price - stock_data['avg_price']) / stock_data['avg_price']) * 100
                            
                            st.markdown("**🎯 Your Position**")
                            st.write(f"• **Your Avg Price:** ₹{stock_data['avg_price']:.2f}")
                            st.write(f"• **Shares Owned:** {stock_data['quantity']}")
                            st.write(f"• **Current Value:** ₹{(current_price * stock_data['quantity']):,.2f}")
                            
                            profit_class = "profit" if profit_loss >= 0 else "loss"
                            st.markdown(f"• **Your P&L:** <span class='{profit_class}'>₹{profit_loss:,.2f} ({profit_loss_pct:.2f}%)</span>", 
                                      unsafe_allow_html=True)
            
            with tab2:
                st.subheader(f"Historical Returns - {selected_stock}")
                
                periods = {
                    "YTD": "ytd",
                    "1 Year": "1y", 
                    "2 Years": "2y",
                    "3 Years": "3y",
                    "5 Years": "5y"
                }
                
                with st.spinner("Calculating historical returns..."):
                    returns_data = calculate_returns(full_ticker, periods)
                
                if returns_data:
                    returns_df = pd.DataFrame(returns_data).T
                    
                    if not returns_df.empty:
                        st.dataframe(returns_df.style.format({
                            'Start Price': '₹{:.2f}',
                            'End Price': '₹{:.2f}',
                            'Return (%)': '{:.2f}%'
                        }), use_container_width=True)
                        
                        # Returns visualization
                        valid_returns = {k: v['Return (%)'] for k, v in returns_data.items() 
                                       if isinstance(v['Return (%)'], (int, float))}
                        
                        if valid_returns:
                            fig_returns = px.bar(
                                x=list(valid_returns.keys()),
                                y=list(valid_returns.values()),
                                title=f"{selected_stock} - Historical Returns Comparison",
                                labels={'x': 'Time Period', 'y': 'Return (%)'},
                                color=list(valid_returns.values()),
                                color_continuous_scale='RdYlGn'
                            )
                            fig_returns.update_layout(height=400)
                            st.plotly_chart(fig_returns, use_container_width=True)
            
            with tab3:
                st.subheader(f"Price Charts - {selected_stock}")
                
                period_options = {
                    "1 Month": "1mo",
                    "3 Months": "3mo",
                    "6 Months": "6mo", 
                    "1 Year": "1y",
                    "2 Years": "2y",
                    "5 Years": "5y"
                }
                
                selected_period = st.selectbox(
                    "Select time period:",
                    options=list(period_options.keys()),
                    index=3
                )
                
                chart_data, _, _ = get_stock_data(full_ticker, period_options[selected_period])
                
                if chart_data is not None and not chart_data.empty:
                    # Candlestick chart
                    fig = go.Figure(data=go.Candlestick(
                        x=chart_data.index,
                        open=chart_data['Open'],
                        high=chart_data['High'],
                        low=chart_data['Low'],
                        close=chart_data['Close'],
                        name=selected_stock
                    ))
                    
                    # Add your buy price line
                    stock_data = next((stock for stock in st.session_state.portfolio 
                                     if stock['ticker'] == full_ticker), None)
                    if stock_data:
                        fig.add_hline(
                            y=stock_data['avg_price'],
                            line_dash="dash",
                            line_color="red", 
                            annotation_text=f"Your Buy Price: ₹{stock_data['avg_price']:.2f}"
                        )
                    
                    fig.update_layout(
                        title=f"{selected_stock} Stock Price - {selected_period}",
                        yaxis_title="Price (₹)",
                        xaxis_title="Date",
                        height=500
                    )
                    
                    st.plotly_chart(fig, use_container_width=True)
                    
                    # Volume chart
                    fig_volume = px.bar(
                        x=chart_data.index,
                        y=chart_data['Volume'],
                        title=f"{selected_stock} Trading Volume - {selected_period}"
                    )
                    fig_volume.update_layout(height=300)
                    st.plotly_chart(fig_volume, use_container_width=True)
            
            with tab4:
                st.subheader(f"Technical Analysis - {selected_stock}")
                
                # Get 1-year data for technical analysis
                tech_data, _, _ = get_stock_data(full_ticker, "1y")
                
                if tech_data is not None and not tech_data.empty:
                    # Calculate moving averages
                    tech_data['MA_20'] = tech_data['Close'].rolling(window=20).mean()
                    tech_data['MA_50'] = tech_data['Close'].rolling(window=50).mean()
                    tech_data['MA_200'] = tech_data['Close'].rolling(window=200).mean()
                    
                    # Create technical chart
                    fig_tech = go.Figure()
                    
                    # Add price line
                    fig_tech.add_trace(go.Scatter(
                        x=tech_data.index,
                        y=tech_data['Close'],
                        name='Close Price',
                        line=dict(color='blue')
                    ))
                    
                    # Add moving averages
                    fig_tech.add_trace(go.Scatter(
                        x=tech_data.index,
                        y=tech_data['MA_20'],
                        name='20-Day MA',
                        line=dict(color='orange')
                    ))
                    
                    fig_tech.add_trace(go.Scatter(
                        x=tech_data.index,
                        y=tech_data['MA_50'],
                        name='50-Day MA',
                        line=dict(color='green')
                    ))
                    
                    fig_tech.add_trace(go.Scatter(
                        x=tech_data.index,
                        y=tech_data['MA_200'],
                        name='200-Day MA',
                        line=dict(color='red')
                    ))
                    
                    fig_tech.update_layout(
                        title=f"{selected_stock} - Technical Analysis with Moving Averages",
                        yaxis_title="Price (₹)",
                        xaxis_title="Date",
                        height=500
                    )
                    
                    st.plotly_chart(fig_tech, use_container_width=True)
                    
                    # Technical indicators summary
                    current_price = tech_data['Close'].iloc[-1]
                    ma_20_current = tech_data['MA_20'].iloc[-1]
                    ma_50_current = tech_data['MA_50'].iloc[-1] 
                    ma_200_current = tech_data['MA_200'].iloc[-1]
                    
                    col1, col2, col3, col4 = st.columns(4)
                    
                    with col1:
                        st.metric("Current Price", f"₹{current_price:.2f}")
                    
                    with col2:
                        st.metric("20-Day MA", f"₹{ma_20_current:.2f}")
                    
                    with col3:
                        st.metric("50-Day MA", f"₹{ma_50_current:.2f}")
                    
                    with col4:
                        st.metric("200-Day MA", f"₹{ma_200_current:.2f}")
                    
                    # Simple trend analysis
                    st.subheader("📊 Trend Analysis")
                    
                    trend_signals = []
                    if current_price > ma_20_current:
                        trend_signals.append("🟢 Price above 20-day MA (Short-term Bullish)")
                    else:
                        trend_signals.append("🔴 Price below 20-day MA (Short-term Bearish)")
                    
                    if current_price > ma_50_current:
                        trend_signals.append("🟢 Price above 50-day MA (Medium-term Bullish)")
                    else:
                        trend_signals.append("🔴 Price below 50-day MA (Medium-term Bearish)")
                    
                    if current_price > ma_200_current:
                        trend_signals.append("🟢 Price above 200-day MA (Long-term Bullish)")
                    else:
                        trend_signals.append("🔴 Price below 200-day MA (Long-term Bearish)")
                    
                    for signal in trend_signals:
                        st.write(signal)

# Footer
st.markdown("---")
st.markdown(
    """
    <div style='text-align: center; color: gray; margin-top: 2rem;'>
        <p>🇮🇳 Indian Stock Portfolio Analyzer • Data powered by Yahoo Finance</p>
        <p><small>Disclaimer: This tool is for educational purposes only. Not financial advice.</small></p>
    </div>
    """, 
    unsafe_allow_html=True
)

if __name__ == "__main__":
    main()
