import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine

OUTPUT_PATH = Path("data/target_parquet")

def get_engine():
    load_dotenv()
    url = f"postgresql+psycopg://{os.environ['DB_USER']}:{os.environ['DB_PASSWORD']}@{os.environ['DB_HOST']}/{os.environ['DB_NAME']}"
    return create_engine(url)


def load_target(engine) -> pd.DataFrame:
    query = """
        SELECT *
        FROM target 
    """
    df = pd.read_sql(query, engine)
    return df


def clean_types(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    # Tomme strenger blir til NaN, for å unngå feil i senere steg
    df = df.replace("", pd.NA)

    #Datokolonner til datetime. Ugyldige datoer blir til NaT, for å unngå feil i senere steg
    df["start_date"] = pd.to_datetime(df["start_date"], format="%Y%m%d", errors="coerce")

    #Heltallskolonner til int. Ugyldige verdier blir til NaN, for å unngå feil i senere steg
    df["stop_sequence"] = df["stop_sequence"].astype("Int16")
    df["actual_delay"] = df["actual_delay"].astype("Int16")

    #Katergorier: få unike verdier som gjentas mange ganger, for å spare minne. Ugyldige verdier blir til NaN, for å unngå feil i senere steg
    for col in ["route_id", "stop_id", "schedule_relationship"]:
        df[col] = df[col].astype("category")
    return df

def check_data(df: pd.DataFrame) -> None:
    problems = []

    key = ["trip_id", "start_date", "stop_sequence"]
    n_duplicates = df.duplicated(subset=key).sum()
    if n_duplicates > 0:
        problems.append(f"{n_duplicates} duplikater på {key}")

    required_columns = ["trip_id", "route_id", "start_date", "stop_id", "stop_sequence", "actual_delay"]
    missing = df[required_columns].isna().sum()
    for col, n in missing[missing > 0].items(): 
        problems.append(f"{n} mangler i kolonnen {col}")

    out_of_range = (~df["actual_delay"].between(-600, 3600)).sum()
    if out_of_range > 0:
        problems.append(f"{out_of_range} rader med actual_delay utenfor [-600, 3600]")


    if problems:
        raise ValueError("Datasjekk feilet:\n" + "\n".join(problems))


def save(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(path, index=False)


def main():
    engine = get_engine()
    df = load_target(engine)
    df = clean_types(df)
    check_data(df)
    save(df, OUTPUT_PATH)
    print(f"Saved {len(df)} rows to {OUTPUT_PATH}")

if __name__ == "__main__":
    main()