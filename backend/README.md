# AI-Powered Company Document Assistant

## Project Overview

An AI-powered document question-answering application using Retrieval-Augmented Generation (RAG). The system is designed to retrieve relevant information from uploaded company documents and generate accurate, context-aware answers while minimizing hallucinations.

## Core Features

- User registration and authentication
- PDF, DOCX, TXT, and PNG, JPG/JPEG, BMP, GIF, TIFF, and WEBP image uploads
- Document extraction and cleaning
- Text chunking and embedding generation
- Vector similarity search
- AI-powered question answering
- Source references
- Handling questions outside the uploaded document context

<<<<<<< HEAD

| Component | Technology |
|---|---|
| Backend | FastAPI |
| Programming Language | Python 3.11 |
| Database | MongoDB Atlas |
| Vector Database | Qdrant Cloud |
| LLM | Google Gemini |
| Embeddings | Sentence Transformers |
| Document Processing | Unstructured |
| Authentication | JWT |
| Frontend (Planned) | React.js |
| Version Control | Git and GitHub |

## System Workflow

1. User uploads a document.
2. The backend extracts and cleans the document content.
3. Extracted text is divided into meaningful chunks.
4. Embeddings are generated and stored in Qdrant.
5. The user submits a question.
6. Relevant document chunks are retrieved.
7. Gemini generates an answer using the retrieved context.
8. The answer is displayed with source references.

## Backend Setup

For installation, environment configuration, database initialization and API testing, refer to the [Backend Documentation](backend/README.md).

## Evaluation Metrics

- Retrieval Precision
- Answer Accuracy
- Hallucination Rate
- Response Latency

## Development Team

- [Sujan B A](https://github.com/SUJAN-BA)
- [Ayyan Gowda E A](https://github.com/Ayyan-Gowda-EA)

## Project Status

Under active development.

## Security

Database credentials, API keys, environment files and uploaded company documents must not be committed to the repository.