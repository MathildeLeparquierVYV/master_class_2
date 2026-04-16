# QDD — Agent de Qualité des Données

Ce projet implémente un agent **ReAct** (Reason + Act) capable d'analyser la qualité des données d'un fichier CSV en dialoguant en langage naturel.

## Architecture

```
main.py              # Point d'entrée
src/
  agent.py           # Boucle ReAct de l'agent (à compléter)
  checks.py          # Fonctions de vérification de qualité (à compléter)
  tools.py           # Outils de chargement et navigation des données
  utils.py           # Client OpenAI, mémoire globale, template Jinja2
prompts/
  react.md.j2        # Template du prompt ReAct
data/
  personnes_physiques.csv
```

## Prérequis

- Python 3.13+
- [`uv`](https://docs.astral.sh/uv/) (gestionnaire de paquets)
- Une clé API OpenAI

## Installation

### 1. Installer uv

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### 2. Installer les dépendances

```bash
uv sync --dev
```

### 3. Configurer les variables d'environnement

Créez un fichier `.env` à la racine du projet :

```bash
cp .env.example .env   # si le fichier exemple existe
# ou créez-le directement :
touch .env
```

Ajoutez votre clé API OpenAI dans `.env` :

```
OPENAI_API_KEY=sk-...
```

> Le fichier `.env` est chargé automatiquement via `python-dotenv` dans les notebooks. Pour `main.py`, assurez-vous de l'avoir chargé ou exportez la variable dans votre shell : `export OPENAI_API_KEY=sk-...`

## Lancement

```bash
uv run python main.py
```

L'agent démarre en mode interactif. Exemples de questions :

```
Posez votre question à l'agent : Charge le fichier data/personnes_physiques.csv avec le nom "pp"
Posez votre question à l'agent : Quelles colonnes contient le dataset "pp" ?
Posez votre question à l'agent : Y a-t-il des valeurs manquantes dans la colonne "nom" ?
```

## Ce que vous devez compléter

### `src/checks.py`

Chaque fonction retourne un `dict` décrivant les anomalies détectées dans une colonne d'un DataFrame stocké en mémoire. Les fonctions à implémenter sont :

| Fonction | Description |
|---|---|
| `check_missing` | Valeurs manquantes |
| `check_allowed_values` | Valeurs hors d'une liste autorisée |
| `check_regex` | Valeurs ne correspondant pas à un pattern regex |
| `check_date` | Dates hors d'une plage min/max |
| `check_length` | Longueur de chaîne hors d'une plage min/max |
| `check_number_range` | Valeurs numériques hors d'une plage min/max |

Chaque fonction reçoit `name: str` (le nom du DataFrame en mémoire) et `field: str` (la colonne à inspecter). Utilisez `MEMORY.get(name)` pour récupérer le DataFrame.

### `src/agent.py` — `react_agent_loop`

La fonction `react_agent_loop` doit implémenter la boucle ReAct :

1. Construire le prompt avec `create_react_prompt(history)`
2. Appeler le LLM avec `llm_inference(..., stream=True)`
3. Parser la sortie avec `parse_output(output)`
4. Si c'est une **action** : exécuter l'outil via `TOOLS[tool_name](**args)`, ajouter l'observation à l'historique, continuer
5. Si c'est une **réponse** : ajouter à l'historique et retourner
6. Respecter `max_turns` pour éviter les boucles infinies

## Dépendances principales

| Paquet | Usage |
|---|---|
| `openai` | Appels au LLM (GPT) |
| `pandas` | Manipulation des données |
| `jinja2` | Templating des prompts |
| `python-dotenv` | Chargement du `.env` |
