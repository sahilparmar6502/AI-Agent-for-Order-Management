from langchain_core.messages import HumanMessage

from app.config import Settings
from app.services import InventoryService, GmailService
from app.agent import build_agent

def main():
    settings = Settings.from_env()
    gmail_service = GmailService(settings)
    inventory_service = InventoryService(settings)
    agent = build_agent(gmail_service, inventory_service, settings.ollama_base_url)
    print("Gmail Order Agent ready. Type 'exit' or 'quit' to leave.")
    
    while True:
        
        user_input = input("You: ").strip()
        
        if user_input.lower() in {'exit', 'quit'}:
            break
        if not user_input:
            continue
        
        res = agent.invoke({
            'messages': [
                HumanMessage(user_input)
            ]
        })
        print("Agent:", res['messages'][-1].content)

if __name__ == '__main__':
    main()
