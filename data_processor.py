"""
Data Processor - Converts CSV files into text chunks for RAG
"""
import csv
import os
from typing import List, Dict

def load_csv(file_path: str) -> List[Dict]:
    """Load CSV file and return list of dictionaries."""
    rows = []
    with open(file_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append(row)
    return rows

def chunk_holdings(holdings: List[Dict]) -> List[Dict]:
    """Convert holdings data into text chunks with metadata."""
    chunks = []

    for row in holdings:
        # Create a readable text representation of each holding
        text = f"""Holding Record:
- Portfolio: {row.get('PortfolioName', 'N/A')} ({row.get('ShortName', 'N/A')})
- Security: {row.get('SecName', 'N/A')} (ID: {row.get('SecurityId', 'N/A')})
- Security Type: {row.get('SecurityTypeName', 'N/A')}
- Direction: {row.get('DirectionName', 'N/A')}
- Quantity: {row.get('Qty', 'N/A')} (Start: {row.get('StartQty', 'N/A')})
- Price: {row.get('Price', 'N/A')} (Start: {row.get('StartPrice', 'N/A')})
- Market Value (Local): {row.get('MV_Local', 'N/A')}
- Market Value (Base): {row.get('MV_Base', 'N/A')}
- P&L Day-to-Date: {row.get('PL_DTD', 'N/A')}
- P&L Month-to-Date: {row.get('PL_MTD', 'N/A')}
- P&L Quarter-to-Date: {row.get('PL_QTD', 'N/A')}
- P&L Year-to-Date: {row.get('PL_YTD', 'N/A')}
- Custodian: {row.get('CustodianName', 'N/A')}
- Strategy: {row.get('StrategyRefShortName', 'N/A')}
- As of Date: {row.get('AsOfDate', 'N/A')}
- Open Date: {row.get('OpenDate', 'N/A')}
- Close Date: {row.get('CloseDate', 'N/A')}
- FX Rate: {row.get('FXRate', 'N/A')}"""

        chunks.append({
            "text": text,
            "metadata": {
                "source": "holdings",
                "portfolio": row.get('PortfolioName', ''),
                "security": row.get('SecName', ''),
                "security_type": row.get('SecurityTypeName', ''),
                "security_id": row.get('SecurityId', '')
            }
        })

    return chunks

def chunk_trades(trades: List[Dict]) -> List[Dict]:
    """Convert trades data into text chunks with metadata."""
    chunks = []

    for row in trades:
        # Create a readable text representation of each trade
        text = f"""Trade Record:
- Trade ID: {row.get('id', 'N/A')}
- Trade Type: {row.get('TradeTypeName', 'N/A')}
- Security: {row.get('Name', 'N/A')} (Ticker: {row.get('Ticker', 'N/A')})
- Security ID: {row.get('SecurityId', 'N/A')}
- Security Type: {row.get('SecurityType', 'N/A')}
- CUSIP: {row.get('CUSIP', 'N/A')}
- ISIN: {row.get('ISIN', 'N/A')}
- Portfolio: {row.get('PortfolioName', 'N/A')}
- Custodian: {row.get('CustodianName', 'N/A')}
- Counterparty: {row.get('Counterparty', 'N/A')}
- Quantity: {row.get('Quantity', 'N/A')}
- Price: {row.get('Price', 'N/A')}
- Principal: {row.get('Principal', 'N/A')}
- Interest: {row.get('Interest', 'N/A')}
- Total Cash: {row.get('TotalCash', 'N/A')}
- Allocation Quantity: {row.get('AllocationQTY', 'N/A')}
- Allocation Principal: {row.get('AllocationPrincipal', 'N/A')}
- Allocation Cash: {row.get('AllocationCash', 'N/A')}
- Allocation Fees: {row.get('AllocationFees', 'N/A')}
- Strategy: {row.get('StrategyName', 'N/A')}
- Allocation Rule: {row.get('AllocationRule', 'N/A')}
- Trade Date: {row.get('TradeDate', 'N/A')}
- Settle Date: {row.get('SettleDate', 'N/A')}"""

        chunks.append({
            "text": text,
            "metadata": {
                "source": "trades",
                "trade_id": row.get('id', ''),
                "trade_type": row.get('TradeTypeName', ''),
                "portfolio": row.get('PortfolioName', ''),
                "security": row.get('Name', ''),
                "ticker": row.get('Ticker', ''),
                "security_type": row.get('SecurityType', '')
            }
        })

    return chunks

def process_all_data(data_dir: str = None) -> List[Dict]:
    """Process all CSV files and return combined chunks."""
    if data_dir is None:
        data_dir = os.path.dirname(os.path.abspath(__file__))

    all_chunks = []

    # Process holdings
    holdings_path = os.path.join(data_dir, 'holdings.csv')
    if os.path.exists(holdings_path):
        holdings = load_csv(holdings_path)
        holdings_chunks = chunk_holdings(holdings)
        all_chunks.extend(holdings_chunks)
        print(f"Processed {len(holdings_chunks)} holdings chunks")

    # Process trades
    trades_path = os.path.join(data_dir, 'trades.csv')
    if os.path.exists(trades_path):
        trades = load_csv(trades_path)
        trades_chunks = chunk_trades(trades)
        all_chunks.extend(trades_chunks)
        print(f"Processed {len(trades_chunks)} trades chunks")

    print(f"Total chunks: {len(all_chunks)}")
    return all_chunks

if __name__ == "__main__":
    chunks = process_all_data()
    print(f"\nSample chunk:\n{chunks[0]['text'][:500]}...")
