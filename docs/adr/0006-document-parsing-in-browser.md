# 0006. Résumés and certificates are parsed in the browser

- Status: Accepted
- Date: 2026-12-07

## Context
Résumé and certificate files are read in the browser today (pdfjs-dist, mammoth), and the in-app privacy notice tells users that files never leave their device. Uploading files would bring LGPD obligations for storing personal documents.

## Decision
- Keep file parsing in the browser. Only the **extracted text** (and file metadata) is sent to the API when analysis moves server-side.
- The API does not accept or store original document files.

## Consequences
- The privacy notice stays true; it must be updated to say extracted text is sent for analysis when logged in.
- Scanned PDFs without text remain unsupported (same as today).
