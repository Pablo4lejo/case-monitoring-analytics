from pathlib import Path
import re
from datetime import datetime
import pandas as pd


# =========================
# CONFIGURATION
# =========================

# Repository root based on this script location:
# repo/scripts/data_clean.py -> repo/
BASE_DIR = Path(__file__).resolve().parent.parent

# Input file inside the repository
INPUT_FILE = BASE_DIR / "data" / "raw" / "case_date.xlsx"

# Output folder inside the repository
OUTPUT_DIR = BASE_DIR / "data" / "processed"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

OUT_CLEAN = OUTPUT_DIR / f"clean_data_{timestamp}.xlsx"
OUT_FLAGGED = OUTPUT_DIR / f"flagged_data_{timestamp}.xlsx"
OUT_ERRORS = OUTPUT_DIR / f"error_report_{timestamp}.xlsx"


# =========================
# FUNCTIONS
# =========================

def clean_text(value):
    """Trim text and normalize internal whitespace."""
    if pd.isna(value):
        return value
    text = str(value).strip()
    text = re.sub(r"\s+", " ", text)
    return text


def normalize_department(department):
    """Standardize department values."""
    department = clean_text(department)
    if pd.isna(department):
        return department

    normalized = department.lower()

    if normalized == "valle":
        return "Valle del Cauca"

    return department


def to_date(series):
    """Convert a pandas Series to date values. Invalid values become NaT."""
    parsed = pd.to_datetime(series, errors="coerce", dayfirst=True)
    return parsed.dt.date


def add_error(error_list, row_number, case_id, column, original_value, rule, action):
    """Append a structured error record."""
    error_list.append(
        {
            "Row": row_number,
            "Case_ID": case_id,
            "Column": column,
            "Original_Value": original_value,
            "Validation_Rule": rule,
            "Action_Taken_or_Suggested": action,
        }
    )


# =========================
# LOAD DATA
# =========================

print("BASE_DIR:", BASE_DIR)
print("INPUT_FILE:", INPUT_FILE)
print("File exists:", INPUT_FILE.exists())

if not INPUT_FILE.exists():
    raise FileNotFoundError(
        f"Input file not found: {INPUT_FILE}\n"
        f"Please verify the file name and place it inside data/raw/."
    )

df = pd.read_excel(INPUT_FILE, engine="openpyxl")

# Original-to-English column mapping
column_mapping = {
    "ID_Caso": "Case_ID",
    "Departamento": "Department",
    "Tipología_Intervención": "Intervention_Type",
    "Canal_Ingreso": "Entry_Channel",
    "Sexo": "Gender",
    "Edad": "Age",
    "Fecha_Apertura": "Opening_Date",
    "Fecha_Cierre": "Closing_Date",
    "Estado_Caso": "Case_Status",
    "Responsable": "Responsible",
}

df = df.rename(columns=column_mapping)

expected_cols = [
    "Case_ID",
    "Department",
    "Intervention_Type",
    "Entry_Channel",
    "Gender",
    "Age",
    "Opening_Date",
    "Closing_Date",
    "Case_Status",
    "Responsible",
]

missing_columns = [col for col in expected_cols if col not in df.columns]
if missing_columns:
    raise ValueError(f"Missing required columns: {missing_columns}")

# Add Excel-like row reference (header is row 1, data starts at row 2)
df["Row"] = df.index + 2

# Backup original values for reporting
orig = df.copy()

# Error collector
errors = []


# =========================
# INITIAL CLEANING
# =========================

text_cols = [
    "Case_ID",
    "Department",
    "Intervention_Type",
    "Entry_Channel",
    "Gender",
    "Case_Status",
    "Responsible",
]

for col in text_cols:
    df[col] = df[col].apply(clean_text)

df["Case_ID"] = df["Case_ID"].astype(str).apply(clean_text)

# Initialize flags
for col in expected_cols:
    df[f"FLAG_{col}"] = "OK"


# =========================
# 1. DUPLICATE CASE IDs
# =========================

duplicate_mask = df.duplicated(subset=["Case_ID"], keep=False)

if duplicate_mask.any():
    for idx, row in df[duplicate_mask].iterrows():
        add_error(
            errors,
            row["Row"],
            row["Case_ID"],
            "Case_ID",
            orig.loc[idx, "Case_ID"],
            "Case_ID must be unique.",
            "Duplicate detected. First occurrence kept.",
        )
        df.loc[idx, "FLAG_Case_ID"] = "DUPLICATE"

    df = df.drop_duplicates(subset=["Case_ID"], keep="first").copy()


# =========================
# 2. DEPARTMENT STANDARDIZATION
# =========================

before_department = df["Department"].copy()
df["Department"] = df["Department"].apply(normalize_department)

department_changed = df[before_department != df["Department"]]

for idx, row in department_changed.iterrows():
    add_error(
        errors,
        row["Row"],
        row["Case_ID"],
        "Department",
        orig.loc[idx, "Department"],
        "Department values must be standardized.",
        f"Normalized to '{row['Department']}'",
    )
    df.loc[idx, "FLAG_Department"] = "CORRECTED"


# =========================
# 3. DATE VALIDATION
# =========================

df["Opening_Date_parsed"] = to_date(df["Opening_Date"])
df["Closing_Date_parsed"] = to_date(df["Closing_Date"])

# Invalid opening date values
invalid_open_mask = df["Opening_Date"].notna() & df["Opening_Date_parsed"].isna()
for idx, row in df[invalid_open_mask].iterrows():
    add_error(
        errors,
        row["Row"],
        row["Case_ID"],
        "Opening_Date",
        orig.loc[idx, "Opening_Date"],
        "Invalid date format.",
        "Set to null",
    )
    df.loc[idx, "FLAG_Opening_Date"] = "ERROR"

# Invalid closing date values
invalid_close_mask = df["Closing_Date"].notna() & df["Closing_Date_parsed"].isna()
for idx, row in df[invalid_close_mask].iterrows():
    add_error(
        errors,
        row["Row"],
        row["Case_ID"],
        "Closing_Date",
        orig.loc[idx, "Closing_Date"],
        "Invalid date format.",
        "Set to null",
    )
    df.loc[idx, "FLAG_Closing_Date"] = "ERROR"

# Replace original date columns with parsed values
df["Opening_Date"] = df["Opening_Date_parsed"]
df["Closing_Date"] = df["Closing_Date_parsed"]

df.drop(columns=["Opening_Date_parsed", "Closing_Date_parsed"], inplace=True)


# =========================
# 4. CASE STATUS CONSISTENCY
# =========================

status_lower = df["Case_Status"].astype(str).str.strip().str.lower()

# Closed case without closing date -> set status to Open
closed_no_date_mask = (status_lower == "cerrado") & (df["Closing_Date"].isna())
for idx, row in df[closed_no_date_mask].iterrows():
    add_error(
        errors,
        row["Row"],
        row["Case_ID"],
        "Case_Status",
        orig.loc[idx, "Case_Status"],
        "Closed cases must have a closing date.",
        "Status changed to 'Abierto'",
    )
    df.loc[idx, "FLAG_Case_Status"] = "CORRECTED"

df.loc[closed_no_date_mask, "Case_Status"] = "Abierto"

# Open case with closing date -> remove closing date
open_with_date_mask = (status_lower == "abierto") & (df["Closing_Date"].notna())
for idx, row in df[open_with_date_mask].iterrows():
    add_error(
        errors,
        row["Row"],
        row["Case_ID"],
        "Closing_Date",
        orig.loc[idx, "Closing_Date"],
        "Open cases should not have a closing date.",
        "Closing date set to null",
    )
    df.loc[idx, "FLAG_Closing_Date"] = "CORRECTED"

df.loc[open_with_date_mask, "Closing_Date"] = pd.NaT


# =========================
# 5. AGE VALIDATION
# =========================

df["Age"] = pd.to_numeric(df["Age"], errors="coerce")

invalid_age_mask = df["Age"].isna()
for idx, row in df[invalid_age_mask].iterrows():
    add_error(
        errors,
        row["Row"],
        row["Case_ID"],
        "Age",
        orig.loc[idx, "Age"],
        "Age must be numeric.",
        "Marked as invalid",
    )
    df.loc[idx, "FLAG_Age"] = "ERROR"

outlier_age_mask = (df["Age"] < 0) | (df["Age"] > 120)
for idx, row in df[outlier_age_mask].iterrows():
    add_error(
        errors,
        row["Row"],
        row["Case_ID"],
        "Age",
        orig.loc[idx, "Age"],
        "Age is outside the expected range (0-120).",
        "Marked as outlier",
    )
    df.loc[idx, "FLAG_Age"] = "OUTLIER"


# =========================
# OUTPUTS
# =========================

errors_df = pd.DataFrame(errors)

df_clean = df[["Row"] + expected_cols].copy()

flag_cols = [f"FLAG_{col}" for col in expected_cols]
df_flagged = df[["Row"] + expected_cols + flag_cols].copy()

df_clean.to_excel(OUT_CLEAN, index=False)
df_flagged.to_excel(OUT_FLAGGED, index=False)
errors_df.to_excel(OUT_ERRORS, index=False)

print("\nProcess completed successfully.")
print("Clean data file:", OUT_CLEAN)
print("Flagged data file:", OUT_FLAGGED)
print("Error report file:", OUT_ERRORS)