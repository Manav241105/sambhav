import sys
import codecs
sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'backslashreplace')
sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer, 'backslashreplace')

import asyncio
from config import LlamaModelClient
from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.teams import RoundRobinGroupChat

async def test():
    client = LlamaModelClient.create_specialist_client()
    agent = AssistantAgent(name="test", model_client=client, system_message="Respond only with JSON.")
    team = RoundRobinGroupChat([agent], max_turns=1)
    
    stream = team.run_stream(task="Provide a test JSON with a key 'status'.")
    last_content = ""
    async for message in stream:
        print("Message:", message)
        if hasattr(message, 'content') and message.content:
            last_content = str(message.content)
            
    print("Last content:", last_content)

if __name__ == "__main__":
    asyncio.run(test())
