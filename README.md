# Clean Notes App

A modern, lightweight, full-featured Notes application built with Python, Flask, and SQLite. Features an intuitive multi-pane workspace, full-text search, notebooks/folders, tagging, color coding, note pinning, and live Markdown preview.

## Features

- **Clean Multi-Pane UI**: Folder navigation sidebar, filterable note list, and a distraction-free editor with live Markdown preview.
- **Organization**: Group notes by folders/notebooks, assign custom tags, and pin critical notes to the top.
- **Color Coding**: Visual categorization with note accent colors.
- **Fast Search**: Instant search filtering across titles and note contents.
- **Auto & Manual Save**: Responsive editing with live feedback indicators.
- **Zero External Frontend Dependencies**: Pure vanilla JavaScript and modern CSS for high performance and zero build-step overhead.
- **Robust Backend**: SQLite relational database with proper foreign keys and parameterized queries.

## Project Structure

```text
├── main.py                  # Entry point to launch the application
├── notes/
│   ├── __init__.py          # Package initialization
│   ├── db.py                # Database engine & migrations
│   ├── repository.py        # Data access layer for notes and tags
│   ├── app.py               # Flask application factory and REST endpoints
│   ├── templates/
│   │   └── index.html       # Single-page modern UI template
│   └── static/
│       ├── style.css        # Clean UI styles and layout
│       └── app.js           # Client-side reactivity and API integration
├── requirements.txt         # Project dependencies
└── tests/
    └── test_main.py         # Unit and integration test suite
```

## Quickstart

1. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Run the application**:
   ```bash
   python main.py
   ```
   The app will automatically launch at `http://127.0.0.1:5000`.

3. **Run tests**:
   ```bash
   pytest
   ```
