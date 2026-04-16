import pandas as pd

from .utils import MEMORY


def load_data(path: str, name: str) -> str:
    """
    Load a CSV file into a pandas DataFrame and store it in memory.

    Parameters
    ----------
    path : str
        The file path to the CSV file.
    name : str
        The name to use for storing the DataFrame in memory.

    Returns
    -------
    str
        A confirmation message indicating the DataFrame was loaded and stored.
    """
    df = pd.read_csv(path)
    for c in df.columns:
        if df[c].dtype == "object":
            df[c] = df[c].astype(str).str.strip().replace({"": pd.NA, "nan": pd.NA, "None": pd.NA})
    MEMORY.set(name, df)
    return f"DataFrame loaded from '{path}' and stored in memory as '{name}' with shape {df.shape}."

def get_columns(name: str) -> list[str]:
    """
    Get a list of column names from a DataFrame stored in memory.

    Parameters
    ----------
    name : str
        The name of the DataFrame in memory.

    Returns
    -------
    list[str]
        A list of column names.
    """
    df = MEMORY.get(name)
    return df.columns.tolist()

def list_memory() -> list[str]:
    """
    List all objects currently stored in memory.

    Returns
    -------
    list[str]
        A list of all object names stored in memory.
    """
    return MEMORY.list_objects()