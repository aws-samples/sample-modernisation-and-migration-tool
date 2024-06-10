POSSIBLE_ATTRIBUTES_DICT = {
    "Meter Reading": {
        "Account Number": "Unique Identifier related to the account",
        "Account Holder Name": "Names associated with the account",
        "Address": "Current Address related to the account",
        "Discrepancy": "Possible difference in meter reading estimated by British Gas vs the Account holder's reading",
        "Meter Number": "Unique Identifier of the meter associated to the account",
        "Case Id": "Case number attached to the email conversation",
        "Email date": "Date the email was sent or sometimes called Case Date",
    },
    "Switch Home": {
        "Bank Details": "Bank account number and sort code to be charged",
        "Account Number": "Unique Identifier related to the account",
        "Account Holder Name": "Names associated with the account",
        "Case Id": "Case number attached to the email conversation",
        "Email date": "Date the email was sent or sometimes called Case Date",
    },
    "Moving In": {
        "Bank Details": "Bank account number and sort code to be charged",
        "Account Number": "Unique Identifier related to the account",
        "Account Holder Name": "Names associated with the account",
        "Case Id": "Case number attached to the email conversation",
        "Email Date": "Date the email was sent or sometimes called Case Date",
    },
    "Moving Out": {
        "Bank Details": "Bank account number and sort code to be charged",
        "Account Number": "Unique Identifier related to the account",
        "Account Holder Name": "Names associated with the account",
        "Case Id": "Case number attached to the email conversation",
        "Email Date": "Date the email was sent or sometimes called Case Date",
    },
    "Bill Requests": {},
    "Make Payment": {},
    "Other": {},
    "Complaints": {},
}


REQUIRED_ATTRIBUTES_DICT = {
    "Meter Reading": {
        "Meter Reading Date": "Date a meter reading took place",
        "Meter Reading": "Numerical output of the meter on a given date",
    },
    "Switch Home": {
        "Moving Out Date": "The last day of service at their current address; this must be before or on the date the email was sent",
        "Moving in Date": "The first day of service at the new address; this must be before or on the date the email was sent",
        "Moving Out Meter Reading": "A gas or electric meter reading for moving out",
        "Moving In Meter Reading": "A gas or electric meter reading for moving in",
        "Moving Out Address": "Current Address related to the account",
        "Moving In Address": "New Address related to the account",
    },
    "Moving In": {
        "Moving Date": "The first day of service at the new address; this must be before or on the date the email was sent",
        "Meter Reading": "Numerical output of the meter on a given date",
        "Address": "Current address related to the account",
    },
    "Moving Out": {
        "Moving Date": "The last day of service at their current address or the first day of service at the new address; this must be before or on the date the email was sent",
        "Meter Reading": "Numerical output of the meter on a given date",
        "Address": "Current Address related to the account",
    },
    "Bill Requests": {},
    "Make Payment": {},
    "Other": {},
    "Complaints": {},
}


INSTRUCTIONS = """Understand my needs - Express interest by using probing questions and asking the customer to elaborate where necessary. Speak in the customer's language and avoid internal jargon.

Help me decide simply - Be clear by explaining any legal words or unknown definitions. Solve the customer's query before making any offers.

Set me up - Provide clear instructions and summarize what you've done for the customer.

Look after me - Thank the customer continually and explain that you're here to help. Reassure unhappy customers of better service in the future.

Make me feel welcome - Use a warm and welcoming tone. Reinforce a positive experience at the end of the interaction.

The key points emphasized are using clear language, solving the customer's issue, providing excellent follow-up, expressing empathy, and ending on a positive note to retain customers."""
