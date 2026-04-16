import re

from openai import OpenAI
from jinja2 import Template

client = OpenAI()

class Memory:
    """
    A global memory store for managing objects accessible by name.
    
    This class provides a centralized storage mechanism where tools can
    store and retrieve objects using string identifiers.
    """
    
    def __init__(self):
        """Initialize an empty memory store."""
        self._store = {}
    
    def set(self, name: str, value: any) -> None:
        """
        Store an object in memory with the given name.
        
        Parameters
        ----------
        name : str
            The identifier to associate with the stored object.
        value : any
            The object to store in memory.
        """
        self._store[name] = value
    
    def get(self, name: str) -> any:
        """
        Retrieve an object from memory by its name.
        
        Parameters
        ----------
        name : str
            The identifier of the object to retrieve.
        
        Returns
        -------
        any
            The stored object.
        
        Raises
        ------
        KeyError
            If the name does not exist in memory.
        """
        if name not in self._store:
            raise KeyError(f"Object '{name}' not found in memory. Available objects: {list(self._store.keys())}")
        return self._store[name]
    
    def exists(self, name: str) -> bool:
        """
        Check if an object exists in memory.
        
        Parameters
        ----------
        name : str
            The identifier to check.
        
        Returns
        -------
        bool
            True if the object exists in memory, False otherwise.
        """
        return name in self._store
    
    def list_objects(self) -> list[str]:
        """
        List all object names stored in memory.
        
        Returns
        -------
        list[str]
            A list of all object identifiers in memory.
        """
        return list(self._store.keys())
    
    def clear(self) -> None:
        """Clear all objects from memory."""
        self._store.clear()


# Global memory instance
MEMORY = Memory()

def llm_inference(
    prompt: str,
    model: str = "gpt-5.2",
    max_tokens: int = 4096,
    stream: bool = False,
    stream_prefix: str = "",
) -> str:
    """
    Perform an inference using OpenAI's API with optional streaming support.

    Parameters
    ----------
    prompt : str
        The user prompt to send to the LLM.
    model : str, optional
        The model to use for inference (default is "gpt-5.2").
    max_tokens : int, optional
        The maximum number of tokens to generate in the response (default is 4096).
    stream : bool, optional
        If True, stream the response and print tokens as they arrive (default is False).

    Returns
    -------
    str
        The complete generated response from the LLM.
    """
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "user", "content": prompt}
        ],
        max_completion_tokens=max_tokens,
        stream=stream,
    )
    
    if stream:
        full_response = ""
        print(stream_prefix, end="", flush=True)
        for chunk in response:
            if chunk.choices[0].delta.content is not None:
                content = chunk.choices[0].delta.content
                content = re.sub(r"\n", f"\n{stream_prefix}", content)
                print(content, end="", flush=True)
                full_response += content
        print()  # Nouvelle ligne à la fin
        return full_response
    else:
        return response.choices[0].message.content

def template_prompt(template: str, **kwargs) -> str:
    """
    Format a prompt template with the given keyword arguments.

    Parameters
    ----------
    template : str
        The prompt template containing placeholders for formatting.
    **kwargs
        The keyword arguments to fill in the placeholders in the template.

    Returns
    -------
    str
        The formatted prompt ready for inference.
    """
    with open(f"prompts/{template}", "r") as f:
        template = f.read()
    return Template(template).render(**kwargs)