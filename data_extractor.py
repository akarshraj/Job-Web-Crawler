import pandas as pd

# Load the Excel file
df = pd.read_excel("_1800+ Talent Acquisition Database.xlsx")

# Filter rows where Column K matches exactly
# Note: Python uses 0-based indexing, so Column K is index 10, or you can use the column name
filtered_df = df[df["Location"] == "Bengaluru, India"]

# Save the extracted records to a new Excel file
filtered_df.to_excel("bengaluru_records.xlsx", index=False)
