import json
from typing import Dict

SQL_HOME_MOVE_SYSTEM_SCHEMA = """
case_id: id associated to the case (BIGINT)
account_id: account number associated to the account(BIGINT)
move_type: move-in, move-out or home switch(STRING)
has_open_switch_event: has online switch form been started (BOOLEAN)
meter_reads: meter reads for the home move event (ARRAY(FLOAT))
move_in_date: move-in date (DATE)
move_out_date: move-out date (DATE)
move_in_address: address that user is moving to (STRING)
move_out_address: address that user is leaving from (STRING)
is_address_bg_supplied: can british gas supply address(BOOLEAN)
is_supply_lost: has british gas lost or is about to lose supply (BOOLEAN)
supplier_type: NEP vs SAP vs BG(STRING)
last_recorded_bill_date: the last recorded bill date(DATE)
last_recorded_read_date: the last recorded meter read date (DATE)
has_already_completed_move: has there been a previously completed move in the system(BOOLEAN)
occupier_start_date: start date of the previously completed move (DATE)
salesforce_account_number: salesforce account number (BIGINT)
ensek_account_number: ensek account number (BIGINT)
ensek_opening_reads: meter readings in ensek (ARRAY(FLOAT))
has_open_tasks: if open tasks are present in ensek or salesforce (BOOLEAN)
"""

HOME_MOVE_SYSTEM_CHECK_DICT = {
    "case_id": None,
    "account_id": None,
    "move_type": None,
    "has_open_switch_event": None,
    "meter_reads": None,
    "move_in_date": None,
    "move_out_date": None,
    "move_in_address": None,
    "move_out_address": None,
    "is_address_bg_supplied": None,
    "is_supply_lost": None,
    "supplier_type": None,
    "last_recorded_bill_date": None,
    "last_recorded_read_date": None,
    "has_already_completed_move": None,
    "occupier_start_date": None,
    "salesforce_account_number": None,
    "ensek_account_number": None,
    "ensek_opening_reads": None,
    "has_open_tasks": None,
}


def system_check(system_dic: Dict, extracted_attributes: json, email_type: str) -> Dict:
    system_dic["case_id"] = extracted_attributes["Case Id"]
    system_dic["account_id"] = extracted_attributes["Account Number"]
    system_dic["is_address_bg_supplied"] = 1
    system_dic["is_supply_lost"] = 0
    system_dic["last_recorded_bill_date"] = "2022-01-01"
    system_dic["last_recorded_read_date"] = "2022-01-01"
    system_dic["has_already_completed_move"] = 0
    system_dic["has_open_tasks"] = 0

    if "Switch Home" in email_type:
        system_dic["move_in_address"] = extracted_attributes["Moving In Address"]
        system_dic["move_out_address"] = extracted_attributes["Moving Out Address"]
        system_dic["move_in_date"] = extracted_attributes["Moving In Date"]
        system_dic["move_out_date"] = extracted_attributes["Moving In Date"]
        system_dic["meter_reads"] = extracted_attributes["Moving Out Meter Reading"]
    elif "Moving Out" in email_type:
        system_dic["move_out_address"] = extracted_attributes["Address"]
        system_dic["move_out_date"] = extracted_attributes["Moving Date"]
        system_dic["meter_reads"] = extracted_attributes["Meter Reading"]
    elif "Moving In" in email_type:
        system_dic["move_in_address"] = extracted_attributes["Address"]
        system_dic["move_in_date"] = extracted_attributes["Moving Date"]
        system_dic["meter_reads"] = extracted_attributes["Meter Reading"]

    return system_dic


def system_update():
    return ""
