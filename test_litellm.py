

import os

from litellm import completion

response = completion(
    model="ollama/llama3:latest",
    messages=[
        {
            "role": "user",
            "content": "What is the weather like in Bangalore today?"
        }
    ],
    api_base="http://localhost:11434",
)

print(response.choices[0].message.content)