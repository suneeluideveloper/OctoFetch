import os
import pandas as pd

def load_history(filename, sheet_name):
    """
    Loads existing data from a specific Excel sheet and returns a set of unique identifiers (Links).
    """
    print(f"Loading history for sheet: {sheet_name} from {filename}")
    if not os.path.exists(filename):
        print(f"File {filename} does not exist. Returning empty set.")
        return set()
    
    try:
        # Check if sheet exists first
        print(f"Opening Excel file {filename}...")
        with pd.ExcelFile(filename) as xls:
            if sheet_name not in xls.sheet_names:
                print(f"Sheet {sheet_name} not found.")
                return set()
            
        print(f"Reading sheet {sheet_name}...")
        df = pd.read_excel(filename, sheet_name=sheet_name)
        if 'Link' in df.columns:
            # Normalize links: strip whitespace and convert to string
            links = set(df['Link'].astype(str).str.strip().tolist())
            print(f"Loaded {len(links)} existing links for {sheet_name}")
            return links
    except Exception as e:
        # File might act weirdly if empty or corrupted
        print(f"Error loading history for {sheet_name}: {e}")
    
    return set()

def save_data(new_data, filename, sheet_name):
    """
    Appends new data to the specific Excel sheet.
    """
    if not new_data:
        return

    df_new = pd.DataFrame(new_data)
    
    if os.path.exists(filename):
        try:
            with pd.ExcelWriter(filename, mode='a', if_sheet_exists='overlay', engine='openpyxl') as writer:
                # Check if sheet exists
                if sheet_name in writer.book.sheetnames:
                    # Read existing to append correctly
                    # Note: mode='a' with if_sheet_exists='overlay' allows writing, but pandas doesn't natively "append" to bottom easily without reading row count
                    # Safer to read existing df, concat, and overwrite the sheet (or replace)
                    start_row = writer.book[sheet_name].max_row
                    # However, read_excel + to_excel is more robust for a simple bot
                    pass 
            
            # Robust approach: Read specific sheet, concat, write back
            # We need to preserve other sheets. 
            # pd.ExcelWriter(mode='a') allows adding sheets or replacing
            
            all_sheets = pd.read_excel(filename, sheet_name=None) # Read all sheets
            
            if sheet_name in all_sheets:
                df_existing = all_sheets[sheet_name]
                df_final = pd.concat([df_existing, df_new], ignore_index=True)
            else:
                df_final = df_new
            
            # Write back all sheets (safest to ensure structure) or use openpyxl to append
            # But writing back all sheets is expensive if file is huge. 
            # Let's try the if_sheet_exists='replace' with ExcelWriter for just this sheet?
            # Creating a new writer in 'a' mode and replacing the sheet is supported in newer pandas
            
            with pd.ExcelWriter(filename, mode='a', if_sheet_exists='replace', engine='openpyxl') as writer:
                df_final.to_excel(writer, sheet_name=sheet_name, index=False)

        except Exception as e:
            print(f"Error appending data to {sheet_name}: {e}")
            # Fallback: if file is corrupted or locked, maybe write to a separate file? 
            # For now, let's just try overwriting if it fails significantly, but 'a' mode is best.
    else:
        # Create new file
        with pd.ExcelWriter(filename, mode='w', engine='openpyxl') as writer:
             df_new.to_excel(writer, sheet_name=sheet_name, index=False)
    
    print(f"Saved {len(new_data)} new records to {filename} (Sheet: {sheet_name})")
