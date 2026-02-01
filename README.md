# PDF Cleaner API (CamScanner-like)

A small FastAPI service that takes an **unclean PDF** (typically scanned pages inside a PDF), cleans each page using OpenCV, and rebuilds a new **clean PDF** output.

This project:

- Converts PDF pages into images (via Poppler + pdf2image)
- Cleans pages (contrast, background normalization, thresholding, etc.)
- Rebuilds the final PDF from processed images
- Exposes an HTTP API endpoint to upload the input PDF and save the output

> ✅ Great for scanned documents and exam papers (image-based PDFs).

---

## Features

- Upload PDF via `multipart/form-data`
- Outputs a cleaned PDF saved in `outputs/`
- Modes:
  - `bw`: black & white "scanner look"
  - `gray`: grayscale
  - `color`: improved color rendering

---

## Tech Stack

- Python 3
- FastAPI + Uvicorn
- OpenCV (image processing)
- `pdf2image` (PDF → images)
- `img2pdf` (images → PDF)

---

## Project Structure

```txt
pdf-cleaner/
  app/
    main.py
    services/
      cleaner.py
    utils/
      images.py
  outputs/   # generated cleaned PDFs
  tmp/       # temporary files
  requirements.txt
```

````

---

## Prerequisites (Ubuntu)

### 1) System dependency: Poppler

`pdf2image` uses Poppler to render PDF pages.

```bash
sudo apt update
sudo apt install -y poppler-utils
```

---

## Setup

### 1) Clone repo

```bash
git clone git@github.com:xinodeprinz/pdf-cleaner.git
cd pdf-cleaner
```

### 2) Create virtual environment

If `python3 -m venv` fails on Ubuntu, install venv support:

```bash
sudo apt install -y python3-venv
```

Then:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3) Install dependencies

```bash
pip install -r requirements.txt
```

---

## Run the API

From the project root:

```bash
uvicorn app.main:app --reload
```

The API will be available at:

- [http://127.0.0.1:8000](http://127.0.0.1:8000)
- Swagger docs: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

---

## API Usage

### Endpoint

`POST /clean`

- Content-Type: `multipart/form-data`
- Form field name: `file` (must be a `.pdf`)

### Query Parameters

| Param         | Type   | Default | Notes                                                     |
| ------------- | ------ | ------- | --------------------------------------------------------- |
| `mode`        | string | `bw`    | `bw`, `gray`, `color`                                     |
| `dpi`         | int    | `220`   | Higher = better quality but slower (120–400)              |
| `perspective` | bool   | `true`  | Attempts page boundary detection & perspective correction |
| `deskew`      | bool   | `true`  | Attempts to deskew tilted pages                           |

---

## Test with cURL

Example (best scan-like output):

```bash
curl -F "file=@/path/to/input.pdf" "http://127.0.0.1:8000/clean?mode=bw&dpi=240&perspective=true&deskew=true"
```

Response example:

```json
{
  "ok": true,
  "pages": 5,
  "output_file": "/home/you/pdf-cleaner/outputs/cleaned_<id>.pdf"
}
```

The cleaned PDF will be saved in `outputs/`.

---

## Test with Postman

1. Method: `POST`
2. URL: `http://127.0.0.1:8000/clean?mode=bw&dpi=240`
3. Body → `form-data`
   - Key: `file`
   - Type: `File`
   - Select a PDF

4. Send

Check `outputs/` for the generated PDF.

---

## Notes & Tips

- This project works best for PDFs that contain scanned images.
- Increasing DPI improves clarity but increases CPU time and memory usage.
- If perspective correction produces wrong crops, set `perspective=false`.
````
