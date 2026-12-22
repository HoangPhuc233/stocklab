"""All the choices of the experiment in one place. They were fixed before looking at any result."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
DB = ROOT / "data" / "stocklab.duckdb"
REPORTS = ROOT / "reports"
SQL = ROOT / "sql"

# The VN30 list used from February 2019, so it was public before the test starts in 2020.
# Today's VN30 would be cheating: it only has companies that did well until today.
# ROS was the 30th stock. It was delisted in 2022 and the data source has no prices for it.
TICKERS = """CII CTD CTG DHG DPM EIB FPT GAS GMD HDB HPG MBB MSN MWG NVL
PNJ REE SAB SBT SSI STB TCB VCB VHM VIC VJC VNM VPB VRE""".split()
INDEX = "VNINDEX"

START = "2015-01-01"     # first day of data
TEST_START = 2020        # first test year; the model is trained again for every year

HOLD_DAYS = 20           # change the portfolio every 20 trading days (about a month)
TOP_N = 5                # number of stocks in the portfolio
FEE = 0.0015             # broker fee for each buy and each sell
SELL_TAX = 0.001         # tax on each sell in Vietnam

FEATURES = ["ret_5", "ret_20", "ret_60", "ret_120", "vol_20", "volume_ratio", "from_high", "ma_gap", "rsi_14"]
