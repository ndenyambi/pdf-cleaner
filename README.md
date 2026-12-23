# PDF Cleaner API

A FastAPI service that transforms unclean scanned PDFs into professional, clean documents using advanced OpenCV image processing.

**Perfect for:** Scanned documents, exam papers, and any image-based PDFs that need cleaning and enhancement.

## Features

✨ **Smart Processing**

- Automatic page orientation correction (0°/90°/180°/270°)
- Perspective correction for skewed scans
- Multi-column detection and splitting
- Intelligent background normalization
- Speckle and noise removal
- Auto-cropping with smart margins

📤 **Easy API**

- Simple file upload via multipart/form-data
- Configurable processing options
- Health check endpoint
- Download endpoint for results

🎯 **Output Quality**

- Pure white backgrounds
- Crisp, clean text
- Professional margins
- Publication-ready PDFs

## Tech Stack

- **Framework:** FastAPI + Uvicorn
- **Image Processing:** OpenCV, NumPy
- **PDF Handling:** pdf2image, img2pdf
- **Runtime:** Python 3.8+

## Prerequisites

### System Dependencies (Ubuntu/Debian)

```bash
sudo apt update
sudo apt install -y poppler-utils python3-venv
```

**Note:** `poppler-utils` is required for pdf2image to render PDF pages.

## Installation

### 1. Clone the Repository

```bash
git clone git@github.com:ndenyambi/pdf-cleaner.git
cd pdf-cleaner
```

### 2. Set Up Virtual Environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install Python Dependencies

```bash
pip install -r requirements.txt
```

## Project Structure

```
pdf-cleaner/
├── app/
│   ├── main.py              # FastAPI application
│   ├── services/
│   │   └── cleaner.py       # PDF processing service
│   └── utils/
│       └── images.py        # Image processing utilities
├── outputs/                 # Generated cleaned PDFs
├── tmp/                     # Temporary working files
└── requirements.txt
```

## Running the API

Start the server:

```bash
uvicorn app.main:app --reload
```

The API will be available at:

- **Base URL:** http://127.0.0.1:8000
- **Swagger Docs:** http://127.0.0.1:8000/docs
- **Health Check:** http://127.0.0.1:8000/health

## API Reference

### Clean PDF Endpoint

**`POST /clean`**

Upload and process a PDF file.

#### Parameters

| Parameter          | Type    | Default  | Description                                     |
| ------------------ | ------- | -------- | ----------------------------------------------- |
| `file`             | File    | Required | PDF file to process (multipart/form-data)       |
| `do_perspective`   | boolean | `true`   | Apply perspective correction                    |
| `auto_upright`     | boolean | `true`   | Auto-rotate pages to upright position           |
| `auto_crop`        | boolean | `true`   | Remove empty margins                            |
| `split_columns`    | boolean | `true`   | Split multi-column pages into separate pages    |
| `target_long_edge` | integer | `2200`   | Target size for longest edge (pixels)           |
| `dpi`              | integer | `260`    | Rendering DPI (higher = better quality, slower) |

#### Example Request (cURL)

```bash
curl -X POST "http://127.0.0.1:8000/clean" \
  -F "file=@/path/to/input.pdf" \
  -F "dpi=260" \
  -F "split_columns=true"
```

#### Example Response

```json
{
  "ok": true,
  "pages": 8,
  "output_file": "/path/to/outputs/cleaned_a1b2c3d4.pdf"
}
```

### Download Endpoint

**`GET /download/{filename}`**

Download a processed PDF file.

```bash
curl -O "http://127.0.0.1:8000/download/cleaned_a1b2c3d4.pdf"
```

### Health Check Endpoint

**`GET /health`**

Check API status.

```bash
curl "http://127.0.0.1:8000/health"
```

## Usage Examples

### Basic Usage (Recommended Settings)

```bash
curl -F "file=@scan.pdf" "http://127.0.0.1:8000/clean"
```

### High-Quality Processing

```bash
curl -F "file=@scan.pdf" \
  "http://127.0.0.1:8000/clean?dpi=300&target_long_edge=2400"
```

### Single Column Document (No Splitting)

```bash
curl -F "file=@scan.pdf" \
  "http://127.0.0.1:8000/clean?split_columns=false"
```

### Already Clean PDF (Minimal Processing)

```bash
curl -F "file=@clean.pdf" \
  "http://127.0.0.1:8000/clean?do_perspective=false&auto_upright=false"
```

## Using Postman

1. Set request type to **POST**
2. Enter URL: `http://127.0.0.1:8000/clean`
3. Go to **Body** tab → select **form-data**
4. Add key `file` with type **File**
5. Select your PDF file
6. (Optional) Add query parameters in the URL
7. Click **Send**
8. Check the `outputs/` directory for your cleaned PDF

## Configuration Guide

### DPI Settings

| DPI  | Quality   | Speed     | Use Case                       |
| ---- | --------- | --------- | ------------------------------ |
| 200  | Good      | Fast      | Quick previews, large batches  |
| 260  | Excellent | Medium    | **Recommended for most cases** |
| 300  | Superior  | Slow      | High-quality publications      |
| 350+ | Maximum   | Very Slow | Special requirements only      |

### Feature Toggles

- **`do_perspective`**: Enable for scanned documents with visible borders/edges. Disable for pre-cropped scans.
- **`auto_upright`**: Enable for mixed-orientation documents. Disable if all pages are already upright.
- **`auto_crop`**: Almost always keep enabled for clean margins.
- **`split_columns`**: Enable for multi-column layouts (question papers, newspapers). Disable for single-column documents.

## Performance Considerations

**Processing Time (typical A4 page at 260 DPI):**

- Base processing: ~3-5 seconds
- With column splitting: +1 second
- With perspective correction: +0.5 seconds

**Memory Usage:**

- Approximately 200-400 MB per page during processing
- Temporary files are cleaned up automatically

## Troubleshooting

### Background Not White Enough

- Increase DPI to 300 or higher
- Ensure original scan quality is adequate
- Check that scan isn't too dark

### Text Appears Broken or Fuzzy

- Reduce DPI slightly (try 240)
- May indicate very thin text in original
- Ensure original scan resolution is sufficient

### Columns Not Splitting

- Verify there's a clear vertical gap (>1.5% of page width)
- Check that document actually has columns
- Try disabling if single-column layout

### Wrong Page Orientation

- Some exotic layouts may confuse auto-detection
- Disable `auto_upright` and manually rotate input PDF
- Submit issue with sample for investigation

### Processing Too Slow

- Reduce DPI (try 220)
- Process in smaller batches
- Consider disabling perspective correction if not needed

## Output Quality

**Input:** Scanned question paper with issues

- Tilted/skewed pages
- Dark, uneven background
- Black spots and speckles
- Excess margins
- 2-column layout

**Output:** Professional PDF

- ✅ All pages perfectly upright
- ✅ Pure white background
- ✅ Clean, crisp black text
- ✅ No artifacts or speckles
- ✅ Consistent, minimal margins
- ✅ Each column as separate page
- ✅ Publication-ready quality

## Notes

- **Best for:** PDFs containing scanned images (not native digital PDFs)
- **Column Detection:** Works best with clear vertical whitespace between columns
- **Orientation:** Handles 0°, 90°, 180°, and 270° rotations automatically
- **File Size:** Output PDFs are typically smaller than inputs due to B&W conversion
- **Temporary Files:** Automatically cleaned up after processing

## Contributing

Issues and pull requests are welcome! Please ensure:

- Code follows existing style
- Test with sample PDFs before submitting
- Include description of changes

## License

[Your License Here]

## Support

For issues or questions, please:

1. Check the troubleshooting section above
2. Review existing GitHub issues
3. Open a new issue with sample PDF if possible

---

Developed by [Nfor Nde Nyambi](https://nde.ndetek.com)

**Made with ❤️ for clean, professional documents**
