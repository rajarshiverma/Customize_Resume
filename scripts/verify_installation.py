#!/usr/bin/env python3
"""Verify that all required packages are installed correctly."""

import sys

def verify_installation():
    """Check if all required packages can be imported."""

    packages = [
        # Core
        ("pydantic", "Pydantic"),
        ("pydantic_settings", "Pydantic Settings"),
        ("dotenv", "Python Dotenv"),

        # AI Providers
        ("google.generativeai", "Gemini"),
        ("anthropic", "Anthropic"),
        ("openai", "OpenAI"),

        # CLI
        ("click", "Click"),
        ("rich", "Rich"),
        ("questionary", "Questionary"),

        # LaTeX & Templates
        ("jinja2", "Jinja2"),
        ("PyPDF2", "PyPDF2"),

        # Data
        ("yaml", "PyYAML"),
        ("jsonschema", "JSON Schema"),
        ("dateutil", "Python Dateutil"),

        # Async
        ("aiohttp", "Aiohttp"),
        ("aiofiles", "Aiofiles"),
        ("aiosqlite", "Aiosqlite"),

        # Semantic Search (NEW!)
        ("sentence_transformers", "Sentence Transformers"),
        ("numpy", "NumPy"),
        ("faiss", "FAISS"),
        ("sklearn", "Scikit-learn"),

        # Utilities
        ("tiktoken", "Tiktoken"),
        ("tenacity", "Tenacity"),
    ]

    print("=" * 60)
    print("Verifying Package Installation")
    print("=" * 60)
    print()

    failed = []

    for package, name in packages:
        try:
            __import__(package)
            print(f"✓ {name:30} OK")
        except ImportError as e:
            print(f"✗ {name:30} FAILED")
            failed.append((name, str(e)))

    print()
    print("=" * 60)

    if failed:
        print(f"\n❌ {len(failed)} package(s) failed to import:\n")
        for name, error in failed:
            print(f"  • {name}: {error}")
        print("\n Run: pip install -r requirements.txt")
        return False
    else:
        print("\n✅ All packages installed successfully!")

        # Show versions for key packages
        print("\nKey Package Versions:")
        print("-" * 60)

        import pydantic
        print(f"  Pydantic: {pydantic.VERSION}")

        import numpy
        print(f"  NumPy: {numpy.__version__}")

        try:
            import sentence_transformers
            print(f"  Sentence Transformers: {sentence_transformers.__version__}")
        except:
            pass

        import click
        print(f"  Click: {click.__version__}")

        print()
        return True

if __name__ == "__main__":
    success = verify_installation()
    sys.exit(0 if success else 1)
