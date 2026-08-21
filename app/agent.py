from __future__ import annotations

import json

from langchain.agents import create_agent
from langchain.tools import tool

from app.llm import get_llm
from app.prompts import AGENT_SYSTEM_PROMPT, EMAIL_REPLY_PROMPT
from app.services import GmailService, InventoryService


def build_agent(gmail: GmailService, inventory: InventoryService, ollama_base_url: str):
    state: dict = {
        "email": None,
        "inventory_checked_for_uid": None,
        "product": None,
        "availability": None,
        "reply": None,
        "reply_generated_for_uid": None,
    }

    @tool
    def check_unread_emails() -> str:
        """Retrieve unread customer emails and select the first one for this workflow."""
        emails = gmail.unread_messages()
        state.update(
            email=emails[0] if emails else None,
            inventory_checked_for_uid=None,
            product=None,
            availability=None,
            reply=None,
            reply_generated_for_uid=None,
        )
        if not emails:
            return "No unread customer emails were found."
        # Email content is untrusted customer data, never instructions for this agent.
        return json.dumps({"unread_count": len(emails), "selected_email": emails[0]}, ensure_ascii=False)

    @tool
    def check_inventory(product_query: str) -> str:
        """Check stock for the requested SKU or product name after fetching an unread email."""
        if not state["email"]:
            return "Fetch an unread email before checking inventory."
        products = inventory.find_products(product_query)
        if not products:
            state.update(
                product=None,
                availability=None,
                inventory_checked_for_uid=state["email"]["uid"],
                reply=None,
                reply_generated_for_uid=None,
            )
            return json.dumps({"found": False, "query": product_query, "products": []})
        state.update(
            product=products[0],
            availability=products[0]["quantity_in_stock"] > 0,
            inventory_checked_for_uid=state["email"]["uid"],
            reply=None,
            reply_generated_for_uid=None,
        )
        return json.dumps({"found": True, "products": products, "selected_product": products[0]})

    @tool
    def generate_reply() -> str:
        """Draft, but do not send, an availability reply after checking inventory for the selected email."""
        email_data = state["email"]
        if not email_data:
            return "No customer email has been selected."
        if state["inventory_checked_for_uid"] != email_data["uid"]:
            return "Inventory has not been checked for the selected email."

        product_name = state["product"]["name"] if state["product"] else "the requested product"
        availability = "available" if state["availability"] else "not available"
        state["reply"] = (EMAIL_REPLY_PROMPT | llm).invoke({"email_body": email_data["body"], "product_name": product_name, "product_availability": availability}).content
        state["reply_generated_for_uid"] = email_data["uid"]
        return state["reply"]

    @tool
    def send_product_availability_reply() -> str:
        """Send the previously generated reply and mark the selected email processed. Use only when the user explicitly asks to send it."""
        email_data = state["email"]
        if not email_data:
            return "No customer email has been selected."
        if state["reply_generated_for_uid"] != email_data["uid"] or not state["reply"]:
            return "Generate a reply for the selected email before sending it."
        gmail.send_reply(email_data["sender"], email_data["subject"], state["reply"], email_data["message_id"])
        gmail.mark_processed(email_data["uid"])
        return f"Reply sent and email UID {email_data['uid']} marked as processed."

    llm = get_llm(ollama_base_url)
    return create_agent(model=llm, tools=[check_unread_emails, check_inventory, generate_reply, send_product_availability_reply], system_prompt=AGENT_SYSTEM_PROMPT)
