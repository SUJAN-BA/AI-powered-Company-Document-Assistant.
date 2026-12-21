import { useRef, useState } from "react";
import {
  CloudUpload,
  FolderOpen,
  FileText,
  Upload,
  X,
  LoaderCircle,
  CheckCircle,
  AlertCircle,
} from "lucide-react";

import { uploadDocument } from "../api/documents";

const supportedExtensions = [
  "pdf",
  "doc",
  "docx",
  "xls",
  "xlsx",
  "ppt",
  "pptx",
  "txt",
  "csv",
  "md",
  "html",
  "png",
  "jpg",
  "jpeg",
  "bmp",
  "gif",
  "tif",
  "tiff",
  "webp",
  "eml",
];

export default function DocumentUpload({ onUploadSuccess }) {
  const fileInputRef = useRef(null);

  const [file, setFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const handleFileChange = (event) => {
    const selectedFile = event.target.files?.[0];

    setError("");
    setSuccess("");
    setFile(null);

    if (!selectedFile) return;

    const extension = selectedFile.name
      .split(".")
      .pop()
      .toLowerCase();

    if (!supportedExtensions.includes(extension)) {
      setError("This file type is not supported.");
      event.target.value = "";
      return;
    }

    if (selectedFile.size === 0) {
      setError("The selected file is empty.");
      event.target.value = "";
      return;
    }

    setFile(selectedFile);
  };

  const removeFile = () => {
    setFile(null);

    if (fileInputRef.current) {
      fileInputRef.current.value = "";
    }
  };

  const formatFileSize = (bytes) => {
    if (bytes < 1024) {
      return `${bytes} B`;
    }

    if (bytes < 1024 * 1024) {
      return `${(bytes / 1024).toFixed(2)} KB`;
    }

    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  };

  const handleUpload = async () => {
    if (!file || uploading) return;

    setUploading(true);
    setError("");
    setSuccess("");

    try {
      const response = await uploadDocument(file);

      const document = response.data;

      if (document?.processing_status === "failed") {
        setError(
          document.error_message ||
            "Document processing failed."
        );
      } else if (
        document?.processing_status === "completed"
      ) {
        setSuccess(
          "Document uploaded and processed successfully."
        );
      } else {
        setSuccess("Document uploaded successfully.");
      }

      removeFile();

      onUploadSuccess?.(document);
    } catch (err) {
      setError(
        err.response?.data?.message ||
          "Unable to upload the document. Please try again."
      );
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="document-upload">
      <div className="document-upload-header">
        <h2>Upload documents</h2>

        <p>Add documents to your AI knowledge base.</p>
      </div>

      {error && (
        <div className="upload-error" role="alert">
          <AlertCircle size={19} />
          <span>{error}</span>
        </div>
      )}

      {success && (
        <div className="upload-success" role="status">
          <CheckCircle size={19} />
          <span>{success}</span>
        </div>
      )}

      <div className="upload-dropzone">
        <div className="upload-icon">
          <CloudUpload size={42} />
        </div>

        <h3>Select a document to upload</h3>

        <p>PDF, DOCX, TXT, CSV, PNG, JPG, WEBP and more</p>

        <input
          ref={fileInputRef}
          type="file"
          accept={supportedExtensions
            .map((extension) => `.${extension}`)
            .join(",")}
          onChange={handleFileChange}
          disabled={uploading}
          hidden
        />

        <button
          type="button"
          className="browse-files-btn"
          onClick={() => fileInputRef.current?.click()}
          disabled={uploading}
        >
          <FolderOpen size={18} />
          Browse files
        </button>
      </div>

      {file && (
        <div className="selected-file">
          <FileText size={30} />

          <div className="selected-file-details">
            <strong>{file.name}</strong>
            <span>{formatFileSize(file.size)}</span>
          </div>

          <button
            type="button"
            className="remove-file-btn"
            aria-label="Remove selected file"
            onClick={removeFile}
            disabled={uploading}
          >
            <X size={20} />
          </button>
        </div>
      )}

      <button
        type="button"
        className="upload-submit-btn"
        onClick={handleUpload}
        disabled={!file || uploading}
      >
        {uploading ? (
          <>
            <LoaderCircle
              size={20}
              className="spinner"
            />
            Uploading and processing...
          </>
        ) : (
          <>
            <Upload size={20} />
            Upload document
          </>
        )}
      </button>

      <p className="upload-note">
        Documents are processed for AI-powered
        question answering.
      </p>
    </div>
  );
}