# Data Cleaning Workbench

A complete educational data-cleaning web application built with **Python, Python string handling, Flask, HTML, CSS, JavaScript and Chart.js**.

The app lets users upload a CSV, apply ordered cleaning rules, inspect data-quality checks, view interactive charts, undo the last cleaning batch, reset the dataset and export a cleaned CSV.

## Features

- Upload CSV files up to 10 MB.
- Load the included sample transaction dataset (12 fictional rows).
- Apply ordered string-cleaning rules to any selected column:
  - Trim leading/trailing whitespace.
  - Collapse repeated spaces.
  - Convert to lowercase, uppercase or title case.
  - Normalize email addresses.
  - Regex find-and-replace.
  - Split and join text values.
  - Remove digits or keep digits only.
  - Normalize repeated punctuation.
- Compare original and cleaned records side by side.
- View a validation report showing blank cells, leading/trailing whitespace and repeated values in each column.
- View three interactive visualizations:
  - Data-quality issues by column.
  - Transaction count by category.
  - Total spending by category.
- Undo the last applied cleaning batch.
- Reset the dataset to the original upload.
- Export the current cleaned dataset as a CSV file.

## Technology stack

| Technology | Project location | Purpose |
|---|---|---|
| Python | `app.py` | CSV processing, validation and data transformations |
| Python string handling | `app.py` | `strip()`, `lower()`, `upper()`, `title()`, `split()`, `join()` and `str()` |
| Regular expressions | `app.py` | Pattern-based cleaning using `re.sub()` |
| Flask | `app.py` | Web server and JSON API endpoints |
| HTML | `templates/index.html` | Page structure, upload form, tables and chart canvases |
| CSS | `static/style.css` | Responsive layout and styling |
| JavaScript | `static/app.js` | Interactive rule builder, API requests, preview, undo and chart updates |
| Chart.js | `templates/index.html` | Bar and doughnut chart visualizations |
| CSV | `data/dirty_transactions.csv` | Sample input dataset |
| Gunicorn | `requirements.txt`, `Procfile` | Production WSGI server for deployment |

## Dataset attributes

The included sample file is `data/dirty_transactions.csv`. It contains 12 fictional transaction records.

| Attribute | Description | Suggested cleaning |
|---|---|---|
| `transaction_id` | Unique transaction reference | Trim whitespace |
| `customer_name` | Customer name | Trim, then title case |
| `email` | Customer email address | Normalize email |
| `merchant` | Merchant/business name | Trim, then title case |
| `category` | Transaction category | Trim, then lowercase |
| `description` | Transaction description | Collapse repeated spaces |
| `city` | City name | Trim, then title case |
| `state` | State abbreviation | Trim, then uppercase |
| `amount` | Transaction amount stored as text | Trim whitespace |
| `transaction_date` | Transaction date | Trim whitespace |
| `notes` | Additional transaction notes | Trim/collapse spaces |

## Run locally (Windows / VS Code)

1. Install Python 3.10 or newer.
2. Download and extract this repository.
3. Open the `data_cleaning_workbench` folder in VS Code.
4. Open the VS Code terminal in that folder.
5. Create a virtual environment:

   ```powershell
   py -m venv .venv
   ```

6. Activate the environment:

   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```

   If PowerShell blocks activation, run this in the same terminal and try again:

   ```powershell
   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
   .\.venv\Scripts\Activate.ps1
   ```

7. Install dependencies:

   ```powershell
   pip install -r requirements.txt
   ```

8. Start the Flask app:

   ```powershell
   python app.py
   ```

9. Open this address in your browser:

   `http://127.0.0.1:5000`

10. Click **Load sample data** or upload your own CSV.

Keep the terminal running while using the local website. Press `Ctrl+C` in the terminal to stop the server.

## Try the project

1. Load the sample dataset.
2. Add a `customer_name` rule: **Trim leading/trailing spaces**.
3. Add another `customer_name` rule: **Convert to Title Case**.
4. Add an `email` rule: **Normalize email**.
5. Add a `city` rule: **Convert to Title Case**.
6. Add a `state` rule: **Convert to UPPERCASE**.
7. Add a `description` rule: **Collapse repeated spaces**.
8. Click **Apply rules**.
9. Compare the original and current data tables.
10. Review the validation report and charts.
11. Test **Undo**, **Reset all**, and **Export cleaned CSV**.

## Push this project to GitHub

This ZIP contains the source-code repository. To publish it:

1. Extract the ZIP.
2. Sign in to GitHub and create a new empty repository named `data-cleaning-workbench`.
3. Do not initialize the GitHub repository with a README if you are using the included README.
4. Open the extracted `data_cleaning_workbench` folder in VS Code.
5. Open the terminal and run:

   ```bash
   git init
   git add .
   git commit -m "Initial commit - Data Cleaning Workbench"
   git branch -M main
   git remote add origin https://github.com/YOUR-USERNAME/data-cleaning-workbench.git
   git push -u origin main
   ```

6. Replace `YOUR-USERNAME` with your actual GitHub username.

You can also upload the extracted project files using GitHub's **Add file → Upload files** option. Upload the contents of the project folder, not the ZIP as a single file, if you want GitHub to display the source code.

## Deploy the Flask app (optional)

GitHub is the source-code host; GitHub Pages does not execute a Python Flask backend. To make the complete application accessible online, deploy the repository to a Python hosting service such as Render:

1. Push the project to GitHub.
2. Sign in to Render and create a new **Web Service**.
3. Connect the GitHub repository.
4. Set the build command to:

   ```bash
   pip install -r requirements.txt
   ```

5. Set the start command to:

   ```bash
   gunicorn app:app
   ```

6. Deploy. The included `render.yaml` and `Procfile` provide matching configuration hints.

The `/health` route can be used as a deployment health check.

## Important limitations

- This is an educational prototype. The current backend keeps one dataset in server-process memory. Multiple visitors using the same running instance can overwrite each other's workspace. Add per-user sessions/storage before using it as a public multi-user application.
- The app processes CSV files, not Excel `.xlsx` workbooks.
- Chart.js is loaded from a CDN, so the browser needs internet access to render charts.
- Repeated values are counted within each individual column. Repeated values are not automatically errors; repeated category names, for example, can be valid.
- The spending chart groups values by the `category` column and includes amounts that can be parsed as numbers.
- Do not upload confidential, personal, financial or legally sensitive data to a public demo deployment.

## Project structure

```text
data_cleaning_workbench/
├── app.py
├── requirements.txt
├── Procfile
├── render.yaml
├── .gitignore
├── .env.example
├── README.md
├── data/
│   └── dirty_transactions.csv
├── templates/
│   └── index.html
├── static/
│   ├── app.js
│   └── style.css
└── tests/
    └── test_app.py
```

## Run tests

After installing dependencies, run:

```bash
python -m unittest discover -s tests -v
```

## License

This project is provided for educational use. Add a license file if you want to specify permissions for reuse and redistribution.
