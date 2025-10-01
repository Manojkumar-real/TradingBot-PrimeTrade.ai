import streamlit as st
from binance.client import Client
from binance.exceptions import BinanceAPIException, BinanceRequestException
import logging
from datetime import datetime
from typing import Optional, Dict, Any
import pandas as pd
from decimal import Decimal, ROUND_DOWN
import time

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(f'trading_bot_{datetime.now().strftime("%Y%m%d")}.log'),
    ]
)

logger = logging.getLogger(__name__)


class BasicBot:
    """
    A comprehensive trading bot for Binance Futures Testnet
    Supports multiple order types: Market, Limit, Stop-Limit
    """
    
    def __init__(self, api_key: str, api_secret: str, testnet: bool = True):
        """Initialize the trading bot"""
        try:
            self.client = Client(api_key, api_secret, testnet=testnet)
            if testnet:
                self.client.API_URL = 'https://testnet.binancefuture.com'
            
            logger.info(f"Bot initialized in {'TESTNET' if testnet else 'LIVE'} mode")
            self._test_connection()
        except Exception as e:
            logger.error(f"Failed to initialize bot: {e}")
            raise
    
    def _test_connection(self):
        """Test API connection"""
        try:
            account = self.client.futures_account()
            logger.info("Connection successful!")
            logger.info(f"Account Balance: {account['totalWalletBalance']} USDT")
        except Exception as e:
            logger.error(f"Connection test failed: {e}")
            raise
    
    def get_symbol_info(self, symbol: str) -> Dict[str, Any]:
        """Get trading rules for a symbol"""
        try:
            exchange_info = self.client.futures_exchange_info()
            for s in exchange_info['symbols']:
                if s['symbol'] == symbol:
                    logger.info(f"Symbol info retrieved for {symbol}")
                    return s
            raise ValueError(f"Symbol {symbol} not found")
        except Exception as e:
            logger.error(f"Error getting symbol info: {e}")
            raise
    
    def _format_quantity(self, symbol: str, quantity: float) -> str:
        """Format quantity according to symbol's precision"""
        symbol_info = self.get_symbol_info(symbol)
        for f in symbol_info['filters']:
            if f['filterType'] == 'LOT_SIZE':
                step_size = Decimal(f['stepSize'])
                quantity_dec = Decimal(str(quantity))
                formatted = quantity_dec.quantize(
                    Decimal(f['stepSize']), 
                    rounding=ROUND_DOWN
                )
                return str(formatted)
        return str(quantity)
    
    def get_current_price(self, symbol: str) -> float:
        """Get current market price for a symbol"""
        try:
            ticker = self.client.futures_symbol_ticker(symbol=symbol)
            return float(ticker['price'])
        except Exception as e:
            logger.error(f"Error getting current price: {e}")
            raise
    
    def place_market_order(
        self, 
        symbol: str, 
        side: str, 
        quantity: float
    ) -> Dict[str, Any]:
        """Place a market order"""
        try:
            side = side.upper()
            if side not in ['BUY', 'SELL']:
                raise ValueError("Side must be 'BUY' or 'SELL'")
            
            quantity = self._format_quantity(symbol, quantity)
            
            logger.info(f"Placing MARKET {side} order: {symbol} - Qty: {quantity}")
            
            order = self.client.futures_create_order(
                symbol=symbol,
                side=side,
                type='MARKET',
                quantity=quantity
            )
            
            logger.info(f"Market order executed successfully: {order['orderId']}")
            return order
            
        except BinanceAPIException as e:
            logger.error(f"Binance API Error: {e.status_code} - {e.message}")
            raise
        except Exception as e:
            logger.error(f"Error placing market order: {e}")
            raise
    
    def place_limit_order(
        self, 
        symbol: str, 
        side: str, 
        quantity: float, 
        price: float,
        time_in_force: str = 'GTC'
    ) -> Dict[str, Any]:
        """Place a limit order"""
        try:
            side = side.upper()
            if side not in ['BUY', 'SELL']:
                raise ValueError("Side must be 'BUY' or 'SELL'")
            
            quantity = self._format_quantity(symbol, quantity)
            
            logger.info(f"Placing LIMIT {side} order: {symbol} - Qty: {quantity} @ {price}")
            
            order = self.client.futures_create_order(
                symbol=symbol,
                side=side,
                type='LIMIT',
                quantity=quantity,
                price=str(price),
                timeInForce=time_in_force
            )
            
            logger.info(f"Limit order placed successfully: {order['orderId']}")
            return order
            
        except BinanceAPIException as e:
            logger.error(f"Binance API Error: {e.status_code} - {e.message}")
            raise
        except Exception as e:
            logger.error(f"Error placing limit order: {e}")
            raise
    
    def place_stop_limit_order(
        self,
        symbol: str,
        side: str,
        quantity: float,
        price: float,
        stop_price: float,
        time_in_force: str = 'GTC'
    ) -> Dict[str, Any]:
        """Place a stop-limit order"""
        try:
            side = side.upper()
            if side not in ['BUY', 'SELL']:
                raise ValueError("Side must be 'BUY' or 'SELL'")
            
            quantity = self._format_quantity(symbol, quantity)
            
            logger.info(f"Placing STOP-LIMIT {side} order: {symbol}")
            
            order = self.client.futures_create_order(
                symbol=symbol,
                side=side,
                type='STOP',
                quantity=quantity,
                price=str(price),
                stopPrice=str(stop_price),
                timeInForce=time_in_force
            )
            
            logger.info(f"Stop-limit order placed: {order['orderId']}")
            return order
            
        except BinanceAPIException as e:
            logger.error(f"Binance API Error: {e.status_code} - {e.message}")
            raise
        except Exception as e:
            logger.error(f"Error placing stop-limit order: {e}")
            raise
    
    def cancel_order(self, symbol: str, order_id: int) -> Dict[str, Any]:
        """Cancel an open order"""
        try:
            logger.info(f"Cancelling order {order_id} for {symbol}")
            result = self.client.futures_cancel_order(
                symbol=symbol,
                orderId=order_id
            )
            logger.info(f"Order {order_id} cancelled successfully")
            return result
        except Exception as e:
            logger.error(f"Error cancelling order: {e}")
            raise
    
    def get_open_orders(self, symbol: Optional[str] = None) -> list:
        """Get all open orders"""
        try:
            if symbol:
                orders = self.client.futures_get_open_orders(symbol=symbol)
            else:
                orders = self.client.futures_get_open_orders()
            
            logger.info(f"Retrieved {len(orders)} open orders")
            return orders
        except Exception as e:
            logger.error(f"Error getting open orders: {e}")
            raise
    
    def get_account_balance(self) -> Dict[str, Any]:
        """Get account balance information"""
        try:
            account = self.client.futures_account()
            balance_info = {
                'total_wallet_balance': float(account['totalWalletBalance']),
                'total_unrealized_profit': float(account['totalUnrealizedProfit']),
                'available_balance': float(account['availableBalance'])
            }
            logger.info(f"Account balance: {balance_info['total_wallet_balance']} USDT")
            return balance_info
        except Exception as e:
            logger.error(f"Error getting account balance: {e}")
            raise
    
    def get_position_info(self, symbol: Optional[str] = None) -> list:
        """Get current position information"""
        try:
            positions = self.client.futures_position_information(symbol=symbol)
            active_positions = [p for p in positions if float(p['positionAmt']) != 0]
            logger.info(f"Active positions: {len(active_positions)}")
            return active_positions
        except Exception as e:
            logger.error(f"Error getting position info: {e}")
            raise
    
    def get_recent_trades(self, symbol: str, limit: int = 10) -> list:
        """Get recent trades for a symbol"""
        try:
            trades = self.client.futures_account_trades(symbol=symbol, limit=limit)
            return trades
        except Exception as e:
            logger.error(f"Error getting recent trades: {e}")
            raise


# Streamlit UI
def main():
    st.set_page_config(
        page_title="Binance Futures Trading Bot",
        page_icon="🤖",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    st.title("🤖 Binance Futures Trading Bot")
    st.markdown("### Testnet Trading Interface")
    
    # Initialize session state
    if 'bot' not in st.session_state:
        st.session_state.bot = None
    if 'connected' not in st.session_state:
        st.session_state.connected = False
    
    # Sidebar for API credentials
    with st.sidebar:
        st.header("⚙️ Configuration")
        
        api_key = st.text_input("API Key", type="password", key="api_key")
        api_secret = st.text_input("API Secret", type="password", key="api_secret")
        
        if st.button("🔌 Connect", use_container_width=True):
            if api_key and api_secret:
                try:
                    with st.spinner("Connecting to Binance Testnet..."):
                        st.session_state.bot = BasicBot(api_key, api_secret, testnet=True)
                        st.session_state.connected = True
                    st.success("✅ Connected successfully!")
                    st.rerun()
                except Exception as e:
                    st.error(f"❌ Connection failed: {str(e)}")
            else:
                st.warning("⚠️ Please enter both API key and secret")
        
        if st.session_state.connected:
            st.success("🟢 Connected to Testnet")
            if st.button("🔴 Disconnect", use_container_width=True):
                st.session_state.bot = None
                st.session_state.connected = False
                st.rerun()
        else:
            st.info("🔴 Not Connected")
        
        st.divider()
        st.caption("⚠️ This is a TESTNET bot. No real funds are at risk.")
    
    # Main content
    if not st.session_state.connected:
        st.info("👈 Please enter your API credentials in the sidebar to get started")
        
        with st.expander("📚 How to Get Started"):
            st.markdown("""
            **Step 1:** Register at [Binance Futures Testnet](https://testnet.binancefuture.com)
            
            **Step 2:** Generate API credentials from your account
            
            **Step 3:** Enter your credentials in the sidebar
            
            **Step 4:** Start trading with testnet funds!
            
            **Note:** All trades are simulated. No real money involved.
            """)
        return
    
    bot = st.session_state.bot
    
    # Display account info
    try:
        col1, col2, col3 = st.columns(3)
        balance = bot.get_account_balance()
        
        with col1:
            st.metric(
                "💰 Total Balance",
                f"${balance['total_wallet_balance']:,.2f}",
                delta=f"${balance['total_unrealized_profit']:,.2f}"
            )
        
        with col2:
            st.metric(
                "💵 Available Balance",
                f"${balance['available_balance']:,.2f}"
            )
        
        with col3:
            positions = bot.get_position_info()
            st.metric("📊 Active Positions", len(positions))
    
    except Exception as e:
        st.error(f"Error loading account info: {str(e)}")
    
    st.divider()
    
    # Create tabs for different functions
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📈 Place Order", 
        "📋 Open Orders", 
        "💼 Positions", 
        "📜 Order History",
        "📊 Market Data"
    ])
    
    # Tab 1: Place Order
    with tab1:
        st.subheader("Place New Order")
        
        col1, col2 = st.columns(2)
        
        with col1:
            order_type = st.selectbox(
                "Order Type",
                ["Market", "Limit", "Stop-Limit"],
                key="order_type"
            )
        
        with col2:
            side = st.selectbox(
                "Side",
                ["BUY", "SELL"],
                key="side"
            )
        
        symbol = st.text_input(
            "Symbol",
            value="BTCUSDT",
            key="symbol",
            help="Trading pair (e.g., BTCUSDT, ETHUSDT)"
        ).upper()
        
        # Show current price
        if symbol:
            try:
                current_price = bot.get_current_price(symbol)
                st.info(f"💹 Current Price: ${current_price:,.2f}")
            except:
                pass
        
        quantity = st.number_input(
            "Quantity",
            min_value=0.001,
            value=0.01,
            step=0.001,
            format="%.4f",
            key="quantity"
        )
        
        if order_type == "Limit":
            price = st.number_input(
                "Limit Price",
                min_value=0.01,
                value=current_price if symbol else 50000.0,
                step=0.01,
                key="limit_price"
            )
        
        elif order_type == "Stop-Limit":
            col1, col2 = st.columns(2)
            with col1:
                stop_price = st.number_input(
                    "Stop Price",
                    min_value=0.01,
                    value=current_price * 0.95 if symbol else 48000.0,
                    step=0.01,
                    key="stop_price"
                )
            with col2:
                limit_price = st.number_input(
                    "Limit Price",
                    min_value=0.01,
                    value=current_price * 0.94 if symbol else 47500.0,
                    step=0.01,
                    key="limit_price_stop"
                )
        
        if st.button("🚀 Place Order", type="primary", use_container_width=True):
            try:
                with st.spinner("Placing order..."):
                    if order_type == "Market":
                        order = bot.place_market_order(symbol, side, quantity)
                    elif order_type == "Limit":
                        order = bot.place_limit_order(symbol, side, quantity, price)
                    elif order_type == "Stop-Limit":
                        order = bot.place_stop_limit_order(
                            symbol, side, quantity, limit_price, stop_price
                        )
                
                st.success(f"✅ Order placed successfully!")
                st.json(order)
                
            except Exception as e:
                st.error(f"❌ Error: {str(e)}")
    
    # Tab 2: Open Orders
    with tab2:
        st.subheader("Open Orders")
        
        col1, col2 = st.columns([3, 1])
        with col1:
            filter_symbol = st.text_input(
                "Filter by Symbol (optional)",
                key="filter_symbol"
            ).upper() or None
        
        with col2:
            if st.button("🔄 Refresh", use_container_width=True):
                st.rerun()
        
        try:
            orders = bot.get_open_orders(filter_symbol)
            
            if orders:
                orders_df = pd.DataFrame(orders)
                display_cols = ['orderId', 'symbol', 'side', 'type', 'origQty', 'price', 'stopPrice', 'status', 'time']
                available_cols = [col for col in display_cols if col in orders_df.columns]
                
                st.dataframe(
                    orders_df[available_cols],
                    use_container_width=True,
                    hide_index=True
                )
                
                # Cancel order section
                st.divider()
                col1, col2, col3 = st.columns([2, 2, 1])
                with col1:
                    cancel_symbol = st.text_input("Symbol", key="cancel_symbol")
                with col2:
                    cancel_order_id = st.number_input(
                        "Order ID",
                        min_value=0,
                        step=1,
                        key="cancel_order_id"
                    )
                with col3:
                    if st.button("❌ Cancel", use_container_width=True):
                        try:
                            bot.cancel_order(cancel_symbol.upper(), int(cancel_order_id))
                            st.success("Order cancelled!")
                            time.sleep(1)
                            st.rerun()
                        except Exception as e:
                            st.error(f"Error: {str(e)}")
            else:
                st.info("No open orders")
        
        except Exception as e:
            st.error(f"Error loading orders: {str(e)}")
    
    # Tab 3: Positions
    with tab3:
        st.subheader("Active Positions")
        
        if st.button("🔄 Refresh Positions", use_container_width=True):
            st.rerun()
        
        try:
            positions = bot.get_position_info()
            
            if positions:
                for pos in positions:
                    with st.container():
                        col1, col2, col3, col4 = st.columns(4)
                        
                        with col1:
                            st.metric("Symbol", pos['symbol'])
                        with col2:
                            position_amt = float(pos['positionAmt'])
                            st.metric(
                                "Position",
                                f"{position_amt:,.4f}",
                                delta="LONG" if position_amt > 0 else "SHORT"
                            )
                        with col3:
                            st.metric("Entry Price", f"${float(pos['entryPrice']):,.2f}")
                        with col4:
                            pnl = float(pos['unRealizedProfit'])
                            st.metric(
                                "Unrealized PnL",
                                f"${pnl:,.2f}",
                                delta=f"{pnl:,.2f}"
                            )
                        
                        st.caption(f"Leverage: {pos['leverage']}x | Margin Type: {pos['marginType']}")
                        st.divider()
            else:
                st.info("No active positions")
        
        except Exception as e:
            st.error(f"Error loading positions: {str(e)}")
    
    # Tab 4: Order History
    with tab4:
        st.subheader("Recent Trades")
        
        history_symbol = st.text_input(
            "Symbol",
            value="BTCUSDT",
            key="history_symbol"
        ).upper()
        
        limit = st.slider("Number of trades", 5, 50, 10)
        
        if st.button("📜 Load History", use_container_width=True):
            try:
                trades = bot.get_recent_trades(history_symbol, limit)
                
                if trades:
                    trades_df = pd.DataFrame(trades)
                    trades_df['time'] = pd.to_datetime(trades_df['time'], unit='ms')
                    
                    display_cols = ['time', 'symbol', 'side', 'price', 'qty', 'realizedPnl', 'commission']
                    available_cols = [col for col in display_cols if col in trades_df.columns]
                    
                    st.dataframe(
                        trades_df[available_cols].sort_values('time', ascending=False),
                        use_container_width=True,
                        hide_index=True
                    )
                else:
                    st.info("No trade history found")
            
            except Exception as e:
                st.error(f"Error loading trade history: {str(e)}")
    
    # Tab 5: Market Data
    with tab5:
        st.subheader("Market Information")
        
        market_symbol = st.text_input(
            "Symbol",
            value="BTCUSDT",
            key="market_symbol"
        ).upper()
        
        if st.button("📊 Get Market Data", use_container_width=True):
            try:
                # Get current price
                price = bot.get_current_price(market_symbol)
                
                # Get symbol info
                symbol_info = bot.get_symbol_info(market_symbol)
                
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.metric("Current Price", f"${price:,.2f}")
                
                with col2:
                    st.metric("Status", symbol_info['status'])
                
                with col3:
                    st.metric("Contract Type", symbol_info.get('contractType', 'N/A'))
                
                st.divider()
                
                # Display filters
                st.write("**Trading Rules:**")
                filters_df = pd.DataFrame(symbol_info['filters'])
                st.dataframe(filters_df, use_container_width=True, hide_index=True)
            
            except Exception as e:
                st.error(f"Error loading market data: {str(e)}")


if __name__ == "__main__":
    main()
