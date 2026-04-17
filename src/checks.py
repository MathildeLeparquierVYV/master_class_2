import re
import pandas as pd

from .utils import MEMORY


def check_missing(name: str, field: str) -> dict:
    """
    Check for missing values in a specified column of a DataFrame.

    Parameters
    ----------
    name : str
        The name of the DataFrame in memory.
    field : str
        The name of the column to check for missing values.

    Returns
    -------
    dict
        A dictionary containing the field name, count of missing values, rate of missing values, and example IDs of rows with missing values (if an "id" column exists).
    """
    df = MEMORY.get(name)
    if df is None:
        return {
            "fields": field,
            "error": f"DataFrame '{name}' not found in memory."
            }
    if field not in df.columns:
        return {
            "fields": field,
            "error": f"Column '{field}' not found in DataFrame '{name}'."
            }
    total_count = len(df)
    missing_mask = df[field].isna()
    missing_count = missing_mask.sum()
    missing_rate = missing_count / total_count if total_count > 0 else 0
    example_ids = df.loc[missing_mask, "id"].tolist() if "id" in df.columns else []
    return {
        "field": field,
        "missing_count": int(missing_count),
        "missing_rate": round(missing_rate, 2),
        "example_ids": example_ids[:5]
    }


def check_allowed_values(
    name: str, 
    field: str, 
    allowed: list, 
    case_insensitive: bool = False, 
    treat_missing_as_issue: bool = False
) -> dict:
    """
    Check if values in a column are within a set of allowed values.

    Parameters
    ----------
    name : str
        The name of the DataFrame in memory.
    field : str
        The name of the column to check.
    allowed : list
        List of allowed values for the column.
    case_insensitive : bool, optional
        If True, perform case-insensitive comparison for string values (default is False).
    treat_missing_as_issue : bool, optional
        If True, missing values are counted as invalid (default is False).

    Returns
    -------
    dict
        A dictionary containing the field name, count of invalid values, rate of invalid values, 
        and example IDs of rows with invalid values (if an "id" column exists).
    """
    df = MEMORY.get(name)
    if df is None:
        return {
            "field": field,
            "error": f"DataFrame '{name}' not found in memory."
        }
    if field not in df.columns:
        return {
            "field": field,
            "error": f"Column '{field}' not found in DataFrame '{name}'."
        }
    
    total_count = len(df)
    
    # Prepare allowed values for comparison
    if case_insensitive:
        allowed_set = {str(v).lower() if pd.notna(v) else v for v in allowed}
    else:
        allowed_set = set(allowed)
    
    # Create mask for invalid values
    if treat_missing_as_issue:
        if case_insensitive:
            invalid_mask = df[field].apply(
                lambda x: pd.isna(x) or (str(x).lower() not in allowed_set)
            )
        else:
            invalid_mask = df[field].apply(
                lambda x: pd.isna(x) or (x not in allowed_set)
            )
    else:
        if case_insensitive:
            invalid_mask = df[field].apply(
                lambda x: pd.notna(x) and (str(x).lower() not in allowed_set)
            )
        else:
            invalid_mask = df[field].apply(
                lambda x: pd.notna(x) and (x not in allowed_set)
            )
    
    invalid_count = invalid_mask.sum()
    invalid_rate = invalid_count / total_count if total_count > 0 else 0
    example_ids = df.loc[invalid_mask, "id"].tolist() if "id" in df.columns else []
    
    return {
        "field": field,
        "invalid_count": int(invalid_count),
        "invalid_rate": round(invalid_rate, 2),
        "example_ids": example_ids[:5]
    }


def check_regex(name: str, field: str, expr: str) -> dict:
    """
    Check if values in a column match a regular expression pattern.

    Parameters
    ----------
    name : str
        The name of the DataFrame in memory.
    field : str
        The name of the column to check.
    expr : str
        The regular expression pattern to match against.

    Returns
    -------
    dict
        A dictionary containing the field name, count of non-matching values, rate of non-matching values,
        and example IDs of rows with non-matching values (if an "id" column exists).
    """
    df = MEMORY.get(name)
    if df is None:
        return {
            "field": field,
            "error": f"DataFrame '{name}' not found in memory."
        }
    if field not in df.columns:
        return {
            "field": field,
            "error": f"Column '{field}' not found in DataFrame '{name}'."
        }
    
    total_count = len(df)
    pattern = re.compile(expr)
    
    # Create mask for non-matching values (excluding missing values)
    non_matching_mask = df[field].apply(
        lambda x: pd.notna(x) and not bool(pattern.match(str(x)))
    )
    
    non_matching_count = non_matching_mask.sum()
    non_matching_rate = non_matching_count / total_count if total_count > 0 else 0
    example_ids = df.loc[non_matching_mask, "id"].tolist() if "id" in df.columns else []
    
    return {
        "field": field,
        "non_matching_count": int(non_matching_count),
        "non_matching_rate": round(non_matching_rate, 2),
        "example_ids": example_ids[:5]
    }


def check_date(
    name: str, 
    field: str, 
    min_date: str | None = None, 
    max_date: str | None = None
) -> dict:
    """
    Check if dates in a column are within a specified range.

    Parameters
    ----------
    name : str
        The name of the DataFrame in memory.
    field : str
        The name of the column to check.
    min_date : str, optional
        The minimum allowed date in ISO format (YYYY-MM-DD).
    max_date : str, optional
        The maximum allowed date in ISO format (YYYY-MM-DD).

    Returns
    -------
    dict
        A dictionary containing the field name, count of out-of-range dates, rate of out-of-range dates,
        and example IDs of rows with out-of-range dates (if an "id" column exists).
    """
    df = MEMORY.get(name)
    if df is None:
        return {
            "field": field,
            "error": f"DataFrame '{name}' not found in memory."
        }
    if field not in df.columns:
        return {
            "field": field,
            "error": f"Column '{field}' not found in DataFrame '{name}'."
        }
    
    total_count = len(df)
    
    # Convert column to datetime if not already
    try:
        date_series = pd.to_datetime(df[field], errors='coerce')
    except Exception as e:
        return {
            "field": field,
            "error": f"Error converting column to datetime: {str(e)}"
        }
    
    # Create mask for out-of-range dates
    out_of_range_mask = pd.Series([False] * len(df), index=df.index)
    
    if min_date is not None:
        min_dt = pd.to_datetime(min_date)
        out_of_range_mask |= (date_series.notna()) & (date_series < min_dt)
    
    if max_date is not None:
        max_dt = pd.to_datetime(max_date)
        out_of_range_mask |= (date_series.notna()) & (date_series > max_dt)
    
    out_of_range_count = out_of_range_mask.sum()
    out_of_range_rate = out_of_range_count / total_count if total_count > 0 else 0
    example_ids = df.loc[out_of_range_mask, "id"].tolist() if "id" in df.columns else []
    
    return {
        "field": field,
        "out_of_range_count": int(out_of_range_count),
        "out_of_range_rate": round(out_of_range_rate, 2),
        "example_ids": example_ids[:5]
    }


def check_length(
    name: str, 
    field: str, 
    min_length: int | None = None, 
    max_length: int | None = None
) -> dict:
    """
    Check if the length of values in a column is within a specified range.

    Parameters
    ----------
    name : str
        The name of the DataFrame in memory.
    field : str
        The name of the column to check.
    min_length : int, optional
        The minimum allowed length for values.
    max_length : int, optional
        The maximum allowed length for values.

    Returns
    -------
    dict
        A dictionary containing the field name, count of invalid length values, rate of invalid length values,
        and example IDs of rows with invalid length values (if an "id" column exists).
    """
    df = MEMORY.get(name)
    if df is None:
        return {
            "field": field,
            "error": f"DataFrame '{name}' not found in memory."
        }
    if field not in df.columns:
        return {
            "field": field,
            "error": f"Column '{field}' not found in DataFrame '{name}'."
        }
    
    total_count = len(df)
    
    # Create mask for invalid length values (excluding missing values)
    invalid_length_mask = pd.Series([False] * len(df), index=df.index)
    
    if min_length is not None:
        invalid_length_mask |= df[field].apply(
            lambda x: pd.notna(x) and len(str(x)) < min_length
        )
    
    if max_length is not None:
        invalid_length_mask |= df[field].apply(
            lambda x: pd.notna(x) and len(str(x)) > max_length
        )
    
    invalid_length_count = invalid_length_mask.sum()
    invalid_length_rate = invalid_length_count / total_count if total_count > 0 else 0
    example_ids = df.loc[invalid_length_mask, "id"].tolist() if "id" in df.columns else []
    
    return {
        "field": field,
        "invalid_length_count": int(invalid_length_count),
        "invalid_length_rate": round(invalid_length_rate, 2),
        "example_ids": example_ids[:5]
    }


def check_number_range(
    name: str, 
    field: str, 
    min_value: float | None = None, 
    max_value: float | None = None
) -> dict:
    """
    Check if numeric values in a column are within a specified range.

    Parameters
    ----------
    name : str
        The name of the DataFrame in memory.
    field : str
        The name of the column to check.
    min_value : float, optional
        The minimum allowed value for the column.
    max_value : float, optional
        The maximum allowed value for the column.

    Returns
    -------
    dict
        A dictionary containing the field name, count of out-of-range values, rate of out-of-range values,
        and example IDs of rows with out-of-range values (if an "id" column exists).
    """
    df = MEMORY.get(name)
    if df is None:
        return {
            "field": field,
            "error": f"DataFrame '{name}' not found in memory."
        }
    if field not in df.columns:
        return {
            "field": field,
            "error": f"Column '{field}' not found in DataFrame '{name}'."
        }
    
    total_count = len(df)
    
    # Convert to numeric if needed
    try:
        numeric_series = pd.to_numeric(df[field], errors='coerce')
    except Exception as e:
        return {
            "field": field,
            "error": f"Error converting column to numeric: {str(e)}"
        }
    
    # Create mask for out-of-range values (excluding missing values)
    out_of_range_mask = pd.Series([False] * len(df), index=df.index)
    
    if min_value is not None:
        out_of_range_mask |= (numeric_series.notna()) & (numeric_series < min_value)
    
    if max_value is not None:
        out_of_range_mask |= (numeric_series.notna()) & (numeric_series > max_value)
    
    out_of_range_count = out_of_range_mask.sum()
    out_of_range_rate = out_of_range_count / total_count if total_count > 0 else 0
    example_ids = df.loc[out_of_range_mask, "id"].tolist() if "id" in df.columns else []
    
    return {
        "field": field,
        "out_of_range_count": int(out_of_range_count),
        "out_of_range_rate": round(out_of_range_rate, 2),
        "example_ids": example_ids[:5]
    }

def check_unicity(name: str, field: str) -> dict:
    """
    Check for duplicate values in a specified column of a DataFrame.

    Parameters
    ----------
    name : str
        The name of the DataFrame in memory.
    field : str
        The name of the column to check for uniqueness.

    Returns
    -------
    dict
        A dictionary containing the field name, count of duplicate values, rate of duplicate values, and example IDs of rows with duplicate values (if an "id" column exists).
    """
    df = MEMORY.get(name)
    if df is None:
        return {
            "field": field,
            "error": f"DataFrame '{name}' not found in memory."
            }
    if field not in df.columns:
        return {
            "field": field,
            "error": f"Column '{field}' not found in DataFrame '{name}'."
            }
    
    total_count = len(df)
    duplicate_mask = df[field].duplicated(keep=False) & df[field].notna()
    duplicate_count = duplicate_mask.sum()
    duplicate_rate = duplicate_count / total_count if total_count > 0 else 0
    example_ids = df.loc[duplicate_mask, "id"].tolist() if "id" in df.columns else []
    
    return {
        "field": field,
        "duplicate_count": int(duplicate_count),
        "duplicate_rate": round(duplicate_rate, 2),
        "example_ids": example_ids[:5]
    }   

def check_cross_field(name: str, field1: str, field2: str, condition: str) -> dict: 
    """
    Check for consistency between two fields in a DataFrame.

    Parameters
    ----------
    name : str
        The name of the DataFrame in memory.
    field1 : str
        The name of the first column to check.
    field2 : str
        The name of the second column to check.

    Returns
    -------
    dict
        A dictionary containing the field names, count of inconsistent rows, rate of inconsistent rows, and example IDs of inconsistent rows (if an "id" column exists).
    """
    df = MEMORY.get(name)
    if df is None:
        return {
            "fields": [field1, field2],
            "error": f"DataFrame '{name}' not found in memory."
            }
    if field1 not in df.columns or field2 not in df.columns:
        return {
            "fields": [field1, field2],
            "error": f"One or both columns '{field1}', '{field2}' not found in DataFrame '{name}'."
            }
    
    total_count = len(df)
    
    # Example consistency check: if field1 is 'status' and field2 is 'date_closed', then 'date_closed' should be non-null when 'status' is 'closed'
    inconsistent_mask = (df[field1] == 'closed') & df[field2].isna()
    
    inconsistent_count = inconsistent_mask.sum()
    inconsistent_rate = inconsistent_count / total_count if total_count > 0 else 0
    example_ids = df.loc[inconsistent_mask, "id"].tolist() if "id" in df.columns else []
    
    return {
        "fields": [field1, field2],
        "inconsistent_count": int(inconsistent_count),
        "inconsistent_rate": round(inconsistent_rate, 2),
        "example_ids": example_ids[:5]
    } 

def  user_input(prompt: str) -> str:
    """
    Get more specific information from the user.

    Parameters
    ----------
    prompt : str
        The prompt to display to the user.

    Returns
    -------
    str
        User precisions.
    """
    value = input(prompt + " ")
    return {"value": value}

    