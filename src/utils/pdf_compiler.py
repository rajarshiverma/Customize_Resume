"""
PDF Compiler Utility for LaTeX Resumes

Handles compilation of LaTeX files to PDF with proper error handling.
"""

import subprocess
import os
import logging
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


class PDFCompilationError(Exception):
    """Raised when PDF compilation fails."""
    pass


def check_latex_installation() -> bool:
    """
    Check if pdflatex is installed and available.

    Returns:
        bool: True if pdflatex is available, False otherwise
    """
    try:
        result = subprocess.run(
            ['pdflatex', '--version'],
            capture_output=True,
            text=True,
            timeout=5
        )
        return result.returncode == 0
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return False


def get_latex_installation_instructions() -> str:
    """
    Get platform-specific installation instructions for LaTeX.

    Returns:
        str: Installation instructions
    """
    import platform
    system = platform.system()

    instructions = {
        'Windows': """
LaTeX is not installed. To install:

Option 1: MiKTeX (Recommended for Windows)
1. Download from: https://miktex.org/download
2. Run the installer
3. Restart your terminal after installation

Option 2: TeX Live
1. Download from: https://www.tug.org/texlive/acquire-netinstall.html
2. Run install-tl-windows.exe
3. Restart your terminal after installation

After installation, verify by running: pdflatex --version
""",
        'Darwin': """
LaTeX is not installed. To install:

Option 1: MacTeX (Recommended for macOS)
1. Download from: https://www.tug.org/mactex/
2. Run the installer
3. Restart your terminal

Option 2: Using Homebrew
Run: brew install --cask mactex

After installation, verify by running: pdflatex --version
""",
        'Linux': """
LaTeX is not installed. To install:

Ubuntu/Debian:
    sudo apt-get update
    sudo apt-get install texlive-latex-base texlive-fonts-recommended texlive-latex-extra

Fedora:
    sudo dnf install texlive-scheme-basic

Arch:
    sudo pacman -S texlive-core

After installation, verify by running: pdflatex --version
"""
    }

    return instructions.get(system, instructions['Linux'])


def compile_latex_to_pdf(
    tex_file: Path,
    output_dir: Optional[Path] = None,
    cleanup: bool = True
) -> Path:
    """
    Compile a LaTeX file to PDF.

    Args:
        tex_file: Path to the .tex file
        output_dir: Directory for output files (default: same as tex_file)
        cleanup: Whether to remove auxiliary files after compilation

    Returns:
        Path: Path to the generated PDF file

    Raises:
        PDFCompilationError: If compilation fails
    """
    # Check if pdflatex is available
    if not check_latex_installation():
        instructions = get_latex_installation_instructions()
        raise PDFCompilationError(
            f"pdflatex is not installed.\n\n{instructions}"
        )

    # Validate input file
    tex_file = Path(tex_file)
    if not tex_file.exists():
        raise PDFCompilationError(f"LaTeX file not found: {tex_file}")

    # Set output directory
    if output_dir is None:
        output_dir = tex_file.parent
    else:
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

    logger.info(f"Compiling {tex_file.name} to PDF...")

    try:
        # Run pdflatex twice for proper references
        for run in [1, 2]:
            result = subprocess.run(
                [
                    'pdflatex',
                    '-interaction=nonstopmode',
                    '-output-directory', str(output_dir),
                    str(tex_file)
                ],
                capture_output=True,
                text=True,
                timeout=30,
                cwd=tex_file.parent
            )

            if result.returncode != 0:
                logger.error(f"pdflatex run {run} failed")
                logger.error(f"STDOUT: {result.stdout}")
                logger.error(f"STDERR: {result.stderr}")
                raise PDFCompilationError(
                    f"LaTeX compilation failed on run {run}.\n"
                    f"Check the log for details: {tex_file.stem}.log"
                )

        # Check if PDF was generated
        pdf_file = output_dir / f"{tex_file.stem}.pdf"
        if not pdf_file.exists():
            raise PDFCompilationError(
                f"PDF file was not generated: {pdf_file}"
            )

        logger.info(f"Successfully compiled to: {pdf_file}")

        # Cleanup auxiliary files
        if cleanup:
            aux_extensions = ['.aux', '.log', '.out']
            for ext in aux_extensions:
                aux_file = output_dir / f"{tex_file.stem}{ext}"
                if aux_file.exists():
                    try:
                        aux_file.unlink()
                        logger.debug(f"Removed auxiliary file: {aux_file}")
                    except Exception as e:
                        logger.warning(f"Could not remove {aux_file}: {e}")

        return pdf_file

    except subprocess.TimeoutExpired:
        raise PDFCompilationError(
            "LaTeX compilation timed out after 30 seconds"
        )
    except Exception as e:
        raise PDFCompilationError(f"Unexpected error during compilation: {e}")


if __name__ == "__main__":
    # Test the compiler
    if check_latex_installation():
        print("✓ pdflatex is installed and ready")
    else:
        print("✗ pdflatex is not installed")
        print(get_latex_installation_instructions())
