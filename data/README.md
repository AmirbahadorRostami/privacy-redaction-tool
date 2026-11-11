# Data boundary

Only reviewed fictional fixtures and deliberate synthetic dataset artifacts belong in Git. Keep raw downloads in ignored `raw/`, private inputs in ignored `private/`, and local scratch data in ignored `local/`.

A03 supplies the development smoke fixture. A04/A05 supply provenance, split validation and annotation tooling. Keep detector inputs separate from gold labels. Do not open held-out labels during development.
