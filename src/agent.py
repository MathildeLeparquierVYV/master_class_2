import re
import json

from .utils import llm_inference, template_prompt
from .tools import load_data, get_columns, list_memory
from .checks import (
    check_missing, check_allowed_values, check_date, check_length, check_regex,
    check_number_range, user_input
)


TOOLS = {
    f.__name__: f for f in [
        load_data, get_columns, list_memory,
        check_missing, check_allowed_values, check_date, check_length, check_regex,
        check_number_range, user_input
    ]
}


def create_react_prompt(history: list[str]) -> str:
    """Crée un prompt pour un agent ReAct à partir de l'historique des interactions.

    Parameters
    ----------
    history : list[str]
        L'historique des interactions, comprenant les questions, pensées, actions et observations.

    Returns
    -------
    str
        Le prompt formaté à envoyer au LLM.
    """
    actions = "\n\n".join([
        f"### Action `{t}`\n\n{TOOLS[t].__doc__.strip()}"
        for t in TOOLS
    ])
    return template_prompt("react.md.j2", actions=actions, history="\n".join(history))


def parse_output(output: str) -> tuple[str, ...]:
    """Permet de traiter la sortie ReAct d'un LLM.

    Parameters
    ----------
    output : str
        La sortie brute du LLM.

    Returns
    -------
    tuple[str, ...]
        Un tuple dont le premier élément est le type de sortie ("thought", "action" ou "answer"),
        et les éléments suivants sont les contenus associés.

        - Si le type est "thought", le second élément est la réflexion.
        - Si le type est "action", le second élément est le nom de l'outil, et le troisième
          élément est un dictionnaire des arguments.
        - Si le type est "answer", le second élément est la réponse finale.
    """
    action_match = re.search(r"Action: (\w+)", output)  # On récupère le nom de l'outil
    arguments_match = re.search(r"Arguments:([\s\S]*)", output)  # On récupère les arguments
    answer_match = re.search(r"Answer: (.*)", output)

    if answer_match:  # Si l'agent propose une réponse, alors on l'utilise en priorité
        return "answer", answer_match.group(1).strip()
    elif action_match:
        tool_name = action_match.group(1)
        tool_input = {}
        if arguments_match is not None:  # Dans ce cas, on dispose au moins d'un argument
            try:
                tool_input = json.loads(arguments_match.group(1).strip())  # On parse les arguments en JSON, ce qui nous permet d'avoir des types plus complexes que des simples chaînes de caractères
            except json.JSONDecodeError:
                return "error", "parameters_parsing", "Impossible de parser les arguments en JSON : " + arguments_match.group(1).strip()
        return "action", tool_name, tool_input
    else:
        return "thought", output.strip()
    
def react_agent() -> str:
    """"""
    history: list[str] = []
    while True:
        question = input("Posez votre question à l'agent : ")
        history.append(f"Question: {question}")
        print("-" * 50 + "\n")
        #history += react_agent_loop(history=history)
        history = react_agent_loop(history=history)
        print("\nAssistant : " + history[-1].replace("Answer:", "").strip())
        print("-" * 50)

def react_agent_loop(history: list[str], max_turns: int = 5) -> list[str]:
    """Implémente un agent ReAct simple.

    Parameters
    ----------
    history : list[str]
        L'historique des interactions jusqu'à présent.
    max_turns : int, optional
        Le nombre maximum de tours de réflexion/action. Par défaut 5.

    Returns
    -------
    list[str]
        L'historique complet de l'agent, y compris la réponse finale.
    """
    for i in range(max_turns):
        print(f"|| > Etape {i+1}")
        print("HISTORIQUE")
        print("\n".join(history))
        prompt = create_react_prompt(history=history)
        # print("PROMPT")
        # print("\n".join(prompt.split("\n")[-30:]))
        output = llm_inference(prompt=prompt)
        print("OUTPUT")
        print(output)
        step_type, *content = parse_output(output=output)
        if step_type=="action":
            tool_name, tool_input = content
            if tool_name in TOOLS:
                if tool_input:
                    observation = TOOLS[tool_name](**tool_input)
                    history.append(f"Action: {tool_name} with {tool_input}")
                else:
                    observation = TOOLS[tool_name]()
                    history.append(f"Action: {tool_name}")
                history.append(f"Observation: {observation}")
            else: #L'outil a été inventé par le LLM
                history.append(f"Observation: Error - Unknown tool : {tool_name} ")
        elif step_type=="answer":
            history.append(f"Answer: {content[0]}")
            return history
        elif step_type=="thought":
            history.append(f"Thought: {content[0]}")
        elif step_type=="error":
            history.append(f"Observation: Error - {content}")
        else:
            raise ValueError("Type de sortie inconnu :" + step_type)

    return history + ["Answer: Could not reach a conclusion"]