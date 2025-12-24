import os
import subprocess
import zipfile
from flask import Flask, render_template, request, send_file
from werkzeug.utils import secure_filename
from pdf2docx import Converter

app = Flask(__name__)

UPLOAD_FOLDER = "uploads"
OUTPUT_FOLDER = "outputs"

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

ALLOWED_EXTENSIONS = {
    "doc", "docx", "ppt", "pptx", "xls", "xlsx",
    "odt", "ods", "odp", "txt", "xml", "pdf"
}

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


# ---------- ANY DOCUMENT → PDF (LibreOffice) ----------
def convert_to_pdf(input_path):
    subprocess.run(
        [
            "soffice",
            "--headless",
            "--convert-to",
            "pdf",
            input_path,
            "--outdir",
            OUTPUT_FOLDER
        ],
        check=True
    )
    return os.path.join(
        OUTPUT_FOLDER,
        os.path.splitext(os.path.basename(input_path))[0] + ".pdf"
    )


# ---------- PDF → WORD ----------
def pdf_to_word(pdf_path):
    output_docx = os.path.join(
        OUTPUT_FOLDER,
        os.path.splitext(os.path.basename(pdf_path))[0] + ".docx"
    )
    cv = Converter(pdf_path)
    cv.convert(output_docx)
    cv.close()
    return output_docx


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        files = request.files.getlist("file")
        conversion_type = request.form["conversion"]

        output_files = []

        for file in files:
            if not file or not allowed_file(file.filename):
                continue

            filename = secure_filename(file.filename)
            input_path = os.path.join(UPLOAD_FOLDER, filename)
            file.save(input_path)

            try:
                if conversion_type == "to_pdf":
                    output_files.append(convert_to_pdf(input_path))

                elif conversion_type == "pdf_to_word" and filename.lower().endswith(".pdf"):
                    output_files.append(pdf_to_word(input_path))

            except Exception as e:
                print(f"Failed: {filename} -> {e}")

        if not output_files:
            return "No valid files converted"

        # Single file → direct download
        if len(output_files) == 1:
            return send_file(output_files[0], as_attachment=True)

        # Multiple files → ZIP
        zip_path = os.path.join(OUTPUT_FOLDER, "converted_files.zip")
        with zipfile.ZipFile(zip_path, "w") as zipf:
            for f in output_files:
                zipf.write(f, os.path.basename(f))

        return send_file(zip_path, as_attachment=True)

    return render_template("index.html")


if __name__ == "__main__":
    app.run(debug=True)
