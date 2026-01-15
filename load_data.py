import csv
import os

# Just verify the CSV files exist
script_dir = os.path.dirname(os.path.abspath(__file__))
holdings_file = os.path.join(script_dir, 'holdings.csv')
trades_file = os.path.join(script_dir, 'trades.csv')

print(f"Looking for files in: {script_dir}")

if os.path.exists(holdings_file):
    with open(holdings_file, 'r') as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        print(f"✅ Loaded {len(rows)} holdings")
else:
    print(f"❌ holdings.csv not found at {holdings_file}")

if os.path.exists(trades_file):
    with open(trades_file, 'r') as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        print(f"✅ Loaded {len(rows)} trades")
else:
    print(f"❌ trades.csv not found at {trades_file}")

print("✅ CSV files verified - ready for RAG")
