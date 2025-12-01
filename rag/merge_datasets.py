import os
import pandas as pd

# 📌 CHANGE THIS TO YOUR DATASET FOLDER PATH
DATASET_FOLDER = r"D:\HEALTHAI\BACKEND\rag\RAG_datasets"

# 📌 Output file
OUTPUT_FILE = os.path.join(DATASET_FOLDER, "final_corpus.csv")

def extract_text_columns(df):
    """
    Automatically extract columns that contain relevant text:
    symptoms, disease, treatment, description, precautions, severity, diet, etc.
    """
    text_cols = []
    for col in df.columns:
        col_lower = col.lower()
        if any(keyword in col_lower for keyword in [
            "symptom", "disease", "treatment", "precaution",
            "description", "notes", "summary", "diet",
            "severity", "cause", "advice", "medical", "transcription"
        ]):
            text_cols.append(col)

    # If no text columns found, use all object/string columns
    if not text_cols:
        text_cols = df.select_dtypes(include=["object"]).columns.tolist()

    return df[text_cols]


def clean_text(text):
    """Basic cleaning of text fields."""
    if pd.isna(text):
        return ""
    text = str(text)
    text = text.replace("\n", " ").replace("\r", " ")
    text = " ".join(text.split())  # normalize spaces
    return text.strip()


def merge_all_csv(dataset_folder):
    print("🔍 Scanning folder for CSV files...\n")

    all_files = [
        f for f in os.listdir(dataset_folder)
        if f.endswith(".csv") and f != "final_corpus.csv"
    ]

    if not all_files:
        print("❌ No CSV files found!")
        return

    merged_rows = []

    for file in all_files:
        file_path = os.path.join(dataset_folder, file)
        print(f"📄 Processing: {file}")

        try:
            df = pd.read_csv(file_path, encoding="utf-8", on_bad_lines="skip")
        except:
            df = pd.read_csv(file_path, encoding="latin1", on_bad_lines="skip")

        # Extract text columns
        df_text = extract_text_columns(df)

        # Clean text
        df_text = df_text.applymap(clean_text)

        # Combine all text columns into one field
        df_text["combined_text"] = df_text.apply(
            lambda row: " | ".join([str(v) for v in row.values if v]), axis=1
        )

        merged_rows.extend(df_text["combined_text"].tolist())

    print("\n🧹 Removing duplicates...")
    unique_texts = list(set(merged_rows))

    print(f"📊 Total final rows: {len(unique_texts)}")

    # Save final file
    final_df = pd.DataFrame({"text": unique_texts})
    final_df.to_csv(OUTPUT_FILE, index=False, encoding="utf-8")

    print(f"\n✅ MERGED SUCCESSFULLY!")
    print(f"📁 Saved as: {OUTPUT_FILE}")


# 🚀 RUN
merge_all_csv(DATASET_FOLDER)
