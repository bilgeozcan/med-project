"""FastAPI application package for MedCall-TR.

Exposes the existing medcall_dataset pipeline over HTTP so the Next.js
frontend can consume RAG, dataset, evaluation, and job-runner endpoints.

NOTE: No authentication is implemented. This thesis demo should run locally or
behind a trusted deployment boundary.
"""
