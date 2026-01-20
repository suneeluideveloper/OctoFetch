import openpyxl
import os

file_path = r'd:\First Work\scraper_bot\data\consolidated_data.xlsx'
if os.path.exists(file_path):
    wb = openpyxl.load_workbook(file_path)
    print("Sheets found:", wb.sheetnames)
else:
    print("File not found")
