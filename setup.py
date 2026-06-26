from setuptools import setup, find_packages

setup(
    name="cardsense",
    version="1.0.0",
    packages=find_packages(),
    install_requires=[
        "anthropic",
        "markitdown[pdf]",
        "click",
        "pyyaml",
        "jinja2",
        "thefuzz",
        "python-Levenshtein",
    ],
    entry_points={
        "console_scripts": [
            "cardsense=cardsense.cli:cli",
        ],
    },
    python_requires=">=3.11",
)