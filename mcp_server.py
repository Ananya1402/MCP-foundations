from mcp.server.fastmcp import FastMCP 
import yfinance as yf #yahoo finance

mcp = FastMCP("stock server")

@mcp.tool()
def get_stock_price(symbol: str = None, ticker: str = None) -> tuple:
    """
    Retrieve the current stock price of the given ticker symbol.

    Parameters:
        symbol / ticker: stock ticker symbol (eg. 'MSFT', 'AAPL')
    Returns:
        (price, message) tuple where price is numeric or None and message is a human-readable string
    """
    try:
        # accept either 'symbol' or 'ticker' from the caller (some callers/LLMs return 'ticker')
        symbol = symbol or ticker
        if not symbol:
            return "No ticker symbol provided."

        ticker = yf.Ticker(symbol)
        data = ticker.history(period='1d')  # get today's data (may be empty if market is closed)
        if not data.empty:
            price = data['Close'].iloc[-1]   # using latest closing price
            return f"The current stock price of {symbol} is ${price}"
        else:
            info = ticker.info
            price = info.get('regularMarketPrice')
            if price is not None:
                return f"The current stock price of {symbol} is ${price}"
            else:
                return f"Could not retrieve price for {symbol}. Market may be closed."

    except Exception as e:
        return f"Could not retrieve stock price. {e}"

@mcp.tool()
def compare_stocks(symbol1: str = None,  symbol2: str = None)->str:
    """
    Compare the current stock prices of 2 ticker symbols.
    Parameters:
        symbol1: 1st stock ticker symbol
        symbol2: 2nd stocl ticker symbol
    Returns:
        Comparison of the 2 stock prices
    """
    try:
        symbol1 = symbol1
        symbol2 = symbol2
        ticker1 = yf.Ticker(symbol1)
        ticker2 = yf.Ticker(symbol2)

        data1 = ticker1.history(period='1d')
        if data1.empty:
            info1 = ticker1.info
            price1 = info1.get('regularMarketPrice')
        else:
            price1 = data1['Close'].iloc[-1]
        
        data2 = ticker2.history(period='1d')
        if data2.empty:
            info2 = ticker2.info
            price2 = info2.get('regularMarketPrice')
        else:
            price2 = data2['Close'].iloc[-1]

        if price1 is None or price2 is None:
            return f"Could not retrieve price for one or more symbols"
        if price1<price2:
            return f"{symbol1} (${price1}) has lower price than {symbol2} (${price2})"
        if price2<price1:
            return f"{symbol2} (${price2}) has lower price than {symbol1} (${price1})"
        return f"Both stocks are equally priced"
    except Exception as e:
        return f"Error comparing stocks - {e}"
    
if __name__ == '__main__':
    mcp.run()