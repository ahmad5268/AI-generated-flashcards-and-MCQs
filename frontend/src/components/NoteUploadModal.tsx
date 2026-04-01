import React, { useState, useCallback } from 'react';
import { useDropzone } from 'react-dropzone';
import { useAuth } from '../contexts/AuthContext';
import { toast } from 'sonner';
import { UploadCloud, File as FileIcon, X, LoaderCircle } from 'lucide-react';

interface NoteUploadModalProps {
  isOpen: boolean;
  onClose: () => void;
  onUploadComplete: (text: string) => void;
}

const NoteUploadModal: React.FC<NoteUploadModalProps> = ({ isOpen, onClose, onUploadComplete }) => {
  const { session } = useAuth();
  const [files, setFiles] = useState<File[]>([]);
  const [isUploading, setIsUploading] = useState(false);

  const onDrop = useCallback((acceptedFiles: File[]) => {
    setFiles(prevFiles => [...prevFiles, ...acceptedFiles]);
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'application/pdf': ['.pdf'],
      'application/vnd.openxmlformats-officedocument.wordprocessingml.document': ['.docx'],
      'application/msword': ['.doc'],
      'application/vnd.openxmlformats-officedocument.presentationml.presentation': ['.pptx'],
      'text/plain': ['.txt'],
    },
  });

  const removeFile = (fileName: string) => {
    setFiles(files.filter(file => file.name !== fileName));
  };

  const handleUpload = async () => {
    if (files.length === 0) {
      toast.warning('Please select at least one file to upload.');
      return;
    }
    if (!session) {
      toast.error('You must be logged in to upload files.');
      return;
    }

    setIsUploading(true);
    const formData = new FormData();
    files.forEach(file => {
      formData.append('files', file);
    });

    try {
      const response = await fetch('/api/upload_notes', {
        method: 'POST',
        headers: {
          Authorization: `Bearer ${session.access_token}`,
        },
        body: formData,
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.detail || 'File upload failed.');
      }

      const result = await response.json();
      onUploadComplete(result.combined_text);
      setFiles([]); // Clear files on success
    } catch (error: any) {
      console.error('Upload error:', error);
      toast.error(`Upload failed: ${error.message}`);
    } finally {
      setIsUploading(false);
    }
  };

  if (!isOpen) return null;

  return (
    <div className="modal show d-block" tabIndex={-1} style={{ backgroundColor: 'rgba(0,0,0,0.5)' }}>
      <div className="modal-dialog modal-dialog-centered">
        <div className="modal-content">
          <div className="modal-header">
            <h5 className="modal-title">Upload Your Notes</h5>
            <button type="button" className="btn-close" onClick={onClose}></button>
          </div>
          <div className="modal-body">
            <div {...getRootProps()} className={`dropzone ${isDragActive ? 'active' : ''}`}>
              <input {...getInputProps()} />
              <UploadCloud size={48} className="mb-3 text-muted" />
              <p>Drag & drop files here, or click to select</p>
              <em className="text-muted small">(.pdf, .docx, .pptx, .txt)</em>
            </div>
            {files.length > 0 && (
              <div className="mt-3">
                <h6>Selected files:</h6>
                <ul className="list-group">
                  {files.map(file => (
                    <li key={file.name} className="list-group-item d-flex justify-content-between align-items-center">
                      <span><FileIcon size={16} className="me-2" />{file.name}</span>
                      <button className="btn btn-sm btn-outline-danger" onClick={() => removeFile(file.name)}><X size={16} /></button>
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>
          <div className="modal-footer">
            <button type="button" className="btn btn-secondary" onClick={onClose}>Cancel</button>
            <button type="button" className="btn btn-primary" onClick={handleUpload} disabled={isUploading || files.length === 0}>
              {isUploading ? <><LoaderCircle className="spinner-border spinner-border-sm me-2" /> Processing...</> : 'Upload and Process'}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

export default NoteUploadModal;
