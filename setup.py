"""Setup configuration for DataPilot-CLI."""

from setuptools import setup, find_packages

setup(
    name="datapilot-cli",
    version="1.0.0",
    description="Lightweight terminal multi-database intelligent management engine",
    long_description=open("README.md", encoding="utf-8").read() if __import__('os').path.exists("README.md") else "",
    long_description_content_type="text/markdown",
    author="DataPilot Team",
    license="MIT",
    python_requires=">=3.7",
    packages=find_packages(),
    package_dir={"": "."},
    entry_points={
        "console_scripts": [
            "datapilot=datapilot_cli.__main__:main",
        ],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Environment :: Console",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.7",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Database",
        "Topic :: Utilities",
    ],
)
