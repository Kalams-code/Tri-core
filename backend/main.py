"""FastAPI backend server for the Tri-Core Multi-Language Compiler."""

from io import BytesIO
from pathlib import Path
import re
from zipfile import ZIP_DEFLATED, ZipFile
from typing import Literal
from fastapi import FastAPI, Response
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from compiler.pipeline import compile_and_run
from examples import EXAMPLES

app = FastAPI(
    title="Tri-Core Compiler API",
    description="Multi-language (C, C++, Java) compiler implementing all 6 compiler construction phases.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class CompileRequest(BaseModel):
    language: Literal["c", "cpp", "java"] = "c"
    source: str = Field(..., min_length=1, max_length=100_000)
    optimize: bool = True
    stdin: str = ""


class ProjectFile(BaseModel):
    name: str = Field(..., min_length=1, max_length=128)
    source: str = Field(..., max_length=100_000)


class ProjectDownloadRequest(BaseModel):
    language: Literal["c", "cpp", "java"]
    project_name: str = Field(default="project", max_length=80)
    files: list[ProjectFile] = Field(..., min_length=1, max_length=100)


def build_project_archive(req: ProjectDownloadRequest) -> tuple[bytes, str]:
    """Build the phase-oriented compiler ZIP using the native phase sources."""

    def safe_component(value: str, fallback: str) -> str:
        safe = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "-", value).strip(" .")
        return safe[:100] or fallback

    folder_name = safe_component(req.project_name, "project")
    archive_buffer = BytesIO()
    with ZipFile(archive_buffer, "w", compression=ZIP_DEFLATED) as archive:
        scaffold_files = {
            "Makefile": "CC = gcc\nCFLAGS = -Wall -Wextra -std=c11 -g -Isrc/ast -Isrc/symbol_table -Isrc/semantic -Isrc/codegen\n\nSOURCES = src/main.c src/ast/ast.c src/symbol_table/symtab.c src/semantic/semantic.c src/codegen/tac.c\nTARGET = compiler\n\nall: $(TARGET)\n\n$(TARGET): $(SOURCES)\n\t$(CC) $(CFLAGS) -o $(TARGET) $(SOURCES)\n\nclean:\n\t$(RM) $(TARGET)\n\n.PHONY: all clean\n",
            "src/main.c": "#include <stdio.h>\n\nint main(void) {\n    puts(\"Compiler project scaffold: implement the compiler phases here.\");\n    return 0;\n}\n",
        }
        for relative_path, contents in scaffold_files.items():
            archive.writestr(f"{folder_name}/{relative_path}", contents)

        phase_sources = {
            "src/lexer/lexer.l": "lexer.l",
            "src/parser/parser.y": "parser.y",
            "src/ast/ast.h": "ast.h",
            "src/ast/ast.c": "ast.c",
            "src/symbol_table/symtab.h": "symtab.h",
            "src/symbol_table/symtab.c": "symtab.c",
            "src/semantic/semantic.h": "semantic.h",
            "src/semantic/semantic.c": "semantic.c",
            "src/codegen/tac.h": "tac.h",
            "src/codegen/tac.c": "tac.c",
        }
        phases_dir = Path(__file__).resolve().parent / "compiler" / "phases"
        for archive_path, source_name in phase_sources.items():
            archive.writestr(f"{folder_name}/{archive_path}", (phases_dir / source_name).read_text(encoding="utf-8"))

        for index, project_file in enumerate(req.files, start=1):
            archive.writestr(f"{folder_name}/tests/valid{index}.mc", project_file.source)

    return archive_buffer.getvalue(), f"{folder_name}.zip"


@app.get("/api/health")
def health_check() -> dict:
    return {"status": "ok", "compiler": "Tri-Core", "languages": ["c", "cpp", "java"]}


@app.get("/api/examples")
def get_examples() -> dict:
    return EXAMPLES


@app.post("/api/compile")
def compile_code(req: CompileRequest) -> dict:
    return compile_and_run(
        source_code=req.source,
        language=req.language,
        optimize=req.optimize,
        stdin=req.stdin,
    )


@app.post("/api/download-project")
def download_project(req: ProjectDownloadRequest) -> Response:
    archive_bytes, archive_name = build_project_archive(req)
    return Response(
        content=archive_bytes,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{archive_name}"'},
    )


FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
if FRONTEND_DIR.exists():
    @app.get("/", include_in_schema=False)
    def serve_dashboard() -> FileResponse:
        return FileResponse(FRONTEND_DIR / "dashboard.html")

    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
