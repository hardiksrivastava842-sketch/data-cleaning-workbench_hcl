import csv
import io
import os
import re

from flask import Flask, jsonify, render_template, request, send_file
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # 10 MB upload limit
ALLOWED_EXTENSIONS = {"csv"}

# Educational prototype: one in-memory workspace per running server process.
# Do not use this global workspace for a public multi-user production service.
ORIGINAL_ROWS = []
CURRENT_ROWS = []
COLUMNS = []


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def read_csv_stream(stream):
    """Read a UTF-8/UTF-8-BOM CSV and return normalized headers and rows."""
    raw = stream.read()
    if isinstance(raw, str):
        content = raw
    else:
        content = raw.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(content))
    if not reader.fieldnames:
        raise ValueError("The CSV file must contain a header row.")

    original_headers = reader.fieldnames
    headers = [str(header or "").strip() for header in original_headers]
    if any(not header for header in headers):
        raise ValueError("Column names cannot be empty.")
    if len(set(headers)) != len(headers):
        raise ValueError("Column names must be unique after trimming spaces.")

    rows = []
    for raw_row in reader:
        row = {}
        for original, normalized in zip(original_headers, headers):
            value = raw_row.get(original, "")
            row[normalized] = "" if value is None else str(value)
        # Ignore completely empty trailing lines.
        if any(value.strip() for value in row.values()):
            rows.append(row)
    if not rows:
        raise ValueError("The CSV contains a header but no data rows.")
    return headers, rows


def clean_value(value, rule):
    """Apply a selected Python string-handling operation to one cell."""
    value = "" if value is None else str(value)
    operation = rule.get("operation", "")

    if operation == "strip":
        return value.strip()
    if operation == "lower":
        return value.lower()
    if operation == "upper":
        return value.upper()
    if operation == "title":
        return value.title()
    if operation == "collapse_spaces":
        return re.sub(r"\s+", " ", value).strip()
    if operation == "regex_replace":
        pattern = rule.get("pattern", "")
        if not pattern:
            raise ValueError("Regex pattern cannot be empty.")
        return re.sub(pattern, rule.get("replacement", ""), value)
    if operation == "split_join":
        delimiter = rule.get("delimiter", ",")
        join_with = rule.get("join_with", " ")
        if delimiter == "":
            raise ValueError("Split delimiter cannot be empty.")
        return join_with.join(part.strip() for part in value.split(delimiter) if part.strip())
    if operation == "remove_digits":
        return re.sub(r"\d+", "", value)
    if operation == "keep_digits":
        return re.sub(r"\D+", "", value)
    if operation == "normalize_email":
        return value.strip().lower()
    if operation == "remove_extra_punctuation":
        return re.sub(r"[!?.,;:]{2,}", ".", value)

    raise ValueError(f"Unsupported cleaning operation: {operation}")


def apply_rules(rows, rules):
    if not isinstance(rules, list):
        raise ValueError("Rules must be provided as a list.")

    cleaned = [dict(row) for row in rows]
    for rule in rules:
        if not isinstance(rule, dict):
            raise ValueError("Each cleaning rule must be an object.")
        column = rule.get("column")
        if column not in COLUMNS:
            raise ValueError(f"Unknown column: {column}")
        for row in cleaned:
            row[column] = clean_value(row.get(column, ""), rule)
    return cleaned


def make_report(rows, columns):
    report = []
    for column in columns:
        values = [str(row.get(column, "")) for row in rows]
        report.append({
            "column": column,
            "blank_cells": sum(1 for value in values if not value.strip()),
            "leading_trailing_spaces": sum(1 for value in values if value != value.strip()),
            "repeated_values": len(values) - len(set(values)),
        })
    return report


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/health")
def health():
    return jsonify(status="ok", application="Data Cleaning Workbench")


@app.route("/api/upload", methods=["POST"])
def upload():
    global ORIGINAL_ROWS, CURRENT_ROWS, COLUMNS

    uploaded_file = request.files.get("file")
    if not uploaded_file or not uploaded_file.filename:
        return jsonify(error="Choose a CSV file first."), 400
    if not allowed_file(uploaded_file.filename):
        return jsonify(error="Only .csv files are supported."), 400

    try:
        columns, rows = read_csv_stream(uploaded_file.stream)
        COLUMNS = columns
        ORIGINAL_ROWS = [dict(row) for row in rows]
        CURRENT_ROWS = [dict(row) for row in rows]
        return jsonify(
            filename=secure_filename(uploaded_file.filename),
            columns=COLUMNS,
            rows=CURRENT_ROWS,
            count=len(CURRENT_ROWS),
            message="CSV uploaded successfully.",
        )
    except (UnicodeDecodeError, csv.Error, ValueError) as exc:
        return jsonify(error=str(exc)), 400


@app.route("/api/sample", methods=["GET"])
def sample():
    global ORIGINAL_ROWS, CURRENT_ROWS, COLUMNS

    sample_path = os.path.join(app.root_path, "data", "dirty_transactions.csv")
    try:
        with open(sample_path, "rb") as sample_file:
            columns, rows = read_csv_stream(sample_file)
    except (OSError, UnicodeDecodeError, csv.Error, ValueError) as exc:
        return jsonify(error=f"Could not load sample dataset: {exc}"), 500

    COLUMNS = columns
    ORIGINAL_ROWS = [dict(row) for row in rows]
    CURRENT_ROWS = [dict(row) for row in rows]
    return jsonify(
        columns=COLUMNS,
        rows=CURRENT_ROWS,
        count=len(CURRENT_ROWS),
        filename="dirty_transactions.csv",
        message="Sample dataset loaded.",
    )


@app.route("/api/clean", methods=["POST"])
def clean():
    global CURRENT_ROWS

    if not CURRENT_ROWS:
        return jsonify(error="Upload a CSV or load the sample dataset first."), 400
    payload = request.get_json(silent=True) or {}
    try:
        cleaned_rows = apply_rules(CURRENT_ROWS, payload.get("rules", []))
        CURRENT_ROWS = cleaned_rows
        return jsonify(
            rows=CURRENT_ROWS,
            columns=COLUMNS,
            report=make_report(CURRENT_ROWS, COLUMNS),
            message=f"Applied {len(payload.get('rules', []))} cleaning rule(s).",
        )
    except (ValueError, re.error) as exc:
        return jsonify(error=str(exc)), 400


@app.route("/api/restore", methods=["POST"])
def restore():
    global CURRENT_ROWS

    if not ORIGINAL_ROWS:
        return jsonify(error="Load a dataset before using undo."), 400
    payload = request.get_json(silent=True) or {}
    rows = payload.get("rows")
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        return jsonify(error="Invalid restore data."), 400
    CURRENT_ROWS = [
        {column: str(row.get(column, "")) for column in COLUMNS}
        for row in rows
    ]
    return jsonify(
        rows=CURRENT_ROWS,
        columns=COLUMNS,
        report=make_report(CURRENT_ROWS, COLUMNS),
        message="Previous version restored.",
    )


@app.route("/api/reset", methods=["POST"])
def reset():
    global CURRENT_ROWS
    CURRENT_ROWS = [dict(row) for row in ORIGINAL_ROWS]
    return jsonify(
        rows=CURRENT_ROWS,
        columns=COLUMNS,
        report=make_report(CURRENT_ROWS, COLUMNS),
        message="Dataset reset to the original upload.",
    )


@app.route("/api/report", methods=["GET"])
def report():
    return jsonify(report=make_report(CURRENT_ROWS, COLUMNS), count=len(CURRENT_ROWS))


@app.route("/api/export", methods=["GET"])
def export():
    if not CURRENT_ROWS:
        return jsonify(error="There is no data to export."), 400

    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=COLUMNS, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(CURRENT_ROWS)
    memory_file = io.BytesIO(output.getvalue().encode("utf-8-sig"))
    memory_file.seek(0)
    return send_file(
        memory_file,
        mimetype="text/csv",
        as_attachment=True,
        download_name="cleaned_transactions.csv",
    )


@app.errorhandler(413)
def file_too_large(_error):
    return jsonify(error="File is too large. Maximum upload size is 10 MB."), 413


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    debug = os.environ.get("FLASK_DEBUG", "0") == "1"
    app.run(host="0.0.0.0", port=port, debug=debug)
