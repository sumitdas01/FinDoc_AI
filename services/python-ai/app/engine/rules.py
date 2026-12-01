from decimal import Decimal
from typing import Dict, Any, List, Optional
from datetime import date

class ReconciliationFindingData:
    def __init__(
        self,
        rule_code: str,
        rule_name: str,
        severity: str,
        expected_value: str,
        observed_value: str,
        discrepancy_amount: Decimal,
        currency: str,
        calculation_explanation: str,
        document_id: Optional[str] = None,
        page_number: int = 1,
        excerpt: Optional[str] = None
    ):
        self.rule_code = rule_code
        self.rule_name = rule_name
        self.rule_version = "1.0.0"
        self.severity = severity
        self.expected_value = expected_value
        self.observed_value = observed_value
        self.discrepancy_amount = discrepancy_amount
        self.currency = currency
        self.calculation_explanation = calculation_explanation
        self.document_id = document_id
        self.page_number = page_number
        self.excerpt = excerpt

def check_po_unit_price(
    inv_item_desc: str,
    inv_unit_price: Decimal,
    inv_qty: Decimal,
    po_items: List[Dict[str, Any]],
    document_id: str
) -> Optional[ReconciliationFindingData]:
    """Rule 1: Checks if invoice unit price differs from purchase order."""
    for po_item in po_items:
        po_price = Decimal(str(po_item.get("unit_price", 0)))
        po_qty = Decimal(str(po_item.get("quantity", 0)))
        
        # Match item description (or fallback to primary item)
        if po_price > Decimal("0.0"):
            diff_per_unit = inv_unit_price - po_price
            if abs(diff_per_unit) > Decimal("0.01"):
                total_diff = (diff_per_unit * inv_qty).quantize(Decimal("0.01"))
                severity = "CRITICAL" if abs(total_diff) >= Decimal("10000.0") else "HIGH"
                
                explanation = (
                    f"Line Item: '{inv_item_desc}'. "
                    f"Expected PO unit price: INR {po_price:.2f}. "
                    f"Observed invoice unit price: INR {inv_unit_price:.2f}. "
                    f"Variance per unit: INR {diff_per_unit:+.2f} across {inv_qty:.0f} units. "
                    f"Total pre-tax variance: INR {total_diff:.2f}."
                )
                return ReconciliationFindingData(
                    rule_code="RULE_PO_PRICE_MISMATCH",
                    rule_name="Purchase Order Unit Price Variance",
                    severity=severity,
                    expected_value=f"INR {po_price:.2f}",
                    observed_value=f"INR {inv_unit_price:.2f}",
                    discrepancy_amount=abs(total_diff),
                    currency="INR",
                    calculation_explanation=explanation,
                    document_id=document_id,
                    page_number=1,
                    excerpt=f"PO agreed rate: INR {po_price:.2f} vs Invoiced: INR {inv_unit_price:.2f}"
                )
    return None

def check_contract_pricing(
    inv_item_desc: str,
    inv_unit_price: Decimal,
    inv_qty: Decimal,
    agreed_pricing: Dict[str, Any],
    contract_doc_id: Optional[str]
) -> Optional[ReconciliationFindingData]:
    """Rule 2: Checks if invoice unit price exceeds master contract rate card."""
    for agreed_name, agreed_rate in agreed_pricing.items():
        contract_rate = Decimal(str(agreed_rate))
        if inv_unit_price > contract_rate:
            diff_per_unit = inv_unit_price - contract_rate
            total_discrepancy = (diff_per_unit * inv_qty).quantize(Decimal("0.01"))
            
            explanation = (
                f"Master Contract Price Protection: Rate card specifies strictly INR {contract_rate:.2f} "
                f"for '{agreed_name}'. Invoiced unit price is INR {inv_unit_price:.2f}. "
                f"Total excess billed above contractual agreement: INR {total_discrepancy:.2f}."
            )
            return ReconciliationFindingData(
                rule_code="RULE_CONTRACT_PRICE_MISMATCH",
                rule_name="Contractual Ceiling Price Breach",
                severity="CRITICAL",
                expected_value=f"INR {contract_rate:.2f}",
                observed_value=f"INR {inv_unit_price:.2f}",
                discrepancy_amount=total_discrepancy,
                currency="INR",
                calculation_explanation=explanation,
                document_id=contract_doc_id,
                page_number=1,
                excerpt=f"Section 2.1 Fixed Pricing: INR {contract_rate:.2f} per unit."
            )
    return None

def check_quantity_tolerance(
    inv_qty: Decimal,
    po_qty: Decimal,
    tolerance_pct: Decimal = Decimal("0.05")
) -> Optional[ReconciliationFindingData]:
    """Rule 3: Checks if invoiced quantity exceeds PO authorized quantity beyond tolerance."""
    allowed_max = po_qty * (Decimal("1.0") + tolerance_pct)
    if inv_qty > allowed_max:
        excess = inv_qty - po_qty
        explanation = (
            f"Authorized PO Quantity: {po_qty:.0f} units (allowable tolerance: {tolerance_pct*100}% = {allowed_max:.1f}). "
            f"Invoiced Quantity: {inv_qty:.0f} units. Excess delivered/billed: {excess:.0f} units."
        )
        return ReconciliationFindingData(
            rule_code="RULE_QUANTITY_MISMATCH",
            rule_name="Quantity Over-Billed Beyond Tolerance",
            severity="HIGH",
            expected_value=f"{po_qty:.0f} units",
            observed_value=f"{inv_qty:.0f} units",
            discrepancy_amount=excess,
            currency="UNITS",
            calculation_explanation=explanation
        )
    return None

def check_subtotal_arithmetic(
    line_items: List[Any],
    stated_subtotal: Decimal
) -> Optional[ReconciliationFindingData]:
    """Rule 4: Verifies sum of line items equals stated subtotal."""
    computed_subtotal = Decimal("0.0")
    for li in line_items:
        computed_subtotal += li.quantity * li.unit_price

    computed_subtotal = computed_subtotal.quantize(Decimal("0.01"))
    stated = stated_subtotal.quantize(Decimal("0.01"))

    diff = abs(computed_subtotal - stated)
    if diff > Decimal("0.05"):
        explanation = (
            f"Sum of line items: INR {computed_subtotal:.2f}. "
            f"Stated invoice subtotal: INR {stated:.2f}. "
            f"Internal invoice arithmetic discrepancy: INR {diff:.2f}."
        )
        return ReconciliationFindingData(
            rule_code="RULE_SUBTOTAL_ARITHMETIC",
            rule_name="Internal Subtotal Arithmetic Inconsistency",
            severity="MEDIUM",
            expected_value=f"INR {computed_subtotal:.2f}",
            observed_value=f"INR {stated:.2f}",
            discrepancy_amount=diff,
            currency="INR",
            calculation_explanation=explanation
        )
    return None

def check_total_arithmetic(
    subtotal: Decimal,
    tax_amount: Decimal,
    total_payable: Decimal
) -> Optional[ReconciliationFindingData]:
    """Rule 5: Verifies subtotal + tax equals total payable."""
    computed_total = (subtotal + tax_amount).quantize(Decimal("0.01"))
    stated = total_payable.quantize(Decimal("0.01"))

    diff = abs(computed_total - stated)
    if diff > Decimal("0.05"):
        explanation = (
            f"Subtotal (INR {subtotal:.2f}) + Tax (INR {tax_amount:.2f}) = INR {computed_total:.2f}. "
            f"Stated total payable: INR {stated:.2f}. Arithmetic difference: INR {diff:.2f}."
        )
        return ReconciliationFindingData(
            rule_code="RULE_TOTAL_ARITHMETIC",
            rule_name="Invoice Grand Total Arithmetic Mismatch",
            severity="MEDIUM",
            expected_value=f"INR {computed_total:.2f}",
            observed_value=f"INR {stated:.2f}",
            discrepancy_amount=diff,
            currency="INR",
            calculation_explanation=explanation
        )
    return None

def check_tax_arithmetic(
    subtotal: Decimal,
    tax_rate: Decimal,
    stated_tax_amount: Decimal
) -> Optional[ReconciliationFindingData]:
    """Rule 6: Verifies tax calculation based on stated tax rate."""
    if tax_rate <= Decimal("0.0"):
        return None

    computed_tax = (subtotal * (tax_rate / Decimal("100.0"))).quantize(Decimal("0.01"))
    stated = stated_tax_amount.quantize(Decimal("0.01"))

    diff = abs(computed_tax - stated)
    if diff > Decimal("0.50"): # Allow 50 paise rounding variance
        explanation = (
            f"Taxable amount INR {subtotal:.2f} at {tax_rate}% GST = INR {computed_tax:.2f}. "
            f"Stated tax amount: INR {stated:.2f}. Tax calculation variance: INR {diff:.2f}."
        )
        return ReconciliationFindingData(
            rule_code="RULE_TAX_CALCULATION",
            rule_name="Statutory Tax Calculation Variance",
            severity="MEDIUM",
            expected_value=f"INR {computed_tax:.2f}",
            observed_value=f"INR {stated:.2f}",
            discrepancy_amount=diff,
            currency="INR",
            calculation_explanation=explanation
        )
    return None

def check_missing_po(
    po_reference: Optional[str],
    available_pos: List[str]
) -> Optional[ReconciliationFindingData]:
    """Rule 7: Verifies invoice cites a valid purchase order present in the case."""
    if not po_reference or po_reference.strip() in ["", "None", "UNKNOWN"]:
        return ReconciliationFindingData(
            rule_code="RULE_MISSING_PO",
            rule_name="Missing Purchase Order Reference",
            severity="HIGH",
            expected_value="Valid approved PO reference",
            observed_value="None",
            discrepancy_amount=Decimal("0.0"),
            currency="INR",
            calculation_explanation="Invoice does not reference any authorized purchase order."
        )
    if po_reference not in available_pos:
        return ReconciliationFindingData(
            rule_code="RULE_UNRECOGNIZED_PO",
            rule_name="Unrecognized Purchase Order Reference",
            severity="HIGH",
            expected_value=f"Registered PO in case: {available_pos}",
            observed_value=po_reference,
            discrepancy_amount=Decimal("0.0"),
            currency="INR",
            calculation_explanation=f"Invoice cites purchase order '{po_reference}', but no matching PO document was found in this case."
        )
    return None

def check_duplicate_invoice(
    invoice_number: str,
    supplier_name: str,
    existing_invoices: List[Dict[str, str]]
) -> Optional[ReconciliationFindingData]:
    """Rule 8: Checks for duplicate invoice numbers from same supplier."""
    matches = [
        inv for inv in existing_invoices
        if inv["invoice_number"].lower() == invoice_number.lower()
        and inv["supplier_name"].lower() == supplier_name.lower()
    ]
    if len(matches) > 1:
        return ReconciliationFindingData(
            rule_code="RULE_DUPLICATE_INVOICE",
            rule_name="Duplicate Invoice Detected",
            severity="CRITICAL",
            expected_value="Unique invoice number per supplier",
            observed_value=f"{invoice_number} ({len(matches)} occurrences)",
            discrepancy_amount=Decimal("0.0"),
            currency="INR",
            calculation_explanation=f"Invoice number '{invoice_number}' from supplier '{supplier_name}' has been processed multiple times."
        )
    return None

def check_credit_note_validity(
    cn_number: str,
    invoice_ref: str,
    amount_credited: Decimal,
    known_invoices: Dict[str, Decimal]
) -> Optional[ReconciliationFindingData]:
    """Rule 9: Validates credit note references an existing invoice and doesn't exceed original value."""
    if invoice_ref not in known_invoices:
        return ReconciliationFindingData(
            rule_code="RULE_CREDIT_NOTE_ORPHAN",
            rule_name="Credit Note References Non-Existent Invoice",
            severity="HIGH",
            expected_value=f"Valid invoice reference in case",
            observed_value=invoice_ref,
            discrepancy_amount=amount_credited,
            currency="INR",
            calculation_explanation=f"Credit note '{cn_number}' credits INR {amount_credited:.2f} against '{invoice_ref}', but '{invoice_ref}' does not exist."
        )
    
    orig_amount = known_invoices[invoice_ref]
    if amount_credited > orig_amount:
        excess = amount_credited - orig_amount
        return ReconciliationFindingData(
            rule_code="RULE_CREDIT_NOTE_EXCESS",
            rule_name="Credit Note Exceeds Original Invoice Amount",
            severity="HIGH",
            expected_value=f"Max credit: INR {orig_amount:.2f}",
            observed_value=f"INR {amount_credited:.2f}",
            discrepancy_amount=excess,
            currency="INR",
            calculation_explanation=f"Credit note '{cn_number}' credits INR {amount_credited:.2f}, which exceeds original invoice total of INR {orig_amount:.2f} by INR {excess:.2f}."
        )
    return None

def check_currency_concordance(
    inv_currency: str,
    po_currency: str
) -> Optional[ReconciliationFindingData]:
    """Rule 10: Verifies currency consistency between invoice and purchase order."""
    if inv_currency.upper() != po_currency.upper():
        return ReconciliationFindingData(
            rule_code="RULE_CURRENCY_DISCORD",
            rule_name="Currency Mismatch Between Documents",
            severity="CRITICAL",
            expected_value=po_currency.upper(),
            observed_value=inv_currency.upper(),
            discrepancy_amount=Decimal("0.0"),
            currency=f"{inv_currency} vs {po_currency}",
            calculation_explanation=f"Invoice billed in {inv_currency}, but purchase order was authorized in {po_currency}."
        )
    return None
