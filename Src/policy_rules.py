import datetime
import re


def parse_date(date_val):
    if not date_val:
        return None
    if isinstance(date_val, datetime.date):
        return date_val
    if isinstance(date_val, datetime.datetime):
        return date_val.date()
    
    # Try parsing string
    date_val = str(date_val).strip()
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%m/%d/%Y", "%d/%m/%Y", "%Y/%m/%d", "%B %d, %Y", "%d %B %Y"):
        try:
            return datetime.datetime.strptime(date_val, fmt).date()
        except ValueError:
            continue
    # Try custom extraction of year-month-day from common textual forms
    match = re.search(r"(\d{4})[-/](\d{1,2})[-/](\d{1,2})", date_val)
    if match:
        return datetime.date(int(match.group(1)), int(match.group(2)), int(match.group(3)))
    match = re.search(r"(\d{1,2})[-/](\d{1,2})[-/](\d{4})", date_val)
    if match:
        # Assume day-month-year or month-day-year based on values
        v1, v2, y = int(match.group(1)), int(match.group(2)), int(match.group(3))
        if v1 > 12:
            return datetime.date(y, v2, v1)  # DMY
        else:
            return datetime.date(y, v1, v2)  # MDY
    return None


AMENDMENT_EFFECTIVE_DATE = datetime.date(2026, 3, 1)


def resolve_rules(clauses, determination_date=None, event_date=None, claim_start=None, claim_end=None):
    """
    Resolves the active text of policy manual clauses based on dates and transitional provisions.
    Returns:
        resolved_clauses: list of dicts with 'id', 'text', and optional 'amended' / 'transitional' flags.
        notes: list of strings explaining what temporal/transitional rules were applied.
    """
    det_date = parse_date(determination_date)
    evt_date = parse_date(event_date)
    c_start = parse_date(claim_start)
    c_end = parse_date(claim_end)
    
    resolved_clauses = []
    notes = []
    
    # 1. Check if we have a spanning claim
    is_spanning = False
    if c_start and c_end:
        if c_start < AMENDMENT_EFFECTIVE_DATE <= c_end:
            is_spanning = True
            notes.append(
                "Claim period spans 1 March 2026. Applying transitional provisions under Amendment No. 2026-01 §5.3 "
                "and apportionment under §7.4.3."
            )
            
    # Resolve paragraph-by-paragraph rules
    
    # Determine the status for determinations (Paragraphs 1, 3, 4)
    # Under §5.1: applies to determinations made on or after 1 March 2026
    is_amended_determination = False
    if det_date:
        if det_date >= AMENDMENT_EFFECTIVE_DATE:
            is_amended_determination = True
            notes.append(
                f"Determination date is {det_date.strftime('%d %B %Y')} (on or after 1 March 2026). "
                "Applying amended earnings disregard, income thresholds, and sanction percentages under §5.1."
            )
        else:
            notes.append(
                f"Determination date is {det_date.strftime('%d %B %Y')} (before 1 March 2026). "
                "Applying baseline rules for earnings disregard, income thresholds, and sanctions under §5.1."
            )
            
    # Determine the status for change of circumstances (Paragraph 2)
    # Under §5.2: applies ONLY to changes occurring on or after 1 March 2026
    is_amended_event = False
    if evt_date:
        if evt_date >= AMENDMENT_EFFECTIVE_DATE:
            is_amended_event = True
            notes.append(
                f"Change of circumstances occurred on {evt_date.strftime('%d %B %Y')} (on or after 1 March 2026). "
                "Applying amended reporting periods of 14 calendar days under §5.2."
            )
        else:
            notes.append(
                f"Change of circumstances occurred on {evt_date.strftime('%d %B %Y')} (before 1 March 2026). "
                "Applying baseline reporting periods of 10 calendar days (§4.3.2) and 30 calendar days (§9.1.4) under §5.2."
            )

    for clause in clauses:
        c_id = clause["id"]
        c_text = clause["text"]
        
        # We start with the original text
        resolved_text = c_text
        metadata = {"amended": False, "transitional": False}
        
        # §6.4.1 (Earnings Disregard)
        if c_id == "§6.4.1":
            if is_spanning:
                resolved_text = c_text.replace(
                    "the first **$120 per month** of household earnings",
                    "the first **$120 per month** of household earnings (for days before 1 March 2026) and "
                    "**$175 per month** (for days on or after 1 March 2026, apportioned under §7.4.3/§5.3)"
                )
                metadata["transitional"] = True
                metadata["amendment_clause"] = "Amendment No. 2026-01 §1 & §5.3"
            elif is_amended_determination:
                resolved_text = c_text.replace(
                    "the first **$120 per month** of household earnings",
                    "the first **$175 per month** of household earnings [Amended by Amendment No. 2026-01 §1, effective 1 March 2026]"
                )
                metadata["amended"] = True
                metadata["amendment_clause"] = "Amendment No. 2026-01 §1"
            
        # §4.3.2 (Reporting of changes of circumstances)
        elif c_id == "§4.3.2":
            if is_amended_event:
                resolved_text = c_text.replace("within **10 calendar days**", "within **14 calendar days** [Amended by Amendment No. 2026-01 §2]")
                metadata["amended"] = True
                metadata["amendment_clause"] = "Amendment No. 2026-01 §2"
            elif evt_date: # Explicit pre-amendment event
                resolved_text = c_text + " [Note: The baseline 10 calendar days applies as the change occurred before 1 March 2026 under §5.2]"
                metadata["transitional"] = True

        # §9.1.4 (Overpayment reporting buffer)
        elif c_id == "§9.1.4":
            if is_amended_event:
                resolved_text = c_text.replace("within the **30 calendar days**", "within the **14 calendar days** [Amended by Amendment No. 2026-01 §2]")
                metadata["amended"] = True
                metadata["amendment_clause"] = "Amendment No. 2026-01 §2"
            elif evt_date:
                resolved_text = c_text + " [Note: The baseline 30 calendar days applies as the change occurred before 1 March 2026 under §5.2]"
                metadata["transitional"] = True

        # §6.6.1 (Income thresholds)
        elif c_id == "§6.6.1":
            if is_spanning:
                spanning_table = (
                    "**[Spanning Claim Apportionment (Amendment §5.3)]**:\n"
                    "For claim days prior to 1 March 2026, the baseline thresholds apply:\n"
                    "- Household size 1: $1,180 | 2: $1,590 | 3: $2,000 | 4: $2,410 | 5: $2,820 | each additional: +$410\n"
                    "For claim days on or after 1 March 2026, the amended thresholds apply:\n"
                    "- Household size 1: $1,225 | 2: $1,650 | 3: $2,075 | 4: $2,500 | 5: $2,925 | each additional: +$425\n"
                    "The award is apportioned daily based on these thresholds (Amendment No. 2026-01 §5.3)."
                )
                resolved_text = c_text + "\n\n" + spanning_table
                metadata["transitional"] = True
                metadata["amendment_clause"] = "Amendment No. 2026-01 §3 & §5.3"
            elif is_amended_determination:
                amended_table = (
                    "**[Amended Income Thresholds (Amendment No. 2026-01 §3)]**:\n"
                    "Household size | Monthly threshold\n"
                    "1 | $1,225\n"
                    "2 | $1,650\n"
                    "3 | $2,075\n"
                    "4 | $2,500\n"
                    "5 | $2,925\n"
                    "each additional member | + $425"
                )
                resolved_text = "A household is not eligible where countable income exceeds the applicable threshold. The thresholds are —\n\n" + amended_table
                metadata["amended"] = True
                metadata["amendment_clause"] = "Amendment No. 2026-01 §3"
                
        # §10.5.2 (Sanctions)
        elif c_id == "§10.5.2":
            if is_amended_determination:
                resolved_text = c_text.replace("by 20 per cent", "by 15 per cent [Amended by Amendment No. 2026-01 §4]")
                metadata["amended"] = True
                metadata["amendment_clause"] = "Amendment No. 2026-01 §4"
                
        resolved_clauses.append({
            "id": c_id,
            "text": resolved_text,
            **metadata
        })

    # If determination is on or after 1 March 2026, §10.5.3A is inserted
    if is_amended_determination:
        # Find §10.5.3 index
        idx = -1
        for i, c in enumerate(resolved_clauses):
            if c["id"] == "§10.5.3":
                idx = i
                break
        if idx != -1:
            resolved_clauses.insert(idx + 1, {
                "id": "§10.5.3A",
                "text": "A sanction must not be imposed in respect of a failure to report where the change of circumstances in question would have increased the award. [Inserted by Amendment No. 2026-01 §4]",
                "amended": True,
                "amendment_clause": "Amendment No. 2026-01 §4"
            })
            
    return resolved_clauses, notes
