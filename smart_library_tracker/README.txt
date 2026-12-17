SMART LIBRARY TRACKER - LOCAL DEMO

1. Install Python 3 if it is not already installed.
   During installation on Windows, tick "Add Python to PATH".

2. Open this folder in VS Code.

3. Open Terminal > New Terminal.

4. (Recommended) Create a virtual environment:
   Windows:
     py -m venv .venv
     .venv\Scripts\activate

   macOS/Linux:
     python3 -m venv .venv
     source .venv/bin/activate

5. Install Flask:
     python -m pip install -r requirements.txt

6. Start the website:
   Windows:
     py app.py

   macOS/Linux:
     python3 app.py

7. Open this address in your browser:
     http://127.0.0.1:5000

The first run creates library.db automatically and inserts sample books.
Use the "Issue demo copy" and "Return demo copy" buttons to test stock changes.
Use the librarian form to add a new book.

IMPORTANT:
- This is a local learning prototype, not a production college library system.
- It has no real student accounts, authentication, QR scanning, or actual reservation workflow yet.
- Do not enter real student personal information.
- Stop the server with Ctrl+C in the VS Code terminal.
