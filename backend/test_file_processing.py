#!/usr/bin/env python3
"""
Test script for the enhanced file processing functionality.
This script tests the process_uploaded_files function with different file types.
"""

import os
import tempfile
from notes_processer import process_uploaded_files, detect_file_type

def create_test_files():
    """Create test files for different formats."""
    test_files = {}
    
    # Test TXT file
    txt_content = b"This is a test text file.\nIt contains multiple lines.\nFor testing purposes."
    test_files['test.txt'] = txt_content
    
    # Test CSV file
    csv_content = b"Name,Age,City\nJohn,25,New York\nJane,30,London\nBob,35,Paris"
    test_files['test.csv'] = csv_content
    
    # Test RTF file (basic)
    rtf_content = b"{\\rtf1\\ansi\\deff0 {\\fonttbl {\\f0 Times New Roman;}}\n\\f0\\fs24 This is a test RTF file.\\par\nIt contains formatted text.\\par\n}"
    test_files['test.rtf'] = rtf_content
    
    return test_files

def test_file_processing():
    """Test the file processing functionality."""
    print("Testing enhanced file processing...")
    print("=" * 50)
    
    test_files = create_test_files()
    
    for filename, content in test_files.items():
        print(f"\nTesting: {filename}")
        print("-" * 30)
        
        # Test file type detection
        detected_type = detect_file_type(filename, content)
        print(f"Detected file type: {detected_type}")
        
        # Test text extraction
        extracted_text = process_uploaded_files(filename, content)
        print(f"Extracted text length: {len(extracted_text)}")
        print(f"First 100 chars: {extracted_text[:100]}...")
        
        if extracted_text:
            print("✅ Success")
        else:
            print("❌ Failed to extract text")

def test_error_handling():
    """Test error handling with invalid files."""
    print("\n\nTesting error handling...")
    print("=" * 50)
    
    # Test with unsupported file type
    unsupported_content = b"Some content"
    result = process_uploaded_files("test.xyz", unsupported_content)
    print(f"Unsupported file result: {result}")
    
    # Test with empty content
    result = process_uploaded_files("test.txt", b"")
    print(f"Empty file result: {result}")

if __name__ == "__main__":
    test_file_processing()
    test_error_handling()
    print("\n✅ File processing tests completed!") 