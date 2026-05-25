import sys
import os
import logging
import asyncio
import base64
import subprocess
import tempfile
from typing import Optional, Annotated
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field
from dotenv import load_dotenv

# Load env variables from .env.example
load_dotenv(dotenv_path=".env")

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("app")

def log_error(message: str):
    logger.error(message)

app = FastAPI()

############ 3D Rendering endpoints ############

class Render3DRequest(BaseModel):
    description: Annotated[str, Field(min_length=1, strip_whitespace=True, description="Textual description of the 3D model to render")]

@app.post("/render_3d")
async def render_3d_model(request: Render3DRequest):
    try:
        logger.info(f"Received 3D rendering request")
        import threed_models.generate_model as generate_model
        rendered_model = await asyncio.to_thread(
            generate_model.render_3d_model_from_description,
            request.description,
        )

        scad_code = rendered_model["scad_code"]
        stl_bytes = await asyncio.to_thread(_compile_scad_bytes, scad_code)
        stl_base64 = base64.b64encode(stl_bytes).decode("utf-8")

        return {
            "rendered_model": rendered_model,
            "stl_base64": stl_base64,
        }

    except HTTPException:
        raise
    except Exception as e:
        log_error(f"Error in /render_3d endpoint: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to render 3D model.")


class CompileScadRequest(BaseModel):
    scad_code: Annotated[str, Field(min_length=1, strip_whitespace=True, description="OpenSCAD source code to compile")]

@app.post("/compile_scad")
async def compile_scad(request: CompileScadRequest):
    try:
        stl_bytes = await asyncio.to_thread(_compile_scad_bytes, request.scad_code)
        from fastapi.responses import Response
        return Response(
            content=stl_bytes,
            media_type="model/stl",
            headers={"Content-Disposition": "attachment; filename=model.stl"},
        )
    except HTTPException:
        raise
    except subprocess.TimeoutExpired:
        log_error("OpenSCAD compile timed out")
        raise HTTPException(status_code=504, detail="OpenSCAD compile timed out after 60 seconds.")
    except Exception as e:
        log_error(f"Error in /compile_scad endpoint: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to compile SCAD model.")


# ─── Shared compile helper ────────────────────────────────────────────────────

def _compile_scad_bytes(scad_code: str) -> bytes:
    import platform

    # Snap-installed OpenSCAD on Linux cannot access /tmp (sandbox restriction).
    # Use ~/openscad_tmp instead, which snap can read/write freely.
    if platform.system() == "Linux":
        tmp_base = os.path.expanduser("~/openscad_tmp")
        os.makedirs(tmp_base, exist_ok=True)
    else:
        tmp_base = None

    with tempfile.TemporaryDirectory(dir=tmp_base) as tmpdir:
        scad_path = os.path.join(tmpdir, "model.scad")
        stl_path  = os.path.join(tmpdir, "model.stl")

        with open(scad_path, "w") as f:
            f.write(scad_code)

        cmd = ["openscad", "-o", stl_path, scad_path]

        if platform.system() == "Linux":
            cmd = ["xvfb-run", "-a"] + cmd

        env = os.environ.copy()
        if platform.system() == "Darwin":
            env.pop("DISPLAY", None)
            env["QT_QPA_PLATFORM"] = "offscreen"

        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=120,
            env=env,
        )

        if result.returncode != 0:
            logger.error(f"OpenSCAD stderr: {result.stderr}")
            raise HTTPException(
                status_code=422,
                detail=f"OpenSCAD compile error: {result.stderr.strip()}",
            )

        if not os.path.exists(stl_path) or os.path.getsize(stl_path) == 0:
            raise HTTPException(
                status_code=422,
                detail="OpenSCAD produced no output. Check the SCAD code for geometry errors.",
            )

        with open(stl_path, "rb") as f:
            return f.read()


class StatusResponse(BaseModel):
    status: str
    version: str
    python_version: str
    endpoints: list[str]

@app.get("/health", response_model=StatusResponse)
async def get_status():
    return {
        "status": "online",
        "version": "1.0.0",
        "python_version": sys.version,
        "endpoints": ["/api/status", "/api/greet"]
    }

