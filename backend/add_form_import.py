#!/usr/bin/env python3
"""
Script to add Form import to main.py
"""
import re

def add_form_import():
    """Add Form import to main.py"""
    main_py_path = "main.py"
    
    # Read the file
    with open(main_py_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Replace the import line
    pattern = r'from fastapi import FastAPI, HTTPException, UploadFile, File, Request, Depends'
    replacement = 'from fastapi import FastAPI, HTTPException, UploadFile, File, Request, Depends, Form'
    
    new_content = re.sub(pattern, replacement, content)
    
    # Write the file back
    with open(main_py_path, 'w', encoding='utf-8') as f:
        f.write(new_content)
    
    print("Added Form import to main.py")

if __name__ == "__main__":
    add_form_import()

