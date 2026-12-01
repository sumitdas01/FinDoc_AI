import re
from decimal import Decimal, InvalidOperation
from datetime import datetime, date
from typing import Optional

def normalize_currency_decimal(value: str | int | float | Decimal | None) -> Decimal:
    """
    Normalizes diverse financial currency representations into an exact Decimal.
    Handles '₹1,20,000.00', 'INR 1,000.00', '1,200.50', '$ 500.00', etc.
    Never uses binary floating-point representation.
    """
    if value is None:
        return Decimal("0.0000")
    if isinstance(value, Decimal):
        return value
    if isinstance(value, (int, float)):
        return Decimal(str(value))

    # Strip currency symbols and whitespace
    clean_val = re.sub(r"[₹$€£\s]|INR|USD|EUR|GBP|Rs\.?", "", str(value).strip())
    # Remove thousand separators
    clean_val = clean_val.replace(",", "")
    
    # Check for empty or invalid string
    if not clean_val or clean_val == "-":
        return Decimal("0.0000")

    try:
        return Decimal(clean_val).quantize(Decimal("0.0001"))
    except InvalidOperation:
        # If there are residual characters, attempt a numeric regex match
        match = re.search(r"[-+]?\d*\.?\d+", clean_val)
        if match:
            return Decimal(match.group(0)).quantize(Decimal("0.0001"))
        return Decimal("0.0000")

def parse_financial_date(date_str: Optional[str]) -> Optional[date]:
    """
    Normalizes common financial date strings into standard Python date.
    Formats supported: YYYY-MM-DD, DD/MM/YYYY, MM/DD/YYYY, DD-MM-YYYY, Month DD, YYYY.
    """
    if not date_str:
        return None

    clean_str = date_str.strip()
    formats = [
        "%Y-%m-%d",
        "%d/%m/%Y",
        "%m/%d/%Y",
        "%d-%m-%Y",
        "%B %d, %Y",
        "%b %d, %Y",
        "%d %B %Y",
        "%d %b %Y",
    ]
    for fmt in formats:
        try:
            return datetime.strptime(clean_str, fmt).date()
        except ValueError:
            continue

    return None
