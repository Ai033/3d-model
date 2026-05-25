# 3D Model Generation & Compilation Service

A professional, high-performance FastAPI server designed to generate parametric 3D models (using OpenSCAD) from natural language descriptions and compile OpenSCAD code directly into STL binaries.

---

## Architecture Overview

This service integrates:
1. **Azure OpenAI Service**: Translates natural language descriptions into valid, self-contained parametric OpenSCAD code.
2. **OpenSCAD CLI Compiler**: Automatically compiles generated OpenSCAD geometry (`.scad`) into Standard Tessellation Language (`.stl`) files. It handles sandbox environments (such as Snap on Linux) and runs headless (using offscreen rendering/Xvfb).

---

## Prerequisites

To run this service, you need the following dependencies installed on your system:

### 1. Python 3.8+
Ensure Python is installed and configured on your system.

### 2. OpenSCAD CLI
The server invokes the `openscad` command line tool to build the geometries.
- **macOS**: `brew install --cask openscad` (Ensure `openscad` is on your `$PATH`).
- **Linux**: Install via standard package manager or Snap package. (If using Linux, the server uses `xvfb-run` to run headless).

---

## Environment Setup

Create a `.env` file in the root directory (using `.env.example` as a template) and supply the Azure OpenAI configurations:

```ini
AZURE_OPENAI_API_KEY="your_api_key_here"
AZURE_OPENAI_ENDPOINT="https://your_endpoint.openai.azure.com/"
AZURE_OPENAI_API_VERSION="2024-02-01"
AZURE_OPENAI_CHAT_DEPLOYMENT_NAME="gpt-4.1-mini"
```

### Installation

1. Create a virtual environment:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Run the development server:
   ```bash
   uvicorn app:app --reload
   ```
   The service will be available at `http://127.0.0.1:8000`.

---

## API Documentation

Interactive API documentation (Swagger UI) is automatically hosted at `http://127.0.0.1:8000/docs`.

### 1. Render 3D Model
* **Endpoint**: `POST /render_3d`
* **Description**: Takes a textual description, queries Azure OpenAI to produce the corresponding OpenSCAD code, compiles the code to STL format, and returns the STL base64-encoded.
* **Content-Type**: `application/json`

**Request Body**:
```json
{
  "description": "A 100mm industrial gear with 20 teeth and a 12mm center hole."
}
```

**Response**:
```json
{
  "rendered_model": {
    "scad_code": "// Parametric Gear...\n$fn = 64;\n...",
    "description": "A 100mm industrial gear with 20 teeth and a 12mm center hole."
  },
  "stl_base64": "U1RMIEluZHVzdHJpYWwgR2Vhci..."
}
```

---

### 2. Compile OpenSCAD Code
* **Endpoint**: `POST /compile_scad`
* **Description**: Directly compiles any raw OpenSCAD code block into a downloadable STL binary file.
* **Content-Type**: `application/json`

**Request Body**:
```json
{
  "scad_code": "$fn = 64; color([0.55, 0.57, 0.60]) cylinder(h=20, r=10, center=true);"
}
```

**Response**:
* **Content-Type**: `model/stl`
* **Headers**: `Content-Disposition: attachment; filename=model.stl`
* **Body**: Raw STL binary stream.

---

### 3. Service Health Check
* **Endpoint**: `GET /health`
* **Description**: Returns the operational status of the API, target environment versions, and active routes.

**Response**:
```json
{
  "status": "online",
  "version": "1.0.0",
  "python_version": "3.14.2 (main, Dec 12 2025)",
  "endpoints": [
    "/api/status",
    "/api/greet"
  ]
}
```

---

## Development Notes

### Platform Compatibility
- **macOS**: Configured to run with `QT_QPA_PLATFORM=offscreen` to prevent the GUI version of OpenSCAD from spawning focus-stealing windows during CLI rendering.
- **Linux**: Configured to run within a virtual framebuffer via `xvfb-run` to enable headless OpenGL compilation.
- **Linux (Snap Sandbox)**: Writes temporary output directory to `~/openscad_tmp` instead of `/tmp` to prevent permissions issues caused by Snap's sandboxing mechanism.
