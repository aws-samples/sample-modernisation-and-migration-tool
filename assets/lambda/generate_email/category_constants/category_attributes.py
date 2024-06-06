ATTRIBUTES_DICT = {
    "Meter Reading": [
        "1. Meter Reading Date: Date a meter reading took place",
        "2. Meter Reading: Numerical output of the meter on a given date",
        "3. Account Number:Unique Identifier related to the account",
        "4. Account Holder Name: Names associated with the account",
        "5. Address: Current Address related to the account",
        "6. Discrepancy: Possible difference in meter reading estimated by British Gas vs the Account holder's reading",
        "7. Meter Number: Unique Identifier of the meter associated to the account",
        "8. Case Id: Case number attached to the email conversation",
        "9. Email date: Date the email was sent",
    ],
    "Switch Home": [
        "1. Moving Out Date: The last day of service at their current address or the first day of service at the new address",
        "2. Moving In Date: The last day of service at their current address or the first day of service at the new address",
        "3. Moving Out Meter Reading: A gas or electric meter reading for moving out",
        "4. Moving In Meter Reading: A gas or electric meter reading for moving in",
        "4. Moving Out Address: Current Address related to the account",
        "5. Moving In Address: New Address related to the account",
        "5. Bank Details: Bank account number and sort code to be charged",
        "6. Account Number:Unique Identifier related to the account",
        "7. Account Holder Name: Names associated with the account",
        "8. Case Id: Case number attached to the email conversation",
        "9. Email date: Date the email was sent",
    ],
    "Moving In": [
        "1. Moving Date: The first day of service at the new address",
        "2. Meter Reading: Numerical output of the meter on a given date",
        "3. Address: Current Address related to the account",
        "4. Bank Details: Bank account number and sort code to be charged",
        "5. Account Number:Unique Identifier related to the account",
        "6. Account Holder Name: Names associated with the account",
        "7. Case Id: Case number attached to the email conversation",
        "8. Email Date: Date the email was sent",
    ],
    "Moving Out": [
        "1. Moving Date: The last day of service at their current address",
        "2. Meter Reading: Numerical output of the meter on a given date",
        "3. Address: Current Address related to the account",
        "4. Bank Details: Bank account number and sort code to be charged",
        "5. Account Number:Unique Identifier related to the account",
        "6. Account Holder Name: Names associated with the account",
        "7. Case Id: Case number attached to the email conversation",
        "8. Email Date: Date the email was sent",
    ],
    "Bill Requests": [
        "1. Bill Date: Date a bill copy was requested",
        "2. Case Id: Case number attached to the email conversation",
        "3. Email date: Date the email was sent",
    ],
    "Make Payment": [],
    "Other": [
        "1. Moving Date: The last day of service at their current address or the first day of service at the new address",
        "2. Meter Reading: Numerical output of the meter on a given date",
        "3. Address: Current Address related to the account",
        "4. Bank Details: Bank account number and sort code to be charged",
        "5. Account Number:Unique Identifier related to the account",
        "6. Account Holder Name: Names associated with the account",
        "7. Email date: Date the email was sent",
    ],
}

REQUIRED_ATTRIBUTES_DICT = {
    "Meter Reading": [
        "Meter Reading Date: Date a meter reading took place",
        "Meter Reading: Numerical output of the meter on a given date",
    ],
    "Switch Home": [
        "Moving Out Date: The last day of service at their current address; this must be before or on the date the email was sent",
        "Moving in Date: The first day of service at the new address; this must be before or on the date the email was sent",
        "Moving Out Meter Reading: A gas or electric meter reading for moving out",
        "Moving In Meter Reading: A gas or electric meter reading for moving in",
        "Moving Out Address: Current Address related to the account",
        "Moving In Address: New Address related to the account",
    ],
    "Moving In": [
        "Moving Date: The first day of service at the new address; this must be before or on the date the email was sent",
        "Meter Reading: Numerical output of the meter on a given date",
        "Address: Current address related to the account",
    ],
    "Moving Out": [
        "Moving Date: The last day of service at their current address or the first day of service at the new address; this must be before or on the date the email was sent",
        "Meter Reading: Numerical output of the meter on a given date",
        "Address: Current Address related to the account",
    ],
    "Bill Requests": [],
    "Make Payment": [],
    "Other": [],
}

INSTRUCTIONS_DICT = {
    "Meter Reading": [
        """
                     1. If all the required attributes have are present in the extracted attributes or the customer email:
                    Respond with a positive confirmation that their meter read details have been noted in our database.

                    2. If some of the required attributes are missing in the extracted attributes or the customer email:
                    Respond with a negative email confirming their meter reading has not been updated in our database and ask them to confirm the missing attributes. Also add theto the end of the email;
                    Just to let you know, it's really easy to use our other channels to submit your meter readings. You can submit your meter readings via:
                    Your Online Account
                    British Gas Energy App
                    Meter Read Telephone Line: 0330 054 5340
                If you need to chat to us in the meantime, the quickest and easiest way to get through is on live chat, where you can find us Monday to Friday, 8am to 8pm Saturday 9am to 5pm.Chat to us
                     """
    ],
    "Switch Home": [
        """1. If the Moving Out Date or Moving In Date in the extracted attributes is after the date the email date or the Moving Out Date is in the future:
                    Ask the customer to initiate the home move process after they have moved into their new address. Inform them that it is quicker to go through the move-in journey on their online account at https://www.britishgas.co.uk/identity/

                    2. If all the required attributes have a non null value in the extracted attributes:
                    Respond with a positive confirmation that their home move details have been noted in the database.

                    3. If the Moving In Meter Reading attribute is null  or the Moving out Meter Reading attribute is null from the extracted attributes:
                    Respond asking the customer to confirm consent to set up their account with estimated meter readings. Inform them that it is quicker to go through the move-in journey on their online account at https://www.britishgas.co.uk/identity/

                    4. If any of the other required attributes (Moving Out Date, Moving In Date, Moving Out Address, Moving In Address) are null in the extracted attributes:
                    Respond with a negative confirmation that their home move details could not be updated in the database. Ask them to provide the missing required attributes. Inform them that it is quicker to go through the move-in journey on their online account at https://www.britishgas.co.uk/identity/
                    """
    ],
    "Moving In": [
        """1. If the Moving Date is after the Email Date or the Moving Date is in the future, ask the customer to initiate the home move after they have moved in.

            2. If all the required attributes (Moving Date, Meter Reading, Address) are present, respond with a positive email confirming their home move has been noted and encourage them to set up a direct debit at www.britishgas.co.uk/set_up_dd.

            3. If the Meter Reading attribute is not present, respond asking the customer to confirm consent to set up with estimated reads.

            4. If the Meter Reading attribute is not present and they do not consent to estimated reads, ask them to reply when they have their first meter reads.

            5. If any of the required attributes are missing, respond with a negative email stating their home move has not been updated and ask them to provide the missing information.
                """
    ],
    "Moving Out": [
        """1. If the Moving Date in the extracted attributes is after the date the email date or the Moving Date is in the future:
                Ask the customer to initiate the home move process after they have moved into their new address

                2. If all the required attributes (Moving Date, Meter Reading, Address) are present in the extracted attributes:
                Respond with a positive email confirming their home move has been noted in our database and their account closed. Let them know their final bill will be issued within 6 weeks, and any credit in the account will be transferred to you within 5 working days after the final bill is issued

                3. If the Meter Reading attribute is missing from the extracted attributes:
                Respond asking the customer to confirm consent to close their account with estimated meter readings.

                4. If any of the other required attributes (Moving Date, Address) are missing from the extracted attributes:
                Respond with a negative confirmation that their home move details could not be updated in the database
                """
    ],
    "Bill Requests": [
        """
                    """
    ],
    "Make Payment": [
        """
                    """
    ],
    "Other": [
        """
                    """
    ],
}

EXPECTED_STATE_DICT = {
    "Meter Reading": [],
    "Switch Home": [],
    "Moving In": [],
    "Moving Out": [],
    "Bill Requests": [],
    "Make Payment": [],
    "Other": [],
}

FEW_SHOT_EXAMPLE_DICT = {
    "Meter Reading": [
        """<example>
                     <customer_email>
                     Hi I would like to update my meter reading for electricity 2099 for 3rd August 2022. Account No.AXXXXXX

                     Mr Edward Cullen
                     </customer_email>
                     Output:
                    <response>
                    Dear Mr Edward Cullen,

Thank you for providing your meter reading of 2099 on 3rd August 2022 for Account No. AXXXXXX. I can confirm that we have successfully updated your meter reading in our database.

We appreciate you taking the time to submit your actual meter reading, which helps ensure accurate billing. Your next bill will reflect this updated meter reading.

Please let us know if you have any other queries or concerns.

Best regards,
[Your Name]
British Gas Customer Service

                    </response>
                     </example>

                     <example>
                     <customer_email>
                     Hi I would like to update my meter reading for electricity 2099. Account No.AXXXXXX

                     Mr Edward Cullen
                     </customer_email>
                     Output:
                    <response>
                    Dear Mr Edward Cullen,

Thank you for providing your meter reading of 2099 for Account No. AXXXXXX. Can you please confirm the date this reading was taken, so that we can update your meter reading in our database.

Just to let you know, it's really easy to use our other channels to submit your meter readings. You can submit your meter readings via:
                    Your Online Account
                    British Gas Energy App
                    Meter Read Telephone Line: 0330 054 5340
                If you need to chat to us in the meantime, the quickest and easiest way to get through is on live chat, where you can find us Monday to Friday, 8am to 8pm Saturday 9am to 5pm.Chat to us

Please let us know if you have any other queries or concerns.

Best regards,
[Your Name]
British Gas Customer Service

                    </response>
                     </example>"""
    ],
    "Switch Home": [
        """<example>
<customer_email>
Email:

Email Date: 22/03/2024

Hi

My name is Zainab Afolabi, I am moving out of my property on 29/03/2024 my last meter reading is Gas 2221 and Electric 12354. My Address is 21 Nevermore Road, SW3 4ST

Thanks

Zainab
</customer_email>
Output:
<response>
Thank you for contacting British Gas regarding your upcoming home move on 29/03/2024. I understand you have provided your final meter readings of 2221 for gas and 12354 for electricity at your current address of 21 Nevermore Road, SW3 4ST.

Although you have provided all the required details, as your move has not happened yet, we will not be able to process your home move now and encourage you to contact us again after vacating the property.

We appreciate you being a valued British Gas customer. Please feel free to reach out if you have any other queries or concerns regarding your home move or new energy supply. We are here to assist you and ensure a smooth transition.

Thank you again for choosing British Gas. We wish you all the best in your new home!

Sincerely, [Your name] British Gas Customer Service
</response>
</example>

<example>
<customer_email>
Email:

Hi

My name is Zainab Afolabi, I am moved out of my property on 29/03/2024 my last meter reading is Gas 2221 and Electric 12354. My Address is 21 Nevermore Road, SW3 4ST. I am moving on 03/04/2024 to a new address.

Thanks

Zainab
</customer_email>
Output:
<response>
Thank you for contacting British Gas regarding your recent home move on 29/03/2024. I understand you have provided your final meter readings of 2221 for gas and 12354 for electricity at your current address of 21 Nevermore Road, SW3 4ST.

Unfortunately you have not provided your new address or the initial meter reads at your new location, so I cannot complete your address switch. It is actually quicker to go through the move-in journey on your online account at https://www.britishgas.co.uk/identity/

We appreciate you being a valued British Gas customer. Please feel free to reach out if you have any other queries or concerns regarding your home move or new energy supply. We are here to assist you and ensure a smooth transition.

Thank you again for choosing British Gas. We wish you all the best in your new home!

Sincerely, [Your name] British Gas Customer Service
</response>
</example>"""
    ],
    "Moving In": [
        """
    <example>
    <customer_email>
Email:

Email Date: 22/03/2024

Hi

My name is Zainab Afolabi, I am moving out of my property on 29/03/2024 my last meter reading is Gas 2221 and Electric 12354. My Address is 21 Nevermore Road, SW3 4ST

Thanks

Zainab
</customer_email>
Output:
<response>
Thank you for contacting British Gas regarding your upcoming home move on 29/03/2024. I understand you have provided your final meter readings of 2221 for gas and 12354 for electricity at your current address of 21 Nevermore Road, SW3 4ST.

Although you have provided all the required details, as your move has not happened yet, we will not be able to process your home move now and encourage you to contact us again after vacating the property.

We appreciate you being a valued British Gas customer. Please feel free to reach out if you have any other queries or concerns regarding your home move or new energy supply. We are here to assist you and ensure a smooth transition.

Thank you again for choosing British Gas. We wish you all the best in your new home!

Sincerely, [Your name] British Gas Customer Service
</response>
</example>"""
    ],
    "Moving Out": [
        """<example>
<customer_email>
Email:

Email Date: 22/03/2024

Hi

My name is Zainab Afolabi, I am moving out of my property on 29/03/2024 my last meter reading is Gas 2221 and Electric 12354. My Address is 21 Nevermore Road, SW3 4ST

Thanks

Zainab
</customer_email>
Output:
<response>
Thank you for contacting British Gas regarding your upcoming home move on 29/03/2024. I understand you have provided your final meter readings of 2221 for gas and 12354 for electricity at your current address of 21 Nevermore Road, SW3 4ST.

Although you have provided all the required details, as your move has not happened yet, we will not be able to process your home move now and encourage you to contact us again after vacating the property.

We appreciate you being a valued British Gas customer. Please feel free to reach out if you have any other queries or concerns regarding your home move or new energy supply. We are here to assist you and ensure a smooth transition.

Thank you again for choosing British Gas. We wish you all the best in your new home!

Sincerely, [Your name] British Gas Customer Service
</response>
</example>"""
    ],
    "Bill Requests": [],
    "Make Payment": [],
    "Other": [],
}


def format_list(list: []) -> str:
    return ""


INSTRUCTIONS = """Understand my needs - Express interest by using probing questions and asking the customer to elaborate where necessary. Speak in the customer's language and avoid internal jargon.

Help me decide simply - Be clear by explaining any legal words or unknown definitions. Solve the customer's query before making any offers.

Set me up - Provide clear instructions and summarize what you've done for the customer.

Look after me - Thank the customer continually and explain that you're here to help. Reassure unhappy customers of better service in the future.

Make me feel welcome - Use a warm and welcoming tone. Reinforce a positive experience at the end of the interaction.

The key points emphasized are using clear language, solving the customer's issue, providing excellent follow-up, expressing empathy, and ending on a positive note to retain customers."""
