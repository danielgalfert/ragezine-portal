from pathlib import Path

def submission_document_filename(document):
    """Use the saved upload name in staff views and downloads."""
    return Path(document.original_filename or document.file.name).name
