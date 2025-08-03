#!/usr/bin/env python3
"""
Test script for the upload notes endpoint.
This demonstrates how to properly send files to the /api/upload_notes endpoint.
"""

import requests
import os
import tempfile

def create_test_files():
    """Create test files for upload testing."""
    test_files = {}
    
    # Test TXT file
    txt_content = "This is a test text file.\nIt contains multiple lines.\nFor testing purposes."
    test_files['test.txt'] = txt_content
    
    # Test CSV file
    csv_content = "Name,Age,City\nJohn,25,New York\nJane,30,London\nBob,35,Paris"
    test_files['test.csv'] = csv_content
    
    return test_files

def test_upload_endpoint():
    """Test the upload notes endpoint."""
    url = "http://localhost:8000/api/upload_notes"
    
    # Create test files
    test_files = create_test_files()
    
    # Prepare files for upload
    files = []
    for filename, content in test_files.items():
        # Create temporary file
        with tempfile.NamedTemporaryFile(mode='w', suffix=os.path.splitext(filename)[1], delete=False) as tmp:
            tmp.write(content)
            tmp_path = tmp.name
        
        # Add file to upload list
        with open(tmp_path, 'rb') as f:
            files.append(('files', (filename, f.read(), 'text/plain')))
        
        # Clean up temp file
        os.unlink(tmp_path)
    
    try:
        print(f"Uploading {len(files)} files to {url}")
        print("Files to upload:", [f[1][0] for f in files])
        
        # Make the request
        response = requests.post(url, files=files)
        
        print(f"Status Code: {response.status_code}")
        print(f"Response Headers: {dict(response.headers)}")
        
        if response.status_code == 200:
            result = response.json()
            print("✅ Success!")
            print(f"Total files: {result.get('total_files')}")
            print(f"Successful files: {result.get('successful_files')}")
            print(f"Combined text length: {len(result.get('text', ''))}")
            print("\nProcessing results:")
            for result_item in result.get('processing_results', []):
                print(f"  - {result_item['filename']}: {result_item['status']} - {result_item['message']}")
        else:
            print("❌ Error!")
            print(f"Response: {response.text}")
            
    except Exception as e:
        print(f"❌ Exception occurred: {e}")

def test_single_file_upload():
    """Test uploading a single file."""
    url = "http://localhost:8000/api/upload_notes"
    
    # Create a simple test file
    content = "This is a single test file for upload testing."
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as tmp:
        tmp.write(content)
        tmp_path = tmp.name
    
    try:
        with open(tmp_path, 'rb') as f:
            files = [('files', ('single_test.txt', f.read(), 'text/plain'))]
        
        print(f"Uploading single file to {url}")
        
        response = requests.post(url, files=files)
        
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print("✅ Success!")
            print(f"Text extracted: {result.get('text', '')[:100]}...")
        else:
            print("❌ Error!")
            print(f"Response: {response.text}")
            
    except Exception as e:
        print(f"❌ Exception occurred: {e}")
    finally:
        # Clean up
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)

if __name__ == "__main__":
    print("Testing upload notes endpoint...")
    print("=" * 50)
    
    # Test single file upload first
    print("\n1. Testing single file upload:")
    test_single_file_upload()
    
    # Test multiple file upload
    print("\n2. Testing multiple file upload:")
    test_upload_endpoint()
    
    print("\n✅ Upload endpoint tests completed!") 