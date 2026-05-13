"""The 5 inbound customer messages used to test the triage pipeline."""

MESSAGES = [
    {
        "id": 1,
        "source": "Email",
        "raw_message": (
            "Hi, I've been getting a 403 Forbidden error every time I try to log in "
            "since last Tuesday's platform update. This is blocking my entire team. "
            "Account: arcvault.io/user/jsmith"
        ),
    },
    {
        "id": 2,
        "source": "Web Form",
        "raw_message": (
            "Feature request: we'd love a bulk export option for audit logs. "
            "Right now we have to download them one by one which is really painful "
            "for our compliance team during quarterly reviews."
        ),
    },
    {
        "id": 3,
        "source": "Support Portal",
        "raw_message": (
            "Invoice #8821 charged us $1,240 this month but our contract rate is $980/month. "
            "That's a $260 overcharge. Please review and issue a credit. "
            "This needs to be resolved before our finance close on Friday."
        ),
    },
    {
        "id": 4,
        "source": "Email",
        "raw_message": (
            "Can you walk me through how to set up SSO with Okta? "
            "We just got approval to roll it out company-wide and I want to make sure "
            "I configure the SAML settings correctly in ArcVault."
        ),
    },
    {
        "id": 5,
        "source": "Web Form",
        "raw_message": (
            "URGENT: Our dashboard has been completely down for multiple users since 2pm EST. "
            "Nobody on our team can access any reports. This is a production outage "
            "affecting all 40 users in our org. Please escalate immediately."
        ),
    },
]
